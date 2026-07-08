"""
Tests for GitService and ConfigService (Task 3).
"""
import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime


# --- GitService Tests ---

class TestGitService:
    """Tests for GitService: init, commit, hash, log."""

    @pytest.fixture
    def git_repo_path(self):
        """Create a temporary directory for Git repo."""
        tmp = tempfile.mkdtemp(prefix="test_git_")
        yield Path(tmp)
        shutil.rmtree(tmp, ignore_errors=True)

    def test_init_creates_git_repo(self, git_repo_path):
        from src.services.git_service import GitService
        svc = GitService(git_repo_path)
        assert (git_repo_path / ".git").exists()
        assert (git_repo_path / ".git").is_dir()

    def test_init_idempotent(self, git_repo_path):
        from src.services.git_service import GitService
        svc1 = GitService(git_repo_path)
        svc2 = GitService(git_repo_path)
        assert (git_repo_path / ".git").exists()

    def test_add_and_commit(self, git_repo_path):
        from src.services.git_service import GitService
        svc = GitService(git_repo_path)

        # Create a file and commit
        (git_repo_path / "test.txt").write_text("hello", encoding="utf-8")
        svc.add_and_commit("initial commit", author_name="Test", author_email="test@test.com")

        # Verify commit exists
        commit_hash = svc.get_commit_hash()
        assert len(commit_hash) == 40

    def test_add_and_commit_no_changes(self, git_repo_path):
        from src.services.git_service import GitService
        svc = GitService(git_repo_path)

        # First commit
        (git_repo_path / "test.txt").write_text("hello", encoding="utf-8")
        svc.add_and_commit("initial")

        first_hash = svc.get_commit_hash()

        # Second commit with no changes should not fail
        svc.add_and_commit("no changes")
        assert svc.get_commit_hash() == first_hash

    def test_get_commit_hash_returns_40_char(self, git_repo_path):
        from src.services.git_service import GitService
        svc = GitService(git_repo_path)
        (git_repo_path / "f.txt").write_text("data", encoding="utf-8")
        svc.add_and_commit("test")
        h = svc.get_commit_hash()
        assert isinstance(h, str)
        assert len(h) == 40

    def test_get_commit_log(self, git_repo_path):
        from src.services.git_service import GitService
        svc = GitService(git_repo_path)

        (git_repo_path / "a.txt").write_text("a", encoding="utf-8")
        svc.add_and_commit("first", author_name="A", author_email="a@x.com")

        (git_repo_path / "b.txt").write_text("b", encoding="utf-8")
        svc.add_and_commit("second", author_name="B", author_email="b@x.com")

        log = svc.get_commit_log(max_count=5)
        assert len(log) == 2
        assert log[0]["message"] == "second"
        assert log[1]["message"] == "first"
        assert log[0]["author"] == "B"
        assert log[1]["author"] == "A"

    def test_add_and_commit_file_single(self, git_repo_path):
        from src.services.git_service import GitService
        svc = GitService(git_repo_path)

        f1 = git_repo_path / "file1.yml"
        f2 = git_repo_path / "file2.yml"
        f1.write_text("data1", encoding="utf-8")
        f2.write_text("data2", encoding="utf-8")

        # Only commit file1
        svc.add_and_commit_file(f1, "add file1")

        log = svc.get_commit_log()
        assert len(log) == 1

    def test_multiple_commits_increment(self, git_repo_path):
        from src.services.git_service import GitService
        svc = GitService(git_repo_path)

        for i in range(3):
            (git_repo_path / f"file_{i}.txt").write_text(f"content_{i}", encoding="utf-8")
            svc.add_and_commit(f"commit {i}")

        log = svc.get_commit_log(max_count=10)
        assert len(log) == 3


# --- ConfigService Tests ---

