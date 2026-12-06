from typing import Any
import httpx
from src.backend.ai.base import AIProviderClient, ChatMessage

class OllamaClient(AIProviderClient):
    def list_models(self) -> list[tuple[str, str]]:
        response = httpx.get(
            f"{self._config.base_url}/api/tags",
            timeout=self._config.timeout,
        )
        
        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        models = payload.get("models", [])
        
        return [(m["name"], m.get("model", m["name"])) for m in models]

    def chat(self, messages: list[ChatMessage], model: str) -> str:
        response = httpx.post(
            f"{self._config.base_url}/api/chat",
            json={"model": model, "messages": messages, "stream": False},
            timeout=self._config.timeout,
        )

        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        
        return str(payload.get("message", {}).get("content", ""))
