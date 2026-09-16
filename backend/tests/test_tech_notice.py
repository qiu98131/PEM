import uuid
from datetime import date, timedelta

from app.models.material import Material
from app.models.order import SalesOrder, SalesOrderLine
from app.models.project import Project


def _setup_test_project_and_order(test_db, job_no: str = "T26088"):
    """辅助创建关联的物料、销售订单与项目台账"""
    mat = Material(
        code=f"{job_no}-3DY400-60",
        name="超高压注水撬装成套机组",
        category="CP",
        unit="台",
        status=1,
        created_by="admin",
        updated_by="admin"
    )
    test_db.add(mat)
    test_db.flush()

    order = SalesOrder(
        order_no=f"SO-TEST-{uuid.uuid4().hex[:6].upper()}",
        customer_id=1,
        customer_name="四川科瑞石油装备有限公司",
        order_type="T",
        job_no=job_no,
        sign_date=date.today(),
        promise_date=date.today() + timedelta(days=90),
        status="CONFIRMED",
        created_by="admin",
        updated_by="admin"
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
        created_by="admin",
        updated_by="admin"
    )
    test_db.add(line)
    test_db.flush()

    proj = Project(
        project_no=f"PRJ-{job_no}",
        name=f"【{job_no}】超高压注水撬装工程",
        customer="四川科瑞石油装备有限公司",
        job_no=job_no,
        job_type="T",
        yy=26,
        seq_no=88,
        sales_order_id=order.id,
        status="IN_DESIGN",
        created_by="admin",
        updated_by="admin"
    )
    test_db.add(proj)
    test_db.flush()
    test_db.commit()
    return order, proj


