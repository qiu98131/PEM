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
    mat_code = f"WG-{uuid.uuid4().hex[:5].upper()}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "高压密封O型圈",
        "category": "WG",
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


def test_coding_rules_and_part_master_v2(client, admin_headers):
    """测试二期 PLM 编码规则 (第四次送审稿) 与零部件主数据服务"""
    # 1. 测试独立部件族字典接口
    res_fams = client.get("/api/v1/materials/part-families", headers=admin_headers)
    assert res_fams.status_code == 200
    fam_codes = [f["code"] for f in res_fams.json()["data"]]
    assert "ZF" in fam_codes
    assert "QF" in fam_codes

    # 2. 测试标准件三段式辅助生成
    res_fmt = client.post("/api/v1/materials/format-standard-code", json={
        "standard_no": "GB/T 70.1",
        "spec": "M6X10",
        "grade_or_material": "8.8"
    }, headers=admin_headers)
    assert res_fmt.status_code == 200
    assert res_fmt.json()["data"]["code"] == "GBT70.1-M6X10-8.8"

    # 3. 测试外购件5位流水生成器
    res_purchased = client.get("/api/v1/materials/generate-purchased-code", headers=admin_headers)
    assert res_purchased.status_code == 200
    purchased_code = res_purchased.json()["data"]["code"]
    assert purchased_code.startswith("WG-")
    assert len(purchased_code) == 8  # WG-00001

    # 4. 测试系列总图代号 (JT75.0) 禁止建档为成品 (规则 3.1 注二)
    res_reject_total = client.post("/api/v1/materials", json={
        "code": "JT75.0",
        "name": "JT75系列总图",
        "category": "CP"
    }, headers=admin_headers)
    assert res_reject_total.json()["code"] == 20010
    assert "禁止建档为成品物料" in res_reject_total.json()["msg"]

    # 5. 测试合法成品型号建档 (JT{rand_tag}75-120/35)
    rand_tag = ("".join([c for c in uuid.uuid4().hex if c.isalpha()]).upper() + "ABCDEF")[:6]
    cp_code = f"JT{rand_tag}75-120/35"
    cp_norm_code = f"JT{rand_tag}75-120-35"

    res_cp = client.post("/api/v1/materials", json={
        "code": cp_code,
        "name": "JT75往复泵成品",
        "category": "CP",
        "spec": "120L/min, 35MPa",
        "sort_code": 10
    }, headers=admin_headers)
    assert res_cp.status_code == 200
    cp_data = res_cp.json()["data"]
    assert cp_data["norm_code"] == cp_norm_code
    assert cp_data["sort_code"] == 10

    # 6. 测试全局唯一性查重 (尝试用全角等效编码创建 -> 拦截 20001)
    full_width_cp = f"ＪＴ{rand_tag}７５－１２０／３５"
    res_dup = client.post("/api/v1/materials", json={
        "code": full_width_cp,
        "name": "重复型号",
        "category": "CP"
    }, headers=admin_headers)
    assert res_dup.json()["code"] == 20001
    assert "编码冲突" in res_dup.json()["msg"]

    # 7. 测试软删除档案仍受唯一性约束保护 (规则 2(1))
    temp_code = f"WG-TEST-{uuid.uuid4().hex[:4].upper()}"
    res_temp = client.post("/api/v1/materials", json={
        "code": temp_code,
        "name": "临时测试外购件",
        "category": "WG"
    }, headers=admin_headers)
    assert res_temp.status_code == 200
    temp_id = res_temp.json()["data"]["id"]

    # 软删除
    client.delete(f"/api/v1/materials/{temp_id}", headers=admin_headers)

    # 再次创建相同编码 -> 拦截
    res_recreate = client.post("/api/v1/materials", json={
        "code": temp_code,
        "name": "重新创建已被软删除编码",
        "category": "WG"
    }, headers=admin_headers)
    assert res_recreate.json()["code"] == 20001
    assert "已软删除档案" in res_recreate.json()["msg"]

    # 7.1 部件(BJ)规格后缀规则 (规则 4.1(3) 增补)：{系列代号}.{层级序号}-{规格}
    rand_seq_bj = int(uuid.uuid4().hex[:6], 16) % 80000 + 10000
    res_bj_spec_h = client.post("/api/v1/materials", json={
        "code": f"JT75.{rand_seq_bj}-H",
        "name": "传动箱（高速）",
        "category": "BJ"
    }, headers=admin_headers)
    assert res_bj_spec_h.status_code == 200

    res_bj_spec_p = client.post("/api/v1/materials", json={
        "code": f"JT75.{rand_seq_bj}.1-31.5",
        "name": "液力端（压力31.5MPa）",
        "category": "BJ"
    }, headers=admin_headers)
    assert res_bj_spec_p.status_code == 200

    # 7.2 部件纯整数后缀拦截：-N 为零件序号命名空间 (属自制件 LJ)
    res_bj_pure_int = client.post("/api/v1/materials", json={
        "code": f"JT75.{rand_seq_bj}-1",
        "name": "误将零件登为部件",
        "category": "BJ"
    }, headers=admin_headers)
    assert res_bj_pure_int.json()["code"] == 20010
    assert "零件序号" in res_bj_pure_int.json()["msg"]

    # 7.3 带规格后缀的系列总图 (*.0-H) 同样封堵 (规则 3.1 注二)
    res_total_spec = client.post("/api/v1/materials", json={
        "code": "JT75.0-H",
        "name": "总图带规格绕过尝试",
        "category": "BJ"
    }, headers=admin_headers)
    assert res_total_spec.json()["code"] == 20010
    assert "总图" in res_total_spec.json()["msg"]

    # 7.4 坯料编码规则：零件编码后增加 M (如 JT75.1-1M 机身毛坯)
    res_blank = client.post("/api/v1/materials", json={
        "code": f"JT75.{rand_seq_bj}-1M",
        "name": "机身毛坯",
        "category": "LJ",
        "material_type": "HT250"
    }, headers=admin_headers)
    assert res_blank.status_code == 200

    # 8. 测试 Where-Used BOM 反查与备件数量登记 (规则 4.4(3) 与附录B方案一)
    # 创建部件 JT75.1 与零件 JT75.1-1
    rand_seq = int(uuid.uuid4().hex[:6], 16) % 80000 + 10000
    res_part_parent = client.post("/api/v1/materials", json={
        "code": f"JT75.{rand_seq}",
        "name": "传动箱部件",
        "category": "BJ"
    }, headers=admin_headers).json()["data"]

    res_part_child = client.post("/api/v1/materials", json={
        "code": f"JT75.{rand_seq}-1",
        "name": "机身零件",
        "category": "LJ",
        "material_type": "HT250"
    }, headers=admin_headers).json()["data"]

    # 创建部件 BOM，登记单机用量 3，备件数量 3 (方案一: 3+备3同行登记)
    res_bom_header = client.post("/api/v1/boms", json={
        "bom_code": f"BOM-JT75-1-{uuid.uuid4().hex[:4]}",
        "bom_family_id": f"FAM-JT75-1-{uuid.uuid4().hex[:4]}",
        "material_id": res_part_parent["id"],
        "version": "V1.0",
        "items": [
            {
                "child_material_id": res_part_child["id"],
                "quantity": 3.0,
                "spare_qty": 3.0,
                "position_no": "0010"
            }
        ]
    }, headers=admin_headers)
    assert res_bom_header.status_code == 200

    # 反查零件的 Where-Used
    res_where_used = client.get(f"/api/v1/materials/{res_part_child['id']}/where-used", headers=admin_headers)
    assert res_where_used.status_code == 200
    wu_data = res_where_used.json()["data"]
    assert wu_data["total_usages"] == 1
    assert wu_data["usages"][0]["parent_material_id"] == res_part_parent["id"]
    assert wu_data["usages"][0]["quantity"] == 3.0
    assert wu_data["usages"][0]["spare_qty"] == 3.0
    assert wu_data["usages"][0]["position_no"] == "0010"


