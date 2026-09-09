import uuid


def test_material_lifespan_attributes(client, admin_headers):
    """
    测试物料设计版本中易损件寿命定额 (rated_lifespan_hours)、
    典型失效模式 (failure_mode) 与拆装工艺指引 (maintenance_guide)
    """
    mat_code = f"JT75.1-{uuid.uuid4().int % 8000 + 1000}"

    # 1. 创建带有寿命定额的密封件
    res = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "高压柱塞V型密封圈总成",
        "category": "LJ",
        "unit": "件",
        "is_wear_part": True,
        "rated_lifespan_hours": 300.0,
        "failure_mode": "高压摩擦磨损/微观拉伤",
        "maintenance_guide": "涂抹全氟聚醚硅脂，轻推入密封腔，螺栓对角均匀扭矩预紧。"
    }, headers=admin_headers)
    assert res.status_code == 200
    mat = res.json()["data"]
    assert mat["is_wear_part"] is True
    assert mat["rated_lifespan_hours"] == 300.0
    assert mat["failure_mode"] == "高压摩擦磨损/微观拉伤"

    # 2. 查询单件详情确认属性代理正常
    res_get = client.get(f"/api/v1/materials/{mat['id']}", headers=admin_headers)
    assert res_get.status_code == 200
    detail = res_get.json()["data"]
    assert detail["rated_lifespan_hours"] == 300.0
    assert detail["failure_mode"] == "高压摩擦磨损/微观拉伤"


def test_service_kits_api_flow(client, admin_headers):
    """
    测试标准化维保服务配件包的预置自举与 CRUD 管理
    """
    # 1. 获取列表 (触发自动初始化)
    res = client.get("/api/v1/service-kits", headers=admin_headers)
    assert res.status_code == 200
    kits = res.json()["data"]
    assert len(kits) >= 3
    kit_codes = [k["kit_code"] for k in kits]
    assert "KIT-SEAL-300H" in kit_codes
    assert "KIT-POWER-800H" in kit_codes

    # 2. 创建自定义维保包
    uid = uuid.uuid4().hex[:4].upper()
    custom_code = f"KIT-TEST-{uid}"
    res_create = client.post("/api/v1/service-kits", json={
        "kit_code": custom_code,
        "kit_name": "特种阀门专项保养包",
        "maintenance_level": "SPECIAL",
        "interval_hours": 600.0,
        "suggested_price": 2400.0,
        "description": "包含高压针阀与截止阀套件",
        "items": []
    }, headers=admin_headers)
    assert res_create.status_code == 200
    new_kit = res_create.json()["data"]
    kit_id = new_kit["id"]
    assert new_kit["kit_code"] == custom_code

    # 3. 更新维保包
    res_update = client.put(f"/api/v1/service-kits/{kit_id}", json={
        "kit_name": "特种阀门专项保养包(加强型)",
        "suggested_price": 2800.0
    }, headers=admin_headers)
    assert res_update.status_code == 200
    assert res_update.json()["data"]["suggested_price"] == 2800.0

    # 4. 删除维保包
    res_del = client.delete(f"/api/v1/service-kits/{kit_id}", headers=admin_headers)
    assert res_del.status_code == 200


