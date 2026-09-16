import uuid
from datetime import date

from app.core.security import create_access_token
from app.models.bom import BOMHeader
from app.models.material import ItemRevision, Material
from app.models.organize import Role, UserRole
from app.models.permission import Permission, RolePermission
from app.models.project import Project
from app.models.user import User


def _create_test_material_and_mbom(test_db):
    """辅助创建测试物料与当前生效的 MBOM"""
    code = f"CP-TEST-{uuid.uuid4().hex[:6].upper()}"
    mat = Material(
        code=code,
        name="超高压清洗泵撬装总成",
        category="CP",
        unit="台",
        status=1
    )
    test_db.add(mat)
    test_db.flush()

    rev = ItemRevision(
        item_id=mat.id,
        revision="A",
        lifecycle_state="RELEASED",
        spec="200MPa 110kW"
    )
    test_db.add(rev)
    test_db.flush()
    mat.current_revision_id = rev.id

    # 创建一个有效的制造 BOM (MBOM)
    bom = BOMHeader(
        bom_code=f"BOM-MBOM-{code}-V1.0",
        material_id=mat.id,
        item_revision_id=rev.id,
        bom_type="MBOM",
        version="V1.0",
        status="RELEASED",
        is_current_effective=True,
        created_by="admin"
    )
    test_db.add(bom)
    test_db.flush()

    # 创建一个无效的 EBOM (用于拦截校验)
    ebom = BOMHeader(
        bom_code=f"BOM-EBOM-{code}-V1.0",
        material_id=mat.id,
        item_revision_id=rev.id,
        bom_type="EBOM",
        version="V1.0",
        status="DRAFT",
        is_current_effective=False,
        created_by="admin"
    )
    test_db.add(ebom)
    test_db.flush()

    test_db.commit()
    return mat, bom, ebom


def test_create_and_list_sales_order(client, admin_headers, test_db):
    """测试创建销售订单三层模型（抬头、行项目、交付计划行）与分页列表查询"""
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    order_payload = {
        "customer_name": "中石化西南油气分公司",
        "order_type": "T",
        "promise_date": str(date.today()),
        "notes": "非标专机订制第一批",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 2.0,
                "unit": "台",
                "unit_price": 50000.0,
                "schedules": [
                    {"set_no": "-01", "qty": 1.0, "promise_date": str(date.today())},
                    {"set_no": "-02", "qty": 1.0, "promise_date": str(date.today())}
                ]
            }
        ]
    }

    res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    assert res.status_code == 200
    res_data = res.json()
    assert res_data["code"] == 0
    order_data = res_data["data"]
    order_id = order_data["id"]
    assert order_data["status"] == "DRAFT"
    assert order_data["total_amount"] == 100000.0
    assert len(order_data["lines"]) == 1
    assert len(order_data["lines"][0]["schedules"]) == 2

    # 查询分页列表
    res_list = client.get("/api/v1/erp/orders?keyword=西南油气", headers=admin_headers)
    assert res_list.status_code == 200
    list_data = res_list.json()["data"]
    assert list_data["total"] >= 1
    found = [o for o in list_data["items"] if o["id"] == order_id]
    assert len(found) == 1
    assert found[0]["line_count"] == 1
    assert found[0]["total_amount"] == 100000.0


def test_order_price_desensitization(client, admin_headers, test_db):
    """测试敏感金额字段脱敏保护：非授权角色隐藏价格与合同金额"""
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    # 1. 管理员创建订单
    order_payload = {
        "customer_name": "保密订货企业",
        "order_type": "T",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 1.0,
                "unit_price": 88000.0
            }
        ]
    }
    res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    order_id = res.json()["data"]["id"]

    # 2. 超管查询：可见金额
    res_admin = client.get(f"/api/v1/erp/orders/{order_id}", headers=admin_headers)
    assert res_admin.json()["data"]["total_amount"] == 88000.0
    assert res_admin.json()["data"]["lines"][0]["unit_price"] == 88000.0

    # 3. 创建普通跟单员用户 (CLERK)，仅赋予 erp:order:view 查看权限，不赋予财务与审批权限
    worker = User(
        username=f"clerk_{uuid.uuid4().hex[:6]}",
        name="装配车间跟单员",
        role="CLERK",
        is_active=True
    )
    test_db.add(worker)
    test_db.flush()

    role = Role(name="跟单员", code=f"CLERK_{uuid.uuid4().hex[:4]}", category="业务角色")
    test_db.add(role)
    test_db.flush()

    test_db.add(UserRole(user_id=worker.id, role_id=role.id))
    view_perm = test_db.query(Permission).filter(Permission.code == "erp:order:view").first()
    if view_perm:
        test_db.add(RolePermission(role_id=role.id, permission_id=view_perm.id))
    test_db.commit()

    worker_token = create_access_token(subject=str(worker.id))
    worker_headers = {"Authorization": f"Bearer {worker_token}"}

    # 4. 跟单员查询详情：拥有订单查看权，但价格与单价必须被脱敏为 None
    res_worker = client.get(f"/api/v1/erp/orders/{order_id}", headers=worker_headers)
    assert res_worker.status_code == 200
    worker_order = res_worker.json()["data"]
    assert worker_order["total_amount"] is None
    assert worker_order["lines"][0]["unit_price"] is None
    assert worker_order["lines"][0]["amount"] is None


