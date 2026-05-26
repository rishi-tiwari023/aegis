import pytest
from httpx import AsyncClient
from app.core.config import settings

@pytest.mark.asyncio
async def test_health_endpoint(client: AsyncClient):
    response = await client.get(f"{settings.API_V1_STR}/health/")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "ok"
    assert "database" in data
    assert "uptime_seconds" in data
