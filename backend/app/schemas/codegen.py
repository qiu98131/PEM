from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class ColumnConfig(BaseModel):
    column_name: str
    column_type: str
    comment: Optional[str] = ""
    is_primary: Optional[bool] = False
    is_nullable: Optional[bool] = True
    is_custom_column: Optional[bool] = True
    py_type: Optional[str] = "str"
    py_type_annotation: Optional[str] = "Optional[str]"
    sa_type: Optional[str] = "String(100)"
    ts_type: Optional[str] = "string"
    default_value_repr: Optional[str] = "None"
    widget_type: Optional[str] = "input" # input, input_number, textarea, select, switch, date_picker
    dict_code: Optional[str] = None
    is_list_display: Optional[bool] = True
    is_form_field: Optional[bool] = True
    is_form_required: Optional[bool] = False
    is_query_field: Optional[bool] = False
    query_mode: Optional[str] = "eq" # eq, like, between
    col_width: Optional[int] = 140

    model_config = ConfigDict(extra="ignore")


class TableMetaOut(BaseModel):
    table_name: str
    table_comment: Optional[str] = ""
    subsystem: str = "plm"
    module_name: str
    business_name: str
    class_name: str
    route_path: str
    permission_prefix: str
    author: str = "Antigravity"
    columns: List[ColumnConfig] = []


class CodegenGenerateRequest(BaseModel):
    table_name: str
    subsystem: str
    module_name: str
    business_name: str
    class_name: str
    author: str = "Antigravity"
    route_path: str
    permission_prefix: str
    columns: List[ColumnConfig]

    model_config = ConfigDict(extra="ignore")


class CodegenPreviewResult(BaseModel):
    files: Dict[str, str] # filename -> code content


class CodegenApplyResult(BaseModel):
    written_files: List[str]
    skipped_files: List[str] = []
    msg: str
