from uuid import uuid4
from sqlalchemy import Column, String, Integer, Text, ForeignKey, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base, TimestampMixin, AssignmentStatus


class Assignment(Base, TimestampMixin):
    __tablename__ = "assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    batch_id = Column(UUID(as_uuid=True), ForeignKey("batches.id"), nullable=False, index=True)
    week_number = Column(Integer, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    domain = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    custom_rubric = Column(Text, nullable=True)
    deadline = Column(DateTime(timezone=True), nullable=False, index=True)
    status = Column(
        Enum(AssignmentStatus, name="assignmentstatus"),
        default=AssignmentStatus.published,
        nullable=False,
        index=True,
    )
    created_by_admin_id = Column(UUID(as_uuid=True), ForeignKey("admin_users.id"), nullable=False)
