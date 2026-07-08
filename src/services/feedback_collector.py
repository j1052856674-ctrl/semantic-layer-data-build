"""Feedback 收集与生命周期管理服务。

负责用户反馈的创建、查询、状态流转、归档和自动清理。
存储结构:
    runtime/feedback/
        active/    ← 活跃反馈 (open / confirmed)
        archive/   ← 已归档 (fixed / wont_fix)
        deleted/   ← 软删除
生命周期状态机:
    open → confirmed → fixed → archived → (30天后删除)
    open → confirmed → wont_fix → archived → (30天后删除)
"""

import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from src.config import FEEDBACK_DIR
ACTIVE_DIR = FEEDBACK_DIR / "active"
ARCHIVE_DIR = FEEDBACK_DIR / "archive"
DELETED_DIR = FEEDBACK_DIR / "deleted"

VALID_STATUSES = ("open", "confirmed", "fixed", "wont_fix", "archived")

# 自动清理阈值
ARCHIVE_AFTER_DAYS = 7   # fixed / wont_fix 7天后自动归档
DELETE_AFTER_DAYS = 30   # archived 30天后自动软删除


# ---------------------------------------------------------------------------
# 状态流转规则
# ---------------------------------------------------------------------------

TRANSITIONS: dict[str, set[str]] = {
    "open": {"confirmed"},
    "confirmed": {"fixed", "wont_fix"},
    "fixed": {"archived"},
    "wont_fix": {"archived"},
    "archived": set(),  # 终态，仅由 cleanup 转为软删除
}


# ---------------------------------------------------------------------------
# FeedbackCollector
# ---------------------------------------------------------------------------

