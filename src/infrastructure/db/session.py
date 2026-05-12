"""
SQLAlchemy engine и фабрика сессий.

Создаётся один раз при импорте модуля.
DATABASE_URL читается из конфига — если не задан, модуль не используется.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.config import settings

engine = create_engine(
    settings.database_url or "postgresql://localhost/amneziawg",
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_session() -> Generator[Session, None, None]:
    """FastAPI dependency: открывает сессию на запрос, закрывает после."""
    with SessionLocal() as session:
        yield session
