from sqlalchemy.orm import Session
from app.models.student import Student
from app.models.batch_enrollment import BatchEnrollment
from app.models.batch import Batch
from app.models.assignment import Assignment
from app.models.assignment_submission import AssignmentSubmission
from app.models.evaluation_review import EvaluationReview
from app.core.security import hash_password
import logging

logger = logging.getLogger("app.api")


def get_student_by_email(db: Session, email: str) -> Student | None:
    return db.query(Student).filter(Student.email == email).first()


def get_student_by_id(db: Session, student_id: str) -> Student | None:
    return db.query(Student).filter(Student.id == student_id).first()


def get_all_students(db: Session) -> list[Student]:
    return db.query(Student).filter(Student.is_active == True).order_by(Student.created_at.desc()).all()


def create_student(
    db: Session,
    full_name: str,
    email: str,
    password: str,
    github_username: str | None,
    batch_number: str,
) -> tuple[Student, Batch]:
    batch = db.query(Batch).filter(Batch.batch_number == batch_number, Batch.is_active == True).first()
    if not batch:
        raise ValueError(f"Batch '{batch_number}' not found or inactive")

    existing = db.query(Student).filter(Student.email == email).first()
    if existing:
        raise ValueError("Email already registered")

    student = Student(
        full_name=full_name,
        email=email,
        hashed_password=hash_password(password) if password else None,
        github_username=github_username or None,
        is_active=True,
    )
    db.add(student)
    db.flush()

    enrollment = BatchEnrollment(batch_id=batch.id, student_id=student.id)
    db.add(enrollment)
    db.commit()
    db.refresh(student)
    logger.info("Registered student %s in batch %s", email, batch_number)
    return student, batch


def get_student_batch(db: Session, student_id: str) -> Batch | None:
    enrollment = db.query(BatchEnrollment).filter(BatchEnrollment.student_id == student_id).first()
    if not enrollment:
        return None
    return db.query(Batch).filter(Batch.id == enrollment.batch_id).first()


def get_student_dashboard_data(db: Session, student_id: str) -> dict:
    batch = get_student_batch(db, student_id)
    if not batch:
        return {"batch": None, "assignments": []}

    assignments = (
        db.query(Assignment)
        .filter(Assignment.batch_id == batch.id, Assignment.status == "published")
        .order_by(Assignment.week_number)
        .all()
    )

    items = []
    for assignment in assignments:
        submission = (
            db.query(AssignmentSubmission)
            .filter(
                AssignmentSubmission.assignment_id == assignment.id,
                AssignmentSubmission.student_id == student_id,
            )
            .first()
        )
        review = None
        if submission:
            review = db.query(EvaluationReview).filter(EvaluationReview.submission_id == submission.id).first()
        items.append({"assignment": assignment, "submission": submission, "review": review})

    return {"batch": batch, "assignments": items}
