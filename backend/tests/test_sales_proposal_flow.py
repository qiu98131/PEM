from datetime import date

from fastapi.testclient import TestClient

from app.models.order import SalesOrder
from app.models.partner import Customer
from main import app


def test_full_sales_proposal_to_technical_agreement_and_order_flow(test_db, admin_headers):
    """
    全链路闭环测试:
    1. 方案制作: 编制 140MPa 超高压气体增压试验机技术方案及核心工况指标;
    2. 方案评审: 提交技术部与生产部联合评审, 评分并审核通过 (APPROVED);
    3. 方案报价: 基于通过的方案编制报价单, 测算料工费与毛利率;
    4. 客户反馈: 客户满意接受 (CUSTOMER_ACCEPTED);
    5. 转化为技术协议: 一键生成正式《技术协议书》, 校验工况参数与供货范围自动继承;
    6. 协议签署: 双方签字盖章生效 (SIGNED_EFFECTIVE);
    7. 生成销售订单: 一键转化非标销售订单, 验证技术交底回填与关联关系.
    """
    client = TestClient(app)
    headers = admin_headers

    # 0. 准备客户数据
    customer = test_db.query(Customer).filter(Customer.customer_name == "某航天动力研究所").first()
    if not customer:
        customer = Customer(
            customer_code="CUST-HT-999",
            customer_name="某航天动力研究所",
            short_name="航天动力所",
            status=1,
            is_deleted=False,
        )
        test_db.add(customer)
        test_db.commit()
        test_db.refresh(customer)

    # 1. 方案制作
    proposal_payload = {
        "title": "航天某型号140MPa高压气体增压与爆破试验系统技术方案",
        "customer_id": customer.id,
        "customer_name": customer.customer_name,
        "lead_time_days": 45,
        "budget_amount": 350000.0,
        "target_device_type": "超高压气体增压试验系统",
        "pressure_rating": "140MPa",
        "medium": "高纯氮气/氦气",
        "flow_rate": "5.5 L/min",
        "temperature_range": "-40℃ ~ +80℃",
        "drive_mode": "气动增压驱动",
        "control_system": "PLC + 上位工控机自动数据采集系统",
        "explosion_proof": True,
        "technical_summary": "采用双级气动增压泵并联配置，具备微机全自动加压、多级超压联锁保护与保压曲线实时存储功能。",
        "configurations": [
            {"item_name": "双级气动气体增压泵", "spec_model": "MAXPRO DLE75-2", "qty": 1, "unit": "台", "estimated_cost": 45000.0},
            {"item_name": "超高压气控针阀组", "spec_model": "200MPa耐压", "qty": 4, "unit": "套", "estimated_cost": 12000.0},
            {"item_name": "高精度压力变送器", "spec_model": "0-160MPa, 0.1%FS", "qty": 2, "unit": "只", "estimated_cost": 8000.0},
            {"item_name": "PLC防爆电控测控柜", "spec_model": "西门子S7-1200", "qty": 1, "unit": "套", "estimated_cost": 25000.0},
        ],
        "notes": "满足国军标 GJB 试验技术要求",
    }

    resp_p_create = client.post("/api/v1/erp/proposals", json=proposal_payload, headers=headers)
    assert resp_p_create.status_code == 200, resp_p_create.text
    p_data = resp_p_create.json()["data"]
    proposal_id = p_data["id"]
    proposal_no = p_data["proposal_no"]
    assert proposal_no.startswith("SOL-")

    # 查询详情
    resp_p_detail = client.get(f"/api/v1/erp/proposals/{proposal_id}", headers=headers)
    assert resp_p_detail.status_code == 200
    assert resp_p_detail.json()["data"]["pressure_rating"] == "140MPa"
    assert resp_p_detail.json()["data"]["status"] == "DRAFT"

    # 2. 提交评审
    resp_submit = client.post(f"/api/v1/erp/proposals/{proposal_id}/submit-review", headers=headers)
    assert resp_submit.status_code == 200
    assert resp_submit.json()["data"]["status"] == "REVIEWING"

    # 3. 部门联合评审（技术部专家审核并同意通过）
    review_payload = {
        "dept_name": "技术部",
        "review_result": "APPROVED",
        "feasibility_score": 95,
        "delivery_assessment": "FEASIBLE",
        "tech_risks": "高压管路需特别注意 140MPa 卡套式锥面密封工艺；",
        "cost_risks": "进口增压泵采购供货期约需 3 周；",
        "comment": "技术可行性良好，工况参数符合技术标准，建议批准报价。",
    }
    resp_review = client.post(f"/api/v1/erp/proposals/{proposal_id}/reviews", json=review_payload, headers=headers)
    assert resp_review.status_code == 200

    # 验证方案主状态已转为 APPROVED
    resp_p_detail_after = client.get(f"/api/v1/erp/proposals/{proposal_id}", headers=headers)
    assert resp_p_detail_after.json()["data"]["status"] == "APPROVED"
    assert len(resp_p_detail_after.json()["data"]["reviews"]) == 1

    # 4. 编制销售报价单
    quote_payload = {
        "title": "航天某动力所140MPa高压气体试验系统销售报价",
        "proposal_id": proposal_id,
        "customer_id": customer.id,
        "customer_name": customer.customer_name,
        "salesperson_name": "张工",
        "validity_days": 30,
        "delivery_cycle_days": 45,
        "material_cost": 90000.0,
        "manufacturing_cost": 25000.0,
        "outsource_cost": 8000.0,
        "assembly_test_cost": 12000.0,
        "dev_design_cost": 20000.0,
        "shipping_cost": 5000.0,
        "profit_rate": 0.28,
        "tax_rate": 0.13,
        "discount_amount": 0.0,
        "total_quote_price": 228000.0,
        "payment_terms": "合同签订后预付30%，出厂检验合格付30%，终验证书签署后付30%，质保金10%一年后付清。",
        "items": [
            {"line_no": 1, "item_name": "140MPa高压气体增压试验机", "spec": "140MPa/气驱", "qty": 1, "unit": "台", "unit_price": 208000.0, "total_price": 208000.0},
            {"line_no": 2, "item_name": "备用高压密封组件包", "spec": "耐磨聚四氟乙烯/氟胶", "qty": 2, "unit": "套", "unit_price": 10000.0, "total_price": 20000.0},
        ],
        "notes": "报价含13%增值税及现场安装技术指导费",
    }
    resp_q_create = client.post("/api/v1/erp/quotations", json=quote_payload, headers=headers)
    assert resp_q_create.status_code == 200, resp_q_create.text
    q_data = resp_q_create.json()["data"]
    quotation_id = q_data["id"]
    quotation_no = q_data["quotation_no"]
    assert quotation_no.startswith("QT-")

    # 5. 发送报价给客户
    resp_q_send = client.post(f"/api/v1/erp/quotations/{quotation_id}/send", headers=headers)
    assert resp_q_send.status_code == 200
    assert resp_q_send.json()["data"]["status"] == "SENT"

    # 尝试未客户满意前转化技术协议（应该被拦截报错）
    resp_convert_fail = client.post(f"/api/v1/erp/quotations/{quotation_id}/convert-to-agreement", headers=headers)
    assert resp_convert_fail.status_code == 400 or resp_convert_fail.json().get("code") != 0

    # 6. 客户满意确认 (CUSTOMER_ACCEPTED)
    feedback_payload = {
        "is_accepted": True,
        "feedback": "技术指标满足航天所科研试验要求，商务报价 22.8 万元已获领导办公会批准同意，请尽快拟定技术协议会签！",
    }
    resp_feedback = client.post(f"/api/v1/erp/quotations/{quotation_id}/feedback", json=feedback_payload, headers=headers)
    assert resp_feedback.status_code == 200
    assert resp_feedback.json()["data"]["status"] == "CUSTOMER_ACCEPTED"

    # 7. 用户满意后转化为技术协议
    resp_convert = client.post(f"/api/v1/erp/quotations/{quotation_id}/convert-to-agreement", headers=headers)
    assert resp_convert.status_code == 200, resp_convert.text
    agreement_data = resp_convert.json()["data"]
    agreement_id = agreement_data["id"]
    agreement_no = agreement_data["agreement_no"]
    assert agreement_no.startswith("TA-")

    # 验证技术协议详情：工况参数与供货范围均已完整继承！
    resp_a_detail = client.get(f"/api/v1/erp/agreements/{agreement_id}", headers=headers)
    assert resp_a_detail.status_code == 200
    ag_info = resp_a_detail.json()["data"]
    assert ag_info["status"] == "DRAFT"
    assert ag_info["technical_params"]["pressure_rating"] == "140MPa"
    assert ag_info["technical_params"]["medium"] == "高纯氮气/氦气"
    assert len(ag_info["scope_of_supply"]) == 2

    # 8. 双方盖章签署技术协议 (生效)
    sign_payload = {
        "sign_date": str(date.today()),
        "effective_date": str(date.today()),
        "our_signatory": "谭洪明 (捷特总工)",
        "customer_signatory": "刘所长 (航天动力所装备处)",
        "attachments": [{"name": "航天140MPa增压系统技术协议_盖章扫描件.pdf", "url": "/mock/ta.pdf", "size": 102400}],
    }
    resp_sign = client.post(f"/api/v1/erp/agreements/{agreement_id}/sign", json=sign_payload, headers=headers)
    assert resp_sign.status_code == 200
    assert resp_sign.json()["data"]["status"] == "SIGNED_EFFECTIVE"

    # 9. 基于生效技术协议一键生成销售订单
    order_convert_payload = {
        "order_type": "T",
        "salesperson_name": "张工",
    }
    resp_to_order = client.post(f"/api/v1/erp/agreements/{agreement_id}/convert-to-order", json=order_convert_payload, headers=headers)
    assert resp_to_order.status_code == 200, resp_to_order.text
    order_result = resp_to_order.json()["data"]
    sales_order_id = order_result["sales_order_id"]
    sales_order_no = order_result["sales_order_no"]
    assert sales_order_no.startswith("SO-")
    assert order_result["technical_agreement_no"] == agreement_no

    # 查询销售订单，验证已正确关联技术协议及交底说明
    so = test_db.query(SalesOrder).filter(SalesOrder.id == sales_order_id).first()
    assert so is not None
    assert so.technical_agreement_id == agreement_id
    assert so.technical_agreement_no == agreement_no
    assert "140MPa" in so.sales_notice_notes
    assert so.total_amount == 228000.0