class TestConfigService:
    """Tests for ConfigService: save, load, list_all, delete, exists."""

    @pytest.fixture
    def config_service(self, tmp_path):
        """Create ConfigService with temp directories."""
        from src.services.config_service import ConfigService
        return ConfigService(
            rules_dir=tmp_path / "rules",
            ontologies_dir=tmp_path / "ontologies",
            tables_dir=tmp_path / "tables",
            metrics_dir=tmp_path / "metrics",
        )

    def test_save_and_load(self, config_service):
        data = {
            "id": "rule.test_save",
            "sql": "SELECT 1",
            "description": "测试规则",
            "tables": ["t"],
            "fields": ["f"],
            "status": "draft",
        }
        config_service.save("rule", "rule.test_save", data)
        loaded = config_service.load("rule", "rule.test_save")
        assert loaded is not None
        assert loaded["id"] == "rule.test_save"
        assert loaded["sql"] == "SELECT 1"
        assert loaded["tables"] == ["t"]

    def test_load_nonexistent(self, config_service):
        result = config_service.load("rule", "nonexistent")
        assert result is None

    def test_list_all(self, config_service):
        for i in range(3):
            config_service.save("rule", f"rule.test_{i}", {
                "id": f"rule.test_{i}",
                "sql": f"SELECT {i}",
                "description": f"规则 {i}",
                "tables": ["t"],
                "fields": ["f"],
                "status": "draft",
            })
        results = config_service.list_all("rule")
        assert len(results) == 3
        ids = {r["id"] for r in results}
        assert ids == {"rule.test_0", "rule.test_1", "rule.test_2"}

    def test_list_all_empty(self, config_service):
        results = config_service.list_all("metric")
        assert results == []

    def test_delete(self, config_service):
        config_service.save("rule", "rule.to_delete", {
            "id": "rule.to_delete",
            "sql": "SELECT 1",
            "description": "待删除",
            "tables": ["t"],
            "fields": ["f"],
            "status": "draft",
        })
        assert config_service.exists("rule", "rule.to_delete")
        config_service.delete("rule", "rule.to_delete")
        assert not config_service.exists("rule", "rule.to_delete")

    def test_delete_nonexistent(self, config_service):
        # Should not raise
        config_service.delete("rule", "nonexistent")

    def test_exists(self, config_service):
        assert not config_service.exists("rule", "rule.new")
        config_service.save("rule", "rule.new", {
            "id": "rule.new",
            "sql": "SELECT 1",
            "description": "新规则",
            "tables": ["t"],
            "fields": ["f"],
            "status": "draft",
        })
        assert config_service.exists("rule", "rule.new")

    def test_save_overwrites(self, config_service):
        config_service.save("rule", "rule.overwrite", {
            "id": "rule.overwrite",
            "sql": "SELECT 1",
            "description": "原始",
            "tables": ["t"],
            "fields": ["f"],
            "status": "draft",
        })
        config_service.save("rule", "rule.overwrite", {
            "id": "rule.overwrite",
            "sql": "SELECT 2",
            "description": "更新",
            "tables": ["t2"],
            "fields": ["f2"],
            "status": "approved",
        })
        loaded = config_service.load("rule", "rule.overwrite")
        assert loaded["sql"] == "SELECT 2"
        assert loaded["description"] == "更新"
        assert loaded["status"] == "approved"

    def test_list_all_sorted(self, config_service):
        config_service.save("rule", "rule.c", {"id": "rule.c", "sql": "SELECT 1", "description": "c", "tables": ["t"], "fields": ["f"], "status": "draft"})
        config_service.save("rule", "rule.a", {"id": "rule.a", "sql": "SELECT 1", "description": "a", "tables": ["t"], "fields": ["f"], "status": "draft"})
        config_service.save("rule", "rule.b", {"id": "rule.b", "sql": "SELECT 1", "description": "b", "tables": ["t"], "fields": ["f"], "status": "draft"})
        results = config_service.list_all("rule")
        # sorted by filename (glob sorted)
        ids = [r["id"] for r in results]
        assert ids == ["rule.a", "rule.b", "rule.c"]

    def test_all_entity_types(self, config_service):
        """Test save/load for all 4 entity types."""
        config_service.save("rule", "rule.test", {
            "id": "rule.test", "sql": "SELECT 1", "description": "r",
            "tables": ["t"], "fields": ["f"], "status": "draft",
        })
        config_service.save("ontology", "ont.entity.test", {
            "id": "ont.entity.test", "name": "test", "tables": ["t"],
            "metrics": ["m"], "fields": [],
            "created_at": "2024-01-01T00:00:00", "updated_at": "2024-01-01T00:00:00",
        })
        config_service.save("table", "schema.table_test", {
            "name": "schema.table_test", "ontology": "ont.entity.test",
            "fields": [], "grain": "one row",
            "created_at": "2024-01-01T00:00:00", "updated_at": "2024-01-01T00:00:00",
        })
        config_service.save("metric", "metric.test", {
            "id": "metric.test", "name": "测试指标", "description": "m",
            "ontology_id": "ont.entity.test", "rule_ids": ["rule.test"],
            "created_at": "2024-01-01T00:00:00", "updated_at": "2024-01-01T00:00:00",
        })

        assert config_service.load("rule", "rule.test") is not None
        assert config_service.load("ontology", "ont.entity.test") is not None
        assert config_service.load("table", "schema.table_test") is not None
        assert config_service.load("metric", "metric.test") is not None

    def test_save_with_unicode(self, config_service):
        data = {
            "id": "rule.unicode",
            "sql": "SELECT * FROM 订单表 WHERE 状态 = '成功'",
            "description": "中文描述：订单规则",
            "tables": ["订单表"],
            "fields": ["订单ID", "金额"],
            "status": "draft",
        }
        config_service.save("rule", "rule.unicode", data)
        loaded = config_service.load("rule", "rule.unicode")
        assert loaded["sql"] == data["sql"]
        assert loaded["description"] == data["description"]


