import scrapy
import json
from scrapers.items import NewsItem
from datetime import datetime
from urllib.parse import quote_plus


class EuManufacturersSpider(scrapy.Spider):
    name = "eu_manufacturers"
    allowed_domains = ["ec.europa.eu"]

    # EUDAMED Economic Operators API
    base_url = "https://ec.europa.eu/tools/eudamed/api/eos?page=0&pageSize=25&size=25&sort=srn,asc&sort=versionNumber,DESC&userCategory=Public&mustHaveActiveStatus=true&languageIso2Code=en"

    start_urls = [base_url]

    @staticmethod
    def _build_record_url(srn: str) -> str:
        if not srn or srn == "No SRN":
            return "https://ec.europa.eu/tools/eudamed/#/screen/search-eo"
        return (
            "https://ec.europa.eu/tools/eudamed/api/eos"
            "?page=0&pageSize=1&size=1&sort=srn,asc&sort=versionNumber,DESC"
            "&userCategory=Public&mustHaveActiveStatus=true&languageIso2Code=en"
            f"&searchTerm={quote_plus(srn)}"
        )

    def parse(self, response):
        try:
            data = json.loads(response.text)
            self.logger.info(f"Response Keys: {list(data.keys())}")

            # Structure check
            if "content" in data:
                self.logger.info(f"Found {len(data['content'])} items in 'content'")
                for eo in data["content"]:
                    item = NewsItem()

                    name = eo.get("name", "Unknown Name")
                    srn = eo.get("srn", "No SRN")
                    country = eo.get("countryName", "Unknown Country")

                    item["title"] = f"{name} ({country})"

                    # Use stable API search URL by SRN; SPA deep-links often return page-not-found.
                    item["url"] = self._build_record_url(srn)

                    pub_date = (
                        eo.get("versionDate")
                        or eo.get("registrationDate")
                        or eo.get("dateOfRegistration")
                        or datetime.now().strftime("%Y-%m-%d")
                    )
                    item["publish_date"] = pub_date

                    # Safe access to nested actorType
                    actor_code = eo.get("actorType", {}).get("srnCode", "Unknown Role")
                    city = eo.get("cityName", "Unknown City")
                    reg_date_text = eo.get("dateOfRegistration") or "N/A"

                    item["description"] = (
                        f"SRN: {srn}, City: {city}, Role: {actor_code}, Registered: {reg_date_text}"
                    )

                    item["source"] = "EU_EUDAMED_MANUFACTURERS"
                    item["crawled_at"] = datetime.now().isoformat()

                    yield item
            else:
                self.logger.error("No 'content' field in response")
                self.logger.error(f"Response: {data}")

        except json.JSONDecodeError:
            self.logger.error("Failed to decode JSON")
        except Exception as e:
            self.logger.error(f"Error parsing: {e}")
