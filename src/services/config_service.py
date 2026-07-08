import yaml
from pathlib import Path
from typing import Optional, List
from src.config import RULES_DIR, ONTOLOGIES_DIR, TABLES_DIR, METRICS_DIR
from src.models.ontology import Relationship


class ConfigService:
    """YAML 持久化服务，管理 rule/ontology/table/metric 实体的 CRUD。"""

    def __init__(
        self,
        rules_dir: Path = None,
        ontologies_dir: Path = None,
        tables_dir: Path = None,
        metrics_dir: Path = None,
    ):
        self._dirs = {
            "rule": rules_dir or RULES_DIR,
            "ontology": ontologies_dir or ONTOLOGIES_DIR,
            "table": tables_dir or TABLES_DIR,
            "metric": metrics_dir or METRICS_DIR,
        }
        self._ensure_dirs()

    def _ensure_dirs(self):
        for d in self._dirs.values():
            d.mkdir(parents=True, exist_ok=True)

    def _entity_path(self, entity_type: str, entity_id: str) -> Path:
        """根据实体类型和 ID 返回对应的 YAML 文件路径。"""
        if entity_type not in self._dirs:
            raise ValueError(f"Unknown entity type: {entity_type}")
        base_dir = self._dirs[entity_type]
        path = base_dir / f"{entity_id}.yml"
        # Path traversal check
        try:
            resolved = path.resolve()
            base_resolved = base_dir.resolve()
            if not str(resolved).startswith(str(base_resolved)):
                raise ValueError(f"Invalid entity_id: {entity_id}")
        except (OSError, ValueError):
            raise ValueError(f"Invalid entity_id: {entity_id}")
        return path

    def save(self, entity_type: str, entity_id: str, data: dict):
        """保存实体到 YAML 文件。"""
        path = self._entity_path(entity_type, entity_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            yaml.dump(data, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )

    def load(self, entity_type: str, entity_id: str) -> Optional[dict]:
        """从 YAML 文件加载实体。"""
        path = self._entity_path(entity_type, entity_id)
        if not path.exists():
            return None
        return yaml.safe_load(path.read_text(encoding="utf-8"))

    def list_all(self, entity_type: str) -> List[dict]:
        """列出指定类型的所有实体。"""
        base_dir = self._dirs[entity_type]
        if not base_dir.exists():
            return []
        results = []
        for path in sorted(base_dir.glob("*.yml")):
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            if data is not None:
                results.append(data)
        return results

    def exists(self, entity_type: str, entity_id: str) -> bool:
        """检查实体是否存在。"""
        path = self._entity_path(entity_type, entity_id)
        return path.exists()

    def delete(self, entity_type: str, entity_id: str):
        """删除实体。"""
        path = self._entity_path(entity_type, entity_id)
        if path.exists():
            path.unlink()

    def get_table_by_physical_name(self, physical_name: str) -> Optional[dict]:
        """根据物理表名查找对应的逻辑表。"""
        for table in self.list_all("table"):
            for instance in table.get("physical_instances", []):
                if instance.get("physical_name") == physical_name:
                    return table
        return None

    # ======================================================================
    # Ontology 关系查询（v5.2 新增）
    # ======================================================================

    def get_ontology_relationships(
        self, ontology_id: str
    ) -> Optional[List[Relationship]]:
        """获取实体的关联关系列表

        加载 ontology YAML，返回 relationships 字段。
        如果 ontology 不存在或没有 relationships 定义，返回 None。
        """
        data = self.load("ontology", ontology_id)
        if data is None:
            return None

        raw_relationships = data.get("relationships")
        if raw_relationships is None:
            return None

        try:
            return [Relationship(**r) for r in raw_relationships]
        except Exception:
            # relationships 定义格式无效
            return None

    def get_related_ontologies(self, ontology_id: str) -> List[str]:
        """获取关联的实体 ID 列表

        遍历 ontology 的 relationships，提取所有 target 字段。
        如果 ontology 不存在或没有 relationships，返回空列表。
        """
        relationships = self.get_ontology_relationships(ontology_id)
        if relationships is None:
            return []

        return [rel.target for rel in relationships]