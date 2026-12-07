# Agent 产物管理

## 行为

Agent 任务完成后，Web 工作台通过任务产物接口扫描并登记任务工作目录中的文件。页面重新打开项目时，也会重新加载已完成任务的产物列表。

当前允许归档的类型包括 PDF、Office 文档、CSV、文本/Markdown、HTML、JSON、常见图片、ZIP，以及常见代码和数据文件。单文件上限为 50 MiB，每次扫描最多处理 500 个文件。隐藏路径、符号链接和常见内部目录不会被归档。

## API

- `GET /api/v1/tasks/{task_id}/artifacts`：扫描并返回任务产物。
- `GET /api/v1/artifacts/{artifact_id}/download`：下载最新文件。
- `GET /api/v1/artifacts/{artifact_id}/versions`：查看版本记录。

以上接口均要求 Bearer Token，并按企业、所有者和任务归属进行授权。文件路径由服务端根据任务工作目录和相对路径解析，不接受客户端传入任意磁盘路径。

## 数据迁移

生产环境部署后执行：

```powershell
cd apps/api
alembic upgrade head
```

开发环境启动时，当前项目仍使用 SQLAlchemy `create_all` 自动创建缺失表；生产环境应使用 Alembic。

## 当前版本边界

版本记录保存每次检测到的 SHA-256、文件大小和版本号元数据。当前下载接口提供最新工作区文件；历史版本的独立文件快照、回滚、HTML 安全预览和跨任务项目文件库仍待后续实现。不要把版本元数据误认为已经具备历史文件恢复能力。
