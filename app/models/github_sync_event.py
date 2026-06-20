from uuid import uuid4
from sqlalchemy import Column, String, Text, ForeignKey, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base, TimestampMixin, GithubSyncStatus


class GithubSyncEvent(Base, TimestampMixin):
    __tablename__ = "github_sync_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    assignment_id = Column(UUID(as_uuid=True), ForeignKey("assignments.id"), nullable=True, index=True)
    github_username = Column(String(150), nullable=True)
    github_repo_url = Column(String(500), nullable=True)
    sync_status = Column(
        Enum(GithubSyncStatus, name="githubsyncstatus"),
        default=GithubSyncStatus.pending,
        nullable=False,
        index=True,
    )
    sync_message = Column(Text, nullable=True)
    synced_at = Column(DateTime(timezone=True), nullable=True)
