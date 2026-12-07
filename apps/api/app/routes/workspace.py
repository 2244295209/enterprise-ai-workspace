from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import AuditEvent, Conversation, Message, Project, User
from app.schemas import ConversationCreate, ConversationOut, MessageCreate, MessageOut, ProjectCreate, ProjectOut, ProjectUpdate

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
