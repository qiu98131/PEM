import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "PLM-ERP-MES 智能制造一体化平台"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "your-super-secret-jwt-key-change-in-production-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # 钉钉应用配置
    DINGTALK_APP_KEY: str = "ding_app_key_placeholder"
    DINGTALK_APP_SECRET: str = "ding_app_secret_placeholder"
    DINGTALK_AGENT_ID: str = "12345678"
    DINGTALK_CORP_ID: str = "ding_corp_id_placeholder"

    # 数据库配置 (默认使用 SQLite，生产环境可改为 postgresql://user:pass@localhost/plmdb)
    DATABASE_URL: str = "sqlite:///./plm_database.db"

    # 跨域设置
    BACKEND_CORS_ORIGINS: list[str] = ["*"]

    class Config:
        case_sensitive = True
        env_file = ".env"

settings = Settings()
