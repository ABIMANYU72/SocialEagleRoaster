import re
import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.assignment_submission import AssignmentSubmission
from app.models.assignment import Assignment
from app.models.evaluation_review import EvaluationReview
from app.models.base import SubmissionStatus

logger = logging.getLogger("app.api")
GITHUB_URL_PATTERN = re.compile(r"^https://github\.com/[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+/?$")


def validate_github_url(url: str) -> bool:
    return bool(GITHUB_URL_PATTERN.match(url.strip()))


def create_or_update_submission(
    db: Session,
    assignment_id: str,
    student_id: str,
    github_repo_url: str,
) -> AssignmentSubmission:
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise ValueError("Assignment not found")

    now = datetime.now(timezone.utc)
    deadline = assignment.deadline
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    is_late = now > deadline

    existing = (
        db.query(AssignmentSubmission)
        .filter(
            AssignmentSubmission.assignment_id == assignment_id,
            AssignmentSubmission.student_id == student_id,
        )
        .first()
    )

    if existing:
        existing.github_repo_url = github_repo_url.strip()
        existing.status = SubmissionStatus.processing
        existing.is_late = is_late
        existing.submitted_at = now
        db.commit()
        db.refresh(existing)
        return existing
    else:
        submission = AssignmentSubmission(
            assignment_id=assignment_id,
            student_id=student_id,
            github_repo_url=github_repo_url.strip(),
            status=SubmissionStatus.processing,
            is_late=is_late,
            submitted_at=now,
        )
        db.add(submission)
        db.commit()
        db.refresh(submission)
        return submission


def get_submission_with_review(
    db: Session, submission_id: str
) -> tuple[AssignmentSubmission | None, EvaluationReview | None]:
    submission = db.query(AssignmentSubmission).filter(AssignmentSubmission.id == submission_id).first()
    if not submission:
        return None, None
    review = db.query(EvaluationReview).filter(EvaluationReview.submission_id == submission.id).first()
    return submission, review


def get_student_submissions(db: Session, student_id: str) -> list[dict]:
    submissions = (
        db.query(AssignmentSubmission)
        .filter(AssignmentSubmission.student_id == student_id)
        .order_by(AssignmentSubmission.submitted_at.desc())
        .all()
    )
    result = []
    for sub in submissions:
        review = db.query(EvaluationReview).filter(EvaluationReview.submission_id == sub.id).first()
        assignment = db.query(Assignment).filter(Assignment.id == sub.assignment_id).first()
        result.append({"submission": sub, "review": review, "assignment": assignment})
    return result


def get_all_submissions_admin(db: Session, limit: int = 100) -> list[dict]:
    from app.models.student import Student

    submissions = (
        db.query(AssignmentSubmission)
        .order_by(AssignmentSubmission.created_at.desc())
        .limit(limit)
        .all()
    )
    result = []
    for sub in submissions:
        student = db.query(Student).filter(Student.id == sub.student_id).first()
        assignment = db.query(Assignment).filter(Assignment.id == sub.assignment_id).first()
        review = db.query(EvaluationReview).filter(EvaluationReview.submission_id == sub.id).first()
        result.append({"submission": sub, "student": student, "assignment": assignment, "review": review})
    return result
