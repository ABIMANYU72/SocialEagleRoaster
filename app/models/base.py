import enum
from sqlalchemy import Column, DateTime, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=True)


# All enums from PRP:
class UserRole(str, enum.Enum):
    admin = "admin"
    student = "student"


class AssignmentStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    closed = "closed"


class SubmissionStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    submitted = "submitted"
    reviewed = "reviewed"
    emailed = "emailed"
    late = "late"
    missing = "missing"
    failed = "failed"


class EmailStatus(str, enum.Enum):
    pending = "pending"
    sent = "sent"
    failed = "failed"


class GithubSyncStatus(str, enum.Enum):
    pending = "pending"
    synced = "synced"
    failed = "failed"
