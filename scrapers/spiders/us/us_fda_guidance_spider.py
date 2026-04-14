import scrapy
from scrapers.items import NewsItem
from datetime import datetime
from scrapy_playwright.page import PageMethod


class UsFdaGuidanceSpider(scrapy.Spider):
    name = "us_fda_guidance"
    allowed_domains = ["fda.gov"]

    start_urls = [
        "https://www.fda.gov/regulatory-information/search-fda-guidance-documents"
    ]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.items_yielded = 0

    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                meta={
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_context_kwargs": {
                        "ignore_https_errors": True,
                    },
                    "playwright_page_methods": [
                        PageMethod(
                            "wait_for_selector",
                            "table.lcds-datatable--sfgd tbody tr",
                            timeout=30000,
                        ),
                    ],
                },
            )

    async def parse(self, response):
        page = response.meta["playwright_page"]

        rows = response.css("table.lcds-datatable--sfgd tbody tr")

        for row in rows:
            if self.items_yielded >= self.max_items:
                break

            item = NewsItem()

            # Header: Summary | Document | Issue Date | ...
            # 1st column 'Summary' has the link title.
            title_node = row.css("td:nth-child(1) a")
            if not title_node:
                title_node = row.css("td:nth-child(1)")

            item["title"] = title_node.css("::text").get() or row.css("td::text").get()

            url = title_node.css("::attr(href)").get()
            if url:
                item["url"] = response.urljoin(url)
            else:
                item["url"] = response.url

            # Issue Date (3rd column)
            date_str = row.css("td:nth-child(3)::text").get()
            item["publish_date"] = date_str

            item["source"] = "US_FDA_GUIDANCE"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item

        await page.close()
