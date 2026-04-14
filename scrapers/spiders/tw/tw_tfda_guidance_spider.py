import math
import re
from datetime import datetime
from urllib.parse import urlencode

import scrapy

from scrapers.items import NewsItem


class TwTfdaGuidanceSpider(scrapy.Spider):
    name = "tw_tfda_guidance"
    custom_settings = {
        "DOWNLOAD_HANDLERS": {
            "http": "scrapy.core.downloader.handlers.http11.HTTP11DownloadHandler",
            "https": "scrapy.core.downloader.handlers.http11.HTTP11DownloadHandler",
        }
    }
    allowed_domains = ["fda.gov.tw", "www.fda.gov.tw"]
    base_url = "https://www.fda.gov.tw/TC/siteList.aspx"
    page_size = 10
    sections = (
        {"sid": "3785", "label": "Laws"},
        {"sid": "11652", "scid": "791", "label": "Administrative Regulations"},
        {"sid": "11652", "scid": "794", "label": "Guidance"},
    )

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        try:
            self.max_items = max(1, int(max_items))
        except (TypeError, ValueError):
            self.max_items = 100
        self.items_scraped = 0
        self.seen_urls = set()

    async def start(self):
        first_section = self.sections[0]
        yield scrapy.Request(
            self._build_page_url(first_section, 1),
            callback=self.parse_section_page,
            cb_kwargs={"section_index": 0, "page_num": 1},
        )

    def parse_section_page(self, response, section_index, page_num):
        section = self.sections[section_index]
        self.logger.info(
            "Parsing TW TFDA guidance section=%s sid=%s scid=%s page=%s",
            section["label"],
            section["sid"],
            section.get("scid"),
            page_num,
        )

        yield from self._parse_rows(response, section["label"])

        if self.items_scraped >= self.max_items:
            return

        total_pages = self._extract_total_pages(response)
        target_pages = max(1, math.ceil(self.max_items / self.page_size))
        last_page = min(total_pages or target_pages, target_pages)

        if page_num < last_page:
            next_page = page_num + 1
            yield scrapy.Request(
                self._build_page_url(section, next_page),
                callback=self.parse_section_page,
                cb_kwargs={"section_index": section_index, "page_num": next_page},
            )
            return

        next_section_index = section_index + 1
        if next_section_index < len(self.sections):
            next_section = self.sections[next_section_index]
            yield scrapy.Request(
                self._build_page_url(next_section, 1),
                callback=self.parse_section_page,
                cb_kwargs={"section_index": next_section_index, "page_num": 1},
            )

    def _parse_rows(self, response, section_label):
        rows = response.css("table tr")
        self.logger.info("Found %s rows on %s", len(rows), response.url)

        for row in rows:
            if self.items_scraped >= self.max_items:
                break

            cols = row.css("td")
            link = row.css("td a::attr(href)").get()
            title = "".join(row.css("td a *::text, td a::text").getall()).strip()
            date_str = row.css("td:last-child::text").get()

            title = " ".join(title.split())
            date_str = (date_str or "").strip()

            if not cols or not link or not title:
                continue

            if title in {"標題", "序號"}:
                continue

            absolute_url = response.urljoin(link)
            if absolute_url in self.seen_urls:
                continue
            self.seen_urls.add(absolute_url)

            if not re.match(r"\d{4}[-/]\d{2}[-/]\d{2}", date_str):
                date_str = datetime.now().strftime("%Y-%m-%d")
            else:
                date_str = date_str.replace("/", "-")

            item = NewsItem()
            item["title"] = title
            item["url"] = absolute_url
            item["description"] = f"TW TFDA {section_label} | Published: {date_str}"
            item["source"] = "TW_TFDA_GUIDANCE"
            item["crawled_at"] = datetime.now().isoformat()
            item["publish_date"] = date_str

            self.items_scraped += 1
            yield item

    def _extract_total_pages(self, response):
        page_text = " ".join(response.css("body *::text").getall())
        match = re.search(r"第\s*\d+\s*/\s*(\d+)\s*頁", page_text)
        if match:
            return int(match.group(1))
        return None

    def _build_page_url(self, section, page_num):
        params = {"sid": section["sid"]}
        if section.get("scid"):
            params["scid"] = section["scid"]
        if page_num > 1:
            params["pn"] = page_num
        return f"{self.base_url}?{urlencode(params)}"