# --- Integration Tests ---

class TestGitConfigIntegration:
    """Integration tests: ConfigService + GitService working together."""

    @pytest.fixture
    def integration_env(self, tmp_path):
        """Set up ConfigService and GitService sharing the same temp directory."""
        from src.services.config_service import ConfigService
        from src.services.git_service import GitService

        # ConfigService writes to tmp_path subdirs, GitService manages tmp_path
        cs = ConfigService(
            rules_dir=tmp_path / "rules",
            ontologies_dir=tmp_path / "ontologies",
            tables_dir=tmp_path / "tables",
            metrics_dir=tmp_path / "metrics",
        )
        gs = GitService(tmp_path)
        return {"config": cs, "git": gs, "tmp": tmp_path}

    def test_save_then_commit(self, integration_env):
        cs = integration_env["config"]
        gs = integration_env["git"]

        cs.save("rule", "rule.integration", {
            "id": "rule.integration",
            "sql": "SELECT 1",
            "description": "集成测试规则",
            "tables": ["t"],
            "fields": ["f"],
            "status": "draft",
        })

        # Commit should work
        gs.add_and_commit("add integration rule", author_name="Bot", author_email="bot@test.com")
        commit_hash = gs.get_commit_hash()
        assert len(commit_hash) == 40

    def test_multiple_saves_single_commit(self, integration_env):
        cs = integration_env["config"]
        gs = integration_env["git"]

        for i in range(5):
            cs.save("rule", f"rule.batch_{i}", {
                "id": f"rule.batch_{i}",
                "sql": f"SELECT {i}",
                "description": f"批量规则 {i}",
                "tables": ["t"],
                "fields": ["f"],
                "status": "draft",
            })

        gs.add_and_commit("batch add 5 rules")
        log = gs.get_commit_log()
        assert len(log) == 1

    def test_save_delete_commit_cycle(self, integration_env):
        cs = integration_env["config"]
        gs = integration_env["git"]

        # Create
        cs.save("rule", "rule.cycle", {
            "id": "rule.cycle",
            "sql": "SELECT 1",
            "description": "生命周期测试",
            "tables": ["t"],
            "fields": ["f"],
            "status": "draft",
        })
        gs.add_and_commit("create rule")

        # Update
        cs.save("rule", "rule.cycle", {
            "id": "rule.cycle",
            "sql": "SELECT 2",
            "description": "更新后的规则",
            "tables": ["t2"],
            "fields": ["f2"],
            "status": "approved",
        })
        gs.add_and_commit("update rule")

        # Delete
        cs.delete("rule", "rule.cycle")
        gs.add_and_commit("delete rule")

        log = gs.get_commit_log()
        assert len(log) == 3
        assert log[0]["message"] == "delete rule"
        assert log[1]["message"] == "update rule"
        assert log[2]["message"] == "create rule"