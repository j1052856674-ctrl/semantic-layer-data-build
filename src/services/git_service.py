import subprocess
import os
from pathlib import Path


class GitService:
    """Git 版本控制服务，管理 YAML 配置文件的 Git 仓库。"""

    def __init__(self, repo_path: Path):
        self.repo_path = repo_path
        self._ensure_repo()

    def _ensure_repo(self):
        """确保 Git 仓库存在，不存在则初始化。"""
        if not (self.repo_path / ".git").exists():
            self.repo_path.mkdir(parents=True, exist_ok=True)
            subprocess.run(
                ["git", "init"],
                cwd=self.repo_path,
                check=True,
                capture_output=True,
            )

    def add_and_commit(
        self,
        message: str,
        author_name: str = None,
        author_email: str = None,
    ):
        """git add . 并 commit。若无变更则跳过（不抛异常）。"""
        env = os.environ.copy()
        if author_name:
            env["GIT_AUTHOR_NAME"] = author_name
        if author_email:
            env["GIT_AUTHOR_EMAIL"] = author_email

        # 先检查是否有变更
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=self.repo_path,
            check=True,
            capture_output=True,
            text=True,
        )
        if not status.stdout.strip():
            return  # 无变更，跳过

        subprocess.run(
            ["git", "add", "."],
            cwd=self.repo_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "commit", "-m", message],
            cwd=self.repo_path,
            check=True,
            capture_output=True,
            env=env,
        )

    def add_and_commit_file(
        self,
        file_path: Path,
        message: str,
        author_name: str = None,
        author_email: str = None,
    ):
        """git add 单个文件并 commit。若无变更则跳过（不抛异常）。"""
        env = os.environ.copy()
        if author_name:
            env["GIT_AUTHOR_NAME"] = author_name
        if author_email:
            env["GIT_AUTHOR_EMAIL"] = author_email

        # 确保文件路径相对于 repo_path
        rel_path = file_path.relative_to(self.repo_path) if file_path.is_absolute() else file_path

        # 先检查是否有变更
        status = subprocess.run(
            ["git", "status", "--porcelain", str(rel_path)],
            cwd=self.repo_path,
            check=True,
            capture_output=True,
            text=True,
        )
        if not status.stdout.strip():
            return  # 无变更，跳过

        subprocess.run(
            ["git", "add", str(rel_path)],
            cwd=self.repo_path,
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "commit", "-m", message],
            cwd=self.repo_path,
            check=True,
            capture_output=True,
            env=env,
        )

    def get_commit_hash(self) -> str:
        """获取当前 HEAD 的 commit hash。零 commit 仓库返回 None。"""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self.repo_path,
                check=True,
                capture_output=True,
                text=True,
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return None

    def get_commit_log(self, max_count: int = 10) -> list[dict]:
        """获取最近的 commit 日志。零 commit 仓库返回 []。"""
        try:
            result = subprocess.run(
                [
                    "git", "log",
                    f"--max-count={max_count}",
                    "--format=%H|%s|%an|%ai",
                ],
                cwd=self.repo_path,
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError:
            return []
        commits = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            parts = line.split("|", 3)
            if len(parts) == 4:
                commits.append({
                    "hash": parts[0],
                    "message": parts[1],
                    "author": parts[2],
                    "date": parts[3],
                })
        return commits

    def push(self, remote: str = "origin", branch: str = "main"):
        """推送当前分支到远程仓库。"""
        try:
            subprocess.run(
                ["git", "push", remote, branch],
                cwd=self.repo_path,
                check=True,
                capture_output=True,
                text=True,
            )
            return True
        except subprocess.CalledProcessError:
            return False