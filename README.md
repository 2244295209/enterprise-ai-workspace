# 企业 AI 工作平台

面向企业团队的持续上下文 Agent 工作空间，优先交付 Windows 桌面客户端，同时提供 Web 版本。

## 当前阶段

当前已实现：企业初始化与登录、项目/会话/消息持久化、默认模型配置与多轮对话、OpenHands Agent Server 接入、独立 Docker 任务沙箱、持久化任务状态和 Web 任务面板。文件与产物版本、数据源安全访问、完整 RBAC 和 Windows 安装包仍在开发验证中。

## 技术路线

- 管理端与工作台：Vue 3 + TypeScript + Vite；管理端采用 Soybean Admin 设计体系与组件规范。
- 桌面端：Tauri 2，复用 Web 前端。
- API：FastAPI + SQLAlchemy 2 + Alembic。
- 数据库：PostgreSQL；本地开发提供 Docker Compose。
- 模型网关：LiteLLM 适配 OpenAI-compatible / DeepSeek / Qwen 等模型。
- Agent：以 OpenHands 等成熟开源执行引擎为重点集成对象，先做适配层，不复制其核心执行能力。
- 分析：DuckDB；文件存储接口预留本地与 S3/MinIO。

## 目录规划

- `apps/web`：Vue 工作台与管理界面
- `apps/desktop`：Tauri 2 桌面壳
- `apps/api`：FastAPI 服务
- `packages/contracts`：前后端共享 API 类型
- `infra`：本地开发与部署配置
- `docs`：架构、安全与开发文档

## 开发状态

Agent 执行通过 OpenHands Software Agent SDK 的 Agent Server REST API 接入。每个任务请求独立 Docker conversation runtime，任务目录独立挂载；开发环境使用隔离的 Docker-in-Docker daemon，不直接挂载宿主机 Docker socket。请先阅读 `docs/DEVELOPMENT.md` 的安全说明。