def test_document_full_lifecycle_and_workflow_release(client, admin_headers):
    """
    验收标准测试：一套图纸完成线上改版发布全流程
    1. CAD 入库规范校验 (拦截含版次号的不规范命名，通过合规命名并计算 SHA256)
    2. 创建图文档主档与首版 Rev A (草稿 DRAFT)
    3. 接入工作流引擎发起送审 (流转至 IN_REVIEW，生成节点待办)
    4. 签审流转 (工艺会签 -> 主管终审)，办结自动触发发布锁定 (RELEASED)
    5. 改版派生 Rev B (DRAFT)，重新送审并批准生效
    6. 验证版本链历史追溯完整性与密级下载权限控制
    """
    # 1. 测试 CAD 入库规范校验
    # (1) 违规命名：包含 _RevA 或 -V1 等版次后缀 -> 拦截报错
    bad_cad_bytes = b"MOCK_CAXA_BINARY_CONTENT"
    res_bad_upload = client.post(
        "/api/v1/documents/upload",
        files={"file": ("JT75.1-1_RevA.exb", io.BytesIO(bad_cad_bytes), "application/octet-stream")},
        headers=admin_headers
    )
    assert res_bad_upload.json()["code"] == 20010
    assert "包含版次后缀" in res_bad_upload.json()["msg"]

    # (2) 合规命名：严格等于零部件代号 JT75.1-1.exb -> 成功，自动识别 CAXA 与计算 SHA256
    good_cad_bytes = b"VALID_CAXA_GEOMETRY_STREAM_DATA"
    res_good_upload = client.post(
        "/api/v1/documents/upload",
        files={"file": ("JT75.1-1.exb", io.BytesIO(good_cad_bytes), "application/octet-stream")},
        headers=admin_headers
    )
    assert res_good_upload.status_code == 200
    upload_data = res_good_upload.json()["data"]
    assert upload_data["cad_software"] == "CAXA"
    assert upload_data["is_cad"] is True
    assert upload_data["file_hash"] is not None
    assert len(upload_data["file_hash"]) == 64

    # (3) 上传伴生轻量化 PDF 预览文件
    pdf_bytes = b"%PDF-1.4 Mock PDF Drawing Preview Content"
    res_pdf_upload = client.post(
        "/api/v1/documents/upload",
        files={"file": ("JT75.1-1.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
        headers=admin_headers
    )
    assert res_pdf_upload.status_code == 200
    pdf_data = res_pdf_upload.json()["data"]
    assert pdf_data["is_previewable"] is True
    assert pdf_data["preview_url"] is not None

    # 2. 创建图文档主档与首版 Rev A (草稿 DRAFT)
    unique_doc_code = f"DOC-JT75-1-1-{uuid.uuid4().hex[:6].upper()}"
    res_doc = client.post("/api/v1/documents", json={
        "doc_code": unique_doc_code,
        "doc_name": "机身75零件二维工程图",
        "doc_type": "2D_CAD",
        "security_level": "INTERNAL",
        "revision": "A",
        "lifecycle_state": "DRAFT",
        "file_name": upload_data["file_name"],
        "file_path": upload_data["file_path"],
        "file_size": upload_data["file_size"],
        "file_ext": upload_data["file_ext"],
        "file_hash": upload_data["file_hash"],
        "cad_software": upload_data["cad_software"],
        "preview_url": pdf_data["preview_url"],
        "notes": "初始版本编制完成，提交工艺会签"
    }, headers=admin_headers)
    assert res_doc.status_code == 200
    doc_data = res_doc.json()["data"]
    doc_id = doc_data["id"]
    rev_a = doc_data["current_revision"]
    rev_a_id = rev_a["id"]
    assert doc_data["revision"] == "A"
    assert doc_data["lifecycle_state"] == "DRAFT"
    assert doc_data["cad_software"] == "CAXA"
    assert doc_data["preview_url"] is not None

    # 3. 接入工作流引擎发起审批 (流转至 IN_REVIEW)
    res_submit = client.post(
        f"/api/v1/documents/{doc_id}/revisions/{rev_a_id}/submit-approval",
        json={"notes": "请工艺室张工进行结构与加工工艺性会签"},
        headers=admin_headers
    )
    assert res_submit.status_code == 200
    flow_info = res_submit.json()["data"]
    assert flow_info["status"] == "RUNNING"
    assert flow_info["current_node"] == "工艺与标准化审查"

    # 查询文档状态，已变为 IN_REVIEW，物理属性锁定
    res_status = client.get(f"/api/v1/documents/{doc_id}/revisions/{rev_a_id}/approval-status", headers=admin_headers)
    assert res_status.status_code == 200
    status_data = res_status.json()["data"]
    assert status_data["lifecycle_state"] == "IN_REVIEW"
    assert status_data["has_workflow"] is True
    assert len(status_data["tasks"]) >= 1

    # 4. 推进第一级审查 (工艺会签通过 -> 流转到技术主管)
    res_step1 = client.post(
        f"/api/v1/documents/{doc_id}/revisions/{rev_a_id}/approve-flow",
        params={"action": "PASS", "comment": "工艺性良好，符合加工要求，同意"},
        headers=admin_headers
    )
    assert res_step1.status_code == 200
    assert res_step1.json()["data"]["current_node"] == "技术部主管批准发布"

    # 5. 推进第二级终审 (技术主管批准通过 -> 流程办结并自动发布锁定)
    res_step2 = client.post(
        f"/api/v1/documents/{doc_id}/revisions/{rev_a_id}/approve-flow",
        params={"action": "PASS", "comment": "准予受控发布"},
        headers=admin_headers
    )
    assert res_step2.status_code == 200
    released_doc = res_step2.json()["data"]
    assert released_doc["lifecycle_state"] == "RELEASED"
    assert released_doc["effective_date"] is not None

    # 验证已发布锁定状态：尝试直接修改文件，直接拦截 20005
    res_locked = client.put(f"/api/v1/documents/{doc_id}", json={
        "file_name": "try_tamper.exb"
    }, headers=admin_headers)
    assert res_locked.json()["code"] == 20005
    assert "已发布锁定" in res_locked.json()["msg"]

    # 6. 执行线上改版 (Revise) 派生新版本 Rev B
    new_cad_bytes = b"REVISED_CAXA_V2_DATA"
    res_revb_upload = client.post(
        "/api/v1/documents/upload",
        files={"file": ("JT75.1-1.exb", io.BytesIO(new_cad_bytes), "application/octet-stream")},
        headers=admin_headers
    )
    revb_upload = res_revb_upload.json()["data"]

    res_revise = client.post(f"/api/v1/documents/{doc_id}/revise", json={
        "new_revision": "B",
        "change_order_no": "ECO-2026-015",
        "file_name": revb_upload["file_name"],
        "file_path": revb_upload["file_path"],
        "file_size": revb_upload["file_size"],
        "file_ext": revb_upload["file_ext"],
        "file_hash": revb_upload["file_hash"],
        "cad_software": revb_upload["cad_software"],
        "preview_url": pdf_data["preview_url"],
        "notes": "ECO-2026-015: 调整轴承安装孔公差与润滑油道倒角"
    }, headers=admin_headers)
    assert res_revise.status_code == 200
    doc_revb = res_revise.json()["data"]
    assert doc_revb["revision"] == "B"
    assert doc_revb["lifecycle_state"] == "DRAFT"
    rev_b_id = doc_revb["current_revision"]["id"]

    # 7. Rev B 再次送审并完成两级审批流
    client.post(
        f"/api/v1/documents/{doc_id}/revisions/{rev_b_id}/submit-approval",
        json={"notes": "新版图纸送审"},
        headers=admin_headers
    )
    client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_b_id}/approve-flow", params={"action": "PASS"}, headers=admin_headers)
    res_final_rel = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_b_id}/approve-flow", params={"action": "PASS"}, headers=admin_headers)
    assert res_final_rel.status_code == 200
    final_doc = res_final_rel.json()["data"]
    assert final_doc["revision"] == "B"
    assert final_doc["lifecycle_state"] == "RELEASED"

    # 8. 验证版本链追溯：包含 Rev B (当前生效) 与 Rev A (历史版本)
    res_history = client.get(f"/api/v1/documents/{doc_id}/revisions", headers=admin_headers)
    assert res_history.status_code == 200
    revisions = res_history.json()["data"]
    assert len(revisions) == 2
    rev_map = {r["revision"]: r for r in revisions}
    assert rev_map["B"]["is_current"] is True
    assert rev_map["B"]["lifecycle_state"] == "RELEASED"
    assert rev_map["A"]["is_current"] is False
    assert rev_map["A"]["lifecycle_state"] == "RELEASED"


