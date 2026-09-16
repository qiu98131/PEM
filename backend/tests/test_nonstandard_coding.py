import uuid

from app.models.material import MaterialCategory
from app.services.document_service import DocumentService
from app.services.material_coding_service import validate_material_code


def test_generate_next_custom_task_no(test_db):
    # 1. 默认生成
    t_no = DocumentService.generate_next_custom_task_no(test_db, is_part=False)
    p_no = DocumentService.generate_next_custom_task_no(test_db, is_part=True)

    assert t_no.startswith("T")
    assert len(t_no) == 6  # e.g. T26001
    assert p_no.startswith("P")
    assert len(p_no) == 6  # e.g. P26001


def test_validate_nonstandard_material_codes(test_db):
    # 1. 零部件 (LS/LJ): T26012-JT75.1-1, T26012-JT75.1-1M
    ok1, msg1, meta1 = validate_material_code(test_db, "T26012-JT75.1-1", MaterialCategory.LS.value)
    assert ok1 is True, msg1
    assert meta1["order_no"] == "T26012"
    assert meta1["base_part_code"] == "JT75.1-1"

    ok2, msg2, meta2 = validate_material_code(test_db, "T26012-JT75.1-1M", MaterialCategory.LS.value)
    assert ok2 is True, msg2
    assert meta2["type"] == "BLANK_STOCK"
    assert meta2["base_part_code"] == "JT75.1-1"

    # 配件作业零部件
    ok3, msg3, meta3 = validate_material_code(test_db, "P26012-JT75.1-1", MaterialCategory.LS.value)
    assert ok3 is True, msg3
    assert meta3["order_no"] == "P26012"

    ok4, msg4, meta4 = validate_material_code(test_db, "P26012-JT75.1-1M", MaterialCategory.LJ.value)
    assert ok4 is True, msg4
    assert meta4["type"] == "BLANK_STOCK"

    # 2. 成台/成品 (CP): T26012-3DY400-60, T26012-3DY400-60-02 (第2台产品)
    ok5, msg5, meta5 = validate_material_code(test_db, "T26012-3DY400-60", MaterialCategory.CP.value)
    assert ok5 is True, msg5
    assert meta5["order_no"] == "T26012"
    assert meta5["base_model"] == "3DY400-60"

    ok6, msg6, meta6 = validate_material_code(test_db, "T26012-3DY400-60-02", MaterialCategory.CP.value)
    assert ok6 is True, msg6
    assert meta6["order_no"] == "T26012"
    assert meta6["unit_no"] == "02"
    assert meta6["base_model"] == "3DY400-60"


def test_api_nonstandard_endpoints_and_create_material(client, admin_headers):
    # 1. 获取下一个非标作业号
    res_t = client.get("/api/v1/documents/next-task-no?is_part=false", headers=admin_headers)
    assert res_t.status_code == 200
    t_no = res_t.json()["data"]["task_no"]
    assert t_no.startswith("T")

    res_p = client.get("/api/v1/documents/next-task-no?is_part=true", headers=admin_headers)
    assert res_p.status_code == 200
    p_no = res_p.json()["data"]["task_no"]
    assert p_no.startswith("P")

    # 2. 创建一个带非标作业号的临时图纸
    suffix = uuid.uuid4().hex[:6].upper()
    doc_res = client.post("/api/v1/documents", json={
        "doc_code": f"JT75.1-{suffix}",
        "doc_name": "非标定制法兰座",
        "drawing_stage": "TEMPORARY",
        "project_no": "T26012",
        "customer_name": "航天试验院",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert doc_res.status_code == 200
    doc_id = doc_res.json()["data"]["id"]

    # 3. 进主物料建档 (零部件)
    mat_res = client.post(f"/api/v1/documents/{doc_id}/create-material", json={
        "is_product": False,
        "is_blank": False
    }, headers=admin_headers)
    assert mat_res.status_code == 200
    mat_data = mat_res.json()["data"]
    assert mat_data["material_code"] == f"T26012-JT75.1-{suffix}"
    assert mat_data["category"] == "LS"

    # 4. 进主物料建档 (毛坯/坯料 M)
    mat_blank_res = client.post(f"/api/v1/documents/{doc_id}/create-material", json={
        "is_product": False,
        "is_blank": True
    }, headers=admin_headers)
    assert mat_blank_res.status_code == 200
    assert mat_blank_res.json()["data"]["material_code"] == f"T26012-JT75.1-{suffix}M"
