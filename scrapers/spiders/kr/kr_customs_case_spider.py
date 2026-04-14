import re
from datetime import datetime
from urllib.parse import parse_qs

import scrapy
from scrapy.selector import Selector
from scrapy_playwright.page import PageMethod

from scrapers.items import NewsItem


class KrCustomsCaseSpider(scrapy.Spider):
    name = "kr_customs_case"
    allowed_domains = ["customs.go.kr"]
    start_urls = ["https://unipass.customs.go.kr/clip/prlstclsfsrch/openULS0203042S.do"]

    def __init__(self, max_items=100, keyword="9018", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = max(1, int(max_items))
        self.keyword = (keyword or "9018").strip() or "9018"

    def start_requests(self):
        yield scrapy.Request(
            self.start_urls[0],
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_methods": [
                    PageMethod("wait_for_load_state", "domcontentloaded"),
                ],
            },
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        crawled_at = datetime.now()

        self.logger.info("Parsing KR Customs Search...")

        try:
            await page.wait_for_selector("form[name='prlstclsfsrchForm']", timeout=60000)
            await page.fill("input[name='srwr']", self.keyword)
            await page.click("form[name='prlstclsfsrchForm'] button:has-text('조회')")

            # Results are rendered dynamically via AJAX.
            await page.wait_for_selector("tr[lnkparam]", timeout=60000)
            await page.wait_for_timeout(1200)

            html = await page.content()
            sel = Selector(text=html)
            rows = sel.css("tr[lnkparam]")
            self.logger.info(
                f"KR customs keyword={self.keyword}, result rows={len(rows)}, max_items={self.max_items}"
            )

            yielded = 0
            seen = set()

            for row in rows:
                if yielded >= self.max_items:
                    break

                cols = row.css("td")
                if not cols or len(cols) < 6:
                    continue

                publish_date = _clean_text(cols[0].css("::text").getall())
                agency = _clean_text(cols[1].css("::text").getall())
                ref_no = _clean_text(cols[2].css("::text").getall())
                hs_code = _clean_text(cols[3].css("::text").getall())
                image_count = _clean_text(cols[4].css("::text").getall())
                product_name = _clean_text(cols[5].css("::text").getall())
                link_param = (row.attrib.get("lnkparam") or "").strip()
                table_id = row.xpath("ancestor::table[1]/@id").get("") or ""
                default_mttr_tpcd = ""
                if "_T1_" in table_id:
                    default_mttr_tpcd = "01"
                elif "_T2_" in table_id:
                    default_mttr_tpcd = "02"
                elif "_T3_" in table_id:
                    default_mttr_tpcd = "04"

                if not ref_no and not product_name:
                    continue

                dedupe_key = f"{ref_no}|{hs_code}|{product_name}"
                if dedupe_key in seen:
                    continue
                seen.add(dedupe_key)

                if not re.match(r"\d{4}-\d{2}-\d{2}", publish_date):
                    publish_date = crawled_at.strftime("%Y-%m-%d")

                title_main = product_name or ref_no or "KR Customs Classification Case"
                title = f"{ref_no} - {title_main}" if ref_no else title_main
                source_url = _build_detail_url(
                    response.url,
                    link_param,
                    default_mttr_tpcd=default_mttr_tpcd,
                )

                summary = (
                    f"Agency: {agency} | HS: {hs_code} | Ref: {ref_no} | "
                    f"Image Count: {image_count}"
                )

                item = NewsItem()
                item["title"] = title[:255]
                item["url"] = source_url
                item["publish_date"] = publish_date
                item["description"] = summary
                item["summary"] = summary
                item["source"] = "KR_CUSTOMS_CASE"
                item["crawled_at"] = crawled_at.isoformat()

                yielded += 1
                yield item

            self.logger.info(f"KR customs yielded items: {yielded}")
        except Exception as exc:
            self.logger.error(f"Playwright error: {exc}")
            try:
                await page.screenshot(path="kr_customs_error.png")
            except Exception:
                pass
        finally:
            await page.close()


def _clean_text(parts):
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def _build_detail_url(base_url: str, link_param: str, default_mttr_tpcd: str = "") -> str:
    if not link_param:
        return base_url

    q = parse_qs(link_param, keep_blank_values=True)
    rrdc_no = (q.get("rrdcNo") or [""])[0]
    mttr_tpcd = (q.get("mttrTpcd") or [""])[0]
    if not mttr_tpcd and default_mttr_tpcd:
        mttr_tpcd = default_mttr_tpcd

    if not rrdc_no or not mttr_tpcd:
        return f"{base_url}?{link_param}"

    # Mapping from KR Customs JS (ULS0203042S.js):
    # 01 -> cmitdtrm/openULS0203009S.do
    # 02 -> cncidtrm/openULS0203006S.do
    # 04 -> openULS0203003S.do
    if mttr_tpcd == "01":
        return (
            "https://unipass.customs.go.kr/clip/prlstclsfsrch/cmitdtrm/"
            f"openULS0203009S.do?rrdcNo={rrdc_no}&mttrTpcd={mttr_tpcd}"
        )
    if mttr_tpcd == "02":
        return (
            "https://unipass.customs.go.kr/clip/prlstclsfsrch/cncidtrm/"
            f"openULS0203006S.do?rrdcNo={rrdc_no}&mttrTpcd={mttr_tpcd}"
        )
    if mttr_tpcd == "04":
        return (
            "https://unipass.customs.go.kr/clip/prlstclsfsrch/"
            f"openULS0203003S.do?rrdcNo={rrdc_no}&mttrTpcd={mttr_tpcd}"
        )

    return f"{base_url}?{link_param}"
