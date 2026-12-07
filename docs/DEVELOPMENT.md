# 开发与 Windows 构建

## 环境要求

- Windows 10/11 64-bit
- Python 3.12
- Node.js 22 LTS
- Rust stable（rustup）
- Microsoft C++ Build Tools、Windows 10/11 SDK、WebView2 Runtime
- Docker Desktop（用于本地 PostgreSQL）

## 启动 Web/API

在仓库根目录打开 PowerShell：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\dev.ps1
```

首次启动会创建本地 .env 并生成随机 JWT/管理员初始化密钥，安装 Python 与 Node 依赖并启动 PostgreSQL；管理员初始化密钥只在首次生成时显示，请妥善保存。随后分别打开 API 和 Web 开发终端。

- Web: http://localhost:5173
- API 健康检查: http://127.0.0.1:8000/health
- API 文档: http://127.0.0.1:8000/docs

## 首次初始化管理员

当前提供后端初始化接口（前端初始化表单正在开发中）。启动 API 后可使用 Swagger 的 `POST /api/v1/auth/bootstrap`，提交组织名称、管理员邮箱、显示名称、至少 12 位密码，以及脚本首次生成的 `bootstrap_key`。此接口成功一次后会拒绝再次初始化。登录接口为 `POST /api/v1/auth/login`。

## 数据库迁移

开发环境启动时会自动创建缺失表。正式环境请在 `apps/api` 目录执行：

```powershell
alembic upgrade head
```

不要在生产环境依赖 SQLAlchemy 的自动建表逻辑。

## 构建 Windows 安装包

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\build-windows.ps1
```

产物目录：apps/desktop/target/release/bundle/（NSIS 安装程序与 MSI）。

## 当前实现边界

当前已经具备账号初始化/登录、用户身份校验、项目/会话/消息数据库模型及按项目所有者隔离的 API。前端登录/初始化页面、真实模型调用、Agent 执行、文件上传、数据源授权、团队共享与细粒度 RBAC 仍需逐步接入；目前不应把这些未完成部分当成已交付能力。

## 模型供应商配置 API

管理员登录后可使用 Swagger 或管理界面（管理 UI 后续接入）调用：

- `GET /api/v1/admin/models`：查看本企业模型配置（不返回 API Key）。
- `POST /api/v1/admin/models`：新增模型，字段包括 `name`、`provider`、`api_base_url`、`model_id`、`model_type`、`api_key`、`enabled`、`is_default`。
- `PATCH /api/v1/admin/models/{id}`：修改配置；仅在传入新 `api_key` 时轮换密钥。
- `DELETE /api/v1/admin/models/{id}`：删除模型配置。
- `POST /api/v1/admin/models/{id}/test`：测试 OpenAI-compatible 对话接口连通性。
- `GET /api/v1/models`：员工获取本企业已启用模型列表，不包含密钥。

API Key 使用 `MODEL_ENCRYPTION_KEY` 对称加密后存入数据库，密钥本身只保存在服务端环境变量。更换加密密钥前必须先完成数据库凭据迁移，否则既有密文将无法解密。当前测试接口只支持 chat 类型的 OpenAI-compatible `/chat/completions`。

## 多轮 AI 对话

前端发送消息时调用 `POST /api/v1/conversations/{conversation_id}/chat`。服务端先保存用户消息，再读取本企业启用且设为默认的 chat 模型，解密 API Key，通过 OpenAI-compatible `/chat/completions` 接口生成回复，并把助手回复保存为独立消息。每轮最多携带最近 20 条对话消息；没有默认模型或模型服务失败时，用户消息仍会保留，并返回明确提示。

当前这一层是可用的多轮模型对话，不等同于完整 Agent。SQL/Python/文件/浏览器等工具规划执行、任务状态、审批与产物版本还未接入；助手不会假称已执行这些操作。
