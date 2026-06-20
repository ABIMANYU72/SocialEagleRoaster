import logging
from datetime import datetime

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.core.constants import WEEK_PROJECT_TYPES
from app.models.admin_user import AdminUser
from app.models.email_log import EmailLog
from app.services.analytics_service import get_dashboard_stats
from app.services.assignment_service import (
    create_assignment,
    get_assignment_by_id,
    get_batch_assignments,
)
from app.services.batch_service import (
    create_batch,
    get_all_batches,
    get_batch_by_id,
    get_batch_students,
)
from app.services.student_service import get_all_students, get_student_by_id, get_student_batch
from app.services.submission_service import get_submission_with_review

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger("app.api")


def _get_admin_from_cookie(request: Request, db: Session) -> AdminUser | None:
    token = request.cookies.get("access_token")
    if not token:
        return None
    payload = decode_access_token(token)
    if not payload or payload.get("role") != "admin":
        return None
    admin = db.query(AdminUser).filter(AdminUser.id == payload.get("sub")).first()
    if not admin or not admin.is_active:
        return None
    return admin


def _redirect_login():
    return RedirectResponse(url="/admin/login", status_code=302)


# --------------------------------------------------------------------------- #
# Dashboard                                                                     #
# --------------------------------------------------------------------------- #

