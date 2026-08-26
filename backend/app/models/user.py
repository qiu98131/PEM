from sqlalchemy import Column, String, Boolean
from app.models.base import BaseModel

class User(BaseModel):
    __tablename__ = "users"

    username = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(50), nullable=False)
    dingtalk_userid = Column(String(100), unique=True, index=True, nullable=True)
    avatar = Column(String(255), nullable=True)
    mobile = Column(String(20), nullable=True)
    department = Column(String(100), nullable=True)
    role = Column(String(50), default="OPERATOR") # ADMIN, ENGINEER, OPERATOR, QC, SALES
    hashed_password = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
