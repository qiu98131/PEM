import uuid

from app.models.document import DocumentRevision
from app.models.material import Material


def test_document_markup_cad_lock_and_compare_flow(client, admin_headers, test_db):
    """
    测试阶段 2.3 Visual PLM 与 CAD 集成闭环：
    1. 创建图纸主档 (Rev A, DRAFT)
    2. 添加审图标注 (RECT / CLOUD)
    3. 查询与更新批注为 RESOLVED
    4. CAD 独占检出锁定 (Check-out) 与并发冲突拦截
    5. CAD 检入 (Check-in) 与自动释放独占锁
    6. 图纸改版升级 (Rev A ➔ Rev B) 与双版本比对 (Compare)
    7. 发布生效 (RELEASED) 后审图标注只读锁定拦截校验
    8. CAD 装配清单逆向提取 BOM (bom-extract)
    """
    db = test_db
    unique_suffix = uuid.uuid4().hex[:8]

    try:
        # 1. 创建图纸主档 (兼容 drawing_stage="REGULAR" 自动归一化为 "STANDARD")
        doc_code = f"DWG-TEST-{unique_suffix}"
        res_create = client.post("/api/v1/documents", json={
            "doc_code": doc_code,
            "doc_name": "超高压调压阀体图样",
            "doc_type": "2D_CAD",
            "drawing_stage": "REGULAR",
            "security_level": "INTERNAL",
            "cad_software": "CAXA",
            "file_name": "Valve_Body.dwg",
            "file_path": f"/uploads/documents/{unique_suffix}.dwg",
            "preview_url": f"/uploads/documents/{unique_suffix}.pdf"
        }, headers=admin_headers)
        assert res_create.status_code == 200, res_create.text
        doc_data = res_create.json()["data"]
        assert doc_data["drawing_stage"] == "STANDARD"
        doc_id = doc_data["id"]
        rev_a_id = doc_data["current_revision_id"]

        # 2. 在草稿阶段添加在线审图标注 (RECT / CLOUD)
        res_anno1 = client.post(f"/api/v1/documents/{doc_id}/annotations", json={
            "doc_revision_id": rev_a_id,
            "annotation_type": "RECT",
            "coord_x": 0.25,
            "coord_y": 0.40,
            "width": 0.15,
            "height": 0.08,
            "content": "此处O型圈沟槽倒角由 C0.5 改为 C1.0，防止高压撕裂",
            "color": "#F56C6C",
            "status": "OPEN"
        }, headers=admin_headers)
        assert res_anno1.status_code == 200, res_anno1.text
        anno1_data = res_anno1.json()["data"]
        anno1_id = anno1_data["id"]

        res_anno2 = client.post(f"/api/v1/documents/{doc_id}/annotations", json={
            "doc_revision_id": rev_a_id,
            "annotation_type": "CLOUD",
            "coord_x": 0.65,
            "coord_y": 0.70,
            "width": 0.20,
            "height": 0.10,
            "content": "密封面表面粗糙度需达 Ra0.2，补充标注研磨要求",
            "color": "#E6A23C",
            "status": "OPEN"
        }, headers=admin_headers)
        assert res_anno2.status_code == 200

        # 3. 查询标注列表
        res_list_anno = client.get(f"/api/v1/documents/{doc_id}/annotations?doc_revision_id={rev_a_id}", headers=admin_headers)
        assert res_list_anno.status_code == 200
        annos = res_list_anno.json()["data"]
        assert len(annos) == 2
        assert annos[0]["annotation_type"] in ["RECT", "CLOUD"]

        # 修改标注 1 状态为已整改闭环 (RESOLVED)
        res_update_anno = client.put(f"/api/v1/documents/annotations/{anno1_id}", json={
            "status": "RESOLVED",
            "content": "此处O型圈沟槽倒角已按技术指导改为 C1.0 (设计员已修图)"
        }, headers=admin_headers)
        assert res_update_anno.status_code == 200
        assert res_update_anno.json()["data"]["status"] == "RESOLVED"

        # 3.1 验证任意方向箭头 (负值 width/height) 与单击文本批注 (0 宽高) 及删除接口
        res_arrow = client.post(f"/api/v1/documents/{doc_id}/annotations", json={
            "doc_revision_id": rev_a_id,
            "annotation_type": "ARROW",
            "coord_x": 0.62,
            "coord_y": 0.55,
            "width": -0.12,
            "height": -0.08,
            "content": "向左上指示孔位倒角",
            "color": "#F56C6C",
            "status": "OPEN"
        }, headers=admin_headers)
        assert res_arrow.status_code == 200, res_arrow.text
        arrow_data = res_arrow.json()["data"]
        assert abs(arrow_data["width"] - (-0.12)) < 1e-6
        assert abs(arrow_data["height"] - (-0.08)) < 1e-6

        res_text = client.post(f"/api/v1/documents/{doc_id}/annotations", json={
            "doc_revision_id": rev_a_id,
            "annotation_type": "TEXT",
            "coord_x": 0.45,
            "coord_y": 0.30,
            "width": 0.0,
            "height": 0.0,
            "content": "单击落点纯文本批注",
            "color": "#E6A23C",
            "status": "OPEN"
        }, headers=admin_headers)
        assert res_text.status_code == 200, res_text.text
        text_data = res_text.json()["data"]
        assert text_data["width"] == 0.0
        assert text_data["height"] == 0.0

        res_del_arrow = client.delete(f"/api/v1/documents/annotations/{arrow_data['id']}", headers=admin_headers)
        assert res_del_arrow.status_code == 200, res_del_arrow.text
        res_list_after_del = client.get(f"/api/v1/documents/{doc_id}/annotations?doc_revision_id={rev_a_id}", headers=admin_headers)
        assert res_list_after_del.status_code == 200
        remaining_ids = [item["id"] for item in res_list_after_del.json()["data"]]
        assert arrow_data["id"] not in remaining_ids
        assert text_data["id"] in remaining_ids

        # 4. CAD 客户端独占检出锁定 (Check-out)
        res_checkout = client.post("/api/v1/documents/cad/check-out", json={
            "doc_code": doc_code,
            "notes": "设计员在 CAXA 客户端打开图纸进行修图"
        }, headers=admin_headers)
        assert res_checkout.status_code == 200, res_checkout.text
        assert res_checkout.json()["data"]["locked_by"] is not None

        # 验证数据库中锁定状态
        db.expire_all()
        rev_a = db.query(DocumentRevision).filter(DocumentRevision.id == rev_a_id).first()
        assert rev_a.is_locked is True

        # 5. CAD 客户端检入 (Check-in) 伴生轻量化 GLB 并释放锁定
        companion_glb = f"/uploads/documents/{unique_suffix}_mod.glb"
        res_checkin = client.post("/api/v1/documents/cad/check-in", json={
            "doc_code": doc_code,
            "file_name": "Valve_Body_Mod.sldprt",
            "file_path": f"/uploads/documents/{unique_suffix}_mod.sldprt",
            "companion_3d_url": companion_glb,
            "file_size": 204800,
            "file_ext": ".sldprt",
            "cad_software": "SOLIDWORKS",
            "notes": "SolidWorks 伴生检入轻量化模型测试"
        }, headers=admin_headers)
        assert res_checkin.status_code == 200, res_checkin.text

        db.expire_all()
        db.refresh(rev_a)
        assert rev_a.is_locked is False
        assert rev_a.companion_3d_url == companion_glb

        # 5.1 测试独立伴生 3D 模型上传接口 (.glb 与 .stl)
        import io
        fake_glb = io.BytesIO(b"glTF\x02\x00\x00\x00mock_3d_binary_content")
        res_upload_3d = client.post(
            f"/api/v1/documents/{doc_id}/revisions/{rev_a_id}/companion-3d",
            files={"file": ("valve_companion.glb", fake_glb, "model/gltf-binary")},
            headers=admin_headers
        )
        assert res_upload_3d.status_code == 200, res_upload_3d.text
        assert "companion_3d_url" in res_upload_3d.json()["data"]

        # 测试伴生 STL 格式上传
        fake_stl = io.BytesIO(b"solid test\nfacet normal 0 0 0\nouter loop\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid test")
        res_upload_stl = client.post(
            f"/api/v1/documents/{doc_id}/revisions/{rev_a_id}/companion-3d",
            files={"file": ("valve_model.stl", fake_stl, "model/stl")},
            headers=admin_headers
        )
        assert res_upload_stl.status_code == 200, res_upload_stl.text
        assert res_upload_stl.json()["data"]["companion_3d_url"].endswith(".stl")

        # 6. 图纸改版升级 (Revise ➔ Rev B)
        res_revise = client.post(f"/api/v1/documents/{doc_id}/revise", json={
            "new_revision": "B",
            "change_order_no": f"ECN-2026-{unique_suffix}",
            "notes": "升版为 Rev B",
            "file_name": "Valve_Body_RevB.dwg",
            "file_path": f"/uploads/documents/{unique_suffix}_revb.dwg",
            "preview_url": f"/uploads/documents/{unique_suffix}_revb.pdf"
        }, headers=admin_headers)
        assert res_revise.status_code == 200, res_revise.text
        rev_b_id = res_revise.json()["data"]["current_revision_id"]
        assert rev_b_id != rev_a_id

        # 执行双版本比对 (Compare Rev A vs Rev B)
        res_compare = client.get(f"/api/v1/documents/{doc_id}/compare?base_rev_id={rev_a_id}&compare_rev_id={rev_b_id}", headers=admin_headers)
        assert res_compare.status_code == 200, res_compare.text
        comp_data = res_compare.json()["data"]
        assert comp_data["document_id"] == doc_id
        assert comp_data["base_version"]["revision"] == "A"
        assert comp_data["compare_version"]["revision"] == "B"

        # 7. 将 Rev A 设为发布生效状态 (RELEASED)，验证只读拦截
        rev_a.lifecycle_state = "RELEASED"
        db.commit()

        # 尝试在已发布的 Rev A 上添加批注 -> 应被拦截 (决策点 1 规则)
        res_illegal_anno = client.post(f"/api/v1/documents/{doc_id}/annotations", json={
            "doc_revision_id": rev_a_id,
            "annotation_type": "TEXT",
            "coord_x": 0.5,
            "coord_y": 0.5,
            "content": "试图在已发布归档的图纸上修改批注"
        }, headers=admin_headers)
        assert res_illegal_anno.status_code != 200 or res_illegal_anno.json().get("code") != 0

        # 7.1 将当前生效版本 Rev B 也设为 RELEASED，验证 CAD 检出与原地检入冻结保护
        rev_b = db.query(DocumentRevision).filter(DocumentRevision.id == rev_b_id).first()
        rev_b.lifecycle_state = "RELEASED"
        db.commit()

        # 已发布版本禁止直接检出
        res_illegal_checkout = client.post("/api/v1/documents/cad/check-out", json={
            "doc_code": doc_code,
            "notes": "试图检出已发布的版本"
        }, headers=admin_headers)
        assert res_illegal_checkout.status_code != 200 or res_illegal_checkout.json().get("code") == 20005

        # 已发布版本未指定 new_revision 时禁止原地检入覆盖
        res_illegal_checkin = client.post("/api/v1/documents/cad/check-in", json={
            "doc_code": doc_code,
            "file_name": "Valve_Body_Overwrite.sldprt",
            "file_path": f"/uploads/documents/{unique_suffix}_ow.sldprt"
        }, headers=admin_headers)
        assert res_illegal_checkin.status_code != 200 or res_illegal_checkin.json().get("code") == 20005

        # 已发布版本指定 new_revision="C" 时自动升版派生 Rev C 草稿
        res_auto_revise_checkin = client.post("/api/v1/documents/cad/check-in", json={
            "doc_code": doc_code,
            "new_revision": "C",
            "file_name": "Valve_Body_RevC.sldprt",
            "file_path": f"/uploads/documents/{unique_suffix}_revc.sldprt",
            "notes": "CAD 客户端指定新版本号自动升版检入"
        }, headers=admin_headers)
        assert res_auto_revise_checkin.status_code == 200, res_auto_revise_checkin.text
        assert res_auto_revise_checkin.json()["data"]["revision"] == "C"
        assert res_auto_revise_checkin.json()["data"]["lifecycle_state"] == "DRAFT"

        # 8. 测试 CAD 装配清单逆向提取 BOM (cad/bom-extract)
        # 准备一个存量物料
        mat_stock = Material(code=f"PART-VALVE-{unique_suffix}", name="高压截止阀芯", unit="件", category="自制件", created_by="admin")
        db.add(mat_stock)
        db.commit()

        res_extract = client.post("/api/v1/documents/cad/bom-extract", json={
            "doc_code": doc_code,
            "assembly_code": "ASSY-VALVE-01",
            "items": [
                {
                    "item_code": mat_stock.code,
                    "item_name": "", # 留空由接口自动补全
                    "quantity": 2.0,
                    "position_no": "POS-01"
                },
                {
                    "item_code": f"NEW-SEAL-{unique_suffix}",
                    "item_name": "氟橡胶O型圈",
                    "quantity": 4.0,
                    "position_no": "POS-02"
                }
            ]
        }, headers=admin_headers)
        assert res_extract.status_code == 200, res_extract.text
        extract_data = res_extract.json()["data"]
        assert extract_data["total_extracted"] == 2
        assert extract_data["matched_materials"] == 1
        assert extract_data["unmatched_materials"] == 1
        assert extract_data["items"][0]["item_name"] == "高压截止阀芯"

    finally:
        db.close()
