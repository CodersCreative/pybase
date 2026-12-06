import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from src.backend.ai import build_client
from src.backend import (session, BackendError)
from src.backend.schemas import (
    ProviderOut,
    ProviderCreate,
    ProviderUpdate,
    ModelChoice,
    ModelInfo,
)
from src.backend.models import Provider

def _provider_or_raise(db: Session, provider_id: int) -> Provider:
    provider = db.get(Provider, provider_id)
    
    if provider is None:
        raise BackendError(f"Provider {provider_id} not found.")
    
    return provider

def list_providers() -> list[ProviderOut]:
    with session() as db:
        providers = db.scalars(select(Provider).order_by(Provider.id)).all()
        return [ProviderOut.model_validate(p) for p in providers]


def create_provider(payload: ProviderCreate) -> ProviderOut:
    with session() as db:
        provider = Provider(**payload.model_dump())
        db.add(provider)
        
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise BackendError("A provider with this name already exists.") from exc
        
        db.refresh(provider)
        return ProviderOut.model_validate(provider)


def update_provider(provider_id: int, payload: ProviderUpdate) -> ProviderOut:
    with session() as db:
        provider = _provider_or_raise(db, provider_id)
        
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(provider, field, value)
        
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise BackendError("A provider with this name already exists.") from exc
        
        db.refresh(provider)
        return ProviderOut.model_validate(provider)


def delete_provider(provider_id: int) -> None:
    with session() as db:
        provider = _provider_or_raise(db, provider_id)
        db.delete(provider)
        db.commit()


def list_models(provider_id: int) -> list[ModelInfo]:
    with session() as db:
        provider = _provider_or_raise(db, provider_id)

        try:
            models = build_client(provider).list_models()
        except (httpx.HTTPError, ValueError) as exc:
            raise BackendError(f"Could not reach provider: {exc}") from exc
        
        return [ModelInfo(id=model_id, name=name) for model_id, name in models]


def list_model_choices() -> list[ModelChoice]:
    choices: list[ModelChoice] = []

    for provider in list_providers():
        try:
            models = list_models(provider.id)
        except BackendError:
            continue

        for model in models:
            choices.append(
                ModelChoice(
                    key=f"{provider.id}:{model.id}",
                    provider_id=provider.id,
                    provider_name=provider.name,
                    model_id=model.id,
                    model_name=model.name,
                    label=f"{provider.name} / {model.name}",
                )
            )
    
    return choices