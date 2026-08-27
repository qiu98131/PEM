import uuid


def test_pressure_test_and_certificate(client, admin_headers):
    # 1. 列表查询
    res_list = client.get("/api/v1/pressure-tests?page=1&size=5", headers=admin_headers)
    assert res_list.status_code == 200
    assert res_list.json()["code"] == 0

    # 2. 录入打压记录
    test_sn = f"SN-{uuid.uuid4().hex[:6].upper()}"
    res_record = client.post("/api/v1/pressure-tests", json={
        "sn_code": test_sn,
        "test_type": "水压耐压/爆破试验",
        "target_pressure_mpa": 70.0,
        "hold_time_seconds": 300,
        "allow_drop_mpa": 0.5,
        "actual_max_pressure": 70.2,
        "actual_drop_mpa": 0.1,
        "operator_name": "邱富彬",
        "curve_data": [{"time": 0, "pressure": 0}, {"time": 60, "pressure": 70.2}]
    }, headers=admin_headers)
    assert res_record.status_code == 200
    test_id = res_record.json()["data"]["id"]
    assert res_record.json()["data"]["result"] == "PASS"

    # 3. 获取出厂检验合格证数据
    res_cert = client.get(f"/api/v1/pressure-tests/{test_id}/certificate", headers=admin_headers)
    assert res_cert.status_code == 200
    cert = res_cert.json()["data"]
    assert cert["sn_code"] == test_sn
    assert cert["result"] == "PASS"
    assert "CALIB-" in cert["cert_no"]