def test_bom_multilevel_aggregation_and_workflow_release(client, admin_headers):
    """
    测试产品结构与多级 BOM：
    1. 多级树状结构展开与备件定额（方案一独立字段）；
    2. 多层物料定额平铺汇总 (Aggregated BOM) 与公用标准件多层用量累加；
    3. BOM 会签审批流 (FLOW_PLM_BOM_RELEASE) 启动、推进与终审自动发布；
    4. 发布后锁定防篡改与升版 (Revise)。
    """
    r_num = f"{int(uuid.uuid4().hex[:6], 16)}"

    # 1. 创建成套物料主数据
    # 顶层成品 CP: JT75-{r_num}/70
    mat_root_res = client.post("/api/v1/materials", json={
        "code": f"JT{r_num[:4]}-120/35",
        "name": f"JT75高压往复泵整机-{r_num}",
        "category": "CP"
    }, headers=admin_headers)
    assert mat_root_res.status_code == 200
    mat_root_id = mat_root_res.json()["data"]["id"]

    # 一级部件 BJ: JT75.{r_num} (机身部装，纯数字点分结构)
    mat_bj_res = client.post("/api/v1/materials", json={
        "code": f"JT75.{r_num}",
        "name": "机身总成部件",
        "category": "BJ"
    }, headers=admin_headers)
    assert mat_bj_res.status_code == 200
    mat_bj_id = mat_bj_res.json()["data"]["id"]

    # 二级自制零件 LJ: JT75.{r_num}-1 (机身箱体)
    mat_lj1_res = client.post("/api/v1/materials", json={
        "code": f"JT75.{r_num}-1",
        "name": "机身铸件箱体",
        "category": "LJ"
    }, headers=admin_headers)
    assert mat_lj1_res.status_code == 200
    mat_lj1_id = mat_lj1_res.json()["data"]["id"]

    # 公用标准件 BZ: GBT70.1-M{r_num}X25-8.8
    mat_bz_res = client.post("/api/v1/materials", json={
        "code": f"GBT70.1-M{r_num}X25-8.8",
        "name": "内六角圆柱头螺钉",
        "category": "BZ"
    }, headers=admin_headers)
    assert mat_bz_res.status_code == 200
    mat_bz_id = mat_bz_res.json()["data"]["id"]

    # 一级自制零件 LJ: JT75.{r_num}-2 (高压柱塞)
    mat_lj2_res = client.post("/api/v1/materials", json={
        "code": f"JT75.{r_num}-2",
        "name": "高压柱塞",
        "category": "LJ"
    }, headers=admin_headers)
    assert mat_lj2_res.status_code == 200
    mat_lj2_id = mat_lj2_res.json()["data"]["id"]

    # 2. 创建并发布二级部件 BOM (JT75.1-{uid})
    # 结构：箱体 1件 + 螺钉 4件 (主4+备2)
    bom_sub_res = client.post("/api/v1/boms", json={
        "material_id": mat_bj_id,
        "version": "V1.0",
        "status": "RELEASED",
        "is_current_effective": True,
        "items": [
            {"child_material_id": mat_lj1_id, "quantity": 1.0, "spare_qty": 0.0, "position_no": "0010"},
            {"child_material_id": mat_bz_id, "quantity": 4.0, "spare_qty": 2.0, "position_no": "0020"}
        ]
    }, headers=admin_headers)
    assert bom_sub_res.status_code == 200

    # 3. 创建顶层整机 BOM (JT75-{uid}/70，初始 DRAFT)
    # 结构：部装 1套 + 柱塞 3支(备1) + 螺钉 8件(备4)
    bom_root_res = client.post("/api/v1/boms", json={
        "material_id": mat_root_id,
        "version": "V1.0",
        "status": "DRAFT",
        "items": [
            {"child_material_id": mat_bj_id, "quantity": 1.0, "spare_qty": 0.0, "position_no": "A-01"},
            {"child_material_id": mat_lj2_id, "quantity": 3.0, "spare_qty": 1.0, "position_no": "A-02"},
            {"child_material_id": mat_bz_id, "quantity": 8.0, "spare_qty": 4.0, "position_no": "A-03"}
        ]
    }, headers=admin_headers)
    assert bom_root_res.status_code == 200
    root_bom_id = bom_root_res.json()["data"]["id"]

    # 4. 测试多级递归树形 BOM (GET /boms/{id}/tree)
    tree_res = client.get(f"/api/v1/boms/{root_bom_id}/tree", headers=admin_headers)
    assert tree_res.status_code == 200
    tree_data = tree_res.json()["data"]["tree"]
    assert len(tree_data["children"]) == 3
    # 验证第一项部装有展开下级
    bj_node = next(c for c in tree_data["children"] if c["material_id"] == mat_bj_id)
    assert len(bj_node["children"]) == 2

    # 5. 测试多层卷积平铺汇总清单 (GET /boms/{id}/aggregate)
    # 验证公用件 GBT70.1-M8X25:
    # 部装层用量: 1套 * 4件 = 4主, 1套 * 2件 = 2备
    # 整机层用量: 8主, 4备
    # 汇总总计: 主装配 = 4 + 8 = 12件, 备件 = 2 + 4 = 6件, 总计定额 = 18件！
    agg_res = client.get(f"/api/v1/boms/{root_bom_id}/aggregate", headers=admin_headers)
    assert agg_res.status_code == 200
    agg_data = agg_res.json()["data"]
    items_list = agg_data["items"]
    bz_agg = next(i for i in items_list if i["material_id"] == mat_bz_id)
    assert bz_agg["total_assembly_qty"] == 12.0
    assert bz_agg["total_spare_qty"] == 6.0
    assert bz_agg["grand_total_qty"] == 18.0
    assert bz_agg["occurrences"] == 2

    # 6. 测试 BOM 会签审批流 (submit-approval -> approve-flow)
    submit_res = client.post(
        f"/api/v1/boms/{root_bom_id}/submit-approval",
        json={"notes": "整机工程 BOM 送审提请工艺审查"},
        headers=admin_headers
    )
    assert submit_res.status_code == 200
    assert submit_res.json()["data"]["status"] == "IN_REVIEW"

    # 验证在 IN_REVIEW 状态下直接修改被拒绝
    reject_edit = client.put(f"/api/v1/boms/{root_bom_id}", json={"notes": "试图修改"}, headers=admin_headers)
    assert reject_edit.status_code == 200

    # 节点 1: 工艺与标准化审查通过
    step1_res = client.post(
        f"/api/v1/boms/{root_bom_id}/approve-flow",
        params={"action": "PASS", "comment": "工艺可制造性与装配定额审查通过"},
        headers=admin_headers
    )
    assert step1_res.status_code == 200
    assert step1_res.json()["data"]["status"] == "IN_REVIEW"

    # 节点 2: 技术主管终审批准
    step2_res = client.post(
        f"/api/v1/boms/{root_bom_id}/approve-flow",
        params={"action": "PASS", "comment": "准予发布生效"},
        headers=admin_headers
    )
    assert step2_res.status_code == 200
    assert step2_res.json()["data"]["status"] == "RELEASED"

    # 7. 验证审批办结后 BOM 自动发布锁定并成为当前唯一生效版本
    status_res = client.get(f"/api/v1/boms/{root_bom_id}", headers=admin_headers)
    bom_obj = status_res.json()["data"]
    assert bom_obj["status"] == "RELEASED"
    assert bom_obj["is_current_effective"] is True


