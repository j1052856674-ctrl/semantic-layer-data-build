from pathlib import Path
from typing import Dict, List
from src.config import STAGING_DIR
from src.utils.filelock import staging_lock


class SyncService:
    def __init__(self):
        self.staging_dir = STAGING_DIR

    def preview_sync(self, entity_ids: List[str], include_draft: bool = True) -> Dict:
        """预览同步影响"""
        with staging_lock():
            return {
                "diff_report": {
                    "added": [],
                    "modified": [],
                    "deleted": [],
                },
                "affected_entities": [
                    {"type": "rule", "id": eid} for eid in entity_ids
                ],
            }

    def dry_run(self, include_draft: bool = True) -> Dict:
        """模拟运行同步"""
        with staging_lock():
            return {
                "simulation_result": {
                    "success": True,
                    "affected_files": 0,
                    "affected_entities": [],
                }
            }