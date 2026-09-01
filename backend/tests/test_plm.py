import io
import uuid


def test_material_item_and_revision_lifecycle(client, admin_headers):
    """测试对标 Teamcenter 的物料两层架构 (Item + ItemRevision) 与生命周期流转"""
    # 1. 创建物料，验证自动创建初始版本 Rev A (DRAFT)
    unique_code = f"VALVE-{uuid.uuid4().hex[:6].upper()}"
    res_create = client.post("/api/v1/materials", json={
        "code": unique_code,
        "name": "高压电磁换向阀",
        "spec": "70MPa DN6",
        "category": "SELF_MADE",
        "unit": "件",
        "pressure_rating": "70MPa",
        "drawing_no": "DWG-V-001",
        "cost_price": 4500.0,
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_create.status_code == 200
    mat = res_create.json()["data"]
    mat_id = mat["id"]
    assert mat["code"] == unique_code
    assert mat["revision"] == "A"
    assert mat["lifecycle_state"] == "DRAFT"
    assert mat["spec"] == "70MPa DN6"

    # 2. 在 DRAFT 状态下允许原地更新工程属性
    res_up = client.put(f"/api/v1/materials/{mat_id}", json={
        "spec": "70MPa DN6 G3/8 (修改版)",
        "cost_price": 4800.0
    }, headers=admin_headers)
    assert res_up.status_code == 200
    assert res_up.json()["data"]["cost_price"] == 4800.0

    # 3. 发布版本 Rev A -> 状态变为 RELEASED 并锁定
    revisions = client.get(f"/api/v1/materials/{mat_id}/revisions", headers=admin_headers).json()["data"]
    assert len(revisions) == 1
    rev_a_id = revisions[0]["id"]

    res_rel = client.post(f"/api/v1/materials/{mat_id}/revisions/{rev_a_id}/release", json={}, headers=admin_headers)
    assert res_rel.status_code == 200
    assert res_rel.json()["data"]["lifecycle_state"] == "RELEASED"

    # 4. 验证已发布版本物理锁定禁写（Freeze on Release）：原地修改直接拦截拒绝 (20005)
    res_locked_edit = client.put(f"/api/v1/materials/{mat_id}", json={
        "spec": "尝试原地篡改已发布版本"
    }, headers=admin_headers)
    assert res_locked_edit.json()["code"] == 20005

    # 5. 执行 Teamcenter 风格 Revise 派生新版本 Rev B
    res_revise = client.post(f"/api/v1/materials/{mat_id}/revise", json={
        "new_revision": "B",
        "spec": "100MPa DN6 高耐压改进版",
        "pressure_rating": "100MPa",
        "change_order_no": "ECO-2026-008",
        "notes": "耐压等级升级为 100MPa"
    }, headers=admin_headers)
    assert res_revise.status_code == 200
    mat_b = res_revise.json()["data"]
    assert mat_b["revision"] == "B"
    assert mat_b["lifecycle_state"] == "DRAFT"
    assert mat_b["spec"] == "100MPa DN6 高耐压改进版"

    # 6. 查询版本链历史列表，验证历史完整性
    res_rev_list = client.get(f"/api/v1/materials/{mat_id}/revisions", headers=admin_headers)
    assert res_rev_list.status_code == 200
    revs = res_rev_list.json()["data"]
    assert len(revs) == 2
    # Rev B 为当前生效草稿，Rev A 为已发布历史
    rev_codes = [r["revision"] for r in revs]
    assert "B" in rev_codes and "A" in rev_codes


def test_bom_family_lineage_and_diff_and_effective(client, admin_headers):
    """测试 BOM 家族谱系、版本约束、发布锁定、升版与 BOM Diff 对比"""
    # 1. 准备母件与子件物料
    code_root = f"PRD-BENCH-{uuid.uuid4().hex[:6].upper()}"
    res_root = client.post("/api/v1/materials", json={
        "code": code_root, "name": "智能测试台整机", "category": "PRODUCT", "revision": "A", "lifecycle_state": "RELEASED"
    }, headers=admin_headers)
    root_mat_id = res_root.json()["data"]["id"]

    code_sub1 = f"PART-PUMP-{uuid.uuid4().hex[:6].upper()}"
    res_sub1 = client.post("/api/v1/materials", json={
        "code": code_sub1, "name": "增压泵", "category": "PURCHASED"
    }, headers=admin_headers)
    sub1_id = res_sub1.json()["data"]["id"]

    code_sub2 = f"PART-VALVE-{uuid.uuid4().hex[:6].upper()}"
    res_sub2 = client.post("/api/v1/materials", json={
        "code": code_sub2, "name": "单向阀", "category": "SELF_MADE"
    }, headers=admin_headers)
    sub2_id = res_sub2.json()["data"]["id"]

    code_sub3 = f"PART-SENSOR-{uuid.uuid4().hex[:6].upper()}"
    res_sub3 = client.post("/api/v1/materials", json={
        "code": code_sub3, "name": "高压传感器", "category": "PURCHASED"
    }, headers=admin_headers)
    sub3_id = res_sub3.json()["data"]["id"]

    # 2. 创建 BOM V1.0 (包含 sub1 和 sub2)
    res_bom1 = client.post("/api/v1/boms", json={
        "material_id": root_mat_id,
        "version": "V1.0",
        "status": "DRAFT",
        "items": [
            {"child_material_id": sub1_id, "quantity": 1.0, "position_no": "10"},
            {"child_material_id": sub2_id, "quantity": 2.0, "position_no": "20"},
        ]
    }, headers=admin_headers)
    assert res_bom1.status_code == 200
    bom1 = res_bom1.json()["data"]
    bom1_id = bom1["id"]
    family_id = bom1["bom_family_id"]
    assert family_id.startswith("BOM-FAM-")
    assert len(bom1["items"]) == 2

    # 3. 校验唯一性约束: 同一物料重复创建 V1.0 应拒绝 (20004)
    res_dup = client.post("/api/v1/boms", json={
        "material_id": root_mat_id,
        "version": "V1.0"
    }, headers=admin_headers)
    assert res_dup.json()["code"] == 20004

    # 4. 发布 BOM V1.0
    res_rel_b1 = client.post(f"/api/v1/boms/{bom1_id}/release", json={}, headers=admin_headers)
    assert res_rel_b1.status_code == 200
    assert res_rel_b1.json()["data"]["status"] == "RELEASED"
    assert res_rel_b1.json()["data"]["is_current_effective"] is True

    # 5. 校验已发布 BOM 锁定禁写 (20005)
    res_locked_bom = client.put(f"/api/v1/boms/{bom1_id}", json={
        "notes": "尝试篡改已发布BOM"
    }, headers=admin_headers)
    assert res_locked_bom.json()["code"] == 20005

    # 6. 极速查询当前生效已发布 BOM (对标 SAP ERP 接口)
    res_eff = client.get(f"/api/v1/boms/effective?material_id={root_mat_id}", headers=admin_headers)
    assert res_eff.status_code == 200
    assert res_eff.json()["data"]["id"] == bom1_id
    assert res_eff.json()["data"]["version"] == "V1.0"

    # 7. BOM 升版派生 V2.0 (克隆子项，并调整零部件: 增加 sub3，修改 sub2 用量为 4.0，移除 sub1)
    res_rev_bom = client.post(f"/api/v1/boms/{bom1_id}/revise", json={
        "new_version": "V2.0",
        "notes": "升级双传感器与大流量阀门"
    }, headers=admin_headers)
    assert res_rev_bom.status_code == 200
    bom2 = res_rev_bom.json()["data"]
    bom2_id = bom2["id"]
    assert bom2["version"] == "V2.0"
    assert bom2["status"] == "DRAFT"
    assert bom2["bom_family_id"] == family_id

    # 在草稿 V2.0 中调整明细: 移除 sub1，修改 sub2 数量为 4.0，新增 sub3
    res_up_b2 = client.put(f"/api/v1/boms/{bom2_id}", json={
        "items": [
            {"child_material_id": sub2_id, "quantity": 4.0, "position_no": "20"},
            {"child_material_id": sub3_id, "quantity": 2.0, "position_no": "30"},
        ]
    }, headers=admin_headers)
    assert res_up_b2.status_code == 200

    # 8. BOM Diff 版本差异对比 (比较 V1.0 与 V2.0)
    res_diff = client.get(f"/api/v1/boms/compare/diff?base_bom_id={bom1_id}&target_bom_id={bom2_id}", headers=admin_headers)
    assert res_diff.status_code == 200
    diff_data = res_diff.json()["data"]
    diff_items = {item["child_material_id"]: item for item in diff_data["diff_items"]}

    # sub1 在 V2.0 被移除 -> REMOVED
    assert diff_items[sub1_id]["diff_type"] == "REMOVED"
    # sub2 用量从 2.0 变为 4.0 -> MODIFIED
    assert diff_items[sub2_id]["diff_type"] == "MODIFIED"
    assert diff_items[sub2_id]["old_quantity"] == 2.0
    assert diff_items[sub2_id]["new_quantity"] == 4.0
    # sub3 新增 -> ADDED
    assert diff_items[sub3_id]["diff_type"] == "ADDED"

    # 9. 发布 V2.0，验证自动原子切换生效版本
    res_rel_b2 = client.post(f"/api/v1/boms/{bom2_id}/release", json={}, headers=admin_headers)
    assert res_rel_b2.status_code == 200
    assert res_rel_b2.json()["data"]["is_current_effective"] is True

    # 再次查询当前生效 BOM 应为 V2.0
    res_eff2 = client.get(f"/api/v1/boms/effective?material_id={root_mat_id}", headers=admin_headers)
    assert res_eff2.json()["data"]["id"] == bom2_id
    assert res_eff2.json()["data"]["version"] == "V2.0"

    # 10. 获取多级 BOM 树形结构
    res_tree = client.get(f"/api/v1/boms/{bom2_id}/tree", headers=admin_headers)
    assert res_tree.status_code == 200
    assert res_tree.json()["data"]["tree"] is not None


def test_document_first_class_object_and_material_linkage(client, admin_headers):
    """测试对标 Teamcenter 的图文档 (Document) 一等公民对象生命周期与物料主档关联"""
    # 1. 创建图文档主对象 (Document Master)，验证初始创建 Rev A (DRAFT)
    unique_doc_code = f"DOC-DWG-{uuid.uuid4().hex[:6].upper()}"
    res_doc = client.post("/api/v1/documents", json={
        "doc_code": unique_doc_code,
        "doc_name": "70MPa高压换向阀体装配图",
        "doc_type": "2D_CAD",
        "security_level": "INTERNAL",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_doc.status_code == 200
    doc = res_doc.json()["data"]
    doc_id = doc["id"]
    assert doc["doc_code"] == unique_doc_code
    assert doc["revision"] == "A"
    assert doc["lifecycle_state"] == "DRAFT"

    # 2. 模拟文件物理上传
    dummy_file_content = b"Mock DWG Binary Stream for Valve Drawing 70MPa"
    res_upload = client.post(
        "/api/v1/documents/upload",
        files={"file": ("valve_drawing_rev_a.dwg", io.BytesIO(dummy_file_content), "application/octet-stream")},
        headers=admin_headers
    )
    assert res_upload.status_code == 200
    file_info = res_upload.json()["data"]
    assert file_info["file_ext"] == ".dwg"
    assert file_info["file_path"].startswith("/uploads/documents/")

    # 3. 更新草稿版本的图纸文件路径
    res_up_doc = client.put(f"/api/v1/documents/{doc_id}", json={
        "file_name": file_info["file_name"],
        "file_path": file_info["file_path"],
        "file_size": file_info["file_size"],
        "file_ext": file_info["file_ext"]
    }, headers=admin_headers)
    assert res_up_doc.status_code == 200
    assert res_up_doc.json()["data"]["file_name"] == "valve_drawing_rev_a.dwg"

    # 4. 发布图文档版本 Rev A -> 物理锁定 (Freeze on Release)
    revs = client.get(f"/api/v1/documents/{doc_id}/revisions", headers=admin_headers).json()["data"]
    rev_a_id = revs[0]["id"]
    res_rel_doc = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_a_id}/release", json={}, headers=admin_headers)
    assert res_rel_doc.status_code == 200
    assert res_rel_doc.json()["data"]["lifecycle_state"] == "RELEASED"

    # 验证已发布锁定禁写
    res_locked_doc = client.put(f"/api/v1/documents/{doc_id}", json={
        "file_name": "尝试篡改已发布图纸.dwg"
    }, headers=admin_headers)
    assert res_locked_doc.json()["code"] == 20005

    # 5. 图文档改版 (Revise) 派生 Rev B
    res_rev_doc = client.post(f"/api/v1/documents/{doc_id}/revise", json={
        "new_revision": "B",
        "change_order_no": "ECO-2026-009",
        "notes": "升级密封槽公差"
    }, headers=admin_headers)
    assert res_rev_doc.status_code == 200
    doc_b = res_rev_doc.json()["data"]
    assert doc_b["revision"] == "B"
    assert doc_b["lifecycle_state"] == "DRAFT"

    # 6. 将受控图文档关联到物料主档 (ItemRevision.document_id)
    mat_code = f"MAT-LINK-{uuid.uuid4().hex[:6].upper()}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "关联受控图纸阀体",
        "category": "SELF_MADE",
        "document_id": doc_id,
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_mat.status_code == 200
    mat = res_mat.json()["data"]
    # 验证物料的 drawing_no 和 document 自动映射为受控图文档的 doc_code
    assert mat["document_id"] == doc_id
    assert mat["drawing_no"] == unique_doc_code
    assert mat["document"]["doc_code"] == unique_doc_code


def test_ecn_cmii_four_step_change_management(client, admin_headers):
    """测试对标 Teamcenter CMII 的工程变更管理 4 步受控闭环 (申请 -> 审批 -> 执行 -> 生效)"""
    # 1. 准备已发布基准对象: 物料 (Rev A, RELEASED)、图文档 (Rev A, RELEASED)、BOM (V1.0, RELEASED)
    mat_code = f"MAT-ECN-{uuid.uuid4().hex[:6].upper()}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code, "name": "ECN受控阀体", "category": "SELF_MADE", "revision": "A", "lifecycle_state": "RELEASED", "cost_price": 5000.0
    }, headers=admin_headers)
    mat_id = res_mat.json()["data"]["id"]

    doc_code = f"DOC-ECN-{uuid.uuid4().hex[:6].upper()}"
    res_doc = client.post("/api/v1/documents", json={
        "doc_code": doc_code, "doc_name": "ECN受控阀体图纸", "doc_type": "2D_CAD", "revision": "A", "lifecycle_state": "RELEASED"
    }, headers=admin_headers)
    doc_id = res_doc.json()["data"]["id"]

    res_bom = client.post("/api/v1/boms", json={
        "material_id": mat_id, "version": "V1.0", "status": "RELEASED", "is_current_effective": True
    }, headers=admin_headers)
    bom_id = res_bom.json()["data"]["id"]

    # 2. 第一步: 申请编制 ECN (DRAFT)
    res_ecn = client.post("/api/v1/ecn", json={
        "title": "耐压由70MPa升级为100MPa工程变更",
        "change_type": "DESIGN",
        "change_reason": "客户设备工作压力要求由70MPa提升至100MPa，需升级材料壁厚并同步更新BOM与图纸",
        "urgency_level": "URGENT",
        "affected_items": [
            {
                "object_type": "MATERIAL",
                "object_id": mat_id,
                "object_code": mat_code,
                "object_name": "ECN受控阀体",
                "before_revision": "A",
                "after_revision": "B",
                "change_action": "REVISE_UPGRADE",
                "change_desc": "材质壁厚加厚2mm"
            },
            {
                "object_type": "DOCUMENT",
                "object_id": doc_id,
                "object_code": doc_code,
                "object_name": "ECN受控阀体图纸",
                "before_revision": "A",
                "after_revision": "B",
                "change_action": "REVISE_UPGRADE",
                "change_desc": "更新公差与技术要求标注"
            },
            {
                "object_type": "BOM",
                "object_id": bom_id,
                "object_code": res_bom.json()["data"]["bom_code"],
                "object_name": "ECN受控阀体BOM",
                "before_revision": "V1.0",
                "after_revision": "V2.0",
                "change_action": "REVISE_UPGRADE",
                "change_desc": "子件替换"
            }
        ]
    }, headers=admin_headers)
    assert res_ecn.status_code == 200
    ecn = res_ecn.json()["data"]
    ecn_id = ecn["id"]
    assert ecn["status"] == "DRAFT"
    assert len(ecn["affected_items"]) == 3
    aff_mat = ecn["affected_items"][0]
    aff_doc = ecn["affected_items"][1]
    aff_bom = ecn["affected_items"][2]

    # 3. 提交审批 (DRAFT -> IN_REVIEW)
    res_sub = client.post(f"/api/v1/ecn/{ecn_id}/submit", json={"notes": "请总工尽快签审"}, headers=admin_headers)
    assert res_sub.status_code == 200
    assert res_sub.json()["data"]["status"] == "IN_REVIEW"

    # 4. 第二步: 主管/总工审批 (IN_REVIEW -> EXECUTING)
    res_rev = client.post(f"/api/v1/ecn/{ecn_id}/review", json={
        "approved": True,
        "review_opinion": "方案合理，批准变更，请工程师执行改版派生。"
    }, headers=admin_headers)
    assert res_rev.status_code == 200
    assert res_rev.json()["data"]["status"] == "EXECUTING"

    # 5. 第三步: 执行阶段 - 使用一键 Auto-Revise 为受影响对象派生新版实体
    res_auto_mat = client.post(f"/api/v1/ecn/{ecn_id}/affected-items/{aff_mat['id']}/auto-revise", headers=admin_headers)
    assert res_auto_mat.status_code == 200

    res_auto_doc = client.post(f"/api/v1/ecn/{ecn_id}/affected-items/{aff_doc['id']}/auto-revise", headers=admin_headers)
    assert res_auto_doc.status_code == 200

    res_auto_bom = client.post(f"/api/v1/ecn/{ecn_id}/affected-items/{aff_bom['id']}/auto-revise", headers=admin_headers)
    assert res_auto_bom.status_code == 200

    # 校验此时派生的新版本为草稿状态 DRAFT
    mat_detail = client.get(f"/api/v1/materials/{mat_id}", headers=admin_headers).json()["data"]
    assert mat_detail["revision"] == "B"
    assert mat_detail["lifecycle_state"] == "DRAFT"

    # 6. 第四步: 终验生效 (EXECUTING -> EFFECTIVE) 批量原子激活并发布锁定
    res_eff = client.post(f"/api/v1/ecn/{ecn_id}/make-effective", json={"notes": "全部改版完成并通过打压验证，批准正式发布生效"}, headers=admin_headers)
    assert res_eff.status_code == 200
    assert res_eff.json()["data"]["status"] == "EFFECTIVE"

    # 7. 终验后校验: 物料、图文档、BOM 的新版本均自动变为 RELEASED 且为当前生效版本
    mat_after = client.get(f"/api/v1/materials/{mat_id}", headers=admin_headers).json()["data"]
    assert mat_after["revision"] == "B"
    assert mat_after["lifecycle_state"] == "RELEASED"

    doc_after = client.get(f"/api/v1/documents/{doc_id}", headers=admin_headers).json()["data"]
    assert doc_after["revision"] == "B"
    assert doc_after["lifecycle_state"] == "RELEASED"

    bom_eff = client.get(f"/api/v1/boms/effective?material_id={mat_id}", headers=admin_headers).json()["data"]
    assert bom_eff["version"] == "V2.0"
    assert bom_eff["status"] == "RELEASED"


def test_stock_movement_ledger_and_single_write_entry_protection(client, admin_headers):
    """测试对标 SAP ERP 的凭证驱动库存模型: mm_erp_stock_movement 收发存流水台账与主数据单写入口保护"""
    # 1. 创建物料，带有初始库存 10.0
    mat_code = f"MAT-STOCK-{uuid.uuid4().hex[:6].upper()}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "高压密封O型圈",
        "category": "PURCHASED",
        "unit": "件",
        "stock_qty": 10.0,
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_mat.status_code == 200
    mat = res_mat.json()["data"]
    mat_id = mat["id"]
    assert mat["stock_qty"] == 10.0

    # 验证系统自动记录了首笔期初库存建账凭证
    res_summary = client.get(f"/api/v1/stock-movements/material/{mat_id}/summary", headers=admin_headers)
    assert res_summary.status_code == 200
    sum_data = res_summary.json()["data"]
    assert sum_data["current_stock"] == 10.0
    assert sum_data["total_in"] == 10.0
    assert len(sum_data["recent_movements"]) >= 1
    assert sum_data["recent_movements"][0]["movement_type"] == "INITIAL_STOCK"

    # 2. 验证防篡改约束: 尝试通过直接 PUT 修改物料主档库存字段，必须被拦截拒绝 (30002)
    res_illegal_edit = client.put(f"/api/v1/materials/{mat_id}", json={
        "stock_qty": 999.0
    }, headers=admin_headers)
    assert res_illegal_edit.json()["code"] == 30002

    # 3. 通过正规出入库凭证进行【工单领料出库 (OUT_WORK_ORDER)】- 领用 3 件
    res_issue = client.post("/api/v1/stock-movements", json={
        "material_id": mat_id,
        "movement_type": "OUT_WORK_ORDER",
        "quantity": 3.0,
        "source_doc_type": "WORK_ORDER",
        "source_doc_no": "WO-2026-0818-01",
        "warehouse_location": "A-01-02",
        "notes": "试验台总装领料"
    }, headers=admin_headers)
    assert res_issue.status_code == 200
    mov_issue = res_issue.json()["data"]
    assert mov_issue["before_stock"] == 10.0
    assert mov_issue["quantity"] == -3.0
    assert mov_issue["after_stock"] == 7.0

    # 验证物料主档只读缓存已原子更新为 7.0
    mat_check1 = client.get(f"/api/v1/materials/{mat_id}", headers=admin_headers).json()["data"]
    assert mat_check1["stock_qty"] == 7.0

    # 4. 尝试超额出库 (当前结存 7.0，尝试出库 50.0) -> 应拦截拒绝 (30001)
    res_over_issue = client.post("/api/v1/stock-movements", json={
        "material_id": mat_id,
        "movement_type": "OUT_WORK_ORDER",
        "quantity": 50.0,
        "source_doc_no": "WO-2026-0818-02"
    }, headers=admin_headers)
    assert res_over_issue.json()["code"] == 30001

    # 5. 通过正规出入库凭证进行【采购入库 (IN_PURCHASE)】- 补充入库 5 件
    res_receipt = client.post("/api/v1/stock-movements", json={
        "material_id": mat_id,
        "movement_type": "IN_PURCHASE",
        "quantity": 5.0,
        "source_doc_type": "PURCHASE_ORDER",
        "source_doc_no": "PO-20260901-001",
        "warehouse_location": "A-01-02",
        "batch_no": "BAT-202609-01",
        "notes": "供应商批次到货入库"
    }, headers=admin_headers)
    assert res_receipt.status_code == 200
    mov_receipt = res_receipt.json()["data"]
    assert mov_receipt["before_stock"] == 7.0
    assert mov_receipt["quantity"] == 5.0
    assert mov_receipt["after_stock"] == 12.0

    # 6. 查询物料收发存总账流水与凭证列表
    res_summary2 = client.get(f"/api/v1/stock-movements/material/{mat_id}/summary", headers=admin_headers)
    assert res_summary2.status_code == 200
    sum_data2 = res_summary2.json()["data"]
    assert sum_data2["current_stock"] == 12.0
    assert sum_data2["total_in"] == 15.0   # 10.0 (初始) + 5.0 (采购)
    assert sum_data2["total_out"] == 3.0   # 3.0 (领料)
    assert len(sum_data2["recent_movements"]) == 3


def test_bom_circular_dependency_validation_and_safe_tree(client, admin_headers):
    """测试 BOM 循环引用（直接自引用、多级祖先循环）校验拦截与递归树防 500 截断"""
    # 1. 准备三个测试物料: Mat A, Mat B, Mat C
    code_a = f"MAT-CYC-A-{uuid.uuid4().hex[:6].upper()}"
    code_b = f"MAT-CYC-B-{uuid.uuid4().hex[:6].upper()}"
    code_c = f"MAT-CYC-C-{uuid.uuid4().hex[:6].upper()}"

    mat_a = client.post("/api/v1/materials", json={"code": code_a, "name": "物料A", "category": "PRODUCT"}, headers=admin_headers).json()["data"]
    mat_b = client.post("/api/v1/materials", json={"code": code_b, "name": "物料B", "category": "SELF_MADE"}, headers=admin_headers).json()["data"]
    mat_c = client.post("/api/v1/materials", json={"code": code_c, "name": "物料C", "category": "SELF_MADE"}, headers=admin_headers).json()["data"]

    # 2. 测试直接自引用拦截：创建 Mat A 的 BOM，子项包含 Mat A 自身 -> 拦截 (20006)
    res_self_ref = client.post("/api/v1/boms", json={
        "material_id": mat_a["id"],
        "version": "V1.0",
        "items": [
            {"child_material_id": mat_a["id"], "quantity": 1.0, "position_no": "0010"}
        ]
    }, headers=admin_headers)
    assert res_self_ref.json()["code"] == 20006
    assert "自引用" in res_self_ref.json()["msg"]

    # 3. 正常建立 A -> B 的 BOM 结构
    res_bom_a = client.post("/api/v1/boms", json={
        "material_id": mat_a["id"],
        "version": "V1.0",
        "status": "RELEASED",
        "is_current_effective": True,
        "items": [
            {"child_material_id": mat_b["id"], "quantity": 2.0, "position_no": "0010"}
        ]
    }, headers=admin_headers)
    assert res_bom_a.status_code == 200
    bom_a_id = res_bom_a.json()["data"]["id"]

    # 4. 测试直接 2 级循环引用：创建 Mat B 的 BOM，尝试将 Mat A 加入其子项 (B -> A) -> 拦截 (20006)
    res_cycle_b_to_a = client.post("/api/v1/boms", json={
        "material_id": mat_b["id"],
        "version": "V1.0",
        "items": [
            {"child_material_id": mat_a["id"], "quantity": 1.0, "position_no": "0010"}
        ]
    }, headers=admin_headers)
    assert res_cycle_b_to_a.json()["code"] == 20006
    assert "循环引用冲突" in res_cycle_b_to_a.json()["msg"]

    # 5. 正常建立 B -> C 的 BOM 结构
    res_bom_b = client.post("/api/v1/boms", json={
        "material_id": mat_b["id"],
        "version": "V1.0",
        "status": "RELEASED",
        "is_current_effective": True,
        "items": [
            {"child_material_id": mat_c["id"], "quantity": 3.0, "position_no": "0010"}
        ]
    }, headers=admin_headers)
    assert res_bom_b.status_code == 200
    bom_b_id = res_bom_b.json()["data"]["id"]

    # 6. 测试多级 3 级循环引用：创建 Mat C 的 BOM，尝试将顶层祖先 Mat A 加入其子项 (C -> A 形成 A->B->C->A) -> 拦截 (20006)
    res_cycle_c_to_a = client.post("/api/v1/boms", json={
        "material_id": mat_c["id"],
        "version": "V1.0",
        "items": [
            {"child_material_id": mat_a["id"], "quantity": 1.0, "position_no": "0010"}
        ]
    }, headers=admin_headers)
    assert res_cycle_c_to_a.json()["code"] == 20006
    assert "循环引用冲突" in res_cycle_c_to_a.json()["msg"]

    # 7. 测试 update_bom 时的自引用与多级循环拦截
    # 先正常创建 C 的草稿 BOM
    res_bom_c = client.post("/api/v1/boms", json={
        "material_id": mat_c["id"],
        "version": "V1.0",
        "status": "DRAFT",
        "items": []
    }, headers=admin_headers)
    bom_c_id = res_bom_c.json()["data"]["id"]

    # 尝试通过 update_bom 将 C 的子项修改为 C 自身 -> 拦截 (20006)
    res_up_self = client.put(f"/api/v1/boms/{bom_c_id}", json={
        "items": [{"child_material_id": mat_c["id"], "quantity": 1.0}]
    }, headers=admin_headers)
    assert res_up_self.json()["code"] == 20006

    # 尝试通过 update_bom 将 C 的子项修改为祖先 A -> 拦截 (20006)
    res_up_cycle = client.put(f"/api/v1/boms/{bom_c_id}", json={
        "items": [{"child_material_id": mat_a["id"], "quantity": 1.0}]
    }, headers=admin_headers)
    assert res_up_cycle.json()["code"] == 20006

    # 8. 测试 get_bom_tree 树形展开时的安全防御（保证不抛 500 RecursionError）
    tree_res = client.get(f"/api/v1/boms/{bom_a_id}/tree", headers=admin_headers)
    assert tree_res.status_code == 200
    tree_data = tree_res.json()["data"]["tree"]
    assert tree_data["material_id"] == mat_a["id"]
    assert len(tree_data["children"]) == 1
    child_b_node = tree_data["children"][0]
    assert child_b_node["material_id"] == mat_b["id"]
    assert len(child_b_node["children"]) == 1
    child_c_node = child_b_node["children"][0]
    assert child_c_node["material_id"] == mat_c["id"]


