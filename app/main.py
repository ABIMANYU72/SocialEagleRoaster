import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.core.logging import setup_logging
from app.models.base import Base
from app.api.routes.health import router as health_router

setup_logging(settings.LOG_LEVEL)
logger = logging.getLogger("app.main")


def seed_admin() -> None:
    from app.core.security import hash_password
    from app.models.admin_user import AdminUser

    db = SessionLocal()
    try:
        existing = db.query(AdminUser).filter(AdminUser.email == settings.ADMIN_DEFAULT_EMAIL).first()
        if not existing:
            admin = AdminUser(
                email=settings.ADMIN_DEFAULT_EMAIL,
                hashed_password=hash_password(settings.ADMIN_DEFAULT_PASSWORD),
                full_name=settings.ADMIN_DEFAULT_NAME,
                is_active=True,
            )
            db.add(admin)
            db.commit()
            logger.info("Default admin user seeded: %s", settings.ADMIN_DEFAULT_EMAIL)
        else:
            logger.info("Admin user already exists: %s", settings.ADMIN_DEFAULT_EMAIL)
    except Exception as exc:
        logger.error("Failed to seed admin: %s", exc)
        db.rollback()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[type-arg]
    logger.info("Starting %s", settings.APP_NAME)
    # Import all models so Base.metadata knows about them before create_all
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    seed_admin()

    if settings.SCHEDULER_ENABLED:
        try:
            from app.tasks.scheduler import start_scheduler

            start_scheduler()
            logger.info("Scheduler started")
        except Exception as exc:
            logger.warning("Scheduler could not start: %s", exc)

    yield

    logger.info("Shutting down %s", settings.APP_NAME)
    try:
        from app.tasks.scheduler import stop_scheduler

        stop_scheduler()
    except Exception:
        pass


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-powered roast-style code evaluation for AI learners",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(SessionMiddleware, secret_key=settings.SECRET_KEY)

# Ensure static directory exists before mounting
os.makedirs("app/static", exist_ok=True)
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Include core routers
app.include_router(health_router)

# Lazy-import and include module routers (filled in Phase 2)
try:
    from app.api.routes.auth import router as auth_router, pages_router as auth_pages_router

    # pages_router: bare GET pages at /admin/login, /student/login, /register
    app.include_router(auth_pages_router, tags=["auth-pages"])
    # router: POST login/register/logout endpoints under /auth/*
    app.include_router(auth_router, prefix="/auth", tags=["auth"])
except ImportError:
    pass

try:
    from app.api.routes.admin import router as admin_router

    app.include_router(admin_router, prefix="/admin", tags=["admin"])
except ImportError:
    pass

try:
    from app.api.routes.student import router as student_router

    app.include_router(student_router, prefix="/student", tags=["student"])
except ImportError:
    pass

try:
    from app.api.routes.submissions import router as submissions_router

    app.include_router(submissions_router, tags=["submissions"])
except ImportError:
    pass

templates = Jinja2Templates(directory="app/templates")


@app.get("/", response_class=HTMLResponse)
async def root(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "index.html", {"app_name": settings.APP_NAME}
    )
