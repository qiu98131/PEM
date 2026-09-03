from sqlalchemy import JSON, BigInteger, Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class BaseDataType(BaseModel):
    """基准数据类型（与 PostgreSQL 物理类型映射）"""
    __tablename__ = "mm_base_data_type"

    code = Column(String(50), unique=True, index=True, nullable=False, comment="基准数据类型标识: int, float, decimal, datetime, varchar, text, bigint, boolean, jsonb")
    name = Column(String(100), nullable=False, comment="类型描述: 整型, 浮点型, 小数类型, 日期类型, 字符串, 文本, 长整形, 布尔型, JSON对象")
    pg_type = Column(String(50), nullable=False, comment="对应 PostgreSQL 物理类型: INTEGER, DOUBLE PRECISION, NUMERIC, TIMESTAMP, VARCHAR, TEXT, BIGINT, BOOLEAN, JSONB")
    length_required = Column(Boolean, default=False, comment="是否需要指定长度")
    precision_required = Column(Boolean, default=False, comment="是否需要指定精度")
    default_length = Column(Integer, nullable=True, comment="默认长度")
    default_precision = Column(Integer, nullable=True, comment="默认精度")
    is_system = Column(Boolean, default=True, comment="是否系统内置")
    sort_order = Column(Integer, default=0, comment="排序号")
    status = Column(Integer, default=1, comment="状态: 1启用 0禁用")
    notes = Column(Text, nullable=True, comment="说明备注")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")


class WidgetMapping(BaseModel):
    """控件映射（基准数据类型与前端表单组件默认绑定规则）"""
    __tablename__ = "mm_base_widget_mapping"

    data_type_code = Column(String(50), nullable=False, index=True, comment="基准数据类型代码")
    widget_type = Column(String(50), nullable=False, comment="推荐控件: input, input_number, textarea, select, date_picker, switch, json_editor, upload")
    widget_name = Column(String(100), nullable=False, comment="控件名称: 单行文本框, 数字输入框, 多行文本, 下拉选择, 日期选择器, 开关组件, JSON编辑器")
    default_config = Column(JSON, nullable=True, comment="默认控件属性与行为配置")
    is_default = Column(Boolean, default=True, comment="是否默认控件")
    sort_order = Column(Integer, default=0, comment="排序号")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")


class StandardField(BaseModel):
    """基准标准字段管理（系统规范统一标准审计字段）"""
    __tablename__ = "mm_base_standard_field"

    field_name = Column(String(50), unique=True, index=True, nullable=False, comment="字段名: id, created_at, updated_at, created_by, updated_by, is_deleted, status, version, notes")
    field_comment = Column(String(100), nullable=False, comment="字段说明: 主键ID, 创建时间, 更新时间, 创建人, 更新人, 软删除标记, 状态, 乐观锁版本号, 备注说明")
    data_type_code = Column(String(50), nullable=False, comment="基准数据类型")
    length = Column(Integer, nullable=True, comment="字段长度")
    precision = Column(Integer, nullable=True, comment="精度")
    is_primary = Column(Boolean, default=False, comment="是否主键")
    is_nullable = Column(Boolean, default=True, comment="是否允许为空")
    default_value = Column(String(100), nullable=True, comment="默认值")
    is_system = Column(Boolean, default=True, comment="是否系统规范保留字段")
    sort_order = Column(Integer, default=0, comment="排序号")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")


class DataSource(BaseModel):
    """数据源连接管理（支持主库与外部 PostgreSQL 连接）"""
    __tablename__ = "mm_base_data_source"

    name = Column(String(100), nullable=False, comment="数据源名称")
    code = Column(String(50), unique=True, index=True, nullable=False, comment="数据源标识编码")
    db_type = Column(String(30), default="POSTGRESQL", comment="数据库类型: POSTGRESQL")
    host = Column(String(100), default="localhost", comment="数据库地址")
    port = Column(Integer, default=5432, comment="端口号")
    database_name = Column(String(100), nullable=False, comment="数据库名称")
    username = Column(String(100), nullable=False, comment="数据库用户名")
    password = Column(String(200), nullable=True, comment="数据库密码")
    is_default = Column(Boolean, default=False, comment="是否默认本地系统主库")
    status = Column(Integer, default=1, comment="状态: 1正常 0异常")
    description = Column(String(255), nullable=True, comment="连接说明")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")

    datasets = relationship("Dataset", back_populates="data_source", cascade="all, delete-orphan")


class Dataset(BaseModel):
    """数据集管理（可视化 SQL 查询引擎与动态数据视图）"""
    __tablename__ = "mm_base_dataset"

    name = Column(String(100), nullable=False, comment="数据集名称")
    code = Column(String(50), unique=True, index=True, nullable=False, comment="数据集唯一编码")
    data_source_id = Column(BigInteger, ForeignKey("mm_base_data_source.id", ondelete="CASCADE"), nullable=False, index=True, comment="关联数据源ID")
    sql_script = Column(Text, nullable=False, comment="SQL 查询语句")
    params_config = Column(JSON, nullable=True, comment="动态参数配置: [{name, type, default, desc}]")
    fields_config = Column(JSON, nullable=True, comment="抽取字段元数据配置: [{field, title, type}]")
    description = Column(String(255), nullable=True, comment="数据集说明")
    status = Column(Integer, default=1, comment="状态: 1启用 0禁用")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")

    data_source = relationship("DataSource", back_populates="datasets")
    data_services = relationship("DataServiceApi", back_populates="dataset", cascade="all, delete-orphan")


class DataServiceApi(BaseModel):
    """低代码数据服务（将数据集一键发布为标准 RESTful API 接口）"""
    __tablename__ = "mm_base_data_service"

    name = Column(String(100), nullable=False, comment="接口服务名称")
    code = Column(String(50), unique=True, index=True, nullable=False, comment="接口编码")
    path = Column(String(200), unique=True, index=True, nullable=False, comment="API 访问路径，如 /api/v1/data-service/pressure-stats")
    method = Column(String(10), default="GET", comment="HTTP 方法: GET, POST")
    dataset_id = Column(BigInteger, ForeignKey("mm_base_dataset.id", ondelete="CASCADE"), nullable=False, index=True, comment="关联数据集ID")
    auth_type = Column(String(20), default="JWT", comment="鉴权类型: JWT, PUBLIC, APP_KEY")
    rate_limit = Column(Integer, default=100, comment="每分钟限流次数")
    status = Column(Integer, default=1, comment="状态: 1已发布 0已停用")
    description = Column(String(255), nullable=True, comment="接口文档与调用说明")
    is_deleted = Column(Boolean, default=False, comment="软删除标记")

    dataset = relationship("Dataset", back_populates="data_services")
