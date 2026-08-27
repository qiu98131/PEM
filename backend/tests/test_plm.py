import uuid


def test_material_crud_and_soft_delete(client, admin_headers):
    # 1. 列表查询与标准分页结构
    res_list = client.get("/api/v1/materials?page=1&size=5", headers=admin_headers)
    assert res_list.status_code == 200
    data = res_list.json()
    assert data["code"] == 0
    assert "items" in data["data"]
    assert "total" in data["data"]
    assert data["data"]["page"] == 1

    # 2. 创建物料
    unique_code = f"TEST-MAT-{uuid.uuid4().hex[:6].upper()}"
    res_create = client.post("/api/v1/materials", json={
        "code": unique_code,
        "name": "高压测试阀块",
        "spec": "100MPa DN10",
        "category": "SELF_MADE",
        "unit": "件",
        "stock_qty": 10.0
    }, headers=admin_headers)
    assert res_create.status_code == 200
    created = res_create.json()["data"]
    mat_id = created["id"]
    assert created["code"] == unique_code

    # 3. 软删除物料
    res_del = client.delete(f"/api/v1/materials/{mat_id}", headers=admin_headers)
    assert res_del.status_code == 200
    assert res_del.json()["code"] == 0

    # 4. 再次获取应提示已删除
    res_get_deleted = client.get(f"/api/v1/materials/{mat_id}", headers=admin_headers)
    assert res_get_deleted.json()["code"] == 20002
