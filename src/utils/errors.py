from fastapi import HTTPException


class AppError(HTTPException):
    def __init__(self, status_code: int, code: str, message: str, details: dict = None):
        super().__init__(status_code=status_code, detail={"code": code, "message": message, "details": details})
        self.code = code


class BadRequestError(AppError):
    def __init__(self, message: str = "参数错误", details: dict = None):
        super().__init__(400, "BAD_REQUEST", message, details)


class ValidationError(AppError):
    def __init__(self, message: str = "校验失败", details: dict = None):
        super().__init__(422, "VALIDATION_ERROR", message, details)


class NotFoundError(AppError):
    def __init__(self, message: str = "资源不存在", details: dict = None):
        super().__init__(404, "NOT_FOUND", message, details)


class ConflictError(AppError):
    def __init__(self, message: str = "资源冲突", details: dict = None):
        super().__init__(409, "CONFLICT", message, details)


class DegradedResponse(AppError):
    def __init__(self, message: str = "服务降级", data: dict = None):
        super().__init__(200, "DEGRADED", message, details=data)