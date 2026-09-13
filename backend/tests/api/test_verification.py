import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_verify_claim(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/verify",
        json={
            "claim": "This is a sufficiently long claim that "
<<<<<<< HEAD
                     "will pass validation, proving something."
=======
            "will pass validation, proving something."
>>>>>>> d8e1a814e4f2340bf94ffe6b9bd68c8ecbc01f3e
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
<<<<<<< HEAD
                            "counter narrative testing.",
=======
            "counter narrative testing.",
>>>>>>> d8e1a814e4f2340bf94ffe6b9bd68c8ecbc01f3e
            "tone": "formal",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "PENDING" or data["status"] == "PROCESSING"
