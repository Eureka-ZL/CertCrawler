import scrapy
from scrapers.items import NewsItem
from datetime import datetime
from scrapy.exceptions import CloseSpider
from urllib.parse import urlencode
from urllib.parse import urlparse


class UlSpider(scrapy.Spider):
    name = "ul"
    allowed_domains = ["taiwan.ul.com"]

    def __init__(self, keywords=None, max_items=100, *args, **kwargs):
        super(UlSpider, self).__init__(*args, **kwargs)
        self.keywords = keywords
        try:
            self.max_items = max(1, int(max_items))
        except (TypeError, ValueError):
            self.max_items = 100
        self.items_collected = 0

        if self.keywords:
            # Support comma-separated keywords (e.g. "medical device, certification")
            # We create a search URL for each keyword.
            keyword_list = [k.strip() for k in self.keywords.split(",") if k.strip()]
            self.start_urls = [
                f"https://taiwan.ul.com/?{urlencode({'s': k})}" for k in keyword_list
            ]
        else:
            self.start_urls = ["https://taiwan.ul.com/news/"]

    def _extract_next_page(self, response):
        next_page = response.xpath(
            "//a[contains(translate(normalize-space(text()), 'NEXT', 'next'), 'next')]/@href"
        ).get()
        if not next_page:
            next_page = response.css("a.next::attr(href)").get()
        if not next_page:
            next_page = response.css(".nav-links a.next.page-numbers::attr(href)").get()
        return next_page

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

    def _is_valid_news_url(self, url):
        if not url:
            return False
        path = urlparse(url).path or ""
        return path.startswith("/news/")

    def parse(self, response):
        self.logger.info(f"Parsing page: {response.url}")

        # The page has a flat structure where date comes before title.
        # We iterate over the dates (.article-subtitle) and find the corresponding title immediately after.
        dates = response.css(".article-subtitle")

        if not dates:
            self.logger.info(
                "No dates found (.article-subtitle). Trying fallback for search results layout (h3/h5 titles)."
            )
            # Search results often appear as h3 or h5 with 'entry-title' or similar, or just headers with links.
            # Based on inspection: search results use h5 or h3.
            titles = response.css("h3 a, h5 a")

            for link_el in titles:
                if self.items_collected >= self.max_items:
                    return

                item = NewsItem()
                item["source"] = "UL"
                item["crawled_at"] = datetime.now().isoformat()
                item["publish_date"] = None  # No date in search listing usually

                item["title"] = link_el.css("::text").get()
                item["url"] = link_el.css("::attr(href)").get()

                if not self._matches_keywords(item["title"]):
                    continue

                # Try to find summary in following sibling
                # The header is usually inside a <header> or <hX>, content is in next sibling <div> or <p>
                # We try to get text from the container's parent's sibling or similar.
                # Simplified: just try to get the summary in the detail page, or leave empty here.
                item["summary"] = ""

                # Fix relative URLs
                if item["url"] and not item["url"].startswith("http"):
                    item["url"] = response.urljoin(item["url"])

                if item["title"] and item["url"] and self._is_valid_news_url(item["url"]):
                    yield response.follow(
                        item["url"], self.parse_detail, cb_kwargs={"item": item}
                    )
                    self.items_collected += 1

            if self.items_collected < self.max_items:
                next_page = self._extract_next_page(response)
                if next_page:
                    yield response.follow(next_page, self.parse)
            return

        for date_el in dates:
            if self.items_collected >= self.max_items:
                return

            item = NewsItem()
            item["source"] = "UL"
            item["crawled_at"] = datetime.now().isoformat()

            # 1. Date
            date_text = date_el.css("::text").get()
            item["publish_date"] = date_text.strip() if date_text else None

            # 2. Title & Link
            # The title is expected to be the Next Sibling Element of the date div.
            # It could be an h2 or h5.
            # We use xpath following-sibling to get the very next element.
            title_el = date_el.xpath("following-sibling::*[1]")

            # Check if it's a header or container with link
            link_el = title_el.css("a")

            if not link_el:
                # Sometimes there might be a spacer or newline?
                # xpath 'following-sibling::*[self::h2 or self::h5][1]' is safer if they are strictly adjacent
                # Let's try generic search in the next element
                pass

            item["title"] = link_el.css("::text").get()
            item["url"] = link_el.css("::attr(href)").get()

            # 3. Summary (was description)
            # Description is likely the element after the title.
            desc_el = title_el.xpath("following-sibling::*[1]")

            # Simple check: if desc_el is next date, then empty desc
            # But usually it is a p or div.
            summary_text = desc_el.css("::text").get()
            if summary_text:
                item["summary"] = summary_text.strip()
            else:
                item["summary"] = ""

            # Fix relative URLs
            if item["url"] and not item["url"].startswith("http"):
                item["url"] = response.urljoin(item["url"])

            # Integrity check
            if (
                item["title"]
                and item["url"]
                and self._is_valid_news_url(item["url"])
            ):
                if not self._matches_keywords(item["title"], item.get("summary")):
                    continue
                # Follow link to get full content
                yield response.follow(
                    item["url"], self.parse_detail, cb_kwargs={"item": item}
                )
                self.items_collected += 1
            else:
                self.logger.warning(
                    f"Skipping item due to missing title/url around date {item['publish_date']}"
                )

        # Pagination
        next_page = self._extract_next_page(response)

        if next_page:
            yield response.follow(next_page, self.parse)

    def parse_detail(self, response, item):
        # Extract full content
        # Try common content containers
        selectors = [
            '//div[contains(@class, "entry-content")]',
            '//div[contains(@class, "article-content")]',
            '//div[contains(@class, "post-content")]',
            "//article",
            "//main",
        ]

        content = ""
        for sel in selectors:
            nodes = response.xpath(sel)
            if nodes:
                # Get all paragraphs
                text = " ".join(nodes.css("p::text").getall()).strip()
                if len(text) > 50:
                    content = text
                    break

        if not content:
            # Fallback: Just grab large chunks of text
            content = " ".join(response.css("p::text").getall()).strip()

        item["content"] = content

        # summary extraction: prioritize meta description
        meta_summary = (
            response.xpath('//meta[@name="description"]/@content').get()
            or response.xpath('//meta[@property="og:description"]/@content').get()
        )

        if meta_summary and len(meta_summary.strip()) > 10:
            item["summary"] = meta_summary.strip()
        elif not item.get("summary"):
            # If no meta desc and no list-summary, use first part of content
            item["summary"] = content[:200] + "..." if content else ""

        # 4. Extract Publish Date if missing (Critical for Trend Chart)
        if not item.get("publish_date"):
            # Try standard meta tags usually present in WordPress/UL sites
            p_date = (
                response.xpath(
                    '//meta[@property="article:published_time"]/@content'
                ).get()
                or response.xpath('//meta[@name="publish_date"]/@content').get()
                or response.css("time.entry-date::attr(datetime)").get()
                or response.css("time.published::attr(datetime)").get()
            )

            if p_date:
                # Handle ISO format "2023-01-01T12:00:00+00:00" -> "2023-01-01"
                if "T" in p_date:
                    p_date = p_date.split("T")[0]
                item["publish_date"] = p_date.strip()
            else:
                # Text fallback path
                date_text = (
                    response.css(".entry-date::text").get()
                    or response.css(".date::text").get()
                )
                if date_text:
                    item["publish_date"] = date_text.strip()

        if self._matches_keywords(
            item.get("title"), item.get("summary"), item.get("content")
        ):
            yield item
