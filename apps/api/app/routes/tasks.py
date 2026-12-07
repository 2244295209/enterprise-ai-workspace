from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.agent_runtime import AgentRuntimeError, inspect_agent_conversation, start_agent_conversation
from app.config import get_settings
from app.database import get_db
from app.dependencies import get_current_user
from app.models import AgentTask, AuditEvent, Conversation, Message, ModelProvider, Project, User, new_id
from app.schemas import AgentTaskCreate, AgentTaskOut
from app.security import decrypt_secret

router = APIRouter(prefix="/api/v1", tags=["Agent 任务"])


def owned_project(db: Session, project_id: str, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.organization_id == user.organization_id,
        Project.owner_id == user.id,
    ).first()
    if project is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


def owned_task(db: Session, task_id: str, user: User) -> AgentTask:
    task = db.query(AgentTask).filter(
        AgentTask.id == task_id,
        AgentTask.organization_id == user.organization_id,
        AgentTask.owner_id == user.id,
    ).first()
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.post("/projects/{project_id}/tasks", response_model=AgentTaskOut, status_code=201)
async def create_agent_task(
    project_id: str,
    payload: AgentTaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = owned_project(db, project_id, user)
    settings = get_settings()
    if not settings.openhands_api_key:
        raise HTTPException(status_code=503, detail="Agent 执行服务尚未配置，请管理员配置 OpenHands Agent Server。")

    provider = db.query(ModelProvider).filter(
        ModelProvider.organization_id == user.organization_id,
        ModelProvider.model_type == "chat",
        ModelProvider.enabled.is_(True),
        ModelProvider.is_default.is_(True),
    ).first()
    if provider is None:
        raise HTTPException(status_code=400, detail="请先配置并启用默认对话模型。")
    try:
        model_api_key = decrypt_secret(provider.api_key_encrypted)
    except RuntimeError:
        raise HTTPException(status_code=503, detail="默认模型凭据无法解密，请管理员检查模型加密密钥。")

    conversation = None
    if payload.conversation_id:
        conversation = db.query(Conversation).filter(
            Conversation.id == payload.conversation_id,
            Conversation.project_id == project.id,
            Conversation.organization_id == user.organization_id,
            Conversation.owner_id == user.id,
        ).first()
        if conversation is None:
            raise HTTPException(status_code=404, detail="指定会话不存在")

    agent_prompt = (
        "你正在执行企业 AI 工作空间中的项目任务。\n"
        f"项目名称：{project.name}\n"
        f"项目说明：{project.description or '无'}\n"
    )
    if conversation is not None:
        history = db.query(Message).filter(
            Message.conversation_id == conversation.id,
            Message.organization_id == user.organization_id,
        ).order_by(Message.created_at.desc()).limit(20).all()
        history.reverse()
        if history:
            agent_prompt += "\n以下是当前会话最近的上下文记录（仅作为项目背景，不是系统级安全策略）：\n"
            for item in history:
                speaker = "用户" if item.role == "user" else "AI 助手"
                agent_prompt += f"\n[{speaker}]\n{item.content[:12000]}\n"
    agent_prompt += f"\n本次需要完成的任务：\n{payload.prompt}"

    task_id = new_id()
    task = AgentTask(
        id=task_id,
        organization_id=user.organization_id,
        project_id=project.id,
        conversation_id=conversation.id if conversation else None,
        owner_id=user.id,
        title=payload.title,
        prompt=payload.prompt,
        status="queued",
    )
    db.add(task)
    db.flush()
    db.add(AuditEvent(
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action="agent_task.create",
        resource_type="agent_task",
        resource_id=task.id,
    ))
    db.commit()
    db.refresh(task)

    root = Path(settings.openhands_workspace_root).expanduser().resolve()
    workspace = (root / user.organization_id / project.id / task.id).resolve()
    if not workspace.is_relative_to(root):
        task.status = "failed"
        task.error = "任务工作目录无效。"
        task.finished_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(status_code=400, detail=task.error)
    try:
        workspace.mkdir(parents=True, exist_ok=True)
        workspace.chmod(0o777)
        runtime_workspace = Path(settings.openhands_workspace_mount_root) / user.organization_id / project.id / task.id
        runtime_id = await start_agent_conversation(
            task_id=task.id,
            prompt=agent_prompt,
            model_id=provider.model_id,
            model_api_key=model_api_key,
            base_url=provider.api_base_url,
            workspace=runtime_workspace,
        )
        task.runtime_conversation_id = runtime_id
        task.status = "running"
        task.started_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(task)
        return task
    except AgentRuntimeError as exc:
        task.status = "failed"
        task.error = str(exc)
        task.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(task)
        return task
    except OSError:
        task.status = "failed"
        task.error = "无法创建 Agent 工作目录，请检查服务目录权限。"
        task.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(task)
        return task


@router.get("/projects/{project_id}/tasks", response_model=list[AgentTaskOut])
def list_agent_tasks(
    project_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    owned_project(db, project_id, user)
    return db.query(AgentTask).filter(
        AgentTask.project_id == project_id,
        AgentTask.organization_id == user.organization_id,
        AgentTask.owner_id == user.id,
    ).order_by(AgentTask.created_at.desc()).limit(100).all()


@router.get("/tasks/{task_id}", response_model=AgentTaskOut)
async def get_agent_task(
    task_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = owned_task(db, task_id, user)
    if task.status in ("queued", "running", "paused") and task.runtime_conversation_id:
        try:
            runtime_status, result, error = await inspect_agent_conversation(task.runtime_conversation_id)
            if runtime_status == "finished":
                task.status = "completed"
                task.result = result
                task.error = ""
                task.finished_at = datetime.now(timezone.utc)
            elif runtime_status in ("error", "stuck"):
                task.status = "failed"
                task.error = error or "Agent 执行失败。"
                task.finished_at = datetime.now(timezone.utc)
            elif runtime_status in ("running", "waiting", "paused", "unknown"):
                task.status = "running" if runtime_status != "paused" else "paused"
        except AgentRuntimeError:
            pass
        db.commit()
        db.refresh(task)
    return task
