import scrapy
from scrapers.items import NewsItem
from datetime import datetime
import zipfile
import io
import csv

class TwTfdaRegistrationSpider(scrapy.Spider):
    name = "tw_tfda_registration"
    allowed_domains = ["data.fda.gov.tw"]
    # Open Data API for TFDA "西藥、醫療器材、含藥化粧品許可證" (InfoId=36)
    # Using logType=2 to download the dataset as a ZIP file containing CSV.
    start_urls = ["https://data.fda.gov.tw/opendata/exportDataList.do?method=ExportData&InfoId=36&logType=2"]

    def parse(self, response):
        self.logger.info("Parsing TW TFDA Registration OpenData ZIP...")

        if response.status != 200:
            self.logger.error(f"Failed to fetch data, status: {response.status}")
            return

        try:
            # The response body is a ZIP archive
            with zipfile.ZipFile(io.BytesIO(response.body)) as z:
                # Find the CSV file inside the ZIP (usually named something like 36_2.csv)
                csv_filename = None
                for name in z.namelist():
                    if name.endswith('.csv'):
                        csv_filename = name
                        break
                
                if not csv_filename:
                    self.logger.error("No CSV file found in the downloaded ZIP.")
                    return

                self.logger.info(f"Extracting CSV: {csv_filename}")
                
                with z.open(csv_filename) as f:
                    # Data is usually UTF-8. Read and decode the content.
                    # We might need to handle the BOM (Byte Order Mark) if present (utf-8-sig).
                    content = f.read().decode('utf-8-sig', errors='replace')
                    
                    # Parse CSV
                    # The CSV format uses double quotes and comma separation
                    reader = csv.DictReader(io.StringIO(content))
                    
                    count = 0
                    for row in reader:
                        # Only interested in Medical Devices (醫療器材) or let's just grab all for comprehensive tracking.
                        # We can filter by "許可證種類" (License Type) if needed.
                        # Let's extract the key fields
                        # Headers: ['許可證字號', '註銷狀態', '註銷日期', '註銷理由', '有效日期', '發證日期', '許可證種類', '舊證字號', '通關簽審文件編號', '中文品名', '英文品名', '適應症', '劑型', '包裝', '藥品類別', '管制藥品分類級別', '主成分略述', '申請商名稱', '申請商地址', '申請商統一編號', '製造商名稱', '製造廠廠址', '製造廠公司地址', '製造廠國別', '製程', '異動日期', '用法用量', '包裝與國際條碼']
                        
                        license_no = row.get("許可證字號", "").strip()
                        chi_name = row.get("中文品名", "").strip()
                        eng_name = row.get("英文品名", "").strip()
                        applicant = row.get("申請商名稱", "").strip()
                        issue_date = row.get("發證日期", "").strip()
                        license_type = row.get("許可證種類", "").strip()
                        
                        if not license_no:
                            continue

                        # Title construction
                        title_parts = filter(None, [license_no, chi_name, eng_name])
                        title = " - ".join(title_parts)

                        item = NewsItem()
                        item["title"] = title
                        
                        # No specific URL for individual item in OpenData, pointing back to the open data portal or main search page
                        item["url"] = f"https://lmspiq.fda.gov.tw/web/MDPIQ/MDPIQLicSearch?licName={license_no}" 
                        
                        # Use issue_date or current date if empty/invalid format
                        date_str = datetime.now().strftime("%Y-%m-%d")
                        if issue_date and len(issue_date) >= 10:
                            # Usually format is YYYY/MM/DD
                            try:
                                parsed_date = datetime.strptime(issue_date, "%Y/%m/%d")
                                date_str = parsed_date.strftime("%Y-%m-%d")
                            except ValueError:
                                pass # Keep default
                                
                        item["publish_date"] = date_str
                        item["description"] = f"License Type: {license_type} | Applicant: {applicant}"
                        item["source"] = "TW_TFDA_REGISTRATION"
                        item["crawled_at"] = datetime.now().isoformat()

                        yield item
                        
                        count += 1
                        # For testing, we might want to limit. In production, we'll process all ~100k records via pipeline deduplication.
                        # If max_items is passed via -a max_items=N, we should respect it
                        if hasattr(self, 'max_items') and count >= int(self.max_items):
                            self.logger.info(f"Reached max_items limit: {self.max_items}")
                            break
                    
                    self.logger.info(f"Successfully parsed {count} registration records from CSV.")

        except Exception as e:
            self.logger.error(f"Error parsing TW TFDA OpenData ZIP: {e}")
            self.logger.exception(e)