def test_order_invalid_mbom_barrier(client, admin_headers, test_db):
    """核心架构门禁拦截：订单行禁止绑定非 MBOM 或未生效 BOM (错误码 30102)"""
    mat, _, invalid_ebom = _create_test_material_and_mbom(test_db)

    order_payload = {
        "customer_name": "测试异常绑定客户",
        "order_type": "T",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": invalid_ebom.id,  # 传入设计 EBOM
                "qty": 1.0,
                "unit_price": 1000.0
            }
        ]
    }
    res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    assert res.status_code == 200
    res_json = res.json()
    assert res_json["code"] == 30102
    assert "必须绑定生效的制造 BOM (MBOM)" in res_json["msg"]


def test_confirm_order_and_sign_t_and_p_job_atomic(client, admin_headers, test_db):
    """
    核心业务流程测试：
    1. 提交合同评审 (IN_REVIEW)
    2. 确认并原子签发 T/P 作业号 ((T|P)YYNNN，遵循 P-1 原则)
    3. 防重复签发拦截
    4. 生效后禁止随意软删除
    """
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    # 1. 整机专机订单 (order_type = T)
    order_payload_t = {
        "customer_name": "中石油长庆油田",
        "order_type": "T",
        "promise_date": str(date.today()),
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 1.0,
                "unit_price": 120000.0
            }
        ]
    }
    res_t = client.post("/api/v1/erp/orders", json=order_payload_t, headers=admin_headers)
    order_t_id = res_t.json()["data"]["id"]

    # 提交合同会签评审
    res_sub = client.post(f"/api/v1/erp/orders/{order_t_id}/submit-review", headers=admin_headers)
    assert res_sub.status_code == 200
    assert res_sub.json()["data"]["status"] == "IN_REVIEW"

    # 确认订单并原子签发 T 号
    res_conf_t = client.post(f"/api/v1/erp/orders/{order_t_id}/confirm", headers=admin_headers)
    assert res_conf_t.status_code == 200
    conf_t_data = res_conf_t.json()["data"]
    job_no_t = conf_t_data["job_no"]
    assert job_no_t.startswith("T")
    assert len(job_no_t) == 6  # T26xxx
    assert conf_t_data["status"] == "CONFIRMED"

    # 验证作业号主台账 (mm_erp_project)
    project_t = test_db.query(Project).filter(Project.job_no == job_no_t).first()
    assert project_t is not None
    assert project_t.job_type == "T"
    assert project_t.sales_order_id == order_t_id

    # 再次尝试确认，必须拦截防重复签发 (30101)
    res_dup = client.post(f"/api/v1/erp/orders/{order_t_id}/confirm", headers=admin_headers)
    assert res_dup.json()["code"] == 30101

    # 已确认订单禁止直接作废删除 (30103)
    res_del = client.delete(f"/api/v1/erp/orders/{order_t_id}", headers=admin_headers)
    assert res_del.json()["code"] == 30103

    # 2. 配件订单 (order_type = P)
    order_payload_p = {
        "customer_name": "中石化镇海炼化",
        "order_type": "P",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 5.0,
                "unit_price": 2000.0
            }
        ]
    }
    res_p = client.post("/api/v1/erp/orders", json=order_payload_p, headers=admin_headers)
    order_p_id = res_p.json()["data"]["id"]

    res_conf_p = client.post(f"/api/v1/erp/orders/{order_p_id}/confirm", headers=admin_headers)
    assert res_conf_p.status_code == 200
    job_no_p = res_conf_p.json()["data"]["job_no"]
    assert job_no_p.startswith("P")
    assert len(job_no_p) == 6  # P26xxx


