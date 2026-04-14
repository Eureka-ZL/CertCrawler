import scrapy
import json
import re
from scrapers.items import NewsItem
from datetime import datetime


class EuCustomsCaseSpider(scrapy.Spider):
    name = "eu_customs_case"
    allowed_domains = ["webgate.ec.europa.eu"]

    # EU CLASS (Classification Information System) REST API
    API_BASE = "https://webgate.ec.europa.eu/class-public-ui-rest/api/consultation"

    # HS codes related to medical devices / instruments
    SEARCH_CODES = ["9018", "9019", "9020", "9021", "9022"]

    def __init__(self, max_items=200, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.items_yielded = 0

    @staticmethod
    def _clean_text(value):
        """Strip lightweight HTML and collapse whitespace."""
        if not value:
            return ""
        if not isinstance(value, str):
            value = str(value)
        text = re.sub(r"<[^>]+>", " ", value)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    @staticmethod
    def _pick_doc_url(entry_docs):
        """Prefer EN document URL, fallback to first available URL."""
        if not isinstance(entry_docs, list):
            return ""

        en_url = ""
        first_url = ""
        for doc in entry_docs:
            url = (doc or {}).get("url")
            if not url:
                continue
            if not first_url:
                first_url = url
            if ((doc or {}).get("language", "") or "").lower() == "en":
                en_url = url
                break

        return en_url or first_url

    def start_requests(self):
        """First step: call searchFirstLevel to get CN codes for each HS code."""
        today = datetime.now().strftime("%Y-%m-%d")

        for hs_code in self.SEARCH_CODES:
            payload = {
                "language": "en",
                "simDate": today,
                "informationTypes": ["CLASS", "CN", "TARIC", "ECICS", "BTI"],
                "freeText": hs_code,
            }

            yield scrapy.Request(
                url=f"{self.API_BASE}/searchFirstLevel",
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "X-Requested-With": "XMLHttpRequest",
                },
                body=json.dumps(payload),
                cb_kwargs={"hs_code": hs_code, "sim_date": today},
                dont_filter=True,
            )

    def parse(self, response, hs_code="", sim_date=""):
        """Parse first-level results: extract CN codes, then request second-level details."""
        try:
            data = json.loads(response.text)
        except Exception as e:
            self.logger.error(f"Failed to parse first-level JSON for {hs_code}: {e}")
            return

        cn_codes = data.get("cnCodes", [])
        self.logger.info(f"HS {hs_code}: found {len(cn_codes)} CN codes")

        if not cn_codes:
            return

        # Request second-level details for each CN code (batch in groups)
        for cn_entry in cn_codes:
            if self.items_yielded >= self.max_items:
                return

            cn_code_value = cn_entry.get("cnCode", "")
            cn_description = cn_entry.get("description", "")

            if not cn_code_value:
                continue

            payload = {
                "language": "en",
                "simDate": sim_date,
                "informationTypes": ["CLASS", "CN", "TARIC", "ECICS", "BTI"],
                "freeText": hs_code,
                "cnCodes": [{"valueType": "NUMBER", "value": cn_code_value}],
            }

            yield scrapy.Request(
                url=f"{self.API_BASE}/searchSecondLevel",
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "X-Requested-With": "XMLHttpRequest",
                },
                body=json.dumps(payload),
                callback=self.parse_details,
                cb_kwargs={
                    "hs_code": hs_code,
                    "cn_code": cn_code_value,
                    "cn_description": cn_description,
                },
                dont_filter=True,
            )

    def parse_details(self, response, hs_code="", cn_code="", cn_description=""):
        """Parse second-level results: extract CLASS entries and yield items."""
        try:
            data = json.loads(response.text)
        except Exception as e:
            self.logger.error(f"Failed to parse second-level JSON for {cn_code}: {e}")
            return

        class_entries = data.get("classEntries", [])
        self.logger.info(
            f"CN {cn_code} ({hs_code}): found {len(class_entries)} CLASS entries"
        )

        for entry in class_entries:
            if self.items_yielded >= self.max_items:
                return

            item = NewsItem()

            doc_ref = entry.get("docRefNum", "")
            doc_date = entry.get("docPubDate", "")
            doc_title = self._clean_text(entry.get("docTitle", ""))
            doc_type = self._clean_text(
                entry.get("classificationInformationType", "")
                or entry.get("docType", "")
            )
            description_text = self._clean_text(entry.get("description", ""))
            snippet_text = self._clean_text(
                entry.get("freeTextSnippset", "") or entry.get("freeTextSnippet", "")
            )
            docs = entry.get("docs", [])

            # Build a meaningful title, put semantic text first so UI doesn't show only ref number.
            main_title = ""
            if doc_title:
                main_title = doc_title
            elif description_text:
                main_title = description_text
            elif snippet_text:
                main_title = snippet_text
            elif cn_description:
                main_title = self._clean_text(cn_description)

            if main_title and doc_ref:
                item["title"] = f"{main_title[:90]} ({doc_ref})"
            elif main_title:
                item["title"] = main_title[:90]
            elif doc_ref:
                item["title"] = doc_ref
            else:
                item["title"] = f"CLASS {cn_code}"

            # URL: prefer direct URL from API docs first, fallback to CELEX inference
            api_doc_url = self._pick_doc_url(docs)
            celex_num = entry.get("celexNum", "")
            if api_doc_url:
                item["url"] = api_doc_url
            elif celex_num:
                item["url"] = (
                    f"https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX:{celex_num}"
                )
            elif doc_ref and "/" in doc_ref:
                # Try to build EUR-Lex URL from docRefNum
                # Old format: "310/2010" (num/year), New format: "2023/2490" (year/num)
                # CELEX is always: 3{YEAR}R{NUM zero-padded to 4}
                parts = doc_ref.split("/")
                if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                    a, b = parts[0], parts[1]
                    # Detect which is the year (4-digit starting with 19xx or 20xx)
                    if len(a) == 4 and a[:2] in ("19", "20"):
                        year, num = a, b
                    else:
                        year, num = b, a
                    celex = f"3{year}R{num.zfill(4)}"
                    item["url"] = (
                        f"https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=CELEX:{celex}"
                    )
                else:
                    # Non-standard ref (e.g. "Nasalcannulae/2023") — use EUR-Lex search
                    search_term = doc_ref.replace("/", " ").replace("-", " ")
                    item["url"] = (
                        f"https://eur-lex.europa.eu/search.html?scope=EURLEX&text={search_term}&type=quick"
                    )
            else:
                # Last resort: unique CLASS URL
                unique_id = f"{cn_code}_{doc_ref}".replace("/", "-").replace(" ", "")
                item["url"] = (
                    f"https://webgate.ec.europa.eu/class-public-ui-web/#/search?ref={unique_id}"
                )

            # Date
            if doc_date:
                # API may return date in various formats, try to normalize
                item["publish_date"] = doc_date.split("T")[0] if "T" in doc_date else doc_date
            else:
                item["publish_date"] = datetime.now().strftime("%Y-%m-%d")

            # Description with classification context
            desc_parts = []
            if cn_code:
                desc_parts.append(f"CN Code: {cn_code}")
            if cn_description:
                desc_parts.append(f"CN Desc: {cn_description}")
            if doc_type:
                desc_parts.append(f"Type: {doc_type}")
            if description_text:
                desc_parts.append(description_text)
            elif snippet_text:
                desc_parts.append(snippet_text)
            item["description"] = " | ".join(desc_parts)
            item["summary"] = snippet_text or description_text or item["description"]

            # Customs-specific fields
            item["goods_description"] = cn_description
            item["ruling_description"] = (
                description_text or snippet_text or doc_title or item["description"]
            )

            item["source"] = "EU_CUSTOMS_CASE"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item

        self.logger.info(f"Total items yielded so far: {self.items_yielded}")