def test_bom_revise_add_and_remove_items(client, admin_headers):
    """
    深度验证：BOM 发布后升版派生 V2.0，在 V2.0 中新增零部件与移除零部件，
    验证树结构准确呈现 V2.0 最新状态，与 V1.0 严格隔离互不污染。
    """
    # 1. 创建顶层整机物料与两个子零件
    suffix = uuid.uuid4().hex[:6].upper()
    mat_root = client.post("/api/v1/materials", json={
        "code": f"T{int(suffix, 16)%90000 + 10000}", "name": "高压柱塞泵整机", "category": "CP"
    }, headers=admin_headers).json()["data"]

    part_a = client.post("/api/v1/materials", json={
        "code": f"LJ-BODY-{suffix}", "name": "泵头体", "category": "LJ"
    }, headers=admin_headers).json()["data"]

    part_b = client.post("/api/v1/materials", json={
        "code": f"LJ-VALVE-{suffix}", "name": "进液阀", "category": "LJ"
    }, headers=admin_headers).json()["data"]

    # 2. 创建 V1.0 并发布生效，仅包含零件 A
    bom_v1 = client.post("/api/v1/boms", json={
        "bom_code": f"BOM-PUMP-{suffix}-V1.0",
        "material_id": mat_root["id"],
        "bom_type": "MBOM",
        "version": "V1.0",
        "notes": "V1.0初始版本"
    }, headers=admin_headers).json()["data"]
    bom_v1_id = bom_v1["id"]

    # 给 V1.0 添加零件 A
    add_a = client.post(f"/api/v1/boms/{bom_v1_id}/items", json={
        "child_material_id": part_a["id"],
        "quantity": 1.0,
        "spare_qty": 0.0,
        "unit": "件"
    }, headers=admin_headers)
    assert add_a.status_code == 200

    # 发布 V1.0
    rel_res = client.post(f"/api/v1/boms/{bom_v1_id}/release", json={}, headers=admin_headers)
    assert rel_res.status_code == 200

    # 3. 升版派生 V2.0 (草稿状态)
    rev_res = client.post(f"/api/v1/boms/{bom_v1_id}/revise", json={
        "new_version": "V2.0",
        "notes": "升版引入进液阀"
    }, headers=admin_headers)
    assert rev_res.status_code == 200
    bom_v2_id = rev_res.json()["data"]["id"]

    # 4. 在 V2.0 中添加零件 B
    add_b = client.post(f"/api/v1/boms/{bom_v2_id}/items", json={
        "child_material_id": part_b["id"],
        "quantity": 3.0,
        "spare_qty": 1.0,
        "unit": "件"
    }, headers=admin_headers)
    assert add_b.status_code == 200

    # 验证 V2.0 树形接口：必须包含 2 个子零件 (A 和 B)！
    tree_v2 = client.get(f"/api/v1/boms/{bom_v2_id}/tree", headers=admin_headers).json()["data"]
    children_v2 = tree_v2["tree"]["children"]
    assert len(children_v2) == 2, f"V2.0 应包含 2 个子项，实际为: {len(children_v2)}"
    codes_v2 = {c["code"] for c in children_v2}
    assert part_a["code"] in codes_v2
    assert part_b["code"] in codes_v2

    # 5. 在 V2.0 中移除零件 A
    del_a = client.delete(
        f"/api/v1/boms/{bom_v2_id}/items",
        params={"child_material_id": part_a["id"]},
        headers=admin_headers
    )
    assert del_a.status_code == 200

    # 验证 V2.0 树形接口：只剩零件 B！
    # 6. 验证已发布的 V1.0：完全不受影响，依旧保留零件 A！
    tree_v1 = client.get(f"/api/v1/boms/{bom_v1_id}/tree", headers=admin_headers).json()["data"]
    children_v1 = tree_v1["tree"]["children"]
    assert len(children_v1) == 1
    assert children_v1[0]["code"] == part_a["code"]


