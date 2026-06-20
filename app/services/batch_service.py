from sqlalchemy.orm import Session
from app.models.batch import Batch
from app.models.batch_enrollment import BatchEnrollment
from app.models.student import Student
import logging

logger = logging.getLogger("app.api")


def get_all_batches(db: Session) -> list[Batch]:
    return db.query(Batch).order_by(Batch.created_at.desc()).all()


def get_batch_by_number(db: Session, batch_number: str) -> Batch | None:
    return db.query(Batch).filter(Batch.batch_number == batch_number).first()


def get_batch_by_id(db: Session, batch_id: str) -> Batch | None:
    return db.query(Batch).filter(Batch.id == batch_id).first()


def create_batch(db: Session, batch_number: str, batch_name: str | None, admin_id: str) -> Batch:
    batch = Batch(
        batch_number=batch_number,
        batch_name=batch_name,
        created_by_admin_id=admin_id,
        is_active=True,
    )
    db.add(batch)
    db.commit()
    db.refresh(batch)
    logger.info("Created batch %s", batch_number)
    return batch


def get_batch_students(db: Session, batch_id: str) -> list[Student]:
    return (
        db.query(Student)
        .join(BatchEnrollment, BatchEnrollment.student_id == Student.id)
        .filter(BatchEnrollment.batch_id == batch_id)
        .all()
    )
