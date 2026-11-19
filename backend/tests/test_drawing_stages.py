import uuid


def test_drawing_stages_creation_and_query(client, admin_headers):
    """测试定型、临时、试制三种图纸阶段创建与多维过滤"""
    suffix = uuid.uuid4().hex[:6].upper()

    # 1. 创建定型图纸 (STANDARD)
    std_code = f"DWG-STD-{suffix}"
    res_std = client.post("/api/v1/documents", json={
        "doc_code": std_code,
        "doc_name": "标准高压法兰接头",
        "doc_type": "2D_CAD",
        "drawing_stage": "STANDARD",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_std.status_code == 200
    std_data = res_std.json()["data"]
    assert std_data["drawing_stage"] == "STANDARD"

    # 2. 创建临时非标图纸 (TEMPORARY)，带项目号与客户名
    temp_code = f"DWG-TMP-{suffix}"
    res_tmp = client.post("/api/v1/documents", json={
        "doc_code": temp_code,
        "doc_name": "某军工研究所特型气密封堵盖",
        "doc_type": "2D_CAD",
        "drawing_stage": "TEMPORARY",
        "temp_status": "ACTIVE",
        "project_no": f"PRJ-2026-{suffix}",
        "customer_name": "航天某动力所",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_tmp.status_code == 200
    tmp_data = res_tmp.json()["data"]
    assert tmp_data["drawing_stage"] == "TEMPORARY"
    assert tmp_data["temp_status"] == "ACTIVE"
    assert tmp_data["project_no"] == f"PRJ-2026-{suffix}"
    assert tmp_data["customer_name"] == "航天某动力所"

    # 3. 创建试制图纸 (PROTOTYPE)
    proto_code = f"DWG-PROTO-{suffix}"
    res_proto = client.post("/api/v1/documents", json={
        "doc_code": proto_code,
        "doc_name": "超高压140MPa单向止回阀小试样机",
        "doc_type": "2D_CAD",
        "drawing_stage": "PROTOTYPE",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_proto.status_code == 200
    proto_data = res_proto.json()["data"]
    assert proto_data["drawing_stage"] == "PROTOTYPE"

    # 4. 按阶段过滤查询
    list_std = client.get(f"/api/v1/documents?drawing_stage=STANDARD&keyword={suffix}", headers=admin_headers).json()["data"]
    assert list_std["total"] >= 1
    assert all(item["drawing_stage"] == "STANDARD" for item in list_std["items"])

    list_tmp = client.get(f"/api/v1/documents?drawing_stage=TEMPORARY&keyword={suffix}", headers=admin_headers).json()["data"]
    assert list_tmp["total"] >= 1
    assert all(item["drawing_stage"] == "TEMPORARY" for item in list_tmp["items"])

    list_proto = client.get(f"/api/v1/documents?drawing_stage=PROTOTYPE&keyword={suffix}", headers=admin_headers).json()["data"]
    assert list_proto["total"] >= 1
    assert all(item["drawing_stage"] == "PROTOTYPE" for item in list_proto["items"])


def test_temporary_drawing_shelve_reactivate_and_clone(client, admin_headers):
    """测试临时非标图纸生命周期闭环：交付封存休眠 -> 再次来单唤醒再启用 -> 派生新项目临时图"""
    suffix = uuid.uuid4().hex[:6].upper()
    temp_code = f"DWG-NB-{suffix}"

    res = client.post("/api/v1/documents", json={
        "doc_code": temp_code,
        "doc_name": "定制非标超高压球阀",
        "drawing_stage": "TEMPORARY",
        "temp_status": "ACTIVE",
        "project_no": f"PRJ-A-{suffix}",
        "customer_name": "北方重工",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    doc_id = res.json()["data"]["id"]

    # 1. 项目结项，执行封存休眠 (SHELVE)
    res_shelve = client.post(f"/api/v1/documents/{doc_id}/shelve", json={
        "reason": "PRJ-A 订单已验收交付，临时图纸封存休眠备用"
    }, headers=admin_headers)
    assert res_shelve.status_code == 200
    shelved_doc = res_shelve.json()["data"]
    assert shelved_doc["temp_status"] == "SHELVED"
    assert "封存休眠" in shelved_doc["notes"]

    # 重复封存应被拒绝
    res_dup_shelve = client.post(f"/api/v1/documents/{doc_id}/shelve", json={}, headers=admin_headers)
    assert res_dup_shelve.json()["code"] == 20021

    # 2. 再次来相同非标订单，执行【唤醒再启用】 (REACTIVATE)
    res_reactivate = client.post(f"/api/v1/documents/{doc_id}/reactivate", json={
        "project_no": f"PRJ-B-{suffix}",
        "customer_name": "中石化管道分公司",
        "notes": "中石化复购相同规格非标阀门，重新启用"
    }, headers=admin_headers)
    assert res_reactivate.status_code == 200
    active_doc = res_reactivate.json()["data"]
    assert active_doc["temp_status"] == "ACTIVE"
    assert active_doc["project_no"] == f"PRJ-B-{suffix}"
    assert active_doc["customer_name"] == "中石化管道分公司"

    # 3. 以已有临时图为基线，【以图改图派生新项目临时图】 (CLONE)
    new_clone_code = f"DWG-NB-CLONE-{suffix}"
    res_clone = client.post(f"/api/v1/documents/{doc_id}/clone-project", json={
        "new_doc_code": new_clone_code,
        "new_doc_name": "改进型非标超高压球阀",
        "target_project_no": f"PRJ-C-{suffix}",
        "target_customer_name": "中广核工程",
        "notes": "基于B项目图纸派生C项目耐腐蚀非标图"
    }, headers=admin_headers)
    assert res_clone.status_code == 200
    cloned_doc = res_clone.json()["data"]
    assert cloned_doc["doc_code"] == new_clone_code
    assert cloned_doc["drawing_stage"] == "TEMPORARY"
    assert cloned_doc["temp_status"] == "ACTIVE"
    assert cloned_doc["project_no"] == f"PRJ-C-{suffix}"
    assert cloned_doc["customer_name"] == "中广核工程"
    assert cloned_doc["revision"] == "A"
    assert cloned_doc["lifecycle_state"] == "DRAFT"


def test_prototype_promote_and_auto_link_material(client, admin_headers):
    """测试试制图纸验证合格【申请转定型】以及图物同码自动关联"""
    suffix = uuid.uuid4().hex[:6].upper()
    proto_code = f"DWG-PROT-{suffix}"
    mat_code = f"MAT-STD-{suffix}"

    # 1. 预先创建一个对应物料
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "试制转定型高压截止阀体",
        "category": "LJ",
        "unit": "件",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_mat.status_code == 200
    mat_id = res_mat.json()["data"]["id"]

    # 2. 创建试制图纸
    res_proto = client.post("/api/v1/documents", json={
        "doc_code": proto_code,
        "doc_name": "高压截止阀体试制图",
        "drawing_stage": "PROTOTYPE",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    proto_doc_id = res_proto.json()["data"]["id"]

    # 3. 试制完成，水压试验通过，申请转为定型图，并将编码对齐为 mat_code (图物同码)
    res_promote = client.post(f"/api/v1/documents/{proto_doc_id}/promote", json={
        "new_doc_code": mat_code,
        "notes": "100MPa水压保压30分钟试验验收合格，正式转定型量产",
        "auto_link_material": True
    }, headers=admin_headers)
    assert res_promote.status_code == 200
    promoted_doc = res_promote.json()["data"]
    assert promoted_doc["doc_code"] == mat_code
    assert promoted_doc["drawing_stage"] == "STANDARD"
    assert promoted_doc["temp_status"] is None
    assert "试制合格转定型" in promoted_doc["notes"]

    # 4. 验证物料主档已自动关联该定型图文档！
    mat_detail = client.get(f"/api/v1/materials/{mat_id}", headers=admin_headers).json()["data"]
    assert mat_detail["document_id"] == proto_doc_id
    assert mat_detail["drawing_no"] == mat_code


def test_custom_task_no_and_material_cost_archiving_flow(client, admin_headers):
    """
    测试 V1.3 非标作业号编码规范 ((T|P)YYNNN) 与进主物料成本建档闭环：
    1. 自动生成整机非标作业号 (TYYNNN) 与配件非标作业号 (PYYNNN)
    2. 临时图纸一键进主物料库：零件 ({作业号}-{图号})、毛坯 ({作业号}-{图号}M)、成台 ({作业号}-{图号}-02)
    3. 会签审批流送审 -> 节点流转通过 -> 受控分发发布闭环
    """
    suffix = uuid.uuid4().hex[:4].upper()

    # 1. 验证非标作业号自动发号器
    res_t = client.get("/api/v1/documents/next-task-no?is_part=false", headers=admin_headers)
    assert res_t.status_code == 200
    t_no = res_t.json()["data"]["task_no"]
    assert t_no.startswith("T") and not t_no.startswith("TP") and len(t_no) == 6

    res_p = client.get("/api/v1/documents/next-task-no?is_part=true", headers=admin_headers)
    assert res_p.status_code == 200
    p_no = res_p.json()["data"]["task_no"]
    assert p_no.startswith("P") and len(p_no) == 6

    # 2. 创建非标临时图纸并测试三类成本核算建档
    num_tag = str(uuid.uuid4().int)[:3]
    part_doc_code = f"JT75.{num_tag}-1"
    assy_doc_code = f"3DY{num_tag}-60"
    res_doc = client.post("/api/v1/documents", json={
        "doc_code": part_doc_code,
        "doc_name": "非标超高压泵头阀体",
        "drawing_stage": "TEMPORARY",
        "temp_status": "ACTIVE",
        "project_no": "T26888",
        "customer_name": "中海油服",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assert res_doc.status_code == 200
    doc_data = res_doc.json()["data"]
    doc_id = doc_data["id"]
    rev_id = doc_data["current_revision_id"]

    # 2.1 生成非标零件编码: T26888-JT75.XXX-1
    res_mat_part = client.post(f"/api/v1/documents/{doc_id}/create-material", json={
        "is_product": False,
        "is_blank": False
    }, headers=admin_headers)
    assert res_mat_part.status_code == 200
    assert res_mat_part.json()["data"]["material_code"] == f"T26888-{part_doc_code}"

    # 2.2 生成非标毛坯编码: T26888-JT75.XXX-1M
    res_mat_blank = client.post(f"/api/v1/documents/{doc_id}/create-material", json={
        "is_product": False,
        "is_blank": True
    }, headers=admin_headers)
    assert res_mat_blank.status_code == 200
    assert res_mat_blank.json()["data"]["material_code"] == f"T26888-{part_doc_code}M"

    # 2.3 创建成台总装图纸并生成非标成台第2台编码: T26888-3DYXXX-60-02
    res_assy_doc = client.post("/api/v1/documents", json={
        "doc_code": assy_doc_code,
        "doc_name": "非标超高压成台泵组",
        "drawing_stage": "TEMPORARY",
        "temp_status": "ACTIVE",
        "project_no": "T26888",
        "customer_name": "中海油服",
        "revision": "A",
        "lifecycle_state": "DRAFT"
    }, headers=admin_headers)
    assy_doc_id = res_assy_doc.json()["data"]["id"]
    res_mat_unit = client.post(f"/api/v1/documents/{assy_doc_id}/create-material", json={
        "is_product": True,
        "is_blank": False,
        "unit_no": "2"
    }, headers=admin_headers)
    assert res_mat_unit.status_code == 200
    assert res_mat_unit.json()["data"]["material_code"] == f"T26888-{assy_doc_code}-02"

    # 3. 发起会签审批: 未上传物理图纸文件前送审应被 20012 规则拦截
    res_submit_no_file = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_id}/submit-approval", json={
        "notes": "未挂载图纸直接送审"
    }, headers=admin_headers)
    assert res_submit_no_file.json()["code"] == 20012

    # 补齐物理图纸路径后再次发起会签审批 -> 节点流转通过 -> 受控分发至车间
    client.put(f"/api/v1/documents/{doc_id}", json={
        "file_name": f"{part_doc_code}.dwg",
        "file_path": f"/uploads/documents/{part_doc_code}.dwg",
        "preview_url": f"/uploads/documents/{part_doc_code}.pdf"
    }, headers=admin_headers)

    res_submit = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_id}/submit-approval", json={
        "notes": "非标阀体设计完成，提请工艺与标准化会签"
    }, headers=admin_headers)
    assert res_submit.status_code == 200
    assert res_submit.json()["code"] == 0

    # 推进两级审批节点 (会签审核 -> 主管批准自动锁定 RELEASED 并进入受控发放节点)
    res_app1 = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_id}/approve-flow?action=PASS&comment=工艺审查合格", headers=admin_headers)
    assert res_app1.status_code == 200
    res_app2 = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_id}/approve-flow?action=PASS&comment=批准定稿待发", headers=admin_headers)
    assert res_app2.status_code == 200
    assert res_app2.json()["data"]["lifecycle_state"] == "RELEASED"

    # 受控分发至机加车间与质保部，记录受控印章与分发部门
    res_dist = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_id}/distribute", json={
        "distribute_depts": ["机加车间", "质保部"],
        "notes": "随 T26888 作业受控下发"
    }, headers=admin_headers)
    assert res_dist.status_code == 200
    assert res_dist.json()["data"]["lifecycle_state"] == "RELEASED"
    assert res_dist.json()["data"]["distribute_depts"] == ["机加车间", "质保部"]
