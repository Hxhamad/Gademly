from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event, JSON
import json
from app.core.config import settings

# Use SQLite for local demo, PostgreSQL for production
DATABASE_URL = settings.DATABASE_URL

# SQLite doesn't need pool settings
if DATABASE_URL.startswith("sqlite"):
    engine = create_async_engine(
        DATABASE_URL.replace("sqlite:///", "sqlite+aiosqlite:///"),
        echo=settings.DEBUG,
        # Handle JSON serialization for SQLite
        json_serializer=json.dumps,
        json_deserializer=json.loads,
    )
else:
    engine = create_async_engine(
        DATABASE_URL,
        echo=settings.DEBUG,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
    )

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
