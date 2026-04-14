from datetime import datetime

import scrapy

from scrapers.items import NewsItem


class NmpaSpider(scrapy.Spider):
    name = "cn_nmpa"
    allowed_domains = ["nmpa.gov.cn", "www.nmpa.gov.cn"]

    start_urls = ["https://www.nmpa.gov.cn/datasearch/home-index.html#category=ylqx"]

    # 境内医疗器械（注册）
    item_id = "ff80808183cad7500183cb66fe690285"

    handle_httpstatus_list = [400, 403, 404, 412, 500, 502]

    def __init__(
        self,
        max_items=50,
        page_size=25,
        max_pages=None,
        search_value="医疗器械",
        detail_lookup=1,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.max_items = max(1, int(max_items))
        self.page_size = max(1, min(50, int(page_size)))
        if max_pages in (None, "", "0"):
            self.max_pages = None
        else:
            self.max_pages = max(1, int(max_pages))
        self.search_value = (search_value or "医疗器械").strip()
        self.detail_lookup = str(detail_lookup).strip() not in {"0", "false", "False"}

    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(
                url,
                errback=self.errback_close,
                meta={
                    "playwright": True,
                    "playwright_include_page": True,
                    "playwright_page_goto_kwargs": {
                        "wait_until": "domcontentloaded",
                        "timeout": 120000,
                    },
                    "handle_httpstatus_list": self.handle_httpstatus_list,
                    "playwright_context_kwargs": {
                        "ignore_https_errors": True,
                        "viewport": {"width": 1280, "height": 800},
                    },
                },
            )

    async def errback_close(self, failure):
        page = failure.request.meta.get("playwright_page")
        if page:
            await page.close()
        self.logger.error(f"Request failed: {failure}")

    async def _query_list(self, page, page_num):
        return await page.evaluate(
            """
            async ({ itemId, pageNum, pageSize, searchValue }) => {
                if (!window.api || !window.api.queryList) {
                    return { __error: "api_not_ready" };
                }

                // Try native site helper first.
                try {
                    if (window.pajax && typeof window.pajax.hasTokenGet === "function") {
                        const result = await window.pajax.hasTokenGet(window.api.queryList, {
                            itemId,
                            isSenior: "N",
                            searchValue,
                            pageNum,
                            pageSize
                        });
                        if (result && result.data) {
                            return result.data;
                        }
                    }
                } catch (err) {}

                // Fallback: build signed request manually in page context.
                try {
                    const params = {
                        itemId,
                        isSenior: "N",
                        searchValue,
                        pageNum,
                        pageSize
                    };

                    const token = (typeof getLoginToken === "function" ? (getLoginToken() || "") : "");
                    const timestamp = (window.pajax && typeof window.pajax.getdate === "function")
                        ? window.pajax.getdate()
                        : Date.now();
                    params.timestamp = timestamp;

                    const signPayload = (typeof getSign === "function")
                        ? getSign(params)
                        : "";
                    const sign = (typeof jsonMD5ToStr === "function")
                        ? jsonMD5ToStr(signPayload)
                        : "";

                    const qs = new URLSearchParams(params).toString();
                    const reqUrl = `${window.api.queryList}?${qs}`;
                    const resp = await fetch(reqUrl, {
                        method: "GET",
                        headers: {
                            token: String(token || ""),
                            timestamp: String(timestamp),
                            sign: String(sign || "")
                        },
                        credentials: "include"
                    });

                    const raw = await resp.text();
                    try {
                        return JSON.parse(raw);
                    } catch (e) {
                        return {
                            __error: "fallback_non_json",
                            __status: resp.status,
                            __body: raw.slice(0, 500)
                        };
                    }
                } catch (err) {
                    return {
                        __error: "fallback_failed",
                        __message: String(err && err.message ? err.message : err)
                    };
                }
            }
            """,
            {
                "itemId": self.item_id,
                "pageNum": page_num,
                "pageSize": self.page_size,
                "searchValue": self.search_value,
            },
        )

    async def _query_detail(self, page, record_id):
        return await page.evaluate(
            """
            async ({ id, itemId }) => {
                if (!window.api || !window.api.queryDetail) {
                    return { __error: "detail_api_not_ready" };
                }

                try {
                    if (window.pajax && typeof window.pajax.hasTokenGet === "function") {
                        const result = await window.pajax.hasTokenGet(window.api.queryDetail, {
                            id,
                            itemId
                        });
                        if (result && result.data) {
                            return result.data;
                        }
                    }
                } catch (err) {}

                try {
                    const params = { id, itemId };
                    const token = (typeof getLoginToken === "function" ? (getLoginToken() || "") : "");
                    const timestamp = (window.pajax && typeof window.pajax.getdate === "function")
                        ? window.pajax.getdate()
                        : Date.now();
                    params.timestamp = timestamp;

                    const signPayload = (typeof getSign === "function")
                        ? getSign(params)
                        : "";
                    const sign = (typeof jsonMD5ToStr === "function")
                        ? jsonMD5ToStr(signPayload)
                        : "";

                    const qs = new URLSearchParams(params).toString();
                    const reqUrl = `${window.api.queryDetail}?${qs}`;
                    const resp = await fetch(reqUrl, {
                        method: "GET",
                        headers: {
                            token: String(token || ""),
                            timestamp: String(timestamp),
                            sign: String(sign || "")
                        },
                        credentials: "include"
                    });
                    const raw = await resp.text();
                    try {
                        return JSON.parse(raw);
                    } catch (e) {
                        return { __error: "detail_non_json", __status: resp.status };
                    }
                } catch (err) {
                    return {
                        __error: "detail_fallback_failed",
                        __message: String(err && err.message ? err.message : err)
                    };
                }
            }
            """,
            {"id": record_id, "itemId": self.item_id},
        )

    @staticmethod
    def _build_detail_url(record_id, item_id):
        # Direct detail links (other-info.html?nmpa=...) are frequently blocked
        # outside an active NMPA session. Open the searchable result page instead.
        base = (
            "https://www.nmpa.gov.cn/datasearch/search-result.html"
            "?nmpaType=NMPA_DATA"
        )
        if item_id:
            base = f"{base}&nmpaItem={item_id}"
        if record_id:
            return f"{base}&recordId={record_id}"
        return base

    @staticmethod
    def _extract_record_id(record):
        return (
            record.get("id")
            or record.get("ID")
            or record.get("f3")
            or record.get("nmpa_dk")
            or record.get("NMPA_DK")
        )

    @staticmethod
    def _normalize_detail(detail_payload):
        if not isinstance(detail_payload, dict):
            return {}
        if detail_payload.get("__error"):
            return {}
        if "code" in detail_payload:
            if str(detail_payload.get("code")) != "200":
                return {}
            data_obj = detail_payload.get("data")
            if isinstance(data_obj, dict):
                if isinstance(data_obj.get("detail"), dict):
                    return data_obj.get("detail")
                return data_obj
            if isinstance(data_obj, list) and data_obj and isinstance(data_obj[0], dict):
                return data_obj[0]
            return {}
        return detail_payload

    async def parse(self, response):
        page = response.meta["playwright_page"]
        crawled_at = datetime.now()

        try:
            await page.wait_for_function(
                "() => window.pajax && window.api && window.api.queryList",
                timeout=60000,
            )
        except Exception as exc:
            self.logger.error(f"NMPA page scripts not ready: {exc}")
            await page.close()
            return

        first_page = await self._query_list(page, 1)
        if not first_page:
            self.logger.error("NMPA queryList returned empty response")
            await page.close()
            return
        if first_page.get("__error"):
            self.logger.error(f"NMPA queryList error: {first_page}")
            await page.close()
            return

        code = str(first_page.get("code", ""))
        data = first_page.get("data") or {}
        if code != "200":
            self.logger.error(f"NMPA queryList non-200 code: {code}, payload={first_page}")
            await page.close()
            return

        total = int(data.get("total") or 0)
        total_pages = (total + self.page_size - 1) // self.page_size if total else 1
        first_page_rows = data.get("list") or []
        effective_page_size = max(1, len(first_page_rows) or self.page_size)
        pages_by_limit = (self.max_items + effective_page_size - 1) // effective_page_size

        pages_to_crawl = min(total_pages, pages_by_limit)
        if self.max_pages is not None:
            pages_to_crawl = min(pages_to_crawl, self.max_pages)

        self.logger.info(
            "NMPA list ready: "
            f"total={total}, requested_page_size={self.page_size}, "
            f"effective_page_size={effective_page_size}, pages={pages_to_crawl}"
        )

        yielded = 0
        pending_pages = [first_page_rows]

        for page_num in range(2, pages_to_crawl + 1):
            result = await self._query_list(page, page_num)
            if not result or result.get("__error"):
                self.logger.warning(
                    f"NMPA page {page_num} query failed: {result.get('__error') if result else 'empty'}"
                )
                break
            if str(result.get("code", "")) != "200":
                self.logger.warning(f"NMPA page {page_num} returned code={result.get('code')}")
                break
            pending_pages.append((result.get("data") or {}).get("list") or [])

        for rows in pending_pages:
            for row in rows:
                reg_no = (row.get("f0") or "").strip()
                registrant = (row.get("f1") or "").strip()
                product_name = (row.get("f2") or "").strip()
                approve_date = (row.get("f14") or "").strip()
                effective_date = (row.get("f15") or "").strip()
                expiry_date = (row.get("f16") or "").strip()
                record_id = self._extract_record_id(row)

                # List API often omits date fields; query detail to enrich publish_date.
                if self.detail_lookup and record_id and not (approve_date or effective_date):
                    detail_payload = await self._query_detail(page, record_id)
                    detail_data = self._normalize_detail(detail_payload)
                    approve_date = approve_date or (detail_data.get("f14") or "").strip()
                    effective_date = effective_date or (detail_data.get("f15") or "").strip()
                    expiry_date = expiry_date or (detail_data.get("f16") or "").strip()
                    registrant = registrant or (detail_data.get("f1") or "").strip()
                    product_name = product_name or (detail_data.get("f4") or "").strip()

                if not (reg_no or product_name or registrant):
                    continue

                item = NewsItem()
                title_core = product_name or reg_no or "NMPA 医疗器械注册信息"
                if reg_no:
                    item["title"] = f"{title_core} | 注册证: {reg_no}"
                else:
                    item["title"] = title_core

                publish_date = approve_date or effective_date or crawled_at.strftime("%Y-%m-%d")
                item["publish_date"] = publish_date

                detail_parts = []
                if reg_no:
                    detail_parts.append(f"注册证编号: {reg_no}")
                if registrant:
                    detail_parts.append(f"注册人: {registrant}")
                if product_name:
                    detail_parts.append(f"产品名称: {product_name}")
                if approve_date:
                    detail_parts.append(f"批准日期: {approve_date}")
                if effective_date:
                    detail_parts.append(f"生效日期: {effective_date}")
                if expiry_date:
                    detail_parts.append(f"有效期至: {expiry_date}")
                detail_text = " | ".join(detail_parts)
                item["description"] = detail_text
                item["summary"] = detail_text

                item["url"] = self._build_detail_url(record_id, self.item_id)
                item["source"] = "CN_NMPA"
                item["crawled_at"] = crawled_at.isoformat()

                yield item
                yielded += 1
                if yielded >= self.max_items:
                    await page.close()
                    return

        await page.close()