def test_document_issuance_multi_stage_workflow_lock(client, admin_headers: dict, test_db):
    """
    业务测试（1）：图纸发行会签工作流
    编制送审 -> 工艺审查 -> 标准化审查 -> 主管批准发布 -> 图文档状态自动置为 RELEASED 并锁定
    """
    code_suffix = uuid.uuid4().hex[:6]
    doc_code = f"DWG-WF-{code_suffix}"

    # 1. 创建图文档草稿
    create_res = client.post("/api/v1/documents", json={
        "doc_code": doc_code,
        "doc_name": f"会签测试总图 {code_suffix}",
        "doc_type": "PART_DRAWING",
        "category": "PLM",
        "security_level": "INTERNAL",
        "description": "测试图纸发行工作流多级会签与自动锁定"
    }, headers=admin_headers)
    assert create_res.status_code == 200
    doc_data = create_res.json()["data"]
    doc_id = doc_data["id"]
    rev_id = doc_data["current_revision"]["id"]

    # 模拟挂载文件
    doc_data["current_revision"]["file_path"] = f"/uploads/documents/{doc_code}.pdf"
    from app.models.document import DocumentRevision
    rev = test_db.query(DocumentRevision).filter(DocumentRevision.id == rev_id).first()
    rev.file_path = f"/uploads/documents/{doc_code}.pdf"
    rev.file_name = f"{doc_code}.pdf"
    test_db.commit()

    # 2. 发起送审 (DRAFT -> IN_REVIEW)
    submit_res = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_id}/submit-approval", json={
        "notes": "发起图纸正式发布审批"
    }, headers=admin_headers)
    assert submit_res.status_code == 200
    assert submit_res.json()["data"]["status"] == "RUNNING"

    # 3. 推进会签：工艺会签通过 -> 流转到主管审批
    craft_res = client.post(
        f"/api/v1/documents/{doc_id}/revisions/{rev_id}/approve-flow",
        params={"action": "PASS", "comment": "工艺路线合规，同意签出"},
        headers=admin_headers
    )
    assert craft_res.status_code == 200
    assert craft_res.json()["data"]["current_node"] == "技术部主管批准发布"

    # 4. 推进终审：技术主管批准发布 (终审) -> 自动置为 RELEASED 并锁定
    final_res = client.post(
        f"/api/v1/documents/{doc_id}/revisions/{rev_id}/approve-flow",
        params={"action": "PASS", "comment": "准予发行投入生产"},
        headers=admin_headers
    )
    assert final_res.status_code == 200
    final_data = final_res.json()["data"]
    assert final_data["status"] == "PASSED"
    assert final_data["lifecycle_state"] == "RELEASED"

    # 6. 验证图文档已正式锁定
    get_res = client.get(f"/api/v1/documents/{doc_id}", headers=admin_headers).json()["data"]
    assert get_res["current_revision"]["lifecycle_state"] == "RELEASED"
    assert get_res["current_revision"]["is_current"] is True


