from sqlalchemy.orm import Session
from app.models.evaluation_review import EvaluationReview


def get_review_by_submission(
    db: Session, submission_id: str
) -> EvaluationReview | None:
    return (
        db.query(EvaluationReview)
        .filter(EvaluationReview.submission_id == submission_id)
        .first()
    )


def get_all_reviews(db: Session, limit: int = 100) -> list[EvaluationReview]:
    return (
        db.query(EvaluationReview)
        .order_by(EvaluationReview.created_at.desc())
        .limit(limit)
        .all()
    )
