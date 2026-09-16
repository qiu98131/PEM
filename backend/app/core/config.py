import os
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "PLM-ERP-MES 智能制造一体化平台"
    API_V1_STR: str = "/api/v1"
    FRONTEND_BASE_URL: str = "http://192.168.0.2:3000"

    # 核心安全与鉴权密钥 (必须由环境变量或 .env 提供，无默认值，缺失即启动失败)
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # 钉钉企业通讯录与免登凭证 (必须由环境变量或 .env 提供，无默认值，缺失即启动失败)
    DINGTALK_APP_KEY: str
    DINGTALK_APP_SECRET: str
    DINGTALK_AGENT_ID: str
    DINGTALK_CORP_ID: str

    # 核心关系型数据库连接串 (技术栈锁定 PostgreSQL 16，必须由环境变量提供，无默认值，严禁 SQLite 默认值)
    DATABASE_URL: str

    # 跨域设置
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    # 开发阶段权限全开模式：开发联调期间所有用户享有全量菜单、所有按钮及全部接口操作权限
    DEV_OPEN_ALL_PERMISSIONS: bool = True

    # 根目录与物理文件上传目录
    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    UPLOAD_DIR: str = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "uploads")

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("DATABASE_URL 环境变量不能为空")
        clean_url = v.strip()
        if "sqlite" in clean_url.lower():
            raise ValueError("技术栈已锁定为 PostgreSQL 16 及以上，严禁使用 SQLite 作为数据库连接！")
        if not (clean_url.startswith("postgresql://") or clean_url.startswith("postgresql+psycopg2://") or clean_url.startswith("postgres://")):
            raise ValueError("DATABASE_URL 必须为合法的 PostgreSQL 连接串格式")
        return clean_url

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("SECRET_KEY 环境变量不能为空")
        clean_key = v.strip()
        if len(clean_key) < 32:
            raise ValueError("SECRET_KEY 长度至少为 32 个字符以保证 JWT 加密强度")
        return clean_key

    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(os.path.join(settings.UPLOAD_DIR, "documents"), exist_ok=True)
