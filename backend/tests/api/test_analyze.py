import pytest
from httpx import AsyncClient

from app.main import app

# A mock for the limiter to prevent rate limits from failing tests randomly.


@pytest.fixture
async def async_client():
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.mark.asyncio
async def test_analyze_valid(async_client: AsyncClient):
    payload = {
        "text": "This is a valid long enough string for testing.",
        "options": {"include_xai": True, "include_intent": True},
    }
    response = await async_client.post("/api/v1/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "risk_score" in data
    assert "label" in data
    assert "confidence" in data


@pytest.mark.asyncio
async def test_analyze_too_short(async_client: AsyncClient):
    payload = {"text": "Too short", "options": {}}
    response = await async_client.post("/api/v1/analyze", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["code"] == "VALIDATION_ERROR"


@pytest.mark.asyncio
async def test_analyze_sanitization(async_client: AsyncClient):
    # This just ensures we get a valid response for a sanitized string
    payload = {
        "text": "<script>alert('xss')</script> This is a valid string.",
        "options": {},
    }
    response = await async_client.post("/api/v1/analyze", json=payload)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_batch_analyze_valid(async_client: AsyncClient):
    payload = {
        "texts": [
            "This is the first valid text string for testing.",
            "This is the second valid text string for testing.",
        ],
        "options": {},
    }
    response = await async_client.post("/api/v1/batch-analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 2
    assert data[0]["success"] is True
    assert "risk_score" in data[0]["result"]


@pytest.mark.asyncio
async def test_batch_analyze_too_many(async_client: AsyncClient):
    # Try to send 51 items
    texts = [f"This is a valid text string number {i}." for i in range(51)]
    payload = {"texts": texts, "options": {}}
    response = await async_client.post("/api/v1/batch-analyze", json=payload)
    assert response.status_code == 422
    data = response.json()
    assert data["code"] == "VALIDATION_ERROR"
