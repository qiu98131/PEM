from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, String

from app.core.database import Base


class BaseModel(Base):
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, index=True, autoincrement=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(50), nullable=True)
    updated_by = Column(String(50), nullable=True)
    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
