from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.base import SubmissionStatus


class SubmissionCreate(BaseModel):
    github_repo_url: str


class SubmissionResponse(BaseModel):
    id: UUID
    assignment_id: UUID
    student_id: UUID
    github_repo_url: str | None
    status: SubmissionStatus
    is_late: bool
    submitted_at: datetime | None
    created_at: datetime

    class Config:
        from_attributes = True
