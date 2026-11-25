
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    auth,
    codegen,
    data_center,
    dictionaries,
    dingtalk,
    feedbacks,
    forms,
    logs,
    messages,
    organizes,
    permissions,
    users,
    workflow,
)
from app.asm.router import router as asm_router
from app.core.audit_middleware import AuditLogMiddleware
from app.core.config import settings
from app.core.exceptions import setup_exception_handlers
from app.erp import erp_router
from app.mes import mes_router
from app.plm import plm_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 注册全局异常拦截处理器 (统一响应体包装与分段错误码输出)
setup_exception_handlers(app)

# 注册全局业务操作审计中间件
app.add_middleware(AuditLogMiddleware)

# 允许跨域（方便前端独立开发调试）
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册基础平台底座 API 路由
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(organizes.router, prefix=settings.API_V1_STR)
app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(permissions.router, prefix=settings.API_V1_STR)
app.include_router(dictionaries.router, prefix=settings.API_V1_STR)
app.include_router(codegen.router, prefix=settings.API_V1_STR)
app.include_router(forms.router, prefix=settings.API_V1_STR)
app.include_router(workflow.router, prefix=settings.API_V1_STR)
app.include_router(logs.router, prefix=settings.API_V1_STR)
app.include_router(messages.router, prefix=settings.API_V1_STR)
app.include_router(data_center.router, prefix=settings.API_V1_STR)
app.include_router(dingtalk.router, prefix=settings.API_V1_STR)
app.include_router(feedbacks.router, prefix=settings.API_V1_STR)

# 注册业务子系统聚合路由 (PLM / ERP / MES / ASM 渐进式分包)
app.include_router(plm_router, prefix=settings.API_V1_STR)
app.include_router(erp_router, prefix=settings.API_V1_STR)
app.include_router(mes_router, prefix=settings.API_V1_STR)
app.include_router(asm_router, prefix=settings.API_V1_STR)

@app.get("/")
def root():
    return {
        "code": 0,
        "msg": "success",
        "data": {
            "name": settings.PROJECT_NAME,
            "version": "1.1.0",
            "docs": "/docs"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main.py:app", host="0.0.0.0", port=8000, reload=True)
