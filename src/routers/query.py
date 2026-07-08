from fastapi import APIRouter, Query as QueryParam, Depends
from typing import Optional

from src.models.common import APIResponse, PaginatedResponse
from src.services.config_service import ConfigService
from src.services.query_normalizer import normalize

router = APIRouter()


def get_config_service() -> ConfigService:
    return ConfigService()


def _compute_search_weight(entity: dict, query: str) -> int:
    """计算搜索匹配权重，返回 -1 表示不匹配。

    优先级：
    1. aliases 精确匹配（权重 3） — 完整匹配 aliases 列表中某项，不区分大小写
    2. name 精确匹配（权重 2） — 完整匹配 entity.name，不区分大小写
    3. 模糊匹配（权重 1） — q 出现在 str(entity) 中（原有降级逻辑）
    """
    q_lower = query.lower()

    # 第一优先级：aliases 精确匹配
    aliases = entity.get("aliases") or []
    for alias in aliases:
        if isinstance(alias, str) and alias.lower() == q_lower:
            return 3

    # 第二优先级：name 精确匹配
    name = entity.get("name")
    if isinstance(name, str) and name.lower() == q_lower:
        return 2

    # 第三优先级：模糊匹配（降级到原有逻辑）
    if q_lower in str(entity).lower():
        return 1

    return -1


@router.get("/search")
async def search_entities(
    q: Optional[str] = QueryParam(None, description="搜索关键词"),
    entity_type: Optional[str] = QueryParam(None, description="实体类型: rule/ontology/table/metric"),
    page: int = QueryParam(1, ge=1),
    page_size: int = QueryParam(20, ge=1, le=100),
    config_service: ConfigService = Depends(get_config_service),
):
    """跨实体搜索，aliases 精确匹配优先，按权重降序排列。

    若查询含时间词（如"昨天"、"最近7天"），自动解析为时间范围并
    附加到返回结果的 metadata 中。
    """
    # 标准化查询：提取时间词
    normalized = normalize(q or "")

    # 用于搜索的清洗后查询文本
    search_query = normalized.cleaned_query if normalized.time_range else q

    results = []
    types = [entity_type] if entity_type else ["rule", "ontology", "table", "metric"]

    for etype in types:
        entities = config_service.list_all(etype)
        for entity in entities:
            if q is None:
                # 无搜索关键词时返回所有实体，权重为 0
                results.append((0, {
                    "type": etype,
                    "id": entity.get("id") or entity.get("name"),
                    "data": entity,
                }))
            else:
                weight = _compute_search_weight(entity, search_query or q)
                if weight > 0:
                    results.append((weight, {
                        "type": etype,
                        "id": entity.get("id") or entity.get("name"),
                        "data": entity,
                    }))

    # 按权重降序排序（aliases精确 > name精确 > 模糊）
    results.sort(key=lambda item: item[0], reverse=True)
    # 剥离权重，只保留结果字典
    results = [item[1] for item in results]

    total = len(results)
    start = (page - 1) * page_size
    end = start + page_size

    # 构建响应，若有时间词则附加 normalized_time_range 到 metadata
    response_data = PaginatedResponse(
        items=results[start:end],
        total=total,
        page=page,
        page_size=page_size,
    )

    # 将时间词解析结果附加到 metadata
    metadata = {}
    if normalized.time_range:
        metadata["normalized_time_range"] = {
            "start": normalized.time_range.start.isoformat(),
            "end": normalized.time_range.end.isoformat(),
            "raw_text": normalized.time_range.raw_text,
        }
        metadata["original_query"] = normalized.original
        metadata["cleaned_query"] = normalized.cleaned_query

    return APIResponse(
        data=response_data,
        meta=metadata if metadata else None,
    )
