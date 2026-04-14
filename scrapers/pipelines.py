import os
import psycopg2
from scrapy.exceptions import DropItem
from datetime import datetime
import re
import requests


import json


class JsonWriterPipeline:
    def open_spider(self, spider):
        self.file = open(f"{spider.name}_items.jsonl", "w")

    def close_spider(self, spider):
        self.file.close()

    def process_item(self, item, spider):
        line = json.dumps(dict(item), default=str) + "\n"
        self.file.write(line)
        return item


class PostgresPipeline:
    def __init__(self):

        # Retrieve DB settings from env or hardcode for now (docker-compose uses postgres/password)
        # For local dev without docker, use localhost. Inside docker use 'db'.
        # We try 'localhost' first for local testing? Or 'db' if Env variable set.
        self.hostname = os.getenv(
            "DB_HOST", "db" if os.getenv("DOCKER_ENV") else "localhost"
        )
        self.username = os.getenv("DB_USER", os.getenv("POSTGRES_USER", "postgres"))
        self.password = os.getenv(
            "DB_PASSWORD", os.getenv("POSTGRES_PASSWORD", "password")
        )
        self.database = os.getenv("DB_NAME", os.getenv("POSTGRES_DB", "cert_monitor"))
        self.port = os.getenv("DB_PORT", "5432" if os.getenv("DOCKER_ENV") else "5434")
        self.connection = None
        self.cursor = None

    def open_spider(self, spider):
        self.inserted_news_ids = set()
        try:
            self.connection = psycopg2.connect(
                host=self.hostname,
                user=self.username,
                password=self.password,
                dbname=self.database,
                port=self.port,
            )
            self.cursor = self.connection.cursor()
            spider.logger.info("Connected to PostgreSQL")
        except Exception as e:
            spider.logger.error(f"Failed to connect to Postgres: {e}")

    def close_spider(self, spider):
        if self.inserted_news_ids:
            try:
                payload = {
                    "type": "spider_finished",
                    "data": {
                        "spider_name": spider.name,
                        "item_ids": sorted(self.inserted_news_ids),
                        "count": len(self.inserted_news_ids),
                    },
                }
                requests.post(
                    "http://localhost:8000/api/internal/notify", json=payload, timeout=2
                )
            except Exception as e:
                spider.logger.warning(f"Failed to send finish notification: {e}")
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()

    def process_item(self, item, spider):
        if not self.connection:
            return item

        try:
            # Determine table based on source/type
            source = item.get("source", "").upper()

            if "REGISTRATION" in source:
                self._insert_registration(item)
            elif "RECALL" in source:
                self._insert_recall_or_event(item, event_type="Recall")
            elif "EVENT" in source:
                self._insert_recall_or_event(item, event_type="Event")
            elif "GUIDANCE" in source:
                self._insert_guidance(item)
            elif "CUSTOMS" in source or "RULING" in source:
                self._insert_customs(item)

            # Always insert into news_updates for Data Analysis Platform and Real-time Notifs
            self._insert_news(item, spider)

            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            spider.logger.error(f"Error inserting item: {e}")
            # raise DropItem(f"Database Error: {e}")

        return item

    def _insert_registration(self, item):
        sql = """
            INSERT INTO medical_registrations 
            (region, product_name, applicant_name, registration_number, device_grade, approval_date, source_url, crawled_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (region, registration_number) 
            DO UPDATE SET 
                product_name = EXCLUDED.product_name,
                device_grade = EXCLUDED.device_grade,
                crawled_at = EXCLUDED.crawled_at;
        """
        # Mapping properties
        region = self._get_region(item["source"])
        # Registration number is often in description or we hash the title if missing
        reg_num = item.get("url", "N/A")[-50:]  # Fallback unique ID

        # Date parsing
        date_val = self._parse_date(item.get("publish_date"))

        self.cursor.execute(
            sql,
            (
                region,
                item.get("title"),
                "Unknown Applicant",  # Spider doesn't extract app name usually yet
                reg_num,
                item.get("device_class"),
                date_val,
                item.get("url"),
                datetime.now(),
            ),
        )

    def _insert_recall_or_event(self, item, event_type):
        sql = """
            INSERT INTO medical_recalls
            (region, event_type, product_name, cause, event_date, source_url, crawled_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (source_url) 
            DO UPDATE SET 
                event_type = EXCLUDED.event_type,
                product_name = EXCLUDED.product_name,
                cause = EXCLUDED.cause,
                event_date = EXCLUDED.event_date,
                crawled_at = EXCLUDED.crawled_at;
        """
        region = self._get_region(item["source"])
        date_val = self._parse_date(item.get("publish_date"))

        self.cursor.execute(
            sql,
            (
                region,
                event_type,
                item.get("title"),
                item.get("recall_reason", item.get("description")),
                date_val,
                item.get("url"),
                datetime.now(),
            ),
        )

    def _insert_guidance(self, item):
        sql = """
            INSERT INTO guidance_docs
            (region, title, summary, publish_date, source_url, crawled_at)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (source_url) DO NOTHING;
        """
        region = self._get_region(item["source"])
        date_val = self._parse_date(item.get("publish_date"))

        self.cursor.execute(
            sql,
            (
                region,
                item.get("title"),
                item.get("description"),
                date_val,
                item.get("url"),
                datetime.now(),
            ),
        )

    def _insert_customs(self, item):
        sql = """
            INSERT INTO customs_rulings
            (region, case_number, goods_description, ruling_description, hs_code, ruling_date, source_url, crawled_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (source_url) DO NOTHING;
        """
        region = self._get_region(item["source"])
        date_val = self._parse_date(item.get("publish_date"))

        # Parse HS Code from goods_description if needed, or pass if already extracted
        desc = item.get("goods_description", "")
        # Titles from CBP rulings can exceed the 100 char limit of case_number
        case_num = item.get("title", "")
        if len(case_num) > 100:
            case_num = case_num[:97] + "..."

        self.cursor.execute(
            sql,
            (
                region,
                case_num,  # Using title as Case Number proxy if not separate
                desc,
                item.get("ruling_description"),
                None,  # logic to split HS code if needed
                date_val,
                item.get("url"),
                datetime.now(),
            ),
        )

    def _insert_news(self, item, spider):
        sql = """
            INSERT INTO news_updates
            (source_agency, title, content, summary, publish_date, source_url, crawled_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (source_url) DO UPDATE SET
                source_agency = EXCLUDED.source_agency,
                title = EXCLUDED.title,
                content = EXCLUDED.content,
                summary = EXCLUDED.summary,
                publish_date = EXCLUDED.publish_date,
                crawled_at = EXCLUDED.crawled_at
            RETURNING id;
        """
        agency = item["source"]
        date_val = self._parse_date(item.get("publish_date"))
        content_val = item.get("content") or item.get("description")

        self.cursor.execute(
            sql,
            (
                item.get("source"),
                item.get("title"),
                content_val,
                item.get("summary", ""),
                date_val,
                item.get("url"),
                datetime.now(),
            ),
        )

        row = self.cursor.fetchone()

        if not row:
            spider.logger.warning(f"Duplicate dropped (URL exists): {item.get('url')}")
        else:
            new_id = row[0]
            spider.logger.info(f"Inserted new item: {item.get('title')} (ID: {new_id})")
            # Notify Backend via HTTP (Fire and forget, or simple wait)
            try:
                # Prepare payload matches frontend expectation
                payload = {
                    "type": "new_item",
                    "data": {
                        "id": new_id,
                        "title": item.get("title"),
                        "source_agency": item.get("source"),
                        "publish_date": str(date_val) if date_val else None,
                        "risk_level": "NULL",
                        "summary": item.get("summary", ""),
                        "content": content_val,
                        "source_url": item.get("url"),
                    },
                }
                # We assume backend is on localhost:8000. In docker use 'backend:8000'
                requests.post(
                    "http://localhost:8000/api/internal/notify", json=payload, timeout=1
                )
            except Exception as e:
                spider.logger.warning(f"Failed to send notification: {e}")

            self.inserted_news_ids.add(new_id)

    def _get_region(self, source):
        if "US" in source:
            return "US"
        if "EU" in source:
            return "EU"
        if "CN" in source:
            return "CN"
        if "JP" in source:
            return "JP"
        if "KR" in source:
            return "KR"
        if "TW" in source:
            return "TW"
        return "Global"

    def _parse_date(self, date_str):
        if not date_str:
            return None
        if isinstance(date_str, list):
            date_str = date_str[0] if date_str else None
        if not date_str:
            return None
        if isinstance(date_str, str):
            date_str = date_str.replace("\xa0", " ").strip()
            date_str = re.sub(r"\s+", " ", date_str)
            # Some pages duplicate date text in one cell, e.g. "March 2024 March 2024".
            dup_match = re.match(r"^(.+?)\s+\1$", date_str)
            if dup_match:
                date_str = dup_match.group(1).strip()
            # Handle glued month-year text such as "April2024".
            date_str = re.sub(r"^([A-Za-z]{3,12})\s*(\d{4})$", r"\1 \2", date_str)
            # Normalize UTC and numeric timezone formats for fromisoformat.
            if date_str.endswith("Z"):
                date_str = date_str[:-1] + "+00:00"
            date_str = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", date_str)
        try:
            # Try ISO format
            return datetime.fromisoformat(date_str).date()
        except:
            # Try common formats
            for fmt in (
                "%Y-%m-%d",
                "%Y/%m/%d",
                "%Y.%m.%d",
                "%d-%m-%Y",
                "%Y%m%d",
                "%m/%d/%Y",
                "%d/%m/%Y",
                "%B %Y",   # e.g. "December 2023"
                "%b %Y",   # e.g. "Dec 2023"
                "%B %d, %Y",
                "%b %d, %Y",
                "%Y-%m-%dT%H:%M:%S.%f%z",
                "%Y-%m-%dT%H:%M:%S%z",
            ):
                try:
                    parsed = datetime.strptime(date_str, fmt).date()
                    # For month-year inputs, normalize to first day of month.
                    if fmt in ("%B %Y", "%b %Y"):
                        parsed = parsed.replace(day=1)
                    return parsed
                except:
                    pass
            return None
