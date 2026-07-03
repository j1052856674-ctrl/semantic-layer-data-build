from filelock import FileLock, Timeout
from contextlib import contextmanager
from src.config import STAGING_DIR
import uuid


@contextmanager
def staging_lock(timeout: float = 30.0):
    """获取暂存区文件锁"""
    lock_file = STAGING_DIR / ".lock"
    lock = FileLock(str(lock_file), timeout=timeout)
    try:
        lock.acquire()
        yield lock
    finally:
        lock.release()


def get_staging_dir() -> str:
    """创建并返回一个新的暂存目录"""
    operation_id = str(uuid.uuid4())
    staging = STAGING_DIR / operation_id
    staging.mkdir(parents=True, exist_ok=True)
    return str(staging)