import uuid


def test_customer_master_data_and_project_linkage(client, admin_headers):
    """测试客户主数据 (Customer Master Data) 及在项目中的外键关联与按客户筛选"""
    # 1. 创建客户主档
    cust_code = f"CUST-TEST-{uuid.uuid4().hex[:6].upper()}"
    res_cust = client.post("/api/v1/partners/customers", json={
        "customer_code": cust_code,
        "customer_name": "上海核工程研究设计院",
        "short_name": "上海核工院",
        "industry": "核电压力装备",
        "contact_person": "钱部长",
        "contact_phone": "13912345678",
        "email": "nuclear_lab@snerdi.com",
        "address": "上海市徐汇区田林路",
        "notes": "核级高压阀门测试项目"
    }, headers=admin_headers)
    assert res_cust.status_code == 200
    cust = res_cust.json()["data"]
    cust_id = cust["id"]
    assert cust["customer_code"] == cust_code
    assert cust["customer_name"] == "上海核工程研究设计院"

    # 2. 建立新项目并绑定该客户主档
    prj_no = f"PRJ-TEST-{uuid.uuid4().hex[:6].upper()}"
    res_prj = client.post("/api/v1/projects", json={
        "project_no": prj_no,
        "name": "核二级安全阀保压检测系统",
        "customer_id": cust_id,
        "total_amount": 680000.0,
        "status": "PLANNING"
    }, headers=admin_headers)
    assert res_prj.status_code == 200
    prj = res_prj.json()["data"]
    assert prj["customer_id"] == cust_id
    assert prj["customer"] == "上海核工程研究设计院"
    assert prj["customer_rel"] is not None
    assert prj["customer_rel"]["short_name"] == "上海核工院"

    # 3. 按客户维度查询项目台账
    res_filter = client.get(f"/api/v1/projects?customer_id={cust_id}", headers=admin_headers)
    assert res_filter.status_code == 200
    items = res_filter.json()["data"]["items"]
    assert len(items) == 1
    assert items[0]["project_no"] == prj_no


def test_supplier_master_data_crud(client, admin_headers):
    """测试供应商主数据 (Supplier Master Data) CRUD"""
    sup_code = f"SUP-TEST-{uuid.uuid4().hex[:6].upper()}"
    res_sup = client.post("/api/v1/partners/suppliers", json={
        "supplier_code": sup_code,
        "supplier_name": "无锡特种高压密封件制造厂",
        "short_name": "无锡高压密封",
        "supplier_type": "STANDARD_PARTS",
        "contact_person": "孙经理",
        "contact_phone": "13600001111",
        "notes": "高压弹簧蓄能圈优选供方"
    }, headers=admin_headers)
    assert res_sup.status_code == 200
    sup = res_sup.json()["data"]
    sup_id = sup["id"]

    # 查询供应商下拉
    res_opts = client.get("/api/v1/partners/suppliers/options", headers=admin_headers)
    assert res_opts.status_code == 200
    assert any(s["id"] == sup_id for s in res_opts.json()["data"])


def test_warehouse_and_storage_location_structure(client, admin_headers):
    """测试仓库与库位 (Warehouse / Storage Location) 空间层级"""
    wh_code = f"WH-TEST-{uuid.uuid4().hex[:4].upper()}"
    res_wh = client.post("/api/v1/partners/warehouses", json={
        "warehouse_code": wh_code,
        "warehouse_name": "高压管路与试验件独立仓",
        "warehouse_type": "RAW",
        "is_default": False,
        "manager_name": "王库管"
    }, headers=admin_headers)
    assert res_wh.status_code == 200
    wh = res_wh.json()["data"]
    wh_id = wh["id"]

    # 在该仓库下创建库位
    res_loc = client.post("/api/v1/partners/storage-locations", json={
        "warehouse_id": wh_id,
        "location_code": "LOC-TEST-01",
        "location_name": "1号承压测试区货架",
        "is_default": True
    }, headers=admin_headers)
    assert res_loc.status_code == 200
    loc_id = res_loc.json()["data"]["id"]
    assert res_loc.json()["data"]["location_code"] == "LOC-TEST-01"

    # 编辑修改储位
    res_loc_upd = client.put(f"/api/v1/partners/storage-locations/{loc_id}", json={
        "location_code": "LOC-TEST-01-FIXED",
        "location_name": "1号承压测试区货架(已更正)",
        "notes": "修改规格备注"
    }, headers=admin_headers)
    assert res_loc_upd.status_code == 200
    assert res_loc_upd.json()["data"]["location_code"] == "LOC-TEST-01-FIXED"
    assert res_loc_upd.json()["data"]["location_name"] == "1号承压测试区货架(已更正)"

    # 查询仓库树
    res_list = client.get("/api/v1/partners/warehouses", headers=admin_headers)
    assert res_list.status_code == 200
    target_wh = next(w for w in res_list.json()["data"] if w["id"] == wh_id)
    assert len(target_wh["storage_locations"]) >= 1
    assert target_wh["storage_locations"][0]["location_code"] == "LOC-TEST-01-FIXED"

    # 删除仓库及下属储位
    res_del = client.delete(f"/api/v1/partners/warehouses/{wh_id}", headers=admin_headers)
    assert res_del.status_code == 200
    res_list_after = client.get("/api/v1/partners/warehouses", headers=admin_headers)
    assert not any(w["id"] == wh_id for w in res_list_after.json()["data"])


def test_quick_create_customer_auto_code_and_order_linkage(client, admin_headers):
    """测试快速新增客户自动生成编码及与销售订单联动"""
    # 1. 不传 customer_code 快速创建客户
    res_quick = client.post("/api/v1/partners/customers", json={
        "customer_name": f"中广核特种装备分公司-{uuid.uuid4().hex[:4]}",
        "short_name": "中广核特装",
        "contact_person": "赵工程师",
        "contact_phone": "13888889999"
    }, headers=admin_headers)
    assert res_quick.status_code == 200
    new_cust = res_quick.json()["data"]
    assert new_cust["id"] > 0
    assert new_cust["customer_code"].startswith("CUST-")
    assert new_cust["customer_name"].startswith("中广核特种装备分公司")

    # 2. 查询快捷下拉选项包含该客户
    res_opts = client.get("/api/v1/partners/customers/options", headers=admin_headers)
    assert res_opts.status_code == 200
    opts = res_opts.json()["data"]
    assert any(o["id"] == new_cust["id"] for o in opts)

    # 3. 创建销售订单绑定该 customer_id
    res_order = client.post("/api/v1/erp/orders", json={
        "customer_id": new_cust["id"],
        "customer_name": new_cust["customer_name"],
        "order_type": "T",
        "contract_type": "A",
        "lines": []
    }, headers=admin_headers)
    assert res_order.status_code == 200
    order_data = res_order.json()["data"]
    assert order_data["customer_id"] == new_cust["id"]
    assert order_data["customer_name"] == new_cust["customer_name"]


