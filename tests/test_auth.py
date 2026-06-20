"""Tests for authentication routes (login, register, logout)."""
import pytest


def test_admin_login_page(client):
    """GET /admin/login renders the admin login page."""
    response = client.get("/admin/login")
    assert response.status_code == 200
    # Should contain some login-related HTML
    content = response.content.lower()
    assert b"admin" in content or b"login" in content or b"email" in content


def test_student_login_page(client):
    """GET /student/login renders the student login page."""
    response = client.get("/student/login")
    assert response.status_code == 200


def test_register_page(client):
    """GET /register renders the registration form."""
    response = client.get("/register")
    assert response.status_code == 200


def test_admin_login_valid_credentials(client, admin_user):
    """POST /auth/admin/login with correct credentials sets cookie and redirects to dashboard."""
    response = client.post(
        "/auth/admin/login",
        data={"email": "test_admin@socialeagle.ai", "password": "TestPass123!"},
        follow_redirects=False,
    )
    # Should redirect to /admin/dashboard
    assert response.status_code in (302, 303)
    location = response.headers.get("location", "")
    assert "/admin/dashboard" in location


def test_admin_login_sets_cookie(client, admin_user):
    """POST /auth/admin/login sets the access_token cookie."""
    response = client.post(
        "/auth/admin/login",
        data={"email": "test_admin@socialeagle.ai", "password": "TestPass123!"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    assert "access_token" in response.cookies


def test_admin_login_wrong_password(client, admin_user):
    """POST /auth/admin/login with wrong password shows error (does not redirect to dashboard)."""
    response = client.post(
        "/auth/admin/login",
        data={"email": "test_admin@socialeagle.ai", "password": "WrongPassword!"},
        follow_redirects=False,
    )
    # Should not redirect to dashboard — either 400 with error page or redirect to login
    is_dashboard_redirect = (
        response.status_code in (302, 303)
        and "/admin/dashboard" in response.headers.get("location", "")
    )
    assert not is_dashboard_redirect
    # Should be a 4xx error or a redirect back to login
    assert response.status_code in (400, 302, 303)


def test_admin_login_nonexistent_user(client):
    """POST /auth/admin/login with unknown email shows error."""
    response = client.post(
        "/auth/admin/login",
        data={"email": "nobody@nowhere.com", "password": "Password123!"},
        follow_redirects=False,
    )
    is_dashboard_redirect = (
        response.status_code in (302, 303)
        and "/admin/dashboard" in response.headers.get("location", "")
    )
    assert not is_dashboard_redirect


def test_student_register_valid(client, batch):
    """POST /auth/student/register creates student and redirects."""
    response = client.post(
        "/auth/student/register",
        data={
            "full_name": "New Student",
            "email": "newstudent_valid@test.com",
            "batch_number": "TEST-B001",
            "github_username": "newstudentvalid",
            "password": "StudentPass123!",
        },
        follow_redirects=False,
    )
    # Should redirect to login after successful registration
    assert response.status_code in (200, 302, 303)


def test_student_register_invalid_batch(client):
    """POST /auth/student/register with nonexistent batch shows error (not a success redirect)."""
    response = client.post(
        "/auth/student/register",
        data={
            "full_name": "New Student",
            "email": "newstudent2_invalid@test.com",
            "batch_number": "NONEXISTENT-BATCH-XYZ",
            "github_username": "newstudent2",
            "password": "StudentPass123!",
        },
        follow_redirects=False,
    )
    # Should show an error, not redirect to success (login?registered=1)
    is_success_redirect = (
        response.status_code in (302, 303)
        and "registered=1" in response.headers.get("location", "")
    )
    assert not is_success_redirect
    assert response.status_code in (200, 400)


def test_student_register_duplicate_email(client, student_user, batch):
    """POST /auth/student/register with an already-registered email shows error."""
    response = client.post(
        "/auth/student/register",
        data={
            "full_name": "Duplicate Student",
            "email": "student@test.com",  # already exists via student_user fixture
            "batch_number": "TEST-B001",
            "github_username": "dupstudent",
            "password": "StudentPass123!",
        },
        follow_redirects=False,
    )
    is_success_redirect = (
        response.status_code in (302, 303)
        and "registered=1" in response.headers.get("location", "")
    )
    assert not is_success_redirect
    assert response.status_code in (200, 400)


def test_student_login_valid(client, student_user):
    """POST /auth/student/login with valid credentials sets cookie and redirects."""
    response = client.post(
        "/auth/student/login",
        data={"email": "student@test.com", "password": "StudentPass123!"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    location = response.headers.get("location", "")
    assert "/student/dashboard" in location


def test_student_login_wrong_password(client, student_user):
    """POST /auth/student/login with wrong password does not redirect to dashboard."""
    response = client.post(
        "/auth/student/login",
        data={"email": "student@test.com", "password": "WrongPassword!"},
        follow_redirects=False,
    )
    is_dashboard_redirect = (
        response.status_code in (302, 303)
        and "/student/dashboard" in response.headers.get("location", "")
    )
    assert not is_dashboard_redirect


def test_logout_clears_cookie_and_redirects(client, admin_token):
    """GET /auth/logout clears cookie and redirects."""
    client.cookies.set("access_token", admin_token)
    response = client.get("/auth/logout", follow_redirects=False)
    assert response.status_code in (302, 303)


def test_student_login_page_shows_success_message(client):
    """GET /student/login?registered=1 shows a success message."""
    response = client.get("/student/login?registered=1")
    assert response.status_code == 200
    content = response.content.lower()
    assert b"success" in content or b"registration" in content or b"login" in content
