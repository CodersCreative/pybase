from collections.abc import Iterator
from contextlib import contextmanager
from src.backend.database import (SessionLocal, ensure_db)
from sqlalchemy.orm import (Session)

@contextmanager
def session() -> Iterator[Session]:
    ensure_db()
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()

class BackendError(Exception):
    pass
