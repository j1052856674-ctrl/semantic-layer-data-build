"""Feedback Pydantic 模型定义。"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict


class FeedbackCreate(BaseModel):
    """创建反馈的请求体。"""
    session_id: str
    user_query: str
    llm_output: Dict = Field(default_factory=dict)
    user_feedback: Dict = Field(default_factory=dict)


class FeedbackUpdate(BaseModel):
    """更新反馈状态的请求体。"""
    status: str
    resolution: Optional[str] = None


class Feedback(BaseModel):
    """反馈完整模型。"""
    session_id: str
    status: str = "open"
    user_query: str
    llm_output: Dict = Field(default_factory=dict)
    user_feedback: Dict = Field(default_factory=dict)
    lifecycle: Dict = Field(default_factory=dict)
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
