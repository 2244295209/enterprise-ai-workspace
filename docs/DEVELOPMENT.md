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
