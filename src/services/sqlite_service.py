import aiosqlite
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from src.config import SQLITE_PATH


class SQLiteService:
    """SQLite 缓存服务，为 rule/ontology/table/metric 提供高速缓存层。"""

    # 各缓存表的主键列名（tables 表使用 name 而非 id）
    _PK_COLUMN = {
        "rules": "id",
        "ontologies": "id",
        "tables": "name",
        "metrics": "id",
    }

    # 有效的表名白名单
    _VALID_TABLES = {"rules", "ontologies", "tables", "metrics"}

    def __init__(self, db_path: Path = SQLITE_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _pk_column(self, table: str) -> str:
        return self._PK_COLUMN.get(table, "id")

    def _validate_table(self, table: str) -> str:
        """验证表名，防止 SQL 注入"""
        if table not in self._VALID_TABLES:
            raise ValueError(f"Invalid table name: {table}")
        return table

    def _get_db(self):
        return aiosqlite.connect(str(self.db_path))

    async def init_tables(self):
        """初始化缓存表结构。"""
        async with self._get_db() as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS rules (
                    id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    version TEXT,
                    updated_at TEXT
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS ontologies (
                    id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    updated_at TEXT
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS tables (
                    name TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    updated_at TEXT
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    updated_at TEXT
                )
            """)
            await db.commit()

    async def upsert(self, table: str, key: str, data: dict):
        """插入或更新一条缓存记录。"""
        table = self._validate_table(table)
        col = self._pk_column(table)
        async with self._get_db() as db:
            # 使用参数化查询，表名通过白名单验证
            await db.execute(f"""
                INSERT INTO {table} ({col}, data, updated_at)
                VALUES (?, ?, datetime('now'))
                ON CONFLICT({col}) DO UPDATE SET
                    data = excluded.data,
                    updated_at = excluded.updated_at
            """, (key, json.dumps(data, ensure_ascii=False)))
            await db.commit()

    async def get(self, table: str, key: str) -> Optional[dict]:
        """按主键获取一条缓存记录。"""
        table = self._validate_table(table)
        col = self._pk_column(table)
        async with self._get_db() as db:
            async with db.execute(f"SELECT data FROM {table} WHERE {col} = ?", (key,)) as cursor:
                row = await cursor.fetchone()
                if row:
                    return json.loads(row[0])
                return None

    async def list_all(self, table: str) -> List[dict]:
        """获取某表全部缓存记录。"""
        table = self._validate_table(table)
        async with self._get_db() as db:
            async with db.execute(f"SELECT data FROM {table}") as cursor:
                rows = await cursor.fetchall()
                return [json.loads(row[0]) for row in rows]