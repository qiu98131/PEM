from sqlalchemy import JSON, Column, String, Text

from app.models.base import BaseModel


class FormDesign(BaseModel):
    """表单设计器模型（持久化存储可视化表单的 JSON Schema 布局与控件属性）"""
    __tablename__ = "mm_base_form_design"

    form_code = Column(String(100), unique=True, index=True, nullable=False, comment="表单唯一编码，如 FORM_PLM_RD_APPLY")
    form_name = Column(String(200), nullable=False, comment="表单名称，如 PLM非标设计申请单")
    category = Column(String(50), default="PLM", nullable=False, comment="所属子系统/分类: PLM, ERP, MES, BASE")
    description = Column(Text, nullable=True, comment="表单功能描述与填报说明")
    form_schema = Column(JSON, nullable=False, default=dict, comment="表单 JSON Schema 配置（含字段列表、布局与校验规则）")
    form_type = Column(String(50), default="DYNAMIC", nullable=False, comment="表单类型: DYNAMIC(动态渲染), CODEGEN(生成代码), SYSTEM(系统预置)")
    version = Column(String(20), default="V1.0", nullable=False, comment="表单版本号")
    status = Column(String(20), default="DRAFT", nullable=False, comment="状态: DRAFT(草稿), PUBLISHED(已发布), ARCHIVED(已归档)")
    icon = Column(String(50), default="Document", nullable=True, comment="表单图标")


class FormDataRecord(BaseModel):
    """动态表单填报数据收集实例表"""
    __tablename__ = "mm_base_form_data"

    form_id = Column(String(50), index=True, nullable=False, comment="关联的表单设计ID")
    form_code = Column(String(100), index=True, nullable=False, comment="表单编码快照")
    form_name = Column(String(200), nullable=True, comment="表单名称快照")
    form_data = Column(JSON, nullable=False, default=dict, comment="填报的 JSON 格式表单实体数据")
    submitter_name = Column(String(100), nullable=True, comment="填报人姓名")
    submitter_dept = Column(String(100), nullable=True, comment="填报人部门")
    version = Column(String(20), default="V1.0", nullable=False, comment="填报时使用的表单版本")
    status = Column(String(20), default="SUBMITTED", nullable=False, comment="实例状态: SUBMITTED(已提交), APPROVED(已通过), REJECTED(已驳回)")
