from sqlalchemy.orm import Session
from app.models.email_log import EmailLog


def get_email_logs(db: Session, limit: int = 100) -> list[EmailLog]:
    return (
        db.query(EmailLog)
        .order_by(EmailLog.created_at.desc())
        .limit(limit)
        .all()
    )


def get_email_logs_by_student(db: Session, student_id: str) -> list[EmailLog]:
    return (
        db.query(EmailLog)
        .filter(EmailLog.student_id == student_id)
        .order_by(EmailLog.created_at.desc())
        .all()
    )
