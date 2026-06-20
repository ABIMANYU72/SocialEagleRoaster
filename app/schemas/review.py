from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class ReviewOutput(BaseModel):
    score: float
    roast: str
    what_worked: list[str]
    what_must_die: list[str]
    your_mission: str
    technical_summary: str | None = None


class ReviewResponse(BaseModel):
    id: UUID
    submission_id: UUID
    week_number: int
    project_type: str
    score: Decimal
    roast_text: str
    what_worked: list
    what_must_die: list
    next_mission: str
    technical_summary: str | None
    created_at: datetime

    class Config:
        from_attributes = True
