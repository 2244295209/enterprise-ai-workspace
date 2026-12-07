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

首次启动 Web 页面可直接初始化企业和管理员。提交组织名称、管理员邮箱、显示名称、至少 12 位密码，以及脚本首次生成的 `bootstrap_key`。此接口成功一次后会拒绝再次初始化。后续使用邮箱和密码登录。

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

当前已经具备账号初始化/登录、项目/会话/消息持久化、多轮模型对话、管理员模型配置 UI，以及 OpenHands Agent Server 任务适配和任务状态 API。文件上传、产物版本、数据源授权、团队共享与细粒度 RBAC 仍未完成。

## 模型供应商配置 API

管理员登录后可在 Web「模型与设置」弹窗管理，也可通过 Swagger 调用：

- `GET /api/v1/admin/models`：查看本企业模型配置（不返回 API Key）。
- `POST /api/v1/admin/models`：新增模型，字段包括 `name`、`provider`、`api_base_url`、`model_id`、`model_type`、`api_key`、`enabled`、`is_default`。
- `PATCH /api/v1/admin/models/{id}`：修改配置；仅在传入新 `api_key` 时轮换密钥。
- `DELETE /api/v1/admin/models/{id}`：删除模型配置。
- `POST /api/v1/admin/models/{id}/test`：测试 OpenAI-compatible 对话接口连通性。
- `GET /api/v1/models`：员工获取本企业已启用模型列表，不包含密钥。

API Key 使用 `MODEL_ENCRYPTION_KEY` 对称加密后存入数据库，密钥本身只保存在服务端环境变量。更换加密密钥前必须先完成数据库凭据迁移，否则既有密文将无法解密。当前测试接口只支持 chat 类型的 OpenAI-compatible `/chat/completions`。

## 多轮 AI 对话

前端发送消息时调用 `POST /api/v1/conversations/{conversation_id}/chat`。服务端先保存用户消息，再读取本企业启用且设为默认的 chat 模型，解密 API Key，通过 OpenAI-compatible `/chat/completions` 接口生成回复，并把助手回复保存为独立消息。每轮最多携带最近 20 条对话消息；没有默认模型或模型服务失败时，用户消息仍会保留，并返回明确提示。

普通聊天接口只负责多轮文本对话，不会自行执行工具。需要执行实际工作时，请使用工作台的「执行任务」按钮启动独立 Agent 任务。企业数据源访问、审批工作流、文件上传与产物版本仍未接入。

## OpenHands Agent 任务执行

开发启动脚本会通过 Docker Compose 启动 PostgreSQL、OpenHands Agent Server 和独立的 Docker-in-Docker 沙箱守护进程。首次启动需要拉取 OpenHands 与 Docker 镜像，时间取决于网络速度。

- Agent Server API：`http://127.0.0.1:3000`，仅绑定本机回环地址。
- Agent 工作目录：仓库根目录 `data/agent-workspaces/{organization_id}/{project_id}/{task_id}`。
- 沙箱：每个任务请求 OpenHands 使用独立 Docker conversation runtime，限制为 2GB 内存、1 CPU，默认关闭浏览器。
- 模型：使用企业已启用的默认 chat 模型；API Key 由平台解密后通过受保护的本机 Agent Server API 传递。
- OpenHands 会话密钥和加密密钥由启动脚本随机生成并保存在本机 `.env`；不要删除或随意更换，否则已有会话数据可能无法恢复。

任务 API：
- `POST /api/v1/projects/{project_id}/tasks`：创建并启动 Agent 任务，JSON 包含 `title`、`prompt`，可选 `conversation_id`。
- `GET /api/v1/projects/{project_id}/tasks`：列出当前用户在该项目的任务。
- `GET /api/v1/tasks/{task_id}`：读取任务状态；该请求会向 Agent Server 同步一次最新状态。

Web 工作台的「执行任务」按钮会创建 Agent 任务，任务面板每 4 秒刷新状态。任务上下文会带入当前项目说明及当前会话最近 20 条消息。

**安全边界：** 开发环境的 Docker-in-Docker 服务使用 `privileged` 模式，但不挂载宿主机 Docker socket；它有独立 Docker daemon 和独立数据卷。该方案用于本地开发/验证，仍需把 DinD 所在宿主机视为高权限执行节点。生产环境应将 Agent Server 与沙箱 daemon 部署在专用、隔离的 Worker 主机或集群，设置网络出口策略、资源配额、镜像白名单和审计，不要直接照搬开发 Compose 到生产。

当前 Agent 工具仅启用 Terminal 与 File Editor，任务工作区仅挂载当前任务目录。尚未向 Agent 提供企业数据库凭据、内网数据源、文件中心或审批工具，因此它不能代表平台完成 SQL 数据访问、企业文件库操作或高风险审批。
