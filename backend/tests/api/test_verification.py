import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_verify_claim(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/verify",
        json={
            "claim": "This is a sufficiently long claim that "
                     "will pass validation, proving something."
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "PENDING" or data["status"] == "PROCESSING"


@pytest.mark.asyncio
async def test_counter_narrative(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/counter-narrative",
        json={
            "flagged_text": "This is a sufficiently long text for "
                            "counter narrative testing.",
            "tone": "formal",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "PENDING" or data["status"] == "PROCESSING"
