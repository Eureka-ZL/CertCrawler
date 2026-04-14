import scrapy
import re
from scrapers.items import NewsItem
from datetime import datetime


class EuGuidanceSpider(scrapy.Spider):
    name = "eu_guidance"
    allowed_domains = ["health.ec.europa.eu"]
    start_urls = [
        "https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en"
    ]

    @staticmethod
    def _extract_year_fallback(*texts):
        for text in texts:
            if not text:
                continue
            m = re.search(r"(19|20)\d{2}", text)
            if m:
                return f"{m.group(0)}-01-01"
        return ""

    def parse(self, response):
        self.logger.info("Parsing EU Guidance Tables...")
        rows = response.css(".ecl-table__body .ecl-table__row")
        self.logger.info(f"Found {len(rows)} rows.")

        for row in rows:
            # Columns: Reference, Title, Publication
            # Link is usually in Reference (1st Col) or Title (2nd Col)

            # Check 1st column for link
            link = row.css("td:nth-child(1) a::attr(href)").get()
            if not link:
                # Check 2nd column
                link = row.css("td:nth-child(2) a::attr(href)").get()

            if not link:
                continue

            # Title might be in 2nd column text
            title_node = row.css("td:nth-child(2)")
            title_texts = [
                t.strip() for t in title_node.css("::text").getall() if t and t.strip()
            ]
            title = " ".join(title_texts).strip()
            if not title:
                # Fallback to link text if title is empty
                title = row.css("a::text").get()

            item = NewsItem()
            item["title"] = title
            item["url"] = response.urljoin(link)

            # Date (last column)
            raw_date_texts = [
                t.strip()
                for t in row.css("td:last-child *::text, td:last-child::text").getall()
                if t and t.strip()
            ]
            date_texts = []
            for txt in raw_date_texts:
                normalized = txt.replace("\xa0", " ")
                normalized = re.sub(r"\s+", " ", normalized).strip()
                normalized = re.sub(
                    r"^([A-Za-z]{3,12})\s*(\d{4})$", r"\1 \2", normalized
                )
                if normalized and normalized not in date_texts:
                    date_texts.append(normalized)

            # EU table may render duplicate date text for responsive layouts.
            publish_date = date_texts[0] if date_texts else ""
            if not publish_date:
                publish_date = self._extract_year_fallback(title, item["url"])
            item["publish_date"] = publish_date

            # Reference ID (first column text)
            ref_texts = [
                t.strip()
                for t in row.css("td:nth-child(1)::text").getall()
                if t and t.strip()
            ]
            item["description"] = " ".join(ref_texts).strip()

            item["source"] = "EU_GUIDANCE"
            item["crawled_at"] = datetime.now().isoformat()

            yield item
