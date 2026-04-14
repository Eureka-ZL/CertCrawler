import scrapy
import json
from scrapers.items import NewsItem
from datetime import datetime


class UsCbpRulingsSpider(scrapy.Spider):
    name = "us_cbp_rulings"
    allowed_domains = ["rulings.cbp.gov"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.page_size = min(100, self.max_items)
        self.items_yielded = 0

    def start_requests(self):
        url = (
            f"https://rulings.cbp.gov/api/search?term=medical%20device"
            f"&collection=ALL&commodityGrouping=ALL"
            f"&pageSize={self.page_size}&page=1&sortBy=RELEVANCE"
        )
        yield scrapy.Request(
            url,
            meta={
                "playwright": True,
                "playwright_include_page": True,
            },
            cb_kwargs={"current_page": 1},
        )

    async def parse(self, response, current_page=1):
        page = response.meta.get("playwright_page")
        if page:
            await page.close()

        try:
            import re
            body_text = response.text
            json_match = re.search(r'(\{.*\})', body_text, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(1))
            else:
                data = json.loads(body_text)
        except Exception as e:
            self.logger.error(f"Failed to parse JSON from response: {e}")
            return

        if "rulings" in data:
            for ruling in data["rulings"]:
                if self.items_yielded >= self.max_items:
                    return

                item = NewsItem()

                subject = ruling.get("subject", "No Subject")
                ruling_number = ruling.get("rulingNumber")

                item["title"] = f"{ruling_number}: {subject}"

                if ruling_number:
                    item["url"] = f"https://rulings.cbp.gov/ruling/{ruling_number}"
                else:
                    item["url"] = "https://rulings.cbp.gov/home"

                tariffs = ruling.get("tariffs", [])
                hscode = tariffs[0] if tariffs else ""
                keywords = ruling.get("keywords", [])

                desc_parts = []
                if hscode:
                    desc_parts.append(f"HS Code: {hscode}")
                if keywords:
                    desc_parts.append(f"Keywords: {', '.join(keywords)}")

                item["goods_description"] = " | ".join(desc_parts)
                item["ruling_description"] = ruling.get("summary", subject)

                publish_date = ruling.get("rulingDate")
                if publish_date and "T" in publish_date:
                    publish_date = publish_date.split("T")[0]
                item["publish_date"] = publish_date

                item["source"] = "US_CBP_RULINGS"
                item["crawled_at"] = datetime.now().isoformat()

                self.items_yielded += 1
                yield item

        # Pagination: CBP API uses page parameter
        if self.items_yielded >= self.max_items:
            return

        total_count = data.get("totalRulingCount", 0)
        if current_page * self.page_size < total_count:
            next_page = current_page + 1
            next_url = (
                f"https://rulings.cbp.gov/api/search?term=medical%20device"
                f"&collection=ALL&commodityGrouping=ALL"
                f"&pageSize={self.page_size}&page={next_page}&sortBy=RELEVANCE"
            )
            yield scrapy.Request(
                next_url,
                meta={
                    "playwright": True,
                    "playwright_include_page": True,
                },
                cb_kwargs={"current_page": next_page},
            )
