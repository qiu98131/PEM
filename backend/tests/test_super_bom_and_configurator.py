import uuid

import pytest

from app.services.super_bom_service import safe_eval_rule


def test_safe_eval_rule_unit():
    """
    单元测试：验证安全 AST 规则评估器及沙箱注入防御
    """
    ctx = {
        "PRESSURE": "70MPA",
        "POWER": "DIESEL",
        "EXPLOSION_PROOF": "EX_DIIBT4",
        "VOLTAGE": 380,
        "IS_MOBILE": True,
    }

    # 1. 基础等值与布尔
    assert safe_eval_rule("PRESSURE == '70MPA'", ctx) is True
    assert safe_eval_rule("PRESSURE == '140MPA'", ctx) is False
    assert safe_eval_rule("IS_MOBILE == True", ctx) is True

    # 2. 逻辑组合 (and, or, not)
    assert safe_eval_rule("PRESSURE == '70MPA' and POWER == 'DIESEL'", ctx) is True
    assert safe_eval_rule("PRESSURE == '100MPA' or POWER == 'DIESEL'", ctx) is True
    assert safe_eval_rule("not (POWER == 'ELECTRIC')", ctx) is True

    # 3. 容器匹配 (in, not in)
    assert safe_eval_rule("PRESSURE in ['35MPA', '70MPA', '100MPA']", ctx) is True
    assert safe_eval_rule("POWER not in ['ELECTRIC', 'PNEUMATIC']", ctx) is True

    # 4. 大小写宽容
    assert safe_eval_rule("pressure == '70mpa'", ctx) is True

    # 5. 数值比对
    assert safe_eval_rule("VOLTAGE >= 380", ctx) is True
    assert safe_eval_rule("VOLTAGE < 220", ctx) is False

    # 6. 安全沙箱拦截：禁止函数调用与敏感注入
    with pytest.raises(ValueError):
        safe_eval_rule("__import__('os').system('ls')", ctx)

    with pytest.raises(ValueError):
        safe_eval_rule("eval('1+1')", ctx)


def test_variant_features_and_options_api(client, admin_headers):
    """
    测试选配特征池与选项字典 API 的 CRUD 操作与预设自举
    """
    # 1. 获取列表 (触发预设自动初始化)
    res = client.get("/api/v1/boms/features", headers=admin_headers)
    assert res.status_code == 200
    features = res.json()["data"]
    assert len(features) >= 4
    feature_codes = [f["feature_code"] for f in features]
    assert "PRESSURE" in feature_codes
    assert "POWER" in feature_codes

    # 2. 新建自定义特征
    custom_code = f"VALVE_TYPE_{uuid.uuid4().hex[:4].upper()}"
    res_create = client.post("/api/v1/boms/features", json={
        "feature_code": custom_code,
        "feature_name": "控制阀组型式",
        "data_type": "STRING",
        "is_required": True,
        "options": [
            {"option_code": "MANUAL", "option_name": "手动截止针阀"},
            {"option_code": "PNEUMATIC", "option_name": "气动先导球阀"}
        ]
    }, headers=admin_headers)
    assert res_create.status_code == 200
    feat_data = res_create.json()["data"]
    feat_id = feat_data["id"]
    assert feat_data["feature_code"] == custom_code
    assert len(feat_data["options"]) == 2

    # 3. 为特征新增选项
    res_opt = client.post(f"/api/v1/boms/features/{feat_id}/options", json={
        "option_code": "ELECTRO_HYDRAULIC",
        "option_name": "电液伺服比例阀",
        "cost_factor": 1.8
    }, headers=admin_headers)
    assert res_opt.status_code == 200
    opt_data = res_opt.json()["data"]
    opt_id = opt_data["id"]
    assert opt_data["option_code"] == "ELECTRO_HYDRAULIC"

    # 4. 删除选项与特征
    res_del_opt = client.delete(f"/api/v1/boms/features/options/{opt_id}", headers=admin_headers)
    assert res_del_opt.status_code == 200
    res_del_feat = client.delete(f"/api/v1/boms/features/{feat_id}", headers=admin_headers)
    assert res_del_feat.status_code == 200


