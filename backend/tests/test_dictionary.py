import uuid


def test_dictionary_types_and_data_crud(client, admin_headers):
    """测试数据字典分类与字典项全套 CRUD 及业务下拉接口"""
    # 1. 查询字典分类树
    res_tree = client.get("/api/v1/dictionaries/types/tree", headers=admin_headers)
    assert res_tree.status_code == 200
    tree_data = res_tree.json()
    assert tree_data["code"] == 0
    assert isinstance(tree_data["data"], list)
    assert len(tree_data["data"]) > 0

    # 2. 新增一个字典分类/类型
    unique_code = f"test_dict_{uuid.uuid4().hex[:8]}"
    type_payload = {
        "name": "自动化测试字典",
        "code": unique_code,
        "is_tree": False,
        "sort_order": 99,
        "notes": "用于自动化测试"
    }
    res_create_type = client.post("/api/v1/dictionaries/types", json=type_payload, headers=admin_headers)
    assert res_create_type.status_code == 200
    create_type_json = res_create_type.json()
    assert create_type_json["code"] == 0
    type_id = create_type_json["data"]["id"]

    # 3. 修改字典类型
    update_type_payload = {"name": "自动化测试字典(已修改)", "sort_order": 100}
    res_update_type = client.put(f"/api/v1/dictionaries/types/{type_id}", json=update_type_payload, headers=admin_headers)
    assert res_update_type.status_code == 200
    assert res_update_type.json()["data"]["name"] == "自动化测试字典(已修改)"

    # 4. 新增字典数据项
    data_payload_1 = {
        "type_id": type_id,
        "label": "测试项A",
        "value": "VAL_A",
        "css_tag": "success",
        "sort_order": 1,
        "is_default": True
    }
    res_create_data = client.post("/api/v1/dictionaries/data", json=data_payload_1, headers=admin_headers)
    assert res_create_data.status_code == 200
    data_id_1 = res_create_data.json()["data"]["id"]

    data_payload_2 = {
        "type_id": type_id,
        "label": "测试项B",
        "value": "VAL_B",
        "css_tag": "danger",
        "sort_order": 2,
        "is_default": False
    }
    res_create_data_2 = client.post("/api/v1/dictionaries/data", json=data_payload_2, headers=admin_headers)
    assert res_create_data_2.status_code == 200

    # 5. 分页查询字典项
    res_page = client.get(f"/api/v1/dictionaries/data?type_id={type_id}&page=1&size=10", headers=admin_headers)
    assert res_page.status_code == 200
    page_json = res_page.json()
    assert page_json["total"] == 2
    assert len(page_json["items"]) == 2

    # 6. 业务下拉快捷接口
    res_options = client.get(f"/api/v1/dictionaries/options/{unique_code}", headers=admin_headers)
    assert res_options.status_code == 200
    options = res_options.json()
    assert len(options) == 2
    assert options[0]["label"] == "测试项A"
    assert options[0]["is_default"] is True

    # 7. 批量获取下拉接口
    res_batch = client.get(f"/api/v1/dictionaries/batch-options?codes={unique_code},plm_material_type", headers=admin_headers)
    assert res_batch.status_code == 200
    batch_data = res_batch.json()["data"]
    assert unique_code in batch_data
    assert "plm_material_type" in batch_data

    # 8. 修改字典项
    res_update_data = client.put(f"/api/v1/dictionaries/data/{data_id_1}", json={"label": "测试项A(修改)"}, headers=admin_headers)
    assert res_update_data.status_code == 200
    assert res_update_data.json()["data"]["label"] == "测试项A(修改)"

    # 9. 软删除字典项与字典类型
    res_del_data = client.delete(f"/api/v1/dictionaries/data/{data_id_1}", headers=admin_headers)
    assert res_del_data.status_code == 200

    res_del_type = client.delete(f"/api/v1/dictionaries/types/{type_id}", headers=admin_headers)
    assert res_del_type.status_code == 200


def test_dictionary_unauthorized_access(client):
    """测试匿名访问数据字典接口直接被 401 拦截"""
    res = client.get("/api/v1/dictionaries/types/tree")
    assert res.status_code == 401
