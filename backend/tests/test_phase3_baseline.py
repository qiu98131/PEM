import uuid

from app.core.database import SessionLocal
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.material import ItemRevision, Material
from app.models.partner import Supplier
from app.models.supplier_price import SupplierPrice


def test_item_planning_parameters_model_and_defaults():
    """测试 ItemRevision 计划参数字段扩展与默认值持久化"""
    db = SessionLocal()
    try:
        mat_code = f"WG-TEST-{uuid.uuid4().hex[:5].upper()}"
        mat = Material(
            code=mat_code,
            name="测试用高压针阀",
            category="WG",
            unit="件",
            status=1
        )
        db.add(mat)
        db.flush()

        # 验证默认值
        rev = ItemRevision(
            item_id=mat.id,
            revision="A",
            lifecycle_state="DRAFT"
        )
        db.add(rev)
        db.flush()

        mat.current_revision_id = rev.id
        db.commit()

        # 重新从数据库读取验证
        db.refresh(rev)
        assert rev.purch_lead_time_days == 7
        assert rev.prod_lead_time_days == 3
        assert rev.moq == 1.0
        assert rev.lot_increment == 1.0
        assert rev.loss_rate == 0.0
        assert rev.is_common is False

        # 验证 Material 属性代理访问
        db.refresh(mat)
        assert mat.purch_lead_time_days == 7
        assert mat.prod_lead_time_days == 3
        assert mat.moq == 1.0
        assert mat.lot_increment == 1.0
        assert mat.loss_rate == 0.0
        assert mat.is_common is False
    finally:
        db.close()


def test_supplier_price_model_persistence():
    """测试供应商报价价格库 (mm_erp_supplier_price) 模型建立与外键关联"""
    db = SessionLocal()
    try:
        # 1. 创建供应商
        sup_code = f"SUP-TEST-{uuid.uuid4().hex[:5].upper()}"
        supplier = Supplier(
            supplier_code=sup_code,
            supplier_name="德国哈斯克尔高压气动设备制造厂",
            short_name="哈斯克尔"
        )
        db.add(supplier)

        # 2. 创建物料
        mat_code = f"WG-TEST-{uuid.uuid4().hex[:5].upper()}"
        material = Material(
            code=mat_code,
            name="超高压气动增压泵",
            category="WG"
        )
        db.add(material)
        db.flush()

        # 3. 创建报价记录
        price = SupplierPrice(
            supplier_id=supplier.id,
            material_id=material.id,
            unit_price=12500.0,
            tax_rate=0.13,
            currency="CNY",
            min_pack_qty=1.0,
            lead_time_days=21,
            source="CONTRACT",
            status="ACTIVE",
            notes="2026年度框架采购协议价"
        )
        db.add(price)
        db.commit()

        # 4. 查询验证
        db.refresh(price)
        assert price.id is not None
        assert price.unit_price == 12500.0
        assert price.supplier.short_name == "哈斯克尔"
        assert price.material.name == "超高压气动增压泵"
        assert price.is_deleted is False
    finally:
        db.close()


def test_erp_error_codes_and_exception_handling(client, admin_headers):
    """测试 ERP 3xxxx 细分错误码与异常拦截机制"""
    err = ERPBusinessError(
        ERPErrorCode.PLANNING_PARAMS_MISSING,
        msg="物料缺失采购提前期参数",
        data={"material_code": "LJ-001"}
    )
    assert err.code == 30002
    assert err.msg == "物料缺失采购提前期参数"
    assert err.data == {"material_code": "LJ-001"}

    # 测试作业号重复注册错误码
    dup_err = ERPBusinessError(ERPErrorCode.JOB_NO_DUPLICATE)
    assert dup_err.code == 30101
    assert "重复注册" in dup_err.msg


