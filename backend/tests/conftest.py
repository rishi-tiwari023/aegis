import asyncio
from typing import AsyncGenerator

import mongomock_motor
import pytest
from httpx import ASGITransport, AsyncClient

from app.db.mongodb import db
from app.main import app


@pytest.fixture(scope="session")
def event_loop():
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session", autouse=True)
async def mock_mongo():
    db.client = mongomock_motor.AsyncMongoMockClient()
    yield
    db.client.close()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