class FeedbackCollector:
    """用户反馈收集与生命周期管理。"""

    def __init__(self, feedback_dir: Path = None):
        self._base = feedback_dir or FEEDBACK_DIR
        self._active_dir = self._base / "active"
        self._archive_dir = self._base / "archive"
        self._deleted_dir = self._base / "deleted"
        self._ensure_dirs()

    # -- 目录管理 ----------------------------------------------------------

    def _ensure_dirs(self) -> None:
        """自动创建所需的存储目录。"""
        for d in (self._active_dir, self._archive_dir, self._deleted_dir):
            d.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, session_id: str) -> Path:
        """根据 session_id 查找反馈文件路径（跨 active/archive/deleted）。"""
        name = f"{session_id}.json"
        for subdir in (self._active_dir, self._archive_dir, self._deleted_dir):
            path = subdir / name
            if path.exists():
                return path
        # 新反馈默认落在 active
        return self._active_dir / name

    def _target_dir(self, status: str) -> Path:
        """根据状态返回对应存储目录。"""
        if status in ("open", "confirmed"):
            return self._active_dir
        if status in ("fixed", "wont_fix", "archived"):
            return self._archive_dir
        # deleted 是软删除终态
        return self._deleted_dir

    def _validate_status(self, status: str) -> None:
        if status not in VALID_STATUSES:
            raise ValueError(
                f"Invalid status '{status}', must be one of {VALID_STATUSES}"
            )

    # -- CRUD ---------------------------------------------------------------

    def save(self, feedback: dict) -> str:
        """保存一条新反馈，返回 session_id。

        如果 feedback 中已有 session_id 则沿用，否则自动生成 UUID。
        """
        now = datetime.now().isoformat()
        session_id = feedback.get("session_id") or uuid.uuid4().hex

        if "session_id" not in feedback:
            feedback["session_id"] = session_id
        if "status" not in feedback:
            feedback["status"] = "open"
        if "created_at" not in feedback:
            feedback["created_at"] = now
        feedback["updated_at"] = now

        # 确保 lifecycle 结构存在
        if "lifecycle" not in feedback:
            feedback["lifecycle"] = {}
        lifecycle = feedback["lifecycle"]
        if "marked_by" not in lifecycle:
            lifecycle["marked_by"] = "user"
        if "marked_at" not in lifecycle:
            lifecycle["marked_at"] = now

        self._validate_status(feedback["status"])

        target_dir = self._target_dir(feedback["status"])
        path = target_dir / f"{session_id}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(feedback, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return session_id

    def load(self, session_id: str) -> Optional[dict]:
        """加载一条反馈，不存在时返回 None。"""
        path = self._resolve_path(session_id)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def list_all(self, status: str = "active") -> list[dict]:
        """列出反馈，按 status 过滤。

        status 参数含义:
            "active"  → 返回 active/ 目录下所有反馈 (open + confirmed)
            "archived" → 返回 archive/ 目录下所有反馈 (fixed + wont_fix + archived)
            "deleted" → 返回 deleted/ 目录下所有软删除反馈
            具体状态名 → 按反馈 JSON 内的 status 字段精确过滤
        """
        dir_map = {
            "active": self._active_dir,
            "archived": self._archive_dir,
            "deleted": self._deleted_dir,
        }

        scan_dir = dir_map.get(status)
        if scan_dir:
            # 目录级过滤
            results = []
            for path in sorted(scan_dir.glob("*.json")):
                results.append(json.loads(path.read_text(encoding="utf-8")))
            return results

        # 具体状态过滤: 聚合所有目录再按 status 字段筛选
        self._validate_status(status)
        results = []
        for d in (self._active_dir, self._archive_dir, self._deleted_dir):
            for path in sorted(d.glob("*.json")):
                record = json.loads(path.read_text(encoding="utf-8"))
                if record.get("status") == status:
                    results.append(record)
        return results

    # -- 状态流转 -----------------------------------------------------------

    def update_status(
        self,
        session_id: str,
        status: str,
        resolution: str = None,
    ) -> dict:
        """更新反馈状态，可选附带 resolution 说明。

        仅允许合法的状态流转（见 TRANSITIONS）。
        返回更新后的反馈字典。
        """
        self._validate_status(status)

        old_path = self._resolve_path(session_id)
        if not old_path.exists():
            raise FileNotFoundError(f"Feedback not found: {session_id}")

        feedback = json.loads(old_path.read_text(encoding="utf-8"))
        current_status = feedback.get("status")

        if current_status not in TRANSITIONS:
            raise ValueError(
                f"Current status '{current_status}' has no allowed transitions"
            )
        if status not in TRANSITIONS[current_status]:
            raise ValueError(
                f"Cannot transition from '{current_status}' to '{status}'. "
                f"Allowed: {TRANSITIONS[current_status]}"
            )

        now = datetime.now().isoformat()
        feedback["status"] = status
        feedback["updated_at"] = now
        feedback["lifecycle"]["marked_by"] = "admin"
        feedback["lifecycle"]["marked_at"] = now
        if resolution:
            feedback["lifecycle"]["resolution"] = resolution

        # 写入目标目录
        target_dir = self._target_dir(status)
        new_path = target_dir / f"{session_id}.json"
        target_dir.mkdir(parents=True, exist_ok=True)
        new_path.write_text(
            json.dumps(feedback, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # 删除旧位置文件（跨目录移动）
        if old_path != new_path and old_path.exists():
            old_path.unlink()

        return feedback

    # -- 归档 & 删除 --------------------------------------------------------

    def archive(self, session_id: str) -> dict:
        """将反馈归档（状态变为 archived），附带默认 resolution。"""
        return self.update_status(
            session_id, "archived", resolution="Auto-archived"
        )

    def delete(self, session_id: str) -> None:
        """软删除：将反馈文件移入 deleted/ 目录。"""
        old_path = self._resolve_path(session_id)
        if not old_path.exists():
            raise FileNotFoundError(f"Feedback not found: {session_id}")

        feedback = json.loads(old_path.read_text(encoding="utf-8"))
        now = datetime.now().isoformat()
        feedback["status"] = "deleted"
        feedback["updated_at"] = now
        feedback["lifecycle"]["marked_by"] = "system"
        feedback["lifecycle"]["marked_at"] = now

        new_path = self._deleted_dir / f"{session_id}.json"
        self._deleted_dir.mkdir(parents=True, exist_ok=True)
        new_path.write_text(
            json.dumps(feedback, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        if old_path != new_path and old_path.exists():
            old_path.unlink()

    # -- 自动清理 -----------------------------------------------------------

    def cleanup(self) -> dict[str, int]:
        """自动清理过期反馈:
        - fixed / wont_fix 超过 ARCHIVE_AFTER_DAYS 天 → 归档
        - archived 超过 DELETE_AFTER_DAYS 天 → 软删除
        - deleted 超过 DELETE_AFTER_DAYS 天 → 物理删除

        返回各操作的计数 {"archived": N, "deleted": N, "purged": N}。
        """
        now = datetime.now()
        counts = {"archived": 0, "deleted": 0, "purged": 0}

        # 1) archive/ 中 fixed / wont_fix 超期 → 改状态为 archived
        archive_threshold = now - timedelta(days=ARCHIVE_AFTER_DAYS)
        for path in sorted(self._archive_dir.glob("*.json")):
            record = json.loads(path.read_text(encoding="utf-8"))
            status = record.get("status")
            if status in ("fixed", "wont_fix"):
                updated_at = datetime.fromisoformat(record.get("updated_at", ""))
                if updated_at < archive_threshold:
                    record["status"] = "archived"
                    record["updated_at"] = now.isoformat()
                    record["lifecycle"]["marked_by"] = "system"
                    record["lifecycle"]["marked_at"] = now.isoformat()
                    record["lifecycle"]["resolution"] = "Auto-archived after threshold"
                    path.write_text(
                        json.dumps(record, ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                    counts["archived"] += 1

        # 2) archive/ 中 archived 超期 → 软删除
        delete_threshold = now - timedelta(days=DELETE_AFTER_DAYS)
        for path in sorted(self._archive_dir.glob("*.json")):
            record = json.loads(path.read_text(encoding="utf-8"))
            if record.get("status") == "archived":
                updated_at = datetime.fromisoformat(record.get("updated_at", ""))
                if updated_at < delete_threshold:
                    session_id = record.get("session_id", path.stem)
                    self.delete(session_id)
                    counts["deleted"] += 1

        # 3) deleted/ 中超期 → 物理删除
        for path in sorted(self._deleted_dir.glob("*.json")):
            record = json.loads(path.read_text(encoding="utf-8"))
            updated_at = datetime.fromisoformat(record.get("updated_at", ""))
            if updated_at < delete_threshold:
                path.unlink()
                counts["purged"] += 1

        return counts
