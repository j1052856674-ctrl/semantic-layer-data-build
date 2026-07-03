"""
Tests for SQLiteService (Task 4).
"""
import pytest
import json
from pathlib import Path


class TestSQLiteServiceInitTables:
    """Tests for SQLiteService.init_tables()."""

    async def test_init_tables_creates_all_tables(self, tmp_path):
        """init_tables should create rules, ontologies, tables, metrics tables."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_create.db"
        svc = SQLiteService(db_path=db_path)

        # Before init, no tables exist
        import aiosqlite
        db_path.parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(str(db_path)) as db:
            async with db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ) as cursor:
                rows = await cursor.fetchall()
            assert len([r for r in rows if r[0] != "sqlite_sequence"]) == 0

        await svc.init_tables()

        # After init, 4 tables should exist
        async with aiosqlite.connect(str(db_path)) as db:
            async with db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
            ) as cursor:
                rows = await cursor.fetchall()
        table_names = {r[0] for r in rows}
        assert table_names == {"rules", "ontologies", "tables", "metrics"}

    async def test_init_tables_idempotent(self, tmp_path):
        """Calling init_tables twice should not raise errors."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_idem.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()
        await svc.init_tables()  # should not raise


class TestSQLiteServiceUpsert:
    """Tests for SQLiteService.upsert()."""

    async def test_upsert_insert_new(self, tmp_path):
        """upsert should insert a new record."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_upsert.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        data = {"id": "rule.test_001", "sql": "SELECT 1", "description": "测试"}
        await svc.upsert("rules", "rule.test_001", data)

        result = await svc.get("rules", "rule.test_001")
        assert result is not None
        assert result["id"] == "rule.test_001"
        assert result["sql"] == "SELECT 1"

    async def test_upsert_update_existing(self, tmp_path):
        """upsert should update an existing record (ON CONFLICT)."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_upsert_update.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        data_v1 = {"id": "rule.v1", "sql": "SELECT 1", "version": "v1"}
        await svc.upsert("rules", "rule.v1", data_v1)

        data_v2 = {"id": "rule.v1", "sql": "SELECT 2", "version": "v2"}
        await svc.upsert("rules", "rule.v1", data_v2)

        result = await svc.get("rules", "rule.v1")
        assert result["sql"] == "SELECT 2"
        assert result["version"] == "v2"

    async def test_upsert_with_unicode(self, tmp_path):
        """upsert should handle Unicode characters correctly."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_unicode.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        data = {
            "id": "rule.unicode",
            "sql": "SELECT * FROM 订单表 WHERE 状态 = '成功'",
            "description": "中文描述：订单规则",
        }
        await svc.upsert("rules", "rule.unicode", data)

        result = await svc.get("rules", "rule.unicode")
        assert result["sql"] == data["sql"]
        assert result["description"] == data["description"]

    async def test_upsert_to_all_tables(self, tmp_path):
        """upsert should work for all 4 entity types."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_all_tables.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        await svc.upsert("rules", "r1", {"id": "r1", "sql": "SELECT 1"})
        await svc.upsert("ontologies", "o1", {"id": "o1", "name": "订单"})
        await svc.upsert("tables", "t1", {"id": "t1", "name": "orders"})
        await svc.upsert("metrics", "m1", {"id": "m1", "name": "订单量"})

        assert (await svc.get("rules", "r1")) is not None
        assert (await svc.get("ontologies", "o1")) is not None
        assert (await svc.get("tables", "t1")) is not None
        assert (await svc.get("metrics", "m1")) is not None


class TestSQLiteServiceGet:
    """Tests for SQLiteService.get()."""

    async def test_get_existing(self, tmp_path):
        """get should return the deserialized dict for an existing key."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_get.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        data = {"id": "rule.r1", "sql": "SELECT 1", "tables": ["t1", "t2"]}
        await svc.upsert("rules", "rule.r1", data)

        result = await svc.get("rules", "rule.r1")
        assert result == data

    async def test_get_nonexistent(self, tmp_path):
        """get should return None for a non-existent key."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_get_none.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        result = await svc.get("rules", "nonexistent")
        assert result is None

    async def test_get_from_empty_table(self, tmp_path):
        """get should return None from a table with no data."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_get_empty.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        result = await svc.get("ontologies", "anything")
        assert result is None


class TestSQLiteServiceListAll:
    """Tests for SQLiteService.list_all()."""

    async def test_list_all_with_data(self, tmp_path):
        """list_all should return all records from a table."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_list_all.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        for i in range(5):
            await svc.upsert("rules", f"rule.r{i}", {
                "id": f"rule.r{i}",
                "sql": f"SELECT {i}",
            })

        results = await svc.list_all("rules")
        assert len(results) == 5
        ids = {r["id"] for r in results}
        assert ids == {f"rule.r{i}" for i in range(5)}

    async def test_list_all_empty(self, tmp_path):
        """list_all should return empty list for an empty table."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_list_empty.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        results = await svc.list_all("metrics")
        assert results == []

    async def test_list_all_multiple_types(self, tmp_path):
        """list_all should return correct data per table type."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_list_multi.db"
        svc = SQLiteService(db_path=db_path)
        await svc.init_tables()

        await svc.upsert("rules", "r1", {"id": "r1"})
        await svc.upsert("rules", "r2", {"id": "r2"})
        await svc.upsert("ontologies", "o1", {"id": "o1"})

        assert len(await svc.list_all("rules")) == 2
        assert len(await svc.list_all("ontologies")) == 1
        assert len(await svc.list_all("tables")) == 0
        assert len(await svc.list_all("metrics")) == 0


class TestSQLiteServicePersistence:
    """Tests for SQLiteService persistence across connections."""

    async def test_data_persists_across_connections(self, tmp_path):
        """Data written to a file-backed DB should survive reconnection."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_cache.db"

        # Write via first instance
        svc1 = SQLiteService(db_path=db_path)
        await svc1.init_tables()
        await svc1.upsert("rules", "rule.persist", {
            "id": "rule.persist",
            "sql": "SELECT 42",
        })

        # Read via second instance (new connection)
        svc2 = SQLiteService(db_path=db_path)
        result = await svc2.get("rules", "rule.persist")
        assert result is not None
        assert result["id"] == "rule.persist"
        assert result["sql"] == "SELECT 42"

    async def test_init_tables_idempotent_across_instances(self, tmp_path):
        """init_tables across multiple instances should be idempotent."""
        from src.services.sqlite_service import SQLiteService

        db_path = tmp_path / "test_idem_across.db"

        svc1 = SQLiteService(db_path=db_path)
        await svc1.init_tables()

        svc2 = SQLiteService(db_path=db_path)
        await svc2.init_tables()  # should not raise

        # Verify tables still work
        await svc2.upsert("rules", "r1", {"id": "r1", "sql": "SELECT 1"})
        assert (await svc2.get("rules", "r1")) is not None