@router.get("/dashboard", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        stats = get_dashboard_stats(db)
        batches = get_all_batches(db)
        return templates.TemplateResponse(
            request,
            "admin/dashboard.html",
            {"admin": admin, "stats": stats, "batches": batches},
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Batches                                                                       #
# --------------------------------------------------------------------------- #

@router.get("/batches", response_class=HTMLResponse)
async def admin_batches(request: Request):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        stats = get_dashboard_stats(db)
        batches = get_all_batches(db)
        return templates.TemplateResponse(
            request,
            "admin/dashboard.html",
            {"admin": admin, "stats": stats, "batches": batches},
        )
    finally:
        db.close()


@router.get("/batches/create", response_class=HTMLResponse)
async def admin_batch_create_page(request: Request):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        return templates.TemplateResponse(request, "admin/batch_create.html", {"admin": admin})
    finally:
        db.close()


@router.post("/batches")
async def admin_batch_create(
    request: Request,
    batch_number: str = Form(...),
    batch_name: str = Form(""),
):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        try:
            batch = create_batch(
                db=db,
                batch_number=batch_number.strip().upper(),
                batch_name=batch_name.strip() or None,
                admin_id=str(admin.id),
            )
        except Exception as exc:
            logger.warning("Batch create error: %s", exc)
            return templates.TemplateResponse(
                request,
                "admin/batch_create.html",
                {"admin": admin, "error": str(exc)},
                status_code=400,
            )
        return RedirectResponse(url=f"/admin/batches/{batch.id}", status_code=303)
    finally:
        db.close()


@router.get("/batches/{batch_id}", response_class=HTMLResponse)
async def admin_batch_detail(request: Request, batch_id: str):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        batch = get_batch_by_id(db, batch_id)
        if not batch:
            return RedirectResponse(url="/admin/batches", status_code=302)
        students = get_batch_students(db, batch_id)
        assignments = get_batch_assignments(db, batch_id)
        return templates.TemplateResponse(
            request,
            "admin/batch_detail.html",
            {"admin": admin, "batch": batch, "students": students, "assignments": assignments},
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Assignments                                                                   #
# --------------------------------------------------------------------------- #

@router.get("/batches/{batch_id}/assignments/create", response_class=HTMLResponse)
async def admin_assignment_create_page(request: Request, batch_id: str):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        batch = get_batch_by_id(db, batch_id)
        if not batch:
            return RedirectResponse(url="/admin/batches", status_code=302)
        return templates.TemplateResponse(
            request,
            "admin/assignment_create.html",
            {"admin": admin, "batch": batch, "week_types": WEEK_PROJECT_TYPES},
        )
    finally:
        db.close()


@router.post("/batches/{batch_id}/assignments")
async def admin_assignment_create(
    request: Request,
    batch_id: str,
    week_number: int = Form(...),
    title: str = Form(...),
    domain: str = Form(...),
    deadline: str = Form(...),
    description: str = Form(""),
    custom_rubric: str = Form(""),
):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        batch = get_batch_by_id(db, batch_id)
        if not batch:
            return RedirectResponse(url="/admin/batches", status_code=302)
        try:
            deadline_dt = datetime.fromisoformat(deadline)
        except ValueError:
            return templates.TemplateResponse(
                request,
                "admin/assignment_create.html",
                {
                    "admin": admin,
                    "batch": batch,
                    "week_types": WEEK_PROJECT_TYPES,
                    "error": "Invalid deadline format",
                },
                status_code=400,
            )
        try:
            create_assignment(
                db=db,
                batch_id=batch_id,
                week_number=week_number,
                title=title.strip(),
                domain=domain.strip(),
                deadline=deadline_dt,
                admin_id=str(admin.id),
                description=description.strip() or None,
                custom_rubric=custom_rubric.strip() or None,
            )
        except Exception as exc:
            logger.warning("Assignment create error: %s", exc)
            return templates.TemplateResponse(
                request,
                "admin/assignment_create.html",
                {
                    "admin": admin,
                    "batch": batch,
                    "week_types": WEEK_PROJECT_TYPES,
                    "error": str(exc),
                },
                status_code=400,
            )
        return RedirectResponse(url=f"/admin/batches/{batch_id}", status_code=303)
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Students                                                                      #
# --------------------------------------------------------------------------- #

@router.get("/students", response_class=HTMLResponse)
async def admin_students_list(request: Request):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()

        from app.models.batch_enrollment import BatchEnrollment
        from app.models.batch import Batch

        all_students = get_all_students(db)
        student_items = []
        for student in all_students:
            enrollment = (
                db.query(BatchEnrollment)
                .filter(BatchEnrollment.student_id == student.id)
                .first()
            )
            batch = None
            if enrollment:
                batch = db.query(Batch).filter(Batch.id == enrollment.batch_id).first()
            student_items.append({"student": student, "batch": batch})

        return templates.TemplateResponse(
            request,
            "admin/students_list.html",
            {"admin": admin, "students": student_items},
        )
    finally:
        db.close()


@router.get("/students/{student_id}", response_class=HTMLResponse)
async def admin_student_detail(request: Request, student_id: str):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        student = get_student_by_id(db, student_id)
        if not student:
            return RedirectResponse(url="/admin/students", status_code=302)

        from app.models.assignment_submission import AssignmentSubmission
        from app.models.evaluation_review import EvaluationReview

        submissions_raw = (
            db.query(AssignmentSubmission)
            .filter(AssignmentSubmission.student_id == student_id)
            .all()
        )

        batch = get_student_batch(db, student_id)
        assignments = []
        if batch:
            assignments = get_batch_assignments(db, str(batch.id))

        sub_map = {str(s.assignment_id): s for s in submissions_raw}
        items = []
        for assignment in assignments:
            sub = sub_map.get(str(assignment.id))
            review = None
            if sub:
                review = (
                    db.query(EvaluationReview)
                    .filter(EvaluationReview.submission_id == sub.id)
                    .first()
                )
            items.append({"assignment": assignment, "submission": sub, "review": review})

        return templates.TemplateResponse(
            request,
            "admin/student_detail.html",
            {"admin": admin, "student": student, "submissions": items},
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Assignment submissions view                                                   #
# --------------------------------------------------------------------------- #

@router.get("/assignments/{assignment_id}/submissions", response_class=HTMLResponse)
async def admin_assignment_submissions(request: Request, assignment_id: str):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        assignment = get_assignment_by_id(db, assignment_id)
        if not assignment:
            return RedirectResponse(url="/admin/batches", status_code=302)

        from app.models.assignment_submission import AssignmentSubmission
        from app.models.evaluation_review import EvaluationReview
        from app.models.student import Student

        submissions_raw = (
            db.query(AssignmentSubmission)
            .filter(AssignmentSubmission.assignment_id == assignment_id)
            .all()
        )
        items = []
        for sub in submissions_raw:
            student = db.query(Student).filter(Student.id == sub.student_id).first()
            review = (
                db.query(EvaluationReview).filter(EvaluationReview.submission_id == sub.id).first()
            )
            items.append({"submission": sub, "student": student, "review": review})

        return templates.TemplateResponse(
            request,
            "admin/assignment_submissions.html",
            {"admin": admin, "assignment": assignment, "submissions": items},
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Submission detail                                                             #
# --------------------------------------------------------------------------- #

@router.get("/submissions/{submission_id}", response_class=HTMLResponse)
async def admin_submission_detail(request: Request, submission_id: str):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        submission, review = get_submission_with_review(db, submission_id)
        if not submission:
            return RedirectResponse(url="/admin/dashboard", status_code=302)

        from app.models.student import Student
        from app.models.assignment import Assignment

        student = db.query(Student).filter(Student.id == submission.student_id).first()
        assignment = db.query(Assignment).filter(Assignment.id == submission.assignment_id).first()

        return templates.TemplateResponse(
            request,
            "admin/submission_detail.html",
            {
                "admin": admin,
                "submission": submission,
                "review": review,
                "student": student,
                "assignment": assignment,
            },
        )
    finally:
        db.close()


@router.post("/submissions/{submission_id}/re-evaluate")
async def admin_submission_re_evaluate(request: Request, submission_id: str):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        submission, _ = get_submission_with_review(db, submission_id)
        if not submission:
            return RedirectResponse(url="/admin/dashboard", status_code=302)

        from app.models.base import SubmissionStatus

        submission.status = SubmissionStatus.processing
        submission.error_message = None
        db.commit()

        try:
            import threading
            from app.tasks.evaluation_tasks import process_submission_review
            t = threading.Thread(target=process_submission_review, args=(str(submission.id),), daemon=True)
            t.start()
        except Exception:
            logger.warning("Could not trigger re-evaluation for %s", submission_id)

        return RedirectResponse(url=f"/admin/submissions/{submission_id}", status_code=303)
    finally:
        db.close()


@router.post("/submissions/{submission_id}/send-email")
async def admin_submission_send_email(request: Request, submission_id: str):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        submission, review = get_submission_with_review(db, submission_id)
        if not submission or not review:
            return RedirectResponse(url=f"/admin/submissions/{submission_id}", status_code=302)
        try:
            from app.services.email_service import send_result_email
            from app.models.student import Student
            from app.models.assignment import Assignment
            from app.core.constants import WEEK_PROJECT_TYPES
            from app.core.config import settings

            student = db.query(Student).filter(Student.id == submission.student_id).first()
            assignment = db.query(Assignment).filter(Assignment.id == submission.assignment_id).first()
            if student and assignment:
                send_result_email(
                    db=db,
                    student_name=student.full_name,
                    student_email=student.email,
                    week_number=assignment.week_number,
                    project_type=WEEK_PROJECT_TYPES.get(assignment.week_number, "Project"),
                    score=float(review.score),
                    roast_text=review.roast_text,
                    what_worked=review.what_worked or [],
                    what_must_die=review.what_must_die or [],
                    next_mission=review.next_mission or "",
                    result_url=f"{settings.BASE_URL}/student/submissions/{submission.id}",
                    student_id=str(student.id),
                    submission_id=str(submission.id),
                    assignment_id=str(assignment.id),
                )
        except Exception:
            logger.warning("Resend email failed for submission %s", submission_id)

        return RedirectResponse(url=f"/admin/submissions/{submission_id}", status_code=303)
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Analytics                                                                     #
# --------------------------------------------------------------------------- #

@router.get("/analytics", response_class=HTMLResponse)
async def admin_analytics(request: Request):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        stats = get_dashboard_stats(db)
        return templates.TemplateResponse(
            request, "admin/analytics.html", {"admin": admin, "stats": stats}
        )
    finally:
        db.close()


# --------------------------------------------------------------------------- #
# Email logs                                                                    #
# --------------------------------------------------------------------------- #

@router.get("/email-logs", response_class=HTMLResponse)
async def admin_email_logs(request: Request):
    db: Session = next(get_db())
    try:
        admin = _get_admin_from_cookie(request, db)
        if not admin:
            return _redirect_login()
        logs = db.query(EmailLog).order_by(EmailLog.created_at.desc()).limit(200).all()
        return templates.TemplateResponse(
            request, "admin/email_logs.html", {"admin": admin, "logs": logs}
        )
    finally:
        db.close()
