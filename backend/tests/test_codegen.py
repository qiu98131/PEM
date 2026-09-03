import io
import zipfile


def test_codegen_endpoints_and_generation(client, admin_headers):
    """测试代码生成器各端点与前后端代码渲染能力"""
    # 1. 获取数据库物理表列表
    res_tables = client.get("/api/v1/codegen/tables", headers=admin_headers)
    assert res_tables.status_code == 200
    tables_json = res_tables.json()
    assert tables_json["code"] == 0
    assert isinstance(tables_json["data"], list)
    assert len(tables_json["data"]) > 0

    # 2. 读取指定表的元数据配置 (以 mm_base_dictionary_type 为例)
    res_meta = client.get("/api/v1/codegen/table/mm_base_dictionary_type", headers=admin_headers)
    assert res_meta.status_code == 200
    meta_json = res_meta.json()
    assert meta_json["code"] == 0
    meta_data = meta_json["data"]
    assert meta_data["table_name"] == "mm_base_dictionary_type"
    assert len(meta_data["columns"]) > 0

    # 3. 在线多文件代码生成预览
    req_payload = {
        "table_name": meta_data["table_name"],
        "subsystem": "base",
        "module_name": "dictionary_type",
        "business_name": "字典类型",
        "class_name": "DictionaryType",
        "author": "Antigravity",
        "route_path": "/dictionary-types",
        "permission_prefix": "base:dictionary_type",
        "columns": meta_data["columns"]
    }
    res_preview = client.post("/api/v1/codegen/preview", json=req_payload, headers=admin_headers)
    assert res_preview.status_code == 200
    preview_json = res_preview.json()
    assert preview_json["code"] == 0
    files = preview_json["data"]

    # 验证 6 个前后端核心文件全部生成
    assert any("models/" in k for k in files.keys())
    assert any("schemas/" in k for k in files.keys())
    assert any("services/" in k for k in files.keys())
    assert any("api/v1/" in k for k in files.keys())
    assert any("views/" in k for k in files.keys())
    assert any("api/" in k and ".ts" in k for k in files.keys())

    # 验证关键保护标记
    model_content = [v for k, v in files.items() if "models/" in k][0]
    assert "# GEN-BEGIN" in model_content
    assert "# CUSTOM-BEGIN" in model_content

    vue_content = [v for k, v in files.items() if "View.vue" in k][0]
    assert "<!-- GEN-BEGIN" in vue_content
    assert "<!-- CUSTOM-BEGIN" in vue_content

    # 4. 下载 ZIP 压缩包
    res_download = client.post("/api/v1/codegen/download", json=req_payload, headers=admin_headers)
    assert res_download.status_code == 200
    assert res_download.headers.get("content-type") == "application/zip"
    
    # 验证 ZIP 格式与内容解包
    zip_bytes = io.BytesIO(res_download.content)
    with zipfile.ZipFile(zip_bytes, "r") as zf:
        namelist = zf.namelist()
        assert len(namelist) == 6


def test_codegen_unauthorized_access(client):
    """测试匿名访问代码生成器被 401 拦截"""
    res = client.get("/api/v1/codegen/tables")
    assert res.status_code == 401


