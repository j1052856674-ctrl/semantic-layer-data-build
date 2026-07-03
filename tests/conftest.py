import pytest
from httpx import AsyncClient, ASGITransport
from src.app import app
from src.services.config_service import ConfigService
from src.routers.rules import get_config_service

# Enable asyncio auto mode so async test functions are auto-detected
pytest_plugins = ("pytest_asyncio",)


@pytest.fixture
async def client():
    """提供 ASGI 传输层的异步 HTTP 客户端，用于集成测试。"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture(autouse=True)
def isolate_filesystem(tmp_path):
    """所有测试使用临时文件系统，避免跨运行污染 (fix C1)。"""
    service = ConfigService(
        rules_dir=tmp_path / "rules",
        ontologies_dir=tmp_path / "ontologies",
        tables_dir=tmp_path / "tables",
        metrics_dir=tmp_path / "metrics",
    )
    app.dependency_overrides[get_config_service] = lambda: service
    yield
    app.dependency_overrides.clear()