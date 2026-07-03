import pytest
from httpx import AsyncClient, ASGITransport
from src.app import app


class TestHealth:
    async def test_health_check(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/config/health")
            assert response.status_code == 200
            data = response.json()
            assert data["data"]["status"] == "healthy"
            assert "metrics" in data["data"]