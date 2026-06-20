from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class BatchCreate(BaseModel):
    batch_number: str
    batch_name: str | None = None


class BatchResponse(BaseModel):
    id: UUID
    batch_number: str
    batch_name: str | None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
