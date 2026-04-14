import scrapy
import json
from scrapers.items import NewsItem
from datetime import datetime


class UsFdaEventSpider(scrapy.Spider):
    name = "us_fda_event"
    allowed_domains = ["api.fda.gov"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.page_size = min(100, self.max_items)
        self.items_yielded = 0

    def start_requests(self):
        url = f"https://api.fda.gov/device/event.json?sort=date_received:desc&limit={self.page_size}&skip=0"
        yield scrapy.Request(url, cb_kwargs={"current_skip": 0})

    def parse(self, response, current_skip=0):
        data = json.loads(response.text)

        if "results" not in data:
            return

        for result in data["results"]:
            if self.items_yielded >= self.max_items:
                return

            item = NewsItem()

            # Device info is nested inside "device" array
            device_info = result.get("device", [{}])[0] if result.get("device") else {}
            brand = device_info.get("brand_name", "").strip() or "Unknown Brand"
            manufacturer = device_info.get("manufacturer_d_name", "").strip() or "Unknown Manufacturer"
            generic_name = device_info.get("generic_name", "").strip()

            # Build a meaningful title
            event_type = result.get("event_type", "Event")
            item["title"] = f"{event_type}: {brand} ({manufacturer})"

            # Description from MDR text narratives
            mdr_texts = result.get("mdr_text", [])
            description_parts = []
            for mdr_text in mdr_texts:
                text = mdr_text.get("text", "").strip()
                if text:
                    description_parts.append(text[:500])
            if generic_name:
                description_parts.insert(0, f"Device: {generic_name}")
            item["description"] = " | ".join(description_parts) if description_parts else ""

            # URL from MDR report key
            mdr_key = result.get("mdr_report_key")
            if mdr_key:
                item["url"] = (
                    f"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfMAUDE/Detail.CFM?MDRFOI__ID={mdr_key}"
                )
            else:
                item["url"] = (
                    "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfMAUDE/search.CFM"
                )

            item["publish_date"] = result.get("date_received")
            item["source"] = "US_FDA_EVENT"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item

        # Pagination
        if self.items_yielded >= self.max_items:
            return

        total = data.get("meta", {}).get("results", {}).get("total", 0)
        next_skip = current_skip + self.page_size
        if next_skip < total:
            next_url = f"https://api.fda.gov/device/event.json?sort=date_received:desc&limit={self.page_size}&skip={next_skip}"
            yield scrapy.Request(next_url, cb_kwargs={"current_skip": next_skip})
