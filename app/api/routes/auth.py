import logging

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import create_access_token
from app.services.auth_service import authenticate_admin, authenticate_student
from app.services.student_service import create_student

router = APIRouter()
pages_router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
logger = logging.getLogger("app.api")


# --------------------------------------------------------------------------- #
# Router A: mounted at /auth by main.py                                         #
# --------------------------------------------------------------------------- #

@router.post("/admin/login")
async def admin_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    db: Session = next(get_db())
    try:
        admin = authenticate_admin(db, email, password)
        if not admin:
            return templates.TemplateResponse(
                request,
                "auth/admin_login.html",
                {"error": "Invalid email or password"},
                status_code=400,
            )
        token = create_access_token({"sub": str(admin.id), "role": "admin"})
        response = RedirectResponse(url="/admin/dashboard", status_code=303)
        response.set_cookie(
            key="access_token",
            value=token,
            httponly=True,
            max_age=86400,
            samesite="lax",
            secure=False,
        )
        return response
    finally:
        db.close()


@router.post("/student/login")
async def student_login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):
    db: Session = next(get_db())
    try:
        student = authenticate_student(db, email, password)
        if not student:
            return templates.TemplateResponse(
                request,
                "auth/student_login.html",
                {"error": "Invalid email or password"},
                status_code=400,
            )
        token = create_access_token({"sub": str(student.id), "role": "student"})
        response = RedirectResponse(url="/student/dashboard", status_code=303)
        response.set_cookie(
            key="access_token",
            value=token,
            httponly=True,
            max_age=86400,
            samesite="lax",
            secure=False,
        )
        return response
    finally:
        db.close()


@router.post("/student/register")
async def student_register(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    batch_number: str = Form(...),
    github_username: str = Form(""),
):
    db: Session = next(get_db())
    try:
        try:
            student, batch = create_student(
                db=db,
                full_name=full_name.strip(),
                email=email.strip().lower(),
                password=password,
                github_username=github_username.strip() or None,
                batch_number=batch_number.strip().upper(),
            )
        except ValueError as exc:
            return templates.TemplateResponse(
                request,
                "auth/register.html",
                {"error": str(exc)},
                status_code=400,
            )

        try:
            from app.services.email_service import send_registration_email  # type: ignore
            from app.core.config import settings
            send_registration_email(
                db=db,
                student_name=student.full_name,
                student_email=student.email,
                batch_number=batch.batch_number,
                login_url=f"{settings.BASE_URL}/student/login",
                student_id=str(student.id),
            )
        except Exception:
            logger.warning("Registration email failed for %s (non-blocking)", email)

        return RedirectResponse(url="/student/login?registered=1", status_code=303)
    finally:
        db.close()


@router.get("/logout")
async def logout():
    response = RedirectResponse(url="/", status_code=302)
    response.delete_cookie(key="access_token")
    return response


# --------------------------------------------------------------------------- #
# Router B: bare GET pages, mounted WITHOUT prefix in main.py                  #
# --------------------------------------------------------------------------- #

@pages_router.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    return templates.TemplateResponse(request, "auth/admin_login.html", {})


@pages_router.get("/student/login", response_class=HTMLResponse)
async def student_login_page(request: Request):
    registered = request.query_params.get("registered")
    success = "Registration successful! Please log in." if registered else None
    return templates.TemplateResponse(request, "auth/student_login.html", {"success": success})


@pages_router.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse(request, "auth/register.html", {})
