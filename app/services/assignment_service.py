from sqlalchemy.orm import Session
from datetime import datetime
from app.models.assignment import Assignment
from app.models.base import AssignmentStatus
from app.core.constants import WEEK_PROJECT_TYPES
import logging

logger = logging.getLogger("app.api")


def get_batch_assignments(db: Session, batch_id: str) -> list[Assignment]:
    return (
        db.query(Assignment)
        .filter(Assignment.batch_id == batch_id, Assignment.status != AssignmentStatus.draft)
        .order_by(Assignment.week_number)
        .all()
    )


def get_student_assignments(db: Session, batch_id: str) -> list[Assignment]:
    return (
        db.query(Assignment)
        .filter(Assignment.batch_id == batch_id, Assignment.status == AssignmentStatus.published)
        .order_by(Assignment.week_number)
        .all()
    )


def create_assignment(
    db: Session,
    batch_id: str,
    week_number: int,
    title: str,
    domain: str,
    deadline: datetime,
    admin_id: str,
    description: str | None = None,
    custom_rubric: str | None = None,
) -> Assignment:
    assignment = Assignment(
        batch_id=batch_id,
        week_number=week_number,
        title=title,
        domain=domain,
        description=description,
        custom_rubric=custom_rubric,
        deadline=deadline,
        created_by_admin_id=admin_id,
        status=AssignmentStatus.published,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    logger.info("Created assignment week=%d batch=%s", week_number, batch_id)
    return assignment


def get_assignment_by_id(db: Session, assignment_id: str) -> Assignment | None:
    return db.query(Assignment).filter(Assignment.id == assignment_id).first()
