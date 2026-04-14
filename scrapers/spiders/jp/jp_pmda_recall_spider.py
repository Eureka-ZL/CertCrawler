from datetime import datetime
import re
from urllib.parse import urlencode

import scrapy
from scrapy.selector import Selector

from scrapers.items import NewsItem


class JpPmdaRecallSpider(scrapy.Spider):
    name = "jp_pmda_recall"
    allowed_domains = ["info.pmda.go.jp", "www.info.pmda.go.jp"]
    start_urls = ["https://www.info.pmda.go.jp/rsearch/html/menu_recall_kensaku.html"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = max(1, int(max_items))

    def start_requests(self):
        yield scrapy.Request(
            self.start_urls[0],
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_goto_kwargs": {
                    "wait_until": "domcontentloaded",
                    "timeout": 120000,
                },
            },
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        crawled_at = datetime.now()

        try:
            await page.wait_for_selector("form[name='SRCH']", timeout=60000)
            # PMDA protection script sets bot cookies asynchronously.
            # Submit only after cookies are present to avoid challenge pages.
            try:
                await page.wait_for_function(
                    "() => document.cookie.includes('x-bni-fpc=') && document.cookie.includes('x-bni-rncf=')",
                    timeout=30000,
                )
            except Exception:
                # Keep moving even if cookie wait times out; we still attempt submit.
                pass
            await page.wait_for_timeout(1000)

            search_config = await page.evaluate(
                """
                () => {
                    const form = document.forms['SRCH'];
                    if (!form) return null;

                    const years = Array.from(form.cboYear?.options || [])
                        .map((o) => (o.value || '').trim())
                        .filter((v) => /^\\d{4}$/.test(v));

                    const checkedRadio = (name, fallback) => {
                        const node = form.querySelector(`input[name="${name}"]:checked`);
                        return node ? node.value : fallback;
                    };

                    return {
                        action: form.action,
                        nccharset: form.nccharset?.value || "",
                        rdoWhichName: checkedRadio("rdoWhichName", "name"),
                        rdoMatch: checkedRadio("rdoMatch", "false"),
                        cboType: form.cboType?.value || "",
                        cboClass: form.cboClass?.value || "",
                        cboIsHold: form.cboIsHold?.value || "1",
                        isEnd: checkedRadio("IsEnd", "1"),
                        years,
                    };
                }
                """
            )

            if not search_config or not search_config.get("action"):
                self.logger.error("PMDA recall form not found or config extraction failed")
                await page.close()
                return

            years = search_config.get("years") or []
            if not years:
                self.logger.error("PMDA recall form has no available year options")
                await page.close()
                return

            yielded = 0
            seen_recall_no = set()

            for year in years:
                if yielded >= self.max_items:
                    break

                start = 1
                while yielded < self.max_items:
                    query = {
                        "nccharset": search_config.get("nccharset", ""),
                        "txtSaleName": "",
                        "rdoWhichName": search_config.get("rdoWhichName", "name"),
                        "rdoMatch": search_config.get("rdoMatch", "false"),
                        "cboType": search_config.get("cboType", ""),
                        "txtCompName": "",
                        "cboYear": year,
                        "cboClass": search_config.get("cboClass", ""),
                        "txtFullText": "",
                        "cboIsHold": search_config.get("cboIsHold", "1"),
                        "IsEnd": search_config.get("isEnd", "1"),
                        "cboDisCnt": "100",
                        "start": str(start),
                    }
                    search_url = f"{search_config['action']}?{urlencode(query)}"
                    await page.goto(
                        search_url,
                        wait_until="domcontentloaded",
                        timeout=90000,
                    )
                    await page.wait_for_timeout(1200)

                    html = await page.content()
                    sel = Selector(text=html)
                    rows = sel.css("table tr")

                    page_yielded = 0
                    for row in rows:
                        if yielded >= self.max_items:
                            break

                        cols = row.css("td")
                        if not cols or len(cols) < 9:
                            continue

                        class_text = _clean_text(cols[0].css("::text").getall())
                        recall_no = _clean_text(cols[2].css("::text").getall())
                        date_text = _clean_text(cols[3].css("::text").getall())
                        type_text = _clean_text(cols[4].css("::text").getall())
                        generic_name = _clean_text(cols[5].css("::text").getall())
                        sale_name = _clean_text(cols[6].css("::text").getall())
                        company_name = _clean_text(cols[7].css("::text").getall())
                        note_text = _clean_text(cols[8].css("::text").getall())
                        link = cols[6].css("a::attr(href)").get() or row.css(
                            "a::attr(href)"
                        ).get()

                        if not recall_no or not re.search(r"\d+-\d+", recall_no):
                            continue
                        if recall_no in seen_recall_no:
                            continue

                        seen_recall_no.add(recall_no)
                        title_base = sale_name or generic_name or "PMDA Recall"
                        item = NewsItem()
                        item["title"] = f"{title_base} [{recall_no}]"[:255]
                        item["url"] = response.urljoin(link) if link else page.url
                        item["publish_date"] = (
                            date_text if date_text else crawled_at.strftime("%Y-%m-%d")
                        )
                        summary = (
                            f"{class_text} | {type_text} | {company_name} | "
                            f"Generic: {generic_name} | Recall No: {recall_no}"
                        )
                        if note_text:
                            summary = f"{summary} | Note: {note_text}"
                        item["description"] = summary[:1000]
                        item["summary"] = item["description"]
                        item["source"] = "JP_PMDA_RECALL"
                        item["crawled_at"] = crawled_at.isoformat()

                        yielded += 1
                        page_yielded += 1
                        yield item

                    self.logger.info(
                        f"PMDA recall year={year} start={start} rows={len(rows)} "
                        f"page_yielded={page_yielded} total={yielded}"
                    )
                    if page_yielded == 0:
                        try:
                            with open("jp_pmda_recall_debug.html", "w", encoding="utf-8") as f:
                                f.write(html)
                        except Exception:
                            pass
                        break
                    if page_yielded < 100:
                        break
                    start += 100

            self.logger.info(f"PMDA recall yielded items: {yielded}")
        except Exception as exc:
            self.logger.error(f"Playwright recall parse error: {exc}")
            try:
                await page.screenshot(path="jp_recall_error.png")
            except Exception:
                pass
        finally:
            await page.close()


def _clean_text(parts):
    return re.sub(r"\s+", " ", "".join(parts)).strip()
