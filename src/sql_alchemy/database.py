from collections.abc import AsyncGenerator, Callable, Generator
from contextlib import AbstractContextManager, asynccontextmanager, contextmanager
from functools import cached_property
from typing import Any

from loguru import logger
from pydantic_settings import BaseSettings
from sqlalchemy import NullPool, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session, sessionmaker


class DbSettings(BaseSettings):
    PGBOUNCER_HOST: str = "localhost"
    PGBOUNCER_PORT: int = 5432
    PGBOUNCER_USER: str = "username"
    PGBOUNCER_PASSWORD: str = "password"
    PGBOUNCER_DB: str = "dockely"
    DEBUG: bool = True

    @cached_property
    def postgres_url(self) -> str:
        return f"{self.PGBOUNCER_USER}:{self.PGBOUNCER_PASSWORD}@{self.PGBOUNCER_HOST}:{self.PGBOUNCER_PORT}/{self.PGBOUNCER_DB}"  # noqa: E501

    @cached_property
    def db_url(self) -> str:
        return f"postgresql://{self.postgres_url}"

    @cached_property
    def db_url_async_sqlalchemy(self) -> str:
        return f"postgresql+asyncpg://{self.postgres_url}"

    @cached_property
    def db_url_alembic(self) -> str:
        return f"postgresql+psycopg2://{self.postgres_url}"

    class Config:
        case_sensitive = True


settings = DbSettings()


sync_engine = create_engine(settings.db_url, echo=settings.DEBUG)
sync_database_session = sessionmaker(autocommit=False, autoflush=True, bind=sync_engine)

engine = create_async_engine(
    settings.db_url_async_sqlalchemy,
    future=True,
    echo=settings.DEBUG,
    isolation_level="READ COMMITTED",
    pool_pre_ping=False,
    poolclass=NullPool,
)  # noqa: E501

async_database_session = sessionmaker(
    engine,
    autoflush=True,
    expire_on_commit=False,
    class_=AsyncSession,
    autobegin=True,
)


def get_sync_db() -> Generator[Session, None, None]:
    session: Session = sync_database_session()
    try:
        yield session
        session.commit()
    except SQLAlchemyError as sql_ex:
        logger.debug(f"SQLAlchemy session rollback from sql_ex: {sql_ex}")
        session.rollback()
        raise sql_ex
    finally:
        session.close()


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_database_session() as session:
        try:
            yield session
            await session.commit()
        except SQLAlchemyError as sql_ex:
            await session.rollback()
            raise sql_ex
        finally:
            await session.close()


get_db_sync_context_manager: Callable[[], AbstractContextManager[Session]] = contextmanager(get_sync_db)
get_db_async_context_manager = asynccontextmanager(get_async_db)


def _todict(obj: Any) -> dict[Any, Any]:
    """Return the object's dict excluding private attributes,
    sqlalchemy state and relationship attributes.
    """
    excl = ("_sa_adapter", "_sa_instance_state")
    return {k: v for k, v in vars(obj).items() if not k.startswith("_") and not any(hasattr(v, a) for a in excl)}


class BaseSQLAlchemy:
    def __repr__(self) -> str:
        params = ", ".join(f"{k}={v}" for k, v in _todict(self).items())
        return f"{self.__class__.__name__}({params})"


Base = declarative_base(cls=BaseSQLAlchemy)


