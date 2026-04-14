import scrapy
import re
from scrapers.items import NewsItem
from datetime import datetime
from scrapy_playwright.page import PageMethod
from scrapy.selector import Selector


class EuEbtiSpider(scrapy.Spider):
    name = "eu_ebti"
    allowed_domains = ["ec.europa.eu"]

    # Use Playwright to handle potential JS rendering or session requirements
    base_url = "https://ec.europa.eu/taxation_customs/dds2/ebti/ebti_consultation.jsp?Lang=en&nomenc=9018&Expand=true"

    @staticmethod
    def _clean_text(value):
        if not value:
            return ""
        return re.sub(r"\s+", " ", value).strip()

    @staticmethod
    def _normalize_date(value):
        """Normalize date to YYYY-MM-DD when possible."""
        text = (value or "").strip()
        if not text:
            return ""
        for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y"):
            try:
                return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
        return text

    @staticmethod
    def _is_code(text):
        # EBTI nomenclature code often looks like 9018191000************
        if not text:
            return False
        t = text.replace(" ", "")
        if not re.fullmatch(r"[0-9*]{8,}", t):
            return False
        return sum(ch.isdigit() for ch in t) >= 8

    @staticmethod
    def _is_date(text):
        if not text:
            return False
        t = text.strip()
        return bool(
            re.fullmatch(r"\d{2}/\d{2}/\d{4}", t)
            or re.fullmatch(r"\d{4}-\d{2}-\d{2}", t)
            or re.fullmatch(r"\d{2}-\d{2}-\d{4}", t)
        )

    @staticmethod
    def _is_status(text):
        if not text:
            return False
        return text.strip().upper() in {"VALID", "INVALID", "EXPIRED", "REVOKED"}

    @staticmethod
    def _build_detail_url(reference, total_records="", view_type=""):
        context_path = "https://ec.europa.eu/taxation_customs/dds2/ebti"
        return (
            f"{context_path}/ebti_details.jsp?Lang=en&selectedReference=&reference={reference}"
            f"&refcountry=&valstartdate=&valstartdateto=&valenddate=&valenddateto="
            f"&suppldate=&nomenc=9018&nomencto=&keywordsearch=&excludekeywordsearch="
            f"&descript=&orderby=&totalRecords={total_records}&linkVal=&viewVal={view_type}"
            f"&keywordmatchrule=&specialkeyword=&excludespecialkeyword=&includeinvalid=false"
        )

    @staticmethod
    def _build_canonical_url(reference):
        """Stable + browser-openable URL for dedupe/upsert and UI click-through."""
        return (
            "https://ec.europa.eu/taxation_customs/dds2/ebti/ebti_details.jsp"
            f"?Lang=en&selectedReference=&reference={reference}"
            "&refcountry=&valstartdate=&valstartdateto=&valenddate=&valenddateto="
            "&suppldate=&nomenc=9018&nomencto=&keywordsearch=&excludekeywordsearch="
            "&descript=&orderby=&totalRecords=1&linkVal=&viewVal="
            "&keywordmatchrule=&specialkeyword=&excludespecialkeyword=&includeinvalid=false"
        )

    @staticmethod
    def _extract_detail_params(ref_link):
        """Parse javascript:openDetails(\"REF\",\"691\",\"\") href."""
        if not ref_link or "openDetails" not in ref_link:
            return None, None, None
        match = re.search(r'openDetails\("([^"]+)","([^"]*)","([^"]*)"\)', ref_link)
        if not match:
            return None, None, None
        return match.group(1), match.group(2), match.group(3)

    async def _fetch_goods_description(self, context, detail_url):
        """Open detail page in same browser context and extract 'Description of goods'."""
        detail_page = await context.new_page()
        try:
            await detail_page.goto(detail_url, wait_until="networkidle", timeout=45000)
            detail_html = await detail_page.content()
            detail_sel = Selector(text=detail_html)

            goods_desc_nodes = detail_sel.xpath(
                '//td[contains(normalize-space(.), "Description of goods")]'
                '/following-sibling::td[1]//text()[normalize-space()]'
            ).getall()
            goods_desc = self._clean_text(" ".join(goods_desc_nodes))
            return goods_desc
        except Exception as e:
            self.logger.debug(f"Failed to fetch detail page {detail_url}: {e}")
            return ""
        finally:
            await detail_page.close()

    def start_requests(self):
        yield scrapy.Request(
            self.base_url,
            meta={
                "playwright": True,
                "playwright_include_page": True,
                # Wait for *any* table, hopefully the results table
                "playwright_page_methods": [
                    PageMethod("wait_for_selector", "table", timeout=30000),
                ],
            },
        )

    async def parse(self, response):
        page = response.meta["playwright_page"]
        self.logger.info("Playwright page loaded.")

        # Take screenshot for debug
        await page.screenshot(path="eu_ebti_debug.png", full_page=True)

        # Get content from page directly to ensure we have the dynamic state
        content = await page.content()

        sel = Selector(text=content)

        tables = sel.css("table")
        self.logger.info(f"Total tables found via Page Content: {len(tables)}")

        # Prefer table that actually contains detail links.
        results_table = None
        best_score = 0
        for table in tables:
            score = len(table.css("a[href*='ebti_details.jsp']"))
            if score > best_score:
                best_score = score
                results_table = table

        if not results_table:
            for table in tables:
                header_text = "".join(table.css("th::text").extract()).lower()
                if "bti reference" in header_text or "nomenc" in header_text:
                    results_table = table
                    break

        if not results_table and len(tables) > 1:
            results_table = tables[1]

        if results_table:
            self.logger.info(
                f"Found results table with {len(results_table.css('tr'))} rows"
            )
            # Skip header row(s)
            rows = results_table.css("tr")[1:]

            for row in rows:
                cells = row.css("td")
                if len(cells) < 4:
                    continue

                # Check for link in first column
                ref_link = cells[0].css("a::attr(href)").get()
                ref_text = self._clean_text("".join(cells[0].css("::text").extract()))

                if not ref_text:
                    continue

                cell_texts = [
                    self._clean_text("".join(cell.css("::text").extract())) for cell in cells
                ]

                # Infer fields by content pattern instead of fixed index.
                code_text = next((t for t in cell_texts if self._is_code(t)), "")
                date_candidates = [t for t in cell_texts if self._is_date(t)]
                start_date = date_candidates[0] if date_candidates else ""
                end_date = date_candidates[1] if len(date_candidates) > 1 else ""
                status_text = next((t for t in cell_texts if self._is_status(t)), "")
                other_texts = [
                    t
                    for t in cell_texts
                    if t
                    and t != ref_text
                    and t != code_text
                    and t != start_date
                    and t != end_date
                    and t != status_text
                    and not re.fullmatch(r"\d{1,3}", t)
                ]
                desc_text = other_texts[0] if other_texts else ""

                item = NewsItem()
                title_parts = [f"EBTI {ref_text}"]
                if code_text:
                    title_parts.append(code_text)
                if status_text:
                    title_parts.append(status_text)
                item["title"] = " | ".join(title_parts)
                item["publish_date"] = self._normalize_date(start_date)

                desc_parts = [f"Ref: {ref_text}"]
                if code_text:
                    desc_parts.append(f"Code: {code_text}")
                if start_date:
                    desc_parts.append(f"Valid From: {start_date}")
                if end_date:
                    desc_parts.append(f"Valid To: {end_date}")
                if status_text:
                    desc_parts.append(f"Status: {status_text}")
                if desc_text:
                    desc_parts.append(desc_text)
                item["description"] = " | ".join(desc_parts)
                item["summary"] = item["description"]

                detail_url = ""
                if ref_link:
                    # Handle javascript links if needed, but often Playwright renders real hrefs if available
                    # If it's javascript:openDetails... we might need to rely on the constructed URL pattern
                    # Pattern: ebti_details.jsp?Lang=en&ref={ref_text}
                    if "javascript" in ref_link:
                        detail_ref, total_records, view_type = self._extract_detail_params(
                            ref_link
                        )
                        if detail_ref:
                            detail_url = self._build_detail_url(
                                detail_ref, total_records or "", view_type or ""
                            )
                            item["url"] = self._build_canonical_url(detail_ref)
                        else:
                            detail_url = self._build_canonical_url(ref_text)
                            item["url"] = detail_url
                    else:
                        detail_url = response.urljoin(ref_link)
                        item["url"] = self._build_canonical_url(ref_text)
                else:
                    item["url"] = response.url

                # Enrich with detail-page goods description for readable title/summary.
                goods_desc = ""
                target_detail_url = detail_url or item["url"]
                if target_detail_url and "ebti_details.jsp" in target_detail_url:
                    goods_desc = await self._fetch_goods_description(
                        page.context, target_detail_url
                    )

                if goods_desc:
                    item["title"] = f"{goods_desc[:95]} ({ref_text})"
                    item["summary"] = goods_desc[:500]
                    desc_parts.append(f"Goods: {goods_desc[:300]}")
                    item["description"] = " | ".join(desc_parts)

                item["source"] = "EU_EBTI_CUSTOMS"
                item["crawled_at"] = datetime.now().isoformat()

                yield item
        else:
            self.logger.warning("Could not identify results table.")
            # Debug: print table count
            self.logger.info(f"Total tables found: {len(tables)}")

        await page.close()
