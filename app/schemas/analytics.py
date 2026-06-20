from decimal import Decimal

from pydantic import BaseModel


class BatchStats(BaseModel):
    total_students: int
    total_submissions: int
    completed_submissions: int
    missing_submissions: int
    late_submissions: int
    average_score: Decimal | None


class WeekStats(BaseModel):
    week_number: int
    project_type: str
    submission_count: int
    average_score: Decimal | None


class DashboardStats(BaseModel):
    total_batches: int
    total_students: int
    total_submissions: int
    total_reviews: int
    emails_sent: int
    emails_failed: int
