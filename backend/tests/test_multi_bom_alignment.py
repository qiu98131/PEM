import uuid


def test_multi_bom_coexistence_and_unique_constraint(client, admin_headers):
    """
    测试同一母件物料可合法并存 EBOM V1.0 与 MBOM V1.0，
    并验证重复创建同类型同版本 BOM 被唯一约束与业务规则正确拦截。
    """
    mat_code = f"JT75.{uuid.uuid4().int % 90000 + 10000}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "多视图母件总成",
        "category": "BJ",
        "unit": "套",
        "revision": "A",
        "lifecycle_state": "RELEASED"
    }, headers=admin_headers)
    assert res_mat.status_code == 200
    mat_id = res_mat.json()["data"]["id"]

    # 1. 创建 EBOM V1.0
    res_ebom = client.post("/api/v1/boms", json={
        "material_id": mat_id,
        "bom_type": "EBOM",
        "version": "V1.0",
        "notes": "工程设计BOM初始版本",
        "items": []
    }, headers=admin_headers)
    assert res_ebom.status_code == 200
    ebom_data = res_ebom.json()["data"]
    assert ebom_data["bom_type"] == "EBOM"
    assert ebom_data["version"] == "V1.0"

    # 2. 创建同母件同版本的 MBOM V1.0 (必须成功，证明复合约束生效)
    res_mbom = client.post("/api/v1/boms", json={
        "material_id": mat_id,
        "bom_type": "MBOM",
        "version": "V1.0",
        "notes": "制造装配BOM初始版本",
        "items": []
    }, headers=admin_headers)
    assert res_mbom.status_code == 200
    mbom_data = res_mbom.json()["data"]
    assert mbom_data["bom_type"] == "MBOM"
    assert mbom_data["version"] == "V1.0"

    # 3. 再次尝试创建同母件同类型的 MBOM V1.0 (必须拦截抛异常 code=20004)
    res_dup = client.post("/api/v1/boms", json={
        "material_id": mat_id,
        "bom_type": "MBOM",
        "version": "V1.0",
        "notes": "重复创建制造BOM",
        "items": []
    }, headers=admin_headers)
    assert res_dup.json()["code"] == 20004


def test_derive_mbom_from_ebom(client, admin_headers):
    """
    测试从工程设计 EBOM 一键派生转化制造装配 MBOM：
    1. 继承母件；
    2. 自动绑定 source_bom_id；
    3. 子项自动复制并建立 source_bom_item_id 行级指针。
    """
    mat_code = f"JT75.{uuid.uuid4().int % 90000 + 10000}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "主阀装配体",
        "category": "BJ",
        "unit": "套",
        "revision": "A"
    }, headers=admin_headers)
    assert res_mat.status_code == 200
    mat_id = res_mat.json()["data"]["id"]

    child_code = f"JT75.1-{uuid.uuid4().int % 90000 + 10000}"
    res_child = client.post("/api/v1/materials", json={
        "code": child_code,
        "name": "阀芯零件",
        "category": "LJ",
        "unit": "件",
        "revision": "A"
    }, headers=admin_headers)
    assert res_child.status_code == 200
    child_id = res_child.json()["data"]["id"]

    res_ebom = client.post("/api/v1/boms", json={
        "material_id": mat_id,
        "bom_type": "EBOM",
        "version": "V1.0",
        "items": [
            {
                "child_material_id": child_id,
                "quantity": 2.0,
                "spare_qty": 1.0,
                "position_no": "POS-01",
                "unit": "件"
            }
        ]
    }, headers=admin_headers)
    assert res_ebom.status_code == 200
    ebom_id = res_ebom.json()["data"]["id"]
    ebom_item_id = res_ebom.json()["data"]["items"][0]["id"]

    # 派生 MBOM
    res_derive = client.post(f"/api/v1/boms/{ebom_id}/derive-mbom", json={
        "new_version": "V1.0",
        "notes": "首次由设计BOM转化工艺制造BOM"
    }, headers=admin_headers)
    assert res_derive.status_code == 200
    mbom_data = res_derive.json()["data"]

    assert mbom_data["bom_type"] == "MBOM"
    assert mbom_data["version"] == "V1.0"
    assert mbom_data["source_bom_id"] == ebom_id
    assert len(mbom_data["items"]) == 1

    mbom_item = mbom_data["items"][0]
    assert mbom_item["child_material_id"] == child_id
    assert mbom_item["quantity"] == 2.0
    assert mbom_item["source_bom_item_id"] == ebom_item_id


