from uuid import uuid4
from sqlalchemy import Column, String, Text, ForeignKey, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base, TimestampMixin, EmailStatus


class EmailLog(Base, TimestampMixin):
    __tablename__ = "email_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=True, index=True)
    submission_id = Column(UUID(as_uuid=True), ForeignKey("assignment_submissions.id"), nullable=True, index=True)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=True, index=True)
    email_type = Column(String(100), nullable=False, index=True)
    recipient_email = Column(String(255), nullable=False, index=True)
    subject = Column(String(255), nullable=False)
    status = Column(
        Enum(EmailStatus, name="emailstatus"),
        default=EmailStatus.pending,
        nullable=False,
        index=True,
    )
    error_message = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
