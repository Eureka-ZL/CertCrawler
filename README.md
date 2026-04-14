# CertCrawler - 全球认证风险监测与预警系统

CertCrawler 是一款全栈的全球认证风险监测与预警系统。它通过自动化爬虫定期从各大全球认证机构（如 UL, SGS, NTEK, FDA, EUDAMED, NMPA 等）获取最新的法规更新与新闻，并利用 AI 大语言模型（LLM）评估这些更新对产品合规性产生的风险，实现智能分析与数据可视化。

## 🎯 核心功能

- **自动化数据采集**：利用 Scrapy + Playwright 爬虫异步并发获取多家权威机构最新法规认证动态。
- **智能化 AI 分析**：集成大语言模型（兼容 OpenAI API）对抓取到的内容进行非结构化文本分析，自动判定风险等级（高/中/低/无）、提取关键词并分析对相关产品线的影响。
- **实时任务监控**：通过 WebSocket 提供爬虫进度及 AI 分析状态的实时反馈。
- **可靠的数据流转**：使用软删除一致性模式（`is_deleted`）进行数据管理，确保前端列表数据与后端分析处理状态的稳定同步。
- **数据可视化面板**：支持动态数据筛选与批量操作，通过图表面板直观展示风险趋势分析。

## 🛠️ 技术栈

**后端 (Backend)**
- [FastAPI](https://fastapi.tiangolo.com/) - 现代、高性能的 Python Web 框架 
- [SQLAlchemy](https://www.sqlalchemy.org/) + [Asyncpg](https://magicstack.github.io/asyncpg/) - 异步数据库 ORM 及驱动
- [Scrapy](https://scrapy.org/) + [Playwright](https://playwright.dev/) - 分布式动态数据采集
- [APScheduler](https://apscheduler.readthedocs.io/) - 定时任务调度机制机制

**前端 (Frontend)**
- [Vue 3](https://vuejs.org/) + [Vite](https://vitejs.dev/) - 新一代前端工具链
- [TailwindCSS](https://tailwindcss.com/) - 原子化 CSS 样式框架
- [Chart.js](https://www.chartjs.org/) / [ECharts](https://echarts.apache.org/) - 数据可视化分析报表
- [Lucide Vue](https://lucide.dev/) - 现代化矢量图标库

**基础设施与存储 (Infrastructure)**
- [PostgreSQL](https://www.postgresql.org/) - 核心关系型数据库
- [Redis](https://redis.io/) - 高速缓存 / 队列中间件
- **Docker** & **Docker Compose** - 全环境容器化构建与编排部署

## 🚀 快速开始

本项目支持通过 `docker-compose` 一键启动，也可通过快捷命令实现本地开发调试。

### 前置条件
- 已安装 [Docker](https://www.docker.com/) 和 Docker Compose
- 已安装 [Python 3.10+](https://www.python.org/)
- 已安装 [Node.js 18+](https://nodejs.org/)

### 方式一：完全 Docker 部署 (推荐)
直接使用 Docker Compose 启动所有相关服务（包含 Database, Redis, Backend, Frontend）：

```bash
docker compose up -d --build
```
或直接 `docker-compose up -d`
启动后应用服务入口：
- 前端管理面板：[http://localhost:5173/](http://localhost:5173/)
- 后端接口文档：[http://localhost:8000/docs](http://localhost:8000/docs)

### 方式二：本地开发调试模式

本项目内置了 `Makefile`，可快速拉起所有开发所需的组件服务：

1. **一键启动数据库栈 (DB & Redis) 容器：**
   ```bash
   make db-up
   ```

2. **安装所有的本地后端/前端依赖环境**：
   （建议在根目录的虚拟环境中 `pip install -r requirements.txt`，并在 `frontend` 目录执行 `npm install`）

3. **进入本地开发并启动前端和后端应用**：
   ```bash
   make dev
   # 也可以分别启动： make backend 或 make frontend
   ```

## 📂 目录结构概述

```
.
├── backend/            # FastAPI 后端服务入口、API 路由及状态管理
├── frontend/           # Vue 3 前端应用源码 (基于 Vite)
├── scrapers/           # Scrapy 爬虫调度项目
├── schema.sql          # PostgreSQL 数据库表初始化核心脚本
├── docker-compose.yml  # 本地与线上容器化部署全套编排
├── Dockerfile          # 后端基础镜像构建
├── Makefile            # 项目基础操作指令自动化管理
├── requirements.txt    # Python 全局与虚拟环境依赖库列表
└── scrapy.cfg          # Scrapy 配置文件
```
