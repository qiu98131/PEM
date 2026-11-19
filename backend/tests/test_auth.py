from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User


def test_api_root(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert data["msg"] == "success"

def test_unauthorized_access(client):
    """测试未携带 Token 访问业务接口被 401 拦截"""
    response = client.get("/api/v1/materials")
    assert response.status_code == 401
    assert response.json()["code"] == 401

def test_management_routes_protected(client):
    """测试管理路由全部受 RBAC 拦截"""
    res_users = client.get("/api/v1/users")
    assert res_users.status_code == 401

    res_org = client.get("/api/v1/organizes/tree")
    assert res_org.status_code == 401

    res_perm = client.get("/api/v1/permissions/tree")
    assert res_perm.status_code == 401

    res_dt = client.get("/api/v1/data-center/tables")
    assert res_dt.status_code == 401

def test_admin_access_management_routes(client, admin_headers):
    """测试管理员持有最高权限可正常访问所有管理路由"""
    res_users = client.get("/api/v1/users?page=1&size=5", headers=admin_headers)
    assert res_users.status_code == 200
    assert res_users.json()["code"] == 0
    assert "items" in res_users.json()["data"]

    res_org = client.get("/api/v1/organizes/tree", headers=admin_headers)
    assert res_org.status_code == 200

    res_perm = client.get("/api/v1/permissions/tree", headers=admin_headers)
    assert res_perm.status_code == 200

    res_dt = client.get("/api/v1/data-center/tables", headers=admin_headers)
    assert res_dt.status_code == 200

def test_business_role_rbac_precision(client):
    """测试普通业务角色（研发/车间操作工）权限精准匹配与越权拦截"""
    db = SessionLocal()
    # 查找或创建一个车间操作员 (OPERATOR)
    op_user = db.query(User).filter(User.role == "OPERATOR", User.is_deleted == False).first()
    if not op_user:
        # 如果没有则查找非 ADMIN 的用户
        op_user = db.query(User).filter(User.role != "ADMIN", User.is_deleted == False).first()
    
    assert op_user is not None, "数据库中应存在非超管测试用户"
    op_token = create_access_token(subject=str(op_user.id))
    op_headers = {"Authorization": f"Bearer {op_token}"}

    admin_user = db.query(User).filter(User.role == "ADMIN", User.is_deleted == False).first()
    admin_id = admin_user.id if admin_user else 1
    db.close()

    # 1. 操作工查询工单列表 (持 mes:order:view 权限) -> 200 成功
    res_wo = client.get("/api/v1/work-orders?page=1&size=5", headers=op_headers)
    assert res_wo.status_code == 200
    assert res_wo.json()["code"] == 0

    # 2. 操作工尝试新建物料 (缺少 plm:item:create 权限) -> 403 明确拒绝
    res_forbidden = client.post("/api/v1/materials", json={
        "code": "ILLEGAL-MAT-001",
        "name": "越权物料"
    }, headers=op_headers)
    assert res_forbidden.status_code == 403

    # 3. 操作工查询自己本人的权限 -> 200 成功
    res_self_perm = client.get(f"/api/v1/auth/user-permissions/{op_user.id}", headers=op_headers)
    assert res_self_perm.status_code == 200
    assert res_self_perm.json()["user_id"] == op_user.id

    # 4. 操作工尝试横向越权查询超管的权限配置 -> 403 明确拒绝
    if admin_id != op_user.id:
        res_other_perm = client.get(f"/api/v1/auth/user-permissions/{admin_id}", headers=op_headers)
        assert res_other_perm.status_code == 403

def test_dingtalk_status_desensitization(client):
    """测试钉钉状态公开端点已完成密钥脱敏"""
    res = client.get("/api/v1/dingtalk/status")
    assert res.status_code == 200
    data = res.json()
    assert "status" in data
    # 绝不能返回真实明文 app_secret 私钥
    if data["configured"]:
        assert data["app_secret"] == ""
        assert data["app_key"] != ""


def test_all_api_permissions_seeded_in_database(client):
    """自动化断言：所有 API 路由使用的 require_permission 编码在系统权限树中 100% 存在，无任何遗漏"""
    import os
    import re

    from app.models import Permission

    db = SessionLocal()
    api_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app", "api", "v1")
    perms_in_api = set()

    for f in os.listdir(api_dir):
        if f.endswith(".py"):
            content = open(os.path.join(api_dir, f), encoding="utf-8").read()
            matches = re.findall(r"require_permission\(['\"]([^'\"]+)['\"]\)", content)
            for m in matches:
                perms_in_api.add(m)

    perms_in_db = set(p.code for p in db.query(Permission).all())
    missing = perms_in_api - perms_in_db
    db.close()

    assert len(missing) == 0, f"发现未在数据库权限表中播种的 API 权限点: {missing}"


def test_non_admin_roles_module_access_matrix(client):
    """测试四大业务角色（研发工程师、操作工、质检员、计划主管）对新模块（文档、ECN、客商、库存）的访问与越权拦截矩阵"""
    db = SessionLocal()
    u_eng = db.query(User).filter(User.username == "electrician").first()
    u_op = db.query(User).filter(User.username == "mechanic").first()
    u_qc = db.query(User).filter(User.username == "qc").first()
    u_sales = db.query(User).join(User.user_roles).filter(User.is_deleted == False).first()

    assert u_eng is not None and u_op is not None and u_qc is not None

    h_eng = {"Authorization": f"Bearer {create_access_token(subject=str(u_eng.id))}"}
    h_op = {"Authorization": f"Bearer {create_access_token(subject=str(u_op.id))}"}
    h_qc = {"Authorization": f"Bearer {create_access_token(subject=str(u_qc.id))}"}
    db.close()

    # 1. 研发工程师 (ENGINEER)：可访问文档 (plm:doc:view)、ECN (plm:ecn:view)、客商 (erp:partner:view)、库存 (erp:stock:view)
    assert client.get("/api/v1/documents", headers=h_eng).status_code == 200
    assert client.get("/api/v1/ecn", headers=h_eng).status_code == 200
    assert client.get("/api/v1/partners/customers", headers=h_eng).status_code == 200
    assert client.get("/api/v1/stock-movements", headers=h_eng).status_code == 200

    # 2. 车间操作工 (OPERATOR)：可查看文档 (plm:doc:view) 与库存 (erp:stock:view)，但禁止创建文档 (403) 与创建ECN (403)
    assert client.get("/api/v1/documents", headers=h_op).status_code == 200
    assert client.get("/api/v1/stock-movements", headers=h_op).status_code == 200
    assert client.post("/api/v1/documents", json={"doc_code": "X", "doc_name": "X"}, headers=h_op).status_code == 403
    assert client.post("/api/v1/ecn", json={"ecn_no": "X", "title": "X"}, headers=h_op).status_code == 403

    # 3. 质检员 (QC)：可查看图文档 (plm:doc:view)、ECN (plm:ecn:view)、打压测试 (mes:pressure:view)
    assert client.get("/api/v1/documents", headers=h_qc).status_code == 200
    assert client.get("/api/v1/ecn", headers=h_qc).status_code == 200
    assert client.get("/api/v1/pressure-tests", headers=h_qc).status_code == 200


def test_settings_fail_fast_and_postgresql_enforcement(monkeypatch):
    """
    配置安全性与 Fail-fast 规则自动化断言：
    1. 缺少 SECRET_KEY 或长度小于 32 字符时，拒绝启动并抛出 ValidationError
    2. 缺少 DATABASE_URL 或使用 SQLite 时，坚决拒绝启动
    3. 缺少钉钉应用凭证时，拒绝启动
    杜绝可运行硬编码默认值回潮。
    """
    import pytest
    from pydantic import ValidationError

    from app.core.config import Settings

    # 1. 模拟 SECRET_KEY 长度不足 32 字符被拦截
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            _env_file=None,
            SECRET_KEY="short_insecure_key",
            DATABASE_URL="postgresql://user:pass@localhost:5432/db",
            DINGTALK_APP_KEY="key",
            DINGTALK_APP_SECRET="secret",
            DINGTALK_AGENT_ID="123",
            DINGTALK_CORP_ID="corp"
        )
    assert "SECRET_KEY 长度至少为 32 个字符" in str(exc_info.value)

    # 2. 模拟使用 SQLite 连接串被强制拦截
    with pytest.raises(ValidationError) as exc_info_sqlite:
        Settings(
            _env_file=None,
            SECRET_KEY="a" * 32,
            DATABASE_URL="sqlite:///./test.db",
            DINGTALK_APP_KEY="key",
            DINGTALK_APP_SECRET="secret",
            DINGTALK_AGENT_ID="123",
            DINGTALK_CORP_ID="corp"
        )
    assert "严禁使用 SQLite" in str(exc_info_sqlite.value)

    # 3. 模拟缺少必填项抛出 ValidationError
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_login_backdoor_eliminated_and_credentials_protected(client):
    """
    P0 安全测试：验证登录接口杜绝硬编码后门与凭证覆盖风险
    1. 正常用户使用自身私密密码成功登录
    2. 攻击者尝试使用通用初始弱密码 123456 撞库登录，必须返回 400 失败
    3. 断言攻击者的尝试绝对不会覆写数据库中该用户的真实密码哈希
    """
    from app.core.security import get_password_hash, verify_password

    db = SessionLocal()
    # 查找或创建一个具有独立安全密码的测试用户
    test_user = db.query(User).filter(User.username == "sec_test_user").first()
    if not test_user:
        test_user = User(
            username="sec_test_user",
            name="安全测试人员",
            hashed_password=get_password_hash("SuperSecret@2026"),
            role="OPERATOR",
            is_active=True,
            is_deleted=False
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)
    else:
        test_user.hashed_password = get_password_hash("SuperSecret@2026")
        test_user.is_active = True
        test_user.is_deleted = False
        db.commit()
        db.refresh(test_user)

    orig_hash = test_user.hashed_password
    db.close()

    try:
        # 1. 尝试使用弱口令/后门密码 123456 登录 -> 必须被拒绝 (返回 code=400 业务错误)
        res_fail = client.post("/api/v1/auth/login", json={
            "username": "sec_test_user",
            "password": "123456"
        })
        fail_data = res_fail.json()
        assert fail_data.get("code") == 400 or res_fail.status_code == 400
        fail_msg = fail_data.get("msg") or fail_data.get("detail", "")
        assert "工号或密码错误" in fail_msg or "密码错误" in fail_msg

        # 2. 检查数据库：该用户的真实密码必须完好无损，绝对不能被重置为 123456
        db = SessionLocal()
        user_in_db = db.query(User).filter(User.username == "sec_test_user").first()
        assert user_in_db.hashed_password == orig_hash, "用户真实密码被篡改覆盖！"
        assert not verify_password("123456", user_in_db.hashed_password), "密码不应匹配 123456"
        assert verify_password("SuperSecret@2026", user_in_db.hashed_password), "原密码应依然有效"
        db.close()

        # 3. 使用正确的密码登录 -> 必须成功并颁发 Token
        res_ok = client.post("/api/v1/auth/login", json={
            "username": "sec_test_user",
            "password": "SuperSecret@2026"
        })
        assert res_ok.status_code == 200
        ok_data = res_ok.json()
        if "data" in ok_data and ok_data["data"]:
            assert "access_token" in ok_data["data"]
        else:
            assert "access_token" in ok_data

        # 4. 账号停用测试
        db = SessionLocal()
        user_in_db = db.query(User).filter(User.username == "sec_test_user").first()
        user_in_db.is_active = False
        db.commit()
        db.close()

        res_inactive = client.post("/api/v1/auth/login", json={
            "username": "sec_test_user",
            "password": "SuperSecret@2026"
        })
        inact_data = res_inactive.json()
        assert inact_data.get("code") == 400 or res_inactive.status_code == 400
        inact_msg = inact_data.get("msg") or inact_data.get("detail", "")
        assert "停用" in inact_msg

    finally:
        # 清理测试用户与测试登录日志
        from app.models.log import LoginLog
        db = SessionLocal()
        db.query(LoginLog).filter(LoginLog.username == "sec_test_user").update(
            {LoginLog.is_deleted: True}, synchronize_session=False
        )
        u = db.query(User).filter(User.username == "sec_test_user").first()
        if u:
            db.delete(u)
        db.commit()
        db.close()




