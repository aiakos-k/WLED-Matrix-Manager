"""Shared pytest fixtures for backend tests."""

import sys  # noqa: E402 – needed before path manipulation
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Add backend directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

# noqa: E402 – imports after sys.path manipulation
from app.database import Base, get_session  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture(scope="function")
async def test_db_engine():
    """Create an in-memory SQLite database engine for testing."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture(scope="function")
async def test_db(test_db_engine):
    """Create an in-memory SQLite database for testing."""
    async_session = sessionmaker(test_db_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_session():
        async with async_session() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session

    yield async_session

    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def client(test_db):
    """Get a FastAPI TestClient with test database."""
    return TestClient(app)
