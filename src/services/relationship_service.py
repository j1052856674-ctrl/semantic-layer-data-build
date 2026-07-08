"""RelationshipService — BFS 路径发现服务

职责：
- 根据 Ontology 定义的 relationships，BFS 查找两个实体之间的 JOIN 路径
- 提供关联实体查询（用于 Claude Skill 上下文构建）
- 校验 JOIN 条件中的字段是否真实存在于对应表中

设计依据：docs/join-implementation-plan-v5.2.md 第 3.1.1 节
"""

from collections import deque
from typing import Optional, List, Dict, Set, Tuple, Union

from src.models.common import (
    JoinPath,
    JoinEdge,
    JoinCondition,
    UnsafeJoinPathError,
    NoJoinPathFoundError,
)
from src.models.ontology import Relationship, RelationshipPath
from src.services.config_service import ConfigService


class RelatedEntity:
    """关联实体的描述信息（非 Pydantic 模型，轻量结构）"""

    def __init__(self, entity_id: str, relation_type: str, cardinality: str):
        self.entity_id = entity_id
        self.relation_type = relation_type
        self.cardinality = cardinality

    def to_dict(self) -> dict:
        return {
            "entity_id": self.entity_id,
            "relation_type": self.relation_type,
            "cardinality": self.cardinality,
        }


class ValidationResult:
    """字段存在性校验结果"""

    def __init__(
        self,
        valid: bool,
        missing_fields: Optional[List[dict]] = None,
        message: Optional[str] = None,
    ):
        self.valid = valid
        self.missing_fields = missing_fields or []
        self.message = message

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "missing_fields": self.missing_fields,
            "message": self.message,
        }


# ---------------------------------------------------------------------------
# 邻接图构建辅助
# ---------------------------------------------------------------------------

def _build_adjacency_graph(
    config_service: ConfigService,
) -> Dict[str, List[Tuple[str, Relationship, RelationshipPath]]]:
    """构建实体邻接图：entity_id → [(target_entity, relationship, best_path)]

    对每条 Relationship，按 priority 选择最优路径（priority 数值越小越优先）。
    """
    graph: Dict[str, List[Tuple[str, Relationship, RelationshipPath]]] = {}

    all_ontologies = config_service.list_all("ontology")
    for ont_data in all_ontologies:
        source_entity = ont_data.get("id")
        if not source_entity:
            continue

        raw_relationships = ont_data.get("relationships") or []

        for rel_data in raw_relationships:
            # 将 dict 转为 Relationship 模型进行校验
            try:
                rel = Relationship(**rel_data)
            except Exception:
                # 跳过无效的 relationship 定义
                continue

            target_entity = rel.target

            # 在同一条 Relationship 的多条 paths 中，选择 priority 最高的
            best_path = min(rel.paths, key=lambda p: p.priority)

            if source_entity not in graph:
                graph[source_entity] = []
            graph[source_entity].append((target_entity, rel, best_path))

    return graph


# ---------------------------------------------------------------------------
# RelationshipService 主类
# ---------------------------------------------------------------------------

