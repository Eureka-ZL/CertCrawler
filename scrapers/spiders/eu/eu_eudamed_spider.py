import scrapy
import json
from scrapers.items import NewsItem
from datetime import datetime


class EuEudamedSpider(scrapy.Spider):
    name = "eu_eudamed"
    allowed_domains = ["ec.europa.eu"]

    # EUDAMED API endpoint for UDI-DI data
    # We use a default search to get recent devices or just iterate
    # For demonstration, we search for a common term or just list devices if allowed.
    # The inspection showed we can search by name. Let's try a broad search or a specific recent one.
    # Using 'sort=primaryDi,desc' might give us some order.
    # Let's try to get a list of devices.
    # API: https://ec.europa.eu/tools/eudamed/api/devices/udiDiData

    base_url = "https://ec.europa.eu/tools/eudamed/api/devices/udiDiData?page=0&pageSize=25&sort=primaryDi,desc"

    start_urls = [base_url]

    @staticmethod
    def _normalize_date(date_val):
        if not date_val:
            return ""
        if isinstance(date_val, str):
            return date_val.split("T")[0]
        return str(date_val)

    @staticmethod
    def _extract_manufacturer(result):
        # Current API commonly uses manufacturerName. Keep older fallback paths.
        manufacturer = result.get("manufacturerName")
        if manufacturer:
            return manufacturer

        old_obj = result.get("manufacturer", {})
        if isinstance(old_obj, dict):
            manufacturer = old_obj.get("name")
            if manufacturer:
                return manufacturer

        names = result.get("manufacturerNames")
        if isinstance(names, list):
            for n in names:
                if isinstance(n, dict) and n.get("name"):
                    return n.get("name")
                if isinstance(n, str) and n.strip():
                    return n.strip()
        return "Unknown Manufacturer"

    @staticmethod
    def _extract_risk_class(result):
        risk_class = result.get("riskClass", {})
        code = ""
        if isinstance(risk_class, dict):
            code = risk_class.get("code", "")
        elif risk_class:
            code = str(risk_class)

        # Normalize values like "refdata.risk-class.class-iib" -> "IIB"
        if isinstance(code, str) and "class-" in code.lower():
            token = code.lower().split("class-")[-1].upper()
            return token
        return code or "Unknown"

    def parse(self, response):
        data = json.loads(response.text)

        # Structure verification needed, assuming standard paginated response
        # Usually 'content' or 'items' list

        results = data.get("content") or data.get("items") or []

        for result in results:
            item = NewsItem()

            # Extract fields
            # EUDAMED data structure is complex, we extract basic info
            basic_udi = (
                result.get("basicUdi")
                or result.get("basicUdiDi", {}).get("code")
                or "N/A"
            )
            manufacturer = self._extract_manufacturer(result)
            trade_name = (
                result.get("tradeName")
                or result.get("deviceName")
                or result.get("reference")
                or "Unknown Device"
            )

            ref = result.get("reference") or ""
            primary_di = result.get("primaryDi") or ""
            title_id_parts = []
            if ref:
                title_id_parts.append(f"Ref: {ref}")
            elif primary_di:
                title_id_parts.append(f"Primary DI: {primary_di}")

            if title_id_parts:
                item["title"] = f"{trade_name} ({manufacturer}) | {' | '.join(title_id_parts)}"
            else:
                item["title"] = f"{trade_name} ({manufacturer})"

            # Extract Device Class (Risk Class)
            item["device_class"] = self._extract_risk_class(result)

            # Construct a deep link to the web UI
            # Web UI: https://ec.europa.eu/tools/eudamed/#/screen/search-device/uuid
            uuid = result.get("uuid")
            if uuid:
                item["url"] = (
                    f"https://ec.europa.eu/tools/eudamed/#/screen/search-device/{uuid}"
                )
            else:
                item["url"] = (
                    "https://ec.europa.eu/tools/eudamed/#/screen/search-device"
                )

            # Use best available date, fallback to crawl date so UI won't show "未知时间".
            date_str = (
                result.get("versionDate")
                or result.get("lastUpdateDate")
                or result.get("updateDate")
            )
            item["publish_date"] = self._normalize_date(date_str) or datetime.now().strftime(
                "%Y-%m-%d"
            )

            mfr_srn = result.get("manufacturerSrn") or ""
            status = result.get("deviceStatusType", {}).get("code", "")
            desc_parts = [f"Basic UDI: {basic_udi}"]
            if ref:
                desc_parts.append(f"Ref: {ref}")
            if primary_di:
                desc_parts.append(f"Primary DI: {primary_di}")
            if mfr_srn:
                desc_parts.append(f"Manufacturer SRN: {mfr_srn}")
            if status:
                desc_parts.append(f"Status: {status}")
            item["description"] = " | ".join(desc_parts)
            item["summary"] = item["description"]

            item["source"] = "EU_EUDAMED"
            item["crawled_at"] = datetime.now().isoformat()

            yield item
