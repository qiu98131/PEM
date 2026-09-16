import uuid
from datetime import date, timedelta

from app.models.document import Document, DocumentRevision
from app.models.material import Material
from app.models.order import SalesOrder, SalesOrderLine
from app.models.project import Project
from app.models.tech_notice import TechNotice


def _setup_tech_dist_environment(test_db, job_no: str = "T26999"):
    """准备测试环境：物料、订单、项目、技术通知单及成套工程图纸"""
    # 1. 创建订单和项目
    mat = Material(
        code=f"{job_no}-3DY400-60",
        name="超高压清洗泵撬装成套装备",
        category="CP",
        unit="台",
        status=1,
        created_by="admin"
    )
    test_db.add(mat)
    test_db.flush()

    order = SalesOrder(
        order_no=f"SO-DIST-{uuid.uuid4().hex[:6].upper()}",
        customer_id=1,
        customer_name="中石化胜利油田分公司",
        order_type="T",
        job_no=job_no,
        sign_date=date.today(),
        promise_date=date.today() + timedelta(days=90),
        status="CONFIRMED",
        created_by="admin"
    )
    test_db.add(order)
    test_db.flush()

    line = SalesOrderLine(
        order_id=order.id,
        line_no=1,
        material_id=mat.id,
        material_code=mat.code,
        material_name=mat.name,
        qty=1.0,
        unit="台",
        created_by="admin"
    )
    test_db.add(line)
    test_db.flush()

    proj = Project(
        project_no=f"PRJ-{job_no}",
        name=f"【{job_no}】超高压注水撬装工程",
        customer="中石化胜利油田分公司",
        job_no=job_no,
        job_type="T",
        yy=26,
        seq_no=999,
        sales_order_id=order.id,
        status="IN_DESIGN",
        created_by="admin"
    )
    test_db.add(proj)
    test_db.flush()

    # 2. 创建技术通知单
    notice = TechNotice(
        notice_no=f"{job_no}J-01",
        job_no=job_no,
        order_id=order.id,
        project_id=proj.id,
        dept_type="MECH",
        dept_name="技术部",
        designer_name="陈建",
        title=f"【{job_no}】特种高压泵头体锻件急购通知",
        status="APPROVED",
        seq_no=1,
        created_by="admin"
    )
    test_db.add(notice)
    test_db.flush()

    # 3. 创建三张工程图样：机械零件图、机械总装图、自动化电控图
    # 机械零件图
    doc_mech_part = Document(
        doc_code=f"{job_no}-JT75.1-1",
        doc_name="高压缸体",
        doc_type="2D_CAD",
        drawing_stage="TEMPORARY",
        project_id=proj.id,
        project_no=job_no,
        status=1,
        created_by="admin"
    )
    test_db.add(doc_mech_part)
    test_db.flush()

    rev_part = DocumentRevision(
        document_id=doc_mech_part.id,
        revision="A",
        lifecycle_state="APPROVED",
        drawing_stage="TEMPORARY",
        project_no=job_no,
        cad_software="CAXA",
        cad_drawing_type="PART_DRAWING",
        preview_url=f"/preview/{job_no}-JT75.1-1.pdf",
        is_current=True,
        created_by="admin"
    )
    test_db.add(rev_part)
    test_db.flush()
    doc_mech_part.current_revision_id = rev_part.id

    # 机械总装图
    doc_mech_assy = Document(
        doc_code=f"{job_no}-3DY400-60",
        doc_name="超高压撬装成台总装图",
        doc_type="2D_CAD",
        drawing_stage="TEMPORARY",
        project_id=proj.id,
        project_no=job_no,
        status=1,
        created_by="admin"
    )
    test_db.add(doc_mech_assy)
    test_db.flush()

    rev_assy = DocumentRevision(
        document_id=doc_mech_assy.id,
        revision="A",
        lifecycle_state="APPROVED",
        drawing_stage="TEMPORARY",
        project_no=job_no,
        cad_software="SOLIDWORKS",
        cad_drawing_type="ASSEMBLY_DRAWING",
        preview_url=f"/preview/{job_no}-3DY400-60.pdf",
        companion_3d_url=f"/preview/{job_no}-3DY400-60.glb",
        is_current=True,
        created_by="admin"
    )
    test_db.add(rev_assy)
    test_db.flush()
    doc_mech_assy.current_revision_id = rev_assy.id

    # 自动化电气图
    doc_elec = Document(
        doc_code=f"{job_no}-E-01",
        doc_name="PLC控制柜电气原理与接线图",
        doc_type="2D_CAD",
        drawing_stage="TEMPORARY",
        project_id=proj.id,
        project_no=job_no,
        status=1,
        created_by="admin"
    )
    test_db.add(doc_elec)
    test_db.flush()

    rev_elec = DocumentRevision(
        document_id=doc_elec.id,
        revision="A",
        lifecycle_state="APPROVED",
        drawing_stage="TEMPORARY",
        project_no=job_no,
        cad_software="EPLAN",
        cad_drawing_type="PART_DRAWING",
        preview_url=f"/preview/{job_no}-E-01.pdf",
        is_current=True,
        created_by="admin"
    )
    test_db.add(rev_elec)
    test_db.flush()
    doc_elec.current_revision_id = rev_elec.id

    test_db.commit()

    return {
        "order": order,
        "proj": proj,
        "doc_mech_part": doc_mech_part,
        "doc_mech_assy": doc_mech_assy,
        "doc_elec": doc_elec
    }


