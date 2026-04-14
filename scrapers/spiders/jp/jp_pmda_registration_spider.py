from datetime import datetime
import re

import scrapy

from scrapers.items import NewsItem


class JpPmdaRegistrationSpider(scrapy.Spider):
    name = "jp_pmda_registration"
    allowed_domains = ["pmda.go.jp"]
    start_urls = [
        "https://www.pmda.go.jp/english/review-services/reviews/approved-information/devices/0003.html"
    ]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = max(1, int(max_items))
        self.items_yielded = 0
        self.visited_pages = set()
        self.seen_records = set()

    def parse(self, response):
        if self.items_yielded >= self.max_items:
            return
        if response.url in self.visited_pages:
            return
        self.visited_pages.add(response.url)

        self.logger.info(f"Parsing PMDA Registration Page: {response.url}")

        rows = response.css("table.normal-table tr")
        self.logger.info(f"Found {len(rows)} table rows")

        for row in rows:
            if self.items_yielded >= self.max_items:
                break

            # Skip header
            if row.css("th"):
                continue

            cols = row.css("td")
            if not cols or len(cols) < 2:
                continue

            brand_name = _clean_text(cols[0].css("::text").getall())
            link = None
            # Prefer an English review report link, then fallback to the first link in row.
            for idx in [1, 2, 3]:
                if len(cols) > idx:
                    link = cols[idx].css("a::attr(href)").get()
                    if link:
                        break
            if not link:
                link = row.css("a::attr(href)").get()

            if not brand_name:
                continue

            detail_url = response.urljoin(link) if link else response.url
            dedupe_key = f"{brand_name}|{detail_url}"
            if dedupe_key in self.seen_records:
                continue
            self.seen_records.add(dedupe_key)

            item = NewsItem()
            item["title"] = brand_name
            item["url"] = detail_url

            date_str = ""
            for col in cols[1:]:
                text = _clean_text(col.css("::text").getall())
                if text and re.search(r"(19|20)\d{2}", text):
                    date_str = text
                    break

            item["publish_date"] = date_str if date_str else datetime.now().strftime("%Y-%m-%d")

            item["description"] = f"JP PMDA Review Report - {brand_name}"
            item["source"] = "JP_PMDA_REGISTRATION"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item

        # Follow PMDA pagination/sub-pages under approved-information/devices.
        if self.items_yielded >= self.max_items:
            return
        next_links = response.css("a::attr(href)").getall()
        for href in next_links:
            if self.items_yielded >= self.max_items:
                break
            if not href:
                continue
            abs_url = response.urljoin(href)
            if abs_url in self.visited_pages:
                continue
            if re.search(r"/english/review-services/reviews/approved-information/devices/\d{4}\.html$", abs_url):
                yield response.follow(abs_url, callback=self.parse)


def _clean_text(parts):
    return re.sub(r"\s+", " ", "".join(parts)).strip()
