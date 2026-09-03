from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Permission(BaseModel):
    """系统权限资源（支持目录DIR、菜单MENU、按钮BUTTON、API接口）"""
    __tablename__ = "mm_base_permission"

    parent_id = Column(BigInteger, ForeignKey("mm_base_permission.id", ondelete="CASCADE"), nullable=True, index=True, comment="父权限ID")
    name = Column(String(100), nullable=False, comment="权限/菜单名称")
    code = Column(String(100), unique=True, index=True, nullable=False, comment="权限标识符，如 system:user:add")
    type = Column(String(20), default="MENU", comment="类型: DIR(目录), MENU(菜单), BUTTON(按钮操作点), API(接口)")
    path = Column(String(200), nullable=True, comment="路由路径")
    component = Column(String(200), nullable=True, comment="前端组件名/路径")
    icon = Column(String(50), nullable=True, comment="图标")
    sort_order = Column(Integer, default=0, comment="排序号")
    status = Column(Integer, default=1, comment="状态: 1启用 0禁用")
    notes = Column(Text, nullable=True, comment="备注说明")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")

    # 树形自关联
    parent = relationship("Permission", remote_side="Permission.id", backref="children")
    # 角色关联
    role_permissions = relationship("RolePermission", back_populates="permission", cascade="all, delete-orphan")


class RolePermission(BaseModel):
    """角色与权限多对多关联"""
    __tablename__ = "mm_base_role_permission"

    role_id = Column(BigInteger, ForeignKey("mm_base_role.id", ondelete="CASCADE"), nullable=False, index=True)
    permission_id = Column(BigInteger, ForeignKey("mm_base_permission.id", ondelete="CASCADE"), nullable=False, index=True)

    role = relationship("Role", back_populates="role_permissions")
    permission = relationship("Permission", back_populates="role_permissions")


class RoleDept(BaseModel):
    """角色自定义数据权限部门范围"""
    __tablename__ = "mm_base_role_dept"

    role_id = Column(BigInteger, ForeignKey("mm_base_role.id", ondelete="CASCADE"), nullable=False, index=True)
    dept_id = Column(BigInteger, ForeignKey("mm_base_organize.id", ondelete="CASCADE"), nullable=False, index=True)

    role = relationship("Role", back_populates="role_depts")
    organize = relationship("Organize")