def test_tech_data_package_and_distribution_flow(client, admin_headers, test_db):
    """
    成套技术资料编制受控发放全流程端到端测试：
    1. 提取成套技术资料包 (机械/电气/通用图纸分类及技术通知单联动)
    2. 获取建议发放单流水号 (DIST-T26999-01)
    3. 批量受控发放并联动驱动车间加工装配工单
    4. 验证作业号全链时间线穿透呈现 (JobChainView)
    5. 查询发放单台账与工单详情
    """
    job_no = f"T26{uuid.uuid4().hex[:3].upper()}"
    env = _setup_tech_dist_environment(test_db, job_no=job_no)

    # 1. 提取成套技术资料包
    resp_pkg = client.get(f"/api/v1/documents/tech-packages/{job_no}", headers=admin_headers)
    assert resp_pkg.status_code == 200
    pkg_data = resp_pkg.json()["data"]
    assert pkg_data["job_no"] == job_no
    assert pkg_data["total_docs"] == 3
    assert pkg_data["approved_docs"] == 3
    assert pkg_data["is_ready_for_distribute"] is True
    assert len(pkg_data["mechanical_docs"]) == 2
    assert len(pkg_data["electrical_docs"]) == 1
    assert len(pkg_data["tech_notices"]) == 1

    # 2. 获取发放单号
    resp_no = client.get(f"/api/v1/documents/tech-packages/seq/next-dist-no?job_no={job_no}", headers=admin_headers)
    assert resp_no.status_code == 200
    assert resp_no.json()["data"]["next_dist_no"] == f"DIST-{job_no}-01"

    # 3. 批量受控发放
    items_to_dist = [
        {
            "doc_id": env["doc_mech_part"].id,
            "doc_code": env["doc_mech_part"].doc_code,
            "doc_name": env["doc_mech_part"].doc_name,
            "revision": "A",
            "drawing_stage": "TEMPORARY",
            "cad_drawing_type": "PART_DRAWING",
            "preview_url": f"/preview/{job_no}-JT75.1-1.pdf"
        },
        {
            "doc_id": env["doc_mech_assy"].id,
            "doc_code": env["doc_mech_assy"].doc_code,
            "doc_name": env["doc_mech_assy"].doc_name,
            "revision": "A",
            "drawing_stage": "TEMPORARY",
            "cad_drawing_type": "ASSEMBLY_DRAWING",
            "preview_url": f"/preview/{job_no}-3DY400-60.pdf",
            "companion_3d_url": f"/preview/{job_no}-3DY400-60.glb"
        }
    ]

    dist_payload = {
        "job_no": job_no,
        "title": f"【{job_no}】超高压注水机组生产制造技术资料包",
        "target_depts": ["机加车间", "装配车间", "生计部", "物保部", "质保部"],
        "items": items_to_dist,
        "remark": "包含缸体机加图及机组总装配图，请机加车间与装配车间立即组织生产排产",
        "auto_generate_work_orders": True
    }

    resp_dist = client.post("/api/v1/documents/tech-packages/distribute", json=dist_payload, headers=admin_headers)
    assert resp_dist.status_code == 200
    dist_res = resp_dist.json()["data"]
    assert dist_res["dist_no"] == f"DIST-{job_no}-01"
    assert dist_res["total_items"] == 2
    assert dist_res["work_orders_count"] == 2
    assert dist_res["stamp_info"]["stamp_no"] == f"STAMP-DIST-{job_no}-01"

    # 验证图纸状态已提升为 RELEASED，受控部门已记录
    test_db.expire_all()
    part_doc = test_db.query(Document).filter(Document.id == env["doc_mech_part"].id).first()
    assert part_doc.current_revision.lifecycle_state == "RELEASED"
    assert "机加车间" in part_doc.current_revision.distribute_depts
    assert part_doc.current_revision.sign_records.get("stamp") is not None

    # 4. 作业号全链时间线聚合验证 (JobChainView)
    resp_chain = client.get(f"/api/v1/erp/jobs/{job_no}/chain", headers=admin_headers)
    assert resp_chain.status_code == 200
    chain_data = resp_chain.json()["data"]

    # 阶段三：成套发放单已纳入
    eng_info = chain_data["engineering_info"]
    assert eng_info["dist_count"] == 1
    assert eng_info["distributions"][0]["dist_no"] == f"DIST-{job_no}-01"

    # 阶段五：生产工单已具有图纸代号与查图 URL
    prod_info = chain_data["production_info"]
    assert prod_info["wo_count"] >= 2
    part_wo = next((w for w in prod_info["work_orders"] if w["doc_code"] == f"{job_no}-JT75.1-1"), None)
    assert part_wo is not None
    assert part_wo["current_step"] == "下料"
    assert part_wo["drawing_url"] is not None

    assy_wo = next((w for w in prod_info["work_orders"] if w["doc_code"] == f"{job_no}-3DY400-60"), None)
    assert assy_wo is not None
    assert assy_wo["current_step"] == "装配"

    # 5. 查询发放单台账及详情
    resp_list = client.get(f"/api/v1/documents/tech-packages/distributions/list?job_no={job_no}", headers=admin_headers)
    assert resp_list.status_code == 200
    list_data = resp_list.json()["data"]
    assert list_data["total"] == 1
    assert list_data["items"][0]["dist_no"] == f"DIST-{job_no}-01"

    dist_id = dist_res["id"]
    resp_detail = client.get(f"/api/v1/documents/tech-packages/distributions/{dist_id}", headers=admin_headers)
    assert resp_detail.status_code == 200
    detail_data = resp_detail.json()["data"]
    assert detail_data["work_orders_count"] == 2
    assert len(detail_data["work_orders"]) == 2
