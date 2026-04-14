import scrapy
from scrapers.items import NewsItem
from datetime import datetime
from scrapy.exceptions import CloseSpider


class NtekSpider(scrapy.Spider):
    name = "ntek"
    allowed_domains = ["ntek.org.cn"]

    def __init__(self, keywords=None, max_items=100, *args, **kwargs):
        super(NtekSpider, self).__init__(*args, **kwargs)
        self.keywords = keywords
        try:
            self.max_items = max(1, int(max_items))
        except (TypeError, ValueError):
            self.max_items = 100
        self.items_collected = 0

    def start_requests(self):
        # Start with Page 1
        yield scrapy.Request(
            "https://www.ntek.org.cn/zixun.html", callback=self.parse, meta={"page": 1}
        )

    def parse(self, response):
        self.logger.info(
            f"Parsing listing page: {response.url} (Collected: {self.items_collected})"
        )

        # Select articles
        articles = response.css("ul.list-down li")
        if not articles:
            articles = response.css(".list-bottom li")

        if not articles:
            self.logger.info("No articles found on this page.")
            return

        for article in articles:
            if self.items_collected >= self.max_items:
                self.logger.info(f"Reached max_items limit ({self.max_items})")
                return

            # Extract basic info
            title = article.css("h4::text").get()
            url = response.urljoin(article.css("a::attr(href)").get())

            # Date Extraction
            day = article.css(".time font::text").get()
            ym_parts = article.css(".time::text").getall()
            ym = "".join(ym_parts).strip()

            if day and ym:
                date_str = f"{ym}-{day.strip()}"
            elif ym:
                date_str = ym
            else:
                date_str = day

            title = title.strip() if title else None

            if not title or not url:
                continue

            # Keyword Filtering (Client-side)
            # Since NTEK has no obvious search API, we filter by title here.
            # Support comma-separated OR logic
            if self.keywords:
                keyword_list = [
                    k.strip().lower() for k in self.keywords.split(",") if k.strip()
                ]
                # If no keywords remain, skip filtering? Or match all? Match all is safer if empty.
                if keyword_list:
                    title_lower = title.lower()
                    # Check if ANY keyword is in title (OR logic)
                    if not any(kw in title_lower for kw in keyword_list):
                        continue

            # Create partial item
            item = NewsItem()
            item["title"] = title
            item["url"] = url
            item["publish_date"] = date_str
            item["source"] = "NTEK"
            item["crawled_at"] = datetime.now().isoformat()

            # Follow detail page
            self.items_collected += 1
            yield scrapy.Request(
                url, callback=self.parse_detail, cb_kwargs={"item": item}
            )

        # Pagination: Sequential requests to ensure limit is respected
        if self.items_collected < self.max_items:
            current_page = response.meta.get("page", 1)
            next_page = current_page + 1

            # Safety cap of 50 pages
            if next_page <= 50:
                next_url = f"https://www.ntek.org.cn/zixun-13-{next_page}.html"
                self.logger.info(f"Yielding next page: {next_url}")
                yield scrapy.Request(
                    next_url, callback=self.parse, meta={"page": next_page}
                )

    def parse_detail(self, response, item):
        self.logger.info(f"Parsing detail: {response.url}")

        # 1. Content Extraction
        # Try different content selectors typical for this site's template
        # Usually .show_content, .news_content, or similar
        content_sel = (
            response.css(".show_content")
            or response.css(".news-content")
            or response.css(".article-body")
            or response.css(".detailCont")
        )

        content = ""
        if content_sel:
            # Get all paragraph text
            content = " ".join(content_sel.css("*::text").getall()).strip()

        # Fallback if specific classes fail: try generic main block
        if not content:
            # Heuristic: Find div with most p tags
            candidates = response.css("div")
            best_cand = None
            max_p = 0
            for div in candidates:
                p_count = len(div.css("p"))
                if p_count > max_p:
                    max_p = p_count
                    best_cand = div

            if best_cand:
                content = " ".join(best_cand.css("*::text").getall()).strip()

        # Clean content
        import re

        content = re.sub(r"\\s+", " ", content).strip()
        item["content"] = content

        # 2. Description/Summary
        # Prefer meta description, else first 200 chars of content
        meta_desc = response.xpath('//meta[@name="description"]/@content').get()
        if meta_desc:
            item["description"] = meta_desc.strip()
        else:
            item["description"] = content[:200] + "..." if content else ""

        item["summary"] = item[
            "description"
        ]  # Ensure summary is populated for list view

        # 3. Date Fallback
        if not item.get("publish_date"):
            # Try to find date in detail page
            # Common pattern for NTEK detail: .info_text or similar
            date_text = (
                response.css(".info_text::text").get()
                or response.css(".time::text").get()
            )
            # Text often "发布时间：2023-01-01 ..."
            if date_text:
                import re

                # Find YYYY-MM-DD pattern
                match = re.search(r"(\d{4}-\d{2}-\d{2})", date_text)
                if match:
                    item["publish_date"] = match.group(1)

        yield item
