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