def test_siemens_multi_bom_alignment_diff(client, admin_headers):
    """
    测试西门子 Teamcenter 风格的多视图 BOM 对齐比对引擎：
    同时覆盖 4 类典型装配场景：
    1. ALIGNED (绿灯): 完全对齐
    2. QTY_MISMATCH (黄灯): 制造用量与设计用量不符
    3. MISSING_IN_MBOM (红灯): 设计有，制造漏配未消耗
    4. MBOM_ONLY (蓝灯): 工艺装配额外辅料/工装
    """
    mat_code = f"T{uuid.uuid4().int % 80000 + 10000}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "高压柱塞泵专机",
        "category": "CP",
        "unit": "台"
    }, headers=admin_headers)
    assert res_mat.status_code == 200
    mat_id = res_mat.json()["data"]["id"]

    p1 = client.post("/api/v1/materials", json={"code": f"JT75.1-{uuid.uuid4().int % 90000 + 10000}", "name": "泵体", "category": "LJ"}, headers=admin_headers).json()["data"]["id"]
    p2 = client.post("/api/v1/materials", json={"code": f"JT75.1-{uuid.uuid4().int % 90000 + 10000}", "name": "垫片", "category": "LJ"}, headers=admin_headers).json()["data"]["id"]
    p3 = client.post("/api/v1/materials", json={"code": f"JT75.1-{uuid.uuid4().int % 90000 + 10000}", "name": "传感器支架", "category": "LJ"}, headers=admin_headers).json()["data"]["id"]
    p4 = client.post("/api/v1/materials", json={"code": f"WG-{uuid.uuid4().int % 80000 + 10000:05d}", "name": "厌氧螺纹紧固胶", "category": "WG"}, headers=admin_headers).json()["data"]["id"]

    res_ebom = client.post("/api/v1/boms", json={
        "material_id": mat_id,
        "bom_type": "EBOM",
        "version": "V1.0",
        "items": [
            {"child_material_id": p1, "quantity": 1.0, "position_no": "A-01"},
            {"child_material_id": p2, "quantity": 1.0, "position_no": "A-02"},
            {"child_material_id": p3, "quantity": 1.0, "position_no": "A-03"}
        ]
    }, headers=admin_headers)
    assert res_ebom.status_code == 200
    ebom_id = res_ebom.json()["data"]["id"]

    res_mbom = client.post("/api/v1/boms", json={
        "material_id": mat_id,
        "bom_type": "MBOM",
        "version": "V1.0",
        "items": [
            {"child_material_id": p1, "quantity": 1.0, "position_no": "A-01"},
            {"child_material_id": p2, "quantity": 2.0, "position_no": "A-02-MOD"},
            {"child_material_id": p4, "quantity": 0.05, "item_category": "AUXILIARY", "position_no": "CRAFT-GLUE"}
        ]
    }, headers=admin_headers)
    assert res_mbom.status_code == 200
    mbom_id = res_mbom.json()["data"]["id"]

    res_align = client.get(f"/api/v1/boms/alignment/diff?ebom_id={ebom_id}&mbom_id={mbom_id}", headers=admin_headers)
    assert res_align.status_code == 200
    align_data = res_align.json()["data"]

    summary = align_data["summary"]
    assert summary["aligned"] == 1       # p1 对齐
    assert summary["mismatch"] == 1      # p2 数量不符
    assert summary["missing"] == 1       # p3 漏料
    assert summary["auxiliary"] == 1     # p4 辅料

    status_map = {it["material_id"]: it["alignment_status"] for it in align_data["items"]}
    assert status_map[p1] == "ALIGNED"
    assert status_map[p2] == "QTY_MISMATCH"
    assert status_map[p3] == "MISSING_IN_MBOM"
    assert status_map[p4] == "MBOM_ONLY"

    assert 30.0 <= align_data["alignment_rate"] <= 35.0


def test_sbom_spare_parts_view(client, admin_headers):
    """测试 SBOM 售后服务与备品备件专属视界接口 (验证 spare_qty > 0 OR is_wear_part==True 双条件)"""
    mat_code = f"JT75.{uuid.uuid4().int % 90000 + 10000}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "高压截止阀总成",
        "category": "BJ",
        "unit": "台"
    }, headers=admin_headers)
    assert res_mat.status_code == 200
    mat_id = res_mat.json()["data"]["id"]

    # 1. 明确登记了 spare_qty > 0 的密封圈
    rnd_m = uuid.uuid4().int % 50 + 20
    rnd_l = uuid.uuid4().int % 100 + 50
    sp_mat = client.post("/api/v1/materials", json={
        "code": f"GBT70.1-M{rnd_m}X{rnd_l}-8.8",
        "name": "高压耐油密封垫",
        "category": "BZ",
        "unit": "件"
    }, headers=admin_headers).json()["data"]["id"]

    # 2. spare_qty=0 但物料标记为 is_wear_part=True 的高压阀座易损件 (双条件 OR 命中测试)
    wear_mat = client.post("/api/v1/materials", json={
        "code": f"JT75.1-{uuid.uuid4().int % 90000 + 10000}",
        "name": "超高压陶瓷阀座",
        "category": "LJ",
        "unit": "件",
        "is_wear_part": True
    }, headers=admin_headers).json()["data"]["id"]

    res_bom = client.post("/api/v1/boms", json={
        "material_id": mat_id,
        "bom_type": "MBOM",
        "version": "V1.0",
        "items": [
            {
                "child_material_id": sp_mat,
                "quantity": 4.0,
                "spare_qty": 2.0,
                "position_no": "SEAL-01"
            },
            {
                "child_material_id": wear_mat,
                "quantity": 2.0,
                "spare_qty": 0.0,
                "position_no": "VALVE-SEAT-01"
            }
        ]
    }, headers=admin_headers)
    assert res_bom.status_code == 200
    bom_id = res_bom.json()["data"]["id"]

    res_sbom = client.get(f"/api/v1/boms/{bom_id}/sbom-view", headers=admin_headers)
    assert res_sbom.status_code == 200
    sbom_data = res_sbom.json()["data"]

    assert sbom_data["bom_id"] == bom_id
    assert sbom_data["total_spares_count"] == 2
    # sp_mat(2) + wear_mat(默认未填备件量补1) = 3
    assert sbom_data["total_spare_qty_sum"] == 3.0

    wear_item = next(it for it in sbom_data["items"] if it["material_id"] == wear_mat)
    assert wear_item["is_wear_part"] is True
    assert wear_item["spare_qty"] == 1.0
