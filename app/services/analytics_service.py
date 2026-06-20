from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.batch import Batch
from app.models.student import Student
from app.models.assignment_submission import AssignmentSubmission
from app.models.evaluation_review import EvaluationReview
from app.models.email_log import EmailLog
from app.models.base import EmailStatus


def get_dashboard_stats(db: Session) -> dict:
    total_batches = db.query(func.count(Batch.id)).scalar() or 0
    total_students = db.query(func.count(Student.id)).scalar() or 0
    total_submissions = db.query(func.count(AssignmentSubmission.id)).scalar() or 0
    total_reviews = db.query(func.count(EvaluationReview.id)).scalar() or 0
    emails_sent = (
        db.query(func.count(EmailLog.id)).filter(EmailLog.status == EmailStatus.sent).scalar() or 0
    )
    emails_failed = (
        db.query(func.count(EmailLog.id)).filter(EmailLog.status == EmailStatus.failed).scalar() or 0
    )
    avg_score = db.query(func.avg(EvaluationReview.score)).scalar()

    return {
        "total_batches": total_batches,
        "total_students": total_students,
        "total_submissions": total_submissions,
        "total_reviews": total_reviews,
        "emails_sent": emails_sent,
        "emails_failed": emails_failed,
        "average_score": float(avg_score) if avg_score else None,
    }