def test_tech_notice_flow_and_numbering(client, admin_headers, test_db):
    """
    全流程集成测试：
    1. 编号自增计算 (T26088J-01 -> T26088J-02)
    2. 技术部 (机械 MECH) 出单草稿并录入长周期采购明细
    3. 技术中心 (自动化 AUTO) 出第二份单
    4. 提审与主管审核通过 (PASS) 触发物保部唐波采购任务
    5. 作业号全链时间线 JobChainView 聚合验证
    """
    job_no = f"T26{uuid.uuid4().hex[:3].upper()}"
    order, proj = _setup_test_project_and_order(test_db, job_no=job_no)

    # 1. 查询初始流水单号
    res_next1 = client.get(
        f"/api/v1/plm/tech-notices/next-no?job_no={job_no}&dept_type=MECH",
        headers=admin_headers
    )
    assert res_next1.status_code == 200
    d1 = res_next1.json()["data"]
    assert d1["next_seq"] == 1
    assert d1["next_notice_no"] == f"{job_no}J-01"

    # 2. 技术部创建第一份通知单 (机械类长周期物品)
    payload_notice1 = {
        "job_no": job_no,
        "dept_type": "MECH",
        "title": "泵头总成关键锻件与特种电机长周期采购提报",
        "urgency_level": "URGENT",
        "description": "针对该非标机组 150MPa 超高压工况，需提前采购高强度锻件与防爆电机。",
        "items": [
            {
                "item_code": f"{job_no}-JT75.1-1M",
                "item_name": "超高压液力端泵头锻件毛坯",
                "spec": "42CrMo 锻打调质 HB280-320",
                "qty": 3.0,
                "unit": "件",
                "is_long_lead": True,
                "lead_time_days": 45,
                "required_date": str(date.today() + timedelta(days=50)),
                "suggested_supplier": "二重重投",
                "technical_requirement": "超声波探伤探伤 I 级合格，附带力学性能拉伸检验报告"
            },
            {
                "item_code": f"{job_no}-Y2-315M-4",
                "item_name": "隔爆型三相异步电动机",
                "spec": "132kW 380V 50Hz dIIBT4",
                "qty": 1.0,
                "unit": "台",
                "is_long_lead": True,
                "lead_time_days": 60,
                "required_date": str(date.today() + timedelta(days=65)),
                "suggested_supplier": "南阳防爆",
                "technical_requirement": "满足粉尘与气体双重隔爆要求"
            }
        ]
    }

    res_c1 = client.post("/api/v1/plm/tech-notices", json=payload_notice1, headers=admin_headers)
    assert res_c1.status_code == 200
    n1_data = res_c1.json()["data"]
    notice1_id = n1_data["id"]
    assert n1_data["notice_no"] == f"{job_no}J-01"
    assert n1_data["status"] == "DRAFT"
    assert n1_data["dept_type"] == "MECH"
    assert len(n1_data["items"]) == 2

    # 3. 再次获取流水号，应自动计算为 J-02
    res_next2 = client.get(
        f"/api/v1/plm/tech-notices/next-no?job_no={job_no}&dept_type=AUTO",
        headers=admin_headers
    )
    assert res_next2.status_code == 200
    d2 = res_next2.json()["data"]
    assert d2["next_seq"] == 2
    assert d2["next_notice_no"] == f"{job_no}J-02"

    # 4. 技术中心创建第二份通知单 (电气自动化类)
    payload_notice2 = {
        "job_no": job_no,
        "dept_type": "AUTO",
        "title": "电气控制系统PLC与高压变频器长周期采购提报",
        "urgency_level": "HIGH",
        "description": "西门子 S7-1500 及高频传感器交期较长，需先行订购。",
        "items": [
            {
                "item_code": "E-PLC-S71515",
                "item_name": "可编程逻辑控制器 CPU 1515-2 PN",
                "spec": "Siemens 6ES7515-2AM02-0AB0",
                "qty": 1.0,
                "unit": "台",
                "is_long_lead": True,
                "lead_time_days": 75,
                "required_date": str(date.today() + timedelta(days=80)),
                "suggested_supplier": "西门子核心分销商"
            }
        ]
    }
    res_c2 = client.post("/api/v1/plm/tech-notices", json=payload_notice2, headers=admin_headers)
    assert res_c2.status_code == 200
    n2_data = res_c2.json()["data"]
    notice2_id = n2_data["id"]
    assert n2_data["notice_no"] == f"{job_no}J-02"
    assert n2_data["dept_type"] == "AUTO"

    # 5. 分页列表查询
    res_list = client.get(f"/api/v1/plm/tech-notices?job_no={job_no}", headers=admin_headers)
    assert res_list.status_code == 200
    list_items = res_list.json()["data"]["items"]
    assert len(list_items) == 2

    # 6. 第一份技术通知单提审
    res_submit = client.post(f"/api/v1/plm/tech-notices/{notice1_id}/submit", headers=admin_headers)
    assert res_submit.status_code == 200
    sub_data = res_submit.json()["data"]
    assert sub_data["status"] == "IN_REVIEW"

    # 7. 主管审批 PASS，自动下发物保部唐波待办
    res_review = client.post(
        f"/api/v1/plm/tech-notices/{notice1_id}/review",
        json={"action": "PASS", "comment": "同意泵头锻件与电机提报，请物保部尽快下单"},
        headers=admin_headers
    )
    assert res_review.status_code == 200
    rev_data = res_review.json()["data"]
    assert rev_data["status"] == "APPROVED"
    assert "唐波" in rev_data["purchaser"]

    # 8. 详情验证
    res_detail = client.get(f"/api/v1/plm/tech-notices/{notice1_id}", headers=admin_headers)
    assert res_detail.status_code == 200
    det = res_detail.json()["data"]
    assert det["status"] == "APPROVED"
    assert det["approver_name"] is not None

    # 9. 第二份技术通知单测试驳回与修改重提
    client.post(f"/api/v1/plm/tech-notices/{notice2_id}/submit", headers=admin_headers)
    res_rej = client.post(
        f"/api/v1/plm/tech-notices/{notice2_id}/review",
        json={"action": "REJECT", "comment": "PLC选型建议升级为带冗余功能的型号"},
        headers=admin_headers
    )
    assert res_rej.status_code == 200
    assert res_rej.json()["data"]["status"] == "REJECTED"

    # 驳回后可编辑
    res_update = client.put(
        f"/api/v1/plm/tech-notices/{notice2_id}",
        json={"title": "电气控制系统PLC与高压变频器采购(已更正冗余CPU)"},
        headers=admin_headers
    )
    assert res_update.status_code == 200
    assert res_update.json()["data"]["title"] == "电气控制系统PLC与高压变频器采购(已更正冗余CPU)"

    # 10. 验证作业号全链看板 JobChainView 聚合数据
    res_chain = client.get(f"/api/v1/erp/jobs/{job_no}/chain", headers=admin_headers)
    assert res_chain.status_code == 200
    chain_data = res_chain.json()["data"]
    assert chain_data["job_no"] == job_no
    assert "tech_notice_info" in chain_data
    tn_info = chain_data["tech_notice_info"]
    assert tn_info["notice_count"] == 2
    assert tn_info["total_long_lead_items"] == 3
    assert len(tn_info["notices"]) == 2
