from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


# ==================== 1. 基准数据类型 ====================
class BaseDataTypeBase(BaseModel):
    code: str
    name: str
    pg_type: str
    length_required: Optional[bool] = False
    precision_required: Optional[bool] = False
    default_length: Optional[int] = None
    default_precision: Optional[int] = None
    is_system: Optional[bool] = True
    sort_order: Optional[int] = 0
    status: Optional[int] = 1
    notes: Optional[str] = None

class BaseDataTypeCreate(BaseDataTypeBase):
    pass

class BaseDataTypeUpdate(BaseModel):
    name: Optional[str] = None
    pg_type: Optional[str] = None
    length_required: Optional[bool] = None
    precision_required: Optional[bool] = None
    default_length: Optional[int] = None
    default_precision: Optional[int] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None
    notes: Optional[str] = None

class BaseDataTypeOut(BaseDataTypeBase):
    id: int
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ==================== 2. 控件映射 ====================
class WidgetMappingBase(BaseModel):
    data_type_code: str
    widget_type: str
    widget_name: str
    default_config: Optional[Dict[str, Any]] = None
    is_default: Optional[bool] = True
    sort_order: Optional[int] = 0

class WidgetMappingCreate(WidgetMappingBase):
    pass

class WidgetMappingUpdate(BaseModel):
    widget_type: Optional[str] = None
    widget_name: Optional[str] = None
    default_config: Optional[Dict[str, Any]] = None
    is_default: Optional[bool] = None
    sort_order: Optional[int] = None

class WidgetMappingOut(WidgetMappingBase):
    id: int
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ==================== 3. 基准标准字段 ====================
class StandardFieldBase(BaseModel):
    field_name: str
    field_comment: str
    data_type_code: str
    length: Optional[int] = None
    precision: Optional[int] = None
    is_primary: Optional[bool] = False
    is_nullable: Optional[bool] = True
    default_value: Optional[str] = None
    is_system: Optional[bool] = True
    sort_order: Optional[int] = 0

class StandardFieldCreate(StandardFieldBase):
    pass

class StandardFieldUpdate(BaseModel):
    field_comment: Optional[str] = None
    data_type_code: Optional[str] = None
    length: Optional[int] = None
    precision: Optional[int] = None
    is_primary: Optional[bool] = None
    is_nullable: Optional[bool] = None
    default_value: Optional[str] = None
    sort_order: Optional[int] = None

class StandardFieldOut(StandardFieldBase):
    id: int
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)


# ==================== 4. 数据源连接 ====================
class DataSourceBase(BaseModel):
    name: str
    code: str
    db_type: Optional[str] = "POSTGRESQL"
    host: Optional[str] = "localhost"
    port: Optional[int] = 5432
    database_name: str
    username: str
    password: Optional[str] = None
    is_default: Optional[bool] = False
    status: Optional[int] = 1
    description: Optional[str] = None

class DataSourceCreate(DataSourceBase):
    pass

class DataSourceUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    is_default: Optional[bool] = None
    status: Optional[int] = None
    description: Optional[str] = None

class DataSourceOut(DataSourceBase):
    id: int
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

class DataSourceTestRequest(BaseModel):
    host: str
    port: int = 5432
    database_name: str
    username: str
    password: str

class DataSourceTestResult(BaseModel):
    success: bool
    message: str
    version: Optional[str] = None


# ==================== 5. 数据库主库信息 ====================
class DatabaseInfoOut(BaseModel):
    db_type: str = "PostgreSQL"
    version: str
    current_database: str
    current_user: str
    encoding: str
    collate: str
    total_tables: int
    database_size: str
    status: str = "Connected"


class TableColumnInfo(BaseModel):
    name: str
    comment: Optional[str] = ""
    pg_type: Optional[str] = "varchar"
    base_type: Optional[str] = "varchar"
    length: Optional[int] = None
    precision: Optional[int] = None
    is_primary: Optional[bool] = False
    is_auto_increment: Optional[bool] = False
    is_nullable: Optional[bool] = True
    default_value: Optional[str] = None

class TableInfoOut(BaseModel):
    table_name: str
    comment: Optional[str] = ""
    rows_count: Optional[int] = 0
    size_str: Optional[str] = "0 KB"
    columns: List[TableColumnInfo] = []

class TableCreateRequest(BaseModel):
    table_name: str
    comment: str
    columns: List[TableColumnInfo]

class TableUpdateRequest(BaseModel):
    comment: Optional[str] = ""
    columns: List[TableColumnInfo]

class TableDataResult(BaseModel):
    table_name: str
    columns: List[str]
    items: List[Dict[str, Any]]
    total: int
    page: int
    size: int


# ==================== 7. 数据集 ====================
class DatasetBase(BaseModel):
    name: str
    code: str
    data_source_id: int
    sql_script: str
    params_config: Optional[List[Dict[str, Any]]] = []
    fields_config: Optional[List[Dict[str, Any]]] = []
    description: Optional[str] = None
    status: Optional[int] = 1

class DatasetCreate(DatasetBase):
    pass

class DatasetUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    data_source_id: Optional[int] = None
    sql_script: Optional[str] = None
    params_config: Optional[List[Dict[str, Any]]] = None
    fields_config: Optional[List[Dict[str, Any]]] = None
    description: Optional[str] = None
    status: Optional[int] = None

class DatasetOut(DatasetBase):
    id: int
    data_source_name: Optional[str] = None
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

class DatasetExecuteRequest(BaseModel):
    sql_script: str
    params: Optional[Dict[str, Any]] = {}
    data_source_id: Optional[int] = None

class DatasetExecuteResult(BaseModel):
    columns: List[str]
    items: List[Dict[str, Any]]
    total: int
    cost_ms: float


# ==================== 8. 低代码数据服务 API ====================
class DataServiceApiBase(BaseModel):
    name: str
    code: str
    path: str
    method: Optional[str] = "GET"
    dataset_id: int
    auth_type: Optional[str] = "JWT"
    rate_limit: Optional[int] = 100
    status: Optional[int] = 1
    description: Optional[str] = None

class DataServiceApiCreate(DataServiceApiBase):
    pass

class DataServiceApiUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    path: Optional[str] = None
    method: Optional[str] = None
    dataset_id: Optional[int] = None
    auth_type: Optional[str] = None
    rate_limit: Optional[int] = None
    status: Optional[int] = None
    description: Optional[str] = None

class DataServiceApiOut(DataServiceApiBase):
    id: int
    dataset_name: Optional[str] = None
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)
