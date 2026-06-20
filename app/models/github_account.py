from uuid import uuid4
from sqlalchemy import Column, String, Boolean, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base, TimestampMixin


class GithubAccount(Base, TimestampMixin):
    __tablename__ = "github_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False, index=True)
    github_username = Column(String(150), nullable=False, index=True)
    access_token_encrypted = Column(Text, nullable=True)
    is_verified = Column(Boolean, default=False, nullable=False)
