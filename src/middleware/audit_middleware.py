from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class AuditMiddleware(BaseHTTPMiddleware):
    """审计日志中间件（占位，后续任务填充）"""

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)
        return response