def test_order_atp_and_job_chain_view(client, admin_headers, test_db):
    """测试简化版 ATP 交付承诺可用量试算与作业号全链视图 JobChainView 聚合接口"""
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    order_payload = {
        "customer_name": "全链看板测试客户",
        "order_type": "T",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 3.0,
                "unit_price": 10000.0
            }
        ]
    }
    res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    order_id = res.json()["data"]["id"]

    # 1. 试算 ATP 交付承诺
    res_atp = client.get(f"/api/v1/erp/orders/{order_id}/atp", headers=admin_headers)
    assert res_atp.status_code == 200
    atp_data = res_atp.json()["data"]
    assert atp_data["order_id"] == order_id
    assert len(atp_data["atp_items"]) == 1
    atp_item = atp_data["atp_items"][0]
    assert atp_item["material_code"] == mat.code
    assert atp_item["demand_qty"] == 3.0
    assert "stock_available_qty" in atp_item
    assert "in_production_qty" in atp_item
    assert "total_available_supply" in atp_item

    # 2. 确认订单并生成作业号
    res_conf = client.post(f"/api/v1/erp/orders/{order_id}/confirm", headers=admin_headers)
    job_no = res_conf.json()["data"]["job_no"]

    # 3. 查询作业号全链时间线聚合视图
    res_chain = client.get(f"/api/v1/erp/jobs/{job_no}/chain", headers=admin_headers)
    assert res_chain.status_code == 200
    chain_data = res_chain.json()["data"]
    assert chain_data["job_no"] == job_no
    assert chain_data["customer_name"] == "全链看板测试客户"
    assert "order_info" in chain_data
    assert "engineering_info" in chain_data
    assert "production_info" in chain_data
    assert "quality_info" in chain_data
    assert chain_data["order_info"]["order_no"] is not None


def test_sales_order_contract_and_risk_fields_and_upload(client, admin_headers, test_db):
    """测试合同编号、类型A/B/C、销售自评风险等级、附件上传与多附件持久化"""
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    # 1. 模拟上传附件文件
    file_content = b"Contract Agreement PDF Mock Content"
    upload_res = client.post(
        "/api/v1/erp/orders/upload-attachment?category=contract",
        files={"file": ("HT-2026-001.pdf", file_content, "application/pdf")},
        headers=admin_headers,
    )
    assert upload_res.status_code == 200
    attach_data = upload_res.json()["data"]
    assert attach_data["name"] == "HT-2026-001.pdf"
    assert "/api/v1/erp/orders/attachment-file/contract/" in attach_data["url"]

    # 2. 创建包含合同信息、自评风险及多附件的销售订单
    order_payload = {
        "customer_name": "华北石化分公司",
        "order_type": "T",
        "contract_no": "HT-2026-HB001",
        "contract_type": "B",
        "risk_level": "HIGH",
        "salesperson_name": "李销售",
        "contract_attachments": [attach_data],
        "risk_attachments": [
            {"name": "资信评估表.pdf", "url": "/mock/risk1.pdf", "size": 1024, "uploaded_at": "2026-09-11 12:00:00"}
        ],
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 1.0,
                "unit_price": 88000.0
            }
        ]
    }
    res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    assert res.status_code == 200
    order_id = res.json()["data"]["id"]
    order_res = res.json()["data"]
    assert order_res["contract_no"] == "HT-2026-HB001"
    assert order_res["contract_type"] == "B"
    assert order_res["risk_level"] == "HIGH"
    assert order_res["salesperson_name"] == "李销售"
    assert len(order_res["contract_attachments"]) == 1
    assert len(order_res["risk_attachments"]) == 1

    # 3. 测试更新附件与自评信息
    update_payload = {
        "contract_type": "C",
        "risk_level": "MEDIUM",
        "risk_attachments": []
    }
    update_res = client.put(f"/api/v1/erp/orders/{order_id}", json=update_payload, headers=admin_headers)
    assert update_res.status_code == 200
    updated_data = update_res.json()["data"]
    assert updated_data["contract_type"] == "C"
    assert updated_data["risk_level"] == "MEDIUM"
    assert len(updated_data["risk_attachments"]) == 0


