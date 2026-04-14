import json
from datetime import datetime

import scrapy

from scrapers.items import NewsItem


class EuRecallSpider(scrapy.Spider):
    name = "eu_recall"
    allowed_domains = ["ec.europa.eu"]

    api_url = "https://ec.europa.eu/safety-gate-alerts/public/api/notification/mostRecent/?"

    def __init__(self, max_pages=3, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.max_pages = max(1, int(max_pages))
        except Exception:
            self.max_pages = 3

    def start_requests(self):
        yield self._build_api_request(page=0)

    def _build_api_request(self, page: int):
        payload = {"language": "en", "page": str(page)}
        return scrapy.Request(
            self.api_url,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            body=json.dumps(payload),
            callback=self.parse_api,
            cb_kwargs={"page": page},
            dont_filter=True,
        )

    def parse_api(self, response, page: int):
        if response.status != 200:
            self.logger.error(f"Safety Gate API failed (status={response.status})")
            return

        try:
            data = json.loads(response.text)
        except Exception as exc:
            self.logger.error(f"Failed to parse Safety Gate JSON: {exc}")
            return

        items = data.get("content") or []
        self.logger.info(
            f"Safety Gate page {page}: fetched {len(items)} records (totalPages={data.get('totalPages')})"
        )

        for row in items:
            notification_id = row.get("id")
            reference = row.get("reference") or "N/A"
            publication_date = row.get("publicationDate") or row.get("modificationDate")

            product = row.get("product") or {}
            product_name = (
                product.get("nameSpecific")
                or product.get("name")
                or product.get("nameOriginal")
                or "Unknown product"
            )

            risk = row.get("risk") or {}
            risk_types = [
                rt.get("name")
                for rt in (risk.get("riskType") or [])
                if isinstance(rt, dict) and rt.get("name")
            ]
            risk_text = ", ".join(risk_types) if risk_types else "N/A"

            brands = [
                b.get("name")
                for b in (product.get("brands") or [])
                if isinstance(b, dict) and b.get("name")
            ]
            brand_text = ", ".join(brands) if brands else "N/A"

            item = NewsItem()
            item["title"] = f"{reference} - {product_name}"
            if notification_id:
                item["url"] = (
                    "https://ec.europa.eu/safety-gate-alerts/screen/webReport/alertDetail/"
                    f"{notification_id}"
                )
            else:
                item["url"] = "https://ec.europa.eu/safety-gate-alerts/screen/search"

            item["publish_date"] = publication_date or datetime.now().strftime("%Y-%m-%d")
            item["description"] = (
                f"Ref: {reference}, Risk: {risk_text}, Brand: {brand_text}"
            )
            item["source"] = "EU_RECALL"
            item["crawled_at"] = datetime.now().isoformat()

            yield item

        total_pages = data.get("totalPages")
        next_page = page + 1
        if (
            isinstance(total_pages, int)
            and next_page < total_pages
            and next_page < self.max_pages
        ):
            yield self._build_api_request(page=next_page)
