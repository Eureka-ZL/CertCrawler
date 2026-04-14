from datetime import datetime
import re
from urllib.parse import parse_qs, urlparse

import scrapy

from scrapers.items import NewsItem


class JpPmdaGuidanceSpider(scrapy.Spider):
    name = "jp_pmda_guidance"
    allowed_domains = ["std.pmda.go.jp", "www.std.pmda.go.jp"]

    # PMDA guidance search page is a form page; actual list is returned by resl.cgi.
    result_url = (
        "https://www.std.pmda.go.jp/scripts/stdDB/kijyun/stdDB_kijyun_resl.cgi"
        "?chk_kjn=ninsyou1"
        "&chk_kjn=ninsyou2"
        "&chk_kjn=ninsyou3"
        "&chk_kjn=syounin"
        "&chk_kjn=guideline"
        "&Q_kt_num_select_list="
        "&mode=0"
        "&allchk=1"
    )

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = max(1, int(max_items))

    def start_requests(self):
        yield scrapy.Request(url=self.result_url, callback=self.parse)

    def parse(self, response):
        self.logger.info("Parsing PMDA Guidance result list page...")

        links = response.css("#searchlist a[href*='stdDB_kijyun_resr.cgi']")
        self.logger.info(f"Found {len(links)} guidance links")

        crawled_at = datetime.now()
        yielded = 0

        for link in links:
            if yielded >= self.max_items:
                break

            href = link.attrib.get("href")
            if not href:
                continue

            title = re.sub(r"\s+", " ", "".join(link.css("::text").getall())).strip()
            detail_url = response.urljoin(href)

            if not title:
                # Fallback keeps unique, searchable title even if title text is missing.
                parsed = urlparse(detail_url)
                doc_id = parse_qs(parsed.query).get("ID", [""])[0]
                title = f"PMDA Guidance ID {doc_id}" if doc_id else "PMDA Guidance"

            parsed = urlparse(detail_url)
            kjn_type = parse_qs(parsed.query).get("kjn", [""])[0]
            kjn_label = kjn_type.upper() if kjn_type else "STANDARD"

            item = NewsItem()
            item["title"] = title[:255]
            item["url"] = detail_url
            item["publish_date"] = crawled_at.strftime("%Y-%m-%d")
            item["description"] = f"JP PMDA {kjn_label} guidance record"
            item["summary"] = item["description"]
            item["source"] = "JP_PMDA_GUIDANCE"
            item["crawled_at"] = crawled_at.isoformat()

            yielded += 1
            yield item
