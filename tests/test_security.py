"""Tests for JWT and password security utilities."""
import pytest


def test_jwt_token_creation_and_decode():
    """create_access_token produces a token that decode_access_token can verify."""
    from app.core.security import create_access_token, decode_access_token

    payload = {"sub": "test-id-123", "role": "admin"}
    token = create_access_token(payload)
    assert token is not None
    assert isinstance(token, str)
    assert len(token) > 20

    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded["sub"] == "test-id-123"
    assert decoded["role"] == "admin"


def test_jwt_invalid_token():
    """decode_access_token returns None for a malformed token."""
    from app.core.security import decode_access_token

    assert decode_access_token("not.a.valid.token") is None
    assert decode_access_token("") is None
    assert decode_access_token("eyJhbGciOiJIUzI1NiJ9.garbage.garbage") is None


def test_jwt_tampered_token():
    """decode_access_token returns None if the token has been tampered with."""
    from app.core.security import create_access_token, decode_access_token

    token = create_access_token({"sub": "user-1", "role": "admin"})
    # Flip a character in the signature section
    parts = token.split(".")
    tampered = parts[0] + "." + parts[1] + "." + parts[2][:-3] + "xxx"
    assert decode_access_token(tampered) is None


def test_jwt_contains_expiry():
    """Decoded token should contain an 'exp' claim."""
    from app.core.security import create_access_token, decode_access_token

    token = create_access_token({"sub": "user-1", "role": "student"})
    decoded = decode_access_token(token)
    assert "exp" in decoded


def test_password_hashing():
    """hash_password produces a bcrypt hash that verify_password validates."""
    from app.core.security import hash_password, verify_password

    password = "TestPassword123!"
    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$2b$") or hashed.startswith("$2a$")  # bcrypt prefix
    assert verify_password(password, hashed) is True


def test_wrong_password_fails_verification():
    """verify_password returns False for the wrong plain-text password."""
    from app.core.security import hash_password, verify_password

    hashed = hash_password("CorrectPassword!")
    assert verify_password("WrongPassword", hashed) is False
    assert verify_password("", hashed) is False


def test_student_cannot_access_admin_routes(student_client):
    """A student JWT cannot access admin-only pages — must redirect to admin login."""
    response = student_client.get("/admin/dashboard", follow_redirects=False)
    assert response.status_code in (302, 303)
    location = response.headers.get("location", "")
    assert "login" in location.lower()


def test_unauthenticated_admin_routes_redirect(client):
    """All admin routes redirect unauthenticated requests to /admin/login."""
    protected_routes = [
        "/admin/dashboard",
        "/admin/students",
        "/admin/analytics",
        "/admin/email-logs",
        "/admin/batches",
    ]
    for route in protected_routes:
        response = client.get(route, follow_redirects=False)
        assert response.status_code in (302, 303), (
            f"{route} should redirect unauthenticated users, got {response.status_code}"
        )
        location = response.headers.get("location", "")
        assert "login" in location.lower(), (
            f"{route} should redirect to login page, got location={location!r}"
        )


def test_unauthenticated_student_routes_redirect(client):
    """All student routes redirect unauthenticated requests to /student/login."""
    protected_routes = [
        "/student/dashboard",
        "/student/submissions",
        "/student/profile",
    ]
    for route in protected_routes:
        response = client.get(route, follow_redirects=False)
        assert response.status_code in (302, 303), (
            f"{route} should redirect unauthenticated users, got {response.status_code}"
        )
        location = response.headers.get("location", "")
        assert "login" in location.lower(), (
            f"{route} should redirect to login page, got location={location!r}"
        )


def test_admin_token_has_correct_role():
    """Admin tokens carry role='admin' in the payload."""
    from app.core.security import create_access_token, decode_access_token

    token = create_access_token({"sub": "admin-id-999", "role": "admin"})
    decoded = decode_access_token(token)
    assert decoded["role"] == "admin"


def test_student_token_has_correct_role():
    """Student tokens carry role='student' in the payload."""
    from app.core.security import create_access_token, decode_access_token

    token = create_access_token({"sub": "student-id-888", "role": "student"})
    decoded = decode_access_token(token)
    assert decoded["role"] == "student"
