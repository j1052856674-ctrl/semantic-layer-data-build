"""GrainValidator — 粒度膨胀校验服务

职责：
- 校验 JOIN 路径是否存在 1:N 导致的粒度膨胀风险
- 根据 allow_expansion 配置决定是否放行

设计依据：docs/join-implementation-plan-v5.2.md 第 3.1.2 节
"""

from typing import Optional, Union

from src.models.common import JoinPath, UnsafeJoinPathError


class GrainCheckResult:
    """粒度校验结果"""

    def __init__(
        self,
        safe: bool,
        has_1_to_n: bool,
        unsafe_paths: Optional[list] = None,
        message: Optional[str] = None,
        suggestion: Optional[str] = None,
    ):
        self.safe = safe
        self.has_1_to_n = has_1_to_n
        self.unsafe_paths = unsafe_paths or []
        self.message = message
        self.suggestion = suggestion

    def to_dict(self) -> dict:
        return {
            "safe": self.safe,
            "has_1_to_n": self.has_1_to_n,
            "unsafe_paths": self.unsafe_paths,
            "message": self.message,
            "suggestion": self.suggestion,
        }

    def to_unsafe_error(self) -> UnsafeJoinPathError:
        """转换为 UnsafeJoinPathError 模型"""
        return UnsafeJoinPathError(
            message=self.message or "所有可用路径均包含 1:N 关联，会导致粒度膨胀。",
            paths=self.unsafe_paths,
            suggestion=self.suggestion or "可使用 UNION 策略替代 JOIN，或设置 allow_grain_expansion=true 显式承担风险。",
        )


class GrainValidator:
    """粒度校验服务 — 检查 JOIN 路径是否会导致粒度膨胀"""

    def check_grain_expansion(
        self,
        join_path: JoinPath,
        allow_expansion: bool = False,
        context: Optional[dict] = None,
    ) -> GrainCheckResult:
        """检查 JOIN 路径是否会导致粒度膨胀

        v5.2: allow_expansion 为全局开关
        远期: context 可传入 {metric_id: "...", dimension_id: "...", allow: true/false}
              实现 metric级/dimension级分级控制

        参数：
        - join_path: 待校验的 JOIN 路径
        - allow_expansion: 是否允许粒度膨胀（v5.2 全局级）
        - context: 预留分级参数位，后续版本扩展

        返回：
        - safe=True 且 has_1_to_n=False：安全路径
        - safe=True 且 has_1_to_n=True：有 1:N 但用户允许膨胀
        - safe=False：有 1:N 且不允许膨胀
        """
        # context 预留位（v5.2 不使用）

        one_to_n_edges = [
            e for e in join_path.edges if e.cardinality == "1:N"
        ]

        has_1_to_n = len(one_to_n_edges) > 0

        if has_1_to_n and not allow_expansion:
            unsafe_paths = [
                {
                    "from_entity": e.from_entity,
                    "to_entity": e.to_entity,
                    "cardinality": e.cardinality,
                    "risk": "粒度膨胀：聚合结果可能翻倍",
                }
                for e in one_to_n_edges
            ]
            return GrainCheckResult(
                safe=False,
                has_1_to_n=True,
                unsafe_paths=unsafe_paths,
                message="所有可用路径均包含 1:N 关联，会导致粒度膨胀。",
                suggestion="可使用 UNION 策略替代 JOIN，或设置 allow_grain_expansion=true 显式承担风险。",
            )

        if has_1_to_n and allow_expansion:
            return GrainCheckResult(
                safe=True,
                has_1_to_n=True,
                message="路径包含 1:N 关联，但用户已允许粒度膨胀。",
            )

        return GrainCheckResult(
            safe=True,
            has_1_to_n=False,
            message="路径安全，不存在粒度膨胀风险。",
        )
