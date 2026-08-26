from sqlalchemy import Column, String, Boolean, Integer, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class User(BaseModel):
    __tablename__ = "users"

    username = Column(String(50), unique=True, index=True, nullable=False, comment="工号/账号")
    name = Column(String(50), nullable=False, comment="姓名")
    organize_id = Column(Integer, ForeignKey("mm_base_organize.id", ondelete="SET NULL"), nullable=True, index=True, comment="所属部门ID")
    position_id = Column(Integer, ForeignKey("mm_base_position.id", ondelete="SET NULL"), nullable=True, index=True, comment="所属岗位ID")
    
    dingtalk_userid = Column(String(100), unique=True, index=True, nullable=True, comment="钉钉UserID")
    dingtalk_unionid = Column(String(100), nullable=True, comment="钉钉UnionID")
    
    avatar = Column(String(255), nullable=True, comment="头像URL")
    mobile = Column(String(20), nullable=True, comment="手机号")
    email = Column(String(100), nullable=True, comment="邮箱")
    gender = Column(Integer, default=1, comment="性别: 1男 2女 0未知")
    
    department = Column(String(100), nullable=True, comment="部门文本(兼容旧数据)")
    role = Column(String(50), default="OPERATOR", comment="主角色(兼容旧业务)") # ADMIN, ENGINEER, OPERATOR, QC, SALES
    
    hashed_password = Column(String(255), nullable=True, comment="密码哈希")
    is_active = Column(Boolean, default=True, comment="是否启用")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")
    notes = Column(Text, nullable=True, comment="备注")

    # 关联关系
    organize = relationship("Organize", back_populates="users")
    position = relationship("Position", back_populates="users")
    user_roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")
