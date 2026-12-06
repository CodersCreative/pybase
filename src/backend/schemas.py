from datetime import datetime
from pydantic import BaseModel, Field
from src.backend.models import MessageRole, ProviderKind

# Providers

class ProviderBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    kind: ProviderKind
    base_url: str = Field(min_length=1, max_length=500)
    api_key: str | None = Field(default=None, max_length=500)


class ProviderCreate(ProviderBase):
    pass


class ProviderUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    kind: ProviderKind | None = None
    base_url: str | None = Field(default=None, min_length=1, max_length=500)
    api_key: str | None = Field(default=None, max_length=500)


class ProviderOut(ProviderBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}

# Model

class ModelInfo(BaseModel):
    id: str
    name: str


class ModelChoice(BaseModel):
    key: str
    provider_id: int
    provider_name: str
    model_id: str
    model_name: str
    label: str


class ChatCreate(BaseModel):
    provider_id: int
    model: str = Field(min_length=1, max_length=200)
    title: str | None = Field(default=None, max_length=300)


class ChatUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=300)
    provider_id: int | None = None
    model: str | None = Field(default=None, min_length=1, max_length=200)


class MessageOut(BaseModel):
    id: int
    chat_id: int
    role: MessageRole
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatOut(BaseModel):
    id: int
    title: str
    provider_id: int
    model: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageOut] = []

    model_config = {"from_attributes": True}


class ChatSummary(BaseModel):
    id: int
    title: str
    provider_id: int
    model: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0

    model_config = {"from_attributes": True}


class SendMessageResponse(BaseModel):
    user_message: MessageOut
    assistant_message: MessageOut
