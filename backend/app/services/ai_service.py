from openai import OpenAI
import os
import json
import logging
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIService:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://chat-api.ss5.xyz/v1")
        self.medical_confidence_threshold = float(
            os.getenv("MEDICAL_AI_CONFIDENCE_THRESHOLD", "0.8")
        )

        if not self.api_key:
            logger.warning("OPENAI_API_KEY not set. AI Service will fail.")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=60.0)

    @staticmethod
    def _dedupe_preserve_order(values):
        unique = []
        seen = set()
        for value in values or []:
            normalized = str(value or "").strip()
            if not normalized:
                continue
            key = normalized.lower()
            if key in seen:
                continue
            seen.add(key)
            unique.append(normalized)
        return unique

    def _json_completion(self, prompt: str) -> dict:
        response = self.client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful assistant that outputs JSON only.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )

        result_text = response.choices[0].message.content
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
        return json.loads(result_text)

    @staticmethod
    def _build_medical_reason_text(data_type: str, category: str, reason: str) -> str:
        parts = []
        if data_type:
            parts.append(f"类型：{data_type}")
        if category and category != "其他":
            parts.append(f"判定类别：{category}")
        if reason:
            parts.append(f"依据：{reason}")
        return " | ".join(parts) if parts else "未返回明确判断依据"

    def analyze_certification_risk(
        self,
        title: str,
        content: str,
        summary: str,
        country: str,
        managed_keywords: Optional[list[str]] = None,
    ) -> dict:
        """
        Analyze news for certification risk (Wireless Devices)
        Returns: {
            "riskLevel": "HIGH" | "LOW" | "MEDIUM",
            "reason": "...",
            "keywords": [...]
        }
        """
        try:
            # Truncate content to avoid token limits if necessary, though 4o is generous
            truncated_content = (
                (content[:2000] + "...") if len(content) > 2000 else content
            )
            keyword_library = self._dedupe_preserve_order(managed_keywords or [])
            combined_text = " ".join([title or "", summary or "", content or ""]).lower()
            direct_hits = [
                keyword
                for keyword in keyword_library
                if keyword.lower() in combined_text
            ]
            keyword_library_text = "、".join(keyword_library[:120]) if keyword_library else "无"
            direct_hit_text = "、".join(direct_hits) if direct_hits else "无"

            prompt = f"""
            你是一位产品认证领域的专家，专门负责识别与无线电子设备认证标准相关的新闻信息。

            **任务：判断以下新闻是否与无线电子设备认证标准相关，并提取适用产品**

            **适用设备范围：**
            聚焦"无线电子设备"，即具备无线通信功能的电子设备：
            - 无线通信功能：Wi-Fi、蓝牙、射频传输、蜂窝通信、NFC、Zigbee等
            - 设备类型：无线智能设备、无线通信终端、含无线模块的电子仪器、IoT设备等
            - 包括但不限于：智能手机、平板、智能手表、无线耳机、智能家居设备、无线医疗设备、无线测量仪器等

            **认证/标准范畴（必须包含以下之一）：**
            1. 官方认证：
               - FCC认证（美国，需明确FCC Part 15规则，Class A/B数字设备）
               - RoHS认证（限制有害物质）
               - SRRC认证（中国无线设备型号核准）
               - CE认证（欧盟市场准入，含CE-RED无线设备专项）
               - RED认证（欧盟无线设备指令RED 2014/53/EU）
               - EN 18031认证（欧盟无线电设备网络安全标准）
            2. 安全/技术标准：
               - GB4706.1（家用电器安全通用要求）
               - GB4706.15（皮肤及毛发护理器具安全）
               - EN 18031系列（欧盟无线电设备网络安全）
               - EN 301 489、EN 300 328等无线设备EMC/射频标准
            3. 认证相关动态：
               - 设备通过/更新认证
               - 认证标准发布/修订
               - 认证机构公告/要求变更

            **新闻信息：**
            国家: {country}
            标题: {title}
            摘要: {summary}
            内容: {truncated_content}
            认证关键词库: {keyword_library_text}
            当前文本中直接命中的关键词: {direct_hit_text}

            **请按以下JSON格式返回判断结果（只返回JSON，不要其他内容）：**
            ```json
            {{
                "isRelated": true/false,
                "confidence": 0.0-1.0,
                "reason": "简短的判断理由",
                "extractedKeywords": ["提取的认证关键词1", "关键词2"],
                "affectedProducts": ["适用产品1", "适用产品2"]
            }}
            ```

            **extractedKeywords提取规则：**
            - 只提取认证标准名称（如FCC Part 15、CE-RED、SRRC、RoHS、GB4706.15、EN 18031）
            - 包括认证机构名称（如FCC、工信部、欧盟公告机构）
            - 包括具体的技术标准编号（如EN 301 489、EN 300 328）
            - 不要提取产品名称或公司名称
            - 如果不相关，返回空数组[]

            **affectedProducts提取规则：**
            - 提取新闻中明确提到的受影响或适用的具体产品名称（如"手持电钻"、"LED驱动器"、"智能手机"）
            - 如果是通用标准，提取适用的产品类别（如"家用电器"、"信息技术设备"）
            - 使用中文返回
            - 如果不相关或未提及，返回空数组[]

            **判断标准：**
            1. 明确提到上述认证类型之一
            2. 内容涉及无线电子设备的认证要求或变更
            3. 排除：纯粹的产品发布新闻（无认证信息）
            4. 排除：与认证无关的技术新闻
            5. 排除：其他行业认证（食品、建筑、汽车等，除非涉及电子设备）
            6. “认证关键词库”是业务侧维护的重点观察词，应优先参考；如果新闻直接命中这些关键词，应在 reason 中说明是否构成真正的认证/合规动态。
            7. 不能只因为出现一个关键词就判定相关。若页面是营销页、公司介绍、活动宣传、泛搜索落地页、非认证上下文，请判定为不相关。
            8. extractedKeywords 优先返回新闻中真实出现、且对判断有帮助的认证关键词；如果当前文本命中了关键词库，可优先从这些命中词里提取。
            """

            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that outputs JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
            )

            result_text = response.choices[0].message.content
            # Cleanup Markdown code blocks if present
            if result_text.startswith("```json"):
                result_text = result_text[7:]
            if result_text.endswith("```"):
                result_text = result_text[:-3]

            result_json = json.loads(result_text)

            is_related = result_json.get("isRelated", False)
            reason = result_json.get("reason", "No reason provided")
            keywords = self._dedupe_preserve_order(
                direct_hits + result_json.get("extractedKeywords", [])
            )
            products = result_json.get("affectedProducts", [])
            confidence = result_json.get("confidence", 0.0)

            # Map to System Risk Levels
            # According to PDF: AI judgment relevant -> High Risk, irrelevant -> Low Risk
            risk_level = "HIGH" if is_related else "LOW"

            logger.info(
                f"AI Judgment: [{risk_level}] {title[:30]}... (Reason: {reason[:50]}...)"
            )

            return {
                "riskLevel": risk_level,
                "reason": reason,
                "keywords": keywords,
                "products": products,
                "confidence": confidence,
                "raw_result": result_json,
            }

        except Exception as e:
            logger.error(f"AI Analysis Failed: {e}")
            return {
                "riskLevel": "LOW",  # Fail safe
                "reason": f"AI Processing Error: {str(e)}",
                "keywords": [],
                "products": [],
            }

    def analyze_medical_device_relevance(
        self,
        *,
        data_type: str,
        device_name: str,
        manufacturer: str,
        proprietary_name: str,
        product_description: str,
        intended_use: str,
        title: str,
        summary: str,
        content: str,
        country: str,
        source_agency: str,
    ) -> dict:
        """
        Analyze medical monitoring records for skin-analyzer relevance.
        Returns: {
            "riskLevel": "HIGH" | "LOW" | "MEDIUM",
            "reason": "...",
            "keywords": [...],
            "products": [...]
        }
        """
        try:
            module_prompt = self._build_medical_prompt(
                data_type=data_type,
                title=title,
                summary=summary,
                content=content,
                device_name=device_name,
                manufacturer=manufacturer,
                proprietary_name=proprietary_name,
                product_description=product_description,
                intended_use=intended_use,
                country=country,
                source_agency=source_agency,
            )

            result_json = self._json_completion(module_prompt)

            raw_related = bool(result_json.get("isRelated", False))
            reason = result_json.get("reason", "No reason provided")
            keywords = result_json.get("extractedKeywords", [])
            products = result_json.get("affectedProducts", [])
            confidence = float(result_json.get("confidence", 0.0) or 0.0)
            category = str(result_json.get("category", "") or "").strip()

            is_related = raw_related and confidence >= self.medical_confidence_threshold
            if raw_related and not is_related:
                reason = (
                    f"{reason}（模型判定相关，但置信度 {confidence:.2f} 低于阈值 "
                    f"{self.medical_confidence_threshold:.2f}，按不相关处理）"
                )

            formatted_reason = self._build_medical_reason_text(
                data_type=data_type,
                category=category,
                reason=reason,
            )

            risk_level = "HIGH" if is_related else "LOW"
            keywords = self._dedupe_preserve_order(
                keywords + ([category] if category and category != "其他" else [])
            )
            if is_related and not products:
                products = self._dedupe_preserve_order(
                    [proprietary_name, device_name, manufacturer]
                )[:3]

            logger.info(
                "Medical AI Judgment: [%s] %s (Reason: %s)",
                risk_level,
                (device_name or proprietary_name or manufacturer or "N/A")[:40],
                formatted_reason[:80],
            )

            return {
                "riskLevel": risk_level,
                "reason": formatted_reason,
                "keywords": keywords,
                "products": products,
                "confidence": confidence,
                "raw_result": result_json,
            }

        except Exception as e:
            logger.error(f"Medical AI Analysis Failed: {e}")
            return {
                "riskLevel": "LOW",
                "reason": f"AI Processing Error: {str(e)}",
                "keywords": [],
                "products": [],
                "confidence": 0.0,
            }

    def _build_medical_prompt(
        self,
        *,
        data_type: str,
        title: str,
        summary: str,
        content: str,
        device_name: str,
        manufacturer: str,
        proprietary_name: str,
        product_description: str,
        intended_use: str,
        country: str,
        source_agency: str,
    ) -> str:
        data_type = str(data_type or "").strip()
        if data_type == "指导文档":
            doc_blob = "\n".join(
                part
                for part in [title, summary, content, product_description]
                if str(part or "").strip()
            )
            return f"""
你是一位医疗设备监管领域的专家，专门负责识别与测肤仪相关的法规文档。

任务：判断以下指导文档/新闻是否与测肤仪产品或相关法规有关。

测肤仪相关法规包括：
- 专门针对皮肤检测、分析、成像设备的法规
- 涉及皮肤科医疗设备的监管指南
- 面部成像、皮肤镜、色素检测等设备的标准
- 皮肤健康评估设备的技术要求
- 医疗美容设备中的皮肤分析类设备规定

文档信息：
国家/地区: {country}
数据源: {source_agency}
标题: {title}
摘要: {summary}
内容: {doc_blob[:3200]}

请按以下 JSON 返回：
{{
  "isRelated": true,
  "confidence": 0.0,
  "category": "测肤仪法规/皮肤设备标准/医美设备指南/其他",
  "reason": "简要说明文档内容是否涉及测肤仪相关法规或产品",
  "extractedKeywords": ["用于判断的法规关键词"],
  "affectedProducts": ["相关设备或产品类别"]
}}

判断标准：
1. 文档标题或主题明确提到皮肤检测、皮肤分析、面部成像、皮肤镜等。
2. 内容涉及皮肤科诊断设备、皮肤分析设备或医美分析设备的监管要求。
3. 包含测肤仪相关设备的技术要求、审批指南、临床/注册/监管说明。
4. 排除：纯治疗类设备（激光、射频、脱毛、治疗美容仪等）的法规。
5. 排除：与皮肤检测无关的通用医疗设备法规。
6. 排除：药品、化妆品或一般消费品相关的法规文档。
7. 若只是泛泛提到“美容”“护肤”，但没有设备监管、检测、分析、成像语义，应判不相关。
"""

        if data_type == "海关案例":
            case_blob = "\n".join(
                part
                for part in [title, summary, content, product_description, intended_use]
                if str(part or "").strip()
            )
            return f"""
你是一位海关归类专家，专门负责识别与测肤仪相关的海关案例。

任务：判断以下海关案例是否与测肤仪产品相关。

测肤仪相关 HS 编码：
- 9018（医疗仪器及器具）：包含皮肤检测诊断设备
- 8543（具有独立功能的电气设备）：可能包含电子皮肤分析仪
- 9031.49（光学测量或检验仪器）：可能包含光学皮肤检测设备
- 9027（分析检验仪器）：可能包含皮肤成分分析设备
- 8525（图像采集设备）：可能包含皮肤成像系统

案例信息：
国家/地区: {country}
数据源: {source_agency}
标题: {title}
摘要: {summary}
内容: {case_blob[:3200]}

请按以下 JSON 返回：
{{
  "isRelated": true,
  "confidence": 0.0,
  "category": "测肤仪归类案例/皮肤设备裁定/其他",
  "reason": "说明 HS 编码或裁定结果中是否涉及测肤仪相关产品",
  "extractedKeywords": ["用于判断的 HS 编码或关键词"],
  "affectedProducts": ["相关设备或产品类别"]
}}

判断标准：
1. HS 编码为上述测肤仪相关编码（9018/8543/9031.49/9027/8525），或案例明确涉及这些编码的归类争议。
2. 裁定结果中明确提到皮肤检测、面部分析、皮肤成像、皮肤测量、皮肤科检查等设备。
3. 案例涉及皮肤科医疗器械、皮肤分析设备或医美分析设备的归类。
4. 排除：纯治疗设备（激光治疗仪、射频设备、脱毛设备）的案例。
5. 排除：与皮肤检测无关的医疗设备案例。
6. 排除：化妆品、护肤品等非设备类产品的案例。
7. 若只有编码接近，但产品用途明显与皮肤检测无关，应判不相关。
"""

        return f"""
你是一位医疗设备监管领域的专家，专门负责识别皮肤检测相关的医疗设备。

任务：判断以下设备是否为测肤仪/皮肤分析仪相关设备。

测肤仪定义：
用于皮肤检测、分析、诊断的医疗设备，包括但不限于：
- 皮肤成像系统（Skin Imaging System）
- 面部分析仪（Facial Analysis Device）
- 皮肤镜（Dermatoscope）
- 3D 皮肤扫描仪（3D Skin Scanner）
- 色素检测设备（Pigmentation Detector）
- 皮肤弹性测试仪（Skin Elasticity Tester）
- 皮肤水分测试仪（Skin Moisture Analyzer）
- 面部成像分析（Facial Imaging Analysis）

设备信息：
国家/地区: {country}
数据源: {source_agency}
数据类型: {data_type}
设备名称: {device_name}
制造商: {manufacturer}
专有名称: {proprietary_name}
产品描述: {(product_description[:2600] + "...") if len(product_description) > 2600 else product_description}
预期用途: {(intended_use[:1200] + "...") if len(intended_use) > 1200 else intended_use}
原始标题: {title}
原始摘要: {summary}

请按以下 JSON 返回：
{{
  "isRelated": true,
  "confidence": 0.0,
  "category": "皮肤成像系统/面部分析仪/皮肤镜/其他",
  "reason": "简短的判断理由",
  "extractedKeywords": ["用于判断的设备关键词"],
  "affectedProducts": ["识别出的相关设备或产品名称"]
}}

判断标准：
1. 设备名称、专有名称或描述明确提到皮肤、面部、皮肤科相关。
2. 用途涉及皮肤检测、分析、诊断、筛查、成像或评估。
3. 属于皮肤科诊断设备、医美分析设备或面部/肤质分析设备。
4. 排除：CT、MRI、X 光、超声、心电图等非皮肤专用设备。
5. 排除：纯治疗设备（如激光治疗仪、射频治疗、脱毛类设备）。
6. 排除：通用医疗设备（如血压计、体温计）。
7. 只有制造商名称但没有任何产品或用途信息时，倾向不相关。
8. 若设备名称或用途明显是“面部分析、皮肤镜、皮肤成像、色素分析、皮肤弹性/水分测试、3D 皮肤扫描”等，应优先判相关。
"""
