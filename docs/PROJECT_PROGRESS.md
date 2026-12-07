# 企业 AI 工作空间开发进度

> 最后更新：2026-12-07  
> 当前开发分支：`feature/soybean-admin-integration`  
> 主线保护：本轮工作仅提交到功能分支，不直接修改 `main`。  
> 项目目标：以项目为中心的企业 AI Agent 工作平台，Web 与 Tauri 共用业务能力；支持持续上下文、真实 Agent 执行、文件与产物管理、组织权限、数据源授权和审计。

## 1. 当前总体状态

| 工作流 | 当前状态 | 说明 |
|---|---|---|
| 仓库基线确认 | 已完成 | 已确认当前分支和提交基线 |
| 前端现状摸查 | 已完成（静态审查） | 已确认当前仍为自制 Vue 单页，不是 Soybean Admin |
| 后端现状摸查 | 已完成（静态审查） | 已盘点路由、模型、权限和 Agent 适配器 |
| Soybean Admin 真正迁移 | 未完成 | 目前仅固定上游 submodule 和准备文档 |
| 现有前端业务迁移 | 未完成 | 需要逐页面接入统一 API |
| 后端企业接口开发 | 未完成 | RBAC、组织、数据源、文件、审计查询等需新增 |
| Web/Tauri 构建验证 | 未验证 | 当前会话未在用户本地环境执行构建 |
| 端到端业务验收 | 未验证 | 尚无可记录的完整 E2E 通过结果 |

## 2. 按日期记录的开发日志

### 2026-12-07

**任务 A：建立 Soybean Admin 迁移工作分支**

- 从仓库现有基线建立 `feature/soybean-admin-integration`。
- 保持 `main` 不变。
- 状态：已完成。

**任务 B：固定 Soybean Admin 官方上游引用**

- 新增 `.gitmodules`，引用 `https://github.com/soybeanjs/soybean-admin.git`。
- submodule 固定到上游提交 `61f2e7ff52de4448696f5d0b5ecaf38f171bc2f5`。
- 状态：迁移准备完成；并不代表应用已经使用 Soybean Admin。

**任务 C：核对当前前端**

- 检查 `apps/web/package.json`、`src/main.ts`、`src/App.vue`、`vite.config.ts`、`tsconfig.json`。
- 确认当前技术为 Vue 3 + TypeScript + Vite + Naive UI，页面逻辑集中在单个 App.vue。
- 确认尚未建立模板要求的 Pinia、完整动态路由/菜单权限和模板请求层。
- 确认项目、会话、消息、Agent 任务、产物和模型设置存在部分 API 调用；数据源、安全权限等入口仍是占位或未开放。
- 状态：静态摸查完成。

**任务 D：核对当前后端**

- 检查 FastAPI 入口、ORM 模型、Pydantic schemas、认证依赖、路由、Agent runtime、Alembic migrations。
- 确认已有认证、项目/会话/消息、模型配置、Agent 任务、产物下载与版本接口。
- 确认当前资源主要按 organization_id + owner_id 隔离；尚无完整部门/角色/权限/项目成员/数据源字段授权模型。
- 确认 AuditEvent ORM 已存在，但审计查询与统一覆盖机制尚未完成。
- 状态：静态摸查完成。

**任务 E：检查开发与发布链路**

- 检查 Windows PowerShell 开发脚本、CI workflow、Tauri 2 配置。
- 确认开发脚本目前通过 npm 安装 apps/web 依赖；CI checkout 尚未显式启用 submodules。
- 确认 Tauri 的 dev/build 命令绑定到 apps/web，迁移时需同步调整。
- 状态：静态摸查完成。

**任务 F：输出摸查和进度文档**

- 新增 `docs/CURRENT_STATE_AUDIT.md`：前后端、数据模型、API、权限、安全风险和开发优先级。
- 新增 `docs/PROJECT_PROGRESS.md`：按日期记录工作、完成状态、未验证项和后续计划。
- 状态：本次文档提交后完成。

**任务 G：核查 Soybean Admin 固定版本的真实工程结构**

