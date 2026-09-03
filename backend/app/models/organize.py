from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Organize(BaseModel):
    """组织架构（支持多级公司、分公司、部门、车间）"""
    __tablename__ = "mm_base_organize"

    parent_id = Column(BigInteger, ForeignKey("mm_base_organize.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(100), nullable=False, comment="组织名称")
    code = Column(String(50), unique=True, index=True, nullable=False, comment="组织编码")
    category = Column(String(30), default="DEPARTMENT", comment="类型: COMPANY(公司), DEPARTMENT(部门), WORKSHOP(车间)")
    manager_name = Column(String(50), nullable=True, comment="负责人姓名")
    manager_id = Column(BigInteger, nullable=True, comment="负责人用户ID")
    sort_order = Column(Integer, default=0, comment="排序号")
    dingtalk_dept_id = Column(String(50), nullable=True, index=True, comment="关联钉钉部门ID")
    dingtalk_parent_id = Column(String(50), nullable=True, comment="关联钉钉父部门ID")
    status = Column(Integer, default=1, comment="状态: 1启用 0禁用")
    notes = Column(Text, nullable=True, comment="备注说明")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")

    # 树形自关联
    parent = relationship("Organize", remote_side="Organize.id", backref="children")
    # 关联岗位
    positions = relationship("Position", back_populates="organize", cascade="all, delete-orphan")
    # 关联用户
    users = relationship("User", back_populates="organize")


class Position(BaseModel):
    """岗位管理"""
    __tablename__ = "mm_base_position"

    organize_id = Column(BigInteger, ForeignKey("mm_base_organize.id", ondelete="SET NULL"), nullable=True, index=True, comment="所属组织/部门")
    name = Column(String(100), nullable=False, comment="岗位名称")
    code = Column(String(50), unique=True, index=True, nullable=False, comment="岗位编码")
    category = Column(String(50), default="技术类", comment="岗位分类: 高管类, 技术类, 生产类, 质检类, 销售类, 职能类")
    sort_order = Column(Integer, default=0, comment="排序号")
    status = Column(Integer, default=1, comment="状态: 1启用 0禁用")
    notes = Column(Text, nullable=True, comment="备注说明")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")

    # 关联组织
    organize = relationship("Organize", back_populates="positions")
    # 关联用户
    users = relationship("User", back_populates="position")


class Role(BaseModel):
    """系统角色"""
    __tablename__ = "mm_base_role"

    name = Column(String(100), nullable=False, comment="角色名称")
    code = Column(String(50), unique=True, index=True, nullable=False, comment="角色编码")
    category = Column(String(50), default="全局角色", comment="角色分类: 全局角色, 业务角色, 工位角色")
    data_scope = Column(String(30), default="ALL", comment="数据权限范围: ALL(全部), DEPT_AND_CHILD(本部门及子部门), DEPT(本部门), SELF(仅本人), CUSTOM(自定义部门)")
    description = Column(String(255), nullable=True, comment="角色描述")
    sort_order = Column(Integer, default=0, comment="排序号")
    status = Column(Integer, default=1, comment="状态: 1启用 0禁用")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")

    # 用户关联
    user_roles = relationship("UserRole", back_populates="role", cascade="all, delete-orphan")
    # 权限关联
    role_permissions = relationship("RolePermission", back_populates="role", cascade="all, delete-orphan")
    # 自定义数据权限部门关联
    role_depts = relationship("RoleDept", back_populates="role", cascade="all, delete-orphan")


class UserRole(BaseModel):
    """用户与角色多对多关联"""
    __tablename__ = "mm_base_user_role"

    user_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="CASCADE"), nullable=False, index=True)
    role_id = Column(BigInteger, ForeignKey("mm_base_role.id", ondelete="CASCADE"), nullable=False, index=True)

    role = relationship("Role", back_populates="user_roles")
    user = relationship("User", back_populates="user_roles")
