import pytest
from httpx import AsyncClient, ASGITransport
from src.app import app
from src.services.config_service import ConfigService
from src.routers.rules import get_config_service


@pytest.fixture(autouse=True)
def isolate_filesystem(tmp_path):
    """所有测试使用临时文件系统，避免跨运行污染 (fix C1)"""
    service = ConfigService(
        rules_dir=tmp_path / "rules",
        ontologies_dir=tmp_path / "ontologies",
        tables_dir=tmp_path / "tables",
        metrics_dir=tmp_path / "metrics",
    )
    app.dependency_overrides[get_config_service] = lambda: service
    yield
    app.dependency_overrides.clear()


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
        """fix C2: 先创建规则，再验证列表内容非空且正确"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # 先创建一条规则
            await client.post("/api/v1/config/rules", json={
                "id": "rule.test_list",
                "sql": "SELECT * FROM test",
                "description": "列表测试",
                "tables": ["test.table"],
                "fields": ["id"],
                "status": "draft",
            })
            response = await client.get("/api/v1/config/rules")
            assert response.status_code == 200
            data = response.json()
            assert "items" in data["data"]
            assert len(data["data"]["items"]) > 0
            assert data["data"]["items"][0]["id"] == "rule.test_list"
            assert data["data"]["total"] == 1

    async def test_get_rule_not_found(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/config/rules/nonexistent")
            assert response.status_code == 404

    async def test_update_rule(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post("/api/v1/config/rules", json={
                "id": "rule.test_update",
                "sql": "SELECT 1",
                "description": "更新前",
                "tables": ["t"],
                "fields": ["f"],
                "status": "draft",
            })
            response = await client.put("/api/v1/config/rules/rule.test_update", json={
                "description": "更新后",
            })
            assert response.status_code == 200
            assert response.json()["data"]["description"] == "更新后"

    async def test_delete_rule(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post("/api/v1/config/rules", json={
                "id": "rule.test_delete",
                "sql": "SELECT 1",
                "description": "删除测试",
                "tables": ["t"],
                "fields": ["f"],
                "status": "draft",
            })
            response = await client.delete("/api/v1/config/rules/rule.test_delete")
            assert response.status_code == 200
            response2 = await client.get("/api/v1/config/rules/rule.test_delete")
            assert response2.status_code == 404

    # --- I1: 错误路径测试 ---

    async def test_create_duplicate_rule(self):
        """创建重复规则应返回 422"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post("/api/v1/config/rules", json={
                "id": "rule.test_dup",
                "sql": "SELECT 1",
                "description": "重复测试",
                "tables": ["t"],
                "fields": ["f"],
                "status": "draft",
            })
            response = await client.post("/api/v1/config/rules", json={
                "id": "rule.test_dup",
                "sql": "SELECT 1",
                "description": "重复测试",
                "tables": ["t"],
                "fields": ["f"],
                "status": "draft",
            })
            assert response.status_code == 422

    async def test_update_non_draft_rule(self):
        """更新非 draft 状态规则应返回 422"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post("/api/v1/config/rules", json={
                "id": "rule.test_approved",
                "sql": "SELECT 1",
                "description": "已审批",
                "tables": ["t"],
                "fields": ["f"],
                "status": "approved",
            })
            response = await client.put("/api/v1/config/rules/rule.test_approved", json={
                "description": "尝试更新",
            })
            assert response.status_code == 422

    async def test_update_nonexistent_rule(self):
        """更新不存在的规则应返回 404"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.put("/api/v1/config/rules/nonexistent", json={
                "description": "不存在",
            })
            assert response.status_code == 404

    async def test_delete_nonexistent_rule(self):
        """删除不存在的规则应返回 404"""
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.delete("/api/v1/config/rules/nonexistent")
            assert response.status_code == 404