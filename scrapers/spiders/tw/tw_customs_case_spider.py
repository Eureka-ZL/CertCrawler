import math
import re
from datetime import datetime
from urllib.parse import urlencode

import scrapy

from scrapers.items import NewsItem


class TwCustomsCaseSpider(scrapy.Spider):
    name = "tw_customs_case"
    allowed_domains = ["fda.gov.tw", "www.fda.gov.tw"]
    start_urls = ["https://www.fda.gov.tw/UnsafeFood/UnsafeFood.aspx"]
    page_size = 10

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.max_items = max(1, int(max_items))
        except (TypeError, ValueError):
            self.max_items = 100
        self.items_scraped = 0

    def start_requests(self):
        yield scrapy.Request(self.start_urls[0], callback=self.parse)

    def parse(self, response):
        self.logger.info("Parsing TW Customs / Border Violations...")

        total_results = self._extract_total_results(response)
        target_pages = max(1, math.ceil(self.max_items / self.page_size))
        pager_pages = self._extract_pager_pages(response)

        if total_results:
            total_pages = max(1, math.ceil(total_results / self.page_size))
            pages_to_fetch = min(total_pages, target_pages)
        elif pager_pages:
            total_pages = pager_pages
            pages_to_fetch = min(total_pages, target_pages)
        else:
            total_pages = target_pages
            pages_to_fetch = target_pages

        self.logger.info(
            "TW customs total_results=%s, pager_pages=%s, total_pages=%s, pages_to_fetch=%s",
            total_results or "unknown",
            pager_pages or "unknown",
            total_pages,
            pages_to_fetch,
        )

        yield from self._parse_rows(response)

        for page_index in range(1, pages_to_fetch):
            if self.items_scraped >= self.max_items:
                break
            url = self._build_page_url(page_index)
            yield scrapy.Request(url, callback=self.parse_page, cb_kwargs={"page_index": page_index})

    def parse_page(self, response, page_index):
        self.logger.info(f"Parsing TW customs page idx={page_index}")
        yield from self._parse_rows(response)

    def _parse_rows(self, response):
        rows = response.css("table tr")
        self.logger.info(f"Found {len(rows)} result rows on {response.url}")

        for row in rows:
            if self.items_scraped >= self.max_items:
                break

            cols = row.css("td")
            if not cols:
                continue

            link = row.css("a::attr(href)").get()
            title = row.css("td:nth-child(3) a::text").get() or row.css("td:nth-child(3)::text").get()
            date_str = row.css("td:nth-child(4)::text").get()

            title = (title or "").strip()
            date_str = (date_str or "").strip()

            if not title or title in {"主旨", "No.", "序號"}:
                continue

            if date_str and "/" in date_str:
                date_str = date_str.replace("/", "-")
            elif not date_str:
                date_str = datetime.now().strftime("%Y-%m-%d")

            item = NewsItem()
            item["title"] = title
            item["url"] = response.urljoin(link) if link else response.url
            item["publish_date"] = date_str
            item["description"] = self._build_description(row)
            item["source"] = "TW_CUSTOMS_CASE"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_scraped += 1
            yield item

    def _extract_total_results(self, response):
        for chunk in response.css("body *::text").getall():
            chunk = " ".join(chunk.split())
            if "共有" in chunk and "筆搜尋結果" in chunk:
                match = re.search(r"共有\s*([\d,]+)\s*筆搜尋結果", chunk)
                if match:
                    return int(match.group(1).replace(",", ""))
        return None

    def _build_page_url(self, page_index):
        return f"{self.start_urls[0]}?{urlencode({'idx': page_index})}"

    def _extract_pager_pages(self, response):
        page_indexes = []

        for href in response.css("a[href*='UnsafeFood.aspx?idx=']::attr(href)").getall():
            match = re.search(r"[?&]idx=(\d+)", href)
            if match:
                page_indexes.append(int(match.group(1)))

        if page_indexes:
            return max(page_indexes) + 1

        return None

    def _build_description(self, row):
        cells = [
            "".join(cell.css("::text").getall()).strip()
            for cell in row.css("td")
        ]

        if len(cells) >= 4:
            return f"Published: {cells[3]} | Source: Taiwan FDA Border Inspection"
        return "Taiwan FDA Border Inspection case"
