import httpx
from sqlalchemy import (func, select)
from sqlalchemy.orm import (Session, selectinload)
from src.backend.ai import build_client
from src.backend.ai.base import ChatMessage
from src.backend.models import (Chat, Message, MessageRole, Provider)
from src.backend.schemas import (
    ChatCreate,
    ChatOut,
    ChatSummary,
    ChatUpdate,
    MessageOut,
    SendMessageResponse,
)
from src.backend import (session, BackendError)

# From providers.py
def _provider_or_raise(db: Session, provider_id: int) -> Provider:
    provider = db.get(Provider, provider_id)
    
    if provider is None:
        raise BackendError(f"Provider {provider_id} not found.")
    
    return provider

def _chat_or_raise(db: Session, chat_id: int) -> Chat:
    chat = db.scalar(
        select(Chat)
        .options(selectinload(Chat.provider), selectinload(Chat.messages))
        .where(Chat.id == chat_id)
    )

    if chat is None:
        raise BackendError(f"Chat {chat_id} not found.")
    
    return chat


def _derive_title(content: str) -> str:
    title = " ".join(content.split())
    return title[:60] + ("..." if len(title) > 60 else "")

def list_chats() -> list[ChatSummary]:
    with session() as db:
        message_count = (
            select(func.count(Message.id))
            .where(Message.chat_id == Chat.id)
            .correlate(Chat)
            .scalar_subquery()
        )

        rows = db.execute(
            select(Chat, message_count.label("message_count"))
            .order_by(Chat.updated_at.desc())
        ).all()

        return [
            ChatSummary(
                id=chat.id,
                title=chat.title,
                provider_id=chat.provider_id,
                model=chat.model,
                created_at=chat.created_at,
                updated_at=chat.updated_at,
                message_count=count,
            )
            for chat, count in rows
        ]


def create_chat(payload: ChatCreate) -> ChatOut:
    with session() as db:
        if db.get(Provider, payload.provider_id) is None:
            raise BackendError(f"Provider {payload.provider_id} not found.")
        
        chat = Chat(
            title=payload.title or "New chat",
            provider_id=payload.provider_id,
            model=payload.model,
        )

        db.add(chat)
        db.commit()

        return get_chat(chat.id)


def get_chat(chat_id: int) -> ChatOut:
    with session() as db:
        chat = _chat_or_raise(db, chat_id)
        return ChatOut.model_validate(chat)


def update_chat(chat_id: int, payload: ChatUpdate) -> ChatOut:
    with session() as db:
        chat = _chat_or_raise(db, chat_id)

        if payload.title is not None:
            chat.title = payload.title
        
        if payload.provider_id is not None:
            _provider_or_raise(db, payload.provider_id)
            chat.provider_id = payload.provider_id

        if payload.model is not None:
            chat.model = payload.model
        
        db.commit()
        return get_chat(chat.id)


def delete_chat(chat_id: int) -> None:
    with session() as db:
        chat = _chat_or_raise(db, chat_id)
        db.delete(chat)
        db.commit()


def send_message(chat_id: int, content: str) -> SendMessageResponse:
    with session() as db:
        chat = _chat_or_raise(db, chat_id)

        user_message = Message(chat_id=chat.id, role=MessageRole.USER, content=content)
        db.add(user_message)

        if chat.title == "New chat":
            chat.title = _derive_title(content)

        history: list[ChatMessage] = [
            ChatMessage(role=m.role, content=m.content) for m in chat.messages
        ]
        
        history.append(ChatMessage(role=MessageRole.USER, content=content))

        try:
            reply = build_client(chat.provider).chat(history, chat.model)
        except (httpx.HTTPError, ValueError) as exc:
            db.rollback()
            raise BackendError(f"AI provider error: {exc}") from exc

        assistant_message = Message(chat_id=chat.id, role=MessageRole.ASSISTANT, content=reply)
        db.add(assistant_message)
        db.commit()

        return SendMessageResponse(
            user_message=MessageOut.model_validate(user_message),
            assistant_message=MessageOut.model_validate(assistant_message),
        )