def test_equipment_asset_and_health_warning_flow(client, admin_headers):
    """
    全闭环测试：
    1. 建立整机及其制造 MBOM (包含 300h 密封件与 800h 柱塞件)
    2. 登记出厂机台 (生成 serial_no 与唯一 qr_token)
    3. 模拟工时推进：0h (健康) -> 250h (临近维保) -> 350h (超期服役)
    4. 验证三色预警计算与维保套餐推荐
    5. 验证对外扫码免登查看接口
    """
    # 1. 创建符合型号编码规范的整机 (CP)
    top_code = f"T{uuid.uuid4().int % 80000 + 10000}-01"
    res_top = client.post("/api/v1/materials", json={
        "code": top_code,
        "name": "70MPa超高压撬装试验台整机",
        "category": "CP",
        "unit": "台"
    }, headers=admin_headers)
    assert res_top.status_code == 200, res_top.text
    top_id = res_top.json()["data"]["id"]

    # 易损件 A: 300h 密封圈 (自制件 LJ)
    seal_code = f"JT75.1-{uuid.uuid4().int % 8000 + 1000}"
    res_seal = client.post("/api/v1/materials", json={
        "code": seal_code,
        "name": "高压密封圈",
        "category": "LJ",
        "unit": "件",
        "is_wear_part": True,
        "rated_lifespan_hours": 300.0,
        "failure_mode": "高压摩擦磨损"
    }, headers=admin_headers)
    assert res_seal.status_code == 200
    seal_id = res_seal.json()["data"]["id"]

    # 易损件 B: 800h 柱塞 (自制件 LJ)
    plunger_code = f"JT75.2-{uuid.uuid4().int % 8000 + 1000}"
    res_plunger = client.post("/api/v1/materials", json={
        "code": plunger_code,
        "name": "碳化钨柱塞",
        "category": "LJ",
        "unit": "件",
        "is_wear_part": True,
        "rated_lifespan_hours": 800.0,
        "failure_mode": "柱塞表面拉毛"
    }, headers=admin_headers)
    assert res_plunger.status_code == 200
    plunger_id = res_plunger.json()["data"]["id"]

    # 普通非易损件: 基础机架
    frame_code = f"JT75.3-{uuid.uuid4().int % 8000 + 1000}"
    res_frame = client.post("/api/v1/materials", json={
        "code": frame_code,
        "name": "重型型钢底架",
        "category": "LJ",
        "unit": "件",
        "is_wear_part": False
    }, headers=admin_headers)
    assert res_frame.status_code == 200
    frame_id = res_frame.json()["data"]["id"]

    # 2. 创建制造 MBOM
    res_bom = client.post("/api/v1/boms", json={
        "material_id": top_id,
        "bom_type": "MBOM",
        "version": "V1.0",
        "notes": "出厂标准装配MBOM",
        "items": [
            {"child_material_id": seal_id, "quantity": 6.0, "position_no": "S-01"},
            {"child_material_id": plunger_id, "quantity": 3.0, "position_no": "P-01"},
            {"child_material_id": frame_id, "quantity": 1.0, "position_no": "F-01"},
        ]
    }, headers=admin_headers)
    assert res_bom.status_code == 200
    bom_id = res_bom.json()["data"]["id"]

    # 3. 登记出厂机台
    sn = f"SN-2026-{uuid.uuid4().hex[:6].upper()}"
    res_asset = client.post("/api/v1/equipments", json={
        "serial_no": sn,
        "asset_name": "中海油海上平台 70MPa 柴油机试压撬",
        "material_id": top_id,
        "bom_id": bom_id,
        "customer_name": "中海油天津分公司",
        "running_hours": 0.0,
        "contact_person": "王工",
        "contact_phone": "13800000000"
    }, headers=admin_headers)
    assert res_asset.status_code == 200
    asset_data = res_asset.json()["data"]
    asset_id = asset_data["id"]
    qr_token = asset_data["qr_token"]
    assert asset_data["serial_no"] == sn
    assert qr_token is not None

    # 4. 初始状态分析 (0 小时，健康分 100)
    res_h0 = client.get(f"/api/v1/equipments/{asset_id}/health-analysis", headers=admin_headers)
    assert res_h0.status_code == 200
    h0_data = res_h0.json()["data"]
    assert h0_data["health_score"] == 100
    assert h0_data["overall_status"] == "HEALTHY"
    assert h0_data["total_wear_parts"] == 2  # 仅 seal 和 plunger，不包含 frame
    assert h0_data["expired_count"] == 0
    assert h0_data["warning_count"] == 0

    # 5. 更新工时至 250 小时 (300h 密封件达到 83.3% 磨损率 -> 触发 WARNING)
    res_run1 = client.post(f"/api/v1/equipments/{asset_id}/running-hours", json={
        "running_hours": 250.0,
        "notes": "现场压力测试首月例行巡检"
    }, headers=admin_headers)
    assert res_run1.status_code == 200
    assert res_run1.json()["data"]["running_hours"] == 250.0

    res_h250 = client.get(f"/api/v1/equipments/{asset_id}/health-analysis", headers=admin_headers)
    assert res_h250.status_code == 200
    h250_data = res_h250.json()["data"]
    assert h250_data["overall_status"] == "WARNING"
    assert h250_data["warning_count"] == 1  # 密封圈处于预警期
    assert h250_data["expired_count"] == 0
    assert len(h250_data["recommended_kits"]) > 0  # 自动推荐匹配维保包

    # 6. 更新工时至 350 小时 (300h 密封件超期服役 116.7% -> 触发 EXPIRED / CRITICAL)
    client.post(f"/api/v1/equipments/{asset_id}/running-hours", json={
        "running_hours": 350.0,
        "notes": "超高压连续作业"
    }, headers=admin_headers)

    res_h350 = client.get(f"/api/v1/equipments/{asset_id}/health-analysis", headers=admin_headers)
    assert res_h350.status_code == 200
    h350_data = res_h350.json()["data"]
    assert h350_data["overall_status"] == "CRITICAL"
    assert h350_data["expired_count"] == 1
    # 确认超期密封圈的健康状态
    seal_status = [p for p in h350_data["wear_parts"] if p["material_id"] == seal_id][0]
    assert seal_status["health_status"] == "EXPIRED"
    assert seal_status["remaining_hours"] == 0.0

    # 7. 外部扫码免登访问 (无需 Authorization 请求头)
    res_public = client.get(f"/api/v1/equipments/public/qr/{qr_token}")
    assert res_public.status_code == 200
    pub_data = res_public.json()["data"]
    assert pub_data["serial_no"] == sn
    assert pub_data["running_hours"] == 350.0
    assert pub_data["overall_status"] == "CRITICAL"
    assert len(pub_data["wear_parts"]) == 2
