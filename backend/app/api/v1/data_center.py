from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.exceptions import BasePlatformException
from app.core.response import success_response
from app.models.user import User
from app.schemas.data_center import (
    BaseDataTypeCreate,
    BaseDataTypeUpdate,
    DataServiceApiCreate,
    DataServiceApiUpdate,
    DatasetCreate,
    DatasetExecuteRequest,
    DatasetUpdate,
    DataSourceCreate,
    DataSourceTestRequest,
    DataSourceUpdate,
    StandardFieldCreate,
    StandardFieldUpdate,
    TableCreateRequest,
    TableUpdateRequest,
    WidgetMappingCreate,
    WidgetMappingUpdate,
)
from app.services.data_center_service import data_center_service

router = APIRouter(prefix="/data-center", tags=["数据中心 (Data Center)"])

# ==================== 1. 基准数据类型 ====================
@router.get("/data-types", summary="获取基准数据类型")
def get_data_types(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取所有基准数据类型列表"""
    data = data_center_service.get_data_types(db)
    return success_response(data=data)

@router.post("/data-types", summary="新建基准数据类型")
def create_data_type(
    data: BaseDataTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """新建基准数据类型"""
    try:
        res = data_center_service.create_data_type(db, data)
        return success_response(data=res, msg="基准数据类型创建成功")
    except ValueError as e:
        raise BasePlatformException(10020, str(e))

@router.put("/data-types/{dt_id}", summary="更新基准数据类型")
def update_data_type(
    dt_id: int,
    data: BaseDataTypeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """更新基准数据类型"""
    try:
        res = data_center_service.update_data_type(db, dt_id, data)
        return success_response(data=res, msg="基准数据类型更新成功")
    except ValueError as e:
        raise BasePlatformException(10021, str(e))

@router.delete("/data-types/{dt_id}", summary="删除基准数据类型")
def delete_data_type(
    dt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """删除基准数据类型"""
    try:
        data_center_service.delete_data_type(db, dt_id)
        return success_response(msg="基准数据类型已删除")
    except ValueError as e:
        raise BasePlatformException(10022, str(e))


# ==================== 2. 控件映射 ====================
@router.get("/widget-mappings", summary="获取控件映射列表")
def get_widget_mappings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取所有数据类型控件映射列表"""
    data = data_center_service.get_widget_mappings(db)
    return success_response(data=data)

@router.post("/widget-mappings", summary="创建控件映射")
def create_widget_mapping(
    data: WidgetMappingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """创建控件映射"""
    try:
        res = data_center_service.create_widget_mapping(db, data)
        return success_response(data=res, msg="控件映射创建成功")
    except ValueError as e:
        raise BasePlatformException(10023, str(e))

@router.put("/widget-mappings/{wm_id}", summary="更新控件映射")
def update_widget_mapping(
    wm_id: int,
    data: WidgetMappingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """更新控件映射"""
    try:
        res = data_center_service.update_widget_mapping(db, wm_id, data)
        return success_response(data=res, msg="控件映射更新成功")
    except ValueError as e:
        raise BasePlatformException(10024, str(e))

@router.delete("/widget-mappings/{wm_id}", summary="删除控件映射")
def delete_widget_mapping(
    wm_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """删除控件映射"""
    try:
        data_center_service.delete_widget_mapping(db, wm_id)
        return success_response(msg="控件映射已删除")
    except ValueError as e:
        raise BasePlatformException(10025, str(e))


# ==================== 3. 数据库管理 ====================
@router.get("/database-info", summary="获取数据库信息")
def get_database_info(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取系统主库 PostgreSQL 运行环境与元数据信息"""
    data = data_center_service.get_database_info(db)
    return success_response(data=data)


# ==================== 4. 基准标准字段管理 ====================
@router.get("/standard-fields", summary="获取标准字段列表")
def get_standard_fields(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取企业基准标准字段列表"""
    data = data_center_service.get_standard_fields(db)
    return success_response(data=data)

@router.post("/standard-fields", summary="创建标准字段")
def create_standard_field(
    data: StandardFieldCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """创建基准标准字段"""
    try:
        res = data_center_service.create_standard_field(db, data)
        return success_response(data=res, msg="标准字段创建成功")
    except ValueError as e:
        raise BasePlatformException(10026, str(e))

@router.put("/standard-fields/{sf_id}", summary="更新标准字段")
def update_standard_field(
    sf_id: int,
    data: StandardFieldUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """更新基准标准字段"""
    try:
        res = data_center_service.update_standard_field(db, sf_id, data)
        return success_response(data=res, msg="标准字段更新成功")
    except ValueError as e:
        raise BasePlatformException(10027, str(e))

@router.delete("/standard-fields/{sf_id}", summary="删除标准字段")
def delete_standard_field(
    sf_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """删除基准标准字段"""
    try:
        data_center_service.delete_standard_field(db, sf_id)
        return success_response(msg="基准标准字段已删除")
    except ValueError as e:
        raise BasePlatformException(10028, str(e))


# ==================== 5. 数据连接 (多数据源) ====================
@router.get("/data-sources", summary="获取数据源列表")
def get_data_sources(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取所有数据源连接列表"""
    data = data_center_service.get_data_sources(db)
    return success_response(data=data)

@router.post("/data-sources", summary="创建数据源连接")
def create_data_source(
    data: DataSourceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """新建数据源连接配置"""
    try:
        res = data_center_service.create_data_source(db, data)
        return success_response(data=res, msg="数据源连接创建成功")
    except ValueError as e:
        raise BasePlatformException(10029, str(e))

@router.put("/data-sources/{ds_id}", summary="更新数据源连接")
def update_data_source(
    ds_id: int,
    data: DataSourceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """更新数据源连接配置"""
    try:
        res = data_center_service.update_data_source(db, ds_id, data)
        return success_response(data=res, msg="数据源连接更新成功")
    except ValueError as e:
        raise BasePlatformException(10030, str(e))

@router.delete("/data-sources/{ds_id}", summary="删除数据源连接")
def delete_data_source(
    ds_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """删除数据源连接配置"""
    try:
        data_center_service.delete_data_source(db, ds_id)
        return success_response(msg="数据源连接已删除")
    except ValueError as e:
        raise BasePlatformException(10031, str(e))

@router.post("/data-sources/test-connect", summary="测试数据源连通性")
def test_data_source_connect(
    data: DataSourceTestRequest,
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """测试多数据源连通性"""
    res = data_center_service.test_connection(data)
    return success_response(data=res)


# ==================== 6. 数据表设计管理 ====================
@router.get("/tables", summary="获取物理表列表")
def get_tables(
    keyword: Optional[str] = Query(None, description="搜索表名或描述"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取 PostgreSQL 当前物理数据库中所有业务表列表及中文注释"""
    data = data_center_service.get_tables(db, keyword)
    return success_response(data=data)

@router.get("/tables/{table_name}/columns", summary="获取表字段结构")
def get_table_columns(
    table_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取指定物理表的所有列字段元数据详情与主键标识"""
    data = data_center_service.get_table_columns(db, table_name)
    return success_response(data=data)

@router.post("/tables", summary="新建物理数据表")
def create_table(
    req: TableCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """在线通过 DDL 创建物理数据表并自动添加主键与注释"""
    try:
        data_center_service.create_table(db, req)
        return success_response(msg=f"数据表 [{req.table_name}] 已成功创建！")
    except ValueError as e:
        raise BasePlatformException(10032, str(e))

@router.put("/tables/{table_name}", summary="修改物理数据表结构")
def update_table(
    table_name: str,
    req: TableUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """在线增量修改表结构（支持添加新字段、修改注释、变更字段类型等）"""
    try:
        data_center_service.update_table(db, table_name, req)
        return success_response(msg=f"数据表 [{table_name}] 结构已成功更新！")
    except ValueError as e:
        raise BasePlatformException(10033, str(e))

@router.delete("/tables/{table_name}", summary="安全下线/移入回收站数据表")
def recycle_table(
    table_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """安全下线物理数据表：重命名移入回收站归档（严禁物理 DROP CASCADE，防止不可逆破坏）"""
    try:
        recycle_name = data_center_service.recycle_table(db, table_name)
        return success_response(data={"recycle_table_name": recycle_name}, msg=f"数据表 [{table_name}] 已安全下线并移入回收站归档 [{recycle_name}]！")
    except ValueError as e:
        raise BasePlatformException(10034, str(e))


@router.get("/tables/{table_name}/data", summary="查看物理表数据")
def get_table_data(
    table_name: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """在线分页预览指定物理表中的真实业务数据"""
    try:
        data = data_center_service.get_table_data_page(db, table_name, page, size)
        return success_response(data=data)
    except ValueError as e:
        raise BasePlatformException(10035, str(e))


# ==================== 7. 数据集与 SQL 建模 ====================
@router.get("/datasets", summary="获取数据集列表")
def get_datasets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取所有数据集列表"""
    data = data_center_service.get_datasets(db)
    return success_response(data=data)

@router.post("/datasets", summary="新建数据集")
def create_dataset(
    data: DatasetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """新建数据集"""
    try:
        res = data_center_service.create_dataset(db, data)
        return success_response(data=res, msg="数据集创建成功")
    except ValueError as e:
        raise BasePlatformException(10034, str(e))

@router.put("/datasets/{ds_id}", summary="更新数据集")
def update_dataset(
    ds_id: int,
    data: DatasetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """更新数据集"""
    try:
        res = data_center_service.update_dataset(db, ds_id, data)
        return success_response(data=res, msg="数据集更新成功")
    except ValueError as e:
        raise BasePlatformException(10035, str(e))

@router.delete("/datasets/{ds_id}", summary="删除数据集")
def delete_dataset(
    ds_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """删除数据集"""
    try:
        data_center_service.delete_dataset(db, ds_id)
        return success_response(msg="数据集已删除")
    except ValueError as e:
        raise BasePlatformException(10036, str(e))

@router.post("/datasets/execute-sql", summary="执行数据集 SQL")
def execute_dataset_sql(
    req: DatasetExecuteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """调试与执行数据集 SQL 脚本"""
    try:
        res = data_center_service.execute_dataset_sql(db, req)
        return success_response(data=res)
    except ValueError as e:
        raise BasePlatformException(10037, str(e))


# ==================== 8. 低代码数据服务 (RESTful API) ====================
@router.get("/services", summary="获取数据服务接口列表")
def get_data_services(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:view"))
):
    """获取所有低代码数据服务接口"""
    data = data_center_service.get_data_services(db)
    return success_response(data=data)

@router.post("/services", summary="创建数据服务接口")
def create_data_service(
    data: DataServiceApiCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """发布低代码数据服务接口"""
    try:
        res = data_center_service.create_data_service(db, data)
        return success_response(data=res, msg="数据服务接口创建成功")
    except ValueError as e:
        raise BasePlatformException(10038, str(e))

@router.put("/services/{service_id}", summary="更新数据服务接口")
def update_data_service(
    service_id: int,
    data: DataServiceApiUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """更新低代码数据服务接口"""
    try:
        res = data_center_service.update_data_service(db, service_id, data)
        return success_response(data=res, msg="数据服务接口更新成功")
    except ValueError as e:
        raise BasePlatformException(10039, str(e))

@router.delete("/services/{service_id}", summary="删除数据服务接口")
def delete_data_service(
    service_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:datacenter:manage"))
):
    """下架/删除低代码数据服务接口"""
    try:
        data_center_service.delete_data_service(db, service_id)
        return success_response(msg="数据服务接口已删除")
    except ValueError as e:
        raise BasePlatformException(10040, str(e))

@router.get("/services/dynamic-execute/{service_code}", summary="动态调用数据服务接口")
def dynamic_execute_service(
    service_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """动态调用发布的低代码数据服务"""
    try:
        res = data_center_service.execute_dynamic_service(db, service_code)
        return success_response(data=res)
    except ValueError as e:
        raise BasePlatformException(10041, str(e))
