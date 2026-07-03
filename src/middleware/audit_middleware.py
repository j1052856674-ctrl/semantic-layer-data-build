from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from datetime import datetime
import json
from src.config import AUDIT_LOG_PATH


class AuditMiddleware(BaseHTTPMiddleware):
    """AI 操作审计中间件，记录所有 API 请求和响应"""

    async def dispatch(self, request: Request, call_next) -> Response:
        if self._is_ai_operation(request):
            self._log_request(request)

        response = await call_next(request)

        if self._is_ai_operation(request):
            self._log_response(request, response)

        return response

    def _is_ai_operation(self, request: Request) -> bool:
        """判断是否是需要记录的 AI 操作（简化：记录所有 /api/v1 请求）"""
        return request.url.path.startswith("/api/v1")

    def _log_request(self, request: Request):
        log = {
            "timestamp": datetime.now().isoformat(),
            "level": "REQUEST",
            "method": request.method,
            "path": str(request.url.path),
            "query_params": str(request.query_params),
            "client": request.client.host if request.client else "unknown",
            "user_agent": request.headers.get("user-agent", "unknown"),
        }
        self._write_log(log)

    def _log_response(self, request: Request, response: Response):
        log = {
            "timestamp": datetime.now().isoformat(),
            "level": "RESPONSE",
            "path": str(request.url.path),
            "status_code": response.status_code,
            "content_length": response.headers.get("content-length", 0),
        }
        self._write_log(log)

    def _write_log(self, data: dict):
        """写入结构化 JSON 日志"""
        AUDIT_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(AUDIT_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(data, ensure_ascii=False) + "\n")