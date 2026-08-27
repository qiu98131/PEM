import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.core.security import create_access_token
from app.models.user import User
from main import app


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
