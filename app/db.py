from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Base


@lru_cache
def get_engine(database_url: str) -> Engine:
    return create_engine(database_url, pool_pre_ping=True)


@lru_cache
def initialize_schema(database_url: str) -> None:
    Base.metadata.create_all(get_engine(database_url))


def get_db() -> Iterator[Session]:
    database_url = get_settings().database_url
    initialize_schema(database_url)
    with Session(get_engine(database_url), expire_on_commit=False) as session:
        yield session
