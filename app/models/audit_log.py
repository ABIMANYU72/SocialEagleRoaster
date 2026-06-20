from uuid import uuid4
from sqlalchemy import Column, String, JSON
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base, TimestampMixin


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    actor_type = Column(String(50), nullable=False)
    actor_id = Column(String(100), nullable=True)
    action = Column(String(255), nullable=False, index=True)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(100), nullable=False)
    metadata_json = Column(JSON, nullable=True)
