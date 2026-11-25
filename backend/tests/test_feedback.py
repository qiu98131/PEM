import io
import uuid

from app.core.config import settings
from app.core.security import create_access_token
from app.models.message import Message, MessageUser
from app.models.organize import Organize, Role, UserRole
from app.models.user import User
from app.services.dingtalk_service import dingtalk_service

VALID_PNG_BYTES = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc```\x00\x00\x00\x04\x00\x01"
    b"\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _create_user_with_role(test_db, role_code: str, name_prefix: str, dd_userid: str | None = None):
    uid = uuid.uuid4().hex[:6]
    user = User(
        username=f"fb_{role_code.lower()}_{uid}",
        name=f"{name_prefix}_{uid}",
        department="测试部门",
        role=role_code,
        dingtalk_userid=dd_userid,
        is_active=True,
        created_by="pytest",
    )
    test_db.add(user)
    test_db.flush()

    role_obj = test_db.query(Role).filter(Role.code == role_code, Role.is_deleted == False).first()
    if role_obj:
        test_db.add(UserRole(user_id=user.id, role_id=role_obj.id))
        test_db.flush()

    headers = {"Authorization": f"Bearer {create_access_token(subject=str(user.id))}"}
    return user, headers


def test_feedback_image_upload_and_auth_preview(client, admin_headers):
    # 1. 上传合法 PNG 截图
    up_res = client.post(
        "/api/v1/feedbacks/upload-image",
        files={"file": ("clip_test.png", io.BytesIO(VALID_PNG_BYTES), "image/png")},
        headers=admin_headers,
    )
    assert up_res.status_code == 200
    up_body = up_res.json()
    assert up_body["code"] == 0, up_body
    att = up_body["data"]
    assert att["mime_type"] == "image/png"
    assert att["url"].startswith("/api/v1/feedbacks/attachments/")

    # 2. 未鉴权访问应被 401 拦截
    unauth_res = client.get(att["url"])
    assert unauth_res.status_code == 401

    # 3. 鉴权预览返回真实 PNG 内容
    auth_preview = client.get(att["url"], headers=admin_headers)
    assert auth_preview.status_code == 200
    assert auth_preview.headers["content-type"].startswith("image/png")
    assert auth_preview.content == VALID_PNG_BYTES

    # 4. 非图片扩展名 -> 11002
    bad_ext = client.post(
        "/api/v1/feedbacks/upload-image",
        files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
        headers=admin_headers,
    )
    assert bad_ext.status_code == 200
    assert bad_ext.json()["code"] == 11002

    # 5. 伪造图片扩展名/损坏内容 -> 11002
    fake_png = client.post(
        "/api/v1/feedbacks/upload-image",
        files={"file": ("fake.png", io.BytesIO(b"NOT_A_PNG_FILE"), "image/png")},
        headers=admin_headers,
    )
    assert fake_png.status_code == 200
    assert fake_png.json()["code"] == 11002

    # 6. 空文件 -> 11003
    empty_file = client.post(
        "/api/v1/feedbacks/upload-image",
        files={"file": ("empty.png", io.BytesIO(b""), "image/png")},
        headers=admin_headers,
    )
    assert empty_file.status_code == 200
    assert empty_file.json()["code"] == 11003


def test_feedback_create_notifies_all_admins_via_inbox_and_dingtalk(client, test_db, monkeypatch):
    admin_user, admin_headers = _create_user_with_role(
        test_db, "ADMIN", "系统管理员", dd_userid=f"dd_adm_{uuid.uuid4().hex[:5]}"
    )
    eng_user, eng_headers = _create_user_with_role(
        test_db, "ENGINEER", "研发提报员", dd_userid=f"dd_eng_{uuid.uuid4().hex[:5]}"
    )

    dt_calls = []

    async def _spy_work_notice(*args, **kwargs):
        dt_calls.append({"args": args, "kwargs": kwargs})
        return {"errcode": 0, "errmsg": "ok", "task_id": 888001 + len(dt_calls)}

    monkeypatch.setattr(dingtalk_service, "send_work_notice", _spy_work_notice)

    up = client.post(
        "/api/v1/feedbacks/upload-image",
        files={"file": ("bug.png", io.BytesIO(VALID_PNG_BYTES), "image/png")},
        headers=eng_headers,
    ).json()["data"]

    # 1. 提报 BLOCKER 阻断问题
    blocker_res = client.post(
        "/api/v1/feedbacks",
        json={
            "title": "确认下单点击后页面卡死",
            "description": "在非标订单页面点击确认下单返回 500",
            "category": "BUG",
            "module_code": "ERP",
            "severity": "BLOCKER",
            "page_path": "/erp/order",
            "page_title": "非标销售订单",
            "context_json": {"client_mode": "Browser", "recent_errors": [{"code": 500, "msg": "Internal Error"}]},
            "attachments": [up],
        },
        headers=eng_headers,
    )
    assert blocker_res.status_code == 200
    b_body = blocker_res.json()
    assert b_body["code"] == 0, b_body
    fb_blocker = b_body["data"]
    assert fb_blocker["feedback_no"].startswith("FB-")
    assert fb_blocker["reporter_id"] == eng_user.id
    assert fb_blocker["severity"] == "BLOCKER"

    # 2. 提报普通优化建议（按新策略同样全部发钉钉）
    sug_res = client.post(
        "/api/v1/feedbacks",
        json={
            "title": "列表导出按钮建议移到左上角",
            "description": "目前需要横向滚动才能看到导出按钮",
            "category": "UX",
            "module_code": "PLM",
            "severity": "SUGGESTION",
            "page_path": "/materials",
            "page_title": "主物料与图号字典",
        },
        headers=eng_headers,
    )
    assert sug_res.status_code == 200
    assert sug_res.json()["code"] == 0

    # 验证两条反馈均触发钉钉 action_card 推送且通知到新建管理员
    assert len(dt_calls) >= 2
    blocker_push = next((c["kwargs"] for c in dt_calls if fb_blocker["feedback_no"] in c["kwargs"].get("title", "")), None)
    assert blocker_push is not None
    assert "阻断问题" in blocker_push["title"]
    assert admin_user.dingtalk_userid in blocker_push["user_ids"]

    sug_no = sug_res.json()["data"]["feedback_no"]
    sug_push = next((c["kwargs"] for c in dt_calls if sug_no in c["kwargs"].get("title", "")), None)
    assert sug_push is not None
    assert "系统反馈" in sug_push["title"]

    # 验证站内收件箱也已落库发送给管理员
    inbox_rows = (
        test_db.query(MessageUser)
        .join(Message, MessageUser.message_id == Message.id)
        .filter(MessageUser.user_id == admin_user.id, Message.title.ilike(f"%{fb_blocker['feedback_no']}%"))
        .all()
    )
    assert len(inbox_rows) == 1

    # 验证汇总统计
    sum_res = client.get("/api/v1/feedbacks/summary", headers=eng_headers)
    assert sum_res.status_code == 200
    s_data = sum_res.json()["data"]
    assert s_data["blocker_open_count"] >= 1
    assert s_data["my_submitted_count"] >= 2


def test_feedback_public_pool_upvote_sort_and_comment_notify(client, test_db, monkeypatch):
    eng_user, eng_headers = _create_user_with_role(
        test_db, "ENGINEER", "反馈发起人", dd_userid=f"dd_eng2_{uuid.uuid4().hex[:5]}"
    )
    op_user, op_headers = _create_user_with_role(
        test_db, "OPERATOR", "车间同问同事", dd_userid=f"dd_op_{uuid.uuid4().hex[:5]}"
    )

    dt_calls = []

    async def _spy_work_notice(*args, **kwargs):
        dt_calls.append(kwargs)
        return {"errcode": 0, "errmsg": "ok", "task_id": 777001}

    monkeypatch.setattr(dingtalk_service, "send_work_notice", _spy_work_notice)

    fb1 = client.post(
        "/api/v1/feedbacks",
        json={
            "title": f"工位终端字体偏小_{uuid.uuid4().hex[:4]}",
            "description": "触摸屏看不太清工艺步骤",
            "category": "UX",
            "module_code": "MES",
            "severity": "MINOR",
        },
        headers=eng_headers,
    ).json()["data"]

    fb2 = client.post(
        "/api/v1/feedbacks",
        json={
            "title": f"扫码报工偶发两次提交_{uuid.uuid4().hex[:4]}",
            "description": "连点两次确认按钮出现重复提交提示",
            "category": "BUG",
            "module_code": "MES",
            "severity": "MAJOR",
        },
        headers=eng_headers,
    ).json()["data"]

    # 1. 非提报人 (OPERATOR) 可在公开反馈池看到全部待处理反馈
    pool_res = client.get("/api/v1/feedbacks?scope=all&module_code=MES", headers=op_headers).json()["data"]
    ids_in_pool = [row["id"] for row in pool_res["items"]]
    assert fb1["id"] in ids_in_pool and fb2["id"] in ids_in_pool

    # 2. 同事点击 +1 切换（开 -> 关 -> 开）
    up_on = client.post(f"/api/v1/feedbacks/{fb1['id']}/upvote", headers=op_headers).json()["data"]
    assert up_on["has_upvoted"] is True and up_on["upvote_count"] == 1

    up_off = client.post(f"/api/v1/feedbacks/{fb1['id']}/upvote", headers=op_headers).json()["data"]
    assert up_off["has_upvoted"] is False and up_off["upvote_count"] == 0

    up_again = client.post(f"/api/v1/feedbacks/{fb1['id']}/upvote", headers=op_headers).json()["data"]
    assert up_again["has_upvoted"] is True and up_again["upvote_count"] == 1

    # 3. 热度排序 sort_by=hot 应把 1 赞的 fb1 排在 0 赞的 fb2 前面
    hot_res = client.get("/api/v1/feedbacks?scope=all&module_code=MES&sort_by=hot", headers=op_headers).json()["data"]
    unpinned_ids = [row["id"] for row in hot_res["items"] if not row["is_pinned"]]
    assert unpinned_ids.index(fb1["id"]) < unpinned_ids.index(fb2["id"])

    # 4. scope=upvoted 仅返回当前用户点过 +1 的问题
    upvoted_list = client.get("/api/v1/feedbacks?scope=upvoted", headers=op_headers).json()["data"]["items"]
    assert [row["id"] for row in upvoted_list] == [fb1["id"]]

    # 5. 同事发表评论应反向通知原提报人
    dt_calls.clear()
    comment_res = client.post(
        f"/api/v1/feedbacks/{fb1['id']}/comments",
        json={"content": "车间 2 号工位也遇到同样现象，+1 补充说明"},
        headers=op_headers,
    )
    assert comment_res.status_code == 200
    assert comment_res.json()["code"] == 0
    assert comment_res.json()["data"]["author_role"] == "STAFF"
    assert any(eng_user.dingtalk_userid in call.get("user_ids", []) for call in dt_calls)

    # 详情评论数刷新
    detail = client.get(f"/api/v1/feedbacks/{fb1['id']}", headers=eng_headers).json()["data"]
    assert detail["comment_count"] == 1
    assert len(detail["comments"]) == 1


def test_feedback_admin_manage_confirm_close_reopen_and_delete(client, test_db):
    admin_user, admin_headers = _create_user_with_role(test_db, "ADMIN", "处置管理员")
    eng_user, eng_headers = _create_user_with_role(test_db, "ENGINEER", "提报工程师")
    op_user, op_headers = _create_user_with_role(test_db, "OPERATOR", "旁观操作工")

    fb = client.post(
        "/api/v1/feedbacks",
        json={
            "title": "图文档预览偶发白屏",
            "description": "部分老版本 PDF 预览空白",
            "category": "BUG",
            "module_code": "PLM",
            "severity": "MAJOR",
        },
        headers=eng_headers,
    ).json()["data"]
    fb_id = fb["id"]

    # 1. 非管理员不可调用管理员处置接口 -> 403
    forbidden_manage = client.put(
        f"/api/v1/feedbacks/{fb_id}/manage",
        json={"is_pinned": True},
        headers=op_headers,
    )
    assert forbidden_manage.status_code == 403

    # 2. 非提报人不可越权确认关闭 -> 11005
    forbidden_confirm = client.post(
        f"/api/v1/feedbacks/{fb_id}/confirm",
        json={"action": "CLOSE"},
        headers=op_headers,
    )
    assert forbidden_confirm.status_code == 200
    assert forbidden_confirm.json()["code"] == 11005

    # 3. 标记 REJECTED 未填原因说明 -> 11006
    reject_no_note = client.put(
        f"/api/v1/feedbacks/{fb_id}/manage",
        json={"status": "REJECTED"},
        headers=admin_headers,
    )
    assert reject_no_note.status_code == 200
    assert reject_no_note.json()["code"] == 11006

    # 4. 管理员置顶为 FAQ、指派并改为 RESOLVED
    manage_ok = client.put(
        f"/api/v1/feedbacks/{fb_id}/manage",
        json={
            "status": "RESOLVED",
            "assignee_id": admin_user.id,
            "is_pinned": True,
            "resolution_note": "已升级 PDF 预览流加载超时阈值，请验证",
        },
        headers=admin_headers,
    )
    assert manage_ok.status_code == 200
    m_data = manage_ok.json()["data"]
    assert m_data["status"] == "RESOLVED"
    assert m_data["is_pinned"] is True
    assert m_data["assignee_id"] == admin_user.id
    assert m_data["resolved_at"] is not None
    assert any(c["comment_type"] == "RESOLUTION" for c in m_data["comments"])

    # 置顶标签页可查到
    pinned_list = client.get("/api/v1/feedbacks?scope=pinned", headers=op_headers).json()["data"]["items"]
    assert any(row["id"] == fb_id for row in pinned_list)

    # 5. 提报人打回重开 REOPEN -> 回到 OPEN
    reopen_res = client.post(
        f"/api/v1/feedbacks/{fb_id}/confirm",
        json={"action": "REOPEN", "comment": "手机端仍然偶尔白屏"},
        headers=eng_headers,
    )
    assert reopen_res.status_code == 200
    assert reopen_res.json()["data"]["status"] == "OPEN"

    # 6. 管理员再次修复后，提报人确认关闭 CLOSE -> CLOSED
    client.put(
        f"/api/v1/feedbacks/{fb_id}/manage",
        json={"status": "RESOLVED", "resolution_note": "已补充移动端兜底渲染"},
        headers=admin_headers,
    )
    close_res = client.post(
        f"/api/v1/feedbacks/{fb_id}/confirm",
        json={"action": "CLOSE"},
        headers=eng_headers,
    )
    assert close_res.status_code == 200
    assert close_res.json()["data"]["status"] == "CLOSED"
    assert close_res.json()["data"]["closed_at"] is not None

    # 7. 管理员软删除 -> 再次详情返回 11001
    del_res = client.delete(f"/api/v1/feedbacks/{fb_id}", headers=admin_headers)
    assert del_res.status_code == 200
    assert del_res.json()["code"] == 0

    after_del = client.get(f"/api/v1/feedbacks/{fb_id}", headers=admin_headers)
    assert after_del.status_code == 200
    assert after_del.json()["code"] == 11001


def test_feedback_department_recording_and_strict_admin_stats(client, test_db, monkeypatch):
    # 创建多级部门节点（测试仅通过 organize_id 关联部门的员工也能自动记录部门）
    parent_rd = Organize(
        name=f"研发中心_{uuid.uuid4().hex[:4]}",
        code=f"ORG_RD_{uuid.uuid4().hex[:4]}",
        category="DEPARTMENT",
    )
    mfg_dept = Organize(
        name=f"生产制造部_{uuid.uuid4().hex[:4]}",
        code=f"ORG_MFG_{uuid.uuid4().hex[:4]}",
        category="DEPARTMENT",
    )
    test_db.add_all([parent_rd, mfg_dept])
    test_db.flush()

    mech_group = Organize(
        parent_id=parent_rd.id,
        name=f"机械设计组_{uuid.uuid4().hex[:4]}",
        code=f"ORG_MECH_{uuid.uuid4().hex[:4]}",
        category="DEPARTMENT",
    )
    test_db.add(mech_group)
    test_db.flush()

    _, admin_headers = _create_user_with_role(test_db, "ADMIN", "管理员")
    eng_user, eng_headers = _create_user_with_role(test_db, "ENGINEER", "机械设计员")
    op_user, op_headers = _create_user_with_role(test_db, "OPERATOR", "车间班长")

    # 模拟仅绑定 organize_id、未填写 User.department 文本的场景
    eng_user.organize_id = mech_group.id
    eng_user.department = None
    op_user.organize_id = mfg_dept.id
    op_user.department = None
    test_db.flush()

    # 1. 机械设计员提报 2 条（1条BUG，1条SUGGESTION），均自动写入部门ID与名称快照
    fb_bug = client.post(
        "/api/v1/feedbacks",
        json={
            "title": "BOM展开偶发漏子件",
            "description": "多级BOM导出缺少三级外购件",
            "category": "BUG",
            "module_code": "PLM",
            "severity": "BLOCKER",
        },
        headers=eng_headers,
    ).json()["data"]
    assert fb_bug["reporter_dept_id"] == mech_group.id
    assert fb_bug["reporter_dept"] == mech_group.name

    fb_sug = client.post(
        "/api/v1/feedbacks",
        json={
            "title": "希望BOM支持快捷键复制行",
            "description": "方便批量搭接相似非标部件",
            "category": "FEATURE",
            "module_code": "PLM",
            "severity": "SUGGESTION",
        },
        headers=eng_headers,
    ).json()["data"]

    # 车间同事给研发提的 Bug 点 +1
    client.post(f"/api/v1/feedbacks/{fb_bug['id']}/upvote", headers=op_headers)

    # 车间班长提 1 条但被管理员标记为 REJECTED（不采纳），用于验证总提报数 vs 有效反馈数
    fb_rej = client.post(
        "/api/v1/feedbacks",
        json={
            "title": "重复反馈：界面颜色调整",
            "description": "重复建议",
            "category": "UX",
            "module_code": "MES",
            "severity": "MINOR",
        },
        headers=op_headers,
    ).json()["data"]
    assert fb_rej["reporter_dept"] == mfg_dept.name

    client.put(
        f"/api/v1/feedbacks/{fb_rej['id']}/manage",
        json={"status": "REJECTED", "resolution_note": "已有同类优化建议跟进中"},
        headers=admin_headers,
    )

    # 2. 保密性校验：普通员工即使在 DEV_OPEN_ALL_PERMISSIONS=True 时也看不到分部门统计权限与数据
    monkeypatch.setattr(settings, "DEV_OPEN_ALL_PERMISSIONS", True)
    eng_summary = client.get("/api/v1/feedbacks/summary", headers=eng_headers).json()["data"]
    assert eng_summary["can_view_dept_stats"] is False

    admin_summary = client.get("/api/v1/feedbacks/summary", headers=admin_headers).json()["data"]
    assert admin_summary["can_view_dept_stats"] is True

    for forbidden_url in (
        "/api/v1/feedbacks/stats/departments",
        "/api/v1/feedbacks/stats/departments/export/csv",
    ):
        deny_eng = client.get(forbidden_url, headers=eng_headers)
        assert deny_eng.status_code == 403
        deny_op = client.get(forbidden_url, headers=op_headers)
        assert deny_op.status_code == 403

    # 3. 管理员查看分部门统计（含模块与年份过滤）
    stats_res = client.get("/api/v1/feedbacks/stats/departments", headers=admin_headers)
    assert stats_res.status_code == 200
    stats_data = stats_res.json()["data"]
    row_by_dept = {row["dept_name"]: row for row in stats_data["items"]}

    assert mech_group.name in row_by_dept
    mech_row = row_by_dept[mech_group.name]
    assert mech_row["parent_dept_name"] == parent_rd.name
    assert mech_row["total_count"] == 2
    assert mech_row["valid_count"] == 2
    assert mech_row["bug_count"] == 1
    assert mech_row["blocker_count"] == 1
    assert mech_row["suggestion_count"] == 1
    assert mech_row["total_upvotes"] == 1
    assert mech_row["active_reporters_count"] == 1

    assert mfg_dept.name in row_by_dept
    mfg_row = row_by_dept[mfg_dept.name]
    assert mfg_row["total_count"] == 1
    assert mfg_row["valid_count"] == 0
    assert mfg_row["rejected_count"] == 1
    assert mech_row["rank"] < mfg_row["rank"]

    # 按 PLM 模块过滤统计：应仅剩机械设计组 2 条
    plm_stats = client.get("/api/v1/feedbacks/stats/departments?module_code=PLM", headers=admin_headers).json()["data"]
    plm_row_map = {row["dept_name"]: row for row in plm_stats["items"]}
    assert plm_row_map[mech_group.name]["total_count"] == 2
    assert mfg_dept.name not in plm_row_map

    # 列表按部门过滤
    by_dept_list = client.get(
        f"/api/v1/feedbacks?reporter_dept={mech_group.name}", headers=admin_headers
    ).json()["data"]["items"]
    assert {row["id"] for row in by_dept_list} == {fb_bug["id"], fb_sug["id"]}

    # 4. 管理员导出分部门统计 CSV（UTF-8 BOM）
    csv_res = client.get("/api/v1/feedbacks/stats/departments/export/csv", headers=admin_headers)
    assert csv_res.status_code == 200
    assert csv_res.content.startswith(b"\xef\xbb\xbf")
    csv_text = csv_res.content.decode("utf-8-sig")
    assert "所属部门" in csv_text
    assert mech_group.name in csv_text
    assert mfg_dept.name in csv_text
