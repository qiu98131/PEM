from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class DictionaryType(BaseModel):
    """字典分类与类型定义表（支持树形多层级分类）"""
    __tablename__ = "mm_base_dictionary_type"

    parent_id = Column(BigInteger, ForeignKey("mm_base_dictionary_type.id", ondelete="CASCADE"), nullable=True, index=True, comment="父级分类ID")
    name = Column(String(100), nullable=False, comment="字典类型/分类名称")
    code = Column(String(100), unique=True, index=True, nullable=False, comment="字典类型唯一编码，如 sys_gender")
    is_tree = Column(Boolean, default=False, nullable=False, comment="是否树形层级字典")
    sort_order = Column(Integer, default=0, nullable=False, comment="排序号")
    status = Column(Integer, default=1, nullable=False, comment="状态: 1启用 0停用")
    notes = Column(Text, nullable=True, comment="备注说明")

    # 树形自关联
    parent = relationship("DictionaryType", remote_side="DictionaryType.id", backref="children")
    # 字典数据项关联
    data_items = relationship("DictionaryData", back_populates="dictionary_type", cascade="all, delete-orphan", order_by="DictionaryData.sort_order")


class DictionaryData(BaseModel):
    """字典数据项明细表（支持键值、标签、Tag 样式颜色、默认项与多级级联）"""
    __tablename__ = "mm_base_dictionary_data"

    type_id = Column(BigInteger, ForeignKey("mm_base_dictionary_type.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属字典类型ID")
    type_code = Column(String(100), index=True, nullable=False, comment="字典类型编码")
    parent_id = Column(BigInteger, ForeignKey("mm_base_dictionary_data.id", ondelete="CASCADE"), nullable=True, index=True, comment="父级字典项ID")
    label = Column(String(100), nullable=False, comment="字典项显示文本")
    value = Column(String(100), nullable=False, comment="字典项存储键值")
    css_tag = Column(String(50), nullable=True, default="default", comment="Tag标签样式(primary, success, warning, danger, info)")
    sort_order = Column(Integer, default=0, nullable=False, comment="排序号")
    status = Column(Integer, default=1, nullable=False, comment="状态: 1启用 0停用")
    is_default = Column(Boolean, default=False, nullable=False, comment="是否默认值")
    notes = Column(Text, nullable=True, comment="备注说明")

    # 关联
    dictionary_type = relationship("DictionaryType", back_populates="data_items")
    parent = relationship("DictionaryData", remote_side="DictionaryData.id", backref="children")
