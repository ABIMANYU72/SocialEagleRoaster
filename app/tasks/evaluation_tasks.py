import asyncio
import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.core.config import settings
from app.core.constants import WEEK_PROJECT_TYPES
from app.models.assignment_submission import AssignmentSubmission
from app.models.assignment import Assignment
from app.models.student import Student
from app.models.batch_enrollment import BatchEnrollment
from app.models.batch import Batch
from app.models.evaluation_review import EvaluationReview
from app.models.base import SubmissionStatus

logger = logging.getLogger("app.tasks")


def process_submission_review(submission_id: str) -> None:
    """
    Background task: fetch GitHub repo, generate AI review, store results, send email.
    Runs synchronously (called from FastAPI BackgroundTasks which executes in a thread pool).
    """
    db: Session = SessionLocal()
    try:
        submission = (
            db.query(AssignmentSubmission)
            .filter(AssignmentSubmission.id == submission_id)
            .first()
        )
        if not submission:
            logger.error("Submission not found: %s", submission_id)
            return

        if not submission.github_repo_url:
            _mark_failed(db, submission, "No GitHub URL provided")
            return

        # Mark as processing
        submission.status = SubmissionStatus.processing
        db.commit()

        # Load related records
        assignment = (
            db.query(Assignment)
            .filter(Assignment.id == submission.assignment_id)
            .first()
        )
        student = (
            db.query(Student).filter(Student.id == submission.student_id).first()
        )

        if not assignment or not student:
            _mark_failed(db, submission, "Assignment or student not found")
            return

        project_type = WEEK_PROJECT_TYPES.get(assignment.week_number, "Software Project")

        logger.info(
            "Starting review for submission %s: student=%s, week=%d, repo=%s",
            submission_id, student.email, assignment.week_number, submission.github_repo_url,
        )

        # ── Step 1: Fetch GitHub repo data ──────────────────────────────────────
        from app.services.github_service import fetch_repo_data
        try:
            repo_data = asyncio.run(fetch_repo_data(submission.github_repo_url))
        except Exception as e:
            logger.error("GitHub fetch failed for %s: %s", submission.github_repo_url, e)
            _mark_failed(db, submission, f"GitHub fetch failed: {str(e)}")
            return

        # Persist repo metadata
        submission.github_repo_name = f"{repo_data.owner}/{repo_data.repo}"
        submission.github_default_branch = repo_data.default_branch
        submission.repo_metadata = {
            "language": repo_data.language,
            "stars": repo_data.stars,
            "description": repo_data.description,
            "commit_count": repo_data.commit_count,
            "last_commit_date": repo_data.last_commit_date,
            "file_count": len(repo_data.file_tree),
            "readme_length": len(repo_data.readme_content),
        }
        db.commit()

        # ── Step 2: Generate AI review ──────────────────────────────────────────
        from app.services.review_service import generate_review
        try:
            review_result = asyncio.run(
                generate_review(
                    repo_data=repo_data,
                    week_number=assignment.week_number,
                    assignment_title=assignment.title,
                    custom_rubric=assignment.custom_rubric,
                )
            )
        except Exception as e:
            logger.error("AI review generation failed: %s", e)
            _mark_failed(db, submission, f"AI review failed: {str(e)}")
            return

        # ── Step 3: Store review ────────────────────────────────────────────────
        existing_review = (
            db.query(EvaluationReview)
            .filter(EvaluationReview.submission_id == submission.id)
            .first()
        )
        if existing_review:
            existing_review.score = review_result["score"]
            existing_review.roast_text = review_result["roast"]
            existing_review.what_worked = review_result["what_worked"]
            existing_review.what_must_die = review_result["what_must_die"]
            existing_review.next_mission = review_result["your_mission"]
            existing_review.technical_summary = review_result.get("technical_summary")
            existing_review.ai_raw_response = review_result
            review = existing_review
        else:
            review = EvaluationReview(
                submission_id=submission.id,
                week_number=assignment.week_number,
                project_type=project_type,
                score=review_result["score"],
                roast_text=review_result["roast"],
                what_worked=review_result["what_worked"],
                what_must_die=review_result["what_must_die"],
                next_mission=review_result["your_mission"],
                technical_summary=review_result.get("technical_summary"),
                ai_raw_response=review_result,
            )
            db.add(review)

        submission.status = SubmissionStatus.reviewed
        submission.submitted_at = submission.submitted_at or datetime.now(timezone.utc)
        db.commit()
        db.refresh(review)

        logger.info(
            "Review stored for submission %s: score=%s",
            submission_id, review_result["score"],
        )

        # ── Step 4: Send result email ───────────────────────────────────────────
        from app.services.email_service import send_result_email
        result_url = f"{settings.BASE_URL}/student/submissions/{submission.id}"

        sent = send_result_email(
            db=db,
            student_name=student.full_name,
            student_email=student.email,
            week_number=assignment.week_number,
            project_type=project_type,
            score=float(review_result["score"]),
            roast_text=review_result["roast"],
            what_worked=review_result["what_worked"],
            what_must_die=review_result["what_must_die"],
            next_mission=review_result["your_mission"],
            result_url=result_url,
            student_id=str(student.id),
            submission_id=str(submission.id),
            assignment_id=str(assignment.id),
        )

        if sent:
            submission.status = SubmissionStatus.emailed
            db.commit()
            logger.info("Full review flow complete for submission %s", submission_id)
        else:
            logger.warning(
                "Review stored but email failed for submission %s", submission_id
            )

    except Exception as e:
        logger.exception(
            "Unexpected error processing submission %s: %s", submission_id, e
        )
        try:
            sub = (
                db.query(AssignmentSubmission)
                .filter(AssignmentSubmission.id == submission_id)
                .first()
            )
            if sub:
                _mark_failed(db, sub, f"Unexpected error: {str(e)}")
        except Exception:
            pass
    finally:
        db.close()


def _mark_failed(
    db: Session, submission: AssignmentSubmission, error_message: str
) -> None:
    submission.status = SubmissionStatus.failed
    submission.error_message = error_message
    try:
        db.commit()
    except Exception as e:
        logger.error("Failed to mark submission as failed: %s", e)
        db.rollback()
