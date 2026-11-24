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


def test_companion_preview_supplement_and_3d_separation(client, admin_headers, test_db):
    """
    验证伴生二维预览件补传持久化闭环，以及 3D 模型 (.glb/.stl) 与 2D 预览 (preview_url) 严格隔离：
    1. /upload 上传 .glb 时 is_previewable=False, preview_url=None, companion_3d_url 非空
    2. companion-3d 上传后不污染 preview_url
    3. DRAFT 版本误存 .glb 在 preview_url 时，可通过 companion-preview 替换为 PDF 并持久落库，且保留主文件与 companion_3d_url
    4. 存量无实体 RELEASED 版本允许首次补传 PDF 并回填 file_path/file_name/file_hash，且重查持久存在
    5. 已有受控 2D 预览的 RELEASED 版本严禁通过 companion-preview 原地覆盖 (拦截 20005)
    6. 已有主 CAD 文件但无 2D 预览的 RELEASED 版本补传 PDF 时，仅写入 preview_url 且不篡改主 CAD 文件元数据
    7. OBSOLETE 版本禁止补传 (20005)、非法扩展名拦截 (20010)、历史非当前版本精准补传不影响当前版本
    """
    import io
    import os

    from app.core.config import settings

    db = test_db
    created_files = []
    doc_upload_dir = os.path.join(settings.UPLOAD_DIR, "documents")

    def _track_uploaded(url_or_path: str | None):
        if not url_or_path:
            return
        fname = os.path.basename(url_or_path.split("?")[0])
        if fname:
            created_files.append(os.path.join(doc_upload_dir, fname))

    try:
        # 1. /upload 上传 .glb 不再污染 preview_url
        fake_glb = b"glTF\x02\x00\x00\x00mock_3d_binary_content"
        res_up_glb = client.post(
            "/api/v1/documents/upload",
            files={"file": ("valve_body_part.glb", io.BytesIO(fake_glb), "model/gltf-binary")},
            headers=admin_headers,
        )
        assert res_up_glb.status_code == 200, res_up_glb.text
        up_glb_data = res_up_glb.json()["data"]
        _track_uploaded(up_glb_data["file_path"])
        assert up_glb_data["is_previewable"] is False
        assert up_glb_data["is_3d_model"] is True
        assert up_glb_data["preview_url"] is None
        assert up_glb_data["companion_3d_url"].endswith(".glb")

        # 2. 创建主文件为 .glb 且历史上误把 .glb 写入 preview_url 的 DRAFT 文档（复现 3DY1500.1-13 Rev B 场景）
        suffix = uuid.uuid4().hex[:6].upper()
        res_doc_3d = client.post("/api/v1/documents", json={
            "doc_code": f"DWG-3D-PDF-{suffix}",
            "doc_name": "带3D误占preview_url的阀体",
            "doc_type": "3D_MODEL",
            "revision": "B",
            "lifecycle_state": "DRAFT",
            "file_name": "valve_body_part.glb",
            "file_path": up_glb_data["file_path"],
            "file_ext": ".glb",
            "file_size": up_glb_data["file_size"],
            "file_hash": up_glb_data["file_hash"],
            "preview_url": up_glb_data["companion_3d_url"],
            "companion_3d_url": up_glb_data["companion_3d_url"],
        }, headers=admin_headers)
        assert res_doc_3d.status_code == 200, res_doc_3d.text
        doc_3d_id = res_doc_3d.json()["data"]["id"]
        rev_3d_id = res_doc_3d.json()["data"]["current_revision_id"]

        # 上传 companion-3d 后清空预览测试，确保 companion-3d 不回写 preview_url
        res_comp3d = client.post(
            f"/api/v1/documents/{doc_3d_id}/revisions/{rev_3d_id}/companion-3d",
            files={"file": ("valve_body_v2.glb", io.BytesIO(fake_glb), "model/gltf-binary")},
            headers=admin_headers,
        )
        assert res_comp3d.status_code == 200, res_comp3d.text
        _track_uploaded(res_comp3d.json()["data"]["companion_3d_url"])

        # 3. DRAFT 通过 companion-preview 补传 PDF，替换误占的 .glb 并保留主文件与 companion_3d_url
        pdf_bytes = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\n%%EOF"
        res_sup_draft = client.post(
            f"/api/v1/documents/{doc_3d_id}/revisions/{rev_3d_id}/companion-preview",
            files={"file": ("valve_body_part.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers=admin_headers,
        )
        assert res_sup_draft.status_code == 200, res_sup_draft.text
        sup_draft = res_sup_draft.json()["data"]
        _track_uploaded(sup_draft["preview_url"])
        assert sup_draft["preview_url"].endswith(".pdf")
        assert sup_draft["file_path"] == up_glb_data["file_path"]
        assert sup_draft["companion_3d_url"].endswith(".glb")

        # 退出后重查 GET /documents/{doc_id}，确认持久存在
        res_get_draft = client.get(f"/api/v1/documents/{doc_3d_id}", headers=admin_headers)
        assert res_get_draft.status_code == 200
        assert res_get_draft.json()["data"]["preview_url"] == sup_draft["preview_url"]
        assert res_get_draft.json()["data"]["file_path"] == up_glb_data["file_path"]

        # 4. 存量无实体 RELEASED 版本（file_path=None, preview_url=None）首次补传 PDF（复现 3DY1500.1-15 Rev A 场景）
        res_doc_legacy = client.post("/api/v1/documents", json={
            "doc_code": f"DWG-LEG-{suffix}",
            "doc_name": "存量无实体已发布堵头",
            "doc_type": "2D_CAD",
            "revision": "A",
            "lifecycle_state": "RELEASED",
        }, headers=admin_headers)
        assert res_doc_legacy.status_code == 200, res_doc_legacy.text
        leg_id = res_doc_legacy.json()["data"]["id"]
        leg_rev_id = res_doc_legacy.json()["data"]["current_revision_id"]

        res_sup_legacy = client.post(
            f"/api/v1/documents/{leg_id}/revisions/{leg_rev_id}/companion-preview",
            files={"file": ("plug_drawing.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers=admin_headers,
        )
        assert res_sup_legacy.status_code == 200, res_sup_legacy.text
        sup_legacy = res_sup_legacy.json()["data"]
        _track_uploaded(sup_legacy["preview_url"])
        assert sup_legacy["preview_url"].endswith(".pdf")
        assert sup_legacy["file_path"].startswith("/uploads/documents/")
        assert sup_legacy["file_name"] == "plug_drawing.pdf"
        assert sup_legacy["file_hash"]

        # 重查持久化
        res_get_leg = client.get(f"/api/v1/documents/{leg_id}", headers=admin_headers)
        assert res_get_leg.status_code == 200
        assert res_get_leg.json()["data"]["preview_url"] == sup_legacy["preview_url"]

        # 5. 已发布版本已有受控 2D 预览后，禁止原地覆盖 -> 拦截 20005
        res_overwrite_locked = client.post(
            f"/api/v1/documents/{leg_id}/revisions/{leg_rev_id}/companion-preview",
            files={"file": ("plug_tamper.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers=admin_headers,
        )
        assert res_overwrite_locked.json()["code"] == 20005

        # 6. 已有主 CAD 文件但无 2D 预览的 RELEASED 版本补传 PDF，不得篡改主文件元数据
        res_doc_cad_rel = client.post("/api/v1/documents", json={
            "doc_code": f"DWG-CAD-REL-{suffix}",
            "doc_name": "已发布缺PDF的CAD图纸",
            "doc_type": "2D_CAD",
            "revision": "A",
            "lifecycle_state": "RELEASED",
            "file_name": "master_part.exb",
            "file_path": f"/uploads/documents/master_{suffix}.exb",
            "file_ext": ".exb",
            "file_size": 12345,
            "file_hash": "hash_master_exb",
        }, headers=admin_headers)
        assert res_doc_cad_rel.status_code == 200, res_doc_cad_rel.text
        cad_rel_id = res_doc_cad_rel.json()["data"]["id"]
        cad_rel_rev_id = res_doc_cad_rel.json()["data"]["current_revision_id"]

        res_sup_cad_rel = client.post(
            f"/api/v1/documents/{cad_rel_id}/revisions/{cad_rel_rev_id}/companion-preview",
            files={"file": ("master_part.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers=admin_headers,
        )
        assert res_sup_cad_rel.status_code == 200, res_sup_cad_rel.text
        sup_cad_rel = res_sup_cad_rel.json()["data"]
        _track_uploaded(sup_cad_rel["preview_url"])
        assert sup_cad_rel["preview_url"].endswith(".pdf")
        assert sup_cad_rel["file_path"] == f"/uploads/documents/master_{suffix}.exb"
        assert sup_cad_rel["file_name"] == "master_part.exb"
        assert sup_cad_rel["file_hash"] == "hash_master_exb"

        # 非法扩展名校验 (20010)
        res_bad_ext = client.post(
            f"/api/v1/documents/{doc_3d_id}/revisions/{rev_3d_id}/companion-preview",
            files={"file": ("bad_model.glb", io.BytesIO(fake_glb), "model/gltf-binary")},
            headers=admin_headers,
        )
        assert res_bad_ext.json()["code"] == 20010

        # 7. 历史非当前版本精准补传不影响当前版本，OBSOLETE 版本禁止补传
        res_revise = client.post(f"/api/v1/documents/{cad_rel_id}/revise", json={
            "new_revision": "B",
            "change_order_no": f"ECO-{suffix}",
            "notes": "升级 Rev B",
        }, headers=admin_headers)
        assert res_revise.status_code == 200
        rev_b_id = res_revise.json()["data"]["current_revision_id"]

        # 把历史 Rev A 设为缺 preview 的 RELEASED，把当前 Rev B 置空 preview 测试隔离，再设为 OBSOLETE 测试拦截
        rev_a_obj = db.query(DocumentRevision).filter(DocumentRevision.id == cad_rel_rev_id).first()
        rev_b_obj = db.query(DocumentRevision).filter(DocumentRevision.id == rev_b_id).first()
        rev_a_obj.preview_url = None
        rev_b_obj.preview_url = None
        db.commit()

        res_sup_hist = client.post(
            f"/api/v1/documents/{cad_rel_id}/revisions/{cad_rel_rev_id}/companion-preview",
            files={"file": ("hist_a.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers=admin_headers,
        )
        assert res_sup_hist.status_code == 200, res_sup_hist.text
        assert res_sup_hist.json()["data"]["is_current"] is False
        _track_uploaded(res_sup_hist.json()["data"]["preview_url"])

        db.expire_all()
        assert db.query(DocumentRevision).filter(DocumentRevision.id == rev_b_id).first().preview_url is None

        rev_b_obj = db.query(DocumentRevision).filter(DocumentRevision.id == rev_b_id).first()
        rev_b_obj.lifecycle_state = "OBSOLETE"
        db.commit()
        res_obs = client.post(
            f"/api/v1/documents/{cad_rel_id}/revisions/{rev_b_id}/companion-preview",
            files={"file": ("obs_b.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers=admin_headers,
        )
        assert res_obs.json()["code"] == 20005

    finally:
        for p in created_files:
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
        db.close()


def test_document_minor_fast_track_workflow(client, admin_headers, test_db):
    """
    验证「小改快审通道」完整工程逻辑与阶段红线：
    1. 定型图纸 (STANDARD / REGULAR) 禁止走小改快审：revise(is_fast_track=True) 与 submit-approval(fast_track=True) 均返回 20016 且不产生新版本
    2. 临时非标图纸 (TEMPORARY) 先正常发布并受控发放到 ["金工车间", "质保部"]；
       随后通过 revise(new_revision="A.1", is_fast_track=True, auto_submit_approval=True, auto_redistribute=True)
       一键派生小版本并跳过多人会签直达主管审批，且自动继承上版 ["金工车间", "质保部"]；
       主管单次 PASS 即自动发布并重发原车间、工作流归档 PASSED、sign_records 标记 fast_track 且写发放台账
    3. 试制图纸 (PROTOTYPE) 草稿支持通过 submit-approval(fast_track=True, auto_redistribute=False) 走快审，
       支持驳回退草稿，再重提交快审后主管核准进入待手动发放状态 (auto_distributed=False, can_distribute=True)
    """
    from app.models.doc_distribution import DocDistribution
    from app.models.workflow import ProcessInstance, ProcessTask

    db = test_db
    suffix = uuid.uuid4().hex[:6].upper()

    try:
        # 1. 定型图纸 (STANDARD) 禁止小改快审
        res_std = client.post("/api/v1/documents", json={
            "doc_code": f"DWG-STD-FT-{suffix}",
            "doc_name": "定型高压泵体图",
            "doc_type": "2D_CAD",
            "drawing_stage": "STANDARD",
            "file_name": "std_body.dwg",
            "file_path": f"/uploads/documents/std_{suffix}.dwg",
            "preview_url": f"/api/v1/documents/file/std_{suffix}.pdf",
        }, headers=admin_headers)
        assert res_std.status_code == 200, res_std.text
        std_doc = res_std.json()["data"]
        std_doc_id = std_doc["id"]
        std_rev_id = std_doc["current_revision_id"]

        # 1.1 定型草稿直接调用 submit-approval(fast_track=True) -> 20016
        res_std_submit_ft = client.post(
            f"/api/v1/documents/{std_doc_id}/revisions/{std_rev_id}/submit-approval",
            json={"notes": "尝试定型图走快审", "fast_track": True},
            headers=admin_headers,
        )
        assert res_std_submit_ft.json()["code"] == 20016
        assert "定型图纸" in res_std_submit_ft.json()["msg"]

        # 发布定型图后再尝试 revise(is_fast_track=True) -> 20016 且不创建 A.1 版本
        res_std_rel = client.post(
            f"/api/v1/documents/{std_doc_id}/revisions/{std_rev_id}/release",
            json={},
            headers=admin_headers,
        )
        assert res_std_rel.status_code == 200

        res_std_rev_ft = client.post(
            f"/api/v1/documents/{std_doc_id}/revise",
            json={
                "new_revision": "A.1",
                "notes": "尝试定型图快审改版",
                "is_fast_track": True,
                "auto_submit_approval": True,
            },
            headers=admin_headers,
        )
        assert res_std_rev_ft.json()["code"] == 20016
        revs_std = client.get(f"/api/v1/documents/{std_doc_id}/revisions", headers=admin_headers).json()["data"]
        assert len(revs_std) == 1

        # 2. 临时非标图纸 (TEMPORARY)：发布发放到指定车间 -> 一键小改快审改版 -> 主管单次批准自动重发
        res_tmp = client.post("/api/v1/documents", json={
            "doc_code": f"T26999-JT-{suffix}",
            "doc_name": "非标定制过渡接头",
            "doc_type": "2D_CAD",
            "drawing_stage": "TEMPORARY",
            "project_no": "T26999",
            "file_name": "tmp_joint.exb",
            "file_path": f"/uploads/documents/tmp_{suffix}.exb",
            "preview_url": f"/api/v1/documents/file/tmp_{suffix}.pdf",
        }, headers=admin_headers)
        assert res_tmp.status_code == 200, res_tmp.text
        tmp_doc = res_tmp.json()["data"]
        tmp_doc_id = tmp_doc["id"]
        tmp_rev_a_id = tmp_doc["current_revision_id"]

        # 先发布并受控发放到 ["金工车间", "质保部"]
        assert client.post(
            f"/api/v1/documents/{tmp_doc_id}/revisions/{tmp_rev_a_id}/release",
            json={},
            headers=admin_headers,
        ).status_code == 200
        res_dist_a = client.post(
            f"/api/v1/documents/{tmp_doc_id}/revisions/{tmp_rev_a_id}/distribute",
            json={"distribute_depts": ["金工车间", "质保部"], "notes": "初版发放"},
            headers=admin_headers,
        )
        assert res_dist_a.status_code == 200, res_dist_a.text

        # 执行小改快审一键改版 (A -> A.1)
        res_tmp_ft = client.post(
            f"/api/v1/documents/{tmp_doc_id}/revise",
            json={
                "new_revision": "A.1",
                "notes": "倒角C0.5修正为C1.0（轻微勘误）",
                "file_name": "tmp_joint.exb",
                "file_path": f"/uploads/documents/tmp_{suffix}_a1.exb",
                "preview_url": f"/api/v1/documents/file/tmp_{suffix}_a1.pdf",
                "is_fast_track": True,
                "auto_submit_approval": True,
                "auto_redistribute": True,
            },
            headers=admin_headers,
        )
        assert res_tmp_ft.status_code == 200, res_tmp_ft.text
        ft_data = res_tmp_ft.json()["data"]
        assert ft_data["revision"] == "A.1"
        assert ft_data["lifecycle_state"] == "IN_REVIEW"
        assert ft_data["fast_track_submitted"] is True
        assert ft_data["flow_result"]["fast_track"] is True
        assert ft_data["flow_result"]["redistribute_depts"] == ["金工车间", "质保部"]
        tmp_rev_a1_id = ft_data["current_revision_id"]

        # 核对 approval-status：只有 node_approve_lead，跳过了 node_review_craft
        res_ft_status = client.get(
            f"/api/v1/documents/{tmp_doc_id}/revisions/{tmp_rev_a1_id}/approval-status",
            headers=admin_headers,
        )
        assert res_ft_status.status_code == 200
        status_payload = res_ft_status.json()["data"]
        assert status_payload["fast_track"] is True
        assert status_payload["auto_redistribute"] is True
        assert status_payload["redistribute_depts"] == ["金工车间", "质保部"]
        assert status_payload["instance"]["current_node_id"] == "node_approve_lead"
        assert [t["node_id"] for t in status_payload["tasks"]] == ["node_approve_lead"]

        # 主管单次 PASS -> 自动发布并自动重发至 ["金工车间", "质保部"]，流程一次 PASSED
        res_ft_pass = client.post(
            f"/api/v1/documents/{tmp_doc_id}/revisions/{tmp_rev_a1_id}/approve-flow",
            params={"action": "PASS", "comment": "勘误确认无误，核准立即重发"},
            headers=admin_headers,
        )
        assert res_ft_pass.status_code == 200, res_ft_pass.text
        pass_data = res_ft_pass.json()["data"]
        assert pass_data["lifecycle_state"] == "RELEASED"
        assert pass_data["fast_track"] is True
        assert pass_data["auto_distributed"] is True
        assert pass_data["can_distribute"] is False
        assert pass_data["distribute_depts"] == ["金工车间", "质保部"]
        assert pass_data["sign_records"]["fast_track"] is True
        assert pass_data["sign_records"]["reviewers"][0]["status"] == "SKIPPED"

        db.expire_all()
        inst_a1 = db.query(ProcessInstance).filter(ProcessInstance.id == status_payload["instance"]["id"]).first()
        assert inst_a1.status == "PASSED"
        assert inst_a1.current_node_id == "node_end"
        tasks_a1 = db.query(ProcessTask).filter(ProcessTask.instance_id == inst_a1.id).all()
        assert all(t.status == "AGREED" for t in tasks_a1)
        assert any(t.node_id == "node_distribute" and t.action == "AUTO_REDISTRIBUTE" for t in tasks_a1)

        ledger_row = db.query(DocDistribution).filter(
            DocDistribution.dist_no == pass_data["dist_no"]
        ).first()
        assert ledger_row is not None
        assert "小改快审自动重发" in ledger_row.title

        # 3. 试制图纸 (PROTOTYPE) 草稿支持快审，且不勾选自动重发时批准后进入待手动发放
        res_proto = client.post("/api/v1/documents", json={
            "doc_code": f"PROTO-FT-{suffix}",
            "doc_name": "试制样机密封环",
            "doc_type": "2D_CAD",
            "drawing_stage": "PROTOTYPE",
            "file_name": "proto_ring.dwg",
            "file_path": f"/uploads/documents/proto_{suffix}.dwg",
            "preview_url": f"/api/v1/documents/file/proto_{suffix}.pdf",
        }, headers=admin_headers)
        assert res_proto.status_code == 200, res_proto.text
        proto_doc_id = res_proto.json()["data"]["id"]
        proto_rev_id = res_proto.json()["data"]["current_revision_id"]

        res_proto_ft = client.post(
            f"/api/v1/documents/{proto_doc_id}/revisions/{proto_rev_id}/submit-approval",
            json={
                "notes": "试制件孔径公差微调快审",
                "fast_track": True,
                "auto_redistribute": False,
            },
            headers=admin_headers,
        )
        assert res_proto_ft.status_code == 200, res_proto_ft.text
        assert res_proto_ft.json()["data"]["fast_track"] is True

        # 主管驳回 -> 退回 DRAFT
        res_proto_rej = client.post(
            f"/api/v1/documents/{proto_doc_id}/revisions/{proto_rev_id}/approve-flow",
            params={"action": "REJECT", "comment": "公差标注需补充基准面"},
            headers=admin_headers,
        )
        assert res_proto_rej.status_code == 200
        assert res_proto_rej.json()["data"]["lifecycle_state"] == "DRAFT"

        # 重提交快审（不自动重发） -> 主管通过 -> 进入待手动发放 (can_distribute=True, auto_distributed=False)
        res_proto_ft2 = client.post(
            f"/api/v1/documents/{proto_doc_id}/revisions/{proto_rev_id}/submit-approval",
            json={
                "notes": "已补充基准面，重新快审",
                "fast_track": True,
                "auto_redistribute": False,
            },
            headers=admin_headers,
        )
        assert res_proto_ft2.status_code == 200, res_proto_ft2.text

        res_proto_pass = client.post(
            f"/api/v1/documents/{proto_doc_id}/revisions/{proto_rev_id}/approve-flow",
            params={"action": "PASS", "comment": "试制图快审通过"},
            headers=admin_headers,
        )
        assert res_proto_pass.status_code == 200, res_proto_pass.text
        proto_pass_data = res_proto_pass.json()["data"]
        assert proto_pass_data["lifecycle_state"] == "RELEASED"
        assert proto_pass_data["fast_track"] is True
        assert proto_pass_data["auto_distributed"] is False
        assert proto_pass_data["can_distribute"] is True

    finally:
        db.close()
