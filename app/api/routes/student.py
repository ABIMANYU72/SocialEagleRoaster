import logging

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.student import Student
from app.services.student_service import get_student_dashboard_data
from app.services.submission_service import get_student_submissions, get_submission_with_review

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


def _redirect_login():
    return RedirectResponse(url="/student/login", status_code=302)


# --------------------------------------------------------------------------- #
# Dashboard                                                                     #
# --------------------------------------------------------------------------- #

@router.get("/dashboard", response_class=HTMLResponse)
async def student_dashboard(request: Request):
    db: Session = next(get_db())
    try:
        student = _get_student_from_cookie(request, db)
        if not student:
            return _redirect_login()
        data = get_student_dashboard_data(db, str(student.id))
        return templates.TemplateResponse(
            request,
            "student/dashboard.html",
            {"student": student, "batch": data["batch"], "assignments": data["assignments"]},
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Submissions list                                                              #
# --------------------------------------------------------------------------- #

@router.get("/submissions", response_class=HTMLResponse)
async def student_submissions(request: Request):
    db: Session = next(get_db())
    try:
        student = _get_student_from_cookie(request, db)
        if not student:
            return _redirect_login()
        submissions = get_student_submissions(db, str(student.id))
        return templates.TemplateResponse(
            request,
            "student/submission_list.html",
            {"student": student, "submissions": submissions},
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Submission detail / review                                                    #
# --------------------------------------------------------------------------- #

@router.get("/submissions/{submission_id}", response_class=HTMLResponse)
async def student_submission_detail(request: Request, submission_id: str):
    db: Session = next(get_db())
    try:
        student = _get_student_from_cookie(request, db)
        if not student:
            return _redirect_login()
        submission, review = get_submission_with_review(db, submission_id)
        if not submission or str(submission.student_id) != str(student.id):
            return RedirectResponse(url="/student/dashboard", status_code=302)

        from app.models.assignment import Assignment

        assignment = db.query(Assignment).filter(Assignment.id == submission.assignment_id).first()

        if review:
            return templates.TemplateResponse(
                request,
                "student/review_result.html",
                {"student": student, "submission": submission, "review": review, "assignment": assignment},
            )
        return templates.TemplateResponse(
            request,
            "student/submission_list.html",
            {
                "student": student,
                "submissions": get_student_submissions(db, str(student.id)),
                "info": "Your submission is being reviewed. Check back soon!",
            },
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Profile                                                                       #
# --------------------------------------------------------------------------- #

@router.get("/profile", response_class=HTMLResponse)
async def student_profile(request: Request):
    db: Session = next(get_db())
    try:
        student = _get_student_from_cookie(request, db)
        if not student:
            return _redirect_login()
        updated = request.query_params.get("updated")
        return templates.TemplateResponse(
            request,
            "student/profile.html",
            {"student": student, "success": "Profile updated successfully!" if updated else None},
        )
    finally:
        db.close()


@router.post("/profile")
async def student_profile_update(
    request: Request,
    full_name: str = Form(...),
    github_username: str = Form(""),
):
    db: Session = next(get_db())
    try:
        student = _get_student_from_cookie(request, db)
        if not student:
            return _redirect_login()
        student.full_name = full_name.strip()
        student.github_username = github_username.strip() or None
        db.commit()
        logger.info("Student %s updated profile", student.email)
        return RedirectResponse(url="/student/profile?updated=1", status_code=303)
    finally:
        db.close()
