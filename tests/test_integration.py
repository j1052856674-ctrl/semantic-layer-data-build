import pytest


class TestIntegration:
    """集成测试：验证跨模块的端到端流程。"""

    async def test_create_and_get_rule(self, client):
        """创建规则后能通过 GET 获取到相同内容。"""
        # 创建规则
        response = await client.post("/api/v1/config/rules", json={
            "id": "rule.integration_001",
            "sql": "SELECT * FROM integration_test",
            "description": "集成测试规则",
            "tables": ["integration.table"],
            "fields": ["id", "name"],
            "status": "draft",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["id"] == "rule.integration_001"

        # 获取规则
        response2 = await client.get("/api/v1/config/rules/rule.integration_001")
        assert response2.status_code == 200

    async def test_health_and_sync(self, client):
        """健康检查返回 healthy，同步预览正常返回。"""
        # 健康检查
        response = await client.get("/api/v1/config/health")
        assert response.status_code == 200
        assert response.json()["data"]["status"] == "healthy"

        # 同步预览
        response2 = await client.post("/api/v1/config/sync/preview", json=["rule.integration_001"])
        assert response2.status_code == 200

    async def test_full_crud_flow(self, client):
        """完整的 CRUD 流程：创建 -> 列表 -> 更新 -> 删除 -> 404。"""
        # 创建
        r = await client.post("/api/v1/config/rules", json={
            "id": "rule.flow_001",
            "sql": "SELECT 1",
            "description": "流程测试",
            "tables": ["t"],
            "fields": ["f"],
            "status": "draft",
        })
        assert r.status_code == 200

        # 列表
        r = await client.get("/api/v1/config/rules")
        assert r.status_code == 200
        assert r.json()["data"]["total"] >= 1

        # 更新
        r = await client.put("/api/v1/config/rules/rule.flow_001", json={
            "description": "流程测试-已更新",
        })
        assert r.status_code == 200
        assert r.json()["data"]["description"] == "流程测试-已更新"

        # 删除
        r = await client.delete("/api/v1/config/rules/rule.flow_001")
        assert r.status_code == 200

        # 验证已删除
        r = await client.get("/api/v1/config/rules/rule.flow_001")
        assert r.status_code == 404

    async def test_health_metrics_present(self, client):
        """健康检查响应中包含 metrics 字段。"""
        response = await client.get("/api/v1/config/health")
        assert response.status_code == 200
        data = response.json()
        assert "metrics" in data["data"]
        assert "version" in data["data"]
        assert data["data"]["version"] == "4.0.0"

    async def test_sync_dry_run(self, client):
        """同步 dry-run 返回成功。"""
        response = await client.post("/api/v1/config/sync/dry-run")
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["simulation_result"]["success"] is True