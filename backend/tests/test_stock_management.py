"""
ERP 库存管理与出入库记录台账 (Goods Movement Ledger) 集成测试
覆盖：
1. 出入库凭证原子过账 (POST /stock-movements)；
2. 入库记录分组筛选 (type_group=IN)；
3. 出库记录分组筛选 (type_group=OUT)；
4. 全厂实时物料库存台账与低库存预警 (GET /stock-movements/inventory)；
5. 单物料收发存汇总与最近流水 (GET /stock-movements/material/{id}/summary)。
"""
import uuid

import pytest

from app.core.database import SessionLocal
from app.models.material import ItemRevision, Material


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_stock_inventory_and_movements_api(client, admin_headers, db_session):
    uid = uuid.uuid4().hex[:6].upper()

    # 1. 创建测试物料并初始化安全库存
    mat = Material(code=f"MAT-STK-{uid}", name=f"库存测试物料-{uid}", category="WG", unit="件")
    db_session.add(mat)
    db_session.flush()

    rev = ItemRevision(
        item_id=mat.id,
        revision="A",
        cost_price=50.0,
        safety_stock=10.0,
        stock_qty=0.0,
        is_current=True,
    )
    db_session.add(rev)
    mat.current_revision_id = rev.id
    mat.current_revision = rev
    db_session.commit()

    # 2. 检验期初实时库存台账 (应为 EMPTY 零库存缺货)
    res_inv = client.get(f"/api/v1/stock-movements/inventory?keyword={mat.code}", headers=admin_headers)
    assert res_inv.status_code == 200
    inv_data = res_inv.json()["data"]
    assert inv_data["total"] >= 1
    target_item = next(it for it in inv_data["items"] if it["material_id"] == mat.id)
    assert target_item["stock_status"] == "EMPTY"
    assert target_item["current_stock"] == 0.0

    # 3. 登记一笔采购入库凭证 (入库 8 件，低于安全库存 10 件)
    in_payload = {
        "material_id": mat.id,
        "movement_type": "IN_PURCHASE",
        "quantity": 8.0,
        "unit": "件",
        "warehouse_location": "A-01-01",
        "source_doc_no": f"PO-{uid}",
        "notes": "采购到货入库过账",
    }
    res_post_in = client.post("/api/v1/stock-movements", json=in_payload, headers=admin_headers)
    assert res_post_in.status_code == 200
    assert res_post_in.json()["code"] == 0

    # 4. 再次查询库存台账，当前在库为 8，安全库存为 10，应为 LOW (低库存预警)
    res_inv2 = client.get(f"/api/v1/stock-movements/inventory?keyword={mat.code}", headers=admin_headers)
    assert res_inv2.status_code == 200
    item2 = next(it for it in res_inv2.json()["data"]["items"] if it["material_id"] == mat.id)
    assert item2["stock_status"] == "LOW"
    assert item2["current_stock"] == 8.0

    # 5. 登记一笔车间领料出库凭证 (出库 3 件)
    out_payload = {
        "material_id": mat.id,
        "movement_type": "OUT_WORK_ORDER",
        "quantity": 3.0,
        "unit": "件",
        "source_doc_no": f"WO-{uid}",
        "notes": "车间领料出库",
    }
    res_post_out = client.post("/api/v1/stock-movements", json=out_payload, headers=admin_headers)
    assert res_post_out.status_code == 200
    assert res_post_out.json()["code"] == 0

    # 6. 查询入库记录 (type_group=IN)，断言包含入库凭证且数量为正数
    res_in_list = client.get(f"/api/v1/stock-movements?type_group=IN&source_doc_no={uid}", headers=admin_headers)
    assert res_in_list.status_code == 200
    assert len(res_in_list.json()["data"]["items"]) >= 1
    assert res_in_list.json()["data"]["items"][0]["quantity"] == 8.0

    # 7. 查询出库记录 (type_group=OUT)，断言包含出库凭证且数量为负数
    res_out_list = client.get(f"/api/v1/stock-movements?type_group=OUT&source_doc_no={uid}", headers=admin_headers)
    assert res_out_list.status_code == 200
    assert len(res_out_list.json()["data"]["items"]) >= 1
    assert res_out_list.json()["data"]["items"][0]["quantity"] == -3.0

    # 8. 查询单物料收发存明细 (GET /material/{id}/summary)
    res_summary = client.get(f"/api/v1/stock-movements/material/{mat.id}/summary", headers=admin_headers)
    assert res_summary.status_code == 200
    s_data = res_summary.json()["data"]
    assert s_data["current_stock"] == 5.0  # 8 - 3 = 5
    assert s_data["total_in"] == 8.0
    assert s_data["total_out"] == 3.0
    assert len(s_data["recent_movements"]) >= 2


def test_batch_init_method_b_api(client, admin_headers, db_session):
    uid = uuid.uuid4().hex[:6].upper()

    # 创建三种不同类别的零库存物料
    mat_cp = Material(code=f"CP-TEST-{uid}", name=f"成品测试-{uid}", category="CP", unit="台")
    mat_lj = Material(code=f"LJ-TEST-{uid}", name=f"零件测试-{uid}", category="LJ", unit="件")
    mat_wg = Material(code=f"WG-TEST-{uid}", name=f"外购测试-{uid}", category="WG", unit="件")
    db_session.add_all([mat_cp, mat_lj, mat_wg])
    db_session.commit()

    # 调用方式B批量建账接口
    res_init = client.post("/api/v1/stock-movements/batch-init-method-b", headers=admin_headers)
    assert res_init.status_code == 200
    assert res_init.json()["code"] == 0
    init_data = res_init.json()["data"]
    assert init_data["total_materials"] >= 3
    assert "成品库" in init_data["by_warehouse"]
    assert "零件库" in init_data["by_warehouse"]
    assert "配套库" in init_data["by_warehouse"]

    # 验证成品物料已建账 10 台且在成品库
    res_cp = client.get(f"/api/v1/stock-movements/inventory?keyword={mat_cp.code}", headers=admin_headers)
    assert res_cp.status_code == 200
    cp_item = next(it for it in res_cp.json()["data"]["items"] if it["material_id"] == mat_cp.id)
    assert cp_item["current_stock"] == 10.0
    assert cp_item["warehouse_name"] == "成品库"

    # 验证零件物料已建账 50 件且在零件库
    res_lj = client.get(f"/api/v1/stock-movements/inventory?keyword={mat_lj.code}", headers=admin_headers)
    assert res_lj.status_code == 200
    lj_item = next(it for it in res_lj.json()["data"]["items"] if it["material_id"] == mat_lj.id)
    assert lj_item["current_stock"] == 50.0
    assert lj_item["warehouse_name"] == "零件库"

    # 验证外购件已建账 200 件且在配套库
    res_wg = client.get(f"/api/v1/stock-movements/inventory?keyword={mat_wg.code}", headers=admin_headers)
    assert res_wg.status_code == 200
    wg_item = next(it for it in res_wg.json()["data"]["items"] if it["material_id"] == mat_wg.id)
    assert wg_item["current_stock"] == 200.0
    assert wg_item["warehouse_name"] == "配套库"

    # 验证仓库过滤
    res_wh_filter = client.get("/api/v1/stock-movements/inventory?warehouse=成品库", headers=admin_headers)
    assert res_wh_filter.status_code == 200
    assert all(it["warehouse_name"] == "成品库" for it in res_wh_filter.json()["data"]["items"])