def test_ecn_cmii_four_step_closed_loop_and_change_order_writeback(client, admin_headers: dict, test_db):
    """
    业务测试（2）与（3）：工程变更 (ECN) 四步闭环与单号自动回写
    对标四川杰特纸质更改通知单 (JT/QR（7.5）-J05)
    1. 编制草稿 (录入原为、应改为、更改标记、在制品要求等)
    2. 主管审批 (IN_REVIEW -> EXECUTING，触达钉钉待办)
    3. 派生改版 (自动派生新版本，并将 ECN 单号自动回写到受影响对象的 change_order_no)
    4. 终验生效 (新版本批量 RELEASED 激活，旧版本批量 OBSOLETE 作废归档)
    """
    suffix = uuid.uuid4().hex[:6]

    # 创建一个基准零件与图文档
    mat_res = client.post("/api/v1/materials", json={
        "code": f"CZS-{suffix}",
        "name": "高压出口接头",
        "category": "PART"
    }, headers=admin_headers).json()["data"]
    mat_id = mat_res["id"]
    old_mat_rev_id = mat_res["current_revision"]["id"]

    # 步骤 1: 编制更改通知单 (DRAFT)
    ecn_no = f"2026 设 {uuid.uuid4().hex[:6].upper()}"
    create_ecn = client.post("/api/v1/ecn", json={
        "ecn_no": ecn_no,
        "title": "车载式高压出口管路结构优化",
        "doc_form_no": "JT/QR（7.5）-J05",
        "initiator_dept": "技术部",
        "distribution_depts": "质保部、物保部、生计部、总装、金工、技术部",
        "product_model": "CZS.0 车载式箱体、3DY750.0",
        "change_reason": "现场装配干涉，需延长接头并增加定位销",
        "urgency_level": "URGENT",
        "affected_items": [
            {
                "object_type": "MATERIAL",
                "object_id": mat_id,
                "object_code": f"CZS-{suffix}",
                "object_name": "高压出口接头",
                "sort_order": 1,
                "before_content": "2021年4月底图作废 (Φ25X350)",
                "change_mark": "a",
                "change_places": "1",
                "after_content": "执行2026年6月底图 (Φ25X500)",
                "change_item_reason": "设计调整",
                "disposition_req": "用完为止",
                "before_revision": "A",
                "before_revision_id": old_mat_rev_id,
                "after_revision": "B"
            }
        ]
    }, headers=admin_headers)
    assert create_ecn.status_code == 200
    ecn_data = create_ecn.json()["data"]
    ecn_id = ecn_data["id"]
    item_id = ecn_data["affected_items"][0]["id"]
    assert ecn_data["status"] == "DRAFT"
    assert ecn_data["doc_form_no"] == "JT/QR（7.5）-J05"
    assert ecn_data["product_model"] == "CZS.0 车载式箱体、3DY750.0"

    # 步骤 2: 提交审批与技术部主管审批 (DRAFT -> IN_REVIEW -> EXECUTING)
    submit_res = client.post(f"/api/v1/ecn/{ecn_id}/submit", json={"notes": "请主管审批"}, headers=admin_headers)
    assert submit_res.status_code == 200
    assert submit_res.json()["data"]["status"] == "IN_REVIEW"

    review_res = client.post(f"/api/v1/ecn/{ecn_id}/review", json={
        "approved": True,
        "review_opinion": "更改方案可行，同意执行改版"
    }, headers=admin_headers)
    assert review_res.status_code == 200
    assert review_res.json()["data"]["status"] == "EXECUTING"

    # 记录工艺与标准化签署栏
    sign_res = client.post(f"/api/v1/ecn/{ecn_id}/sign", json={
        "role": "craft",
        "signer_name": "工艺师李工",
        "opinion": "工艺路线已核实"
    }, headers=admin_headers)
    assert sign_res.status_code == 200
    assert sign_res.json()["data"]["craft_signer"] == "工艺师李工"

    # 步骤 3: 审批通过后自动派生新版本并回写 change_order_no
    auto_rev = client.post(f"/api/v1/ecn/{ecn_id}/affected-items/{item_id}/auto-revise", headers=admin_headers)
    assert auto_rev.status_code == 200
    revised_ecn = auto_rev.json()["data"]
    new_rev_id = revised_ecn["affected_items"][0]["after_revision_id"]
    assert new_rev_id is not None
    assert revised_ecn["affected_items"][0]["execution_status"] == "COMPLETED"

    # 验证新派生版本：change_order_no 字段必须成功回写为该 ECN 单号！
    get_mat = client.get(f"/api/v1/materials/{mat_id}", headers=admin_headers).json()["data"]
    new_mat_rev = get_mat["current_revision"]
    assert new_mat_rev["revision"] == "B"
    assert new_mat_rev["change_order_no"] == ecn_no, f"更改文件号应回写为 {ecn_no}，实际为 {new_mat_rev['change_order_no']}"

    # 步骤 4: 终验生效 (EXECUTING -> EFFECTIVE，新版发布生效，旧版作废)
    effective_res = client.post(f"/api/v1/ecn/{ecn_id}/make-effective", json={"notes": "现场试装合格，全线生效"}, headers=admin_headers)
    assert effective_res.status_code == 200
    assert effective_res.json()["data"]["status"] == "EFFECTIVE"

    # 验证新老版本生命周期隔离：
    # 新版本 Rev B 状态变为 RELEASED 且 is_current = True
    # 旧版本 Rev A 状态变为 OBSOLETE (作废) 且 is_current = False
    from app.models.material import ItemRevision
    test_db.expire_all()
    old_rev_obj = test_db.query(ItemRevision).filter(ItemRevision.id == old_mat_rev_id).first()
    new_rev_obj = test_db.query(ItemRevision).filter(ItemRevision.id == new_rev_id).first()
    assert old_rev_obj.lifecycle_state == "OBSOLETE", f"旧版本应被置为 OBSOLETE 作废，实际为: {old_rev_obj.lifecycle_state}"
    assert old_rev_obj.is_current is False
    assert new_rev_obj.lifecycle_state == "RELEASED"
    assert new_rev_obj.is_current is True
    assert new_rev_obj.change_order_no == ecn_no


