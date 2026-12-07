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

首次启动会创建本地 .env、Python 虚拟环境、安装依赖并启动 PostgreSQL；随后分别打开 API 和 Web 开发终端。

- Web: http://localhost:5173
- API 健康检查: http://127.0.0.1:8000/health
- API 文档: http://127.0.0.1:8000/docs

## 构建 Windows 安装包

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\build-windows.ps1
```

产物目录：apps/desktop/target/release/bundle/（NSIS 安装程序与 MSI）。

## 当前实现边界

当前是可迭代的 UI/API/桌面构建基线。项目持久化、真实模型调用、Agent 引擎、文件上传和权限系统仍需逐步接入；工作台上的发送/附件/数据源控件尚未连接真实服务端，不能作为已交付功能使用。