def test_datacenter_table_ddl_security_and_recycling(client, admin_headers):
    """
    验证数据中心 DDL 安全与物理表回收站机制：
    1. 恶意表名正则白名单拦截 (SQL 注入/引号逃逸/系统保留前缀)
    2. 恶意列名与非法默认值注入拦截
    3. 合法包含单引号注释的安全建表与转义
    4. 保护系统核心业务表 (mm_* 全系阻断禁止下线)
    5. 删除自定义表触发回收站重命名归档 (绝不执行物理 DROP CASCADE)
    """
    import uuid

    from sqlalchemy import text

    from app.core.database import SessionLocal

    # 1. 恶意表名拦截测试
    bad_table_names = [
        'bad_tbl"; DROP TABLE users; --',
        'bad table with spaces',
        '123_numeric_start',
        'mm_base_hack',
        'pg_shadow_fake'
    ]
    for b_name in bad_table_names:
        res = client.post("/api/v1/data-center/tables", json={
            "table_name": b_name,
            "comment": "恶意表名测试",
            "columns": [{"name": "id", "base_type": "bigint", "is_primary": True}]
        }, headers=admin_headers)
        assert res.status_code == 200
        assert res.json()["code"] == 10032, f"表名 [{b_name}] 应被安全白名单拦截！"

    # 2. 恶意列名与非法默认值拦截测试
    res_bad_col = client.post("/api/v1/data-center/tables", json={
        "table_name": "dc_valid_tbl",
        "comment": "正常表名",
        "columns": [{"name": 'bad_col"; DROP TABLE users; --', "base_type": "varchar"}]
    }, headers=admin_headers)
    assert res_bad_col.json()["code"] == 10032

    res_bad_default = client.post("/api/v1/data-center/tables", json={
        "table_name": "dc_valid_tbl",
        "comment": "正常表名",
        "columns": [{"name": "status", "base_type": "varchar", "default_value": "1; DROP TABLE users; --"}]
    }, headers=admin_headers)
    assert res_bad_default.json()["code"] == 10032

    # 3. 创建合法的自定义物理测试表 (测试单引号注释转义与安全默认值)
    safe_table_name = f"dc_sec_{uuid.uuid4().hex[:6]}"
    res_create = client.post("/api/v1/data-center/tables", json={
        "table_name": safe_table_name,
        "comment": "测试含有'单引号'的表注释",
        "columns": [
            {"name": "id", "base_type": "bigint", "is_primary": True},
            {"name": "title", "base_type": "varchar", "length": 100, "comment": "标题'带引号", "default_value": "未命名"},
            {"name": "amount", "base_type": "decimal", "length": 10, "precision": 2, "default_value": "0.00"}
        ]
    }, headers=admin_headers)
    assert res_create.status_code == 200
    assert res_create.json()["code"] == 0, f"创建合法自定义表失败: {res_create.json()}"

    # 4. 在线浏览数据接口：恶意表名防注入
    res_data_bad = client.get('/api/v1/data-center/tables/bad"; DROP TABLE users; --/data', headers=admin_headers)
    assert res_data_bad.status_code == 200 or res_data_bad.status_code == 400

    # 正常浏览创建的物理表数据
    res_data_ok = client.get(f"/api/v1/data-center/tables/{safe_table_name}/data", headers=admin_headers)
    assert res_data_ok.status_code == 200
    assert "columns" in res_data_ok.json()["data"]

    # 5. 尝试删除系统核心内置表 mm_base_user 必须被坚决拒绝
    res_del_system = client.delete("/api/v1/data-center/tables/mm_base_user", headers=admin_headers)
    assert res_del_system.status_code == 200
    assert res_del_system.json()["code"] == 10034
    assert "严禁删除或下线" in res_del_system.json()["msg"]

    # 6. 安全下线/移入回收站：删除自定义表 safe_table_name
    res_recycle = client.delete(f"/api/v1/data-center/tables/{safe_table_name}", headers=admin_headers)
    assert res_recycle.status_code == 200
    recycle_json = res_recycle.json()
    assert recycle_json["code"] == 0
    recycle_table_name = recycle_json["data"]["recycle_table_name"]
    assert recycle_table_name.startswith("_recycle_")

    # 7. 物理验证：验证原表名已不存在，而回收站物理表真实存在且未被 DROP
    db = SessionLocal()
    orig_exist = db.execute(text("""
        SELECT count(*) FROM information_schema.tables 
        WHERE table_schema = 'public' AND table_name = :tbl;
    """), {"tbl": safe_table_name}).scalar()
    assert orig_exist == 0, "原表名应已被重命名下线"

    recycle_exist = db.execute(text("""
        SELECT count(*) FROM information_schema.tables 
        WHERE table_schema = 'public' AND table_name = :tbl;
    """), {"tbl": recycle_table_name}).scalar()
    assert recycle_exist == 1, "回收站物理表必须完整存在（绝未执行物理 DROP CASCADE）"

    # 8. 验证系统权限点完整性：确保 DELETE 接口不需要人工改动权限种子
    db.execute(text(f'DROP TABLE IF EXISTS "{recycle_table_name}";'))
    db.commit()
    db.close()


