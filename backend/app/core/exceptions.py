from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError


class AppException(Exception):
    """业务异常基类"""
    def __init__(self, status_code: int = 400, detail: str = "请求失败", code: str = "ERROR"):
        self.status_code = status_code
        self.detail = detail
        self.code = code


class NotFoundException(AppException):
    def __init__(self, detail: str = "资源不存在"):
        super().__init__(status_code=404, detail=detail, code="NOT_FOUND")


class ForbiddenException(AppException):
    def __init__(self, detail: str = "没有权限执行此操作"):
        super().__init__(status_code=403, detail=detail, code="FORBIDDEN")


class ConflictException(AppException):
    def __init__(self, detail: str = "数据冲突"):
        super().__init__(status_code=409, detail=detail, code="CONFLICT")


async def app_exception_handler(request: Request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"code": exc.code, "detail": exc.detail},
    )


async def integrity_error_handler(request: Request, exc: IntegrityError):
    return JSONResponse(
        status_code=409,
        content={"code": "INTEGRITY_ERROR", "detail": "数据完整性冲突，可能存在重复记录"},
    )


async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"code": "INTERNAL_ERROR", "detail": "服务器内部错误"},
    )
