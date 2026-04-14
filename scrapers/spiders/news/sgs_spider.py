import scrapy
import json
from scrapers.items import NewsItem
from datetime import datetime


class SgsSpider(scrapy.Spider):
    name = "sgs"
    allowed_domains = ["sgs.com"]

    # API Configuration
    api_url = "https://www.sgs.com/api/filtered-list/post"
    datasource_id = "{DF7BF6A2-7652-4D3C-9AAE-424DEEA6A2A5}"

    custom_settings = {
        "USER_AGENT": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_DELAY": 0.5,  # Speed up as requested
        "COOKIES_ENABLED": True,
    }

    def __init__(self, keywords=None, max_items=100, *args, **kwargs):
        super(SgsSpider, self).__init__(*args, **kwargs)
        self.crawled_count = 0
        self.keywords = keywords
        try:
            self.max_records = max(1, int(max_items))
        except (TypeError, ValueError):
            self.max_records = 100

    def _keyword_list(self):
        if not self.keywords:
            return []
        return [k.strip().lower() for k in self.keywords.split(",") if k.strip()]

    def _matches_keywords(self, *texts):
        keyword_list = self._keyword_list()
        if not keyword_list:
            return True
        haystack = " ".join(t for t in texts if t).lower()
        return any(kw in haystack for kw in keyword_list)

    def start_requests(self):
        # Support comma-separated keywords
        if self.keywords:
            keyword_list = [k.strip() for k in self.keywords.split(",") if k.strip()]
            for kw in keyword_list:
                yield self._build_request(page=1, keyword=kw)
        else:
            yield self._build_request(page=1, keyword="")

    def _build_request(self, page, keyword=""):
        payload = {
            "filters": [],
            "language": "en",
            "pageNumber": page,
            "searchKey": keyword,
            "datasourceId": self.datasource_id,
            "type": "knowledge-center",
        }
        return scrapy.Request(
            self.api_url,
            method="POST",
            body=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            callback=self.parse,
            meta={"page": page, "keyword": keyword},
        )

    def parse(self, response):
        try:
            data = response.json()
        except json.JSONDecodeError:
            self.logger.error(f"Failed to decode JSON from {response.url}")
            return

        # Items are usually in 'items' or 'results'
        items = data.get("items", []) or data.get("results", [])

        if not items:
            self.logger.info(f"No items found on page {response.meta['page']}")
            return

        for entry in items:
            if self.crawled_count >= self.max_records:
                self.logger.info(f"Reached max_items limit ({self.max_records})")
                return

            item = NewsItem()
            item["source"] = "SGS"
            item["crawled_at"] = datetime.now().isoformat()

            # Extract fields from Sitecore JSON structure
            # Title
            headline = entry.get("headline", {})
            item["title"] = headline.get("value")

            # URL
            cta = entry.get("cta", {})
            cta_val = cta.get("value", {})
            href = cta_val.get("href")
            if href:
                item["url"] = response.urljoin(href)
            else:
                continue

            # Date
            date_field = entry.get("date", {})
            item["publish_date"] = date_field.get("value")

            # Summary (Description)
            desc_field = entry.get("description", {})
            item["summary"] = desc_field.get("value")

            if not self._matches_keywords(item["title"], item.get("summary")):
                continue

            self.crawled_count += 1
            yield response.follow(
                item["url"], self.parse_detail, cb_kwargs={"item": item}
            )

        # Pagination: If we haven't hit the limit and found items, check next page
        # Note: If page yielded fewer items than page_size (10), maybe we are at end,
        # but the API might just be sparse. Safe to try next page if we need more items.
        if self.crawled_count < self.max_records:
            next_page = response.meta["page"] + 1
            # Hard safety limit 50 pages to prevent infinite loops if something goes wrong
            if next_page <= 50:
                yield self._build_request(
                    next_page, response.meta.get("keyword", "")
                )

    def parse_detail(self, response, item):
        content = ""

        # Strategy 1: CSS Selectors (Prioritize this as it handles formatting better)
        selectors = [
            "div.a-rich-text-item__holder",
            ".RichTextItem_a-rich-text-item__holder__vY1sa",
            "div.sgs-richtext",
            "div.article-body",
            '//div[contains(@class, "rich-text")]',
            "article",
        ]

        for sel in selectors:
            try:
                nodes = response.css(sel)
                if not nodes:
                    nodes = response.xpath(sel)

                if nodes:
                    # Get all text from all matching nodes (often multiple blocks)
                    text_parts = []
                    for node in nodes:
                        # Extract text, join, clean
                        t = " ".join(node.css("*::text").getall()).strip()
                        if len(t) > 20:
                            text_parts.append(t)

                    if text_parts:
                        content = "\\n\\n".join(text_parts)
                        break
            except Exception:
                continue

        # Strategy 2: JSON Extraction (Fallback)
        if not content or len(content) < 50:
            next_data = response.css("script#__NEXT_DATA__::text").get()
            if next_data:
                try:
                    data = json.loads(next_data)
                    # Helper to find large text blocks
                    search_keys = ["text", "value", "content", "body"]
                    found_texts = []

                    def recursive_find(obj):
                        if isinstance(obj, dict):
                            # Sitecore structure often has fields -> text -> value
                            if (
                                "value" in obj
                                and isinstance(obj["value"], str)
                                and len(obj["value"]) > 200
                            ):
                                found_texts.append(obj["value"])
                            for _, v in obj.items():
                                recursive_find(v)
                        elif isinstance(obj, list):
                            for v in obj:
                                recursive_find(v)

                    recursive_find(data.get("props", {}))
                    # Sort by length to likely get main article
                    found_texts.sort(key=len, reverse=True)
                    if found_texts:
                        # Use the longest text block found, assuming it's the article
                        # Or join top 3 if fragmented
                        content = "\\n\\n".join(found_texts[:3])
                except Exception as e:
                    self.logger.warning(f"Failed to parse Next.js data: {e}")

        # Final Cleanup
        # Remove HTML tags if JSON extraction returned HTML strings (likely)
        if content and "<" in content and ">" in content:
            import re

            content = re.sub(r"<[^>]+>", " ", content)
            content = re.sub(r"\\s+", " ", content).strip()

        item["content"] = content

        # summary extraction: prioritize meta description from detail page
        meta_summary = (
            response.xpath('//meta[@name="description"]/@content').get()
            or response.xpath('//meta[@property="og:description"]/@content').get()
        )

        if meta_summary and len(meta_summary.strip()) > 10:
            item["summary"] = meta_summary.strip()
        elif not item.get("summary"):
            # If no meta desc and no list-summary, use first part of content
            item["summary"] = content[:200] + "..." if content else ""

        if self._matches_keywords(
            item.get("title"), item.get("summary"), item.get("content")
        ):
            yield item
