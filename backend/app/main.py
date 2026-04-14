from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, Request
from typing import List, Optional
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from .database import get_db, AsyncSessionLocal, engine
from .db_bootstrap import ensure_app_schema
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import subprocess
import os
import signal
import sys
import asyncio
import re
import psycopg2
from datetime import datetime
from collections import Counter, defaultdict
from pathlib import Path
from .services.ai_service import AIService
from .auth_utils import (
    build_permissions,
    create_auth_token,
    hash_password,
    normalize_role,
    parse_auth_token,
    verify_password,
)

app = FastAPI(title="Certification Risk Monitoring System")

NEWS_KEYWORDS_FILE = Path(__file__).resolve().parents[1] / "data" / "news_keywords.json"

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# AI service configuration is supplied through environment variables.
ai_service = AIService()

DEFAULT_USER_ROLE = os.getenv("DEFAULT_USER_ROLE", "admin").strip().lower() or "admin"
AUTH_TOKEN_TTL_HOURS = max(1, int(os.getenv("APP_AUTH_TTL_HOURS", "24") or "24"))
ALLOW_DEV_ROLE_HEADER = os.getenv("ALLOW_DEV_ROLE_HEADER", "false").strip().lower() in {"1", "true", "yes", "on"}


def _normalize_user_role(role: Optional[str]) -> str:
    normalized = normalize_role(role)
    if normalized in {"admin", "viewer"}:
        return normalized
    return "viewer" if DEFAULT_USER_ROLE == "viewer" else "admin"


def _extract_bearer_token(request: Request) -> Optional[str]:
    auth_header = (request.headers.get("authorization") or "").strip()
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        return token or None
    return None


def get_current_user_identity(request: Request) -> dict:
    token = _extract_bearer_token(request)
    if token:
        payload = parse_auth_token(token)
        if payload:
            return payload
        raise HTTPException(status_code=401, detail="登录状态已失效，请重新登录")

    if ALLOW_DEV_ROLE_HEADER:
        fallback_role = _normalize_user_role(request.headers.get("x-user-role"))
        return {"username": "dev-user", "role": fallback_role, "exp": None}

    raise HTTPException(status_code=401, detail="请先登录")


def get_current_user_role(request: Request) -> str:
    return get_current_user_identity(request)["role"]


def require_admin(request: Request) -> str:
    role = get_current_user_role(request)
    if role != "admin":
        raise HTTPException(status_code=403, detail="仅管理员可执行此操作")
    return role

# --- Scheduler & Crawler State ---
scheduler = AsyncIOScheduler()
RUNNING_SPIDERS = {}  # {spider_name: subprocess_handle}
STOP_ANALYSIS = False  # Global flag to stop AI analysis
ANALYSIS_IS_RUNNING = False  # Global flag to track running status
AUTO_ANALYSIS_QUEUE = set()
AUTO_ANALYSIS_WORKER = None

from .websocket_manager import ConnectionManager
from fastapi import WebSocket, WebSocketDisconnect

manager = ConnectionManager()

from pydantic import BaseModel
from typing import Optional
from apscheduler.triggers.cron import CronTrigger
import json


MEDICAL_SOURCE_TOKENS = (
    "FDA",
    "510K",
    "EUDAMED",
    "PMDA",
    "MFDS",
    "TFDA",
    "NMPA",
    "RECALL",
    "EVENT",
    "REGISTRATION",
    "GUIDANCE",
    "CUSTOMS",
    "MANUFACTURERS",
    "EBTI",
    "CBP",
)

TASK_SOURCE_ALIASES = {
    "eu_ebti": ["EU_EBTI_CUSTOMS"],
    "eu_manufacturers": ["EU_EUDAMED_MANUFACTURERS"],
}


def _row_value(row, key: str, default: str = ""):
    if row is None:
        return default
    if hasattr(row, key):
        value = getattr(row, key)
        return value if value is not None else default
    if isinstance(row, dict):
        value = row.get(key)
        return value if value is not None else default
    return default


def _clean_text(value: str) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", str(value).replace("\xa0", " ")).strip()


def _read_news_keywords_file() -> list[str]:
    if not NEWS_KEYWORDS_FILE.exists():
        return []
    try:
        payload = json.loads(NEWS_KEYWORDS_FILE.read_text(encoding="utf-8"))
        keywords = payload.get("keywords", []) if isinstance(payload, dict) else []
        return [_clean_text(keyword) for keyword in keywords if _clean_text(keyword)]
    except Exception:
        return []


