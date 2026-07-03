import pytest
from httpx import AsyncClient, ASGITransport
from src.app import app


class TestRules:
    async def test_create_rule(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.post("/api/v1/config/rules", json={
                "id": "rule.test_001",
                "sql": "SELECT * FROM test",
                "description": "测试规则",
                "tables": ["test.table"],
                "fields": ["id"],
                "status": "draft",
            })
            assert response.status_code == 200
            data = response.json()
            assert data["data"]["id"] == "rule.test_001"

    async def test_list_rules(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/config/rules")
            assert response.status_code == 200
            data = response.json()
            assert "items" in data["data"]

    async def test_get_rule_not_found(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/config/rules/nonexistent")
            assert response.status_code == 404

    async def test_update_rule(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 先创建
            await client.post("/api/v1/config/rules", json={
                "id": "rule.test_update",
                "sql": "SELECT 1",
                "description": "更新前",
                "tables": ["t"],
                "fields": ["f"],
                "status": "draft",
            })
            # 再更新
            response = await client.put("/api/v1/config/rules/rule.test_update", json={
                "description": "更新后",
            })
            assert response.status_code == 200
            assert response.json()["data"]["description"] == "更新后"

    async def test_delete_rule(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 先创建
            await client.post("/api/v1/config/rules", json={
                "id": "rule.test_delete",
                "sql": "SELECT 1",
                "description": "删除测试",
                "tables": ["t"],
                "fields": ["f"],
                "status": "draft",
            })
            # 删除
            response = await client.delete("/api/v1/config/rules/rule.test_delete")
            assert response.status_code == 200
            # 确认删除
            response2 = await client.get("/api/v1/config/rules/rule.test_delete")
            assert response2.status_code == 404