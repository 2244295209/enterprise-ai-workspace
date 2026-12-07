from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import AuditEvent, Conversation, Message, ModelProvider, Project, User
from app.security import decrypt_secret
from app.schemas import ChatTurnOut, ConversationCreate, ConversationOut, MessageCreate, MessageOut, ProjectCreate, ProjectOut, ProjectUpdate

router = APIRouter(prefix="/api/v1", tags=["工作空间"])


def owned_project(db: Session, project_id: str, user: User) -> Project:
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == user.organization_id, Project.owner_id == user.id).first()
    if project is None:
        raise HTTPException(status_code=404, detail="项目不存在")
    return project


def owned_conversation(db: Session, conversation_id: str, user: User) -> Conversation:
    conversation = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.organization_id == user.organization_id, Conversation.owner_id == user.id).first()
    if conversation is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return conversation


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Project).filter(Project.organization_id == user.organization_id, Project.owner_id == user.id, Project.archived.is_(False)).order_by(Project.updated_at.desc()).all()


@router.post("/projects", response_model=ProjectOut, status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = Project(organization_id=user.organization_id, owner_id=user.id, name=payload.name, description=payload.description)
    db.add(project)
    db.flush()
    db.add(AuditEvent(organization_id=user.organization_id, actor_user_id=user.id, action="project.create", resource_type="project", resource_id=project.id))
    db.commit()
    db.refresh(project)
    return project


@router.patch("/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: str, payload: ProjectUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    project = owned_project(db, project_id, user)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects/{project_id}/conversations", response_model=list[ConversationOut])
def list_conversations(project_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_project(db, project_id, user)
    return db.query(Conversation).filter(Conversation.project_id == project_id, Conversation.owner_id == user.id).order_by(Conversation.updated_at.desc()).all()


@router.post("/projects/{project_id}/conversations", response_model=ConversationOut, status_code=201)
def create_conversation(project_id: str, payload: ConversationCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_project(db, project_id, user)
    conversation = Conversation(organization_id=user.organization_id, project_id=project_id, owner_id=user.id, title=payload.title)
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
def list_messages(conversation_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    owned_conversation(db, conversation_id, user)
    return db.query(Message).filter(Message.conversation_id == conversation_id, Message.organization_id == user.organization_id).order_by(Message.created_at.asc()).all()


@router.post("/conversations/{conversation_id}/messages", response_model=MessageOut, status_code=201)
def create_message(conversation_id: str, payload: MessageCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = owned_conversation(db, conversation_id, user)
    message = Message(organization_id=user.organization_id, conversation_id=conversation.id, role="user", content=payload.content, status="received")
    db.add(message)
    conversation.updated_at = message.created_at
    db.commit()
    db.refresh(message)
    return message


@router.post("/conversations/{conversation_id}/chat", response_model=ChatTurnOut)
async def chat_turn(conversation_id: str, payload: MessageCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    conversation = owned_conversation(db, conversation_id, user)
    user_message = Message(
        organization_id=user.organization_id,
        conversation_id=conversation.id,
        role="user",
        content=payload.content,
        status="received",
    )
    db.add(user_message)
    conversation.updated_at = user_message.created_at
    db.flush()

    provider = db.query(ModelProvider).filter(
        ModelProvider.organization_id == user.organization_id,
        ModelProvider.model_type == "chat",
        ModelProvider.enabled.is_(True),
        ModelProvider.is_default.is_(True),
    ).first()
    if provider is None:
        db.commit()
        db.refresh(user_message)
        return ChatTurnOut(user_message=user_message, warning="尚未配置默认对话模型，消息已保存；请管理员先配置模型。")

    try:
        api_key = decrypt_secret(provider.api_key_encrypted)
    except RuntimeError:
        db.commit()
        db.refresh(user_message)
        return ChatTurnOut(user_message=user_message, warning="默认模型凭据无法解密，请管理员检查模型加密密钥。")

    history = db.query(Message).filter(
        Message.conversation_id == conversation.id,
        Message.organization_id == user.organization_id,
    ).order_by(Message.created_at.desc()).limit(20).all()
    history.reverse()
    messages = [{"role": "system", "content": f"你是企业 AI 工作空间中的中文 AI 助手。当前项目：{conversation.project.name}。请准确回答，不得声称已经执行未实际执行的操作。"}]
    messages.extend({"role": item.role if item.role in ("user", "assistant") else "user", "content": item.content} for item in history)

    url = provider.api_base_url.rstrip("/") + "/chat/completions"
    request_payload = {"model": provider.model_id, "messages": messages, "stream": False}
    try:
        import httpx
        async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=10.0)) as client:
            response = await client.post(url, json=request_payload, headers={"Authorization": f"Bearer {api_key}"})
        if not response.is_success:
            db.commit()
            db.refresh(user_message)
            return ChatTurnOut(user_message=user_message, warning=f"模型服务调用失败（HTTP {response.status_code}），用户消息已保存。", model=provider.model_id)
        data = response.json()
        answer = data.get("choices", [{}])[0].get("message", {}).get("content")
        if not answer:
            db.commit()
            db.refresh(user_message)
            return ChatTurnOut(user_message=user_message, warning="模型服务未返回有效文本，用户消息已保存。", model=provider.model_id)
        assistant_message = Message(
            organization_id=user.organization_id,
            conversation_id=conversation.id,
            role="assistant",
            content=str(answer),
            status="complete",
        )
        db.add(assistant_message)
        conversation.updated_at = assistant_message.created_at
        db.commit()
        db.refresh(user_message)
        db.refresh(assistant_message)
        return ChatTurnOut(user_message=user_message, assistant_message=assistant_message, model=provider.model_id)
    except httpx.TimeoutException:
        db.commit()
        db.refresh(user_message)
        return ChatTurnOut(user_message=user_message, warning="模型服务响应超时，用户消息已保存。", model=provider.model_id)
    except httpx.RequestError:
        db.commit()
        db.refresh(user_message)
        return ChatTurnOut(user_message=user_message, warning="无法连接模型服务，用户消息已保存。", model=provider.model_id)
    except ValueError:
        db.commit()
        db.refresh(user_message)
        return ChatTurnOut(user_message=user_message, warning="模型服务返回了无法识别的响应，用户消息已保存。", model=provider.model_id)
