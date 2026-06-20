import logging

from fastapi import APIRouter, BackgroundTasks, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.student import Student
from app.services.submission_service import (
    create_or_update_submission,
    validate_github_url,
)
from app.services.assignment_service import get_assignment_by_id

# NOTE: This router is mounted WITHOUT a prefix in main.py.
# Paths here are the full absolute paths.

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger("app.api")


def _get_student_from_cookie(request: Request, db: Session) -> Student | None:
    token = request.cookies.get("access_token")
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or payload.get("role") != "student":
        return None
    student = db.query(Student).filter(Student.id == payload.get("sub")).first()
    if not student or not student.is_active:
        return None
    return student


@router.post("/student/assignments/{assignment_id}/submit")
async def submit_repo(
    request: Request,
    assignment_id: str,
    background_tasks: BackgroundTasks,
    github_repo_url: str = Form(...),
):
    db: Session = next(get_db())
    try:
        student = _get_student_from_cookie(request, db)
        if not student:
            return RedirectResponse(url="/student/login", status_code=302)

        if not validate_github_url(github_repo_url):
            logger.warning("Invalid GitHub URL from %s: %s", student.email, github_repo_url)
            return RedirectResponse(url="/student/dashboard?error=invalid_url", status_code=303)

        assignment = get_assignment_by_id(db, assignment_id)
        if not assignment:
            return RedirectResponse(url="/student/dashboard", status_code=302)

        try:
            submission = create_or_update_submission(
                db=db,
                assignment_id=assignment_id,
                student_id=str(student.id),
                github_repo_url=github_repo_url,
            )
        except ValueError as exc:
            logger.warning("Submission create error for %s: %s", student.email, exc)
            return RedirectResponse(url="/student/dashboard", status_code=302)

        try:
            from app.tasks.evaluation_tasks import process_submission_review
            background_tasks.add_task(process_submission_review, str(submission.id))
            logger.info("Queued AI review for submission %s", submission.id)
        except Exception as exc:
            logger.warning("Could not queue AI review for %s: %s", submission.id, exc)

        return RedirectResponse(url="/student/dashboard?submitted=1", status_code=303)
    finally:
        db.close()
