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


def create_scene_meta(
    scene_id: int = 1,
    name: str = "Test Scene",
    entity_id: str = "switch.test_scene",
    frame_count: int = 10,
    matrix_width: int = 16,
    matrix_height: int = 16,
    loop_mode: str = "once",
    device_count: int = 1,
) -> dict:
    """Helper to create properly formatted scene metadata."""
    return {
        "name": name,
        "entity_id": entity_id,
        "frame_count": frame_count,
        "matrix_width": matrix_width,
        "matrix_height": matrix_height,
        "loop_mode": loop_mode,
        "device_count": device_count,
    }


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