def _write_news_keywords_file(keywords: list[str]) -> None:
    NEWS_KEYWORDS_FILE.parent.mkdir(parents=True, exist_ok=True)
    unique_keywords = []
    seen = set()
    for keyword in keywords:
        cleaned = _clean_text(keyword)
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            unique_keywords.append(cleaned)
    NEWS_KEYWORDS_FILE.write_text(
        json.dumps({"keywords": unique_keywords}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _task_source_keys(spider_id: str) -> list[str]:
    return TASK_SOURCE_ALIASES.get(spider_id, [spider_id.upper()])


def _sync_db_connect():
    host = os.getenv("DB_HOST", "db" if os.getenv("DOCKER_ENV") else "localhost")
    user = os.getenv("DB_USER", os.getenv("POSTGRES_USER", "postgres"))
    password = os.getenv("DB_PASSWORD", os.getenv("POSTGRES_PASSWORD", "password"))
    database = os.getenv("DB_NAME", os.getenv("POSTGRES_DB", "cert_monitor"))
    port = os.getenv("DB_PORT", "5432" if os.getenv("DOCKER_ENV") else "5434")
    return psycopg2.connect(
        host=host,
        user=user,
        password=password,
        dbname=database,
        port=port,
    )


def _record_task_run_started(spider_name: str) -> None:
    try:
        with _sync_db_connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE crawler_tasks
                    SET last_run_at = NOW(),
                        total_runs = COALESCE(total_runs, 0) + 1
                    WHERE spider_id = %s
                    """,
                    (spider_name,),
                )
    except Exception as exc:
        print(f"Failed to record task start for {spider_name}: {exc}")


def _record_task_run_finished(spider_name: str, success: bool) -> None:
    try:
        with _sync_db_connect() as conn:
            with conn.cursor() as cur:
                column = "successful_runs" if success else "failed_runs"
                cur.execute(
                    f"""
                    UPDATE crawler_tasks
                    SET {column} = COALESCE({column}, 0) + 1
                    WHERE spider_id = %s
                    """,
                    (spider_name,),
                )
    except Exception as exc:
        print(f"Failed to record task finish for {spider_name}: {exc}")


def _cleanup_finished_spiders() -> None:
    finished = []
    for spider_name, meta in RUNNING_SPIDERS.items():
        proc = meta["proc"]
        if proc.poll() is None:
            continue

        if not meta.get("result_recorded"):
            success = bool(meta.get("success_notified")) or proc.returncode == 0
            _record_task_run_finished(spider_name, success=success)
            meta["result_recorded"] = True

        finished.append(spider_name)

    for spider_name in finished:
        del RUNNING_SPIDERS[spider_name]


async def _upsert_medical_ai_keyword(
    db: AsyncSession,
    *,
    keyword_type: str,
    keyword: str,
    enabled: bool = True,
    source: str = "manual",
) -> bool:
    cleaned = _clean_text(keyword)
    if not cleaned:
        return False

    existing = await db.execute(
        text(
            """
            SELECT id
            FROM medical_ai_keywords
            WHERE LOWER(keyword) = LOWER(:keyword)
            LIMIT 1
            """
        ),
        {"keyword": cleaned},
    )
    existing_id = existing.scalar_one_or_none()

    if existing_id:
        await db.execute(
            text(
                """
                UPDATE medical_ai_keywords
                SET type = :type,
                    keyword = :keyword,
                    enabled = :enabled,
                    source = :source,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
                """
            ),
            {
                "id": existing_id,
                "type": keyword_type,
                "keyword": cleaned,
                "enabled": enabled,
                "source": source,
            },
        )
        return False

    await db.execute(
        text(
            """
            INSERT INTO medical_ai_keywords (type, keyword, enabled, source, updated_at)
            VALUES (:type, :keyword, :enabled, :source, CURRENT_TIMESTAMP)
            """
        ),
        {
            "type": keyword_type,
            "keyword": cleaned,
            "enabled": enabled,
            "source": source,
        },
    )
    return True


async def _insert_medical_ai_keyword_if_missing(
    db: AsyncSession,
    *,
    keyword_type: str,
    keyword: str,
    enabled: bool = True,
    source: str = "manual",
) -> bool:
    cleaned = _clean_text(keyword)
    if not cleaned:
        return False

    result = await db.execute(
        text(
            """
            INSERT INTO medical_ai_keywords (type, keyword, enabled, source, updated_at)
            SELECT :type, :keyword, :enabled, :source, CURRENT_TIMESTAMP
            WHERE NOT EXISTS (
                SELECT 1
                FROM medical_ai_keywords
                WHERE LOWER(keyword) = LOWER(:keyword)
            )
            RETURNING id
            """
        ),
        {
            "type": keyword_type,
            "keyword": cleaned,
            "enabled": enabled,
            "source": source,
        },
    )
    return result.scalar_one_or_none() is not None


def _is_medical_source(source_agency: str) -> bool:
    source = (source_agency or "").upper()
    return any(token in source for token in MEDICAL_SOURCE_TOKENS)


def _infer_data_type(source_agency: str) -> str:
    source = (source_agency or "").upper()
    if "RECALL" in source:
        return "召回记录"
    if "APPLICATION" in source or "510K" in source:
        return "申请记录"
    if "EVENT" in source:
        return "事件报告"
    if "REGISTRATION" in source or "EUDAMED" in source or "MANUFACTURERS" in source or "NMPA" in source:
        return "注册记录"
    if "GUIDANCE" in source:
        return "指导文档"
    if "CUSTOMS" in source or "EBTI" in source or "CBP" in source:
        return "海关案例"
    return "医疗监管数据"


def _category_filter_sql(category: str):
    cat = (category or "").upper()
    if cat == "RECALL":
        return " AND source_agency ILIKE '%RECALL%'", {}
    if cat == "EVENT":
        return " AND source_agency ILIKE '%EVENT%'", {}
    if cat == "REGISTRATION":
        return (
            " AND (source_agency ILIKE '%REGISTRATION%' OR source_agency ILIKE '%EUDAMED%' OR source_agency ILIKE '%MANUFACTURERS%' OR source_agency ILIKE '%NMPA%')",
            {},
        )
    if cat == "GUIDANCE":
        return " AND source_agency ILIKE '%GUIDANCE%'", {}
    if cat == "CUSTOMS":
        return " AND (source_agency ILIKE '%CUSTOMS%' OR source_agency ILIKE '%EBTI%' OR source_agency ILIKE '%CBP%')", {}
    if cat == "APPLICATION":
        return " AND source_agency ILIKE '%APPLICATION%'", {}
    return "", {}


def _medical_module_sql(module: str):
    mod = (module or "").upper()
    if mod == "RECALL":
        return " AND source_agency ILIKE '%RECALL%'"
    if mod == "EVENT":
        return " AND source_agency ILIKE '%EVENT%'"
    if mod == "REGISTRATION":
        return (
            " AND (source_agency ILIKE '%REGISTRATION%' "
            "OR source_agency ILIKE '%EUDAMED%' "
            "OR source_agency ILIKE '%MANUFACTURERS%' "
            "OR source_agency ILIKE '%NMPA%')"
        )
    if mod == "GUIDANCE":
        return " AND source_agency ILIKE '%GUIDANCE%'"
    if mod == "CUSTOMS":
        return (
            " AND (source_agency ILIKE '%CUSTOMS%' "
            "OR source_agency ILIKE '%EBTI%' "
            "OR source_agency ILIKE '%CBP%' "
            "OR source_agency ILIKE '%RULING%')"
        )
    if mod == "APPLICATION":
        return " AND (source_agency ILIKE '%APPLICATION%' OR source_agency ILIKE '%510K%')"
    return ""


MEDICAL_HIGH_RISK_MODULES = (
    "REGISTRATION",
    "APPLICATION",
    "RECALL",
    "EVENT",
    "GUIDANCE",
    "CUSTOMS",
)

MEDICAL_MODULE_LABELS = {
    "REGISTRATION": "注册记录",
    "APPLICATION": "申请记录",
    "RECALL": "召回记录",
    "EVENT": "不良事件",
    "GUIDANCE": "指导文档",
    "CUSTOMS": "海关案例",
}


def _medical_source_condition_sql() -> str:
    clauses = [
        f"source_agency ILIKE '%{token}%'"
        for token in MEDICAL_SOURCE_TOKENS
    ]
    return "(" + " OR ".join(clauses) + ")"


def _medical_module_condition_sql(module: str) -> str:
    return _medical_module_sql(module).removeprefix(" AND ").strip()


def _infer_medical_module(source_agency: str) -> str:
    source = (source_agency or "").upper()
    if "RECALL" in source:
        return "RECALL"
    if "APPLICATION" in source or "510K" in source:
        return "APPLICATION"
    if "EVENT" in source:
        return "EVENT"
    if "GUIDANCE" in source:
        return "GUIDANCE"
    if "CUSTOMS" in source or "EBTI" in source or "CBP" in source or "RULING" in source:
        return "CUSTOMS"
    if (
        "REGISTRATION" in source
        or "EUDAMED" in source
        or "MANUFACTURERS" in source
        or "NMPA" in source
    ):
        return "REGISTRATION"
    return "REGISTRATION"


def _infer_medical_country(source_agency: str) -> str:
    source = (source_agency or "").upper()
    if source.startswith("US_"):
        return "美国"
    if source.startswith("EU_"):
        return "欧盟"
    if source.startswith("JP_"):
        return "日本"
    if source.startswith("KR_"):
        return "韩国"
    if source.startswith("TW_"):
        return "台湾"
    if source.startswith("CN_"):
        return "中国"
    return "其他"


def _medical_country_sql(country: str) -> str:
    mapping = {
        "美国": "source_agency ILIKE 'US_%'",
        "欧盟": "source_agency ILIKE 'EU_%'",
        "日本": "source_agency ILIKE 'JP_%'",
        "韩国": "source_agency ILIKE 'KR_%'",
        "台湾": "source_agency ILIKE 'TW_%'",
        "中国": "source_agency ILIKE 'CN_%'",
        "其他": (
            "source_agency NOT ILIKE 'US_%' AND source_agency NOT ILIKE 'EU_%' "
            "AND source_agency NOT ILIKE 'JP_%' AND source_agency NOT ILIKE 'KR_%' "
            "AND source_agency NOT ILIKE 'TW_%' AND source_agency NOT ILIKE 'CN_%'"
        ),
    }
    return mapping.get(country or "", "")


def _row_to_dict(row):
    if hasattr(row, "_mapping"):
        return dict(row._mapping)
    if isinstance(row, dict):
        return dict(row)
    return dict(row or {})


def _serialize_medical_high_risk_item(row):
    item = _row_to_dict(row)
    context = _extract_medical_context(row)
    module = _infer_medical_module(_row_value(row, "source_agency"))
    received_date = _row_value(row, "publish_date") or _row_value(row, "crawled_at")
    item.update(
        {
            "module": module,
            "module_label": MEDICAL_MODULE_LABELS.get(module, "高风险记录"),
            "country": _infer_medical_country(_row_value(row, "source_agency")),
            "device_name": context.get("device_name") or _clean_text(_row_value(row, "title")),
            "applicant": context.get("manufacturer") or "",
            "proprietary_name": context.get("proprietary_name") or "",
            "received_date": received_date,
            "remark": _clean_text(_row_value(row, "analysis_reason")),
        }
    )
    return item


def _extract_labeled_value(text: str, labels: list[str]) -> str:
    for label in labels:
        pattern = rf"{label}\s*[:：]\s*([^|;\n]+)"
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return _clean_text(match.group(1))
    return ""


def _extract_medical_context(row) -> dict:
    title = _clean_text(_row_value(row, "title"))
    content = _clean_text(_row_value(row, "content"))
    summary = _clean_text(_row_value(row, "summary"))
    source_agency = _clean_text(_row_value(row, "source_agency"))

    combined_text = " | ".join([part for part in [title, summary, content] if part])
    title_head = title.split("|")[0].strip() if title else ""

    manufacturer = _extract_labeled_value(
        combined_text,
        [
            "Manufacturer",
            "Applicant",
            "Company",
            "製造商",
            "申请人",
            "申請商",
            "제조사",
            "업체명",
        ],
    )
    proprietary_name = _extract_labeled_value(
        combined_text,
        [
            "Primary DI",
            "Proprietary Name",
            "Trade Name",
            "Brand",
            "品名",
            "產品名稱",
            "商品名",
        ],
    )
    intended_use = _extract_labeled_value(
        combined_text,
        [
            "Intended Use",
            "Use",
            "用途",
            "适用范围",
            "適應症",
            "预期用途",
        ],
    )

    paren_match = re.search(r"\(([^()]{2,160})\)", title_head)
    if not manufacturer and paren_match:
        candidate = _clean_text(paren_match.group(1))
        if candidate and not re.search(r"\d{3,}", candidate):
            manufacturer = candidate
    if not manufacturer and title_head.endswith(")") and "(" in title_head:
        candidate = _clean_text(title_head.split("(", 1)[1][:-1])
        if candidate and not re.search(r"\d{3,}", candidate):
            manufacturer = candidate

    device_name = title_head
    if manufacturer:
        device_name = _clean_text(re.sub(rf"\s*\({re.escape(manufacturer)}\)\s*", " ", title_head))

    if not proprietary_name:
        proprietary_name = device_name

    if not device_name:
        device_name = title

    product_description = summary or content or title

    return {
        "source_agency": source_agency,
        "data_type": _infer_data_type(source_agency),
        "device_name": device_name,
        "manufacturer": manufacturer,
        "proprietary_name": proprietary_name,
        "product_description": product_description,
        "intended_use": intended_use,
        "title": title,
        "summary": summary,
        "content": content,
        "full_text": " ".join(
            part
            for part in [device_name, manufacturer, proprietary_name, product_description, intended_use, title, content]
            if part
        ).lower(),
    }


def _match_keyword_in_text(text: str, keywords: list[str]):
    haystack = (text or "").lower()
    for keyword in keywords:
        if keyword and keyword in haystack:
            return {"keyword": keyword, "field": "full_text", "value": text}
    return None


def _collect_keyword_hits(text: str, keywords: list[str]) -> list[str]:
    haystack = (text or "").lower()
    hits = []
    seen = set()
    for keyword in keywords:
        normalized = _clean_text(keyword)
        if not normalized:
            continue
        key = normalized.lower()
        if key in seen:
            continue
        if key in haystack:
            seen.add(key)
            hits.append(normalized)
    return hits


def _match_keyword_in_medical_context(context: dict, keywords: list[str]):
    # Manufacturer is the primary business control point for whitelist/blacklist.
    field_priority = [
        ("manufacturer", context.get("manufacturer", "")),
        ("proprietary_name", context.get("proprietary_name", "")),
        ("device_name", context.get("device_name", "")),
        ("product_description", context.get("product_description", "")),
        ("intended_use", context.get("intended_use", "")),
    ]

    for field_name, value in field_priority:
        normalized = (value or "").lower()
        if not normalized:
            continue
        for keyword in keywords:
            if keyword and keyword in normalized:
                return {"keyword": keyword, "field": field_name, "value": value}
    return None


def _build_analysis_filter_query(filters: dict | None, select_clause: str = "SELECT *") -> tuple[str, dict]:
    filters = filters or {}
    query = f"{select_clause} FROM news_updates WHERE is_deleted = FALSE"
    params = {}

    if filters.get("keyword"):
        query += " AND (title ILIKE :kw OR content ILIKE :kw OR summary ILIKE :kw)"
        params["kw"] = f"%{filters['keyword']}%"

    if filters.get("country"):
        query += " AND source_agency = :source"
        params["source"] = filters["country"]

    if filters.get("source"):
        query += " AND source_agency = :source"
        params["source"] = filters["source"]

    if filters.get("risk_level"):
        if filters["risk_level"] == "NULL":
            query += " AND (risk_level IS NULL OR risk_level = 'NULL' OR risk_level = 'NONE')"
        else:
            query += " AND risk_level = :risk"
            params["risk"] = filters["risk_level"]

    if filters.get("matched_keywords"):
        query += " AND keywords ILIKE :matched_kw"
        params["matched_kw"] = f"%{filters['matched_keywords']}%"

    if filters.get("category"):
        category_clause, _ = _category_filter_sql(filters["category"])
        query += category_clause

    if filters.get("start_date"):
        query += " AND publish_date >= :start"
        params["start"] = filters["start_date"]

    if filters.get("end_date"):
        query += " AND publish_date <= :end"
        params["end"] = filters["end_date"]

    return query, params

class KeywordCreate(BaseModel):
    type: str # 'BLACKLIST' or 'WHITELIST'
    keyword: str
    enabled: Optional[bool] = True
    source: Optional[str] = "manual"


class NewsKeywordCreate(BaseModel):
    keyword: str
    
class AnalysisRunRequest(BaseModel):
    batch_size: Optional[int] = 10
    filters: Optional[dict] = None


class CrawlerTaskCreate(BaseModel):
    name: str
    spider_id: str
    cron_expression: str
    enabled: bool = True
    keywords: Optional[str] = None
    max_records: int = 100
    description: Optional[str] = None


class BatchDeleteRequest(BaseModel):
    ids: List[int]
    permanent: bool = False
    all_selected: bool = False
    filters: Optional[dict] = None


class BatchRestoreRequest(BaseModel):
    ids: List[int]
    all_selected: bool = False
    filters: Optional[dict] = None


class CrawlerTaskUpdate(BaseModel):
    name: Optional[str] = None
    cron_expression: Optional[str] = None
    enabled: Optional[bool] = None
    keywords: Optional[str] = None
    max_records: Optional[int] = None
    description: Optional[str] = None


# --- Websocket & Notification ---


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


class Notification(BaseModel):
    type: str  # e.g. 'new_item', 'stat_update'
    data: dict


@app.post("/api/internal/notify")
async def internal_notify(notification: Notification):
    """Internal endpoint for spiders/workers to push updates to frontend"""
    await manager.broadcast(notification.dict())
    if notification.type == "spider_finished":
        spider_name = notification.data.get("spider_name")
        if spider_name in RUNNING_SPIDERS:
            RUNNING_SPIDERS[spider_name]["success_notified"] = True
        item_ids = notification.data.get("item_ids") or []
        await enqueue_auto_analysis(item_ids)
    return {"status": "ok"}


# --- Scheduler & Crawler Logic ---


async def run_analysis_job(target_ids: List[int] = None, filters: dict = None):
    """Scheduled job to analyze new news items with AI. If target_ids provided, analyze those specifically. If filters provided, analyze matching."""
    global STOP_ANALYSIS, ANALYSIS_IS_RUNNING

    if ANALYSIS_IS_RUNNING:
        print("Analysis job already running. Skipping.")
        return

    STOP_ANALYSIS = False  # Reset flag at start
    ANALYSIS_IS_RUNNING = True

    # Use a new session

    async with AsyncSessionLocal() as db:
        try:
            rows = []
            processed_count = 0
            if target_ids:
                # Manual Batch Analysis (Specific IDs)
                # Ensure we don't analyze deleted items even if passed
                result = await db.execute(
                    text(
                        "SELECT * FROM news_updates WHERE id = ANY(:ids) AND is_deleted = FALSE"
                    ),
                    {"ids": target_ids},
                )
                rows = result.mappings().all()
                print(f"AI Analysis (Manual IDs): Processing {len(rows)} items.")

            elif filters:
                # Manual Batch Analysis (By Filters - Select All)
                # Exclude deleted items
                query, params = _build_analysis_filter_query(filters)

                if filters.get("whitelist_only"):
                    query += " ORDER BY id DESC"
                    result = await db.execute(text(query), params)
                    candidate_rows = result.mappings().all()
                    whitelist_res = await db.execute(
                        text("SELECT keyword FROM medical_ai_keywords WHERE type = 'WHITELIST'")
                    )
                    whitelist_keywords = [r[0].lower() for r in whitelist_res.fetchall()]
                    rows = []
                    for candidate in candidate_rows:
                        if len(rows) >= filters.get("limit", 500):
                            break
                        context = _extract_medical_context(candidate)
                        if _match_keyword_in_medical_context(context, whitelist_keywords):
                            rows.append(candidate)
                    print(
                        f"AI Analysis (Whitelist Rejudge): Processing {len(rows)} whitelisted items."
                    )
                else:
                    # Capping dynamically depending on the request limit provided in filters, defaulting to 500
                    limit = filters.get("limit", 500)
                    query += " LIMIT :limit"
                    params["limit"] = limit

                    result = await db.execute(text(query), params)
                    rows = result.mappings().all()
                    print(f"AI Analysis (Bulk Filter): Processing {len(rows)} items with limit {limit}.")

            else:
                # Scheduled Job: Process pending items
                # Limit to avoid overload
                # Exclude deleted items
                result = await db.execute(
                    text(
                        "SELECT * FROM news_updates WHERE risk_level IS NULL AND is_deleted = FALSE ORDER BY id DESC LIMIT 5"
                    )
                )
                rows = result.mappings().all()
                if rows:
                    print(f"AI Analysis (Scheduled): Found {len(rows)} new items.")

            if not rows:
                await manager.broadcast(
                    {
                        "type": "analysis_empty",
                        "data": {"message": "当前筛选条件下没有可判断数据", "total": 0},
                    }
                )
                return

            await manager.broadcast(
                {
                    "type": "analysis_started",
                    "data": {"total": len(rows)},
                }
            )

            # Fetch keywords for pre-filtering
            whitelist_res = await db.execute(text("SELECT keyword FROM medical_ai_keywords WHERE type = 'WHITELIST'"))
            whitelist_keywords = [r[0].lower() for r in whitelist_res.fetchall()]
            
            blacklist_res = await db.execute(text("SELECT keyword FROM medical_ai_keywords WHERE type = 'BLACKLIST'"))
            blacklist_keywords = [r[0].lower() for r in blacklist_res.fetchall()]

            news_keyword_res = await db.execute(
                text("SELECT keyword FROM news_query_keywords ORDER BY keyword ASC")
            )
            news_keywords = [_clean_text(r[0]) for r in news_keyword_res.fetchall() if _clean_text(r[0])]

            total_items = len(rows)
            for i, row in enumerate(rows):
                if STOP_ANALYSIS:
                    print("AI Analysis stopped by user.")
                    break

                # Broadcast Progress
                await manager.broadcast(
                    {
                        "type": "analysis_progress",
                        "data": {"current": i + 1, "total": total_items},
                    }
                )

                title = _row_value(row, "title")
                content = _row_value(row, "content")
                source_agency = _row_value(row, "source_agency")
                medical_context = _extract_medical_context(row)

                if _is_medical_source(source_agency):
                    whitelist_match = _match_keyword_in_medical_context(
                        medical_context, whitelist_keywords
                    )
                    blacklist_match = _match_keyword_in_medical_context(
                        medical_context, blacklist_keywords
                    )
                else:
                    fallback_text = f"{title} {content}".strip()
                    whitelist_match = _match_keyword_in_text(
                        fallback_text, whitelist_keywords
                    )
                    blacklist_match = _match_keyword_in_text(
                        fallback_text, blacklist_keywords
                    )

                # Check whitelist first (if whitelisted, it MUST go through AI)
                is_whitelisted = whitelist_match is not None

                # Check blacklist (if blacklisted and NOT whitelisted, skip AI)
                is_blacklisted = blacklist_match is not None
                explicit_hits = []
                
                if is_blacklisted and not is_whitelisted:
                    risk = "LOW"
                    matched_field = blacklist_match["field"]
                    matched_keyword = blacklist_match["keyword"]
                    reason = (
                        "System automatically assigned LOW risk due to "
                        f"Blacklist match on {matched_field}: {matched_keyword}"
                    )
                    confidence = 1.0
                    keywords_str = matched_keyword
                    products_str = ""
                    print(f"Skipping AI (Blacklist match): {title[:30]}")
                else:
                    # 2. Analyze
                    # Run sync AI call in thread to avoid blocking event loop
                    if _is_medical_source(source_agency):
                        analysis_result = await asyncio.to_thread(
                            ai_service.analyze_medical_device_relevance,
                            data_type=medical_context["data_type"],
                            device_name=medical_context["device_name"],
                            manufacturer=medical_context["manufacturer"],
                            proprietary_name=medical_context["proprietary_name"],
                            product_description=medical_context["product_description"],
                            intended_use=medical_context["intended_use"],
                            title=medical_context["title"],
                            summary=medical_context["summary"],
                            content=medical_context["content"],
                            country=source_agency,
                            source_agency=source_agency,
                        )
                    else:
                        explicit_hits = _collect_keyword_hits(
                            " ".join(
                                [
                                    title or "",
                                    _row_value(row, "summary") or "",
                                    content or "",
                                ]
                            ),
                            news_keywords,
                        )
                        analysis_result = await asyncio.to_thread(
                            ai_service.analyze_certification_risk,
                            title=title,
                            content=content or "",
                            summary=_row_value(row, "summary") or title,
                            country=source_agency,
                            managed_keywords=news_keywords,
                        )

                    risk = analysis_result.get("riskLevel", "LOW")
                    reason = analysis_result.get("reason", "")
                    confidence = analysis_result.get("confidence", 0.0)
                    is_related = risk == "HIGH"  # Simple derivation or from result

                    keywords_list = analysis_result.get("keywords", [])
                    if not _is_medical_source(source_agency) and explicit_hits:
                        keywords_list = list(dict.fromkeys(explicit_hits + keywords_list))
                    keywords_str = ", ".join(keywords_list) if keywords_list else ""

                    products_list = analysis_result.get("products", [])
                    products_str = ", ".join(products_list) if products_list else ""

                # 3. Update DB
                await db.execute(
                    text(
                        """
                        UPDATE news_updates 
                        SET risk_level = :risk, 
                            analysis_reason = :reason,
                            confidence = :conf,
                            keywords = :kws,
                            affected_products = :products,
                            status = 'ANALYZED',
                            analyzed_at = CURRENT_TIMESTAMP,
                            risk_updated_at = CURRENT_TIMESTAMP
                        WHERE id = :id
                        """
                    ),
                    {
                        "risk": risk,
                        "reason": reason,
                        "conf": confidence,
                        "kws": keywords_str,
                        "products": products_str,
                        "id": row.id,
                    },
                )
                await db.commit()  # <--- Commit immediately so stats queries see it

                # Notify frontend of single item update
                await manager.broadcast(
                    {
                        "type": "item_updated",
                        "data": {
                            "id": row.id,
                            "risk_level": risk,
                            "affected_products": products_str,
                        },
                    }
                )
                processed_count += 1

            # await db.commit() # Removed (Moved inside loop)

        except Exception as e:
            print(f"Error in run_analysis_job: {e}")
            await db.rollback()
            await manager.broadcast(
                {
                    "type": "analysis_error",
                    "data": {"message": str(e)},
                }
            )
        finally:
            ANALYSIS_IS_RUNNING = False
            await manager.broadcast(
                {
                    "type": "analysis_complete",
                    "data": {
                        "processed": locals().get("processed_count", 0),
                        "total": locals().get("total_items", 0),
                    },
                }
            )
            print("AI Analysis Finished. Flag reset.")


async def enqueue_auto_analysis(item_ids: List[int]):
    global AUTO_ANALYSIS_WORKER

    clean_ids = {int(item_id) for item_id in item_ids if str(item_id).isdigit()}
    if not clean_ids:
        return

    AUTO_ANALYSIS_QUEUE.update(clean_ids)
    await manager.broadcast(
        {
            "type": "auto_analysis_queued",
            "data": {
                "count": len(clean_ids),
                "queued_total": len(AUTO_ANALYSIS_QUEUE),
            },
        }
    )

    if AUTO_ANALYSIS_WORKER and not AUTO_ANALYSIS_WORKER.done():
        return

    AUTO_ANALYSIS_WORKER = asyncio.create_task(process_auto_analysis_queue())


async def process_auto_analysis_queue():
    while AUTO_ANALYSIS_QUEUE:
        if ANALYSIS_IS_RUNNING:
            await asyncio.sleep(1)
            continue

        batch = sorted(AUTO_ANALYSIS_QUEUE)
        AUTO_ANALYSIS_QUEUE.clear()
        print(f"Auto AI Analysis: processing {len(batch)} crawled items.")
        await manager.broadcast(
            {
                "type": "auto_analysis_started",
                "data": {"count": len(batch)},
            }
        )
        await run_analysis_job(target_ids=batch)


@app.get("/api/analysis/status")
async def get_analysis_status():
    return {"isRunning": ANALYSIS_IS_RUNNING}


@app.get("/api/analysis/keywords")
async def get_analysis_keywords(db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        text(
            """
            SELECT id, type, keyword, enabled, source, created_at, updated_at
            FROM medical_ai_keywords
            ORDER BY type ASC, keyword ASC
            """
        )
    )
    rows = res.mappings().all()
    
    blacklist = [r for r in rows if r["type"] == 'BLACKLIST']
    whitelist = [r for r in rows if r["type"] == 'WHITELIST']
    
    return {
        "blacklist": blacklist,
        "whitelist": whitelist
    }

@app.post("/api/analysis/keywords", dependencies=[Depends(require_admin)])
async def add_analysis_keyword(kw: KeywordCreate, db: AsyncSession = Depends(get_db)):
    try:
        await _upsert_medical_ai_keyword(
            db,
            keyword_type=kw.type,
            keyword=kw.keyword,
            enabled=kw.enabled if kw.enabled is not None else True,
            source=kw.source or "manual",
        )
        await db.commit()
        return {"message": "Keyword added"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/analysis/keywords/{kw_id}", dependencies=[Depends(require_admin)])
async def delete_analysis_keyword(kw_id: int, db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(
            text("DELETE FROM medical_ai_keywords WHERE id = :id"),
            {"id": kw_id}
        )
        await db.commit()
        return {"message": "Keyword deleted"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analysis/keywords/reset", dependencies=[Depends(require_admin)])
async def reset_analysis_keywords(db: AsyncSession = Depends(get_db)):
    try:
        # Clear existing
        await db.execute(text("DELETE FROM medical_ai_keywords"))
        
        # Insert defaults
        defaults = [
            ("BLACKLIST", "MEVIS MEDICAL SOLUTIONS AG"),
            ("BLACKLIST", "PIE MEDICAL IMAGING"),
            ("BLACKLIST", "CryoConcepts LP"),
            ("BLACKLIST", "VISIA Imaging S.r.l."),
            ("BLACKLIST", "JOHNSON & JOHNSON PROFESSIONALS, INC."),
            ("BLACKLIST", "OPTMED, INC."),
            ("BLACKLIST", "HOWMEDICA CORP."),
            ("WHITELIST", "canfiled")
        ]
        
        for t, k in defaults:
            await db.execute(
                text(
                    """
                    INSERT INTO medical_ai_keywords (type, keyword, enabled, source, updated_at)
                    VALUES (:t, :k, TRUE, 'default', CURRENT_TIMESTAMP)
                    """
                ),
                {"t": t, "k": k}
            )
            
        await db.commit()
        return {"message": "Keywords reset to defaults"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analysis/keywords/export")
async def export_analysis_keywords(db: AsyncSession = Depends(get_db)):
    try:
        res = await db.execute(
            text(
                """
                SELECT type, keyword, enabled, source, created_at, updated_at
                FROM medical_ai_keywords
                ORDER BY type ASC, keyword ASC
                """
            )
        )
        rows = [dict(row._mapping) for row in res.fetchall()]
        blacklist = [row for row in rows if row["type"] == "BLACKLIST"]
        whitelist = [row for row in rows if row["type"] == "WHITELIST"]
        return {
            "blacklist": blacklist,
            "whitelist": whitelist,
            "counts": {
                "blacklist": len(blacklist),
                "whitelist": len(whitelist),
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/news/keywords")
async def get_news_keywords(db: AsyncSession = Depends(get_db)):
    try:
        result = await db.execute(
            text(
                "SELECT id, keyword, created_at FROM news_query_keywords ORDER BY keyword ASC"
            )
        )
        rows = result.mappings().all()
        return {
            "keywords": rows,
            "total": len(rows),
            "file_path": str(NEWS_KEYWORDS_FILE),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/news/keywords", dependencies=[Depends(require_admin)])
async def add_news_keyword(kw: NewsKeywordCreate, db: AsyncSession = Depends(get_db)):
    keyword = _clean_text(kw.keyword)
    if not keyword:
        raise HTTPException(status_code=400, detail="Keyword is required")
    try:
        await db.execute(
            text(
                """
                INSERT INTO news_query_keywords (keyword)
                VALUES (:keyword)
                ON CONFLICT (keyword) DO NOTHING
                """
            ),
            {"keyword": keyword},
        )
        await db.commit()

        rows = (
            await db.execute(
                text("SELECT keyword FROM news_query_keywords ORDER BY keyword ASC")
            )
        ).fetchall()
        _write_news_keywords_file([row.keyword for row in rows])
        return {"message": "Keyword added"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/news/keywords/{kw_id}", dependencies=[Depends(require_admin)])
async def delete_news_keyword(kw_id: int, db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(
            text("DELETE FROM news_query_keywords WHERE id = :id"),
            {"id": kw_id},
        )
        await db.commit()

        rows = (
            await db.execute(
                text("SELECT keyword FROM news_query_keywords ORDER BY keyword ASC")
            )
        ).fetchall()
        _write_news_keywords_file([row.keyword for row in rows])
        return {"message": "Keyword deleted"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/news/keywords/init-from-file", dependencies=[Depends(require_admin)])
async def init_news_keywords_from_file(db: AsyncSession = Depends(get_db)):
    try:
        keywords = _read_news_keywords_file()
        await db.execute(text("DELETE FROM news_query_keywords"))
        for keyword in keywords:
            await db.execute(
                text("INSERT INTO news_query_keywords (keyword) VALUES (:keyword)"),
                {"keyword": keyword},
            )
        await db.commit()
        return {"message": "Keywords initialized from file", "count": len(keywords)}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/news/keywords/sync-to-file", dependencies=[Depends(require_admin)])
async def sync_news_keywords_to_file(db: AsyncSession = Depends(get_db)):
    try:
        rows = (
            await db.execute(
                text("SELECT keyword FROM news_query_keywords ORDER BY keyword ASC")
            )
        ).fetchall()
        keywords = [row.keyword for row in rows]
        _write_news_keywords_file(keywords)
        return {
            "message": "Keywords synced to file",
            "count": len(keywords),
            "file_path": str(NEWS_KEYWORDS_FILE),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analysis/run", dependencies=[Depends(require_admin)])
async def run_analysis_manually(req: AnalysisRunRequest, background_tasks: BackgroundTasks):
    if ANALYSIS_IS_RUNNING:
        raise HTTPException(status_code=400, detail="Analysis is already running")
    
    filters = req.filters or {}
    background_tasks.add_task(run_analysis_job, None, filters)
    return {"message": "Analysis started in background"}


@app.post("/api/analysis/estimate")
async def estimate_analysis_manually(req: AnalysisRunRequest, db: AsyncSession = Depends(get_db)):
    filters = dict(req.filters or {})
    requested_limit = int(filters.get("limit") or req.batch_size or 10)
    requested_limit = max(1, min(requested_limit, 500))

    try:
        if filters.get("whitelist_only"):
            query, params = _build_analysis_filter_query(filters)
            query += " ORDER BY id DESC"
            candidate_rows = (await db.execute(text(query), params)).mappings().all()
            whitelist_res = await db.execute(
                text("SELECT keyword FROM medical_ai_keywords WHERE type = 'WHITELIST'")
            )
            whitelist_keywords = [r[0].lower() for r in whitelist_res.fetchall()]
            matched_count = 0
            for candidate in candidate_rows:
                context = _extract_medical_context(candidate)
                if _match_keyword_in_medical_context(context, whitelist_keywords):
                    matched_count += 1
            total = matched_count
        else:
            query, params = _build_analysis_filter_query(filters, "SELECT COUNT(*)")
            total = (await db.execute(text(query), params)).scalar() or 0

        estimated_to_process = min(total, requested_limit)
        return {
            "total": total,
            "estimated_to_process": estimated_to_process,
            "requested_limit": requested_limit,
            "mode": "all" if requested_limit >= 500 and filters.get("limit", requested_limit) >= 500 else "specified",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analysis/rejudge-whitelist", dependencies=[Depends(require_admin)])
async def rejudge_whitelist_data(background_tasks: BackgroundTasks):
    if ANALYSIS_IS_RUNNING:
        raise HTTPException(status_code=400, detail="Analysis is already running")

    filters = {
        "whitelist_only": True,
        "limit": 500,
    }
    background_tasks.add_task(run_analysis_job, None, filters)
    return {"message": "Whitelist data re-analysis started in background"}

def run_spider(spider_name: str, keywords: str = None, max_records: int = 100):
    """Sync function to run spider with args, used by Scheduler"""
    python_exec = sys.executable or "python3"
    cmd = [python_exec, "-m", "scrapy", "crawl", spider_name]

    # Add Arguments
    if keywords:
        cmd.extend(["-a", f"keywords={keywords}"])
    # Always pass max_items so spiders can control their crawl range
    cmd.extend(["-a", f"max_items={max_records}"])

    env = os.environ.copy()
    if os.getenv("DB_PORT"):
        env["DB_PORT"] = os.getenv("DB_PORT")

    cwd = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    try:
        _record_task_run_started(spider_name)
        proc = subprocess.Popen(cmd, cwd=cwd, env=env)
        RUNNING_SPIDERS[spider_name] = {
            "proc": proc,
            "success_notified": False,
            "result_recorded": False,
        }
        print(
            f"Started scheduled spider: {spider_name} (PID: {proc.pid}) Args: {keywords} Max: {max_records} Python: {python_exec}"
        )
    except Exception as e:
        _record_task_run_finished(spider_name, success=False)
        print(f"Failed to start spider {spider_name}: {e}")


async def load_scheduled_tasks():
    """Load enabled tasks from DB and schedule them"""
    print("Loading crawler tasks from DB...")
    scheduler.remove_all_jobs()

    # Scheduled AI Job Disabled by User Request (Manual Only)
    # scheduler.add_job(
    #    run_analysis_job, IntervalTrigger(seconds=30), id="ai_analysis", max_instances=1
    # )

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            text("SELECT * FROM crawler_tasks WHERE enabled = TRUE")
        )
        tasks = result.mappings().all()

        for task in tasks:
            try:
                # Parse Cron (Simple 5 part)
                # e.g. "0 8 * * *" -> CronTrigger.from_crontab(expr)
                trigger = CronTrigger.from_crontab(task.cron_expression)

                scheduler.add_job(
                    run_spider,
                    trigger,
                    args=[task.spider_id, task.keywords, task.max_records],
                    id=f"task_{task.id}",
                    name=task.name,
                )
                print(f"Scheduled Task: {task.name} ({task.cron_expression})")
            except Exception as e:
                print(f"Failed to schedule task {task.name}: {e}")


async def refresh_scheduler():
    """Helper to refresh scheduler after DB changes"""
    await load_scheduled_tasks()


@app.on_event("startup")
async def startup_event():
    await ensure_app_schema(engine)
    scheduler.start()
    await load_scheduled_tasks()
    print("Scheduler started.")


@app.on_event("shutdown")
def shutdown_event():
    scheduler.shutdown()
    for name, meta in RUNNING_SPIDERS.items():
        proc = meta["proc"]
        if proc.poll() is None:
            proc.terminate()


# --- Task API Endpoints ---


@app.get("/api/tasks")
async def get_tasks(db: AsyncSession = Depends(get_db)):
    # Clean up finished spiders
    _cleanup_finished_spiders()

    # Pre-calculate counts per spider from news_updates
    counts_res = await db.execute(
        text("SELECT UPPER(source_agency) as s_id, COUNT(*) as cnt FROM news_updates GROUP BY UPPER(source_agency)")
    )
    counts_map = {row["s_id"]: row["cnt"] for row in counts_res.mappings().all()}

    # Fetch tasks sorted alphabetically by region prefix (spider_id)
    res = await db.execute(text("SELECT * FROM crawler_tasks ORDER BY spider_id ASC"))
    tasks = res.mappings().all()

    enriched_tasks = []
    for t in tasks:
        job = scheduler.get_job(f"task_{t.id}")
        next_run = job.next_run_time if job else None

        is_running = t.spider_id in RUNNING_SPIDERS
        source_keys = _task_source_keys(t.spider_id)
        data_count = sum(counts_map.get(source_key, 0) for source_key in source_keys)
        total_runs = t.total_runs or 0
        successful_runs = t.successful_runs or 0
        success_rate = round((successful_runs / total_runs) * 100, 1) if total_runs else None

        enriched_tasks.append(
            {
                **dict(t),
                "next_run_at": next_run,
                "is_running": is_running,
                "pid": RUNNING_SPIDERS[t.spider_id]["proc"].pid if is_running else None,
                "data_count": data_count,
                "success_rate": success_rate,
            }
        )

    return enriched_tasks


@app.post("/api/tasks/{task_id}/stop", dependencies=[Depends(require_admin)])
async def stop_task(task_id: int, db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        text("SELECT * FROM crawler_tasks WHERE id = :id"), {"id": task_id}
    )
    task = res.mappings().first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if task.spider_id in RUNNING_SPIDERS:
        proc = RUNNING_SPIDERS[task.spider_id]["proc"]
        try:
            proc.terminate()
            proc.wait(timeout=2)
        except:
            proc.kill()

        if task.spider_id in RUNNING_SPIDERS:
            del RUNNING_SPIDERS[task.spider_id]

        return {"message": f"Spider {task.spider_id} stopped."}

    return {"message": "Spider not running"}


@app.post("/api/tasks", dependencies=[Depends(require_admin)])
async def create_task(
    task: CrawlerTaskCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    try:
        # Insert
        stmt = text(
            """
            INSERT INTO crawler_tasks (name, spider_id, cron_expression, enabled, keywords, max_records, description)
            VALUES (:name, :spider_id, :cron, :enabled, :kw, :max_r, :desc)
        """
        )
        await db.execute(
            stmt,
            {
                "name": task.name,
                "spider_id": task.spider_id,
                "cron": task.cron_expression,
                "enabled": task.enabled,
                "kw": task.keywords,
                "max_r": task.max_records,
                "desc": task.description,
            },
        )
        await db.commit()

        # Refresh Scheduler
        background_tasks.add_task(refresh_scheduler)
        return {"message": "Task created"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/tasks/{task_id}", dependencies=[Depends(require_admin)])
async def update_task(
    task_id: int,
    task: CrawlerTaskUpdate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    # Build dynamic update
    fields = task.dict(exclude_unset=True)
    if not fields:
        return {"message": "No changes"}

    set_clauses = ", ".join([f"{k} = :{k}" for k in fields.keys()])
    params = {**fields, "id": task_id}

    try:
        await db.execute(
            text(f"UPDATE crawler_tasks SET {set_clauses} WHERE id = :id"), params
        )
        await db.commit()
        background_tasks.add_task(refresh_scheduler)
        return {"message": "Task updated"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/tasks/{task_id}", dependencies=[Depends(require_admin)])
async def delete_task(
    task_id: int, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)
):
    try:
        await db.execute(
            text("DELETE FROM crawler_tasks WHERE id = :id"), {"id": task_id}
        )
        await db.commit()
        background_tasks.add_task(refresh_scheduler)
        return {"message": "Task deleted"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/tasks/{task_id}/run", dependencies=[Depends(require_admin)])
async def run_task_manually(
    task_id: int, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        text("SELECT * FROM crawler_tasks WHERE id = :id"), {"id": task_id}
    )
    task = res.mappings().first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Run async
    background_tasks.add_task(
        run_spider, task.spider_id, task.keywords, task.max_records
    )

    return {"message": f"Task {task.name} started manually"}


# --- API Endpoints ---


@app.get("/")
def read_root():
    return {"message": "Cert Risk Monitor API Live (Scheduler Active)"}


class LoginRequest(BaseModel):
    username: str
    password: str


class AppUserCreateRequest(BaseModel):
    username: str
    password: str
    display_name: Optional[str] = ""
    role: str = "viewer"
    enabled: bool = True


class AppUserUpdateRequest(BaseModel):
    display_name: Optional[str] = ""
    role: str = "viewer"
    enabled: bool = True


class AppUserPasswordRequest(BaseModel):
    password: str


@app.post("/api/auth/login")
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    username = (payload.username or "").strip()
    password = payload.password or ""
    if not username or not password:
        raise HTTPException(status_code=400, detail="请输入用户名和密码")

    result = await db.execute(
        text(
            """
            SELECT username, password_hash, display_name, role, enabled
            FROM app_users
            WHERE username = :username
            LIMIT 1
            """
        ),
        {"username": username},
    )
    user = result.mappings().first()

    if not user or not user.get("enabled"):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    if not verify_password(password, user.get("password_hash") or ""):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    role = _normalize_user_role(user.get("role"))
    token = create_auth_token(user["username"], role, ttl_hours=AUTH_TOKEN_TTL_HOURS)
    permissions = build_permissions(role)

    return {
        "token": token,
        "user": {
            "username": user["username"],
            "display_name": user.get("display_name") or user["username"],
            "role": role,
        },
        "permissions": permissions,
    }


@app.post("/api/auth/logout")
async def logout():
    return {"message": "已退出登录"}


@app.get("/api/auth/me")
async def get_current_user(request: Request, db: AsyncSession = Depends(get_db)):
    identity = get_current_user_identity(request)
    result = await db.execute(
        text(
            """
            SELECT username, display_name, role, enabled
            FROM app_users
            WHERE username = :username
            LIMIT 1
            """
        ),
        {"username": identity["username"]},
    )
    user = result.mappings().first()
    if not user or not user.get("enabled"):
        raise HTTPException(status_code=401, detail="当前账号不可用，请重新登录")

    role = _normalize_user_role(user.get("role"))
    permissions = build_permissions(role)
    return {
        "username": user["username"],
        "display_name": user.get("display_name") or user["username"],
        "role": role,
        "permissions": permissions,
        "capabilities": {
            "can_edit": role == "admin",
            "can_delete": role == "admin",
            "can_run_spiders": role == "admin",
        },
    }


@app.get("/api/admin/users", dependencies=[Depends(require_admin)])
async def list_app_users(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text(
            """
            SELECT id, username, display_name, role, enabled, created_at, updated_at
            FROM app_users
            ORDER BY created_at ASC, id ASC
            """
        )
    )
    rows = result.mappings().all()
    return [
        {
            "id": row["id"],
            "username": row["username"],
            "display_name": row.get("display_name") or row["username"],
            "role": _normalize_user_role(row.get("role")),
            "enabled": bool(row.get("enabled")),
            "created_at": row.get("created_at").isoformat() if row.get("created_at") else None,
            "updated_at": row.get("updated_at").isoformat() if row.get("updated_at") else None,
        }
        for row in rows
    ]


@app.post("/api/admin/users", dependencies=[Depends(require_admin)])
async def create_app_user(payload: AppUserCreateRequest, db: AsyncSession = Depends(get_db)):
    username = (payload.username or "").strip()
    password = payload.password or ""
    role = _normalize_user_role(payload.role)
    display_name = (payload.display_name or "").strip()

    if not username:
        raise HTTPException(status_code=400, detail="用户名不能为空")
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="密码至少需要 8 位")

    existing = await db.execute(
        text("SELECT id FROM app_users WHERE username = :username LIMIT 1"),
        {"username": username},
    )
    if existing.first():
        raise HTTPException(status_code=400, detail="用户名已存在")

    await db.execute(
        text(
            """
            INSERT INTO app_users (username, password_hash, display_name, role, enabled)
            VALUES (:username, :password_hash, :display_name, :role, :enabled)
            """
        ),
        {
            "username": username,
            "password_hash": hash_password(password),
            "display_name": display_name or username,
            "role": role,
            "enabled": payload.enabled,
        },
    )
    await db.commit()
    return {"message": "用户已创建"}


@app.put("/api/admin/users/{user_id}", dependencies=[Depends(require_admin)])
async def update_app_user(user_id: int, payload: AppUserUpdateRequest, request: Request, db: AsyncSession = Depends(get_db)):
    role = _normalize_user_role(payload.role)
    display_name = (payload.display_name or "").strip()
    current_identity = get_current_user_identity(request)

    existing = await db.execute(
        text("SELECT id, username, role FROM app_users WHERE id = :id LIMIT 1"),
        {"id": user_id},
    )
    user = existing.mappings().first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    if user["username"] == current_identity["username"] and not payload.enabled:
        raise HTTPException(status_code=400, detail="不能禁用当前登录账号")

    if user["username"] == current_identity["username"] and role != "admin":
        raise HTTPException(status_code=400, detail="不能将当前管理员账号降级")

    if user.get("role") == "admin" and role != "admin":
        admin_count_result = await db.execute(
            text("SELECT COUNT(*) FROM app_users WHERE role = 'admin' AND enabled = TRUE")
        )
        admin_count = admin_count_result.scalar() or 0
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="系统至少需要保留一个启用中的管理员账号")

    await db.execute(
        text(
            """
            UPDATE app_users
            SET display_name = :display_name,
                role = :role,
                enabled = :enabled,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
            """
        ),
        {
            "id": user_id,
            "display_name": display_name or user["username"],
            "role": role,
            "enabled": payload.enabled,
        },
    )
    await db.commit()
    return {"message": "用户信息已更新"}


@app.put("/api/admin/users/{user_id}/password", dependencies=[Depends(require_admin)])
async def update_app_user_password(user_id: int, payload: AppUserPasswordRequest, db: AsyncSession = Depends(get_db)):
    password = payload.password or ""
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="密码至少需要 8 位")

    existing = await db.execute(
        text("SELECT id FROM app_users WHERE id = :id LIMIT 1"),
        {"id": user_id},
    )
    if not existing.first():
        raise HTTPException(status_code=404, detail="用户不存在")

    await db.execute(
        text(
            """
            UPDATE app_users
            SET password_hash = :password_hash,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
            """
        ),
        {
            "id": user_id,
            "password_hash": hash_password(password),
        },
    )
    await db.commit()
    return {"message": "密码已重置"}


@app.delete("/api/admin/users/{user_id}", dependencies=[Depends(require_admin)])
async def delete_app_user(user_id: int, request: Request, db: AsyncSession = Depends(get_db)):
    current_identity = get_current_user_identity(request)
    existing = await db.execute(
        text("SELECT id, username, role FROM app_users WHERE id = :id LIMIT 1"),
        {"id": user_id},
    )
    user = existing.mappings().first()
    if not user:
        raise HTTPException(status_code=404, detail="用户不存在")

    if user["username"] == current_identity["username"]:
        raise HTTPException(status_code=400, detail="不能删除当前登录账号")

    if user.get("role") == "admin":
        admin_count_result = await db.execute(
            text("SELECT COUNT(*) FROM app_users WHERE role = 'admin' AND enabled = TRUE")
        )
        admin_count = admin_count_result.scalar() or 0
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="系统至少需要保留一个启用中的管理员账号")

    await db.execute(text("DELETE FROM app_users WHERE id = :id"), {"id": user_id})
    await db.commit()
    return {"message": "用户已删除"}


@app.get("/api/crawlers/status")
def get_crawler_status():
    status_list = []
    # Check all known spiders (registry)
    known_spiders = [
        # News
        {"id": "sgs", "name": "SGS News", "type": "news"},
        {"id": "ul", "name": "UL News", "type": "news"},
        {"id": "ntek", "name": "NTEK News", "type": "news"},
        # US
        {"id": "us_fda_registration", "name": "US FDA Registration", "type": "data"},
        {"id": "us_fda_recall", "name": "US FDA Recall", "type": "data"},
        {"id": "us_fda_event", "name": "US FDA Adverse Events", "type": "data"},
        {"id": "us_fda_510k", "name": "US FDA 510(k)", "type": "data"},
        {"id": "us_fda_guidance", "name": "US FDA Guidance", "type": "data"},
        {"id": "us_cbp_rulings", "name": "US CBP Rulings", "type": "data"},
        {"id": "us_cbp", "name": "US CBP Bulletin", "type": "data"},
        # EU
        {"id": "eu_eudamed", "name": "EU EUDAMED Devices", "type": "data"},
        {"id": "eu_manufacturers", "name": "EU Manufacturers", "type": "data"},
        {"id": "eu_recall", "name": "EU Safety Gate (Recall)", "type": "data"},
        {"id": "eu_guidance", "name": "EU MDCG Guidance", "type": "data"},
        {"id": "eu_customs_case", "name": "EU Customs (CLASS)", "type": "data"},
        {"id": "eu_ebti", "name": "EU EBTI", "type": "data"},
        # CN
        {"id": "cn_nmpa", "name": "CN NMPA", "type": "data"},
        # JP
        {"id": "jp_pmda_registration", "name": "JP PMDA Registration", "type": "data"},
        {"id": "jp_pmda_recall", "name": "JP PMDA Recall", "type": "data"},
        {"id": "jp_pmda_guidance", "name": "JP PMDA Guidance", "type": "data"},
        # KR
        {"id": "kr_mfds_registration", "name": "KR MFDS Registration", "type": "data"},
        {"id": "kr_mfds_recall", "name": "KR MFDS Recall", "type": "data"},
        {"id": "kr_mfds_guidance", "name": "KR MFDS Guidance", "type": "data"},
        {"id": "kr_customs_case", "name": "KR Customs Cases", "type": "data"},
        # TW
        {"id": "tw_tfda_registration", "name": "TW TFDA Registration", "type": "data"},
        {"id": "tw_tfda_recall", "name": "TW TFDA Recall", "type": "data"},
        {"id": "tw_tfda_event", "name": "TW TFDA Events", "type": "data"},
        {"id": "tw_tfda_guidance", "name": "TW TFDA Guidance", "type": "data"},
        {"id": "tw_customs_case", "name": "TW Customs Cases", "type": "data"},
    ]

    _cleanup_finished_spiders()

    for s in known_spiders:
        s_id = s["id"]
        state = "running" if s_id in RUNNING_SPIDERS else "idle"
        status_list.append({**s, "status": state, "last_run": "Unknown"})

    return status_list


@app.post("/api/crawlers/{spider_name}/start", dependencies=[Depends(require_admin)])
def start_crawler(spider_name: str, background_tasks: BackgroundTasks):
    if spider_name in RUNNING_SPIDERS:
        if RUNNING_SPIDERS[spider_name]["proc"].poll() is None:
            raise HTTPException(status_code=400, detail="Spider already running")

    background_tasks.add_task(run_spider, spider_name)
    return {"message": f"Spider {spider_name} started"}


@app.post("/api/crawlers/{spider_name}/stop", dependencies=[Depends(require_admin)])
def stop_crawler(spider_name: str):
    if spider_name in RUNNING_SPIDERS:
        proc = RUNNING_SPIDERS[spider_name]["proc"]
        if proc.poll() is None:
            proc.terminate()
            return {"message": f"Spider {spider_name} stopping..."}

    return {"message": "Spider not running"}


@app.get("/api/dashboard/stats")
async def get_dashboard_stats(
    keyword: Optional[str] = None,
    country: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    """Get counts for High/Medium/Low/Pending risks and Total, filtered by other criteria"""
    stats = {"high": 0, "medium": 0, "low": 0, "pending": 0, "total": 0}
    try:
        # Build base where clause
        where_clauses = ["is_deleted = FALSE"]
        params = {}

        if keyword:
            where_clauses.append("(title ILIKE :kw OR content ILIKE :kw)")
            params["kw"] = f"%{keyword}%"

        if country:
            where_clauses.append("source_agency = :country")
            params["country"] = country

        if start_date:
            where_clauses.append("publish_date >= :start")
            params["start"] = start_date

        if end_date:
            where_clauses.append("publish_date <= :end")
            params["end"] = end_date

        base_where = " AND ".join(where_clauses)

        # Total
        res_total = await db.execute(
            text(f"SELECT COUNT(*) FROM news_updates WHERE {base_where}"), params
        )
        stats["total"] = res_total.scalar() or 0

        # Risk Levels
        # High
        res_high = await db.execute(
            text(
                f"SELECT COUNT(*) FROM news_updates WHERE {base_where} AND risk_level = 'HIGH'"
            ),
            params,
        )
        stats["high"] = res_high.scalar() or 0

        # Medium
        res_med = await db.execute(
            text(
                f"SELECT COUNT(*) FROM news_updates WHERE {base_where} AND risk_level = 'MEDIUM'"
            ),
            params,
        )
        stats["medium"] = res_med.scalar() or 0

        # Low
        res_low = await db.execute(
            text(
                f"SELECT COUNT(*) FROM news_updates WHERE {base_where} AND risk_level = 'LOW'"
            ),
            params,
        )
        stats["low"] = res_low.scalar() or 0

        # Pending (risk_level IS NULL OR 'NULL')
        res_pending = await db.execute(
            text(
                f"SELECT COUNT(*) FROM news_updates WHERE {base_where} AND (risk_level IS NULL OR risk_level = 'NULL' OR risk_level = 'NONE')"
            ),
            params,
        )
        stats["pending"] = res_pending.scalar() or 0

        # High Risk Today (Based on latest risk assessment/update time)
        today_start = datetime.now().date()
        res_high_today = await db.execute(
            text(
                f"SELECT COUNT(*) FROM news_updates WHERE {base_where} AND risk_level = 'HIGH' AND COALESCE(risk_updated_at, analyzed_at, crawled_at) >= :today_start"
            ),
            {**params, "today_start": today_start},
        )
        stats["high_today"] = res_high_today.scalar() or 0

        # Risk Distribution (by Source Agency) for Donut Chart
        res_dist = await db.execute(
            text(
                f"SELECT source_agency, COUNT(*) as count FROM news_updates WHERE {base_where} AND risk_level = 'HIGH' GROUP BY source_agency ORDER BY count DESC LIMIT 5"
            ),
            params,
        )
        dist_rows = res_dist.mappings().all()
        stats["distribution"] = [
            {"label": r["source_agency"], "value": r["count"]} for r in dist_rows
        ]

    except Exception as e:
        print(f"Stats Error: {e}")

    return stats


@app.get("/api/dashboard/country-stats")
async def get_country_risk_stats(limit: int = 7, db: AsyncSession = Depends(get_db)):
    """Get High Risk counts by country for trend analysis"""
    try:
        # Group by Country/Agency
        # Note: 'country' field might be null in news_updates, we use source_agency as proxy if fields are inconsistent
        # But PDF logic uses 'country'. We need to ensure we have 'country' populated.
        # Assuming news_updates has 'country' or we map 'source_agency' -> 'country'.
        # IF country is missing in my pipeline insertion, we might need to fix that too.
        # For now, let's group by source_agency as a reliable field.

        res = await db.execute(
            text(
                """
            SELECT source_agency as country, COUNT(*) as count 
            FROM news_updates 
            WHERE risk_level = 'HIGH' 
            GROUP BY source_agency 
            ORDER BY count DESC
            LIMIT :limit
        """
            ),
            {"limit": limit},
        )
        return res.mappings().all()
    except Exception as e:
        print(f"Country stats error: {e}")
        return []


@app.get("/api/dashboard/comprehensive_stats")
async def get_comprehensive_stats(db: AsyncSession = Depends(get_db)):
    """Aggregate stats for the comprehensive overview and regional cards"""
    try:
        # Get count grouped by source_agency and risk_level
        res = await db.execute(
            text(
                """
                SELECT source_agency, risk_level, COUNT(*) as count 
                FROM news_updates 
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                GROUP BY source_agency, risk_level
                """
            )
        )
        rows = res.mappings().all()

        # Initialize the response structure matching UI requirements
        data = {
            "overview": {
                "RECALL": {"total": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
                "APPLICATION": {"total": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
                "EVENT": {"total": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
                "REGISTRATION": {"total": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
                "GUIDANCE": {"total": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
                "CUSTOMS": {"total": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0},
            },
            "regions": {
                "US": {"total": 0, "GUIDANCE": 0, "RECALL": 0, "REGISTRATION": 0, "CUSTOMS": 0, "EVENT": 0, "APPLICATION": 0},
                "CN": {"total": 0, "GUIDANCE": 0, "RECALL": 0, "REGISTRATION": 0, "CUSTOMS": 0, "EVENT": 0, "APPLICATION": 0},
                "EU": {"total": 0, "GUIDANCE": 0, "RECALL": 0, "REGISTRATION": 0, "CUSTOMS": 0, "EVENT": 0, "APPLICATION": 0},
                "TW": {"total": 0, "GUIDANCE": 0, "RECALL": 0, "REGISTRATION": 0, "CUSTOMS": 0, "EVENT": 0, "APPLICATION": 0},
                "JP": {"total": 0, "GUIDANCE": 0, "RECALL": 0, "REGISTRATION": 0, "CUSTOMS": 0, "EVENT": 0, "APPLICATION": 0},
                "KR": {"total": 0, "GUIDANCE": 0, "RECALL": 0, "REGISTRATION": 0, "CUSTOMS": 0, "EVENT": 0, "APPLICATION": 0},
            }
        }

        # Helper to map agency to category and region
        def parse_agency(agency):
            if not agency:
                return "GLOBAL", "NEWS"
            agency = agency.upper()
            
            # Region Rules
            region = "GLOBAL"
            if "US_" in agency: region = "US"
            elif "CN_" in agency: region = "CN"
            elif "EU_" in agency: region = "EU"
            elif "TW_" in agency: region = "TW"
            elif "JP_" in agency: region = "JP"
            elif "KR_" in agency: region = "KR"

            # Category Rules (matching pipeline categorization strings)
            category = "NEWS"
            if "RECALL" in agency or "EVENT" in agency:
                 category = "EVENT" if "EVENT" in agency else "RECALL"
            elif "REGISTRATION" in agency:
                 category = "REGISTRATION"
            elif "GUIDANCE" in agency:
                 category = "GUIDANCE"
            elif "CUSTOMS" in agency or "RULING" in agency:
                 if "RULING" in agency:
                     category = "CUSTOMS_RULINGS"
                 else:
                     category = "CUSTOMS_NEWS"
            elif "APPLICATION" in agency or "510K" in agency:
                 category = "APPLICATION"
            
            # Fallback for some ambiguous EU/CN names typically indicating registration if not specified
            if category == "NEWS" and region != "GLOBAL":
                if "EUDAMED" in agency or "MANUFACTURERS" in agency or "NMPA" in agency:
                    category = "REGISTRATION"
                elif "EBTI" in agency or "CBP" in agency:
                    if "RULING" in agency:
                        category = "CUSTOMS_RULINGS"
                    else:
                        category = "CUSTOMS_NEWS"

            return region, category

        for row in rows:
            agency = row["source_agency"]
            # Treat NULL or NONE risk as 'LOW' for accumulation on the dashboard if needed, or put in LOW
            risk = row["risk_level"]
            if not risk or risk in ["NULL", "NONE", "PENDING"]:
                risk = "LOW"
            risk = risk.upper()
            count = row["count"]

            region, category = parse_agency(agency)

            # Accumulate Overview (Categories)
            if category in data["overview"]:
                data["overview"][category]["total"] += count
                # Ensure risk is valid High/Med/Low
                if risk in data["overview"][category]:
                    data["overview"][category][risk] += count

            # Accumulate Regions
            if region in data["regions"]:
                data["regions"][region]["total"] += count
                if category in data["regions"][region]:
                    data["regions"][region][category] += count

        return data

    except Exception as e:
        print(f"Comprehensive Stats Error: {e}")
        return {"error": str(e)}

@app.get("/api/dashboard/trends")
async def get_dashboard_trends(days: int = 7, db: AsyncSession = Depends(get_db)):
    """Get daily high-risk counts grouped by agency for the last N days"""
    try:
        days = max(1, min(days, 30))
        # 1. Get top agencies first to limit lines (e.g., top 5)
        top_agencies_res = await db.execute(
            text(
                """
            SELECT source_agency FROM news_updates 
            WHERE risk_level = 'HIGH' 
            GROUP BY source_agency
            ORDER BY COUNT(*) DESC
            LIMIT 5
            """
            )
        )
        top_agencies = [r.source_agency for r in top_agencies_res]

        if not top_agencies:
            return {"labels": [], "datasets": []}

        # 2. Get daily counts for these agencies.
        # Dashboard trend should reflect when risk was assessed/updated.
        # Fallback to crawled_at for historical rows without the new columns.
        query = text(
            """
            SELECT TO_CHAR(DATE(COALESCE(risk_updated_at, analyzed_at, crawled_at)), 'YYYY-MM-DD') as date_str, source_agency, COUNT(*) as count
            FROM news_updates 
            WHERE risk_level = 'HIGH' 
              AND COALESCE(risk_updated_at, analyzed_at, crawled_at) >= CURRENT_DATE - (:days - 1) * INTERVAL '1 day'
              AND source_agency = ANY(:agencies)
            GROUP BY date_str, source_agency
            ORDER BY date_str ASC
            """
        )

        res = await db.execute(query, {"agencies": top_agencies, "days": days})
        rows = res.mappings().all()

        # 3. Format for Chart.js
        # Generate date labels for last 7 days
        from datetime import datetime, timedelta

        today = datetime.now().date()
        date_labels = [
            (today - timedelta(days=i)).strftime("%Y-%m-%d")
            for i in range(days - 1, -1, -1)
        ]

        datasets = []
        colors = [
            "#6366f1",
            "#f43f5e",
            "#10b981",
            "#f59e0b",
            "#8b5cf6",
        ]  # Indigo, Rose, Emerald, Amber, Violet

        for idx, agency in enumerate(top_agencies):
            data_map = {
                row.date_str: row.count for row in rows if row.source_agency == agency
            }
            data_points = [data_map.get(d, 0) for d in date_labels]

            datasets.append(
                {
                    "label": agency,
                    "data": data_points,
                    "borderColor": colors[idx % len(colors)],
                    "backgroundColor": colors[idx % len(colors)]
                    + "20",  # Transparent fill
                    "tension": 0.4,
                    "borderWidth": 2,
                    "pointRadius": 0,
                    "pointHoverRadius": 4,
                    "fill": False,
                }
            )

        return {
            "labels": [d[5:] for d in date_labels],  # Show MM-DD
            "datasets": datasets,
        }

    except Exception as e:
        print(f"Trends error: {e}")
        import traceback

        traceback.print_exc()
        return {"labels": [], "datasets": []}


@app.get("/api/dashboard/risks")
async def get_latest_risks(limit: int = 10, db: AsyncSession = Depends(get_db)):
    """Get latest risk messages, prioritized by High Risk"""
    try:
        # Order by Risk Level (High first) then Date
        # Assume 'HIGH' > 'MEDIUM' > 'LOW'
        res = await db.execute(
            text(
                """
                SELECT * FROM news_updates 
                WHERE risk_level = 'HIGH'
                ORDER BY 
                    CASE risk_level 
                        WHEN 'HIGH' THEN 1 
                        WHEN 'MEDIUM' THEN 2 
                        WHEN 'LOW' THEN 3 
                        ELSE 4 
                    END,
                    COALESCE(risk_updated_at, analyzed_at, crawled_at) DESC,
                    publish_date DESC 
                LIMIT :limit
            """
            ),
            {"limit": limit},
        )
        return res.mappings().all()
    except Exception as e:
        print(f"Risk list error: {e}")
        return []


@app.get("/api/stats")  # Legacy
async def get_stats(db: AsyncSession = Depends(get_db)):
    stats = {}
    return stats


# --- News Query & Analysis Endpoints ---


class NewsSearchRequest(BaseModel):
    keyword: Optional[str] = None
    country: Optional[str] = None
    source: Optional[str] = None
    risk_level: Optional[str] = None
    matched_keywords: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    category: Optional[str] = None
    sub_category: Optional[str] = None
    sort_by: Optional[str] = "publish_desc"
    page: int = 1
    page_size: int = 10
    is_deleted: bool = False


class HighRiskSearchRequest(BaseModel):
    keyword: Optional[str] = None
    source: Optional[str] = None
    matched_keywords: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    sort_by: Optional[str] = "publish_desc"
    page: int = 1
    page_size: int = 10


class AnalyzeRequest(BaseModel):
    ids: List[int] = []
    all_selected: bool = False
    keyword: Optional[str] = None
    country: Optional[str] = None
    source: Optional[str] = None
    risk_level: Optional[str] = None
    matched_keywords: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    limit: Optional[int] = 100


class HighRiskUpdateRequest(BaseModel):
    risk_level: str


class MedicalHighRiskListRequest(BaseModel):
    module: Optional[str] = "REGISTRATION"
    keyword: Optional[str] = None
    source: Optional[str] = None
    country: Optional[str] = None
    page: int = 1
    page_size: int = 10
    sort_by: Optional[str] = "received_desc"


async def _get_medical_high_risk_summary_data(db: AsyncSession):
    medical_where = _medical_source_condition_sql()
    summary_query = f"""
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN {_medical_module_condition_sql('REGISTRATION')} THEN 1 ELSE 0 END) AS registration,
            SUM(CASE WHEN {_medical_module_condition_sql('APPLICATION')} THEN 1 ELSE 0 END) AS application,
            SUM(CASE WHEN {_medical_module_condition_sql('RECALL')} THEN 1 ELSE 0 END) AS recall,
            SUM(CASE WHEN {_medical_module_condition_sql('EVENT')} THEN 1 ELSE 0 END) AS event,
            SUM(CASE WHEN {_medical_module_condition_sql('GUIDANCE')} THEN 1 ELSE 0 END) AS guidance,
            SUM(CASE WHEN {_medical_module_condition_sql('CUSTOMS')} THEN 1 ELSE 0 END) AS customs,
            MAX(COALESCE(risk_updated_at, analyzed_at, crawled_at)) AS last_updated
        FROM news_updates
        WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
          AND risk_level = 'HIGH'
          AND {medical_where}
    """
    res = await db.execute(text(summary_query))
    row = res.mappings().first() or {}
    return {
        "total": row.get("total") or 0,
        "REGISTRATION": row.get("registration") or 0,
        "APPLICATION": row.get("application") or 0,
        "RECALL": row.get("recall") or 0,
        "EVENT": row.get("event") or 0,
        "GUIDANCE": row.get("guidance") or 0,
        "CUSTOMS": row.get("customs") or 0,
        "last_updated": row.get("last_updated").isoformat() if row.get("last_updated") else None,
    }


@app.get("/api/medical/high-risk/summary")
async def get_medical_high_risk_summary(db: AsyncSession = Depends(get_db)):
    try:
        return await _get_medical_high_risk_summary_data(db)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/medical/high-risk/modules")
async def get_medical_high_risk_modules(db: AsyncSession = Depends(get_db)):
    try:
        summary = await _get_medical_high_risk_summary_data(db)
        modules = []
        for key in MEDICAL_HIGH_RISK_MODULES:
            count = summary.get(key, 0)
            if count:
                modules.append({
                    "key": key,
                    "label": MEDICAL_MODULE_LABELS[key],
                    "count": count,
                })
        return {"modules": modules}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/medical/high-risk/filter-options")
async def get_medical_high_risk_filter_options(db: AsyncSession = Depends(get_db)):
    try:
        medical_where = _medical_source_condition_sql()
        source_res = await db.execute(
            text(
                f"""
                SELECT source_agency
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                  AND {medical_where}
                GROUP BY source_agency
                ORDER BY COUNT(*) DESC, source_agency ASC
                """
            )
        )
        sources = [row.source_agency for row in source_res]
        summary = await _get_medical_high_risk_summary_data(db)
        return {
            "sources": sources,
            "last_updated": summary["last_updated"],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/medical/high-risk/country-stats")
async def get_medical_high_risk_country_stats(db: AsyncSession = Depends(get_db)):
    try:
        medical_where = _medical_source_condition_sql()
        res = await db.execute(
            text(
                f"""
                SELECT source_agency
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                  AND {medical_where}
                """
            )
        )

        country_map = defaultdict(
            lambda: {
                "country": "",
                "total": 0,
                "REGISTRATION": 0,
                "APPLICATION": 0,
                "RECALL": 0,
                "EVENT": 0,
                "GUIDANCE": 0,
                "CUSTOMS": 0,
            }
        )

        for row in res:
            source = row.source_agency
            country = _infer_medical_country(source)
            module = _infer_medical_module(source)
            bucket = country_map[country]
            bucket["country"] = country
            bucket["total"] += 1
            if module in bucket:
                bucket[module] += 1

        countries = sorted(country_map.values(), key=lambda item: (-item["total"], item["country"]))
        return {"countries": countries}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/medical/high-risk/list")
async def list_medical_high_risk(req: MedicalHighRiskListRequest, db: AsyncSession = Depends(get_db)):
    try:
        medical_where = _medical_source_condition_sql()
        query = (
            "SELECT * FROM news_updates "
            "WHERE (is_deleted IS FALSE OR is_deleted IS NULL) "
            "AND risk_level = 'HIGH' "
            f"AND {medical_where}"
        )
        count_query = (
            "SELECT COUNT(*) FROM news_updates "
            "WHERE (is_deleted IS FALSE OR is_deleted IS NULL) "
            "AND risk_level = 'HIGH' "
            f"AND {medical_where}"
        )
        last_updated_query = count_query.replace("COUNT(*)", "MAX(COALESCE(risk_updated_at, analyzed_at, crawled_at))")
        params = {}

        if req.module:
            module_sql = _medical_module_sql(req.module)
            query += module_sql
            count_query += module_sql
            last_updated_query += module_sql

        if req.keyword:
            query += " AND (title ILIKE :kw OR content ILIKE :kw OR summary ILIKE :kw)"
            count_query += " AND (title ILIKE :kw OR content ILIKE :kw OR summary ILIKE :kw)"
            last_updated_query += " AND (title ILIKE :kw OR content ILIKE :kw OR summary ILIKE :kw)"
            params["kw"] = f"%{req.keyword}%"

        if req.source:
            query += " AND source_agency = :source"
            count_query += " AND source_agency = :source"
            last_updated_query += " AND source_agency = :source"
            params["source"] = req.source

        if req.country:
            country_sql = _medical_country_sql(req.country)
            if country_sql:
                query += f" AND ({country_sql})"
                count_query += f" AND ({country_sql})"
                last_updated_query += f" AND ({country_sql})"

        sort_sql_map = {
            "received_desc": " ORDER BY COALESCE(publish_date::timestamp, crawled_at) DESC, id DESC",
            "received_asc": " ORDER BY COALESCE(publish_date::timestamp, crawled_at) ASC, id ASC",
            "updated_desc": " ORDER BY COALESCE(risk_updated_at, analyzed_at, crawled_at) DESC, id DESC",
            "updated_asc": " ORDER BY COALESCE(risk_updated_at, analyzed_at, crawled_at) ASC, id ASC",
            "source_asc": " ORDER BY source_agency ASC, COALESCE(publish_date::timestamp, crawled_at) DESC",
        }
        query += sort_sql_map.get(req.sort_by or "received_desc", sort_sql_map["received_desc"])
        query += " LIMIT :limit OFFSET :offset"
        params["limit"] = req.page_size
        params["offset"] = (req.page - 1) * req.page_size

        res_items = await db.execute(text(query), params)
        raw_items = res_items.mappings().all()

        res_total = await db.execute(text(count_query), params)
        total = res_total.scalar() or 0

        res_last = await db.execute(text(last_updated_query), params)
        last_updated = res_last.scalar()

        return {
            "items": [_serialize_medical_high_risk_item(row) for row in raw_items],
            "total": total,
            "last_updated": last_updated.isoformat() if last_updated else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/medical/high-risk/{id}/risk-level", dependencies=[Depends(require_admin)])
async def update_medical_high_risk_item(
    id: int, req: HighRiskUpdateRequest, db: AsyncSession = Depends(get_db)
):
    try:
        medical_where = _medical_source_condition_sql()
        result = await db.execute(
            text(f"SELECT * FROM news_updates WHERE id = :id AND {medical_where}"),
            {"id": id},
        )
        item = result.fetchone()
        if not item:
            raise HTTPException(status_code=404, detail="Medical high risk item not found")

        await db.execute(
            text(
                """
                UPDATE news_updates
                SET risk_level = :risk_level,
                    risk_updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
                """
            ),
            {"risk_level": req.risk_level, "id": id},
        )
        await db.commit()
        return {"status": "success"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/high-risk/search")
async def search_high_risk(req: HighRiskSearchRequest, db: AsyncSession = Depends(get_db)):
    """Search only HIGH risk records for risk alert management."""
    try:
        query = (
            "SELECT * FROM news_updates "
            "WHERE (is_deleted IS FALSE OR is_deleted IS NULL) "
            "AND risk_level = 'HIGH'"
        )
        count_query = (
            "SELECT COUNT(*) FROM news_updates "
            "WHERE (is_deleted IS FALSE OR is_deleted IS NULL) "
            "AND risk_level = 'HIGH'"
        )
        params = {}

        if req.keyword:
            query += " AND (title ILIKE :kw OR content ILIKE :kw OR summary ILIKE :kw)"
            count_query += " AND (title ILIKE :kw OR content ILIKE :kw OR summary ILIKE :kw)"
            params["kw"] = f"%{req.keyword}%"

        if req.source:
            query += " AND source_agency = :source"
            count_query += " AND source_agency = :source"
            params["source"] = req.source

        if req.matched_keywords:
            query += " AND keywords ILIKE :matched_kw"
            count_query += " AND keywords ILIKE :matched_kw"
            params["matched_kw"] = f"%{req.matched_keywords}%"

        if req.start_date:
            query += " AND publish_date >= :start"
            count_query += " AND publish_date >= :start"
            params["start"] = req.start_date

        if req.end_date:
            query += " AND publish_date <= :end"
            count_query += " AND publish_date <= :end"
            params["end"] = req.end_date

        sort_sql_map = {
            "publish_desc": " ORDER BY COALESCE(publish_date::timestamp, crawled_at) DESC, id DESC",
            "publish_asc": " ORDER BY COALESCE(publish_date::timestamp, crawled_at) ASC, id ASC",
            "updated_desc": " ORDER BY COALESCE(risk_updated_at, analyzed_at, crawled_at) DESC, id DESC",
            "updated_asc": " ORDER BY COALESCE(risk_updated_at, analyzed_at, crawled_at) ASC, id ASC",
            "source_asc": " ORDER BY source_agency ASC, COALESCE(publish_date::timestamp, crawled_at) DESC",
        }
        sort_sql = sort_sql_map.get(req.sort_by or "publish_desc", sort_sql_map["publish_desc"])
        meta_query = count_query.replace("COUNT(*)", "MAX(COALESCE(risk_updated_at, analyzed_at, crawled_at))")

        offset = (req.page - 1) * req.page_size
        query += sort_sql + " LIMIT :limit OFFSET :offset"
        params["limit"] = req.page_size
        params["offset"] = offset

        res_items = await db.execute(text(query), params)
        items = res_items.mappings().all()

        res_total = await db.execute(text(count_query), params)
        total = res_total.scalar()

        res_updated = await db.execute(text(meta_query), params)
        last_updated = res_updated.scalar()

        return {
            "items": items,
            "total": total,
            "last_updated": last_updated.isoformat() if last_updated else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/high-risk/filter-options")
async def get_high_risk_filter_options(db: AsyncSession = Depends(get_db)):
    try:
        source_res = await db.execute(
            text(
                """
                SELECT source_agency
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                GROUP BY source_agency
                ORDER BY COUNT(*) DESC, source_agency ASC
                """
            )
        )
        sources = [row.source_agency for row in source_res]

        keyword_res = await db.execute(
            text(
                """
                SELECT keywords
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                  AND keywords IS NOT NULL
                  AND TRIM(keywords) <> ''
                """
            )
        )

        counter = Counter()
        for row in keyword_res:
            for keyword in (row.keywords or "").split(","):
                cleaned = _clean_text(keyword)
                if cleaned:
                    counter[cleaned] += 1

        matched_keywords = [keyword for keyword, _ in counter.most_common(100)]

        updated_res = await db.execute(
            text(
                """
                SELECT MAX(COALESCE(risk_updated_at, analyzed_at, crawled_at)) AS last_updated
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                """
            )
        )
        last_updated = updated_res.scalar()

        return {
            "sources": sources,
            "matched_keywords": matched_keywords,
            "last_updated": last_updated.isoformat() if last_updated else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/high-risk/stats")
async def get_high_risk_stats(db: AsyncSession = Depends(get_db)):
    try:
        total_res = await db.execute(
            text(
                """
                SELECT COUNT(*) AS total
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                """
            )
        )
        total = total_res.scalar() or 0

        today_res = await db.execute(
            text(
                """
                SELECT COUNT(*) AS today_total
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                  AND DATE(COALESCE(risk_updated_at, analyzed_at, crawled_at)) = CURRENT_DATE
                """
            )
        )
        today_total = today_res.scalar() or 0

        source_res = await db.execute(
            text(
                """
                SELECT COUNT(DISTINCT source_agency) AS source_count
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                """
            )
        )
        source_count = source_res.scalar() or 0

        updated_res = await db.execute(
            text(
                """
                SELECT MAX(COALESCE(risk_updated_at, analyzed_at, crawled_at)) AS last_updated
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND risk_level = 'HIGH'
                """
            )
        )
        last_updated = updated_res.scalar()

        return {
            "total": total,
            "today_new": today_total,
            "source_count": source_count,
            "last_updated": last_updated.isoformat() if last_updated else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/high-risk/{id}/risk-level", dependencies=[Depends(require_admin)])
async def update_high_risk_item(
    id: int, req: HighRiskUpdateRequest, db: AsyncSession = Depends(get_db)
):
    try:
        result = await db.execute(
            text("SELECT * FROM news_updates WHERE id = :id"), {"id": id}
        )
        item = result.fetchone()
        if not item:
            raise HTTPException(status_code=404, detail="News item not found")

        await db.execute(
            text(
                """
                UPDATE news_updates
                SET risk_level = :risk_level,
                    risk_updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
                """
            ),
            {"risk_level": req.risk_level, "id": id},
        )
        await db.commit()
        return {"status": "success"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/news/search")
async def search_news(req: NewsSearchRequest, db: AsyncSession = Depends(get_db)):
    """Advanced search for news data"""
    try:
        if req.is_deleted:
            query = "SELECT * FROM news_updates WHERE is_deleted = TRUE"
            count_query = "SELECT COUNT(*) FROM news_updates WHERE is_deleted = TRUE"
        else:
            query = "SELECT * FROM news_updates WHERE (is_deleted IS FALSE OR is_deleted IS NULL)"
            count_query = "SELECT COUNT(*) FROM news_updates WHERE (is_deleted IS FALSE OR is_deleted IS NULL)"

        params = {}

        if req.keyword:
            query += " AND (title ILIKE :kw OR content ILIKE :kw)"
            count_query += " AND (title ILIKE :kw OR content ILIKE :kw)"
            params["kw"] = f"%{req.keyword}%"

        selected_source = req.source or req.country
        if selected_source:
            query += " AND source_agency = :source"
            count_query += " AND source_agency = :source"
            params["source"] = selected_source

        if req.risk_level:
            if req.risk_level == "NULL":
                query += " AND (risk_level IS NULL OR risk_level = 'NULL' OR risk_level = 'NONE')"
                count_query += " AND (risk_level IS NULL OR risk_level = 'NULL' OR risk_level = 'NONE')"
            else:
                query += " AND risk_level = :risk"
                count_query += " AND risk_level = :risk"
                params["risk"] = req.risk_level

        if req.matched_keywords:
            query += " AND keywords ILIKE :matched_kw"
            count_query += " AND keywords ILIKE :matched_kw"
            params["matched_kw"] = f"%{req.matched_keywords}%"

        if req.start_date:
            query += " AND publish_date >= :start"
            count_query += " AND publish_date >= :start"
            params["start"] = req.start_date

        if req.end_date:
            query += " AND publish_date <= :end"
            count_query += " AND publish_date <= :end"
            params["end"] = req.end_date

        if req.category:
            cat = req.category.upper()
            if cat == "RECALL":
                cond = " AND source_agency ILIKE '%RECALL%'"
                query += cond; count_query += cond
            elif cat == "EVENT":
                cond = " AND source_agency ILIKE '%EVENT%'"
                query += cond; count_query += cond
            elif cat == "REGISTRATION":
                cond = " AND (source_agency ILIKE '%REGISTRATION%' OR source_agency ILIKE '%EUDAMED%' OR source_agency ILIKE '%MANUFACTURERS%' OR source_agency ILIKE '%NMPA%')"
                query += cond; count_query += cond
            elif cat == "GUIDANCE":
                cond = " AND source_agency ILIKE '%GUIDANCE%'"
                query += cond; count_query += cond
            elif cat == "CUSTOMS":
                cond = " AND (source_agency ILIKE '%CUSTOMS%' OR source_agency ILIKE '%RULING%' OR source_agency ILIKE '%EBTI%' OR source_agency ILIKE '%CBP%')"
                query += cond; count_query += cond
            elif cat == "APPLICATION":
                cond = " AND (source_agency ILIKE '%APPLICATION%' OR source_agency ILIKE '%510K%')"
                query += cond; count_query += cond

        # Global exact sub_category filter based on spider name mappings
        if req.sub_category and req.sub_category != "ALL":
            sub_category_alias = {
                "EU_EBTI": "EU_EBTI_CUSTOMS",
                "EU_MANUFACTURERS": "EU_EUDAMED_MANUFACTURERS",
            }
            normalized_sub_cat = sub_category_alias.get(req.sub_category, req.sub_category)
            query += " AND source_agency = :sub_cat"
            count_query += " AND source_agency = :sub_cat"
            params["sub_cat"] = normalized_sub_cat

        sort_sql_map = {
            "publish_desc": " ORDER BY COALESCE(publish_date::timestamp, crawled_at) DESC, id DESC",
            "publish_asc": " ORDER BY COALESCE(publish_date::timestamp, crawled_at) ASC, id ASC",
            "updated_desc": " ORDER BY crawled_at DESC, id DESC",
            "updated_asc": " ORDER BY crawled_at ASC, id ASC",
            "risk_desc": " ORDER BY CASE COALESCE(risk_level, 'NULL') WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 WHEN 'LOW' THEN 3 ELSE 4 END ASC, COALESCE(publish_date::timestamp, crawled_at) DESC",
        }

        sort_sql = sort_sql_map.get(req.sort_by or "publish_desc", sort_sql_map["publish_desc"])

        meta_query = count_query.replace("COUNT(*)", "MAX(crawled_at)")

        # Pagination
        offset = (req.page - 1) * req.page_size
        query += sort_sql + " LIMIT :limit OFFSET :offset"
        params["limit"] = req.page_size
        params["offset"] = offset

        # Execute
        res_items = await db.execute(text(query), params)
        items = res_items.mappings().all()

        res_total = await db.execute(text(count_query), params)
        total = res_total.scalar()

        res_updated = await db.execute(text(meta_query), params)
        last_updated = res_updated.scalar()

        return {
            "items": items,
            "total": total,
            "last_updated": last_updated.isoformat() if last_updated else None,
        }

    except Exception as e:
        print(f"Search Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/news/filter-options")
async def get_news_filter_options(db: AsyncSession = Depends(get_db)):
    try:
        source_res = await db.execute(
            text(
                """
                SELECT source_agency
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                GROUP BY source_agency
                ORDER BY source_agency
                """
            )
        )
        sources = [row.source_agency for row in source_res]

        keyword_res = await db.execute(
            text(
                """
                SELECT keywords
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                  AND keywords IS NOT NULL
                  AND TRIM(keywords) <> ''
                """
            )
        )

        counter = Counter()
        for row in keyword_res:
            raw = row.keywords or ""
            for keyword in raw.split(","):
                cleaned = _clean_text(keyword)
                if cleaned:
                    counter[cleaned] += 1

        matched_keywords = [
            keyword for keyword, _ in counter.most_common(100)
        ]

        updated_res = await db.execute(
            text(
                """
                SELECT MAX(crawled_at) AS last_updated
                FROM news_updates
                WHERE (is_deleted IS FALSE OR is_deleted IS NULL)
                """
            )
        )
        last_updated = updated_res.scalar()

        return {
            "sources": sources,
            "matched_keywords": matched_keywords,
            "last_updated": last_updated.isoformat() if last_updated else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/news/analyze", dependencies=[Depends(require_admin)])
async def manual_analyze_news(req: AnalyzeRequest, background_tasks: BackgroundTasks):
    """Trigger AI analysis manually. If ids provided, analyze those; else analyze all pending."""
    msg = "Analysis started"

    filters = None
    if req.all_selected:
        filters = {
            "keyword": req.keyword,
            "country": req.country,
            "source": req.source,
            "risk_level": req.risk_level,
            "matched_keywords": req.matched_keywords,
            "start_date": req.start_date,
            "end_date": req.end_date,
            "limit": req.limit or 100,
        }
        msg = "Bulk analysis started for all matching items (Max 500)"
    elif req.ids:
        msg = f"Analysis started for {len(req.ids)} items"

    background_tasks.add_task(
        run_analysis_job,
        target_ids=req.ids if not req.all_selected else None,
        filters=filters,
    )
    return {"message": msg}


@app.post("/api/news/stop-analysis", dependencies=[Depends(require_admin)])
async def stop_analysis():
    """Stop any running AI analysis job"""
    global STOP_ANALYSIS
    STOP_ANALYSIS = True
    return {"message": "Analysis stop requested"}


class UpdateNewsRequest(BaseModel):
    risk_level: str


@app.put("/api/news/{id}", dependencies=[Depends(require_admin)])
async def update_news_item(
    id: int, req: UpdateNewsRequest, db: AsyncSession = Depends(get_db)
):
    """Update news item (e.g. manual risk level adjustment)"""
    try:
        result = await db.execute(
            text("SELECT * FROM news_updates WHERE id = :id"), {"id": id}
        )
        item = result.fetchone()
        if not item:
            raise HTTPException(status_code=404, detail="News item not found")

        await db.execute(
            text(
                """
                UPDATE news_updates
                SET risk_level = :risk_level,
                    risk_updated_at = CURRENT_TIMESTAMP
                WHERE id = :id
                """
            ),
            {"risk_level": req.risk_level, "id": id},
        )
        await db.commit()
        return {"status": "success"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/news/{id}", dependencies=[Depends(require_admin)])
async def delete_news_item(id: int, db: AsyncSession = Depends(get_db)):
    """Delete news item"""
    try:
        result = await db.execute(
            text("SELECT * FROM news_updates WHERE id = :id"), {"id": id}
        )
        item = result.fetchone()
        if not item:
            raise HTTPException(status_code=404, detail="News item not found")

        # Soft delete by default
        await db.execute(
            text("UPDATE news_updates SET is_deleted = TRUE WHERE id = :id"), {"id": id}
        )
        await db.commit()
        return {"status": "success"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/news/{id}/restore", dependencies=[Depends(require_admin)])
async def restore_news_item(id: int, db: AsyncSession = Depends(get_db)):
    """Restore soft-deleted news item"""
    try:
        await db.execute(
            text("UPDATE news_updates SET is_deleted = FALSE WHERE id = :id"),
            {"id": id},
        )
        await db.commit()
        return {"status": "success"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/news/{id}/permanent", dependencies=[Depends(require_admin)])
async def permanent_delete_news_item(id: int, db: AsyncSession = Depends(get_db)):
    """Permanently delete news item"""
    try:
        await db.execute(text("DELETE FROM news_updates WHERE id = :id"), {"id": id})
        await db.commit()
        return {"status": "success"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/news/batch-delete", dependencies=[Depends(require_admin)])
async def batch_delete_news(
    req: BatchDeleteRequest, db: AsyncSession = Depends(get_db)
):
    """Batch delete items (Soft or Permanent)"""
    try:
        # Build Filter Query if all_selected
        target_ids_query = None
        params = {}

        if req.all_selected and req.filters:
            base_query = "SELECT id FROM news_updates WHERE 1=1"

            if req.filters.get("keyword"):
                base_query += " AND (title ILIKE :kw OR content ILIKE :kw)"
                params["kw"] = f"%{req.filters['keyword']}%"

            if req.filters.get("country"):
                base_query += " AND source_agency = :source"
                params["source"] = req.filters["country"]

            if req.filters.get("source"):
                base_query += " AND source_agency = :source"
                params["source"] = req.filters["source"]

            if req.filters.get("risk_level"):
                if req.filters["risk_level"] == "NULL":
                    base_query += " AND (risk_level IS NULL OR risk_level = 'NULL' OR risk_level = 'NONE')"
                else:
                    base_query += " AND risk_level = :risk"
                    params["risk"] = req.filters["risk_level"]

            if req.filters.get("matched_keywords"):
                base_query += " AND keywords ILIKE :matched_kw"
                params["matched_kw"] = f"%{req.filters['matched_keywords']}%"

            if req.filters.get("start_date"):
                base_query += " AND publish_date >= :start"
                params["start"] = req.filters["start_date"]

            if req.filters.get("end_date"):
                base_query += " AND publish_date <= :end"
                params["end"] = req.filters["end_date"]

            is_del = req.filters.get("is_deleted")
            if is_del is not None:
                if is_del:
                    base_query += " AND is_deleted = TRUE"
                else:
                    base_query += " AND (is_deleted IS FALSE OR is_deleted IS NULL)"

            target_ids_query = base_query

        if not req.ids and not target_ids_query:
            return {"status": "ignored"}

        if req.permanent:
            if target_ids_query:
                # Delete by Subquery
                await db.execute(
                    text(f"DELETE FROM news_updates WHERE id IN ({target_ids_query})"),
                    params,
                )
            else:
                await db.execute(
                    text("DELETE FROM news_updates WHERE id = ANY(:ids)"),
                    {"ids": req.ids},
                )
        else:
            if target_ids_query:
                # Soft Delete by Subquery
                await db.execute(
                    text(
                        f"UPDATE news_updates SET is_deleted = TRUE WHERE id IN ({target_ids_query})"
                    ),
                    params,
                )
            else:
                await db.execute(
                    text(
                        "UPDATE news_updates SET is_deleted = TRUE WHERE id = ANY(:ids)"
                    ),
                    {"ids": req.ids},
                )
        await db.commit()
        return {"status": "success"}
    except Exception as e:
        import traceback

        traceback.print_exc()
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/news/batch-restore", dependencies=[Depends(require_admin)])
async def batch_restore_news(
    req: BatchRestoreRequest, db: AsyncSession = Depends(get_db)
):
    """Batch restore items"""
    try:
        # Build Filter Query
        target_ids_query = None
        params = {}

        if req.all_selected and req.filters:
            base_query = "SELECT id FROM news_updates WHERE 1=1"

            if req.filters.get("keyword"):
                base_query += " AND (title ILIKE :kw OR content ILIKE :kw)"
                params["kw"] = f"%{req.filters['keyword']}%"

            if req.filters.get("country"):
                base_query += " AND source_agency = :source"
                params["source"] = req.filters["country"]

            if req.filters.get("source"):
                base_query += " AND source_agency = :source"
                params["source"] = req.filters["source"]

            if req.filters.get("risk_level"):
                if req.filters["risk_level"] == "NULL":
                    base_query += " AND (risk_level IS NULL OR risk_level = 'NULL' OR risk_level = 'NONE')"
                else:
                    base_query += " AND risk_level = :risk"
                    params["risk"] = req.filters["risk_level"]

            if req.filters.get("matched_keywords"):
                base_query += " AND keywords ILIKE :matched_kw"
                params["matched_kw"] = f"%{req.filters['matched_keywords']}%"

            if req.filters.get("start_date"):
                base_query += " AND publish_date >= :start"
                params["start"] = req.filters["start_date"]

            if req.filters.get("end_date"):
                base_query += " AND publish_date <= :end"
                params["end"] = req.filters["end_date"]

            is_del = req.filters.get("is_deleted")
            if is_del is not None:
                if is_del:
                    base_query += " AND is_deleted = TRUE"
                else:
                    base_query += " AND (is_deleted IS FALSE OR is_deleted IS NULL)"

            target_ids_query = base_query

        if not req.ids and not target_ids_query:
            return {"status": "ignored"}

        if target_ids_query:
            await db.execute(
                text(
                    f"UPDATE news_updates SET is_deleted = FALSE WHERE id IN ({target_ids_query})"
                ),
                params,
            )
        else:
            await db.execute(
                text("UPDATE news_updates SET is_deleted = FALSE WHERE id = ANY(:ids)"),
                {"ids": req.ids},
            )

        await db.commit()
        return {"status": "success"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