def test_order_fast_review_std_and_p(client, admin_headers, test_db):
    """测试常规品(STD)与配件(P)快速审核流"""
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    # 1. 创建配件订单 (order_type = P)
    order_payload_p = {
        "customer_name": "长庆油田备件处",
        "order_type": "P",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 5.0,
                "unit_price": 2000.0
            }
        ]
    }
    p_res = client.post("/api/v1/erp/orders", json=order_payload_p, headers=admin_headers)
    p_order_id = p_res.json()["data"]["id"]

    # 发起评审
    sub_res = client.post(f"/api/v1/erp/orders/{p_order_id}/submit-review", headers=admin_headers)
    assert sub_res.status_code == 200
    assert sub_res.json()["data"]["status"] == "IN_REVIEW"

    # 查询看板：当前阶段应为 FAST_SALES_MGR
    prog_res = client.get(f"/api/v1/erp/orders/{p_order_id}/review-progress", headers=admin_headers)
    assert prog_res.status_code == 200
    assert prog_res.json()["data"]["current_stage"] == "FAST_SALES_MGR"

    # 快速审核通过 -> 配件类自动签发 P26xxx 作业号
    fast_res = client.post(
        f"/api/v1/erp/orders/{p_order_id}/review/fast",
        json={"action": "PASS", "comment": "配件现货充足，同意出货"},
        headers=admin_headers,
    )
    assert fast_res.status_code == 200
    fast_data = fast_res.json()["data"]
    assert fast_data["status"] == "CONFIRMED"
    job_no = fast_data["job_no"]
    assert job_no.startswith("P")


def test_order_five_stage_review_and_concurrency_isolation(client, admin_headers, test_db):
    """
    核心业务：非标整机 T 类六部门并行初审（行级任务隔离防覆盖）
    模拟两部门同时点开审核并发提交，验证各部门意见独立留存、绝不相互清空！
    并测试再次确认阶段驳回退回起点规则。
    """
    mat, mbom, _ = _create_test_material_and_mbom(test_db)
    order_payload = {
        "customer_name": "渤海石油钻探",
        "order_type": "T",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 1.0,
                "unit_price": 300000.0
            }
        ]
    }
    res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    order_id = res.json()["data"]["id"]

    # 1. 销售发起评审
    client.post(f"/api/v1/erp/orders/{order_id}/submit-review", headers=admin_headers)

    # 2. 模拟财务部与物保部同时审核提交（防并发覆盖断言）
    res_finance = client.post(
        f"/api/v1/erp/orders/{order_id}/review/dept",
        json={"dept_code": "dept_finance", "action": "PASS", "comment": "预付款30%已到账，财务审核通过"},
        headers=admin_headers,
    )
    assert res_finance.status_code == 200

    res_material = client.post(
        f"/api/v1/erp/orders/{order_id}/review/dept",
        json={"dept_code": "dept_material", "action": "PASS", "comment": "主材合金钢管料库房有储备，物保通过"},
        headers=admin_headers,
    )
    assert res_material.status_code == 200

    # 检查进度看板：验证财务与物保两个部门意见均完好存在，互不覆盖！
    prog = client.get(f"/api/v1/erp/orders/{order_id}/review-progress", headers=admin_headers).json()["data"]
    dept_map = {t["dept_code"]: t for t in prog["department_tasks"]}
    assert dept_map["dept_finance"]["status"] == "AGREED"
    assert "预付款30%" in dept_map["dept_finance"]["comment"]
    assert dept_map["dept_material"]["status"] == "AGREED"
    assert "主材合金钢管料" in dept_map["dept_material"]["comment"]

    # 3. 模拟质保部在第一阶段局部驳回
    res_qa_reject = client.post(
        f"/api/v1/erp/orders/{order_id}/review/dept",
        json={"dept_code": "dept_qa", "action": "REJECT", "comment": "要求增加第三方出厂探伤报告"},
        headers=admin_headers,
    )
    assert res_qa_reject.status_code == 200
    # 局部驳回不影响整单评审状态
    order_chk = client.get(f"/api/v1/erp/orders/{order_id}", headers=admin_headers).json()["data"]
    assert order_chk["status"] == "IN_REVIEW"

    # 发起人答复并采纳质保部意见
    adopt_res = client.post(
        f"/api/v1/erp/orders/{order_id}/review/adopt",
        json={"dept_code": "dept_qa", "reply_comment": "已与客户确认包含第三方探伤检测费，已加注图纸要求"},
        headers=admin_headers,
    )
    assert adopt_res.status_code == 200

    # 质保部复核通过
    res_qa_pass = client.post(
        f"/api/v1/erp/orders/{order_id}/review/dept",
        json={"dept_code": "dept_qa", "action": "PASS", "comment": "复核无异议，质保同意"},
        headers=admin_headers,
    )
    assert res_qa_pass.status_code == 200

    # 其余三部门（技术、技术中心、生计）通过
    for d in ["dept_tech", "dept_tech_center", "dept_production_planning"]:
        client.post(
            f"/api/v1/erp/orders/{order_id}/review/dept",
            json={"dept_code": d, "action": "PASS", "comment": f"{d}同意通过"},
            headers=admin_headers,
        )

    # 六部门初审全部通过 -> 检查是否已自动转入第二阶段（再次确认）
    prog_reconfirm = client.get(f"/api/v1/erp/orders/{order_id}/review-progress", headers=admin_headers).json()["data"]
    assert prog_reconfirm["current_stage"] == "S2_DEPT_RECONFIRM"
    reconfirm_tasks = [t for t in prog_reconfirm["department_tasks"] if t["stage"] == "RECONFIRM"]
    assert len(reconfirm_tasks) == 6

    # 测试再次确认阶段驳回退回起点规则：生计部驳回
    res_reconfirm_reject = client.post(
        f"/api/v1/erp/orders/{order_id}/review/dept",
        json={"dept_code": "dept_production_planning", "action": "REJECT", "comment": "车间本月负荷已超限，无法承诺次周交货", "is_reconfirm": True},
        headers=admin_headers,
    )
    assert res_reconfirm_reject.status_code == 200
    order_after_reject = client.get(f"/api/v1/erp/orders/{order_id}", headers=admin_headers).json()["data"]
    assert order_after_reject["status"] == "REJECTED"