def test_super_bom_rules_and_configurator_flow(client, admin_headers):
    """
    全流程测试：
    1. 建立超级 BOM 母版 (150% 结构，包含标配件与多压力/动力互斥模块)
    2. 子项挂载 SuperBOMRule (INCLUDE, 互斥组 mutex_group)
    3. 试算预览配置 (preview_only=True)
    4. 一键派生实物生产 100% MBOM (preview_only=False)
    5. 验证派生 BOM 继承母版谱系且精确裁减未命中项
    """
    # 1. 创建母版物料与可选子物料
    uid = uuid.uuid4().hex[:6].upper()
    res_top = client.post("/api/v1/materials", json={
        "code": f"SUPER-M-{uid}",
        "name": "超高压试压机150%母版整机",
        "category": "整机",
        "unit": "台"
    }, headers=admin_headers)
    assert res_top.status_code == 200
    top_mat_id = res_top.json()["data"]["id"]

    # 必配通用底架
    res_frame = client.post("/api/v1/materials", json={
        "code": f"FRAME-{uid}",
        "name": "重型通用框架底座",
        "category": "结构件",
        "unit": "件"
    }, headers=admin_headers)
    frame_id = res_frame.json()["data"]["id"]

    # 70MPa 泵组
    res_pump_70 = client.post("/api/v1/materials", json={
        "code": f"PUMP-70M-{uid}",
        "name": "70MPa 柱塞试压泵总成",
        "category": "泵组",
        "unit": "台"
    }, headers=admin_headers)
    pump_70_id = res_pump_70.json()["data"]["id"]

    # 140MPa 极限泵组
    res_pump_140 = client.post("/api/v1/materials", json={
        "code": f"PUMP-140M-{uid}",
        "name": "140MPa 极限柱塞试压泵总成",
        "category": "泵组",
        "unit": "台"
    }, headers=admin_headers)
    pump_140_id = res_pump_140.json()["data"]["id"]

    # 柴油机动力单元
    res_diesel = client.post("/api/v1/materials", json={
        "code": f"DIESEL-{uid}",
        "name": "110kW 柴油机动力单元",
        "category": "动力",
        "unit": "台"
    }, headers=admin_headers)
    diesel_id = res_diesel.json()["data"]["id"]

    # 电动机单元
    res_electric = client.post("/api/v1/materials", json={
        "code": f"ELEC-{uid}",
        "name": "75kW 工业变频电机单元",
        "category": "动力",
        "unit": "台"
    }, headers=admin_headers)
    electric_id = res_electric.json()["data"]["id"]

    # 2. 创建 150% 超级母版 BOM (TYPICAL)
    res_bom = client.post("/api/v1/boms", json={
        "material_id": top_mat_id,
        "bom_type": "TYPICAL",
        "version": "V1.0",
        "notes": "150% 参数化超级母版 BOM",
        "items": [
            {"child_material_id": frame_id, "quantity": 1, "position_no": "A-01"},
            {"child_material_id": pump_70_id, "quantity": 1, "position_no": "P-01"},
            {"child_material_id": pump_140_id, "quantity": 1, "position_no": "P-02"},
            {"child_material_id": diesel_id, "quantity": 1, "position_no": "M-01"},
            {"child_material_id": electric_id, "quantity": 1, "position_no": "M-02"},
        ]
    }, headers=admin_headers)
    assert res_bom.status_code == 200
    bom_data = res_bom.json()["data"]
    bom_id = bom_data["id"]
    items = bom_data["items"]
    assert len(items) == 5

    item_map = {item["child_material_id"]: item["id"] for item in items}

    # 3. 为可选子项挂载超级选配规则
    # 70MPa 泵: PRESSURE == '70MPA' (互斥组 PUMP_GRP)
    client.post(f"/api/v1/boms/items/{item_map[pump_70_id]}/super-rules", json={
        "bom_item_id": item_map[pump_70_id],
        "rule_type": "INCLUDE",
        "rule_expression": "PRESSURE == '70MPA'",
        "mutex_group": "PUMP_GRP",
        "description": "70MPa 压力配置时选用"
    }, headers=admin_headers)

    # 140MPa 泵: PRESSURE == '140MPA' (互斥组 PUMP_GRP)
    client.post(f"/api/v1/boms/items/{item_map[pump_140_id]}/super-rules", json={
        "bom_item_id": item_map[pump_140_id],
        "rule_type": "INCLUDE",
        "rule_expression": "PRESSURE == '140MPA'",
        "mutex_group": "PUMP_GRP",
        "description": "140MPa 极限压力配置时选用"
    }, headers=admin_headers)

    # 柴油机: POWER == 'DIESEL' (互斥组 POWER_GRP)
    client.post(f"/api/v1/boms/items/{item_map[diesel_id]}/super-rules", json={
        "bom_item_id": item_map[diesel_id],
        "rule_type": "INCLUDE",
        "rule_expression": "POWER == 'DIESEL'",
        "mutex_group": "POWER_GRP",
        "description": "柴油机动力选用"
    }, headers=admin_headers)

    # 电机: POWER == 'ELECTRIC' (互斥组 POWER_GRP)
    client.post(f"/api/v1/boms/items/{item_map[electric_id]}/super-rules", json={
        "bom_item_id": item_map[electric_id],
        "rule_type": "INCLUDE",
        "rule_expression": "POWER == 'ELECTRIC'",
        "mutex_group": "POWER_GRP",
        "description": "电动动力选用"
    }, headers=admin_headers)

    # 4. 执行选配试算预览：选择 70MPa + 柴油机
    selected_cfg = {
        "PRESSURE": "70MPA",
        "POWER": "DIESEL"
    }
    res_preview = client.post(f"/api/v1/boms/{bom_id}/configure", json={
        "selected_features": selected_cfg,
        "preview_only": True
    }, headers=admin_headers)
    assert res_preview.status_code == 200
    prev_data = res_preview.json()["data"]
    assert prev_data["is_preview"] is True
    assert prev_data["total_source_items"] == 5
    assert prev_data["matched_count"] == 3  # frame(标配) + pump_70 + diesel
    assert prev_data["excluded_count"] == 2  # pump_140 和 electric 被裁减

    # 5. 执行正式选配派生：生成实物生产 MBOM
    res_derive = client.post(f"/api/v1/boms/{bom_id}/configure", json={
        "selected_features": selected_cfg,
        "target_bom_type": "MBOM",
        "target_version": "V1.0",
        "notes": "现场测试订制 70MPa 柴油机试压撬",
        "preview_only": False
    }, headers=admin_headers)
    assert res_derive.status_code == 200
    derive_data = res_derive.json()["data"]
    assert derive_data["is_preview"] is False
    derived_bom_id = derive_data["derived_bom_id"]
    assert derived_bom_id is not None
    assert derive_data["derived_material_code"] is not None

    # 6. 查询生成的制造 MBOM 详情
    res_mbom = client.get(f"/api/v1/boms/{derived_bom_id}", headers=admin_headers)
    assert res_mbom.status_code == 200
    mbom = res_mbom.json()["data"]
    assert mbom["bom_type"] == "MBOM"
    assert mbom["source_bom_id"] == bom_id
    assert len(mbom["items"]) == 3
    mbom_child_mat_ids = [i["child_material_id"] for i in mbom["items"]]
    assert frame_id in mbom_child_mat_ids
    assert pump_70_id in mbom_child_mat_ids
    assert diesel_id in mbom_child_mat_ids
    assert pump_140_id not in mbom_child_mat_ids
    assert electric_id not in mbom_child_mat_ids


