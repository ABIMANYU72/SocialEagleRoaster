from uuid import uuid4
from sqlalchemy import Column, String, Integer, Text, ForeignKey, JSON, Numeric
from sqlalchemy.dialects.postgresql import UUID
from app.models.base import Base, TimestampMixin


class EvaluationReview(Base, TimestampMixin):
    __tablename__ = "evaluation_reviews"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    submission_id = Column(UUID(as_uuid=True), ForeignKey("assignment_submissions.id"), nullable=False, unique=True, index=True)
    week_number = Column(Integer, nullable=False)
    project_type = Column(String(100), nullable=False)
    score = Column(Numeric(3, 1), nullable=False)
    roast_text = Column(Text, nullable=False)
    what_worked = Column(JSON, nullable=False)
    what_must_die = Column(JSON, nullable=False)
    next_mission = Column(Text, nullable=False)
    strengths_summary = Column(Text, nullable=True)
    technical_summary = Column(Text, nullable=True)
    ai_raw_response = Column(JSON, nullable=True)
