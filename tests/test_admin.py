"""Tests for admin routes (dashboard, batches, students, analytics, email logs)."""
import pytest


def test_admin_dashboard_requires_auth(client):
    """GET /admin/dashboard redirects to login if no cookie is present."""
    response = client.get("/admin/dashboard", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_admin_dashboard_authenticated(admin_client):
    """GET /admin/dashboard renders page for authenticated admin."""
    response = admin_client.get("/admin/dashboard")
    assert response.status_code == 200


def test_admin_batches_requires_auth(client):
    """GET /admin/batches redirects unauthenticated users to login."""
    response = client.get("/admin/batches", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_admin_batches_authenticated(admin_client):
    """GET /admin/batches renders the batches page for authenticated admin."""
    response = admin_client.get("/admin/batches")
    assert response.status_code == 200


def test_create_batch_page_requires_auth(client):
    """GET /admin/batches/create redirects unauthenticated users."""
    response = client.get("/admin/batches/create", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_create_batch_page(admin_client):
    """GET /admin/batches/create renders the batch creation form."""
    response = admin_client.get("/admin/batches/create")
    assert response.status_code == 200


def test_create_batch(admin_client, db_session):
    """POST /admin/batches creates a new batch and redirects."""
    response = admin_client.post(
        "/admin/batches",
        data={"batch_number": "B-NEW-001", "batch_name": "New Test Batch"},
        follow_redirects=False,
    )
    # Should redirect to batch detail page
    assert response.status_code in (302, 303)

    # Verify the batch was persisted
    from app.models.batch import Batch
    batch = db_session.query(Batch).filter(Batch.batch_number == "B-NEW-001").first()
    assert batch is not None
    assert batch.batch_name == "New Test Batch"


def test_create_batch_requires_auth(client):
    """POST /admin/batches without auth redirects to login."""
    response = client.post(
        "/admin/batches",
        data={"batch_number": "B-UNAUTH-001", "batch_name": "Unauth Batch"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_batch_detail(admin_client, batch):
    """GET /admin/batches/{id} renders the batch detail page."""
    response = admin_client.get(f"/admin/batches/{batch.id}")
    assert response.status_code == 200


def test_batch_detail_unknown_id(admin_client):
    """GET /admin/batches/{unknown_id} redirects back to batches list."""
    import uuid
    response = admin_client.get(f"/admin/batches/{uuid.uuid4()}", follow_redirects=False)
    assert response.status_code in (302, 303)


def test_assignment_create_page(admin_client, batch):
    """GET /admin/batches/{id}/assignments/create renders the assignment form."""
    response = admin_client.get(f"/admin/batches/{batch.id}/assignments/create")
    assert response.status_code == 200


def test_create_assignment(admin_client, batch, db_session):
    """POST /admin/batches/{id}/assignments creates an assignment and redirects."""
    response = admin_client.post(
        f"/admin/batches/{batch.id}/assignments",
        data={
            "week_number": "2",
            "title": "Week 2 GenAI App",
            "domain": "GenAI",
            "description": "Build a GenAI application",
            "deadline": "2026-12-31T23:59",
        },
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)

    from app.models.assignment import Assignment
    a = db_session.query(Assignment).filter(
        Assignment.batch_id == batch.id,
        Assignment.week_number == 2,
    ).first()
    assert a is not None
    assert a.title == "Week 2 GenAI App"


def test_create_assignment_invalid_deadline(admin_client, batch):
    """POST /admin/batches/{id}/assignments with bad deadline returns error."""
    response = admin_client.post(
        f"/admin/batches/{batch.id}/assignments",
        data={
            "week_number": "3",
            "title": "Bad Deadline Assignment",
            "domain": "Data",
            "description": "",
            "deadline": "not-a-date",
        },
        follow_redirects=False,
    )
    # Should show error (400) not redirect to batch
    assert response.status_code in (400, 422)


def test_admin_students_list(admin_client, student_user):
    """GET /admin/students lists all students and contains the test student."""
    response = admin_client.get("/admin/students")
    assert response.status_code == 200
    content = response.content
    assert (
        student_user.email.encode() in content
        or student_user.full_name.encode() in content
    )


def test_admin_students_list_requires_auth(client):
    """GET /admin/students redirects unauthenticated users."""
    response = client.get("/admin/students", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_admin_student_detail(admin_client, student_user):
    """GET /admin/students/{id} shows the student detail page."""
    response = admin_client.get(f"/admin/students/{student_user.id}")
    assert response.status_code == 200


def test_admin_student_detail_unknown(admin_client):
    """GET /admin/students/{unknown_id} redirects to students list."""
    import uuid
    response = admin_client.get(f"/admin/students/{uuid.uuid4()}", follow_redirects=False)
    assert response.status_code in (302, 303)


def test_admin_analytics(admin_client):
    """GET /admin/analytics renders the analytics page."""
    response = admin_client.get("/admin/analytics")
    assert response.status_code == 200


def test_admin_analytics_requires_auth(client):
    """GET /admin/analytics redirects unauthenticated users."""
    response = client.get("/admin/analytics", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_admin_email_logs(admin_client):
    """GET /admin/email-logs renders the email logs page."""
    response = admin_client.get("/admin/email-logs")
    assert response.status_code == 200


def test_admin_email_logs_requires_auth(client):
    """GET /admin/email-logs redirects unauthenticated users."""
    response = client.get("/admin/email-logs", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()