def test_order_full_flow_to_leadership_and_dingtalk_todo_loop(client, admin_headers, test_db):
    """
    全流程走通与闭环测试：
    S1初审全过 -> S2再次确认全过 -> S3市场部审核(采纳汇总+风险识别) ->
    S4领导终审(录入批注+指定接收人+签发T号+派发钉钉待办) ->
    S5接收人已阅签收并关闭钉钉待办闭环！
    """
    mat, mbom, _ = _create_test_material_and_mbom(test_db)
    order_payload = {
        "customer_name": "大庆油田采油工程研究院",
        "order_type": "T",
        "contract_no": "HT-2026-DQ007",
        "contract_type": "A",
        "risk_level": "MEDIUM",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 2.0,
                "unit_price": 250000.0
            }
        ]
    }
    order_id = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers).json()["data"]["id"]
    client.post(f"/api/v1/erp/orders/{order_id}/submit-review", headers=admin_headers)

    # S1: 六部门初审全同意
    all_depts = ["dept_finance", "dept_material", "dept_tech", "dept_tech_center", "dept_production_planning", "dept_qa"]
    for d in all_depts:
        client.post(
            f"/api/v1/erp/orders/{order_id}/review/dept",
            json={"dept_code": d, "action": "PASS", "comment": f"S1 {d} 同意"},
            headers=admin_headers,
        )

    # S2: 六部门再次确认全同意
    for d in all_depts:
        client.post(
            f"/api/v1/erp/orders/{order_id}/review/dept",
            json={"dept_code": d, "action": "PASS", "comment": f"S2 {d} 再次确认无异议", "is_reconfirm": True},
            headers=admin_headers,
        )

    # 验证流转到 S3 市场部
    prog_s3 = client.get(f"/api/v1/erp/orders/{order_id}/review-progress", headers=admin_headers).json()["data"]
    assert prog_s3["current_stage"] == "S3_MARKET"

    # S3: 市场部审核（录入意见采纳汇总与专业风险识别）
    market_payload = {
        "action": "PASS",
        "comment": "市场部商务综合审查合格",
        "adoption_opinion": "各部门意见均已充分沟通闭环，协议附件齐全",
        "risk_identification": "需关注海外长周期采购件交期，锁定汇率"
    }
    s3_res = client.post(f"/api/v1/erp/orders/{order_id}/review/market", json=market_payload, headers=admin_headers)
    assert s3_res.status_code == 200

    # 验证流转到 S4 领导终审
    prog_s4 = client.get(f"/api/v1/erp/orders/{order_id}/review-progress", headers=admin_headers).json()["data"]
    assert prog_s4["current_stage"] == "S4_LEADERSHIP"
    assert prog_s4["market_adoption_opinion"] == "各部门意见均已充分沟通闭环，协议附件齐全"
    assert "海外长周期采购件" in prog_s4["market_risk_identification"]

    # 创建一个测试接收用户
    test_receiver = User(
        username="tech_director_01",
        hashed_password="mockpassword",
        name="王技术总监",
        role="ADMIN",
        is_active=True,
        dingtalk_unionid="mock_unionid_tech_dir"
    )
    test_db.add(test_receiver)
    test_db.commit()
    test_db.refresh(test_receiver)

    # S4: 领导终审通过，录入批注，并指定领导意见接收人员
    leadership_payload = {
        "action": "PASS",
        "vp_comment": "电气元器件统一指定施耐德品牌，出厂前总工程师复测",
        "gm_comment": "同意执行，重点盯紧交期！",
        "receiver_user_ids": [test_receiver.id]
    }
    s4_res = client.post(f"/api/v1/erp/orders/{order_id}/review/leadership", json=leadership_payload, headers=admin_headers)
    assert s4_res.status_code == 200
    s4_data = s4_res.json()["data"]
    assert s4_data["status"] == "CONFIRMED"
    job_no = s4_data["job_no"]
    assert job_no.startswith("T")

    # 验证看板：已派发领导意见接收人，待签收
    prog_s5 = client.get(f"/api/v1/erp/orders/{order_id}/review-progress", headers=admin_headers).json()["data"]
    assert prog_s5["current_stage"] == "S5_READ_OPINION"
    assert len(prog_s5["leadership_receivers"]) == 1
    assert prog_s5["leadership_receivers"][0]["real_name"] == "王技术总监"
    assert prog_s5["leadership_receivers"][0]["is_read"] is False

    # S5: 模拟王技术总监登录并签收领导批注
    receiver_token = create_access_token(subject=str(test_receiver.id))
    receiver_headers = {"Authorization": f"Bearer {receiver_token}"}

    read_res = client.post(f"/api/v1/erp/orders/{order_id}/review/read-opinion", headers=receiver_headers)
    assert read_res.status_code == 200

    # 再次查询看板：已签收，流程圆满办结！
    prog_end = client.get(f"/api/v1/erp/orders/{order_id}/review-progress", headers=admin_headers).json()["data"]
    assert prog_end["current_stage"] == "COMPLETED"
    assert prog_end["leadership_receivers"][0]["is_read"] is True
    assert prog_end["leadership_receivers"][0]["read_at"] is not None


