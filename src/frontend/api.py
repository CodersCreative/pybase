from src.backend import chats, providers
from src.backend.models import ProviderKind
from src.backend.schemas import (
    ChatCreate,
    ChatOut,
    ChatSummary,
    ChatUpdate,
    ModelChoice,
    ModelInfo,
    ProviderCreate,
    ProviderOut,
    ProviderUpdate,
    SendMessageResponse,
)


class BackendClient:
    # providers

    def list_providers(self) -> list[ProviderOut]:
        return providers.list_providers()

    def create_provider(
        self, name: str, kind: ProviderKind, base_url: str, api_key: str | None = None
    ) -> ProviderOut:
        return providers.create_provider(
            ProviderCreate(name=name, kind=kind, base_url=base_url, api_key=api_key)
        )

    def update_provider(
        self,
        provider_id: int,
        *,
        name: str | None = None,
        kind: ProviderKind | None = None,
        base_url: str | None = None,
        api_key: str | None = None,
    ) -> ProviderOut:
        fields = {
            k: v
            for k, v in {
                "name": name,
                "kind": kind,
                "base_url": base_url,
                "api_key": api_key,
            }.items()
            if v is not None
        }
        return providers.update_provider(provider_id, ProviderUpdate.model_validate(fields))

    def delete_provider(self, provider_id: int) -> None:
        providers.delete_provider(provider_id)

    def list_models(self, provider_id: int) -> list[ModelInfo]:
        return providers.list_models(provider_id)

    def list_model_choices(self) -> list[ModelChoice]:
        return providers.list_model_choices()

    # chats

    def list_chats(self) -> list[ChatSummary]:
        return chats.list_chats()

    def create_chat(self, provider_id: int, model: str) -> ChatOut:
        return chats.create_chat(ChatCreate(provider_id=provider_id, model=model))

    def get_chat(self, chat_id: int) -> ChatOut:
        return chats.get_chat(chat_id)

    def update_chat(
        self,
        chat_id: int,
        *,
        title: str | None = None,
        provider_id: int | None = None,
        model: str | None = None,
    ) -> ChatOut:
        return chats.update_chat(
            chat_id,
            ChatUpdate(title=title, provider_id=provider_id, model=model),
        )

    def delete_chat(self, chat_id: int) -> None:
        chats.delete_chat(chat_id)

    def send_message(self, chat_id: int, content: str) -> SendMessageResponse:
        return chats.send_message(chat_id, content)
