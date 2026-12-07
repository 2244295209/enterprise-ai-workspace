from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


class BootstrapRequest(BaseModel):
    bootstrap_key: str = Field(min_length=16)
    organization_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    organization_id: str
    email: str
    display_name: str
    is_admin: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=5000)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=5000)
    archived: bool | None = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    description: str
    archived: bool
    created_at: datetime
    updated_at: datetime


class ConversationCreate(BaseModel):
    title: str = Field(default="新会话", min_length=1, max_length=200)


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str
    title: str
    created_at: datetime
    updated_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=100000)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    conversation_id: str
    role: str
    content: str
    status: str
    created_at: datetime


class ModelProviderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    provider: str = Field(min_length=1, max_length=80)
    api_base_url: HttpUrl
    model_id: str = Field(min_length=1, max_length=200)
    model_type: str = Field(default="chat", pattern="^(chat|embedding|image|video|audio)$")
    api_key: str = Field(min_length=8, max_length=500)
    enabled: bool = True
    is_default: bool = False


class ModelProviderUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    provider: str | None = Field(default=None, min_length=1, max_length=80)
    api_base_url: HttpUrl | None = None
    model_id: str | None = Field(default=None, min_length=1, max_length=200)
    model_type: str | None = Field(default=None, pattern="^(chat|embedding|image|video|audio)$")
    api_key: str | None = Field(default=None, min_length=8, max_length=500)
    enabled: bool | None = None
    is_default: bool | None = None


class ModelProviderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    provider: str
    api_base_url: str
    model_id: str
    model_type: str
    enabled: bool
    is_default: bool
    created_at: datetime

class ChatTurnOut(BaseModel):
    user_message: MessageOut
    assistant_message: MessageOut | None = None
    warning: str | None = None
    model: str | None = None


class AgentTaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    prompt: str = Field(min_length=1, max_length=20000)
    conversation_id: str | None = None


class AgentTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    project_id: str
    conversation_id: str | None
    title: str
    prompt: str
    status: str
    result: str
    error: str
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None