class RelationshipService:
    """关系发现服务 — BFS 路径发现、关联实体查询、JOIN 条件校验"""

    def __init__(self, config_service: ConfigService):
        self._config_service = config_service

    # -----------------------------------------------------------------------
    # find_join_path
    # -----------------------------------------------------------------------

    def find_join_path(
        self,
        from_entity: str,
        to_entity: str,
        max_hops: int = 3,
        allow_grain_expansion: bool = False,
        context: Optional[dict] = None,
    ) -> Union[JoinPath, UnsafeJoinPathError, NoJoinPathFoundError]:
        """BFS 查找两个实体之间的最短 JOIN 路径

        算法：
        1. 加载所有 ontology，构建邻接图
        2. BFS 从 from_entity 到 to_entity，每步取 priority 最高的路径
        3. 将 RelationshipPath 转换为 JoinEdge（映射实体到表）
        4. 检查粒度膨胀风险

        返回：
        - JoinPath：安全路径（所有 edge 为 N:1 或 1:1）
        - UnsafeJoinPathError：路径含 1:N 且不允许膨胀
        - NoJoinPathFoundError：无路径可达
        """
        # context 预留分级扩展位（v5.2 不使用）

        graph = _build_adjacency_graph(self._config_service)

        # ---- BFS 寻路 ----
        # BFS 状态: (当前实体, 路径中累积的 edges)
        visited: Set[str] = set()
        queue: deque[Tuple[str, List[JoinEdge]]] = deque()
        queue.append((from_entity, []))

        found_path_edges: Optional[List[JoinEdge]] = None

        while queue:
            current_entity, path_edges = queue.popleft()

            if current_entity == to_entity:
                found_path_edges = path_edges
                break

            if len(path_edges) >= max_hops:
                # 超过最大跳数，不再扩展
                continue

            if current_entity in visited:
                continue
            visited.add(current_entity)

            neighbors = graph.get(current_entity, [])
            for target_entity, rel, best_path in neighbors:
                # BFS 只走 priority 最优的一条路径
                if target_entity in visited:
                    continue

                # 将 RelationshipPath 转为 JoinEdge
                edge = self._convert_path_to_edge(
                    current_entity, target_entity, best_path
                )
                if edge is not None:
                    new_path = path_edges + [edge]
                    queue.append((target_entity, new_path))

        # ---- 结果处理 ----
        if found_path_edges is None:
            return NoJoinPathFoundError(
                message=f"实体 {from_entity} 与 {to_entity} 之间不存在可用的 JOIN 跓径。"
            )

        join_path = JoinPath(hops=len(found_path_edges), edges=found_path_edges)

        # ---- 粒度膨胀检查 ----
        one_to_n_edges = [
            e for e in join_path.edges if e.cardinality == "1:N"
        ]
        if one_to_n_edges and not allow_grain_expansion:
            unsafe_paths = [
                {
                    "from_entity": e.from_entity,
                    "to_entity": e.to_entity,
                    "cardinality": e.cardinality,
                    "risk": "粒度膨胀：聚合结果可能翻倍",
                }
                for e in one_to_n_edges
            ]
            return UnsafeJoinPathError(
                message="所有可用路径均包含 1:N 关联，会导致粒度膨胀。",
                paths=unsafe_paths,
                suggestion="可使用 UNION 策略替代 JOIN，或设置 allow_grain_expansion=true 显式承担风险。",
            )

        return join_path

    # -----------------------------------------------------------------------
    # get_related_entities
    # -----------------------------------------------------------------------

    def get_related_entities(
        self,
        entity_id: str,
        depth: int = 1,
    ) -> List[RelatedEntity]:
        """获取指定实体的关联实体列表（depth=1 时为直接关联）

        depth > 1 时，递归展开关联实体。
        """
        graph = _build_adjacency_graph(self._config_service)

        result: List[RelatedEntity] = []
        visited: Set[str] = {entity_id}
        current_layer: Set[str] = {entity_id}

        for _ in range(depth):
            next_layer: Set[str] = set()
            for src in current_layer:
                neighbors = graph.get(src, [])
                for target_entity, rel, best_path in neighbors:
                    if target_entity not in visited:
                        visited.add(target_entity)
                        next_layer.add(target_entity)
                        result.append(
                            RelatedEntity(
                                entity_id=target_entity,
                                relation_type=rel.relation_type,
                                cardinality=best_path.cardinality,
                            )
                        )
            current_layer = next_layer

        return result

    # -----------------------------------------------------------------------
    # validate_join_conditions
    # -----------------------------------------------------------------------

    def validate_join_conditions(
        self,
        join_path: JoinPath,
    ) -> ValidationResult:
        """校验 JOIN 条件中的字段是否真实存在于对应表中

        对每个 JoinEdge 的每个 condition：
        1. 确定左表和右表的 ID（通过 ontology.tables 映射）
        2. 加载表定义，检查 left_field 和 right_field 是否存在
        """
        missing_fields: List[dict] = []

        for edge in join_path.edges:
            # 确定左实体和右实体对应的表列表
            from_tables = self._get_entity_tables(edge.from_entity)
            to_tables = self._get_entity_tables(edge.to_entity)

            # 确定左表：优先使用条件中的 from_table context（通过 edge 的 join_type 推断）
            # JoinEdge 不直接携带 from_table ID，需要回溯到 ontology 找表
            # 这里我们需要从 ontology 获取 left/right 对应的表定义

            for condition in edge.conditions:
                # left_field 属于 from_entity 的某张表
                left_found = self._check_field_in_tables(
                    from_tables, condition.left_field
                )
                if not left_found:
                    missing_fields.append({
                        "entity": edge.from_entity,
                        "tables": from_tables,
                        "field": condition.left_field,
                        "side": "left",
                    })

                # right_field 属于 to_entity 的某张表
                right_found = self._check_field_in_tables(
                    to_tables, condition.right_field
                )
                if not right_found:
                    missing_fields.append({
                        "entity": edge.to_entity,
                        "tables": to_tables,
                        "field": condition.right_field,
                        "side": "right",
                    })

        if missing_fields:
            return ValidationResult(
                valid=False,
                missing_fields=missing_fields,
                message=f"发现 {len(missing_fields)} 个字段不存在于对应表中。",
            )

        return ValidationResult(valid=True, message="所有 JOIN 条件字段均存在。")

    # -----------------------------------------------------------------------
    # 内部辅助方法
    # -----------------------------------------------------------------------

    def _convert_path_to_edge(
        self,
        from_entity: str,
        to_entity: str,
        path: RelationshipPath,
    ) -> Optional[JoinEdge]:
        """将 RelationshipPath 转换为 JoinEdge

        RelationshipPath 使用 from_table / to_table（表 ID），
        JoinEdge 使用 from_entity / to_entity（实体 ID）。
        条件格式保持一致（left_field / right_field → left_field / right_field）。
        """
        conditions = [
            JoinCondition(
                left_field=c.left_field,
                right_field=c.right_field,
                operator=c.operator,
            )
            for c in path.conditions
        ]

        return JoinEdge(
            from_entity=from_entity,
            to_entity=to_entity,
            join_type=path.join_type,
            conditions=conditions,
            cardinality=path.cardinality,
        )

    def _get_entity_tables(self, entity_id: str) -> List[str]:
        """获取实体关联的逻辑表 ID 列表"""
        ont_data = self._config_service.load("ontology", entity_id)
        if ont_data is None:
            return []
        return ont_data.get("tables", [])

    def _check_field_in_tables(self, table_ids: List[str], field_name: str) -> bool:
        """检查字段是否存在于任一表中"""
        for table_id in table_ids:
            table_data = self._config_service.load("table", table_id)
            if table_data is None:
                continue
            fields = table_data.get("fields", [])
            if any(f.get("name") == field_name for f in fields):
                return True
        return False
