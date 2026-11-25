import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import SessionLocal, engine, get_db
from app.core.security import create_access_token
from app.models.user import User
from main import app


@pytest.fixture(autouse=True)
def cleanup_test_uploaded_files():
    """
    自动清理测试期间上传到 uploads/documents、uploads/asm/offline_packages 与 uploads/base/feedback 的临时模拟文件，
    防止 pytest 执行后在物理目录残留微型假文件。
    """
    watch_dirs = [
        "uploads/documents",
        os.path.join("uploads", "asm", "offline_packages"),
        os.path.join("uploads", "base", "feedback"),
    ]
    before_map = {}
    for d in watch_dirs:
        os.makedirs(d, exist_ok=True)
        before_map[d] = set(os.listdir(d))
    yield
    for d in watch_dirs:
        after_files = set(os.listdir(d))
        for new_file in after_files - before_map[d]:
            try:
                os.remove(os.path.join(d, new_file))
            except OSError:
                pass


@pytest.fixture(scope="session", autouse=True)
def ensure_permissions_seeded():
    """确保测试会话启动时全量标准权限点与增量权限点已完全就绪"""
    db = SessionLocal()
    from app.services.permission_service import permission_service
    permission_service.init_system_permissions(db, force_refresh=False)
    db.close()


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c



@pytest.fixture(scope="session")
def admin_headers():
    db = SessionLocal()
    admin_user = db.query(User).filter(User.role == "ADMIN", User.is_deleted == False).first()
    if not admin_user:
        admin_user = db.query(User).filter(User.is_deleted == False).first()
    user_id = str(admin_user.id) if admin_user else "5"
    token = create_access_token(subject=user_id)
    db.close()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def mock_dingtalk_in_tests(monkeypatch):
    """
    自动拦截自动化测试套件中所有向真实钉钉开放平台外发的网络请求，
    彻底杜绝测试用例执行时骚扰公司领导与真实业务人员！
    """
    from app.services.dingtalk_service import dingtalk_service

    async def _mock_send_work_notice(*args, **kwargs):
        return {"errcode": 0, "errmsg": "ok", "task_id": 999999999}

    async def _mock_create_todo(*args, **kwargs):
        return "mock_todo_task_id_pytest_123"

    async def _mock_finish_todo(*args, **kwargs):
        return True

    async def _mock_cancel_todo(*args, **kwargs):
        return True

    monkeypatch.setattr(dingtalk_service, "send_work_notice", _mock_send_work_notice)
    monkeypatch.setattr(dingtalk_service, "create_todo_task", _mock_create_todo)
    monkeypatch.setattr(dingtalk_service, "finish_todo_task", _mock_finish_todo)
    monkeypatch.setattr(dingtalk_service, "cancel_todo_task", _mock_cancel_todo)


@pytest.fixture(autouse=True)
def db_transaction_isolation():
    """
    自动事务隔离 Fixture:
    每个测试用例均在独立的数据库事务及 SAVEPOINT 中执行。
    测试过程中无论是单据创建、修改还是删除，在测试用例退出后统一自动回滚 (ROLLBACK)。
    彻底杜绝测试数据写入真实开发/生产数据库！
    """
    connection = engine.connect()
    transaction = connection.begin()

    def override_get_db():
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    yield connection

    app.dependency_overrides.pop(get_db, None)
    transaction.rollback()
    connection.close()


@pytest.fixture
def test_db(db_transaction_isolation):
    """供测试用例中需要直接操作ORM时使用，共享测试事务保存点，测试结束自动回滚，无数据库污染"""
    connection = db_transaction_isolation
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
