import scrapy
import json
from scrapers.items import NewsItem
from datetime import datetime


class UsFdaRecallSpider(scrapy.Spider):
    name = "us_fda_recall"
    allowed_domains = ["api.fda.gov"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.page_size = min(100, self.max_items)  # openFDA API max per page is 100
        self.items_yielded = 0

    def start_requests(self):
        url = f"https://api.fda.gov/device/enforcement.json?sort=recall_initiation_date:desc&limit={self.page_size}&skip=0"
        yield scrapy.Request(url, cb_kwargs={"current_skip": 0})

    def parse(self, response, current_skip=0):
        data = json.loads(response.text)

        if "results" not in data:
            return

        for result in data["results"]:
            if self.items_yielded >= self.max_items:
                return

            item = NewsItem()

            firm = result.get("recalling_firm", "Unknown Firm")
            product = result.get("product_description", "Unknown Product")
            product_short = product if len(product) <= 50 else product[:50] + "..."

            recall_number = result.get("recall_number", "")
            item["title"] = f"Recall {recall_number}: {product_short} ({firm})"

            item["recall_reason"] = result.get("reason_for_recall", "Unknown Cause")
            item["description"] = result.get("reason_for_recall", "")

            # Use recall_number for unique URL (event_id is shared across multiple recalls)
            recall_num = result.get("recall_number", "")
            event_id = result.get("event_id", "")
            if recall_num:
                item["url"] = (
                    "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRES/res.cfm?id="
                    + event_id + "&recall=" + recall_num
                )
            elif event_id:
                item["url"] = (
                    "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRES/res.cfm?id="
                    + event_id
                )
            else:
                item["url"] = (
                    "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRES/res.cfm"
                )

            item["publish_date"] = result.get("recall_initiation_date")
            item["source"] = "US_FDA_RECALL"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item

        # Pagination: fetch next page if we haven't reached max_items
        if self.items_yielded >= self.max_items:
            return

        total = data.get("meta", {}).get("results", {}).get("total", 0)
        next_skip = current_skip + self.page_size
        if next_skip < total:
            next_url = f"https://api.fda.gov/device/enforcement.json?sort=recall_initiation_date:desc&limit={self.page_size}&skip={next_skip}"
            yield scrapy.Request(next_url, cb_kwargs={"current_skip": next_skip})