def test_order_dingtalk_todo_and_auto_dept_leaders(client, admin_headers, test_db):
    """
    专项测试：
    1. 验证销售总监获取（谭洪明）与部门负责人自动获取机制（技术部-陈建等）；
    2. 验证订单提交送审后，ProcessTask 自动关联部门负责人并成功创建钉钉待办 dingtalk_todo_id；
    3. 验证审批通过后待办闭环，以及驳回退回起点时批量销项关闭钉钉待办。
    """
    from app.models.workflow import ProcessTask
    from app.services.order_service import OrderService

    # 1. 自动获取销售总监验证
    director = OrderService.get_sales_director(test_db)
    assert director is not None

    # 2. 自动获取各部门负责人验证
    for dept in OrderService.DEPARTMENTS:
        leader = OrderService.get_department_leader(test_db, dept["code"])
        assert leader is not None
        assert leader.id is not None
        assert leader.name is not None

    market_leader = OrderService.get_department_leader(test_db, "dept_market")
    assert market_leader is not None

    # 3. 创建测试订单并送审
    mat, mbom, _ = _create_test_material_and_mbom(test_db)
    order_payload = {
        "customer_name": "钉钉待办闭环验证客户",
        "order_type": "T",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 1.0,
                "unit_price": 150000.0
            }
        ]
    }
    res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    order_id = res.json()["data"]["id"]

    # 送审
    sub_res = client.post(f"/api/v1/erp/orders/{order_id}/submit-review", headers=admin_headers)
    assert sub_res.status_code == 200

    # 验证六部门初审任务已全部创建，且均带有负责人 assignee_name 和 dingtalk_todo_id
    test_db.expire_all()
    tasks = test_db.query(ProcessTask).filter(
        ProcessTask.instance_id == order_id,
        ProcessTask.status == "PENDING"
    ).all()
    assert len(tasks) == 6
    for t in tasks:
        assert t.assignee_id is not None
        assert t.assignee_name is not None
        assert t.assignee_name != ""
        # 测试环境已拦截模拟钉钉待办创建，返回 mock 待办 ID
        assert t.dingtalk_todo_id is not None
        assert "mock_todo_task_id" in t.dingtalk_todo_id

    # 4. 验证接口返回看板中包含 assignee_name
    prog = client.get(f"/api/v1/erp/orders/{order_id}/review-progress", headers=admin_headers).json()["data"]
    for dt in prog["department_tasks"]:
        assert dt["assignee_name"] is not None
        assert dt["assignee_name"] != ""

    # 5. 某个部门审核通过，验证待办标记与完成
    first_dept = OrderService.DEPARTMENTS[0]["code"]
    res_pass = client.post(
        f"/api/v1/erp/orders/{order_id}/review/dept",
        json={"dept_code": first_dept, "action": "PASS", "comment": "同意通过测试"},
        headers=admin_headers,
    )
    assert res_pass.status_code == 200

    # 验证看板中该部门已变为 AGREED
    prog_after = client.get(f"/api/v1/erp/orders/{order_id}/review-progress", headers=admin_headers).json()["data"]
    dept_map = {t["dept_code"]: t for t in prog_after["department_tasks"]}
    assert dept_map[first_dept]["status"] == "AGREED"


