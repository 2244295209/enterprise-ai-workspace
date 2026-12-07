# 企业 AI 工作平台

面向企业团队的持续上下文 Agent 工作空间，优先交付 Windows 桌面客户端，同时提供 Web 版本。

## 当前阶段

项目正在搭建可运行的基础骨架。首期目标：统一登录与权限、模型配置、项目/会话持久化、Agent 任务执行、文件与产物版本管理，以及 Tauri 2 Windows 桌面封装。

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

当前提交为项目初始化基线；后续按可运行、可验证的垂直切片逐步交付，不把未实现功能标成已完成。
