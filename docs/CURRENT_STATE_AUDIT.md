# 当前代码现状摸查报告

> 项目：企业 AI 工作空间（Enterprise AI Workspace）  
> 检查日期：2026-12-07  
> 检查分支：`feature/soybean-admin-integration`  
> 检查基线：`58e7f964be8c6d20047d155975c26bff70907f3b`  
> 范围：GitHub 仓库当前提交中的前端、后端、数据库模型/迁移、开发脚本、CI 与 Tauri 配置。  
> 说明：本报告是静态代码审查结果，不代表已在用户本地环境运行或通过端到端测试。

## 1. 结论摘要

当前仓库已经有一个可继续演进的最小业务骨架：FastAPI、PostgreSQL、SQLAlchemy/Alembic、OpenHands Agent Server 适配器、Vue 前端和 Tauri 2 壳。但目前不应视为可交付的企业级工作平台。最主要的原因是：

1. 前端尚未真正集成 Soybean Admin，当前是自制的单文件 Vue 页面。
2. 后端现有能力集中在单组织、用户本人拥有资源的基础场景，缺少完整组织架构、RBAC、团队协作和数据授权。
3. Agent 任务可以创建并查询状态，但暂停/恢复/取消、事件流、审批、数据源工具和更完整的任务生命周期尚未形成闭环。
4. 文件产物以 Agent 工作目录扫描为主，缺少通用文件上传、对象存储、文件夹/项目文件管理与完整预览能力。
5. 审计事件模型已有雏形，但没有完整审计服务、查询 API 和覆盖所有敏感动作的统一机制。
6. 仓库存在少量安全/工程风险，需要在新增功能时同步处理，不能只增加页面。

## 2. 前端现状

### 2.1 当前工程

| 项目 | 当前情况 | 判断 |
|---|---|---|
| 框架 | Vue 3 + TypeScript + Vite | 已存在 |
| UI | Naive UI | 已存在，但不是 Soybean Admin 的完整工程体系 |
| 路由 | Vue Router 依赖存在 | 当前主页面仍由单个 App.vue 驱动，尚未建立目标动态路由体系 |
| 状态管理 | 未发现 Pinia 依赖 | 需要引入并按模板约定组织 |
| 权限菜单 | 当前主要依赖 user.is_admin 条件显示按钮 | 不足以支持角色/菜单/数据权限 |
| 请求层 | App.vue 内部自定义 fetch request | 缺少统一模块、拦截器、错误处理和 API 类型分层 |
| 页面结构 | 登录、项目、会话、任务、产物、模型设置集中在 App.vue | 耦合高，需拆分业务模块 |
| 样式 | 大量全局 CSS | 需迁移到模板布局、主题和组件规范 |
| 构建 | npm + Vite + vue-tsc | 现有脚本可用，但需迁移适配 |
| 桌面 | Tauri 2 指向 apps/web | 必须保持 Web/Tauri 共用业务页面 |

### 2.2 当前页面和功能的实际情况

- 登录/首次初始化：页面直接调用 `/api/v1/auth/login` 和 `/api/v1/auth/bootstrap`。
- 项目：可以请求项目列表、创建项目和切换项目；页面没有形成完整项目管理页面。
- 会话/消息：有会话列表和普通文本对话请求；前端将 token 存在 localStorage。
- Agent：有创建任务、列表/状态轮询和错误提示；页面每 4 秒轮询任务。
- 产物：完成任务后加载产物并提供下载入口；尚非完整文件中心。
- 模型：管理员可加载、新增、测试、删除模型；模型管理被放在自制弹窗中，不是独立管理页面。
- 数据源、安全权限、帮助等导航入口中有未接入或仅占位的功能，不能算已完成。

### 2.3 Soybean Admin 迁移要求

已通过 submodule 固定上游源码引用，但这只是迁移准备，不是实际集成。后续必须把官方模板的工程结构作为真实前端基础，落实：

- 模板的 workspace/包管理和官方启动、构建方式；
- 模板布局、主题、通用组件、图标体系；
- Pinia 状态管理；
- Vue Router 路由组织、动态路由与菜单权限；
- 模板请求层与统一 API client；
- 登录鉴权、用户信息和权限状态；
- 将业务模块放入独立目录，不再用单文件承载全部业务；
- 迁移完成后调整 Windows 开发脚本、CI 和 Tauri 的 dev/build 路径。

不接受只复制模板 CSS、仅增加一个 Soybean 外壳、或只在 package.json 增加依赖作为“完成迁移”。

## 3. 后端现状

### 3.1 当前技术结构

