import time


def test_form_design_crud_and_presets(client, admin_headers):
    """测试表单设计器预置模板、CRUD、发布/下线、复制及数据收集端点"""
    # 1. 获取预置制造模板
    res_presets = client.get("/api/v1/forms/templates/presets", headers=admin_headers)
    assert res_presets.status_code == 200
    presets_json = res_presets.json()
    assert presets_json["code"] == 0
    assert len(presets_json["data"]) >= 3
    preset_codes = [p["form_code"] for p in presets_json["data"]]
    assert "FORM_PLM_RD_APPLY" in preset_codes
    assert "FORM_PLM_ECN_NOTICE" in preset_codes
    assert "FORM_MES_PRESSURE_QC" in preset_codes

    # 2. 查询表单列表
    res_list = client.get("/api/v1/forms", headers=admin_headers)
    assert res_list.status_code == 200
    list_json = res_list.json()
    assert list_json["code"] == 0
    assert "items" in list_json["data"]
    assert "total" in list_json["data"]

    # 3. 创建自定义表单设计
    test_code = f"FORM_TEST_VALVE_{int(time.time() * 1000)}"
    create_payload = {
        "form_code": test_code,
        "form_name": "超高压阀体水压检测单",
        "category": "MES",
        "description": "车间机加完成后的阀体首检打压表单",
        "version": "V1.0",
        "status": "DRAFT",
        "icon": "Document",
        "form_schema": {
            "formConfig": {
                "labelPosition": "right",
                "labelWidth": 120,
                "size": "default"
            },
            "fields": [
                {
                    "id": "f_valve_no",
                    "type": "input",
                    "label": "阀体编号",
                    "field": "valveNo",
                    "required": True,
                    "span": 12
                },
                {
                    "id": "f_test_bar",
                    "type": "number",
                    "label": "试压压力(MPa)",
                    "field": "testBar",
                    "defaultValue": 100,
                    "required": True,
                    "span": 12
                }
            ]
        }
    }
    res_create = client.post("/api/v1/forms", json=create_payload, headers=admin_headers)
    assert res_create.status_code == 200
    created_form = res_create.json()["data"]
    form_id = created_form["id"]
    assert created_form["form_code"] == test_code
    assert created_form["status"] == "DRAFT"

    # 4. 根据 ID 和 编码获取表单详情
    res_detail = client.get(f"/api/v1/forms/{form_id}", headers=admin_headers)
    assert res_detail.status_code == 200
    assert res_detail.json()["data"]["id"] == form_id

    res_code = client.get(f"/api/v1/forms/code/{test_code}", headers=admin_headers)
    assert res_code.status_code == 200
    assert res_code.json()["data"]["form_code"] == test_code

    # 5. 更新表单配置
    update_payload = {
        "form_name": "超高压不锈钢阀体水压首检单 (已修订)",
        "description": "增加了保压时间与操作技师"
    }
    res_update = client.put(f"/api/v1/forms/{form_id}", json=update_payload, headers=admin_headers)
    assert res_update.status_code == 200
    assert res_update.json()["data"]["form_name"] == "超高压不锈钢阀体水压首检单 (已修订)"

    # 6. 发布与下线表单
    res_pub = client.post(f"/api/v1/forms/{form_id}/publish?publish=true", headers=admin_headers)
    assert res_pub.status_code == 200
    assert res_pub.json()["data"]["status"] == "PUBLISHED"

    # 7. 复制表单副本
    res_copy = client.post(f"/api/v1/forms/{form_id}/copy", headers=admin_headers)
    assert res_copy.status_code == 200
    copied_form = res_copy.json()["data"]
    assert "COPY" in copied_form["form_code"]
    assert copied_form["status"] == "DRAFT"

    # 8. 提交动态表单实体数据
    data_payload = {
        "form_data": {
            "valveNo": "VB-316L-2026-001",
            "testBar": 105.5,
            "tester": "李师傅",
            "result": "PASS"
        },
        "submitter_name": "李师傅",
        "submitter_dept": "智能制造车间"
    }
    res_submit = client.post(f"/api/v1/forms/{form_id}/data", json=data_payload, headers=admin_headers)
    assert res_submit.status_code == 200
    submitted_record = res_submit.json()["data"]
    assert submitted_record["form_id"] == str(form_id)
    assert submitted_record["form_data"]["valveNo"] == "VB-316L-2026-001"

    # 9. 查看该表单已收集的历史数据列表
    res_data_list = client.get(f"/api/v1/forms/{form_id}/data", headers=admin_headers)
    assert res_data_list.status_code == 200
    assert res_data_list.json()["data"]["total"] >= 1

    # 10. 删除表单（软删除）
    res_del = client.delete(f"/api/v1/forms/{form_id}", headers=admin_headers)
    assert res_del.status_code == 200

    # 验证删除后再获取抛出业务异常 10030
    res_get_deleted = client.get(f"/api/v1/forms/{form_id}", headers=admin_headers)
    assert res_get_deleted.status_code == 200
    assert res_get_deleted.json()["code"] == 10030


def test_form_design_unauthorized_access(client):
    """测试匿名访问表单设计器被 401 拦截"""
    res = client.get("/api/v1/forms")
    assert res.status_code == 401
