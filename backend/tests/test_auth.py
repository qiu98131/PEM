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
    assert "items" in res_users.json()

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
