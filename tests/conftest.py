import os
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, String
from sqlalchemy.orm import sessionmaker
from sqlalchemy.types import TypeDecorator, CHAR
import uuid as _uuid_module

# ---------------------------------------------------------------------------
# SQLite UUID compatibility shim
#
# The production models use `sqlalchemy.dialects.postgresql.UUID(as_uuid=True)`.
# SQLite does not have a native UUID type. We monkey-patch the postgresql UUID
# class so it acts like a CHAR(36) column in SQLite, transparently converting
# Python uuid.UUID objects to/from strings.
# ---------------------------------------------------------------------------

class _SQLiteCompatUUID(TypeDecorator):
    """Store UUIDs as CHAR(36) strings; coerce Python uuid.UUID on the way in/out."""
    impl = CHAR(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if isinstance(value, _uuid_module.UUID):
            return str(value)
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if isinstance(value, _uuid_module.UUID):
            return value
        return _uuid_module.UUID(str(value))


# Patch sqlalchemy.dialects.postgresql.UUID before any app model is imported
import sqlalchemy.dialects.postgresql as _pg_dialect
_original_uuid = _pg_dialect.UUID

class _PatchedUUID(_SQLiteCompatUUID):
    """Replacement for postgresql.UUID that is SQLite-safe."""
    def __init__(self, as_uuid=False, **kwargs):
        super().__init__(**kwargs)
        self.as_uuid = as_uuid

_pg_dialect.UUID = _PatchedUUID

# Also patch the import path used by models: from sqlalchemy.dialects.postgresql import UUID
import sqlalchemy.dialects.postgresql.base as _pg_base
_pg_base.UUID = _PatchedUUID

# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite:///./test_social_eagle.db"

# Import Base AFTER the UUID patch is in place
from app.models.base import Base  # noqa: E402


@pytest.fixture(scope="session")
def test_engine():
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
    )

    # Enable FK enforcement in SQLite
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    # Import all models so Base.metadata sees them
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("test_social_eagle.db"):
        os.remove("test_social_eagle.db")


@pytest.fixture(scope="function")
def db_session(test_engine):
    TestingSession = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)
    session = TestingSession()
    yield session
    session.rollback()
    session.close()


class _NoCloseSession:
    """
    Thin wrapper around a SQLAlchemy Session that makes `close()` a no-op.

    Routes call `db.close()` in their `finally` blocks after pulling the session
    from `next(get_db())`. If we let that close our test session, subsequent
    fixture teardown queries and assertions will fail. This wrapper preserves
    the full session interface while silently ignoring `close()` calls.
    """

    def __init__(self, session):
        self._session = session

    def close(self):
        pass  # intentional no-op

    def __getattr__(self, name):
        return getattr(self._session, name)


@pytest.fixture(scope="function")
def client(db_session):
    """
    HTTP test client with DB session injected.

    Routes in this project call `next(get_db())` directly (bypassing FastAPI DI),
    so we must patch the `get_db` function in each router module to yield a
    wrapped session that ignores `close()`, AND also override the FastAPI
    dependency for routes that use `Depends(get_db)`.
    """
    from app.main import app
    from app.core.database import get_db

    wrapped = _NoCloseSession(db_session)

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    def fake_get_db():
        """Generator that yields the wrapped session (so next() works)."""
        yield wrapped

    # Patch FastAPI dependency (used by /health and any future DI routes)
    app.dependency_overrides[get_db] = override_get_db

    with patch("app.api.routes.auth.get_db", side_effect=fake_get_db):
        with patch("app.api.routes.admin.get_db", side_effect=fake_get_db):
            with patch("app.api.routes.student.get_db", side_effect=fake_get_db):
                with patch("app.api.routes.submissions.get_db", side_effect=fake_get_db):
                    with TestClient(app, raise_server_exceptions=False) as c:
                        yield c

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def admin_user(db_session):
    from app.models.admin_user import AdminUser
    from app.core.security import hash_password

    # Remove if already exists from a previous failed test
    existing = db_session.query(AdminUser).filter(
        AdminUser.email == "test_admin@socialeagle.ai"
    ).first()
    if existing:
        return existing

    admin = AdminUser(
        email="test_admin@socialeagle.ai",
        hashed_password=hash_password("TestPass123!"),
        full_name="Test Admin",
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


@pytest.fixture
def admin_token(admin_user):
    from app.core.security import create_access_token
    return create_access_token({"sub": str(admin_user.id), "role": "admin"})


@pytest.fixture
def admin_client(client, admin_token):
    client.cookies.set("access_token", admin_token)
    return client


@pytest.fixture
def batch(db_session, admin_user):
    from app.models.batch import Batch

    existing = db_session.query(Batch).filter(
        Batch.batch_number == "TEST-B001"
    ).first()
    if existing:
        return existing

    b = Batch(
        batch_number="TEST-B001",
        batch_name="Test Batch",
        is_active=True,
        created_by_admin_id=admin_user.id,
    )
    db_session.add(b)
    db_session.commit()
    db_session.refresh(b)
    return b


@pytest.fixture
def student_user(db_session, batch):
    from app.models.student import Student
    from app.models.batch_enrollment import BatchEnrollment
    from app.core.security import hash_password

    existing = db_session.query(Student).filter(
        Student.email == "student@test.com"
    ).first()
    if existing:
        return existing

    s = Student(
        full_name="Test Student",
        email="student@test.com",
        hashed_password=hash_password("StudentPass123!"),
        github_username="teststudent",
        is_active=True,
    )
    db_session.add(s)
    db_session.flush()
    enrollment = BatchEnrollment(batch_id=batch.id, student_id=s.id)
    db_session.add(enrollment)
    db_session.commit()
    db_session.refresh(s)
    return s


@pytest.fixture
def student_token(student_user):
    from app.core.security import create_access_token
    return create_access_token({"sub": str(student_user.id), "role": "student"})


@pytest.fixture
def student_client(client, student_token):
    client.cookies.set("access_token", student_token)
    return client


@pytest.fixture
def assignment(db_session, batch, admin_user):
    from app.models.assignment import Assignment
    from app.models.base import AssignmentStatus
    from datetime import datetime, timedelta, timezone

    existing = db_session.query(Assignment).filter(
        Assignment.batch_id == batch.id,
        Assignment.week_number == 1,
    ).first()
    if existing:
        return existing

    a = Assignment(
        batch_id=batch.id,
        week_number=1,
        title="Week 1 Streamlit Project",
        domain="Data Science",
        description="Build a Streamlit app",
        deadline=datetime.now(timezone.utc) + timedelta(days=7),
        status=AssignmentStatus.published,
        created_by_admin_id=admin_user.id,
    )
    db_session.add(a)
    db_session.commit()
    db_session.refresh(a)
    return a
