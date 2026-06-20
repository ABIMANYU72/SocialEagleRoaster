from uuid import uuid4
from sqlalchemy import Column, String, Boolean, Text, ForeignKey, DateTime, JSON, UniqueConstraint, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.models.base import Base, TimestampMixin, SubmissionStatus


class AssignmentSubmission(Base, TimestampMixin):
    __tablename__ = "assignment_submissions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=False, index=True)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    github_repo_url = Column(String(500), nullable=True)
    github_repo_name = Column(String(255), nullable=True)
    github_default_branch = Column(String(100), nullable=True)
    commit_hash = Column(String(100), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True, index=True)
    detected_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(
        Enum(SubmissionStatus, name="submissionstatus"),
        default=SubmissionStatus.pending,
        nullable=False,
        index=True,
    )
    is_late = Column(Boolean, default=False, nullable=False)
    repo_metadata = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("assignment_id", "student_id", name="uq_assignment_student_submission"),
    )