- 核对官方固定 commit 的 package.json、pnpm-workspace.yaml 和源码树。
- 确认上游是 pnpm 12 + Vite Plus + Vue 3 + Pinia 4 + Vue Router 5 的多包 workspace，并依赖多个 @sa/* workspace 包。
- 明确迁移必须整体处理 workspace、CI submodule checkout、开发脚本和 Tauri 路径，不能简单把模板当作 npm 依赖。
- 状态：静态核查完成；尚未完成模板工程迁移。

## 3. 当前代码完成与未完成边界

### 已有代码（静态确认存在）

- 首次管理员初始化、登录、当前用户接口；
- 项目、会话、消息和普通模型对话；
- 管理员模型配置、更新、删除和连接测试；
- OpenHands Agent Server 任务创建与状态读取适配；
- Agent 任务产物扫描、版本登记、下载；
- PostgreSQL、Alembic、Tauri 2 基础工程。

以上均是“代码存在”，并非全部通过接口联调或业务验收。

### 尚未完成的核心功能

- Soybean Admin 真正成为 apps/web 的工程基础；
- 登录/动态路由/菜单权限/Pinia/统一请求层按模板方式集成；
- 用户、部门、角色、权限和项目成员管理；
- 完整审计写入、审计查询与导出；
- 数据源连接、表/字段/行级授权和安全查询工具；
- 通用文件上传、文件管理和对象存储；
- Agent 任务事件流、暂停/恢复/取消、审批；
- 任务日志、步骤、失败重试和更完善的上下文管理；
- Web/Tauri 生产构建和真实端到端验收。

## 4. 下一阶段任务清单

### 阶段 1：完成 Soybean Admin 工程迁移

1. 初始化 submodule 并确认上游 workspace 结构、包管理器和官方启动/构建脚本。
2. 选择与当前仓库兼容的官方应用入口，迁移模板的布局、路由、Pinia、权限、请求层和组件。
3. 将业务模块拆分为 auth、workspace/projects、conversations、agent/tasks、artifacts、admin/models。
4. 删除/退役原自制 App.vue 主页面，不保留两套并行导航系统。
5. 更新 scripts/dev.ps1、CI submodule checkout、依赖安装和 Tauri 路径。
6. 执行安装、类型检查、Web build；记录真实结果。

**验收条件：** 启动后运行的是 Soybean Admin 的真实布局/路由/状态/请求工程；不是自制页面套皮；Web 与 Tauri 共享同一套业务模块。

### 阶段 2：前端接通现有 API

1. 登录、初始化、当前用户、退出和刷新会话恢复。
2. 项目列表、创建、编辑、归档。
3. 会话列表、创建、切换、历史消息和多轮对话。
4. Agent 任务创建、状态、失败原因、刷新。
5. 产物列表、版本、下载。
6. 模型配置页面和模型连接测试。

**验收条件：** 每个页面均调用真实 API；空状态、加载、失败和权限不足有明确反馈；不使用 Mock 冒充功能。

### 阶段 3：后端企业权限与管理 API

1. 设计组织、部门、用户、角色、权限、项目成员模型和 Alembic 迁移。
2. 实现用户/部门/角色/权限管理接口。
3. 实现统一 RBAC 授权依赖和项目成员授权检查。
4. 将现有项目、会话、任务、产物接口改为统一策略校验。
5. 建立统一审计服务，覆盖登录、管理变更、模型配置、Agent 任务、文件/产物和数据访问。
6. 增加接口和越权测试。

**验收条件：** 使用不同角色、部门和项目成员账号验证允许/拒绝路径；仅前端隐藏菜单不算通过。

### 阶段 4：Agent 与文件能力

1. 任务事件、执行步骤和可追踪日志；
2. 暂停/恢复/取消及状态一致性；
3. 人工审批和高风险工具授权；
4. 文件上传、文件夹、文件版本和对象存储抽象；
5. Agent 产物预览、版本和下载。

### 阶段 5：数据源安全访问

1. 数据源连接和凭据加密存储；
2. 数据库/schema/table/column 元数据发现；
3. 用户/角色/部门/项目的数据授权；
4. 只读 SQL 校验、行列过滤、超时、结果集和资源限制；
5. Agent 只能调用平台数据访问工具，不得拿到数据库管理员凭据。

### 阶段 6：联调与交付

- 后端单元/接口/越权测试；
- 前端类型检查和生产构建；
- PostgreSQL + OpenHands Agent Server 联调；
- Web 端完整业务路径 E2E；
- Tauri Windows 开发与安装包构建；
- 部署、API、用户操作和管理员手册。

## 5. 每次后续更新的记录格式

每次开发提交后，追加：

- 日期与阶段；
- 任务目标；
- 修改文件/接口/数据库迁移；
- 真实完成内容；
- 构建/测试命令和结果；
- 已验证的用户操作路径；
- 未完成问题和风险；
- 下一步明确任务。

## 6. 当前验证声明

截至本报告日期，本轮工作已完成 GitHub 仓库静态代码审查和文档整理。没有在用户本地 Windows/WSL 环境运行服务，也没有执行 Web 构建、数据库迁移、API 联调或 Agent E2E。因此这些验证状态统一标记为“未验证”，不虚报通过。