def test_reverse_assembly_import_flow(client, admin_headers):
    """
    测试 CAD / Excel 装配清单逆向导入：
    1. 试算预览比对已建物料与新占位物料
    2. 确认导入，自动创建占位物料并建账 EBOM
    """
    uid = uuid.uuid4().hex[:4].upper()
    existing_code = f"STD-BOLT-{uid}"
    client.post("/api/v1/materials", json={
        "code": existing_code,
        "name": "高强度双头螺栓 M24x120",
        "category": "紧固件",
        "unit": "件"
    }, headers=admin_headers)

    import_items = [
        {
            "level": 1,
            "item_code": existing_code,
            "item_name": "高强度双头螺栓 M24x120",
            "quantity": 16.0,
            "unit": "件",
            "position_no": "B-01"
        },
        {
            "level": 1,
            "item_code": f"CAD-FLANGE-{uid}",
            "item_name": "特种高压连接法兰",
            "spec": "DN50 PN420",
            "quantity": 2.0,
            "unit": "件",
            "position_no": "F-01"
        }
    ]

    # 1. 试算比对预览
    res_parse = client.post("/api/v1/boms/reverse-import/parse", json={
        "top_assembly_code": f"ASSY-CAD-{uid}",
        "top_assembly_name": "逆向导入法兰管汇总成",
        "items": import_items
    }, headers=admin_headers)
    assert res_parse.status_code == 200
    parse_data = res_parse.json()["data"]
    assert parse_data["total_items"] == 2
    assert parse_data["existing_count"] == 1
    assert parse_data["new_placeholder_count"] == 1

    # 2. 确认导入
    res_confirm = client.post("/api/v1/boms/reverse-import/confirm", json={
        "top_assembly_code": f"ASSY-CAD-{uid}",
        "top_assembly_name": "逆向导入法兰管汇总成",
        "bom_type": "EBOM",
        "version": "V1.0",
        "items": import_items
    }, headers=admin_headers)
    assert res_confirm.status_code == 200
    confirm_data = res_confirm.json()["data"]
    assert confirm_data["items_count"] == 2
    assert confirm_data["new_materials_created"] == 1  # 自动创建了特种高压连接法兰物料

    # 验证新生成的 BOM 能正常查询且包含 2 个子项
    res_bom = client.get(f"/api/v1/boms/{confirm_data['bom_id']}", headers=admin_headers)
    assert res_bom.status_code == 200
    assert len(res_bom.json()["data"]["items"]) == 2
