# Soybean Admin 前端迁移实施说明

> 目标分支：`feature/soybean-admin-integration`
> 上游模板：`soybeanjs/soybean-admin`（MIT）
> 固定上游版本：`61f2e7ff52de4448696f5d0b5ecaf38f171bc2f5`

## 1. 迁移原则

- 以 Soybean Admin 官方工程作为前端基础，不继续维护当前单文件自制后台壳。
- 复用官方布局、Pinia、Vue Router、动态路由、菜单权限、请求层、Naive UI、UnoCSS 和通用组件。
- 企业 AI 工作空间业务代码放在独立业务模块中，避免修改模板底层代码来承载业务。
- 保留 FastAPI、PostgreSQL、OpenHands Agent Server、Tauri 2 的既有边界；前端重构不得重写 Agent 执行引擎。
- 所有业务页面必须连接真实 API。未实现的功能显示明确的未开放状态，不使用假数据伪装可用。
- 模型 API Key、数据库凭证和平台密钥不得进入浏览器端存储或前端构建产物。

## 2. 当前前端审计结论

当前 `apps/web` 并非 Soybean Admin 工程：
- `apps/web/package.json` 只有 Vue、Vite、Naive UI、Vue Router、Lucide 等基础依赖，没有 Pinia、UnoCSS、Soybean workspace packages。
- `src/main.ts` 直接注册 Naive UI 并挂载单个 `App.vue`。
- `src/App.vue` 同时承载认证、工作台、项目、会话、消息、Agent 任务、产物下载和模型管理，页面导航中存在没有真实行为的入口。
- 当前 `scripts/dev.ps1` 通过 `npm --prefix apps/web install` 和 `npm run dev` 启动前端。
- Tauri 2 的开发命令和构建产物路径绑定到 `apps/web`，迁移时必须同步调整，不能只改浏览器入口。

## 3. 现有 API 能力（应保留并接入）

| 业务 | 现有 API |
|---|---|
| 初始化管理员 | `POST /api/v1/auth/bootstrap` |
| 登录 / 当前用户 | `POST /api/v1/auth/login`、`GET /api/v1/auth/me` |
| 项目 | `GET/POST /api/v1/projects`、`PATCH /api/v1/projects/{id}` |
| 会话 | `GET/POST /api/v1/projects/{id}/conversations` |
| 消息与普通对话 | `GET /api/v1/conversations/{id}/messages`、`POST /api/v1/conversations/{id}/chat` |
| Agent 任务 | `GET/POST /api/v1/projects/{id}/tasks`、`GET /api/v1/tasks/{id}` |
| 任务产物 | `GET /api/v1/tasks/{id}/artifacts`、`GET /api/v1/artifacts/{id}/download`、`GET /api/v1/artifacts/{id}/versions` |
| 模型配置 | `GET/POST /api/v1/admin/models`、`PATCH/DELETE /api/v1/admin/models/{id}`、`POST /api/v1/admin/models/{id}/test` |
| 系统信息 | `GET /api/v1/system/info` |

注意：以上是当前仓库已存在的 API，不代表尚未实现的数据源、组织 RBAC、审批、审计检索等功能已经可用。

## 4. 目标页面与路由

### 员工工作区
- 工作台：最近项目、任务状态、最近产物；数据来自真实 API。
- 我的项目：项目列表、创建、编辑、归档；项目隔离由服务端校验。
- 项目详情：项目说明、会话列表、会话消息、Agent 执行入口。
- Agent 任务中心：任务列表、状态、执行结果、失败原因、刷新与取消（取消接口完成后再开放）。
- 文件与产物中心：产物列表、版本记录、下载；预览能力按文件类型逐步开放。
- 模型选择：员工只能看到组织启用的模型，不返回密钥。

### 管理后台
- 模型供应商与模型：复用现有管理员 API，支持新增、编辑、删除、测试和默认模型设置。
- 用户、部门、角色、菜单权限：需要先补齐后端模型、迁移、服务端鉴权，再开放管理页面。
- 数据源连接、库表/字段/行级授权：必须服务端执行最小权限校验，Agent 不持有数据库管理员凭证。
- 审计日志：覆盖登录、权限变更、模型调用、Agent 任务、数据访问、文件和产物操作。

## 5. 实施顺序与验收标准

1. 将官方模板工程作为前端真实基础，完成依赖、构建、路由、布局、Pinia、请求层和 Tauri 路径适配。
2. 接入现有认证 API：初始化、登录、当前用户、退出；刷新页面后登录状态正确恢复。
3. 接入项目与会话 API：列表、创建、切换、消息历史和普通模型对话均真实可用。
4. 接入 Agent 任务和产物 API：提交任务、轮询状态、错误反馈、完成后同步产物、版本和下载。
5. 迁移模型管理到模板页面体系，验证管理员权限和模型连接测试。
6. 补齐组织、RBAC、数据源授权和审计后再开放对应管理页面。
7. Web 与 Tauri 共用同一套页面和业务模块；分别执行类型检查、生产构建和端到端回归。

每一阶段必须提供：变更文件清单、构建/测试结果、已验证操作、未完成边界。仅服务启动成功或页面可见不作为验收通过。