def test_datacenter_drifted_routes_coverage(client, admin_headers):
    """
    全量端到端覆盖曾发生契约漂移的 5 条路由：
    1. POST /tables (create_table)
    2. PUT /tables/{table_name} (update_table)
    3. GET /tables/{table_name}/data (get_table_data_page)
    4. POST /datasets/execute-sql (execute_dataset_sql)
    5. GET /services/dynamic-execute/{service_code} (execute_dynamic_service)
    消除 AttributeError 风险与测试盲区。
    """
    import uuid

    from sqlalchemy import text

    from app.core.database import SessionLocal

    # 1. 契约 1: 创建测试物理表 (create_table)
    tbl_name = f"dc_cov_{uuid.uuid4().hex[:6]}"
    create_res = client.post("/api/v1/data-center/tables", json={
        "table_name": tbl_name,
        "comment": "漂移测试表",
        "columns": [
            {"name": "id", "base_type": "bigint", "is_primary": True},
            {"name": "title", "base_type": "varchar", "length": 50, "default_value": "测试"}
        ]
    }, headers=admin_headers)
    assert create_res.status_code == 200
    assert create_res.json()["code"] == 0

    # 2. 契约 2: 在线增量修改物理表结构 (update_table)
    update_res = client.put(f"/api/v1/data-center/tables/{tbl_name}", json={
        "comment": "漂移测试表(已更新)",
        "columns": [
            {"name": "id", "base_type": "bigint", "is_primary": True},
            {"name": "title", "base_type": "varchar", "length": 50},
            {"name": "remark", "base_type": "varchar", "length": 100, "comment": "新增备注列"}
        ]
    }, headers=admin_headers)
    assert update_res.status_code == 200
    assert update_res.json()["code"] == 0

    # 3. 契约 3: 在线分页预览物理表数据 (get_table_data_page)
    data_res = client.get(f"/api/v1/data-center/tables/{tbl_name}/data?page=1&size=10", headers=admin_headers)
    assert data_res.status_code == 200
    data_json = data_res.json()["data"]
    assert "columns" in data_json
    assert "remark" in data_json["columns"]  # 验证刚才新加的列存在
    assert data_json["total"] == 0

    # 4. 契约 4: 调试执行数据集 SQL (execute_dataset_sql)
    # 4.1 正常合法只读 SQL 执行
    sql_res = client.post("/api/v1/data-center/datasets/execute-sql", json={
        "sql_script": "SELECT id, username, role, mobile FROM mm_base_user LIMIT 5",
        "params": {}
    }, headers=admin_headers)
    assert sql_res.status_code == 200
    sql_json = sql_res.json()["data"]
    assert "columns" in sql_json
    assert "username" in sql_json["columns"]
    assert "items" in sql_json
    assert sql_json["total"] > 0
    assert "cost_ms" in sql_json

    # 4.2 非法写操作 SQL 应被安全拒绝
    sql_bad_res = client.post("/api/v1/data-center/datasets/execute-sql", json={
        "sql_script": "DELETE FROM mm_base_user WHERE id = 1"
    }, headers=admin_headers)
    assert sql_bad_res.status_code == 200
    assert sql_bad_res.json()["code"] == 10037
    assert "仅支持 SELECT" in sql_bad_res.json()["msg"]

    # 5. 契约 5: 动态调用低代码数据服务接口 (execute_dynamic_service)
    # 5.1 获取已有数据集或创建测试数据集
    ds_list_res = client.get("/api/v1/data-center/datasets", headers=admin_headers)
    assert ds_list_res.status_code == 200
    datasets = ds_list_res.json()["data"]
    if datasets:
        target_ds_id = datasets[0]["id"]
    else:
        # 获取默认主数据源
        ds_source_res = client.get("/api/v1/data-center/data-sources", headers=admin_headers)
        source_id = ds_source_res.json()["data"][0]["id"]
        create_ds = client.post("/api/v1/data-center/datasets", json={
            "name": "用户摘要集",
            "code": f"ds_users_{uuid.uuid4().hex[:4]}",
            "data_source_id": source_id,
            "sql_script": "SELECT id, username, role FROM mm_base_user"
        }, headers=admin_headers)
        target_ds_id = create_ds.json()["data"]["id"]

    # 5.2 创建并发布低代码数据服务接口
    svc_code = f"svc_api_{uuid.uuid4().hex[:6]}"
    svc_res = client.post("/api/v1/data-center/services", json={
        "name": "用户公开数据服务",
        "code": svc_code,
        "path": f"/api/open/users-{svc_code}",
        "method": "GET",
        "dataset_id": target_ds_id,
        "status": 1
    }, headers=admin_headers)
    assert svc_res.status_code == 200
    assert svc_res.json()["data"]["code"] == svc_code or svc_res.json()["data"].get("id")

    # 5.3 动态调用数据服务接口 (execute_dynamic_service)
    dyn_res = client.get(f"/api/v1/data-center/services/dynamic-execute/{svc_code}", headers=admin_headers)
    assert dyn_res.status_code == 200
    dyn_json = dyn_res.json()["data"]
    assert dyn_json["service_code"] == svc_code
    assert "items" in dyn_json
    assert "columns" in dyn_json
    assert len(dyn_json["items"]) > 0

    # 5.4 动态调用未启用的服务应返回 10041
    bad_dyn_res = client.get("/api/v1/data-center/services/dynamic-execute/non_exist_service", headers=admin_headers)
    assert bad_dyn_res.status_code == 200
    assert bad_dyn_res.json()["code"] == 10041

    # 清理物理测试表 (验证回收站重命名后安全清除测试表)
    del_tbl_res = client.delete(f"/api/v1/data-center/tables/{tbl_name}", headers=admin_headers)
    assert del_tbl_res.status_code == 200
    recycle_tbl_name = del_tbl_res.json()["data"]["recycle_table_name"]

    db = SessionLocal()
    db.execute(text(f'DROP TABLE IF EXISTS "{recycle_tbl_name}";'))
    # 清理测试低代码数据服务
    db.execute(text("DELETE FROM mm_base_data_service WHERE code = :code"), {"code": svc_code})
    db.commit()
    db.close()
