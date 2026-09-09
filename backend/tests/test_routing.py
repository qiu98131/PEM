import uuid


def test_capp_routing_lifecycle_and_allocation(client, admin_headers):
    """
    测试 CAPP 工艺路线与工时定额核心闭环：
    1. 创建母件与 MBOM
    2. 创建工艺路线 (DRAFT)
    3. 添加多道工序并校验工时自动卷积
    4. MBOM 工位物料指派 (Component Allocation) 与超额校验
    5. MBOM 分配完整度检查
    6. 发布生效 (RELEASED) 与发布后修改拦截
    7. 改版升级 (Revise ➔ V1.1) 与唯一生效版本互斥性
    """
    # 1. 准备物料：成品泵专机 + 2个装配子项
    rand_id = uuid.uuid4().int % 90000 + 10000
    mat_code = f"JT{rand_id}-120/35"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "高压往复泵组机头",
        "category": "CP",
        "unit": "台"
    }, headers=admin_headers)
    assert res_mat.status_code == 200
    parent_id = res_mat.json()["data"]["id"]

    # 子项 1: 高压单向阀芯 (自制件 LJ)
    res_c1 = client.post("/api/v1/materials", json={
        "code": f"JT75.1-{uuid.uuid4().int % 90000 + 10000}",
        "name": "超高压单向阀芯",
        "category": "LJ",
        "unit": "件"
    }, headers=admin_headers)
    c1_id = res_c1.json()["data"]["id"]

    # 子项 2: 耐压O型密封圈 (标准件 BZ, 易损件)
    res_c2 = client.post("/api/v1/materials", json={
        "code": f"GBT70.1-M{uuid.uuid4().int % 50 + 20}X{uuid.uuid4().int % 80 + 20}-8.8",
        "name": "高压耐油密封圈",
        "category": "BZ",
        "unit": "件",
        "is_wear_part": True
    }, headers=admin_headers)
    c2_id = res_c2.json()["data"]["id"]

    # 创建 MBOM
    res_bom = client.post("/api/v1/boms", json={
        "material_id": parent_id,
        "bom_type": "MBOM",
        "version": "V1.0",
        "items": [
            {"child_material_id": c1_id, "quantity": 3.0, "position_no": "V-01"},
            {"child_material_id": c2_id, "quantity": 6.0, "spare_qty": 2.0, "position_no": "S-01"}
        ]
    }, headers=admin_headers)
    assert res_bom.status_code == 200
    bom_id = res_bom.json()["data"]["id"]
    bom_items = res_bom.json()["data"]["items"]
    bi1_id = next(it["id"] for it in bom_items if it["child_material_id"] == c1_id)
    bi2_id = next(it["id"] for it in bom_items if it["child_material_id"] == c2_id)

    # 2. 创建工艺路线 (草稿状态)
    rt_code = f"RT-CP-{rand_id}-V1.0"
    res_rt = client.post("/api/v1/routings", json={
        "material_id": parent_id,
        "bom_id": bom_id,
        "routing_code": rt_code,
        "routing_name": "JT75整机装配试验工艺路线",
        "version": "V1.0",
        "notes": "初始工艺方案编制"
    }, headers=admin_headers)
    assert res_rt.status_code == 200
    rt_data = res_rt.json()["data"]
    rt_id = rt_data["id"]
    assert rt_data["status"] == "DRAFT"
    assert rt_data["is_current_effective"] is False
    assert rt_data["total_setup_time"] == 0.0
    assert rt_data["total_run_time"] == 0.0

    # 3. 添加工序步骤并校验工时定额自动计算
    # OP10: 阀体CNC精密加工 (准备 1.5h, 单件 2.0h)
    res_s1 = client.post(f"/api/v1/routings/{rt_id}/steps", json={
        "step_no": 10,
        "op_code": "OP-10-CNC",
        "op_name": "阀体精密加工",
        "work_center": "加工中心机组",
        "setup_time": 1.5,
        "run_time": 2.0,
        "is_quality_gate": True,
        "description": "严格控制密封面粗糙度 Ra0.4"
    }, headers=admin_headers)
    assert res_s1.status_code == 200
    s1_id = res_s1.json()["data"]["steps"][0]["id"]

    # OP20: 整机总装工序 (准备 0.5h, 单件 3.5h)
    res_s2 = client.post(f"/api/v1/routings/{rt_id}/steps", json={
        "step_no": 20,
        "op_code": "OP-20-ASSY",
        "op_name": "机头总成装配",
        "work_center": "总装工位一",
        "setup_time": 0.5,
        "run_time": 3.5,
        "is_quality_gate": False,
        "description": "涂抹577管螺纹胶，预紧力矩 140N·m"
    }, headers=admin_headers)
    assert res_s2.status_code == 200
    s2_id = res_s2.json()["data"]["steps"][1]["id"]

    # 检查总工时汇总
    rt_detail = client.get(f"/api/v1/routings/{rt_id}", headers=admin_headers).json()["data"]
    assert rt_detail["total_setup_time"] == 2.0  # 1.5 + 0.5
    assert rt_detail["total_run_time"] == 5.5    # 2.0 + 3.5
    assert len(rt_detail["steps"]) == 2

    # 4. MBOM 工位装配物料分配 (将阀芯与密封圈指派给 OP20 总装)
    # 测试超额分配拦截 (定额 6 件，尝试分 10 件 -> 报错 20001)
    res_overflow = client.post(f"/api/v1/routings/{rt_id}/steps/{s2_id}/materials", json={
        "materials": [
            {"bom_item_id": bi2_id, "allocated_qty": 10.0, "notes": "超额领料"}
        ]
    }, headers=admin_headers)
    assert res_overflow.json()["code"] == 20001
    assert "超出MBOM总装定额" in res_overflow.json()["msg"]

    # 正常合规分配
    res_alloc = client.post(f"/api/v1/routings/{rt_id}/steps/{s2_id}/materials", json={
        "materials": [
            {"bom_item_id": bi1_id, "allocated_qty": 3.0, "notes": "安装单向阀芯并涂润滑脂"},
            {"bom_item_id": bi2_id, "allocated_qty": 6.0, "notes": "安装密封圈防止挤压扭曲"}
        ]
    }, headers=admin_headers)
    assert res_alloc.status_code == 200
    step2_mats = next(s for s in res_alloc.json()["data"]["steps"] if s["id"] == s2_id)["materials"]
    assert len(step2_mats) == 2
    assert any(m["is_wear_part"] is True for m in step2_mats)

    # 5. MBOM 分配完整度核算 (应为 100% 满配)
    res_check = client.get(f"/api/v1/routings/{rt_id}/allocation-check", headers=admin_headers)
    assert res_check.status_code == 200
    chk_data = res_check.json()["data"]
    assert chk_data["total_bom_items"] == 2
    assert chk_data["fully_allocated_items"] == 2
    assert chk_data["allocation_rate"] == 100.0

    # 6. 发布生效
    res_rel = client.post(f"/api/v1/routings/{rt_id}/release", headers=admin_headers)
    assert res_rel.status_code == 200
    rel_data = res_rel.json()["data"]
    assert rel_data["status"] == "RELEASED"
    assert rel_data["is_current_effective"] is True

    # 验证发布后物理锁定保护 (禁止直接新增工步 -> 拦截 20005)
    res_lock = client.post(f"/api/v1/routings/{rt_id}/steps", json={
        "step_no": 30,
        "op_code": "OP-30-TEST",
        "op_name": "出厂试验",
        "run_time": 1.0
    }, headers=admin_headers)
    assert res_lock.json()["code"] == 20005

    # 7. 改版升版 (Revise ➔ V1.1)
    res_rev = client.post(f"/api/v1/routings/{rt_id}/revise", json={
        "new_version": "V1.1",
        "notes": "根据生产实测微调准备工时"
    }, headers=admin_headers)
    assert res_rev.status_code == 200
    rev_data = res_rev.json()["data"]
    rev_id = rev_data["id"]

    assert rev_data["version"] == "V1.1"
    assert rev_data["status"] == "DRAFT"
    assert rev_data["is_current_effective"] is False
    assert len(rev_data["steps"]) == 2
    # 验证原工步的物料分配是否被完整继承
    rev_s2 = next(s for s in rev_data["steps"] if s["step_no"] == 20)
    assert len(rev_s2["materials"]) == 2

    # 发布新版 V1.1，确认原版 V1.0 自动切换为非生效 (互斥验证)
    res_rel_new = client.post(f"/api/v1/routings/{rev_id}/release", headers=admin_headers)
    assert res_rel_new.status_code == 200
    assert res_rel_new.json()["data"]["is_current_effective"] is True

    # 查看原版 V1.0
    old_rt = client.get(f"/api/v1/routings/{rt_id}", headers=admin_headers).json()["data"]
    assert old_rt["is_current_effective"] is False
