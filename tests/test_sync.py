import pytest
from httpx import AsyncClient, ASGITransport
from src.app import app


class TestSync:
    async def test_preview_sync(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post("/api/v1/config/sync/preview", json=["rule.test_001"])
            assert response.status_code == 200
            data = response.json()
            assert "diff_report" in data["data"]

    async def test_dry_run_sync(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post("/api/v1/config/sync/dry-run")
            assert response.status_code == 200
            data = response.json()
            assert data["data"]["simulation_result"]["success"] is True