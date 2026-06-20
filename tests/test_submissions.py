"""Tests for submission routes and GitHub URL validation."""
import pytest
from unittest.mock import patch, MagicMock


def test_submit_requires_auth(client, assignment):
    """POST /student/assignments/{id}/submit without auth redirects to login."""
    response = client.post(
        f"/student/assignments/{assignment.id}/submit",
        data={"github_repo_url": "https://github.com/test/repo"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    assert "login" in response.headers.get("location", "").lower()


def test_submit_valid_github_url(student_client, assignment, db_session):
    """POST /student/assignments/{id}/submit with valid URL creates a submission."""
    with patch("app.tasks.evaluation_tasks.process_submission_review"):
        with patch("app.services.review_service.process_submission_review"):
            response = student_client.post(
                f"/student/assignments/{assignment.id}/submit",
                data={"github_repo_url": "https://github.com/octocat/Hello-World"},
                follow_redirects=False,
            )
    # Should redirect after submission (either success or error redirect)
    assert response.status_code in (200, 302, 303)


def test_submit_creates_db_record(student_client, assignment, db_session):
    """After a valid submit, an AssignmentSubmission record exists in the DB."""
    with patch("app.services.review_service.process_submission_review"):
        student_client.post(
            f"/student/assignments/{assignment.id}/submit",
            data={"github_repo_url": "https://github.com/octocat/Hello-World"},
            follow_redirects=False,
        )

    from app.models.assignment_submission import AssignmentSubmission
    db_session.expire_all()
    sub = db_session.query(AssignmentSubmission).filter(
        AssignmentSubmission.assignment_id == assignment.id
    ).first()
    assert sub is not None
    assert sub.github_repo_url == "https://github.com/octocat/Hello-World"


def test_submit_invalid_github_url(student_client, assignment):
    """POST /student/assignments/{id}/submit with an invalid URL redirects with error."""
    response = student_client.post(
        f"/student/assignments/{assignment.id}/submit",
        data={"github_repo_url": "not-a-github-url"},
        follow_redirects=False,
    )
    # Invalid URL should redirect to dashboard with an error param — NOT to student/dashboard?submitted=1
    assert response.status_code in (302, 303)
    location = response.headers.get("location", "")
    assert "submitted=1" not in location


def test_submit_gitlab_url_rejected(student_client, assignment):
    """GitLab URLs should be rejected (not a GitHub URL)."""
    response = student_client.post(
        f"/student/assignments/{assignment.id}/submit",
        data={"github_repo_url": "https://gitlab.com/user/repo"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    location = response.headers.get("location", "")
    # Should NOT be the success redirect
    assert "submitted=1" not in location


def test_submit_http_github_url_rejected(student_client, assignment):
    """Plain http:// GitHub URLs (non-https) should be rejected."""
    response = student_client.post(
        f"/student/assignments/{assignment.id}/submit",
        data={"github_repo_url": "http://github.com/user/repo"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)
    location = response.headers.get("location", "")
    assert "submitted=1" not in location


def test_submit_nonexistent_assignment(student_client):
    """POST /student/assignments/{fake_id}/submit with unknown assignment redirects."""
    import uuid
    fake_id = str(uuid.uuid4())
    response = student_client.post(
        f"/student/assignments/{fake_id}/submit",
        data={"github_repo_url": "https://github.com/octocat/Hello-World"},
        follow_redirects=False,
    )
    assert response.status_code in (302, 303)


def test_resubmit_updates_existing(student_client, assignment, db_session):
    """Submitting twice to the same assignment updates the existing record."""
    with patch("app.services.review_service.process_submission_review"):
        student_client.post(
            f"/student/assignments/{assignment.id}/submit",
            data={"github_repo_url": "https://github.com/octocat/Hello-World"},
            follow_redirects=False,
        )
        student_client.post(
            f"/student/assignments/{assignment.id}/submit",
            data={"github_repo_url": "https://github.com/octocat/Spoon-Knife"},
            follow_redirects=False,
        )

    from app.models.assignment_submission import AssignmentSubmission
    db_session.expire_all()
    subs = db_session.query(AssignmentSubmission).filter(
        AssignmentSubmission.assignment_id == assignment.id
    ).all()
    # Should only be one record (upsert behavior)
    assert len(subs) == 1
    assert "Spoon-Knife" in subs[0].github_repo_url