def test_material_planning_readiness_dashboard_api(client, admin_headers):
    """测试 GET /api/v1/materials/planning-readiness 齐套度看板接口与度量"""
    res = client.get("/api/v1/materials/planning-readiness", headers=admin_headers)
    assert res.status_code == 200
    resp_data = res.json()
    assert resp_data["code"] == 0
    data = resp_data["data"]

    assert "total_materials" in data
    assert "ready_materials" in data
    assert "overall_readiness_rate" in data
    assert data["target_rate"] == 80.0
    assert "is_gate_m1_ready" in data
    assert "category_stats" in data
    assert isinstance(data["category_stats"], list)
    assert len(data["category_stats"]) > 0

    # 验证分类统计结构
    first_cat = data["category_stats"][0]
    assert "category" in first_cat
    assert "category_name" in first_cat
    assert "total_count" in first_cat
    assert "ready_count" in first_cat
    assert "readiness_rate" in first_cat


def test_single_material_planning_params_update(client, admin_headers):
    """测试单个物料计划参数更新与范围校验拦截"""
    # 1. 创建测试物料
    code = f"LJ-TEST-{uuid.uuid4().hex[:5].upper()}"
    res_create = client.post("/api/v1/materials", json={
        "code": code,
        "name": "高压柱塞泵体",
        "category": "LJ",
        "unit": "件",
        "spec": "200MPa 锻钢",
        "purch_lead_time_days": 10,
        "prod_lead_time_days": 5,
        "moq": 2.0,
        "loss_rate": 0.05,
        "is_common": False
    }, headers=admin_headers)
    assert res_create.status_code == 200
    mat = res_create.json()["data"]
    mat_id = mat["id"]

    # 2. 正常更新计划参数
    res_update = client.put(f"/api/v1/materials/{mat_id}/planning-params", json={
        "purch_lead_time_days": 15,
        "prod_lead_time_days": 8,
        "moq": 5.0,
        "lot_increment": 2.0,
        "loss_rate": 0.08,
        "is_common": True
    }, headers=admin_headers)
    assert res_update.status_code == 200
    updated_mat = res_update.json()["data"]
    assert updated_mat["purch_lead_time_days"] == 15
    assert updated_mat["prod_lead_time_days"] == 8
    assert updated_mat["moq"] == 5.0
    assert updated_mat["lot_increment"] == 2.0
    assert updated_mat["loss_rate"] == 0.08
    assert updated_mat["is_common"] is True

    # 3. 校验非法参数拦截 (如非法损耗率 >= 1.0)
    res_invalid = client.put(f"/api/v1/materials/{mat_id}/planning-params", json={
        "loss_rate": 1.5
    }, headers=admin_headers)
    assert res_invalid.status_code == 200
    res_json = res_invalid.json()
    assert res_json["code"] == 30002
    assert "工废损耗率必须在 0.0 到 1.0 之间" in res_json["msg"]


def test_batch_planning_params_update(client, admin_headers):
    """测试物料计划参数批量设置接口"""
    code1 = f"WG-TEST-{uuid.uuid4().hex[:5].upper()}"
    code2 = f"WG-TEST-{uuid.uuid4().hex[:5].upper()}"

    res1 = client.post("/api/v1/materials", json={"code": code1, "name": "高压调压阀", "category": "WG"}, headers=admin_headers)
    res2 = client.post("/api/v1/materials", json={"code": code2, "name": "高压止回阀", "category": "WG"}, headers=admin_headers)
    m1_id = res1.json()["data"]["id"]
    m2_id = res2.json()["data"]["id"]

    # 批量更新这两个物料为通用件且采购周期为 5 天
    res_batch = client.post("/api/v1/materials/batch-planning-params", json={
        "material_ids": [m1_id, m2_id],
        "purch_lead_time_days": 5,
        "moq": 100.0,
        "is_common": True
    }, headers=admin_headers)
    assert res_batch.status_code == 200
    assert res_batch.json()["data"]["updated_count"] == 2

    # 验证 m1 是否生效
    res_m1 = client.get(f"/api/v1/materials/{m1_id}", headers=admin_headers)
    m1_data = res_m1.json()["data"]
    assert m1_data["purch_lead_time_days"] == 5
    assert m1_data["moq"] == 100.0
    assert m1_data["is_common"] is True
