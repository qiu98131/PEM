from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import engine, Base
from app.api.v1 import (
    auth,
    materials,
    boms,
    projects,
    work_orders,
    pressure_test,
    dingtalk,
    organizes,
    users,
    permissions,
    data_center
)

# 创建数据库表结构
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 允许跨域（方便前端独立开发调试）
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册 API 路由
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(organizes.router, prefix=settings.API_V1_STR)
app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(permissions.router, prefix=settings.API_V1_STR)
app.include_router(data_center.router, prefix=settings.API_V1_STR)
app.include_router(materials.router, prefix=settings.API_V1_STR)
app.include_router(boms.router, prefix=settings.API_V1_STR)
app.include_router(projects.router, prefix=settings.API_V1_STR)
app.include_router(work_orders.router, prefix=settings.API_V1_STR)
app.include_router(pressure_test.router, prefix=settings.API_V1_STR)
app.include_router(dingtalk.router, prefix=settings.API_V1_STR)

@app.get("/")
def root():
    return {
        "message": "PLM-ERP-MES 智能制造一体化服务已启动",
        "docs": "/docs",
        "version": "1.0.0"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main.py:app", host="0.0.0.0", port=8000, reload=True)
