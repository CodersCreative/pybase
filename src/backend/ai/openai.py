from typing import Any
import httpx
from src.backend.ai.base import AIProviderClient, ChatMessage


def _normalize_base_url(base_url: str) -> str:
    url = base_url.rstrip("/")
    
    if url.endswith("/v1"):
        return url
    
    return f"{url}/v1"


class OpenAICompatibleClient(AIProviderClient):
    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        
        if self._config.api_key:
            headers["Authorization"] = f"Bearer {self._config.api_key}"

        return headers

    def list_models(self) -> list[tuple[str, str]]:
        response = httpx.get(
            f"{_normalize_base_url(self._config.base_url)}/models",
            headers=self._headers(),
            timeout=self._config.timeout,
        )

        response.raise_for_status()
        payload: dict[str, Any] = response.json()

        return [(m["id"], m.get("id", m["id"])) for m in payload.get("data", [])]

    def chat(self, messages: list[ChatMessage], model: str) -> str:
        response = httpx.post(
            f"{_normalize_base_url(self._config.base_url)}/chat/completions",
            headers=self._headers(),
            json={"model": model, "messages": messages},
            timeout=self._config.timeout,
        )

        response.raise_for_status()
        payload: dict[str, Any] = response.json()
        choices = payload.get("choices", [])
        
        if not choices:
            return ""
        
        return str(choices[0].get("message", {}).get("content", ""))