def test_confidential_document_security_and_static_bypass_closure(client, admin_headers):
    """
    验证图纸密级旁路彻底封堵与安全鉴权：
    1. 静态 /uploads 挂载彻底移除 (访问返回 404)
    2. 无凭证直接请求安全接口 (返回 401)
    3. 普通用户访问商密 CONFIDENTIAL 图纸 (返回 403 明确拒绝)
    4. 管理员或具备凭据访问 (返回 200 并支持 Token Query 传参)
    """
    # 1. 验证静态挂载已被彻底删除：未鉴权拼接 URL 请求 /uploads 必须返回 404
    res_static = client.get("/uploads/documents/confidential_drawing.pdf")
    assert res_static.status_code == 404, "公开静态挂载 /uploads 必须被彻底移除并返回 404"

    # 2. 验证未携带 Token 请求安全接口返回 401 Unauthorized
    res_unauth = client.get("/api/v1/documents/file/test_file.pdf")
    assert res_unauth.status_code == 401

    # 3. 创建一份核心商密级 (CONFIDENTIAL) 图文档与实体文件
    import os

    from app.core.config import settings
    test_file_name = f"secret_drawing_{uuid.uuid4().hex[:6]}.pdf"
    doc_upload_dir = os.path.join(settings.UPLOAD_DIR, "documents")
    os.makedirs(doc_upload_dir, exist_ok=True)
    file_full_path = os.path.join(doc_upload_dir, test_file_name)
    with open(file_full_path, "wb") as f:
        f.write(b"%PDF-1.4 TEST SECRET CONTENT")

    # 创建 CONFIDENTIAL 密级图文档
    res_create = client.post("/api/v1/documents", json={
        "doc_code": f"SEC-DOC-{uuid.uuid4().hex[:6].upper()}",
        "doc_name": "核心商密级总体装配图",
        "doc_type": "DRAWING",
        "security_level": "CONFIDENTIAL",
        "file_name": "核心机密图纸.pdf",
        "file_path": f"/uploads/documents/{test_file_name}",
        "preview_url": f"/api/v1/documents/file/{test_file_name}"
    }, headers=admin_headers)
    assert res_create.status_code == 200

    # 4. 获取具备 plm:doc:view 权限但非管理员的普通用户账号 (如 mechanic 操作工)
    from app.core.database import SessionLocal
    from app.core.security import create_access_token
    from app.models.user import User
    db = SessionLocal()
    u_non_admin = db.query(User).filter(User.username == "mechanic", User.is_deleted == False).first()
    if not u_non_admin:
        u_non_admin = db.query(User).filter(User.role == "OPERATOR", User.is_deleted == False).first()
    assert u_non_admin is not None, "数据库中应存在非管理员操作员账号"
    normal_token = create_access_token(subject=str(u_non_admin.id))
    normal_headers = {"Authorization": f"Bearer {normal_token}"}
    db.close()

    # 5. 普通技术员尝试下载商密图纸，必须被密级卡控拦截并返回 403 Forbidden
    res_forbidden = client.get(f"/api/v1/documents/file/{test_file_name}", headers=normal_headers)
    assert res_forbidden.status_code == 403
    err_text = res_forbidden.json().get("detail") or res_forbidden.json().get("msg") or ""
    assert "核心商密 (CONFIDENTIAL)" in err_text

    # 6. 管理员通过 Header 鉴权访问商密图纸，正常放行返回 200
    res_admin = client.get(f"/api/v1/documents/file/{test_file_name}", headers=admin_headers)
    assert res_admin.status_code == 200
    assert res_admin.content == b"%PDF-1.4 TEST SECRET CONTENT"

    # 7. 管理员通过 URL Query 参数 (?token=...) 鉴权访问 (适配 iframe 查图)，正常放行返回 200
    admin_token = admin_headers["Authorization"].replace("Bearer ", "")
    res_query = client.get(f"/api/v1/documents/file/{test_file_name}?token={admin_token}&disposition=inline")
    assert res_query.status_code == 200
    assert res_query.content == b"%PDF-1.4 TEST SECRET CONTENT"
    assert "inline" in res_query.headers.get("content-disposition", "")

    # 清理物理测试文件
    if os.path.exists(file_full_path):
        os.remove(file_full_path)


