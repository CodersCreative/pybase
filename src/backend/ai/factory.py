from src.backend.ai.base import AIProviderClient, ProviderConfig
from src.backend.ai.ollama import OllamaClient
from src.backend.ai.openai import OpenAICompatibleClient
from src.backend.config import get_settings
from src.backend.models import Provider, ProviderKind
from src.backend.ai.base import AIProviderClient

def build_client(provider: Provider) -> AIProviderClient:
    try:
        kind = ProviderKind(provider.kind)
    except ValueError as exc:
        raise ValueError(f"Unknown provider kind: {provider.kind}") from exc

    config = ProviderConfig(
        base_url=provider.base_url,
        api_key=provider.api_key,
        timeout=get_settings().provider_timeout,
    )

    match kind:
        case ProviderKind.OLLAMA:
            return OllamaClient(config)
        case ProviderKind.OPENAI:
            return OpenAICompatibleClient(config)
