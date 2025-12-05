from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
import ssl

# Async engine for database operations with SSL configuration for Neon
engine = create_async_engine(
    settings.DATABASE_URL if settings.DATABASE_URL.startswith("postgresql+asyncpg") else settings.async_database_url,
    echo=settings.DEBUG,
    future=True,
    connect_args={"ssl": "require"} if "neon.tech" in settings.DATABASE_URL else {}
)

# Session factory
async_session_maker = sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base class for models
Base = declarative_base()


async def get_db() -> AsyncSession:
    """Dependency for getting async database sessions"""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
