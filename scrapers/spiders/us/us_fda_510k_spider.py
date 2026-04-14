import scrapy
import json
from scrapers.items import NewsItem
from datetime import datetime


class UsFda510kSpider(scrapy.Spider):
    name = "us_fda_510k"
    allowed_domains = ["api.fda.gov"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.page_size = min(100, self.max_items)
        self.items_yielded = 0

    def start_requests(self):
        url = f"https://api.fda.gov/device/510k.json?sort=decision_date:desc&limit={self.page_size}&skip=0"
        yield scrapy.Request(url, cb_kwargs={"current_skip": 0})

    def parse(self, response, current_skip=0):
        data = json.loads(response.text)

        if "results" not in data:
            return

        for result in data["results"]:
            if self.items_yielded >= self.max_items:
                return

            item = NewsItem()

            device_name = result.get("device_name", "Unknown Device")
            applicant = result.get("applicant", "Unknown Applicant")
            item["title"] = f"{device_name} ({applicant})"

            k_number = result.get("k_number")
            if k_number:
                item["url"] = (
                    f"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID={k_number}"
                )
            else:
                item["url"] = "https://open.fda.gov/apis/device/510k/"

            item["publish_date"] = result.get("decision_date")
            item["source"] = "US_FDA_510K"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item

        # Pagination
        if self.items_yielded >= self.max_items:
            return

        total = data.get("meta", {}).get("results", {}).get("total", 0)
        next_skip = current_skip + self.page_size
        if next_skip < total:
            next_url = f"https://api.fda.gov/device/510k.json?sort=decision_date:desc&limit={self.page_size}&skip={next_skip}"
            yield scrapy.Request(next_url, cb_kwargs={"current_skip": next_skip})
