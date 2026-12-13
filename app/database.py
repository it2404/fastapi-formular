import time
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import get_settings

settings = get_settings()

_is_sqlite = settings.database_url.startswith("sqlite")
_connect_args = {"check_same_thread": False} if _is_sqlite else {}

engine = create_engine(
    settings.database_url,
    connect_args=_connect_args,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()


def _ensure_sqlite_dir() -> None:
    """Ujistí se, že adresář pro SQLite soubor existuje."""
    if not _is_sqlite:
        return
    target = settings.database_url.replace("sqlite:///", "", 1)
    if target in ("", ":memory:"):
        return
    Path(target).parent.mkdir(parents=True, exist_ok=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(retries: int = 10, delay: float = 3.0) -> None:
    """Vytvoří tabulky. U Postgresu čeká, než bude databáze dostupná."""
    from . import models  # noqa: F401  (registrace modelů)

    _ensure_sqlite_dir()
    last_exc: Exception | None = None
    for _ in range(retries):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except Exception as exc:  # pragma: no cover - hlavně pro start v k8s
            last_exc = exc
            time.sleep(delay)
    if last_exc:
        raise last_exc
