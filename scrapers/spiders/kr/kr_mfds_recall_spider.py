import re
from datetime import datetime
from math import ceil
from urllib.parse import parse_qs, urlparse

import scrapy
from scrapy.selector import Selector
from scrapy_playwright.page import PageMethod

from scrapers.items import NewsItem


class KrMfdsRecallSpider(scrapy.Spider):
    name = "kr_mfds_recall"
    allowed_domains = ["emedi.mfds.go.kr"]
    start_urls = ["https://emedi.mfds.go.kr/recall/MNU20265"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = max(1, int(max_items))

    def start_requests(self):
        yield scrapy.Request(
            self.start_urls[0],
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_methods": [
                    PageMethod("wait_for_selector", "table tbody tr", timeout=60000),
                ],
            },
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        crawled_at = datetime.now()
        yielded = 0
        seen_receipts = set()

        try:
            await page.wait_for_selector("table tbody tr", timeout=60000)

            total_count = await self._extract_total_count(page)
            rows_on_page = await page.locator("table tbody tr").count()
            page_size = rows_on_page if rows_on_page > 0 else 10
            max_pages = max(1, ceil(self.max_items / page_size))

            if total_count:
                max_pages = min(max_pages, ceil(total_count / page_size))

            self.logger.info(
                f"KR recall total={total_count or 'unknown'}, page_size={page_size}, max_pages={max_pages}, max_items={self.max_items}"
            )

            for page_num in range(1, max_pages + 1):
                if yielded >= self.max_items:
                    break

                if page_num > 1:
                    await self._goto_page(page, page_num, page_size)

                html = await page.content()
                sel = Selector(text=html)
                rows = sel.css("table tbody tr")
                self.logger.info(f"Parsing page {page_num}, rows={len(rows)}")

                page_yielded = 0
                for row in rows:
                    if yielded >= self.max_items:
                        break

                    cols = row.css("td")
                    if len(cols) < 7:
                        continue

                    serial = _clean_text(cols[0].css("::text").getall())
                    company = _clean_text(cols[1].css("::text").getall())
                    product = _clean_text(cols[2].css("::text").getall())
                    permit_no = _clean_text(cols[3].css("::text").getall())
                    recall_type = _clean_text(cols[4].css("::text").getall())
                    progress = _clean_text(cols[5].css("::text").getall())
                    report_date = _clean_text(cols[6].css("::text").getall())
                    link = row.css("a::attr(href)").get()
                    url = response.urljoin(link) if link else response.url

                    receipt_no = self._extract_dept_receipt(url)
                    if receipt_no and receipt_no in seen_receipts:
                        continue
                    if receipt_no:
                        seen_receipts.add(receipt_no)

                    if not product and not company:
                        continue

                    title = product or company or f"Recall #{serial}"
                    if company and product:
                        title = f"{product} ({company})"

                    publish_date = (
                        report_date
                        if re.search(r"\d{4}-\d{2}-\d{2}", report_date)
                        else crawled_at.strftime("%Y-%m-%d")
                    )

                    item = NewsItem()
                    item["title"] = title[:255]
                    item["url"] = url
                    item["publish_date"] = publish_date
                    item["description"] = (
                        f"Permit: {permit_no or 'N/A'} | Type: {recall_type or 'N/A'} | "
                        f"Status: {progress or 'N/A'} | Serial: {serial or 'N/A'}"
                    )[:1000]
                    item["summary"] = item["description"]
                    item["source"] = "KR_MFDS_RECALL"
                    item["crawled_at"] = crawled_at.isoformat()

                    yielded += 1
                    page_yielded += 1
                    yield item

                if page_yielded == 0:
                    self.logger.info(f"No items yielded on page {page_num}, stop paging")
                    break

            self.logger.info(f"KR recall yielded items: {yielded}")
        except Exception as exc:
            self.logger.error(f"Playwright error: {exc}")
            try:
                await page.screenshot(path="kr_mfds_recall_error.png")
            except Exception:
                pass
        finally:
            await page.close()

    async def _extract_total_count(self, page):
        text_candidates = await page.locator("p").all_inner_texts()
        for text in text_candidates:
            m = re.search(r"총\s*([\d,]+)\s*건", text)
            if m:
                return int(m.group(1).replace(",", ""))
        return None

    async def _goto_page(self, page, page_num, page_size):
        await page.evaluate("(p) => window.getList && window.getList(p)", page_num)
        expected_first_serial = str((page_num - 1) * page_size + 1)
        try:
            await page.wait_for_function(
                """(serial) => {
                    const firstCell = document.querySelector('table tbody tr td');
                    return firstCell && firstCell.textContent.trim() === serial;
                }""",
                expected_first_serial,
                timeout=15000,
            )
        except Exception:
            await page.wait_for_timeout(2000)

    def _extract_dept_receipt(self, url):
        parsed = urlparse(url)
        return parse_qs(parsed.query).get("deptReceiptNo", [None])[0]


def _clean_text(parts):
    return re.sub(r"\s+", " ", "".join(parts)).strip()