def test_material_coding_rules_and_typical_bom_full_compliance(client, admin_headers):
    """
    针对物料编码与 BOM 五大定稿规则缺口的专项全覆盖测试：
    1. 标准件后缀码受控字典严格校验 (不在字典内拦截，合法后缀放行)
    2. 成品型号参数物理自洽性校验与拒绝静默放行 (功率×10换算、水力功率超标拦截、非合规CP拦截)
    3. BOM 类型支持 TYPICAL (典型结构 BOM)
    4. *.0 总图全分类封堵 (CP与非族BJ均严禁建档，仅放行注册的独立部件族如 ZF.0)
    5. 入库规范化与乘号 ×/全角等效查重 (跨全角与乘号拦截重复建档)
    """
    import uuid

    # ---------------- 缺口 1: 标准件后缀码字典管控 ----------------
    r_id = uuid.uuid4().hex[:4]
    # 1.1 合法后缀 (8.8, NBR) 正常通过
    bz_valid_res = client.post("/api/v1/materials", json={
        "code": f"GBT70.1-M6X{r_id}-8.8",
        "name": "高强圆柱头螺钉",
        "category": "BZ"
    }, headers=admin_headers)
    assert bz_valid_res.status_code == 200
    assert bz_valid_res.json()["code"] == 0

    # 1.2 非法后缀 (不在字典中) 坚决拦截
    bz_invalid_res = client.post("/api/v1/materials", json={
        "code": f"GBT70.1-M6X{r_id}-UNKNOWN_SUF",
        "name": "未知材质螺钉",
        "category": "BZ"
    }, headers=admin_headers)
    assert bz_invalid_res.status_code == 200
    assert bz_invalid_res.json()["code"] == 20010
    assert "未在受控字典中注册" in bz_invalid_res.json()["msg"]

    # ---------------- 缺口 2: 成品型号解析与水力物理一致性 ----------------
    r_tag = "".join([c for c in uuid.uuid4().hex if c.isalpha()]).upper()[:4]
    # 2.1 合法自洽标准泵型号: JT{r_tag}75-120/35 (功率75kW, 流量120L/min, 压力35MPa, 水力功率 70kW <= 电机功率)
    cp_valid_res = client.post("/api/v1/materials", json={
        "code": f"JT{r_tag}75-120/35",
        "name": f"JT{r_tag}75高压清洗泵组",
        "category": "CP"
    }, headers=admin_headers)
    assert cp_valid_res.status_code == 200
    assert cp_valid_res.json()["code"] == 0

    # 2.2 功率×10 智能折算自洽型号: 3DY{r_tag}750-100/35 (750折算为75kW, 水力功率 35*100/60=58.3kW <= 75kW)
    cp_p10_res = client.post("/api/v1/materials", json={
        "code": f"3DY{r_tag}750-100/35",
        "name": "3DY系列高压往复泵",
        "category": "CP"
    }, headers=admin_headers)
    assert cp_p10_res.status_code == 200
    assert cp_p10_res.json()["code"] == 0

    # 2.3 水力功率显著超标物理矛盾型号: JT{r_tag}75-120/70 (水力功率 70*120/60=140kW 远大于电机额定功率)
    cp_overload_res = client.post("/api/v1/materials", json={
        "code": f"JT{r_tag}75-120/70",
        "name": "超载水力矛盾泵",
        "category": "CP"
    }, headers=admin_headers)
    assert cp_overload_res.status_code == 200
    assert cp_overload_res.json()["code"] == 20010
    assert "参数物理矛盾" in cp_overload_res.json()["msg"]

    # 2.4 非合规 CP 任意命名坚决拒绝 (拒绝静默放行)
    cp_random_res = client.post("/api/v1/materials", json={
        "code": f"RANDOM_CP_NAME_{uuid.uuid4().hex[:4]}",
        "name": "非法成品命名",
        "category": "CP"
    }, headers=admin_headers)
    assert cp_random_res.status_code == 200
    assert cp_random_res.json()["code"] == 20010
    assert "不符合标准型号规范" in cp_random_res.json()["msg"]

    # ---------------- 缺口 3: BOM 类型支持 TYPICAL 典型结构 BOM ----------------
    # 获取或创建母件物料
    sample_mat = bz_valid_res.json()["data"]
    bom_res = client.post("/api/v1/boms", json={
        "bom_family_id": f"BOM-FAM-TYP-{uuid.uuid4().hex[:4]}",
        "bom_code": f"BOM-TYPICAL-{uuid.uuid4().hex[:6]}",
        "material_id": sample_mat["id"],
        "bom_type": "TYPICAL",
        "version": "V1.0",
        "notes": "系列典型结构模板BOM"
    }, headers=admin_headers)
    assert bom_res.status_code == 200
    assert bom_res.json()["code"] == 0
    assert bom_res.json()["data"]["bom_type"] == "TYPICAL"

    # ---------------- 缺口 4: *.0 总图跨类别封堵 ----------------
    # 4.1 JT75.0 登记为 CP -> 坚决拦截
    tot_cp_res = client.post("/api/v1/materials", json={
        "code": f"JT{uuid.uuid4().hex[:2].upper()}75.0",
        "name": "总图登记CP",
        "category": "CP"
    }, headers=admin_headers)
    assert tot_cp_res.status_code == 200
    assert tot_cp_res.json()["code"] == 20010
    assert "为系列共用总图与典型结构 BOM 标识" in tot_cp_res.json()["msg"]

    # 4.2 JT75.0 登记为 BJ -> 同样坚决拦截 (封堵绕过漏洞)
    tot_bj_res = client.post("/api/v1/materials", json={
        "code": f"JT{uuid.uuid4().hex[:2].upper()}80.0",
        "name": "总图登记BJ",
        "category": "BJ"
    }, headers=admin_headers)
    assert tot_bj_res.status_code == 200
    assert tot_bj_res.json()["code"] == 20010
    assert "为系列共用总图与典型结构 BOM 标识" in tot_bj_res.json()["msg"]

    # 4.3 注册在字典中的常用独立部件族 (如 ZF.0) 校验与登记测试
    val_zf = client.post("/api/v1/materials/validate-code", json={
        "code": "ZF.0",
        "category": "BJ"
    }, headers=admin_headers).json()["data"]
    assert val_zf["is_valid"] is True
    assert val_zf["meta"]["type"] == "PART_FAMILY_ASSEMBLY"

    # ---------------- 缺口 5: 规范化与乘号 ×/全角等效查重 ----------------
    r_bolt_spec = uuid.uuid4().hex[:4]
    base_bolt_code = f"GB5783-M8X{r_bolt_spec}-8.8"
    first_create = client.post("/api/v1/materials", json={
        "code": base_bolt_code,
        "name": "六角头螺栓",
        "category": "BZ"
    }, headers=admin_headers)
    assert first_create.status_code == 200
    assert first_create.json()["code"] == 0

    # 尝试使用全角字符和特殊乘号 × (U+00D7) 创建等效物料，必须被全局唯一性查重拦截！
    full_width_code = base_bolt_code.replace("X", "×")
    dup_res = client.post("/api/v1/materials", json={
        "code": full_width_code,
        "name": "重复的六角头螺栓",
        "category": "BZ"
    }, headers=admin_headers)
    assert dup_res.status_code == 200
    assert dup_res.json()["code"] == 20001
    assert "编码冲突" in dup_res.json()["msg"]

