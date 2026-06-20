import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.assignment import Assignment
from app.models.assignment_submission import AssignmentSubmission
from app.models.batch_enrollment import BatchEnrollment
from app.models.student import Student
from app.models.base import AssignmentStatus, SubmissionStatus

logger = logging.getLogger("app.tasks")


def check_deadlines_and_remind() -> None:
    """
    Run periodically via APScheduler.
    Finds published assignments past their deadline that have students with no submission,
    creates a 'missing' submission record, and sends a reminder email.
    """
    db: Session = SessionLocal()
    try:
        now = datetime.now(timezone.utc)

        # Find all published assignments whose deadline has passed
        past_due = (
            db.query(Assignment)
            .filter(
                Assignment.status == AssignmentStatus.published,
                Assignment.deadline < now,
            )
            .all()
        )

        logger.info("Deadline check: found %d past-due assignments", len(past_due))

        for assignment in past_due:
            # Get every student enrolled in this batch
            enrollments = (
                db.query(BatchEnrollment)
                .filter(BatchEnrollment.batch_id == assignment.batch_id)
                .all()
            )

            for enrollment in enrollments:
                student = (
                    db.query(Student)
                    .filter(Student.id == enrollment.student_id)
                    .first()
                )
                if not student or not student.is_active:
                    continue

                submission = (
                    db.query(AssignmentSubmission)
                    .filter(
                        AssignmentSubmission.assignment_id == assignment.id,
                        AssignmentSubmission.student_id == enrollment.student_id,
                    )
                    .first()
                )

                # Only create a missing record when no submission exists at all
                if not submission:
                    missing = AssignmentSubmission(
                        assignment_id=assignment.id,
                        student_id=enrollment.student_id,
                        status=SubmissionStatus.missing,
                    )
                    db.add(missing)
                    db.commit()

                    try:
                        from app.services.email_service import send_reminder_email
                        from app.core.config import settings
                        send_reminder_email(
                            db=db,
                            student_name=student.full_name,
                            student_email=student.email,
                            week_number=assignment.week_number,
                            assignment_title=assignment.title,
                            deadline=assignment.deadline.strftime("%Y-%m-%d %H:%M UTC"),
                            dashboard_url=f"{settings.BASE_URL}/student/dashboard",
                            student_id=str(student.id),
                            assignment_id=str(assignment.id),
                        )
                    except Exception as e:
                        logger.error(
                            "Failed to send reminder to %s: %s", student.email, e
                        )

    except Exception as e:
        logger.exception("Error in deadline_checker: %s", e)
    finally:
        db.close()