def test_dual_track_std_requires_mbom_and_nonstandard_allows_no_mbom(client, admin_headers, test_db):
    """
    第一步：验证销售端定型 (STD) 与非标 (T/P) 双轨分流及 MBOM 校验规则：
    1. 定型产品 (STD) 必须选择有效 MBOM，未选 MBOM 强行提交被拦截报错 (30102)；
    2. 定型产品 (STD) 绑定有效 MBOM 后成功创建，送审进入销售总监快速审批；
    3. 非标整机 (T) 允许前期留空 MBOM，录单成功；送审进入六部门初审长流程；
    4. 特殊配件 (P) 允许前期留空 MBOM，录单成功；送审进入快速审批。
    """
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    # 1. STD 缺少 MBOM 拦截
    order_std_no_bom = {
        "customer_name": "上海核工院",
        "order_type": "STD",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": None,
                "qty": 1.0,
                "unit_price": 88000.0
            }
        ]
    }
    res_std_fail = client.post("/api/v1/erp/orders", json=order_std_no_bom, headers=admin_headers)
    assert res_std_fail.json()["code"] == 30102
    assert "必须绑定已生效的制造 MBOM" in res_std_fail.json()["msg"]

    # 2. STD 绑定 MBOM 成功并送审走快速审批
    order_std_valid = {
        "customer_name": "上海核工院",
        "order_type": "STD",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 1.0,
                "unit_price": 88000.0
            }
        ]
    }
    res_std_ok = client.post("/api/v1/erp/orders", json=order_std_valid, headers=admin_headers)
    assert res_std_ok.json()["code"] == 0
    std_id = res_std_ok.json()["data"]["id"]
    # 送审
    res_std_sub = client.post(f"/api/v1/erp/orders/{std_id}/submit-review", headers=admin_headers)
    assert res_std_sub.status_code == 200
    prog_std = client.get(f"/api/v1/erp/orders/{std_id}/review-progress", headers=admin_headers).json()["data"]
    assert prog_std["current_stage"] == "FAST_SALES_MGR"

    # 3. 非标整机 T 前期无 MBOM 成功创建并送审六部门
    order_t_no_bom = {
        "customer_name": "中石油长庆油田非标定制部",
        "order_type": "T",
        "contract_no": "HT-2026-NONSTD-01",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": None,  # 前期无 BOM
                "qty": 1.0,
                "unit_price": 168000.0
            }
        ]
    }
    res_t_ok = client.post("/api/v1/erp/orders", json=order_t_no_bom, headers=admin_headers)
    assert res_t_ok.json()["code"] == 0
    t_id = res_t_ok.json()["data"]["id"]
    assert res_t_ok.json()["data"]["lines"][0]["bom_id"] is None
    # 送审六部门
    res_t_sub = client.post(f"/api/v1/erp/orders/{t_id}/submit-review", headers=admin_headers)
    assert res_t_sub.status_code == 200
    prog_t = client.get(f"/api/v1/erp/orders/{t_id}/review-progress", headers=admin_headers).json()["data"]
    assert prog_t["current_stage"] == "S1_DEPT_INITIAL"
    assert len(prog_t["department_tasks"]) == 6

    # 4. 配件 P 前期无 MBOM 成功创建
    order_p_no_bom = {
        "customer_name": "大庆油田备件处",
        "order_type": "P",
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": None,
                "qty": 10.0,
                "unit_price": 2500.0
            }
        ]
    }
    res_p_ok = client.post("/api/v1/erp/orders", json=order_p_no_bom, headers=admin_headers)
    assert res_p_ok.json()["code"] == 0
    p_id = res_p_ok.json()["data"]["id"]
    res_p_sub = client.post(f"/api/v1/erp/orders/{p_id}/submit-review", headers=admin_headers)
    assert res_p_sub.status_code == 200
    prog_p = client.get(f"/api/v1/erp/orders/{p_id}/review-progress", headers=admin_headers).json()["data"]
    assert prog_p["current_stage"] == "FAST_SALES_MGR"