- FastAPI：应用入口为 `apps/api/app/main.py`。
- 数据库：SQLAlchemy ORM + PostgreSQL。
- 迁移：Alembic，当前迁移文件覆盖初始组织/用户/项目/会话/消息、模型、Agent 任务、产物。
- 身份认证：JWT Bearer；密码哈希；首个管理员通过一次性 bootstrap key 初始化。
- 模型密钥：通过 Fernet 类加密机制存储，API 响应不应返回原始密钥。
- Agent：平台通过 `agent_runtime.py` 调用 OpenHands Agent Server，并使用独立 Docker conversation runtime。
- 产物：Agent 任务完成后扫描任务 workspace，登记允许后缀文件、checksum 和版本记录。

### 3.2 已有 API 盘点

| 模块 | 当前路由 | 当前能力 |
|---|---|---|
| 认证 | `POST /api/v1/auth/bootstrap` | 首次创建组织与管理员 |
| 认证 | `POST /api/v1/auth/login` | 邮箱密码登录 |
| 认证 | `GET /api/v1/auth/me` | 当前登录用户 |
| 项目 | `GET/POST /api/v1/projects` | 当前用户项目列表/创建 |
| 项目 | `PATCH /api/v1/projects/{id}` | 更新项目字段 |
| 会话 | `GET/POST /api/v1/projects/{id}/conversations` | 项目会话列表/创建 |
| 消息 | `GET /api/v1/conversations/{id}/messages` | 会话消息历史 |
| 对话 | `POST /api/v1/conversations/{id}/chat` | 保存用户消息、调用默认 chat 模型、保存助手回复 |
| 模型 | `GET /api/v1/models` | 获取组织启用模型 |
| 模型管理 | `GET/POST /api/v1/admin/models` | 管理员查看/新增模型 |
| 模型管理 | `PATCH/DELETE /api/v1/admin/models/{id}` | 修改/删除模型 |
| 模型管理 | `POST /api/v1/admin/models/{id}/test` | 测试模型连接 |
| Agent | `POST /api/v1/projects/{id}/tasks` | 创建并尝试启动任务 |
| Agent | `GET /api/v1/projects/{id}/tasks` | 当前用户项目任务列表 |
| Agent | `GET /api/v1/tasks/{id}` | 同步并读取任务状态 |
| 产物 | `GET /api/v1/tasks/{id}/artifacts` | 同步并列出任务产物 |
| 产物 | `GET /api/v1/artifacts/{id}/versions` | 产物版本列表 |
| 产物 | `GET /api/v1/artifacts/{id}/download` | 下载产物 |
| 系统 | `GET /health` | API 健康检查 |
| 系统 | `GET /api/v1/system/info` | 系统能力信息 |

以上只确认路由在代码中存在，不代表全部经过真实数据库、模型供应商和 Agent Server 联调。

### 3.3 数据模型现状

当前 ORM 主要包含：

- `Organization`、`User`；
- `Project`、`Conversation`、`Message`；
- `ModelProvider`；
- `AgentTask`；
- `AuditEvent`；
- `Artifact`、`ArtifactVersion`。

当前缺失的关键实体包括：

- Department、Role、Permission、UserRole、RolePermission；
- 菜单/路由权限的服务端授权模型；
- 项目成员/项目角色/团队共享授权；
- DataSource、DataSourceCredential、DataSourceTable、DataSourceColumn；
- 数据访问策略、行级过滤策略、授权审批/授权版本；
- Agent 工具权限、任务审批、任务事件/步骤、任务取消与恢复状态；
- 通用 File、Folder、FileVersion、StorageObject；
- 完整审计事件分类、请求上下文和检索索引。

### 3.4 现有权限边界

当前 `get_current_user` 验证 JWT 并检查用户是否有效；项目、会话、任务和产物查询普遍同时按 organization_id 与 owner_id 过滤。这能提供基础的用户资源隔离，但不等于企业级 RBAC：

- 普通员工无法按部门/角色共享项目；
- 管理员身份主要是单一 `is_admin` 布尔值；
- 没有通用 permission dependency 或策略引擎；
- 没有项目成员授权和跨用户资源访问策略；
- 数据源、表、字段、行级权限尚不存在。

后续新增 RBAC 时，必须以服务端鉴权为准，前端隐藏菜单不能作为安全措施。

## 4. 已发现的工程与安全问题

