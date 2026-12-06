from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from src.backend.config import get_settings


class Base(DeclarativeBase):
    pass


def _make_engine_url(url: str) -> str:
    if url.startswith("sqlite") and "check_same_thread" not in url:
        sep = "&" if "?" in url else "?"
        return f"{url}{sep}check_same_thread=False"

    return url


engine = create_engine(_make_engine_url(get_settings().database_url), pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def ensure_db() -> None:
    import src.backend.models
    Base.metadata.create_all(engine)