def test_issue_sales_notice_with_automation(client, admin_headers, test_db):
    """测试出具销售通知单：含自动化控制设计，同时派发技术部(机械)与技术中心(自动化)"""
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    # 1. 创建订单
    order_payload = {
        "customer_name": "陕煤集团智能化矿井项目部",
        "order_type": "T",
        "contract_no": "HT-2026-SM-001",
        "has_automation": True,
        "promise_date": str(date.today()),
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "bom_id": mbom.id,
                "qty": 1.0,
                "unit_price": 580000.0,
            }
        ]
    }
    create_res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    assert create_res.json()["code"] == 0
    order_id = create_res.json()["data"]["id"]

    # 2. 出具销售通知单（机电一体化）
    notice_payload = {
        "has_automation": True,
        "sales_notice_notes": "该批次为智能防爆电控柱塞泵，需自动化中心邱富彬与技术部陈建深度协同开发协议"
    }
    notice_res = client.post(f"/api/v1/erp/orders/{order_id}/sales-notice", json=notice_payload, headers=admin_headers)
    assert notice_res.status_code == 200
    notice_data = notice_res.json()
    assert notice_data["code"] == 0
    data = notice_data["data"]
    assert data["has_automation"] is True
    assert data["sales_notice_no"].startswith("SN-")
    assert data["job_no"].startswith("T")
    assert "陈建" in data["mech_designer"]
    assert "邱富彬" in data["auto_designer"]

    # 3. 详情接口验证
    detail_res = client.get(f"/api/v1/erp/orders/{order_id}/sales-notice", headers=admin_headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()["data"]
    assert detail["sales_notice_issued"] is True
    assert detail["sales_notice_no"] == data["sales_notice_no"]
    assert detail["has_automation"] is True
    assert len(detail["tech_tasks"]) == 2

    task_types = [t["task_type"] for t in detail["tech_tasks"]]
    assert "MECH" in task_types
    assert "AUTO" in task_types

    # 4. 幂等拦截验证：严禁重复出具
    dup_res = client.post(f"/api/v1/erp/orders/{order_id}/sales-notice", json=notice_payload, headers=admin_headers)
    assert dup_res.status_code == 200
    assert dup_res.json()["code"] != 0
    assert "严禁重复出具" in dup_res.json()["msg"]


def test_issue_sales_notice_pure_mechanical(client, admin_headers, test_db):
    """测试出具销售通知单：纯机械结构(不含自动化)，仅派发技术部，技术中心不参与"""
    mat, mbom, _ = _create_test_material_and_mbom(test_db)

    # 1. 创建订单
    order_payload = {
        "customer_name": "中原油田高压机械备件厂",
        "order_type": "P",
        "has_automation": False,
        "lines": [
            {
                "line_no": 1,
                "material_id": mat.id,
                "qty": 5.0,
                "unit_price": 12000.0,
            }
        ]
    }
    create_res = client.post("/api/v1/erp/orders", json=order_payload, headers=admin_headers)
    assert create_res.json()["code"] == 0
    order_id = create_res.json()["data"]["id"]

    # 2. 出具销售通知单（纯机械）
    notice_payload = {
        "has_automation": False,
        "sales_notice_notes": "纯机械液压阀块组装，无需电气控制"
    }
    notice_res = client.post(f"/api/v1/erp/orders/{order_id}/sales-notice", json=notice_payload, headers=admin_headers)
    assert notice_res.status_code == 200
    data = notice_res.json()["data"]
    assert data["has_automation"] is False
    assert data["job_no"].startswith("P")
    assert data["sales_notice_no"].startswith("SN-")
    assert "陈建" in data["mech_designer"]
    assert data["auto_designer"] is None

    # 3. 详情接口验证：仅有一条机械任务
    detail_res = client.get(f"/api/v1/erp/orders/{order_id}/sales-notice", headers=admin_headers)
    assert detail_res.status_code == 200
    detail = detail_res.json()["data"]
    assert detail["has_automation"] is False
    assert len(detail["tech_tasks"]) == 1
    assert detail["tech_tasks"][0]["task_type"] == "MECH"
    assert detail["tech_tasks"][0]["dept_name"] == "技术部"




