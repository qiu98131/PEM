from sqlalchemy import JSON, Column, String, Text

from app.models.base import BaseModel


class CodegenConfig(BaseModel):
    """代码生成配置表（持久化存储表配置、字段映射与生成参数）"""
    __tablename__ = "mm_base_codegen_config"

    table_name = Column(String(100), unique=True, index=True, nullable=False, comment="物理数据表名，如 mm_plm_material_category")
    table_comment = Column(String(200), nullable=True, comment="表描述/业务名称")
    subsystem = Column(String(50), default="plm", nullable=False, comment="所属子系统: base, plm, erp, mes")
    module_name = Column(String(50), nullable=False, comment="模块名称，如 material_category")
    business_name = Column(String(100), nullable=False, comment="业务名称中文，如 物料分类")
    class_name = Column(String(100), nullable=False, comment="Python/TS 类名，如 MaterialCategory")
    author = Column(String(50), default="Antigravity", nullable=False, comment="开发者签名")
    route_path = Column(String(100), nullable=False, comment="前端路由/后端API路径，如 /material-categories")
    permission_prefix = Column(String(100), nullable=False, comment="权限前缀，如 plm:material_category")
    field_configs = Column(JSON, nullable=False, default=list, comment="字段元数据与控件映射配置列表")
    notes = Column(Text, nullable=True, comment="备注说明")
