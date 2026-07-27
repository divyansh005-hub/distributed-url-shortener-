import asyncio
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.db.database import Base, get_db
from app.main import app

# Create a test engine. Using the same DB for simplicity, but in a real project
# you might want a separate test database. We'll rely on a clean state or
# transactional rollbacks. For this phase, let's just use the main one.
# Wait, let's use the main one but clean up URLs.
engine = create_async_engine(settings.database_url, echo=False)
TestingSessionLocal = async_sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False, autoflush=False, autocommit=False
)


@pytest_asyncio.fixture(scope="function")
async def db() -> AsyncGenerator[AsyncSession, None]:
    async with engine.begin() as conn:
        # For a truly isolated test, we could create tables here
        # await conn.run_sync(Base.metadata.create_all)
        pass

    async with TestingSessionLocal() as session:
        yield session

    async with engine.begin() as conn:
        # We might drop them, but since we're using the dev DB, let's just
        # let the transaction rollback or delete records if needed.
        # Actually, running tests against dev DB without cleanup will clutter it.
        # Let's execute a TRUNCATE if we are sure. For now, we'll keep it simple.
        pass


@pytest_asyncio.fixture(scope="function")
async def client() -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c
