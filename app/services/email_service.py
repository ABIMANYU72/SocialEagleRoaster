import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.email_log import EmailLog
from app.models.base import EmailStatus

logger = logging.getLogger("app.services.email")

_jinja_env = Environment(
    loader=FileSystemLoader("app/templates/emails"),
    autoescape=select_autoescape(["html"]),
)


def _send_smtp(to_email: str, subject: str, html_body: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
    msg["To"] = to_email
    msg.attach(MIMEText(html_body, "html"))

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.ehlo()
        server.starttls()
        server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.sendmail(settings.SMTP_FROM_EMAIL, to_email, msg.as_string())


def _log_email(
    db: Session,
    recipient_email: str,
    subject: str,
    email_type: str,
    status: EmailStatus,
    student_id: str | None = None,
    submission_id: str | None = None,
    assignment_id: str | None = None,
    error_message: str | None = None,
) -> EmailLog:
    log = EmailLog(
        student_id=student_id,
        submission_id=submission_id,
        assignment_id=assignment_id,
        email_type=email_type,
        recipient_email=recipient_email,
        subject=subject,
        status=status,
        error_message=error_message,
        sent_at=datetime.now(timezone.utc) if status == EmailStatus.sent else None,
    )
    db.add(log)
    db.commit()
    return log


def send_result_email(
    db: Session,
    student_name: str,
    student_email: str,
    week_number: int,
    project_type: str,
    score: float,
    roast_text: str,
    what_worked: list[str],
    what_must_die: list[str],
    next_mission: str,
    result_url: str,
    student_id: str | None = None,
    submission_id: str | None = None,
    assignment_id: str | None = None,
) -> bool:
    subject = f"Your Week {week_number} Code Has Been Roasted — Score: {score}/10"
    try:
        template = _jinja_env.get_template("result_card.html")
        html_body = template.render(
            student_name=student_name,
            week_number=week_number,
            project_type=project_type,
            score=score,
            roast_text=roast_text,
            what_worked=what_worked,
            what_must_die=what_must_die,
            next_mission=next_mission,
            result_url=result_url,
        )
        _send_smtp(student_email, subject, html_body)
        _log_email(
            db, student_email, subject, "result", EmailStatus.sent,
            student_id=student_id,
            submission_id=submission_id,
            assignment_id=assignment_id,
        )
        logger.info("Result email sent to %s for week %d", student_email, week_number)
        return True
    except Exception as e:
        logger.error("Failed to send result email to %s: %s", student_email, e)
        _log_email(
            db, student_email, subject, "result", EmailStatus.failed,
            student_id=student_id,
            submission_id=submission_id,
            assignment_id=assignment_id,
            error_message=str(e),
        )
        return False


def send_registration_email(
    db: Session,
    student_name: str,
    student_email: str,
    batch_number: str,
    login_url: str,
    student_id: str | None = None,
) -> bool:
    subject = f"Welcome to Social Eagle AI — Batch {batch_number}"
    try:
        template = _jinja_env.get_template("registration_confirmation.html")
        html_body = template.render(
            student_name=student_name,
            student_email=student_email,
            batch_number=batch_number,
            login_url=login_url,
        )
        _send_smtp(student_email, subject, html_body)
        _log_email(
            db, student_email, subject, "registration", EmailStatus.sent,
            student_id=student_id,
        )
        logger.info("Registration email sent to %s", student_email)
        return True
    except Exception as e:
        logger.error("Failed to send registration email to %s: %s", student_email, e)
        _log_email(
            db, student_email, subject, "registration", EmailStatus.failed,
            student_id=student_id,
            error_message=str(e),
        )
        return False


def send_reminder_email(
    db: Session,
    student_name: str,
    student_email: str,
    week_number: int,
    assignment_title: str,
    deadline: str,
    dashboard_url: str,
    student_id: str | None = None,
    assignment_id: str | None = None,
) -> bool:
    subject = f"Reminder: Week {week_number} Submission Missing — {assignment_title}"
    try:
        template = _jinja_env.get_template("reminder.html")
        html_body = template.render(
            student_name=student_name,
            week_number=week_number,
            assignment_title=assignment_title,
            deadline=deadline,
            dashboard_url=dashboard_url,
        )
        _send_smtp(student_email, subject, html_body)
        _log_email(
            db, student_email, subject, "reminder", EmailStatus.sent,
            student_id=student_id,
            assignment_id=assignment_id,
        )
        logger.info("Reminder email sent to %s for week %d", student_email, week_number)
        return True
    except Exception as e:
        logger.error("Failed to send reminder email to %s: %s", student_email, e)
        _log_email(
            db, student_email, subject, "reminder", EmailStatus.failed,
            student_id=student_id,
            assignment_id=assignment_id,
            error_message=str(e),
        )
        return False
