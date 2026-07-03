from pathlib import Path
from typing import Dict, List
from src.config import STAGING_DIR
from src.utils.filelock import staging_lock
from src.services.config_service import ConfigService
from src.services.sqlite_service import SQLiteService


class SyncService:
    def __init__(self):
        self.staging_dir = STAGING_DIR
        self.config_service = ConfigService()
        self.sqlite_service = SQLiteService()

    def preview_sync(self, entity_ids: List[str], include_draft: bool = True) -> Dict:
        """预览同步影响"""
        with staging_lock():
            affected = []
            for eid in entity_ids:
                for etype in ["rule", "ontology", "table", "metric"]:
                    data = self.config_service.load(etype, eid)
                    if data:
                        affected.append({"type": etype, "id": eid})
                        break

            return {
                "diff_report": {
                    "added": [],
                    "modified": affected,
                    "deleted": [],
                },
                "affected_entities": affected,
            }

    def dry_run(self, include_draft: bool = True) -> Dict:
        """模拟运行同步"""
        with staging_lock():
            all_entities = []
            for etype in ["rule", "ontology", "table", "metric"]:
                entities = self.config_service.list_all(etype)
                all_entities.extend([{"type": etype, "id": e.get("id") or e.get("name")} for e in entities])

            return {
                "simulation_result": {
                    "success": True,
                    "affected_files": len(all_entities),
                    "affected_entities": all_entities,
                }
            }

    async def sync_to_sqlite(self, entity_type: str, entity_id: str):
        """将单个实体同步到 SQLite 缓存"""
        data = self.config_service.load(entity_type, entity_id)
        if data:
            table_map = {
                "rule": "rules",
                "ontology": "ontologies",
                "table": "tables",
                "metric": "metrics",
            }
            table = table_map.get(entity_type, entity_type + "s")
            await self.sqlite_service.upsert(table, entity_id, data)