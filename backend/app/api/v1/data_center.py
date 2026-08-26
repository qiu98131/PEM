from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.schemas.data_center import (
    BaseDataTypeOut, BaseDataTypeCreate, BaseDataTypeUpdate,
    WidgetMappingOut, WidgetMappingCreate, WidgetMappingUpdate,
    StandardFieldOut, StandardFieldCreate, StandardFieldUpdate,
    DataSourceOut, DataSourceCreate, DataSourceUpdate, DataSourceTestRequest, DataSourceTestResult,
    DatabaseInfoOut,
    TableInfoOut, TableColumnInfo, TableCreateRequest, TableUpdateRequest, TableDataResult,
    DatasetOut, DatasetCreate, DatasetUpdate, DatasetExecuteRequest, DatasetExecuteResult,
    DataServiceApiOut, DataServiceApiCreate, DataServiceApiUpdate
)
from app.services.data_center_service import data_center_service

router = APIRouter(prefix="/data-center", tags=["数据中心 (Data Center)"])

# ==================== 1. 基准数据类型 ====================
@router.get("/data-types", response_model=List[BaseDataTypeOut])
def get_data_types(db: Session = Depends(get_db)):
    """获取所有基准数据类型列表"""
    return data_center_service.get_data_types(db)

@router.post("/data-types", response_model=BaseDataTypeOut)
def create_data_type(data: BaseDataTypeCreate, db: Session = Depends(get_db)):
    """新建基准数据类型"""
    try:
        return data_center_service.create_data_type(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/data-types/{dt_id}", response_model=BaseDataTypeOut)
def update_data_type(dt_id: int, data: BaseDataTypeUpdate, db: Session = Depends(get_db)):
    """更新基准数据类型"""
    try:
        return data_center_service.update_data_type(db, dt_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/data-types/{dt_id}")
def delete_data_type(dt_id: int, db: Session = Depends(get_db)):
    """删除基准数据类型"""
    try:
        data_center_service.delete_data_type(db, dt_id)
        return {"code": 0, "msg": "基准数据类型已删除"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== 2. 控件映射 ====================
@router.get("/widget-mappings", response_model=List[WidgetMappingOut])
def get_widget_mappings(db: Session = Depends(get_db)):
    """获取所有数据类型控件映射列表"""
    return data_center_service.get_widget_mappings(db)

@router.post("/widget-mappings", response_model=WidgetMappingOut)
def create_widget_mapping(data: WidgetMappingCreate, db: Session = Depends(get_db)):
    """创建控件映射"""
    try:
        return data_center_service.create_widget_mapping(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/widget-mappings/{wm_id}", response_model=WidgetMappingOut)
def update_widget_mapping(wm_id: int, data: WidgetMappingUpdate, db: Session = Depends(get_db)):
    """更新控件映射"""
    try:
        return data_center_service.update_widget_mapping(db, wm_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/widget-mappings/{wm_id}")
def delete_widget_mapping(wm_id: int, db: Session = Depends(get_db)):
    """删除控件映射"""
    try:
        data_center_service.delete_widget_mapping(db, wm_id)
        return {"code": 0, "msg": "控件映射已删除"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== 3. 数据库管理 ====================
@router.get("/database-info", response_model=DatabaseInfoOut)
def get_database_info(db: Session = Depends(get_db)):
    """获取系统主库 PostgreSQL 运行环境与元数据信息"""
    return data_center_service.get_database_info(db)


# ==================== 4. 基准标准字段管理 ====================
@router.get("/standard-fields", response_model=List[StandardFieldOut])
def get_standard_fields(db: Session = Depends(get_db)):
    """获取企业基准标准字段列表"""
    return data_center_service.get_standard_fields(db)

@router.post("/standard-fields", response_model=StandardFieldOut)
def create_standard_field(data: StandardFieldCreate, db: Session = Depends(get_db)):
    """创建基准标准字段"""
    try:
        return data_center_service.create_standard_field(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/standard-fields/{sf_id}", response_model=StandardFieldOut)
def update_standard_field(sf_id: int, data: StandardFieldUpdate, db: Session = Depends(get_db)):
    """更新基准标准字段"""
    try:
        return data_center_service.update_standard_field(db, sf_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/standard-fields/{sf_id}")
def delete_standard_field(sf_id: int, db: Session = Depends(get_db)):
    """删除基准标准字段"""
    try:
        data_center_service.delete_standard_field(db, sf_id)
        return {"code": 0, "msg": "基准标准字段已删除"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== 5. 数据连接 ====================
@router.get("/data-sources", response_model=List[DataSourceOut])
def get_data_sources(db: Session = Depends(get_db)):
    """获取数据源列表"""
    return data_center_service.get_data_sources(db)

@router.post("/data-sources", response_model=DataSourceOut)
def create_data_source(data: DataSourceCreate, db: Session = Depends(get_db)):
    """创建新数据源"""
    try:
        return data_center_service.create_data_source(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/data-sources/{ds_id}", response_model=DataSourceOut)
def update_data_source(ds_id: int, data: DataSourceUpdate, db: Session = Depends(get_db)):
    """更新数据源"""
    try:
        return data_center_service.update_data_source(db, ds_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/data-sources/{ds_id}")
def delete_data_source(ds_id: int, db: Session = Depends(get_db)):
    """删除数据源"""
    try:
        data_center_service.delete_data_source(db, ds_id)
        return {"code": 0, "msg": "数据源已删除"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/data-sources/test", response_model=DataSourceTestResult)
def test_data_source(req: DataSourceTestRequest):
    """测试数据库连通性"""
    return data_center_service.test_connection(req)


# ==================== 6. 数据建模（物理表与元数据） ====================
@router.get("/tables", response_model=List[TableInfoOut])
def get_tables(keyword: Optional[str] = Query(None), db: Session = Depends(get_db)):
    """获取当前系统物理表列表（表名、行数、大小、注释）"""
    return data_center_service.get_tables(db, keyword)

@router.get("/tables/{table_name}/columns", response_model=List[TableColumnInfo])
def get_table_columns(table_name: str, db: Session = Depends(get_db)):
    """获取指定物理表的列结构元数据"""
    return data_center_service.get_table_columns(db, table_name)

@router.post("/tables")
def create_table_online(req: TableCreateRequest, db: Session = Depends(get_db)):
    """可视化在线建表"""
    try:
        data_center_service.create_table_ddl(db, req)
        return {"code": 0, "msg": f"物理数据表 [{req.table_name}] 已成功创建！"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/tables/{table_name}")
def update_table_online(table_name: str, req: TableUpdateRequest, db: Session = Depends(get_db)):
    """在线修改物理表结构与字段（增量 DDL 与注释）"""
    try:
        data_center_service.update_table_schema(db, table_name, req)
        return {"code": 0, "msg": f"物理数据表 [{table_name}] 结构已成功更新！"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/tables/{table_name}")
def drop_table_online(table_name: str, db: Session = Depends(get_db)):
    """删除自定义物理表"""
    try:
        data_center_service.drop_table(db, table_name)
        return {"code": 0, "msg": f"物理数据表 [{table_name}] 已成功删除！"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/tables/{table_name}/data", response_model=TableDataResult)
def get_table_data(
    table_name: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """在线分页浏览物理表数据"""
    try:
        return data_center_service.get_table_data(db, table_name, page, size, keyword)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== 7. 数据集管理 ====================
@router.get("/datasets", response_model=List[DatasetOut])
def get_datasets(db: Session = Depends(get_db)):
    """获取数据集列表"""
    return data_center_service.get_datasets(db)

@router.post("/datasets", response_model=DatasetOut)
def create_dataset(data: DatasetCreate, db: Session = Depends(get_db)):
    """创建数据集"""
    try:
        d = data_center_service.create_dataset(db, data)
        return data_center_service.get_datasets(db)[0]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/datasets/{ds_id}", response_model=DatasetOut)
def update_dataset(ds_id: int, data: DatasetUpdate, db: Session = Depends(get_db)):
    """更新数据集"""
    try:
        data_center_service.update_dataset(db, ds_id, data)
        all_ds = data_center_service.get_datasets(db)
        for item in all_ds:
            if item["id"] == ds_id:
                return item
        return all_ds[0]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/datasets/{ds_id}")
def delete_dataset(ds_id: int, db: Session = Depends(get_db)):
    """删除数据集"""
    try:
        data_center_service.delete_dataset(db, ds_id)
        return {"code": 0, "msg": "数据集已删除"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/datasets/execute", response_model=DatasetExecuteResult)
def execute_dataset_sql(req: DatasetExecuteRequest, db: Session = Depends(get_db)):
    """在线执行 SQL 脚本抽取数据与字段元数据"""
    try:
        return data_center_service.execute_sql(db, req.sql_script, req.params)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== 8. 低代码数据服务 ====================
@router.get("/data-services", response_model=List[DataServiceApiOut])
def get_data_services(db: Session = Depends(get_db)):
    """获取已发布的数据服务 API 列表"""
    return data_center_service.get_data_services(db)

@router.post("/data-services", response_model=DataServiceApiOut)
def create_data_service(data: DataServiceApiCreate, db: Session = Depends(get_db)):
    """创建并发布数据服务 API"""
    try:
        data_center_service.create_data_service(db, data)
        return data_center_service.get_data_services(db)[0]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/data-services/{s_id}", response_model=DataServiceApiOut)
def update_data_service(s_id: int, data: DataServiceApiUpdate, db: Session = Depends(get_db)):
    """更新数据服务 API"""
    try:
        data_center_service.update_data_service(db, s_id, data)
        all_s = data_center_service.get_data_services(db)
        for item in all_s:
            if item["id"] == s_id:
                return item
        return all_s[0]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/data-services/{s_id}")
def delete_data_service(s_id: int, db: Session = Depends(get_db)):
    """删除数据服务 API"""
    try:
        data_center_service.delete_data_service(db, s_id)
        return {"code": 0, "msg": "数据服务已删除"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/data-services/{s_id}/invoke")
def invoke_data_service(s_id: int, params: Dict[str, Any] = Body(default={}), db: Session = Depends(get_db)):
    """在线调用数据服务 API"""
    try:
        return data_center_service.invoke_data_service(db, s_id, params)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
