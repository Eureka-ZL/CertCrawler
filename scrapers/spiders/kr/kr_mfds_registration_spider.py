import re
from datetime import datetime
from math import ceil
from pathlib import Path
from urllib.parse import parse_qsl, quote, urlencode, urljoin

import scrapy
from scrapy.selector import Selector
from scrapy_playwright.page import PageMethod

from scrapers.items import NewsItem


class KrMfdsRegistrationSpider(scrapy.Spider):
    name = "kr_mfds_registration"
    allowed_domains = ["emedi.mfds.go.kr"]
    start_urls = ["https://emedi.mfds.go.kr/search/data/MNU20237"]

    def __init__(self, max_items=100, keyword="", *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = max(1, int(max_items))
        if keyword is None:
            self.keyword = ""
        else:
            self.keyword = str(keyword).strip()

    def start_requests(self):
        yield scrapy.Request(
            self.start_urls[0],
            meta={
                "playwright": True,
                "playwright_include_page": True,
                "playwright_page_methods": [
                    PageMethod("wait_for_load_state", "domcontentloaded"),
                    PageMethod("wait_for_timeout", 1500),
                ],
            },
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        crawled_at = datetime.now()
        yielded = 0
        seen_keys = set()

        try:
            await page.wait_for_selector("#searchForm", timeout=60000)
            await page.wait_for_timeout(1200)

            await self._prepare_search_form(page, self.keyword, "query2")
            form_state = await page.evaluate(
                """() => ({
                    query2: (document.querySelector('#query2') || {}).value || '',
                    query1: (document.querySelector('#query1') || {}).value || '',
                    indtyCd: (document.querySelector('#indtyCd') || {}).value || '',
                    grade: (document.querySelector('#grade') || {}).value || '',
                    itemState: (document.querySelector('#itemState') || {}).value || '',
                    tabGubun: (window.tabGubun || '')
                })"""
            )
            self.logger.info(f"KR registration form state before search: {form_state}")
            previous_list_html = await page.evaluate(
                "() => (document.querySelector('#searchResultList') || {}).innerHTML || ''"
            )
            triggered = await self._trigger_search(page, 1)
            if not triggered:
                diagnostics = await self._collect_debug_diagnostics(page)
                self.logger.warning(f"KR registration search trigger failed: {diagnostics}")
                await self._write_debug_snapshot(page)
                return

            try:
                await page.wait_for_function(
                    """(oldHtml) => {
                        const list = document.querySelector('#searchResultList');
                        if (!list) return false;
                        return (list.innerHTML || '') !== oldHtml;
                    }""",
                    previous_list_html,
                    timeout=30000,
                )
            except Exception:
                self.logger.info("KR registration list HTML did not change after search trigger")

            await self._wait_results_ready(page, timeout=40000)
            row_selector, rows_count = await self._resolve_row_selector(page)
            use_fragment_mode = False
            first_fragment_text = ""
            first_rows = []

            if rows_count == 0:
                payload = await self._get_search_payload(page)
                payload = self._set_payload_page(payload, 1)
                fragment = await self._fetch_results_fragment(page, payload)
                first_fragment_text = fragment.get("text", "")
                first_rows = self._extract_rows(Selector(text=first_fragment_text))
                rows_count = len(first_rows)
                use_fragment_mode = rows_count > 0
                if use_fragment_mode:
                    self.logger.info(
                        f"KR registration switched to fragment mode, rows={rows_count}, "
                        f"status={fragment.get('status')}"
                    )

            if rows_count == 0:
                diagnostics = await self._collect_debug_diagnostics(page)
                diagnostics["fragment_total_count"] = _extract_total_count_from_text(first_fragment_text)
                self.logger.warning(f"KR registration search returned 0 rows: {diagnostics}")
                await self._write_debug_snapshot(page)
                return

            total_count = (
                _extract_total_count_from_text(first_fragment_text)
                if use_fragment_mode
                else await self._extract_total_count(page)
            )
            page_size = max(1, rows_count)
            max_pages = max(1, ceil(self.max_items / page_size))
            if total_count:
                max_pages = min(max_pages, ceil(total_count / page_size))
            else:
                pager_pages = (
                    _extract_pager_pages_from_text(first_fragment_text)
                    if use_fragment_mode
                    else await self._extract_pager_pages(page)
                )
                if pager_pages:
                    max_pages = min(max_pages, pager_pages)

            self.logger.info(
                f"KR registration total={total_count or 'unknown'}, page_size={page_size}, "
                f"max_pages={max_pages}, max_items={self.max_items}, keyword='{self.keyword}'"
            )

            for page_num in range(1, max_pages + 1):
                if yielded >= self.max_items:
                    break

                if use_fragment_mode:
                    if page_num == 1:
                        rows = first_rows
                    else:
                        await page.evaluate("(p) => window.getList && window.getList(p)", page_num)
                        await page.wait_for_timeout(800)
                        payload = await self._get_search_payload(page)
                        payload = self._set_payload_page(payload, page_num)
                        fragment = await self._fetch_results_fragment(page, payload)
                        rows = self._extract_rows(Selector(text=fragment.get("text", "")))
                else:
                    if page_num > 1:
                        await self._goto_page(page, page_num, row_selector)
                        await self._wait_results_ready(page, timeout=30000)

                    html = await page.content()
                    sel = Selector(text=html)
                    rows = sel.css(row_selector)
                    if not rows:
                        rows = self._extract_rows(sel)

                self.logger.info(f"Parsing page {page_num}, rows={len(rows)}")
                if rows:
                    first_preview = _clean_text(rows[0].css("::text").getall())[:140]
                    self.logger.info(f"Page {page_num} first row preview: {first_preview}")

                page_yielded = 0
                for row in rows:
                    if yielded >= self.max_items:
                        break

                    cols = row.css("td")
                    if len(cols) < 3:
                        continue

                    cell_texts = [_clean_text(col.css("::text").getall()) for col in cols]
                    if not any(cell_texts):
                        continue

                    row_text = _clean_text(row.css("::text").getall())
                    if "조회 결과가 없습니다" in row_text:
                        continue

                    serial = cell_texts[0] if len(cell_texts) > 0 else ""
                    company = cell_texts[1] if len(cell_texts) > 1 else ""
                    product_name = cell_texts[2] if len(cell_texts) > 2 else ""
                    permit_no = cell_texts[3] if len(cell_texts) > 3 else ""
                    grade = cell_texts[4] if len(cell_texts) > 4 else ""
                    status = cell_texts[5] if len(cell_texts) > 5 else ""
                    if not product_name:
                        product_name = next(
                            (text for text in cell_texts if text and text not in {serial, company}),
                            "",
                        )

                    link = row.css("a::attr(href)").get() or ""
                    onclick = row.css("a::attr(onclick)").get() or ""
                    meddev_seq = (
                        row.attrib.get("data-meddevseq")
                        or row.css("a::attr(data-meddevseq)").get()
                        or row.css("*::attr(data-meddevseq)").get()
                        or _extract_meddev_seq_from_row_id(row.attrib.get("id"))
                        or ""
                    ).strip()
                    if not meddev_seq:
                        meddev_seq = _extract_meddev_seq(onclick)
                    meddev_seq = _normalize_meddev_seq(meddev_seq)

                    dedupe_key = (
                        meddev_seq
                        or permit_no
                        or "|".join([product_name, company, serial]).strip("|")
                        or f"page{page_num}-row{page_yielded + 1}"
                    )
                    if dedupe_key in seen_keys:
                        continue
                    seen_keys.add(dedupe_key)

                    title = product_name or permit_no or f"KR MFDS Registration #{serial or yielded + 1}"
                    if company and company not in title:
                        title = f"{title} ({company})"
                    if permit_no and permit_no not in title:
                        title = f"{title} [{permit_no}]"

                    publish_date = _extract_date(row_text) or crawled_at.strftime("%Y-%m-%d")
                    source_url = self._build_item_url(response.url, link, meddev_seq, permit_no, serial)
                    description = (
                        f"Permit: {permit_no or 'N/A'} | Company: {company or 'N/A'} | "
                        f"Class: {grade or 'N/A'} | Status: {status or 'N/A'} | "
                        f"Seq: {meddev_seq or serial or 'N/A'}"
                    )

                    item = NewsItem()
                    item["title"] = title[:255]
                    item["url"] = source_url
                    item["publish_date"] = publish_date
                    item["description"] = description[:1000]
                    item["summary"] = item["description"]
                    item["source"] = "KR_MFDS_REGISTRATION"
                    item["crawled_at"] = crawled_at.isoformat()

                    yielded += 1
                    page_yielded += 1
                    yield item

                if page_yielded == 0:
                    self.logger.info(f"No items yielded on page {page_num}, stop paging")
                    break

            self.logger.info(f"KR registration yielded items: {yielded}")
        except Exception as exc:
            self.logger.error(f"Playwright error: {exc}")
            try:
                await page.screenshot(path="kr_mfds_registration_error.png")
            except Exception:
                pass
        finally:
            await page.close()

    def _extract_rows(self, sel):
        selectors = [
            "tr[id^='itemTr_']",
            "tr[id*='itemTr']",
            "#searchResultList tr[id^='itemTr_']",
            "#searchResultList tr[id*='itemTr']",
            "tbody tr",
        ]
        for selector in selectors:
            rows = sel.css(selector)
            if rows:
                return rows
        return []

    async def _get_search_payload(self, page):
        payload = await page.evaluate(
            """() => {
                if (typeof window.excelParamMap === 'string' && window.excelParamMap.trim()) {
                    return window.excelParamMap;
                }
                const form = document.querySelector('#searchForm');
                if (!form) return '';
                return new URLSearchParams(new FormData(form)).toString();
            }"""
        )
        return payload or ""

    def _set_payload_page(self, payload, page_num):
        params = dict(parse_qsl(payload or "", keep_blank_values=True))
        params["tabGubun"] = params.get("tabGubun") or "1"
        params["pageNum"] = str(page_num)
        params["nowPageNum"] = str((page_num - 1) * 10 if page_num > 1 else 1)
        params["searchYn"] = "true" if page_num == 1 else ""
        params["searchOn"] = "Y"
        return urlencode(params, doseq=True)

    async def _fetch_results_fragment(self, page, payload):
        return await page.evaluate(
            """async (payload) => {
                try {
                    const resp = await fetch('/search/data/list', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
                            'X-Requested-With': 'XMLHttpRequest'
                        },
                        body: payload || '',
                        credentials: 'same-origin'
                    });
                    const text = await resp.text();
                    return { ok: resp.ok, status: resp.status, text };
                } catch (e) {
                    return {
                        ok: false,
                        status: 0,
                        text: '',
                        error: String(e && e.message ? e.message : e)
                    };
                }
            }""",
            payload or "",
        )

    async def _search_until_rows(self, page):
        strategies = [
            ("query2 + goSearch(1,1)", self.keyword, "query2", 1),
            ("query1 + goSearch(1)", self.keyword, "query1", 2),
            ("indty-only + goSearch(1,1)", "", "none", 1),
            ("indty-only + goSearch(1)", "", "none", 2),
            ("button.click()", self.keyword, "query2", 3),
            ("goSearch() with empty keyword", "", "none", 4),
        ]

        for label, keyword, target_field, mode in strategies:
            await self._prepare_search_form(page, keyword, target_field)
            search_state = await page.evaluate(
                """() => ({
                    query1: (document.querySelector('#query1') || {}).value || '',
                    query2: (document.querySelector('#query2') || {}).value || '',
                    indtyCd: (document.querySelector('#indtyCd') || {}).value || '',
                    tabGubun: (window.tabGubun || ''),
                })"""
            )
            triggered = await self._trigger_search(page, mode)
            if not triggered:
                self.logger.info(
                    f"KR registration strategy skipped: {label}, state={search_state}"
                )
                continue

            await self._wait_results_ready(page, timeout=25000)
            row_selector, rows = await self._resolve_row_selector(page)
            no_results = await self._has_no_results_text(page)
            self.logger.info(
                f"KR registration strategy={label}, keyword='{keyword}', target={target_field}, "
                f"row_selector={row_selector}, rows={rows}, no_results={no_results}, state={search_state}"
            )

            if rows > 0:
                return row_selector, rows

        row_selector, rows = await self._resolve_row_selector(page)
        return row_selector, rows

    async def _prepare_search_form(self, page, keyword, target_field):
        await page.evaluate(
            """([keyword, targetField]) => {
                const clearIds = [
                    '#query1', '#query2', '#udidiCode', '#itemNoFullname', '#entpName', '#mdentpPrmno',
                    '#mnfacrNm', '#typeName', '#brandName', '#rcprslryCdInptvl', '#mdClsfNo', '#itemName',
                    '#prdlPrmDtFrom', '#prdlPrmDtTo', '#validDateFrom', '#validDateTo'
                ];
                clearIds.forEach((selector) => {
                    const el = document.querySelector(selector);
                    if (!el || el.disabled) return;
                    el.value = '';
                    el.dispatchEvent(new Event('input', { bubbles: true }));
                    el.dispatchEvent(new Event('change', { bubbles: true }));
                });

                let keywordInput = null;
                if (targetField === 'query1') {
                    keywordInput = document.querySelector('#query1');
                } else if (targetField === 'query2') {
                    keywordInput = document.querySelector('#query2');
                }
                if (keywordInput) {
                    keywordInput.value = keyword;
                    keywordInput.dispatchEvent(new Event('input', { bubbles: true }));
                    keywordInput.dispatchEvent(new Event('change', { bubbles: true }));
                }

                const categorySelect = document.querySelector('#indtyCd, select[name="indtyCd"]');
                if (categorySelect && categorySelect.options) {
                    const values = Array.from(categorySelect.options)
                        .map((opt) => String(opt.value || '').trim())
                        .filter(Boolean);
                    const preferred = values.find((value) => !value.includes('|'));
                    if (preferred) {
                        categorySelect.value = preferred;
                        categorySelect.dispatchEvent(new Event('change', { bubbles: true }));
                    }
                }

                const grade = document.querySelector('#grade');
                if (grade) grade.value = '0';
                const itemState = document.querySelector('#itemState');
                if (itemState) itemState.value = '';

                window.tabGubun = '1';
                const tabInput = document.querySelector('#searchForm #tabGubun');
                if (tabInput) {
                    tabInput.value = '1';
                }
            }""",
            [keyword, target_field],
        )

    async def _trigger_search(self, page, mode):
        return await page.evaluate(
            """(mode) => {
                try {
                    if (typeof window.goSearch === 'function') {
                        if (mode === 1) {
                            return window.goSearch(1, 1) !== false;
                        }
                        if (mode === 2) {
                            return window.goSearch(1) !== false;
                        }
                        if (mode === 4) {
                            return window.goSearch() !== false;
                        }
                    }

                    if (mode === 3) {
                        const btn = document.querySelector(
                            '.btn_search, button[onclick*="goSearch"], input[alt="검색"]'
                        );
                        if (btn) {
                            btn.click();
                            return true;
                        }
                    }
                } catch (e) {
                    return false;
                }
                return false;
            }""",
            mode,
        )

    async def _wait_results_ready(self, page, timeout=60000):
        await page.wait_for_function(
            """() => {
                const list = document.querySelector('#searchResultList');
                if (!list) {
                    return false;
                }

                const dataRows = list.querySelectorAll(
                    'tr[id^="itemTr_"], tr[id*="itemTr"]'
                );
                if (dataRows.length > 0) {
                    return true;
                }

                const txt = (list.innerText || '').trim();
                return txt.includes('조회 결과가 없습니다');
            }""",
            timeout=timeout,
        )
        await page.wait_for_timeout(700)

    async def _resolve_row_selector(self, page):
        candidates = [
            "#searchResultList tr[id^='itemTr_']",
            "#searchResultList tr[id*='itemTr']",
            "#searchResultList table tbody tr",
            "#searchResultList tbody tr",
            "tr[id^='itemTr_']",
            "tr[id*='itemTr']",
            ".tbl_list tbody tr",
            "table tbody tr",
        ]
        for selector in candidates:
            count = await self._count_valid_rows(page, selector)
            if count > 0:
                return selector, count
        return candidates[0], 0

    async def _count_valid_rows(self, page, selector):
        return await page.evaluate(
            """(selector) => {
                const rows = Array.from(document.querySelectorAll(selector));
                return rows.filter((row) => {
                    const text = (row.innerText || '').trim();
                    if (!text) return false;
                    if (text.includes('조회 결과가 없습니다')) return false;
                    if (row.querySelectorAll('th').length > 0) return false;
                    if (row.querySelectorAll('td').length < 3) return false;
                    const hasDetailLink = !!row.querySelector('a[onclick*="itemDetail"], a[href*="item"]');
                    const hasRowKey = !!(row.id && row.id.includes('itemTr')) || !!row.getAttribute('data-meddevseq');
                    return hasDetailLink || hasRowKey;
                }).length;
            }""",
            selector,
        )

    async def _has_no_results_text(self, page):
        return await page.evaluate(
            """() => {
                const nodes = [
                    ...document.querySelectorAll('#searchResultList, .search_result, .tbl_list, body')
                ];
                return nodes.some((node) =>
                    String(node.innerText || '').includes('조회 결과가 없습니다')
                );
            }"""
        )

    async def _extract_total_count(self, page):
        texts = await page.locator("p, span, div").all_inner_texts()
        for text in texts:
            match = re.search(r"총\s*([\d,]+)\s*건", text)
            if match:
                return int(match.group(1).replace(",", ""))
        return None

    async def _extract_pager_pages(self, page):
        numbers = await page.evaluate(
            """() => {
                const pages = new Set();
                document.querySelectorAll('a[onclick*="getList("]').forEach((el) => {
                    const onclick = el.getAttribute('onclick') || '';
                    const m = onclick.match(/getList\\((\\d+)\\)/);
                    if (m) {
                        pages.add(Number(m[1]));
                    }
                });
                return Array.from(pages).sort((a, b) => a - b);
            }"""
        )
        if not numbers:
            return None
        return max(numbers)

    async def _goto_page(self, page, page_num, row_selector):
        old_key = await page.evaluate(
            """(selector) => {
                const row = document.querySelector(selector);
                if (!row) {
                    return '';
                }
                return (
                    row.getAttribute('data-meddevseq') ||
                    row.id ||
                    (row.textContent || '').trim().slice(0, 80)
                );
            }""",
            row_selector,
        )
        old_list_html = await page.evaluate(
            "() => (document.querySelector('#searchResultList') || {}).innerHTML || ''"
        )
        await page.evaluate("(p) => window.getList && window.getList(p)", page_num)
        try:
            await page.wait_for_function(
                """(oldHtml) => {
                    const list = document.querySelector('#searchResultList');
                    if (!list) return false;
                    return (list.innerHTML || '') !== oldHtml;
                }""",
                old_list_html,
                timeout=30000,
            )
        except Exception:
            self.logger.info(f"KR registration page {page_num} list HTML did not change")
        try:
            await page.wait_for_function(
                """(expectedPage) => {
                    const pageInput = document.querySelector('#searchResultList #pageNum');
                    return pageInput && String(pageInput.value || '') === String(expectedPage);
                }""",
                page_num,
                timeout=15000,
            )
        except Exception:
            pass

        try:
            await page.wait_for_function(
                """([selector, expectedSerial]) => {
                    const firstCell = document.querySelector(`${selector} td`);
                    if (!firstCell) {
                        return false;
                    }
                    return (firstCell.textContent || '').trim() === expectedSerial;
                }""",
                [row_selector, str((page_num - 1) * 10 + 1)],
                timeout=20000,
            )
            await page.wait_for_timeout(500)
            return
        except Exception:
            pass

        try:
            await page.wait_for_function(
                """([selector, previousKey]) => {
                    const row = document.querySelector(selector);
                    if (!row) {
                        const list = document.querySelector('#searchResultList');
                        return !!list && (list.innerText || '').includes('조회 결과가 없습니다');
                    }
                    const currentKey = (
                        row.getAttribute('data-meddevseq') ||
                        row.id ||
                        (row.textContent || '').trim().slice(0, 80)
                    );
                    return currentKey !== previousKey;
                }""",
                [row_selector, old_key],
                timeout=20000,
            )
        except Exception:
            await page.wait_for_timeout(2000)

    async def _collect_debug_diagnostics(self, page):
        return await page.evaluate(
            """() => {
                const candidates = [
                    "#searchResultList tr[id^='itemTr_']",
                    "#searchResultList tr[id*='itemTr']",
                    "#searchResultList tbody tr",
                    ".tbl_list tbody tr",
                    "table tbody tr"
                ];
                const counts = {};
                candidates.forEach((selector) => {
                    counts[selector] = document.querySelectorAll(selector).length;
                });
                return {
                    url: location.href,
                    hasGoSearch: typeof window.goSearch === 'function',
                    hasGetList: typeof window.getList === 'function',
                    iframeCount: document.querySelectorAll('iframe').length,
                    noResults: String(document.body.innerText || '').includes('조회 결과가 없습니다'),
                    counts
                };
            }"""
        )

    async def _write_debug_snapshot(self, page):
        try:
            html = await page.content()
            Path("kr_mfds_registration_debug.html").write_text(html, encoding="utf-8")
            await page.screenshot(path="kr_mfds_registration_debug.png", full_page=True)
        except Exception:
            pass

    def _build_item_url(self, base_url, link, meddev_seq, permit_no, serial):
        if link and not link.startswith("#"):
            return urljoin(base_url, link)
        if meddev_seq:
            return f"{self.start_urls[0]}?meddevseq={quote(str(meddev_seq))}"
        if permit_no:
            return f"{self.start_urls[0]}?permitNo={quote(str(permit_no))}"
        if serial:
            return f"{self.start_urls[0]}?row={quote(str(serial))}"
        return base_url


def _clean_text(parts):
    return re.sub(r"\s+", " ", "".join(parts)).strip()


def _extract_date(text):
    if not text:
        return ""
    match = re.search(r"\b(20\d{2})[./-](\d{1,2})[./-](\d{1,2})\b", text)
    if not match:
        return ""
    y, m, d = match.groups()
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def _extract_meddev_seq(onclick):
    if not onclick:
        return ""
    match = re.search(r"itemDetail\(\s*['\"]?([^,'\")]+)", onclick)
    if match:
        return match.group(1).strip()
    return ""


def _extract_meddev_seq_from_row_id(row_id):
    if not row_id:
        return ""
    match = re.search(r"itemTr[_-]?([A-Za-z0-9]+)", str(row_id))
    if match:
        return match.group(1).strip()
    return ""


def _normalize_meddev_seq(value):
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    if "this.getAttribute" in cleaned:
        return ""
    if cleaned.lower() in {"null", "undefined", "none"}:
        return ""
    return cleaned


def _extract_total_count_from_text(text):
    if not text:
        return None
    match = re.search(r"총\s*([\d,]+)\s*건", text)
    if not match:
        return None
    return int(match.group(1).replace(",", ""))


def _extract_pager_pages_from_text(text):
    if not text:
        return None
    pages = [int(num) for num in re.findall(r"getList\((\d+)\)", text)]
    if not pages:
        return None
    return max(pages)
