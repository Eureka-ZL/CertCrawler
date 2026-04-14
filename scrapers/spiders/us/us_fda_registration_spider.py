import scrapy
import json
from scrapers.items import NewsItem
from datetime import datetime


class UsFdaRegistrationSpider(scrapy.Spider):
    name = "us_fda_registration"
    allowed_domains = ["api.fda.gov"]

    def __init__(self, max_items=100, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_items = int(max_items)
        self.page_size = min(100, self.max_items)
        self.items_yielded = 0

    def start_requests(self):
        url = f"https://api.fda.gov/device/registrationlisting.json?limit={self.page_size}&skip=0"
        yield scrapy.Request(url, cb_kwargs={"current_skip": 0})

    def parse(self, response, current_skip=0):
        data = json.loads(response.text)

        if "results" not in data:
            return

        for result in data["results"]:
            if self.items_yielded >= self.max_items:
                return

            item = NewsItem()

            # Registration info is nested inside "registration" object
            reg_info = result.get("registration", {})
            est_name = reg_info.get("name", "").strip() or "Unknown Establishment"
            reg_number = reg_info.get("registration_number", "")
            fei_number = reg_info.get("fei_number", "")
            country = reg_info.get("iso_country_code", "")
            city = reg_info.get("city", "")

            # Owner/operator info
            owner = reg_info.get("owner_operator", {})
            firm_name = owner.get("firm_name", "")

            # Proprietary name from top level
            prop_names = result.get("proprietary_name", [])
            prop_name_str = ", ".join(prop_names[:3]) if prop_names else ""

            # Build a meaningful title
            location = f"{city}, {country}" if city and country else country or ""
            item["title"] = f"{est_name} [{location}]" if location else est_name

            # Description with product info
            desc_parts = []
            if firm_name and firm_name != est_name:
                desc_parts.append(f"Owner: {firm_name}")
            if reg_number:
                desc_parts.append(f"Reg#: {reg_number}")
            if prop_name_str:
                desc_parts.append(f"Products: {prop_name_str}")
            item["description"] = " | ".join(desc_parts) if desc_parts else ""

            # URL - openFDA API direct link (FDA legacy web UI doesn't support deep linking)
            if reg_number:
                item["url"] = (
                    f"https://api.fda.gov/device/registrationlisting.json?search=registration.registration_number:{reg_number}&limit=1"
                )
            else:
                item["url"] = (
                    "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRL/rl.cfm"
                )

            # Publish date from registration expiry year
            year = reg_info.get("reg_expiry_date_year")
            item["publish_date"] = f"{year}0101" if year else None

            item["source"] = "US_FDA_REGISTRATION"
            item["crawled_at"] = datetime.now().isoformat()

            self.items_yielded += 1
            yield item

        # Pagination
        if self.items_yielded >= self.max_items:
            return

        total = data.get("meta", {}).get("results", {}).get("total", 0)
        next_skip = current_skip + self.page_size
        if next_skip < total:
            next_url = f"https://api.fda.gov/device/registrationlisting.json?limit={self.page_size}&skip={next_skip}"
            yield scrapy.Request(next_url, cb_kwargs={"current_skip": next_skip})
