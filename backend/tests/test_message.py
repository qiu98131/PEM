def test_message_center_full_workflow(client, admin_headers):
    """测试消息通知中心完整发布、分发、已读、统计与撤回工作流"""
    # 1. 管理员发布一条全员消息
    msg_payload = {
        "title": "【系统上线通知】PLM+ERP+MES 制造管理系统一期发布",
        "content": "各位同仁，系统已正式完成一期底座建设，包含组织架构、权限体系、数据中心与代码生成器。",
        "type": "SYSTEM",
        "priority": "HIGH",
        "send_type": "ALL",
        "target_ids": [],
        "is_dingtalk_push": False,
        "link_url": "/dashboard"
    }
    res_pub = client.post("/api/v1/messages/publish", json=msg_payload, headers=admin_headers)
    assert res_pub.status_code == 200
    pub_data = res_pub.json()["data"]
    assert pub_data["id"] is not None
    assert pub_data["title"] == msg_payload["title"]
    message_id = pub_data["id"]

    # 2. 查询当前用户未读消息数量
    res_unread = client.get("/api/v1/messages/my/unread-count", headers=admin_headers)
    assert res_unread.status_code == 200
    unread_data = res_unread.json()["data"]
    assert "unread_count" in unread_data
    assert unread_data["unread_count"] >= 1

    # 3. 分页查询个人收件箱
    res_inbox = client.get("/api/v1/messages/my?page=1&size=20", headers=admin_headers)
    assert res_inbox.status_code == 200
    inbox_data = res_inbox.json()["data"]
    assert isinstance(inbox_data["items"], list)
    assert inbox_data["total"] >= 1
    user_msg = inbox_data["items"][0]
    user_msg_id = user_msg["user_message_id"]

    # 4. 标记单条为已读
    res_read = client.put(f"/api/v1/messages/my/{user_msg_id}/read", headers=admin_headers)
    assert res_read.status_code == 200
    assert res_read.json()["code"] == 0

    # 5. 一键全部标为已读
    res_read_all = client.put("/api/v1/messages/my/read-all", headers=admin_headers)
    assert res_read_all.status_code == 200
    assert res_read_all.json()["code"] == 0

    # 6. 管理员查看发布历史
    res_admin_page = client.get("/api/v1/messages/admin/page?page=1&size=20", headers=admin_headers)
    assert res_admin_page.status_code == 200
    admin_page_data = res_admin_page.json()["data"]
    assert admin_page_data["total"] >= 1
    assert any(m["id"] == message_id for m in admin_page_data["items"])

    # 7. 个人收件箱删除消息
    res_del_my = client.delete(f"/api/v1/messages/my/{user_msg_id}", headers=admin_headers)
    assert res_del_my.status_code == 200

    # 8. 管理员撤回消息
    res_del_admin = client.delete(f"/api/v1/messages/admin/{message_id}", headers=admin_headers)
    assert res_del_admin.status_code == 200


def test_message_unauthorized_access(client):
    """测试匿名访问个人收件箱被 401 拦截"""
    res = client.get("/api/v1/messages/my")
    assert res.status_code == 401
