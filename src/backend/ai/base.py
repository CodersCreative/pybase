from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TypedDict


class ChatMessage(TypedDict):
    role: str
    content: str


@dataclass(frozen=True)
class ProviderConfig:
    base_url: str
    api_key: str | None = None
    timeout: float = 120.0


class AIProviderClient(ABC):
    def __init__(self, config: ProviderConfig) -> None:
        self._config = config

    @abstractmethod
    def list_models(self) -> list[tuple[str, str]]:
        pass

    @abstractmethod
    def chat(self, messages: list[ChatMessage], model: str) -> str:
        pass

    @property
    def config(self) -> ProviderConfig:
        return self._config
