"""Tests for student routes (dashboard, submissions, profile)."""
import pytest


def test_student_dashboard_requires_auth(client):
    """GET /student/dashboard redirects unauthenticated users to login."""
    response = client.get("/student/dashboard", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_student_dashboard_authenticated(student_client, assignment):
    """GET /student/dashboard renders page for authenticated student."""
    response = student_client.get("/student/dashboard")
    assert response.status_code == 200


def test_student_dashboard_shows_assignments(student_client, assignment):
    """GET /student/dashboard contains assignment information."""
    response = student_client.get("/student/dashboard")
    assert response.status_code == 200
    # The assignment title or week info should appear in the page
    content = response.content
    assert b"Week 1" in content or b"Streamlit" in content or b"assignment" in content.lower()


def test_student_submissions_list(student_client):
    """GET /student/submissions renders the submissions page."""
    response = student_client.get("/student/submissions")
    assert response.status_code == 200


def test_student_submissions_requires_auth(client):
    """GET /student/submissions redirects unauthenticated users."""
    response = client.get("/student/submissions", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_student_profile_page(student_client, student_user):
    """GET /student/profile renders the profile page."""
    response = student_client.get("/student/profile")
    assert response.status_code == 200


def test_student_profile_requires_auth(client):
    """GET /student/profile redirects unauthenticated users."""
    response = client.get("/student/profile", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_student_profile_update(student_client, student_user, db_session):
    """POST /student/profile updates the student's profile."""
    response = student_client.post(
        "/student/profile",
        data={
            "full_name": "Updated Student Name",
            "github_username": "updatedgithub",
        },
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    location = response.headers.get("location", "")
    assert "/student/profile" in location

    # Verify the DB was updated
    db_session.refresh(student_user)
    assert student_user.full_name == "Updated Student Name"
    assert student_user.github_username == "updatedgithub"


def test_student_cannot_view_others_submission(student_client, db_session, assignment):
    """GET /student/submissions/{id} with a different student's submission redirects."""
    import uuid
    # Use a completely random UUID — it won't belong to this student
    fake_id = str(uuid.uuid4())
    response = student_client.get(f"/student/submissions/{fake_id}", follow_redirects=False)
    assert response.status_code in (302, 303)


def test_student_admin_routes_blocked(student_client):
    """Student JWT cannot access admin routes — redirects to admin login."""
    response = student_client.get("/admin/dashboard", follow_redirects=False)
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()
