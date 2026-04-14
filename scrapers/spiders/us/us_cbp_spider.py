import scrapy
from scrapers.items import NewsItem
from datetime import datetime


class UsCbpSpider(scrapy.Spider):
    name = "us_cbp"
    allowed_domains = ["cbp.gov"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.items_yielded = 0

    def start_requests(self):
        url = "https://www.cbp.gov/trade/rulings/bulletin-decisions"
        yield scrapy.Request(
            url,
            meta={
                "playwright": True,
                "playwright_include_page": True,
            },
            callback=self.parse
        )

    async def parse(self, response):
        self.logger.info("Parsing US Customs Bulletins with Playwright...")
        
        page = response.meta.get("playwright_page")
        if page:
            try:
                await page.wait_for_selector(".region-content a[href*='/document/bulletins/']", timeout=15000)
            except Exception as e:
                self.logger.warning(f"Timeout waiting for elements to render: {e}")
            finally:
                await page.close()

        # Use precise selector: only links pointing to actual bulletin documents
        links = response.css(".region-content a[href*='/document/bulletins/']")

        self.logger.info(f"Found {len(links)} bulletin items")

        for link_el in links:
            if self.items_yielded >= self.max_items:
                break

            title = link_el.css("::text").get("").strip()
            link = link_el.css("::attr(href)").get()

            if not title or not link:
                continue

            item = NewsItem()
            item["title"] = title
            item["url"] = response.urljoin(link)
            item["publish_date"] = datetime.now().strftime("%Y-%m-%d")
            item["description"] = "US Customs Bulletin"
            item["source"] = "US_CBP"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item
