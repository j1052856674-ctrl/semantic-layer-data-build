"""Feedback 管理 API 路由。

提供反馈的创建、查询、状态更新、归档、软删除和清理接口。
"""

from fastapi import APIRouter, Query, Depends
from typing import Optional

from src.models.feedback import FeedbackCreate, FeedbackUpdate, Feedback
from src.models.common import APIResponse, PaginatedResponse
from src.services.feedback_collector import FeedbackCollector
from src.utils.errors import NotFoundError, ValidationError

router = APIRouter()


def get_feedback_collector() -> FeedbackCollector:
    return FeedbackCollector()


@router.post("/feedback", response_model=APIResponse[Feedback])
async def create_feedback(
    body: FeedbackCreate,
    collector: FeedbackCollector = Depends(get_feedback_collector),
):
    """提交反馈。"""
    # 检查是否已存在
    existing = collector.load(body.session_id)
    if existing:
        raise ValidationError(f"Feedback {body.session_id} 已存在")

    feedback_data = body.model_dump()
    session_id = collector.save(feedback_data)
    saved = collector.load(session_id)
    return APIResponse(data=Feedback(**saved))


@router.get("/feedback", response_model=APIResponse[PaginatedResponse[Feedback]])
async def list_feedback(
    status: Optional[str] = Query(
        "active",
        description="筛选状态: active/all/open/confirmed/fixed/wont_fix/archived",
    ),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    collector: FeedbackCollector = Depends(get_feedback_collector),
):
    """列出反馈，按 status 筛选并分页。"""
    valid_statuses = {"active", "all", "open", "confirmed", "fixed", "wont_fix", "archived"}
    if status not in valid_statuses:
        raise ValidationError(f"无效的 status 值: {status}，合法值: {valid_statuses}")

    # "all" 需要聚合所有目录
    if status == "all":
        all_items = []
        for st in ("active", "open", "confirmed", "fixed", "wont_fix", "archived"):
            all_items.extend(collector.list_all(st))
    else:
        all_items = collector.list_all(status)

    total = len(all_items)
    start = (page - 1) * page_size
    end = start + page_size

    return APIResponse(
        data=PaginatedResponse(
            items=[Feedback(**item) for item in all_items[start:end]],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


@router.get("/feedback/{session_id}", response_model=APIResponse[Feedback])
async def get_feedback(
    session_id: str,
    collector: FeedbackCollector = Depends(get_feedback_collector),
):
    """获取单个反馈详情。"""
    data = collector.load(session_id)
    if not data:
        raise NotFoundError(f"Feedback {session_id} 不存在")
    return APIResponse(data=Feedback(**data))


@router.put("/feedback/{session_id}", response_model=APIResponse[Feedback])
async def update_feedback(
    session_id: str,
    body: FeedbackUpdate,
    collector: FeedbackCollector = Depends(get_feedback_collector),
):
    """更新反馈状态。"""
    try:
        updated = collector.update_status(
            session_id=session_id,
            status=body.status,
            resolution=body.resolution,
        )
    except FileNotFoundError:
        raise NotFoundError(f"Feedback {session_id} 不存在")
    except ValueError as e:
        raise ValidationError(str(e))

    return APIResponse(data=Feedback(**updated))


@router.post("/feedback/{session_id}/archive", response_model=APIResponse[Feedback])
async def archive_feedback(
    session_id: str,
    collector: FeedbackCollector = Depends(get_feedback_collector),
):
    """归档反馈。"""
    try:
        archived = collector.archive(session_id)
    except FileNotFoundError:
        raise NotFoundError(f"Feedback {session_id} 不存在")
    except ValueError as e:
        raise ValidationError(str(e))

    return APIResponse(data=Feedback(**archived))


@router.delete("/feedback/{session_id}")
async def delete_feedback(
    session_id: str,
    collector: FeedbackCollector = Depends(get_feedback_collector),
):
    """软删除反馈。"""
    try:
        collector.delete(session_id)
    except FileNotFoundError:
        raise NotFoundError(f"Feedback {session_id} 不存在")

    return APIResponse(data={"message": "Feedback 已删除", "session_id": session_id})


@router.post("/feedback/cleanup")
async def cleanup_feedback(
    collector: FeedbackCollector = Depends(get_feedback_collector),
):
    """手动触发清理过期反馈。"""
    counts = collector.cleanup()
    return APIResponse(data=counts)