1. `User.email` 当前是全局唯一约束，若未来支持多个组织，应明确采用全局邮箱登录还是组织内邮箱唯一，并统一登录策略。
2. 项目和任务按 owner_id 隔离，不能直接满足团队共享项目与管理员治理需求。
3. `AgentTaskCreate.conversation_id` 在创建任务时需要校验归属；现有代码有校验，但后续所有新资源引用都必须沿用组织/项目/用户范围校验。
4. Agent 任务工作目录创建后调用 chmod 0777，权限过宽；需要按运行用户/容器 UID-GID 和挂载策略收紧。
5. Agent Server 创建任务时把模型凭据传给受保护的 Agent Server；需进一步明确 Worker 信任边界、日志脱敏和网络出口限制。
6. `AuditEvent` 已有表和部分写入点，但目前没有统一审计服务和查询 API，不能称为审计功能已完成。
7. 前端 token 存在 localStorage；需要结合 XSS 风险、刷新/退出、过期策略和桌面端安全存储评估。
8. `/api/v1/system/info` 返回功能状态描述，应避免把声明性 feature 标记误当作功能验收。
9. 当前开发脚本使用 npm 安装和启动，尚未处理 Soybean Admin submodule 初始化/更新与新 workspace 安装。
10. CI checkout 当前未显式启用 submodules；真正迁移后必须同步修正 CI。
11. 当前没有证据证明此分支已完成本地构建、API 测试或 Agent E2E；本报告不把它们标为通过。

## 5. 开发优先级

### P0：前端基础迁移与现有能力接通
- 真正迁移 Soybean Admin 工程；
- 登录、当前用户、权限状态、路由和布局；
- 项目、会话、消息；
- Agent 任务、任务状态、错误处理；
- 产物列表、版本、下载；
- 模型管理；
- Web 与 Tauri 构建链路。

### P0：后端企业权限底座
- 用户管理、部门、角色、权限；
- 组织范围和项目成员授权；
- 统一 RBAC dependency/service；
- 数据库迁移、API schema、测试；
- 审计事件统一写入与查询 API。

### P1：Agent 生命周期与产物
- 任务事件/步骤/日志；
- 暂停、恢复、取消；
- Agent 审批机制；
- 文件上传与通用文件中心；
- 产物预览、版本下载、来源追踪。

### P1：数据源与安全访问
- 数据源连接配置和凭据安全存储；
- 数据库/Schema/Table/Column 元数据发现；
- 角色/部门/项目的数据访问授权；
- 只读 SQL 解析与执行、超时、行数和资源限制；
- Agent 工具通过平台服务访问数据，禁止直接下发数据库管理员凭据。

### P2：平台化完善
- 模型供应商/模型能力与用量统计；
- 操作审计、任务审计、数据访问审计；
- 通知、审批中心、系统参数；
- 运维监控、备份恢复、生产部署。

## 6. 验收规则

每项功能分四级标记：

- **代码完成**：实现已提交，但未证明运行正确；
- **构建通过**：相关类型检查/前端生产构建/后端静态检查通过；
- **接口联调通过**：真实服务、数据库和外部依赖交互成功；
- **业务验收通过**：按用户实际操作路径完成端到端测试，并验证权限和异常场景。

只有业务验收通过才可标记“完成”。所有测试必须记录环境、命令或操作路径、结果和失败项。


## 7. Soybean Admin 上游工程核查补充（2026-12-07）

已读取当前固定上游 commit 的根 package.json、pnpm-workspace.yaml 和完整 Git tree。该上游不是可直接 npm install 的单一组件包，而是一个完整应用 + workspace packages 的工程：

- 上游版本：`2.3.1`，固定 commit：`61f2e7ff52de4448696f5d0b5ecaf38f171bc2f5`。
- 包管理器：`pnpm@12.25.1`，要求 Node.js >=20.19.0、pnpm >=10.5.0。
- 工程工具链：Vite Plus（`vp`）、Vue 3、TypeScript、Naive UI、UnoCSS。
- 路由：上游 package 声明 Vue Router 5.6.0。
- 状态：Pinia 4.1.0。
- workspace packages：`@sa/axios`、`@sa/color`、`@sa/hooks`、`@sa/materials`、`@sa/utils`、`@sa/scripts`、`@sa/uno-preset`。
- 模板源码包含 layouts、router guards、store、service request、auth hooks、通用组件等完整目录。

**迁移影响：** 不能把当前 apps/web/package.json 简单替换为上游依赖，也不能沿用 npm install 假定 workspace:* 可正常解析。需要把 pnpm workspace、根目录脚本、上游包依赖、业务 app 入口、CI checkout submodules 和 Tauri 路径作为一个整体设计。优先采用真实模板工程结构并把业务模块接入模板的路由/store/request 体系，避免只复制部分 UI 组件造成“套壳”。
