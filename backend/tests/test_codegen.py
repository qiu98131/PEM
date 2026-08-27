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
