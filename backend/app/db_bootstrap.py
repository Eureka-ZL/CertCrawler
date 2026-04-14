import os

from sqlalchemy import text

from .auth_utils import hash_password


BOOTSTRAP_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS crawler_tasks (
        id SERIAL PRIMARY KEY,
        name VARCHAR(255) NOT NULL,
        spider_id VARCHAR(100) NOT NULL,
        cron_expression VARCHAR(100) NOT NULL,
        enabled BOOLEAN DEFAULT TRUE,
        last_run_at TIMESTAMP,
        next_run_at TIMESTAMP,
        total_runs INT DEFAULT 0,
        successful_runs INT DEFAULT 0,
        failed_runs INT DEFAULT 0,
        keywords VARCHAR(255),
        max_records INT DEFAULT 100,
        description TEXT
    );
    """,
    "ALTER TABLE crawler_tasks ADD COLUMN IF NOT EXISTS total_runs INT DEFAULT 0;",
    "ALTER TABLE crawler_tasks ADD COLUMN IF NOT EXISTS successful_runs INT DEFAULT 0;",
    "ALTER TABLE crawler_tasks ADD COLUMN IF NOT EXISTS failed_runs INT DEFAULT 0;",
    """
    CREATE TABLE IF NOT EXISTS medical_ai_keywords (
        id SERIAL PRIMARY KEY,
        type VARCHAR(20) NOT NULL,
        keyword VARCHAR(255) NOT NULL UNIQUE
    );
    """,
    "ALTER TABLE medical_ai_keywords ADD COLUMN IF NOT EXISTS enabled BOOLEAN DEFAULT TRUE;",
    "ALTER TABLE medical_ai_keywords ADD COLUMN IF NOT EXISTS source VARCHAR(100) DEFAULT 'manual';",
    "ALTER TABLE medical_ai_keywords ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;",
    "ALTER TABLE medical_ai_keywords ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;",
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_medical_ai_keywords_keyword_lower ON medical_ai_keywords (LOWER(keyword));",
    """
    CREATE TABLE IF NOT EXISTS news_query_keywords (
        id SERIAL PRIMARY KEY,
        keyword VARCHAR(255) NOT NULL UNIQUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS app_users (
        id SERIAL PRIMARY KEY,
        username VARCHAR(100) NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        display_name VARCHAR(255),
        role VARCHAR(20) NOT NULL DEFAULT 'viewer',
        enabled BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """,
    "ALTER TABLE app_users ADD COLUMN IF NOT EXISTS display_name VARCHAR(255);",
    "ALTER TABLE app_users ADD COLUMN IF NOT EXISTS role VARCHAR(20) DEFAULT 'viewer';",
    "ALTER TABLE app_users ADD COLUMN IF NOT EXISTS enabled BOOLEAN DEFAULT TRUE;",
    "ALTER TABLE app_users ADD COLUMN IF NOT EXISTS created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;",
    "ALTER TABLE app_users ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS summary TEXT;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS risk_level VARCHAR(50) DEFAULT 'NONE';",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS is_related BOOLEAN DEFAULT FALSE;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS confidence FLOAT DEFAULT 0.0;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS analysis_reason TEXT;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS status VARCHAR(50) DEFAULT 'NEW';",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS keywords TEXT;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS affected_products TEXT;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS analyzed_at TIMESTAMP;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS risk_updated_at TIMESTAMP;",
    "ALTER TABLE news_updates ADD COLUMN IF NOT EXISTS is_deleted BOOLEAN DEFAULT FALSE;",
    """
    UPDATE news_updates
    SET analyzed_at = CURRENT_TIMESTAMP
    WHERE risk_level = 'HIGH'
      AND status = 'ANALYZED'
      AND analyzed_at IS NULL;
    """,
    """
    UPDATE news_updates
    SET risk_updated_at = CURRENT_TIMESTAMP
    WHERE risk_level = 'HIGH'
      AND risk_updated_at IS NULL;
    """,
]


DEFAULT_AI_KEYWORDS = [
    ("BLACKLIST", "MEVIS MEDICAL SOLUTIONS AG"),
    ("BLACKLIST", "PIE MEDICAL IMAGING"),
    ("BLACKLIST", "CryoConcepts LP"),
    ("BLACKLIST", "VISIA Imaging S.r.l."),
    ("BLACKLIST", "JOHNSON & JOHNSON PROFESSIONALS, INC."),
    ("BLACKLIST", "OPTMED, INC."),
    ("BLACKLIST", "HOWMEDICA CORP."),
    ("WHITELIST", "canfiled"),
]


DEFAULT_APP_USERS = [
    {
        "username": os.getenv("APP_ADMIN_USERNAME", "admin"),
        "password": os.getenv("APP_ADMIN_PASSWORD", "admin123456"),
        "display_name": os.getenv("APP_ADMIN_DISPLAY_NAME", "系统管理员"),
        "role": "admin",
    },
    {
        "username": os.getenv("APP_VIEWER_USERNAME", "viewer"),
        "password": os.getenv("APP_VIEWER_PASSWORD", "viewer123456"),
        "display_name": os.getenv("APP_VIEWER_DISPLAY_NAME", "普通用户"),
        "role": "viewer",
    },
]


DEFAULT_CRAWLER_TASKS = [
    {
        "name": "UL 认证合规新闻爬虫",
        "spider_id": "ul",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的 UL 认证合规新闻爬虫",
    },
    {
        "name": "SGS 认证新闻爬虫",
        "spider_id": "sgs",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的 SGS 认证新闻爬虫",
    },
    {
        "name": "北测认证（NTEK）新闻爬虫",
        "spider_id": "ntek",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的北测认证新闻爬虫",
    },
    {
        "name": "美国 FDA 注册数据爬虫",
        "spider_id": "us_fda_registration",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的美国 FDA 注册数据爬虫",
    },
    {
        "name": "美国 FDA 召回记录爬虫",
        "spider_id": "us_fda_recall",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的美国 FDA 召回记录爬虫",
    },
    {
        "name": "美国 FDA 不良事件爬虫",
        "spider_id": "us_fda_event",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的美国 FDA 不良事件爬虫",
    },
    {
        "name": "美国 FDA 510(k) 申请记录爬虫",
        "spider_id": "us_fda_510k",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的美国 FDA 510(k) 申请记录爬虫",
    },
    {
        "name": "美国 FDA 指导文档爬虫",
        "spider_id": "us_fda_guidance",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的美国 FDA 指导文档爬虫",
    },
    {
        "name": "美国 CBP 裁决爬虫",
        "spider_id": "us_cbp_rulings",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的美国 CBP 裁决爬虫",
    },
    {
        "name": "美国 CBP 简报爬虫",
        "spider_id": "us_cbp",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的美国 CBP 简报爬虫",
    },
    {
        "name": "欧盟 EUDAMED 设备数据爬虫",
        "spider_id": "eu_eudamed",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的欧盟 EUDAMED 设备数据爬虫",
    },
    {
        "name": "欧盟医疗器械制造商注册爬虫",
        "spider_id": "eu_manufacturers",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的欧盟医疗器械制造商注册爬虫",
    },
    {
        "name": "欧盟 Safety Gate 召回记录爬虫",
        "spider_id": "eu_recall",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的欧盟 Safety Gate 召回记录爬虫",
    },
    {
        "name": "欧盟 MDCG 指导文档爬虫",
        "spider_id": "eu_guidance",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的欧盟 MDCG 指导文档爬虫",
    },
    {
        "name": "欧盟海关案例爬虫",
        "spider_id": "eu_customs_case",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的欧盟海关案例爬虫",
    },
    {
        "name": "欧盟 EBTI 海关案例爬虫",
        "spider_id": "eu_ebti",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的欧盟 EBTI 海关案例爬虫",
    },
    {
        "name": "中国国家药监局（NMPA）爬虫",
        "spider_id": "cn_nmpa",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的中国国家药监局医疗器械数据爬虫",
    },
    {
        "name": "日本 PMDA 注册数据爬虫",
        "spider_id": "jp_pmda_registration",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的日本 PMDA 注册数据爬虫",
    },
    {
        "name": "日本 PMDA 召回记录爬虫",
        "spider_id": "jp_pmda_recall",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 66,
        "description": "每日定时执行的日本 PMDA 召回记录爬虫",
    },
    {
        "name": "日本 PMDA 指导文档爬虫",
        "spider_id": "jp_pmda_guidance",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的日本 PMDA 指导文档爬虫",
    },
    {
        "name": "韩国 MFDS 注册数据爬虫",
        "spider_id": "kr_mfds_registration",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 45,
        "description": "每日定时执行的韩国 MFDS 注册数据爬虫",
    },
    {
        "name": "韩国 MFDS 召回记录爬虫",
        "spider_id": "kr_mfds_recall",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的韩国 MFDS 召回记录爬虫",
    },
    {
        "name": "韩国 MFDS 指导文档爬虫",
        "spider_id": "kr_mfds_guidance",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的韩国 MFDS 指导文档爬虫",
    },
    {
        "name": "韩国海关案例爬虫",
        "spider_id": "kr_customs_case",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的韩国海关案例爬虫",
    },
    {
        "name": "台湾 TFDA 注册数据爬虫",
        "spider_id": "tw_tfda_registration",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的台湾 TFDA 注册数据爬虫",
    },
    {
        "name": "台湾 TFDA 召回记录爬虫",
        "spider_id": "tw_tfda_recall",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 45,
        "description": "每日定时执行的台湾 TFDA 召回记录爬虫",
    },
    {
        "name": "台湾 TFDA 事件报告爬虫",
        "spider_id": "tw_tfda_event",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 78,
        "description": "每日定时执行的台湾 TFDA 事件报告爬虫",
    },
    {
        "name": "台湾 TFDA 指导文档爬虫",
        "spider_id": "tw_tfda_guidance",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的台湾 TFDA 指导文档爬虫",
    },
    {
        "name": "台湾海关案例爬虫",
        "spider_id": "tw_customs_case",
        "cron_expression": "0 8 * * *",
        "enabled": True,
        "keywords": None,
        "max_records": 100,
        "description": "每日定时执行的台湾海关案例爬虫",
    },
]


async def ensure_app_schema(engine):
    async with engine.begin() as conn:
        for statement in BOOTSTRAP_STATEMENTS:
            await conn.execute(text(statement))

        for keyword_type, keyword in DEFAULT_AI_KEYWORDS:
            await conn.execute(
                text(
                    """
                    INSERT INTO medical_ai_keywords (type, keyword)
                    SELECT :insert_type, :insert_keyword
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM medical_ai_keywords
                        WHERE keyword = :lookup_keyword
                    )
                    """
                ),
                {
                    "insert_type": keyword_type,
                    "insert_keyword": keyword,
                    "lookup_keyword": keyword,
                },
            )

        for task in DEFAULT_CRAWLER_TASKS:
            await conn.execute(
                text(
                    """
                    INSERT INTO crawler_tasks (name, spider_id, cron_expression, enabled, keywords, max_records, description)
                    SELECT
                        CAST(:name AS VARCHAR(255)),
                        CAST(:spider_id AS VARCHAR(100)),
                        CAST(:cron_expression AS VARCHAR(100)),
                        :enabled,
                        CAST(:keywords AS VARCHAR(255)),
                        :max_records,
                        CAST(:description AS TEXT)
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM crawler_tasks
                        WHERE spider_id = CAST(:lookup_spider_id AS VARCHAR(100))
                    )
                    """
                ),
                {**task, "lookup_spider_id": task["spider_id"]},
            )

        for user in DEFAULT_APP_USERS:
            await conn.execute(
                text(
                    """
                    INSERT INTO app_users (username, password_hash, display_name, role, enabled)
                    SELECT
                        CAST(:username AS VARCHAR(100)),
                        CAST(:password_hash AS TEXT),
                        CAST(:display_name AS VARCHAR(255)),
                        CAST(:role AS VARCHAR(20)),
                        TRUE
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM app_users
                        WHERE username = CAST(:lookup_username AS VARCHAR(100))
                    )
                    """
                ),
                {
                    "username": user["username"],
                    "password_hash": hash_password(user["password"]),
                    "display_name": user["display_name"],
                    "role": user["role"],
                    "lookup_username": user["username"],
                },
            )
