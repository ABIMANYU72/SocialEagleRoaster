from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.base import AssignmentStatus


class AssignmentCreate(BaseModel):
    week_number: int
    title: str
    domain: str
    description: str | None = None
    custom_rubric: str | None = None
    deadline: datetime


class AssignmentResponse(BaseModel):
    id: UUID
    batch_id: UUID
    week_number: int
    title: str
    domain: str
    description: str | None
    deadline: datetime
    status: AssignmentStatus
    created_at: datetime

    class Config:
        from_attributes = True
