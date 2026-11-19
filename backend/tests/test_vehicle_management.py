from datetime import datetime

from fastapi.testclient import TestClient

from main import app


def test_fleet_initialization_and_plate_update(test_db, admin_headers):
    """验证 6 辆基准车辆（3 货车 + 3 小车）初始化与车牌号补充更新"""
    client = TestClient(app)

    resp = client.get("/api/v1/erp/vehicles/fleet", headers=admin_headers)
    assert resp.status_code == 200, resp.text
    fleet = resp.json()["data"]
    assert len(fleet) == 6

    names = {v["vehicle_name"] for v in fleet}
    assert names == {"货车(5吨)", "货车(10吨)", "微货", "比亚迪-秦", "理想-ONE", "奥迪-A6L"}

    trucks = [v for v in fleet if v["vehicle_category"] == "TRUCK"]
    cars = [v for v in fleet if v["vehicle_category"] == "CAR"]
    assert len(trucks) == 3
    assert len(cars) == 3

    li_one = next(v for v in fleet if v["vehicle_name"] == "理想-ONE")
    assert li_one["exempt_guard_explain"] is True

    # 补充车牌号
    byd = next(v for v in fleet if v["vehicle_name"] == "比亚迪-秦")
    upd_resp = client.put(
        f"/api/v1/erp/vehicles/fleet/{byd['id']}",
        json={"plate_no": "川A·8899Q", "default_driver_name": "张书涛"},
        headers=admin_headers,
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["data"]["plate_no"] == "川A·8899Q"


def test_next_apply_no_continues_from_tritium_845(test_db, admin_headers):
    """验证新申请单流水号无缝接续氚云 844，自 CGYYYYMM845 起步"""
    client = TestClient(app)
    resp = client.get("/api/v1/erp/vehicles/applies/next-no", headers=admin_headers)
    assert resp.status_code == 200
    expected_no = f"CG{datetime.now().strftime('%Y%m')}845"
    assert resp.json()["data"]["next_apply_no"] == expected_no


def test_car_full_approval_dispatch_and_guard_roundtrip(test_db, admin_headers):
    """
    验证小车完整 6 阶段闭环：
    发起 ➔ 部门主管 ➔ 党政办(汪胜) ➔ 物保部(唐波)单独用车派车并抄送 ➔ 门卫登记外出与返回 ➔ 办结生效
    """
    client = TestClient(app)

    # 1. 发起小车申请
    create_payload = {
        "passenger_count": "2人",
        "companions": ["李工"],
        "apply_reason": "行政公差",
        "trip_type": "往返",
        "requested_car_type": "小车",
        "planned_start_time": "2026-11-18 09:00:00",
        "planned_return_time": "2026-11-18 17:00:00",
        "destination_region": "四川省-成都市-天府新区",
        "detailed_address": "天府国际会议中心",
        "job_no": "T26012",
        "save_as_draft": False,
    }
    r_create = client.post("/api/v1/erp/vehicles/applies", json=create_payload, headers=admin_headers)
    assert r_create.status_code == 200, r_create.text
    apply_data = r_create.json()["data"]
    apply_id = apply_data["id"]
    assert apply_data["apply_no"].endswith("845")
    assert apply_data["current_node"] == "DEPT_APPROVAL"
    assert apply_data["status"] == "IN_PROGRESS"

    # 2. 申请部门主管审批 -> 因车型是小车，进入 PARTY_OFFICE
    r_dept = client.post(
        f"/api/v1/erp/vehicles/applies/{apply_id}/dept-approve",
        json={
            "approved": True,
            "dept_opinion": "同意因公出差",
            "urgency_level": "常规用车（预约固定，按时发车）",
        },
        headers=admin_headers,
    )
    assert r_dept.status_code == 200
    assert r_dept.json()["data"]["current_node"] == "PARTY_OFFICE"

    # 3. 党政办-小车审批 -> 进入 LOGISTICS_DISPATCH
    r_party = client.post(
        f"/api/v1/erp/vehicles/applies/{apply_id}/party-approve",
        json={"approved": True, "party_office_opinion": "党政办核准派车"},
        headers=admin_headers,
    )
    assert r_party.status_code == 200
    assert r_party.json()["data"]["current_node"] == "LOGISTICS_DISPATCH"

    # 4. 物保部派车（单独用车，比亚迪-秦，张书涛）-> 进入 GUARD_CHECK，且抄送驾驶员+谭洪明+缪铭
    r_log = client.post(
        f"/api/v1/erp/vehicles/applies/{apply_id}/logistics-dispatch",
        json={
            "approved": True,
            "logistics_opinion": "同意派比亚迪-秦",
            "driver_name": "张书涛",
            "vehicle_name": "比亚迪-秦",
            "dispatch_mode": "单独用车",
        },
        headers=admin_headers,
    )
    assert r_log.status_code == 200
    log_data = r_log.json()["data"]
    assert log_data["current_node"] == "GUARD_CHECK"
    cc_names = [c["name"] for c in log_data["cc_records"]]
    assert cc_names == ["张书涛", "谭洪明", "缪铭"]

    # 校验车辆状态变为 RESERVED
    fleet = client.get("/api/v1/erp/vehicles/fleet", headers=admin_headers).json()["data"]
    byd = next(v for v in fleet if v["vehicle_name"] == "比亚迪-秦")
    assert byd["current_status"] == "RESERVED"

    # 5. 门卫登记出厂外出 -> 车辆状态变为 OUT，仍在 GUARD_CHECK 等待返回
    r_out = client.post(
        f"/api/v1/erp/vehicles/applies/{apply_id}/guard-check",
        json={"action": "OUT", "actual_out_time": "2026-11-18 09:05:00", "finalize": False},
        headers=admin_headers,
    )
    assert r_out.status_code == 200
    assert r_out.json()["data"]["current_node"] == "GUARD_CHECK"
    fleet = client.get("/api/v1/erp/vehicles/fleet", headers=admin_headers).json()["data"]
    byd = next(v for v in fleet if v["vehicle_name"] == "比亚迪-秦")
    assert byd["current_status"] == "OUT"

    # 6. 门卫登记返回 -> 车辆恢复 AVAILABLE，申请单 COMPLETED & EFFECTIVE
    r_ret = client.post(
        f"/api/v1/erp/vehicles/applies/{apply_id}/guard-check",
        json={"action": "RETURN", "actual_return_time": "2026-11-18 16:45:00", "finalize": True},
        headers=admin_headers,
    )
    assert r_ret.status_code == 200
    ret_data = r_ret.json()["data"]
    assert ret_data["current_node"] == "COMPLETED"
    assert ret_data["status"] == "EFFECTIVE"

    fleet = client.get("/api/v1/erp/vehicles/fleet", headers=admin_headers).json()["data"]
    byd = next(v for v in fleet if v["vehicle_name"] == "比亚迪-秦")
    assert byd["current_status"] == "AVAILABLE"


def test_truck_skip_party_office_and_merge_dispatch(test_db, admin_headers):
    """验证货车申请跳过党政办直转物保部，且合并用车免门卫核签直接办结"""
    client = TestClient(app)

    r_create = client.post(
        "/api/v1/erp/vehicles/applies",
        json={
            "passenger_count": "仅驾驶员",
            "apply_reason": "产品配送",
            "trip_type": "单程",
            "requested_car_type": "货车(5吨)",
            "planned_start_time": "2026-11-18 10:00:00",
            "destination_region": "四川省-德阳市-旌阳区",
            "detailed_address": "二重装备物流园",
            "job_no": "T26015",
        },
        headers=admin_headers,
    )
    assert r_create.status_code == 200
    apply_id = r_create.json()["data"]["id"]

    # 部门主管通过 -> 直接进入 LOGISTICS_DISPATCH（跳过 PARTY_OFFICE）
    r_dept = client.post(
        f"/api/v1/erp/vehicles/applies/{apply_id}/dept-approve",
        json={
            "approved": True,
            "dept_opinion": "同意拼车发运",
            "urgency_level": "弹性用车（可拼可改，灵活调配）",
        },
        headers=admin_headers,
    )
    assert r_dept.status_code == 200
    assert r_dept.json()["data"]["current_node"] == "LOGISTICS_DISPATCH"

    # 物保部选择“合并用车” -> 直接办结 COMPLETED
    r_log = client.post(
        f"/api/v1/erp/vehicles/applies/{apply_id}/logistics-dispatch",
        json={
            "approved": True,
            "logistics_opinion": "与德阳方向货车合并配载",
            "driver_name": "张书涛",
            "vehicle_name": "货车(5吨)",
            "dispatch_mode": "合并用车",
        },
        headers=admin_headers,
    )
    assert r_log.status_code == 200
    assert r_log.json()["data"]["current_node"] == "COMPLETED"
    assert r_log.json()["data"]["status"] == "EFFECTIVE"


def test_no_return_special_explain_vs_li_one_exempt(test_db, admin_headers):
    """验证门卫标记『当日未返回公司』时：奥迪-A6L 触发特殊情况说明；理想-ONE 免填直接办结"""
    client = TestClient(app)

    def _run_to_guard(vehicle_name: str) -> int:
        r_c = client.post(
            "/api/v1/erp/vehicles/applies",
            json={
                "passenger_count": "1人",
                "apply_reason": "维修调试",
                "trip_type": "往返",
                "requested_car_type": "小车",
                "planned_start_time": "2026-11-18 08:30:00",
                "planned_return_time": "2026-11-18 18:00:00",
                "destination_region": "四川省-绵阳市",
                "detailed_address": "绵阳客户试验站",
            },
            headers=admin_headers,
        )
        aid = r_c.json()["data"]["id"]
        client.post(
            f"/api/v1/erp/vehicles/applies/{aid}/dept-approve",
            json={"approved": True, "dept_opinion": "同意", "urgency_level": "紧急用车（及时响应，优先安排）"},
            headers=admin_headers,
        )
        client.post(
            f"/api/v1/erp/vehicles/applies/{aid}/party-approve",
            json={"approved": True, "party_office_opinion": "同意"},
            headers=admin_headers,
        )
        client.post(
            f"/api/v1/erp/vehicles/applies/{aid}/logistics-dispatch",
            json={
                "approved": True,
                "logistics_opinion": "同意派车",
                "driver_name": "陈斌",
                "vehicle_name": vehicle_name,
                "dispatch_mode": "单独用车",
            },
            headers=admin_headers,
        )
        return aid

    # Case A: 奥迪-A6L 未返回 -> 进入 SPECIAL_EXPLAIN -> 提交说明后办结
    audi_id = _run_to_guard("奥迪-A6L")
    r_g1 = client.post(
        f"/api/v1/erp/vehicles/applies/{audi_id}/guard-check",
        json={"action": "NO_RETURN", "no_return_record": "当日未返回公司", "finalize": True},
        headers=admin_headers,
    )
    assert r_g1.status_code == 200
    assert r_g1.json()["data"]["current_node"] == "SPECIAL_EXPLAIN"

    r_sp = client.post(
        f"/api/v1/erp/vehicles/applies/{audi_id}/special-explain",
        json={"special_explanation": "绵阳现场调试跨夜，次日上午返厂"},
        headers=admin_headers,
    )
    assert r_sp.status_code == 200
    assert r_sp.json()["data"]["current_node"] == "COMPLETED"
    assert r_sp.json()["data"]["status"] == "EFFECTIVE"

    # Case B: 理想-ONE 未返回 -> 免填特殊情况说明，直接办结 COMPLETED
    li_id = _run_to_guard("理想-ONE")
    r_g2 = client.post(
        f"/api/v1/erp/vehicles/applies/{li_id}/guard-check",
        json={"action": "NO_RETURN", "no_return_record": "当日未返回公司", "finalize": True},
        headers=admin_headers,
    )
    assert r_g2.status_code == 200
    assert r_g2.json()["data"]["current_node"] == "COMPLETED"
    assert r_g2.json()["data"]["status"] == "EFFECTIVE"


def test_tritium_import_and_csv_export(test_db, admin_headers):
    """验证氚云历史记录 CSV 文件导入、去重跳过与台账 CSV 导出"""
    client = TestClient(app)

    csv_content = (
        "申请单号,用车人,用车部门,用车人数,随车人员,用车事由,行程类型,拟申请车型,"
        "计划用车时间,计划返回时间,目的地,详细地址,驾驶员,车辆,车辆调配,单据状态\n"
        "CG202611801,王五,技术中心,2人,赵六,会议学习,往返,小车,"
        "2026-11-10 09:00,2026-11-10 17:00,四川省-成都市,高新区软件园,陈斌,奥迪-A6L,单独用车,已生效\n"
        "CG202611844,郑艳丽,采购与物控部,1人,,采购外协,往返,微货,"
        "2026-11-17 13:30,2026-11-17 15:30,四川省-成都市-简阳市,贾家工业园,张书涛,微货,单独用车,已生效\n"
    ).encode("utf-8-sig")

    r_imp = client.post(
        "/api/v1/erp/vehicles/applies/import-file?skip_duplicates=true",
        files={"file": ("tritium_history.csv", csv_content, "text/csv")},
        headers=admin_headers,
    )
    assert r_imp.status_code == 200, r_imp.text
    imp_data = r_imp.json()["data"]
    assert imp_data["imported_count"] == 1
    assert imp_data["skipped_count"] == 1
    assert "CG202611801" in imp_data["imported_nos"]

    # 验证导出台账与下载模板接口
    r_exp = client.get("/api/v1/erp/vehicles/applies/export/csv", headers=admin_headers)
    assert r_exp.status_code == 200
    assert "CG202611801" in r_exp.content.decode("utf-8")

    r_tpl = client.get("/api/v1/erp/vehicles/applies/import-template/csv", headers=admin_headers)
    assert r_tpl.status_code == 200
    assert "申请单号" in r_tpl.content.decode("utf-8")
