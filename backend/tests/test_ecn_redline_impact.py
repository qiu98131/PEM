import uuid

from app.models.bom import BOMHeader, BOMItem
from app.models.material import ItemRevision, Material
from app.models.work_order import WorkOrder


def test_ecn_redline_impact_analysis_and_apply_flow(client, admin_headers, test_db):
    """
    测试阶段 2.2 全闭环业务：
    1. 编制 BOM 与旧子项
    2. 创建 ECN 并通过审批进入 EXECUTING
    3. 录入 Redline 增删改红线
    4. 执行在制在途库存影响反查引擎 (Impact Analysis)
    5. 一键应用红线生成新版实物 BOM 并验证差异合并
    6. 终验生效闭环
    """
    db = test_db
    unique_suffix = uuid.uuid4().hex[:8]

    try:
        # 1. 创建测试物料
        # 父项装配体
        parent_mat = Material(code=f"ASSY-{unique_suffix}", name="高压测试总成", category="自制件", created_by="admin")
        db.add(parent_mat)
        db.flush()
        parent_rev = ItemRevision(item_id=parent_mat.id, revision="A", lifecycle_state="RELEASED", is_current=True, created_by="admin")
        db.add(parent_rev)
        db.flush()
        parent_mat.current_revision_id = parent_rev.id

        # 子零件 A (将要被 DELETE 剔除，在库有库存 10)
        mat_a = Material(code=f"PART-A-{unique_suffix}", name="旧版低压接头", category="外购件", created_by="admin")
        db.add(mat_a)
        db.flush()
        rev_a = ItemRevision(item_id=mat_a.id, revision="A", stock_qty=10.0, lifecycle_state="RELEASED", is_current=True, created_by="admin")
        db.add(rev_a)
        db.flush()
        mat_a.current_revision_id = rev_a.id

        # 子零件 B (将要被 MODIFY 调增用量，车间有在制工单)
        mat_b = Material(code=f"PART-B-{unique_suffix}", name="高压密封圈", category="标准件", created_by="admin")
        db.add(mat_b)
        db.flush()
        rev_b = ItemRevision(item_id=mat_b.id, revision="A", stock_qty=5.0, lifecycle_state="RELEASED", is_current=True, created_by="admin")
        db.add(rev_b)
        db.flush()
        mat_b.current_revision_id = rev_b.id

        # 子零件 D (将要被 ADD 新增导入)
        mat_d = Material(code=f"PART-D-{unique_suffix}", name="防松锁紧垫圈", category="标准件", created_by="admin")
        db.add(mat_d)
        db.flush()
        rev_d = ItemRevision(item_id=mat_d.id, revision="A", stock_qty=0.0, lifecycle_state="RELEASED", is_current=True, created_by="admin")
        db.add(rev_d)
        db.flush()
        mat_d.current_revision_id = rev_d.id

        # 2. 创建原版本 BOM (V1.0)
        base_bom = BOMHeader(
            bom_family_id=f"BOM-FAM-TEST-{unique_suffix}",
            bom_code=f"BOM-TEST-{unique_suffix}-V1.0",
            material_id=parent_mat.id,
            bom_type="EBOM",
            version="V1.0",
            status="RELEASED",
            is_current_effective=True,
            created_by="admin"
        )
        db.add(base_bom)
        db.flush()

        item_a = BOMItem(bom_id=base_bom.id, child_material_id=mat_a.id, quantity=1.0, unit="件", position_no="POS-01", created_by="admin")
        item_b = BOMItem(bom_id=base_bom.id, child_material_id=mat_b.id, quantity=2.0, unit="件", position_no="POS-02", created_by="admin")
        db.add_all([item_a, item_b])
        db.flush()

        # 3. 创建车间在制工单 (针对零件 B)
        wo_b = WorkOrder(
            order_no=f"WO-TEST-{unique_suffix}",
            material_id=mat_b.id,
            plan_qty=20.0,
            completed_qty=5.0,
            scrap_qty=1.0,  # 在制量 = 20 - 5 - 1 = 14.0
            current_step="精密装配",
            status="IN_PROGRESS",
            created_by="admin"
        )
        db.add(wo_b)
        db.commit()

        # 4. 创建 ECN 变更单
        create_payload = {
            "title": f"测试管路耐压升级工程变更-{unique_suffix}",
            "change_type": "DESIGN",
            "change_reason": "根据最新打压试验要求，淘汰旧低压接头，补强密封圈用量并新增防松锁紧垫圈",
            "urgency_level": "URGENT",
            "affected_items": [
                {
                    "object_type": "BOM",
                    "object_id": base_bom.id,
                    "object_code": base_bom.bom_code,
                    "object_name": parent_mat.name,
                    "before_revision": "V1.0",
                    "after_revision": "V1.1",
                    "disposition_req": "用完为止",
                    "change_desc": "应用 Redline 升级至 V1.1"
                }
            ]
        }
        res_create = client.post("/api/v1/ecn", json=create_payload, headers=admin_headers)
        assert res_create.status_code == 200, res_create.text
        ecn_data = res_create.json()["data"]
        ecn_id = ecn_data["id"]
        affected_item_id = ecn_data["affected_items"][0]["id"]

        # 5. 提交并审核通过 ECN -> EXECUTING
        res_submit = client.post(f"/api/v1/ecn/{ecn_id}/submit", json={"notes": "发起技术签审"}, headers=admin_headers)
        assert res_submit.status_code == 200

        res_review = client.post(f"/api/v1/ecn/{ecn_id}/review", json={"approved": True, "review_opinion": "方案合理，同意改版"}, headers=admin_headers)
        assert res_review.status_code == 200
        assert res_review.json()["data"]["status"] == "EXECUTING"

        # 6. 录入 Redline 差异清单 (DELETE 零件 A, MODIFY 零件 B, ADD 零件 D)
        redline_payload = {
            "affected_item_id": affected_item_id,
            "bom_id": base_bom.id,
            "items": [
                {
                    "action": "DELETE",
                    "bom_id": base_bom.id,
                    "affected_item_id": affected_item_id,
                    "bom_item_id": item_a.id,
                    "child_material_id": mat_a.id,
                    "before_qty": 1.0,
                    "after_qty": 0.0,
                    "disposition_req": "用完为止"
                },
                {
                    "action": "MODIFY",
                    "bom_id": base_bom.id,
                    "affected_item_id": affected_item_id,
                    "bom_item_id": item_b.id,
                    "child_material_id": mat_b.id,
                    "before_qty": 2.0,
                    "after_qty": 4.0,
                    "position_no": "POS-02-REV",
                    "disposition_req": "返工"
                },
                {
                    "action": "ADD",
                    "bom_id": base_bom.id,
                    "affected_item_id": affected_item_id,
                    "child_material_id": mat_d.id,
                    "before_qty": 0.0,
                    "after_qty": 4.0,
                    "unit": "件",
                    "position_no": "POS-04-LOCK",
                    "process_notes": "装配时注意施加 45N·m 扭矩",
                    "disposition_req": "立即切换"
                }
            ]
        }
        res_redline = client.post(f"/api/v1/ecn/{ecn_id}/redlines", json=redline_payload, headers=admin_headers)
        assert res_redline.status_code == 200, res_redline.text
        saved_redlines = res_redline.json()["data"]
        assert len(saved_redlines) == 3

        # 查询红线列表
        res_get_redlines = client.get(f"/api/v1/ecn/{ecn_id}/redlines?affected_item_id={affected_item_id}", headers=admin_headers)
        assert res_get_redlines.status_code == 200
        assert len(res_get_redlines.json()["data"]) == 3

        # 7. 执行在制在途库存影响反查引擎 (Impact Analysis)
        res_impact = client.get(f"/api/v1/ecn/{ecn_id}/impact-analysis", headers=admin_headers)
        assert res_impact.status_code == 200, res_impact.text
        impact_data = res_impact.json()["data"]
        assert impact_data["ecn_id"] == ecn_id
        assert impact_data["total_affected_materials"] >= 2
        assert impact_data["has_critical_wip_risk"] is True

        # 检查零件 A 的反查推荐 (在库 10, 无在制 -> USE_UP)
        item_summary_a = next((item for item in impact_data["items"] if item["material_id"] == mat_a.id), None)
        assert item_summary_a is not None
        assert item_summary_a["stock_qty"] == 10.0
        assert item_summary_a["wip_qty"] == 0.0
        assert item_summary_a["recommend_disposition"] == "USE_UP"

        # 检查零件 B 的反查推荐 (在制 14.0 -> REWORK)
        item_summary_b = next((item for item in impact_data["items"] if item["material_id"] == mat_b.id), None)
        assert item_summary_b is not None
        assert item_summary_b["wip_qty"] == 14.0
        assert item_summary_b["recommend_disposition"] == "REWORK"
        assert len(item_summary_b["work_orders"]) == 1
        assert item_summary_b["work_orders"][0]["order_no"] == wo_b.order_no

        # 8. 一键应用红线差异并生成新版实物 BOM (Apply Redline)
        res_apply = client.post(f"/api/v1/ecn/{ecn_id}/apply-redline", json={"affected_item_id": affected_item_id, "target_revision": "V1.1"}, headers=admin_headers)
        assert res_apply.status_code == 200, res_apply.text
        applied_boms = res_apply.json()["data"]["applied_boms"]
        assert len(applied_boms) == 1
        new_bom_id = applied_boms[0]["new_bom_id"]

        # 验证新 BOM 的子项合并结果
        db.expire_all()
        new_bom = db.query(BOMHeader).filter(BOMHeader.id == new_bom_id).first()
        assert new_bom is not None
        assert new_bom.version == "V1.1"
        assert new_bom.change_order_no == ecn_data["ecn_no"]
        assert new_bom.status == "DRAFT"

        # 子项校验: 零件 A 已移除，零件 B 数量变为 4.0，零件 D 数量为 4.0
        child_material_ids = [item.child_material_id for item in new_bom.items]
        assert mat_a.id not in child_material_ids, "被删除的零件 A 不应存在于新版 BOM 中"
        assert mat_b.id in child_material_ids, "零件 B 应存在于新版 BOM 中"
        assert mat_d.id in child_material_ids, "新增的零件 D 应存在于新版 BOM 中"

        new_item_b = next(item for item in new_bom.items if item.child_material_id == mat_b.id)
        assert new_item_b.quantity == 4.0
        assert new_item_b.position_no == "POS-02-REV"

        new_item_d = next(item for item in new_bom.items if item.child_material_id == mat_d.id)
        assert new_item_d.quantity == 4.0
        assert new_item_d.position_no == "POS-04-LOCK"

        # 9. 终验生效闭环 (Make Effective)
        res_effective = client.post(f"/api/v1/ecn/{ecn_id}/make-effective", headers=admin_headers)
        assert res_effective.status_code == 200, res_effective.text
        assert res_effective.json()["data"]["status"] == "EFFECTIVE"

        # 验证新 BOM 正式激活，旧 BOM 置为非生效
        db.expire_all()
        db.refresh(new_bom)
        db.refresh(base_bom)
        assert new_bom.status == "RELEASED"
        assert new_bom.is_current_effective is True
        assert base_bom.is_current_effective is False

    finally:
        db.close()
