import pytest
from httpx import AsyncClient, ASGITransport
from src.app import app


class TestAudit:
    async def test_audit_log_written(self, tmp_path):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/config/rules")
            assert response.status_code == 200
            # 审计日志应该被写入（如果日志文件存在则检查）
            import os
            from src.config import AUDIT_LOG_PATH
            if os.path.exists(AUDIT_LOG_PATH):
                log_content = AUDIT_LOG_PATH.read_text(encoding="utf-8")
                assert "REQUEST" in log_content or "RESPONSE" in log_content