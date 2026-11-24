import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)

class AppException(Exception):
    """系统基础业务异常"""
    def __init__(self, code: int = 10000, msg: str = "系统业务异常", data: any = None, message: str = None):
        final_msg = message if message is not None else msg
        self.code = code
        self.msg = final_msg
        self.data = data
        super().__init__(final_msg)

class BasePlatformException(AppException):
    """基础平台异常 1xxxx"""
    def __init__(self, code: int = 10001, msg: str = "基础平台操作异常", data: any = None):
        super().__init__(code=code, msg=msg, data=data)

class PLMException(AppException):
    """PLM 业务模块异常 2xxxx"""
    def __init__(self, code: int = 20001, msg: str = "PLM 业务处理异常", data: any = None, message: str = None):
        super().__init__(code=code, msg=msg, data=data, message=message)

class ERPException(AppException):
    """ERP 业务模块异常 3xxxx"""
    def __init__(self, code: int = 30001, msg: str = "ERP 业务处理异常", data: any = None, message: str = None):
        super().__init__(code=code, msg=msg, data=data, message=message)

class MESException(AppException):
    """MES 业务模块异常 4xxxx"""
    def __init__(self, code: int = 40001, msg: str = "MES 业务处理异常", data: any = None):
        super().__init__(code=code, msg=msg, data=data)

class ASMException(AppException):
    """ASM 售后服务与远程运维异常 5xxxx"""
    def __init__(self, code: int = 50001, msg: str = "ASM 售后服务处理异常", data: any = None, message: str = None):
        super().__init__(code=code, msg=msg, data=data, message=message)

def setup_exception_handlers(app: FastAPI):
    """注册全局统一异常拦截处理器"""

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException):
        logger.warning(f"业务异常拦截 [{exc.code}]: {exc.msg} (Path: {request.url.path})")
        return JSONResponse(
            status_code=200,
            content={
                "code": exc.code,
                "msg": exc.msg,
                "data": exc.data
            }
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        logger.warning(f"HTTP 异常 [{exc.status_code}]: {exc.detail} (Path: {request.url.path})")
        return JSONResponse(
            status_code=exc.status_code if exc.status_code in [401, 403] else 200,
            content={
                "code": exc.status_code if exc.status_code != 200 else 10000,
                "msg": exc.detail,
                "data": None
            }
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        err_msg = "; ".join([f"{'.'.join(str(loc_item) for loc_item in err['loc'])}: {err['msg']}" for err in exc.errors()])
        logger.warning(f"参数校验失败: {err_msg} (Path: {request.url.path})")
        return JSONResponse(
            status_code=422,
            content={
                "code": 422,
                "msg": f"请求参数校验失败: {err_msg}",
                "data": exc.errors()
            }
        )
