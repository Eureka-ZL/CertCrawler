import scrapy
from scrapers.items import NewsItem
from datetime import datetime
import re
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse


class KrMfdsGuidanceSpider(scrapy.Spider):
    name = "kr_mfds_guidance"
    allowed_domains = ["mfds.go.kr"]
    start_urls = ["https://www.mfds.go.kr/brd/m_218/list.do"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.items_yielded = 0
        self.seen_urls = set()
        self.seen_seq = set()

    def parse(self, response):
        self.logger.info("Parsing KR Guidance List...")
        cards = response.css("ul li")
        self.logger.info(f"Found {len(cards)} list cards")

        for card in cards:
            if self.items_yielded >= self.max_items:
                break

            link = card.css("a[href*='view.do?seq=']::attr(href)").get()
            title = card.css("a[href*='view.do?seq=']::text").get()
            if not link or not title:
                continue

            title = title.strip()
            if not title:
                continue

            raw_url = response.urljoin(link)
            parsed_link = urlparse(raw_url)
            parsed_query = parse_qs(parsed_link.query)
            seq = parsed_query.get("seq", [None])[0]
            if seq and seq in self.seen_seq:
                continue
            if seq:
                self.seen_seq.add(seq)
                url = urlunparse(parsed_link._replace(query=urlencode({"seq": seq})))
            else:
                url = raw_url

            if url in self.seen_urls:
                continue
            self.seen_urls.add(url)

            text_blob = " ".join(t.strip() for t in card.css("::text").getall() if t.strip())
            date_match = re.search(r"\b\d{4}-\d{2}-\d{2}\b", text_blob)
            publish_date = date_match.group(0) if date_match else datetime.now().strftime("%Y-%m-%d")

            dept = ""
            for paragraph in card.css("p::text").getall():
                cleaned = re.sub(r"\s+", " ", paragraph).strip()
                if "담당부서" in cleaned:
                    if "|" in cleaned:
                        dept = cleaned.split("|", 1)[1].strip()
                    else:
                        dept = cleaned.replace("담당부서", "").strip(" :|-")
                    break
            description = f"KR MFDS Guidance | Department: {dept}" if dept else "KR MFDS Medical Device Guidance"

            item = NewsItem()
            item["title"] = title
            item["url"] = url
            item["publish_date"] = publish_date
            item["description"] = description
            item["source"] = "KR_MFDS_GUIDANCE"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item

        if self.items_yielded >= self.max_items:
            return

        current_page = 1
        current_page_raw = parse_qs(urlparse(response.url).query).get("page", ["1"])[0]
        if current_page_raw.isdigit():
            current_page = int(current_page_raw)

        available_pages = set()
        for href in response.css("a[href*='page=']::attr(href)").getall():
            page_raw = parse_qs(urlparse(response.urljoin(href)).query).get("page", [None])[0]
            if page_raw and page_raw.isdigit():
                available_pages.add(int(page_raw))

        next_candidates = sorted(page for page in available_pages if page > current_page)
        if not next_candidates:
            return

        next_page = next_candidates[0]
        next_url = self._with_page(response.url, next_page)
        self.logger.info(f"Following next page: {next_page}")
        yield scrapy.Request(next_url, callback=self.parse)

    def _with_page(self, url, page_num):
        parsed = urlparse(url)
        query = parse_qs(parsed.query, keep_blank_values=True)
        query["page"] = [str(page_num)]
        new_query = urlencode(query, doseq=True)
        return urlunparse(parsed._replace(query=new_query))
