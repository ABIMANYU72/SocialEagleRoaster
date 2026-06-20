"""Tests for service-layer functions (no HTTP, pure unit/integration tests)."""
import pytest
from unittest.mock import patch, MagicMock


# ---------------------------------------------------------------------------
# Submission service
# ---------------------------------------------------------------------------

def test_validate_github_url_valid():
    """Valid GitHub URLs pass validation."""
    from app.services.submission_service import validate_github_url

    assert validate_github_url("https://github.com/octocat/Hello-World") is True
    assert validate_github_url("https://github.com/user/repo") is True
    assert validate_github_url("https://github.com/user/repo/") is True
    assert validate_github_url("https://github.com/user-name/repo-name") is True
    assert validate_github_url("https://github.com/user_name/repo.name") is True


def test_validate_github_url_invalid():
    """Invalid or non-GitHub URLs fail validation."""
    from app.services.submission_service import validate_github_url

    assert validate_github_url("https://gitlab.com/user/repo") is False
    assert validate_github_url("not-a-url") is False
    assert validate_github_url("http://github.com/user/repo") is False
    assert validate_github_url("https://github.com/") is False
    assert validate_github_url("https://github.com/user") is False
    assert validate_github_url("") is False


# ---------------------------------------------------------------------------
# GitHub service
# ---------------------------------------------------------------------------

def test_parse_github_url_valid():
    """Valid GitHub URLs are parsed into (owner, repo) tuples."""
    from app.services.github_service import parse_github_url

    result = parse_github_url("https://github.com/octocat/Hello-World")
    assert result == ("octocat", "Hello-World")

    result = parse_github_url("https://github.com/user/repo/")
    assert result == ("user", "repo")

    result = parse_github_url("https://github.com/my-org/my-repo")
    assert result == ("my-org", "my-repo")


def test_parse_github_url_invalid():
    """Invalid URLs return None."""
    from app.services.github_service import parse_github_url

    assert parse_github_url("not-a-url") is None
    assert parse_github_url("https://gitlab.com/user/repo") is None
    assert parse_github_url("https://github.com/") is None


# ---------------------------------------------------------------------------
# Auth service
# ---------------------------------------------------------------------------

def test_authenticate_admin_valid(db_session, admin_user):
    """authenticate_admin returns the admin for correct credentials."""
    from app.services.auth_service import authenticate_admin

    result = authenticate_admin(db_session, "test_admin@socialeagle.ai", "TestPass123!")
    assert result is not None
    assert result.email == "test_admin@socialeagle.ai"


def test_authenticate_admin_wrong_password(db_session, admin_user):
    """authenticate_admin returns None for a wrong password."""
    from app.services.auth_service import authenticate_admin

    result = authenticate_admin(db_session, "test_admin@socialeagle.ai", "WrongPassword!")
    assert result is None


def test_authenticate_admin_nonexistent(db_session):
    """authenticate_admin returns None for an unknown email."""
    from app.services.auth_service import authenticate_admin

    result = authenticate_admin(db_session, "nobody@nowhere.com", "Password123!")
    assert result is None


def test_authenticate_student_valid(db_session, student_user):
    """authenticate_student returns the student for correct credentials."""
    from app.services.auth_service import authenticate_student

    result = authenticate_student(db_session, "student@test.com", "StudentPass123!")
    assert result is not None
    assert result.email == "student@test.com"


def test_authenticate_student_wrong_password(db_session, student_user):
    """authenticate_student returns None for a wrong password."""
    from app.services.auth_service import authenticate_student

    result = authenticate_student(db_session, "student@test.com", "WrongPassword!")
    assert result is None


# ---------------------------------------------------------------------------
# Batch service
# ---------------------------------------------------------------------------

def test_create_batch(db_session, admin_user):
    """create_batch persists a new batch and get_batch_by_number retrieves it."""
    from app.services.batch_service import create_batch, get_batch_by_number

    batch = create_batch(
        db_session,
        batch_number="SVC-B001",
        batch_name="Service Test Batch",
        admin_id=str(admin_user.id),
    )
    assert batch.batch_number == "SVC-B001"
    assert batch.batch_name == "Service Test Batch"

    found = get_batch_by_number(db_session, "SVC-B001")
    assert found is not None
    assert found.id == batch.id


def test_get_batch_by_id(db_session, batch):
    """get_batch_by_id retrieves the correct batch."""
    from app.services.batch_service import get_batch_by_id

    found = get_batch_by_id(db_session, str(batch.id))
    assert found is not None
    assert found.batch_number == "TEST-B001"


def test_get_batch_by_id_unknown(db_session):
    """get_batch_by_id returns None for an unknown ID."""
    import uuid
    from app.services.batch_service import get_batch_by_id

    found = get_batch_by_id(db_session, str(uuid.uuid4()))
    assert found is None


def test_get_all_batches(db_session, batch):
    """get_all_batches returns a list that includes the test batch."""
    from app.services.batch_service import get_all_batches

    batches = get_all_batches(db_session)
    assert isinstance(batches, list)
    ids = [str(b.id) for b in batches]
    assert str(batch.id) in ids


def test_get_batch_students(db_session, batch, student_user):
    """get_batch_students returns students enrolled in the batch."""
    from app.services.batch_service import get_batch_students

    students = get_batch_students(db_session, str(batch.id))
    assert isinstance(students, list)
    emails = [s.email for s in students]
    assert "student@test.com" in emails


# ---------------------------------------------------------------------------
# Student service
# ---------------------------------------------------------------------------

def test_create_student(db_session, batch):
    """create_student persists the student and creates a batch enrollment."""
    from app.services.student_service import create_student, get_student_by_email

    student, returned_batch = create_student(
        db=db_session,
        full_name="Service Student",
        email="svcstudent_unique@test.com",
        password="Pass123!",
        github_username="svcstudentunique",
        batch_number="TEST-B001",
    )
    assert student.email == "svcstudent_unique@test.com"
    assert returned_batch.batch_number == "TEST-B001"

    found = get_student_by_email(db_session, "svcstudent_unique@test.com")
    assert found is not None


def test_create_student_invalid_batch(db_session):
    """create_student raises ValueError for a non-existent batch."""
    from app.services.student_service import create_student

    with pytest.raises(ValueError, match="Batch"):
        create_student(
            db=db_session,
            full_name="Bad Student",
            email="badstudent_unique@test.com",
            password="Pass123!",
            github_username=None,
            batch_number="NONEXISTENT-BATCH-XYZ",
        )


def test_create_student_duplicate_email(db_session, student_user, batch):
    """create_student raises ValueError if the email is already registered."""
    from app.services.student_service import create_student

    with pytest.raises(ValueError, match="already registered"):
        create_student(
            db=db_session,
            full_name="Dup Student",
            email="student@test.com",  # already created by student_user fixture
            password="Pass123!",
            github_username=None,
            batch_number="TEST-B001",
        )


def test_get_student_by_id(db_session, student_user):
    """get_student_by_id retrieves the correct student."""
    from app.services.student_service import get_student_by_id

    found = get_student_by_id(db_session, str(student_user.id))
    assert found is not None
    assert found.email == "student@test.com"


def test_get_student_batch(db_session, student_user, batch):
    """get_student_batch returns the batch the student is enrolled in."""
    from app.services.student_service import get_student_batch

    found_batch = get_student_batch(db_session, str(student_user.id))
    assert found_batch is not None
    assert found_batch.batch_number == "TEST-B001"


def test_get_student_dashboard_data(db_session, student_user, assignment):
    """get_student_dashboard_data returns batch and assignment list."""
    from app.services.student_service import get_student_dashboard_data

    data = get_student_dashboard_data(db_session, str(student_user.id))
    assert "batch" in data
    assert "assignments" in data
    assert data["batch"] is not None
    assert isinstance(data["assignments"], list)
    # Should include the published assignment
    assert len(data["assignments"]) >= 1


# ---------------------------------------------------------------------------
# Submission service
# ---------------------------------------------------------------------------

def test_create_or_update_submission(db_session, student_user, assignment):
    """create_or_update_submission creates a new submission record."""
    from app.services.submission_service import create_or_update_submission

    sub = create_or_update_submission(
        db=db_session,
        assignment_id=str(assignment.id),
        student_id=str(student_user.id),
        github_repo_url="https://github.com/octocat/Hello-World",
    )
    assert sub is not None
    assert sub.github_repo_url == "https://github.com/octocat/Hello-World"
    assert sub.assignment_id == assignment.id


def test_upsert_submission(db_session, student_user, assignment):
    """Calling create_or_update_submission twice updates the existing record."""
    from app.services.submission_service import create_or_update_submission

    sub1 = create_or_update_submission(
        db=db_session,
        assignment_id=str(assignment.id),
        student_id=str(student_user.id),
        github_repo_url="https://github.com/octocat/Hello-World",
    )
    sub2 = create_or_update_submission(
        db=db_session,
        assignment_id=str(assignment.id),
        student_id=str(student_user.id),
        github_repo_url="https://github.com/octocat/Spoon-Knife",
    )
    assert sub1.id == sub2.id  # Same record updated
    assert "Spoon-Knife" in sub2.github_repo_url


def test_get_student_submissions(db_session, student_user, assignment):
    """get_student_submissions returns a list of dicts with submission data."""
    from app.services.submission_service import (
        create_or_update_submission,
        get_student_submissions,
    )

    create_or_update_submission(
        db=db_session,
        assignment_id=str(assignment.id),
        student_id=str(student_user.id),
        github_repo_url="https://github.com/octocat/Hello-World",
    )

    submissions = get_student_submissions(db_session, str(student_user.id))
    assert isinstance(submissions, list)
    assert len(submissions) >= 1
    item = submissions[0]
    assert "submission" in item
    assert "review" in item
    assert "assignment" in item


# ---------------------------------------------------------------------------
# Analytics service
# ---------------------------------------------------------------------------

def test_dashboard_stats(db_session):
    """get_dashboard_stats returns the expected keys with integer counts."""
    from app.services.analytics_service import get_dashboard_stats

    stats = get_dashboard_stats(db_session)
    assert "total_batches" in stats
    assert "total_students" in stats
    assert "total_submissions" in stats
    assert "total_reviews" in stats
    assert "emails_sent" in stats
    assert "emails_failed" in stats
    assert isinstance(stats["total_batches"], int)
    assert isinstance(stats["total_students"], int)
    assert isinstance(stats["total_submissions"], int)


# ---------------------------------------------------------------------------
# Roast / prompt service
# ---------------------------------------------------------------------------

def test_roast_prompt_contains_week_info():
    """build_review_prompt includes week number, project type, and repo info."""
    from app.services.roast_service import build_review_prompt
    from app.services.github_service import RepoData

    repo = RepoData(
        owner="testuser",
        repo="testrepo",
        language="Python",
        stars=0,
        description="A test repo",
        readme_content="# Test Readme\nThis is a test.",
        file_tree=["main.py", "requirements.txt"],
        commit_count=3,
        last_commit_date="2026-06-01",
        main_files={"main.py": "print('hello world')"},
        default_branch="main",
    )

    prompt = build_review_prompt(repo, week_number=1, assignment_title="Streamlit Project")
    assert "Week 1" in prompt
    assert "Streamlit" in prompt
    assert "testuser/testrepo" in prompt
    assert "Python" in prompt


def test_roast_prompt_no_readme():
    """build_review_prompt handles missing README gracefully."""
    from app.services.roast_service import build_review_prompt
    from app.services.github_service import RepoData

    repo = RepoData(
        owner="testuser",
        repo="testrepo",
        language="Python",
        stars=0,
        description=None,
        readme_content="",
        file_tree=[],
        commit_count=0,
        last_commit_date=None,
        main_files={},
        default_branch="main",
    )

    prompt = build_review_prompt(repo, week_number=2, assignment_title="GenAI App")
    assert "Week 2" in prompt
    # Missing readme should trigger a note
    assert "README" in prompt.upper() or "readme" in prompt.lower()


def test_roast_prompt_custom_rubric():
    """build_review_prompt uses the custom rubric if provided."""
    from app.services.roast_service import build_review_prompt
    from app.services.github_service import RepoData

    repo = RepoData(
        owner="u",
        repo="r",
        language="Python",
        stars=0,
        description=None,
        readme_content="readme",
        file_tree=[],
        commit_count=1,
        last_commit_date=None,
        main_files={},
        default_branch="main",
    )

    custom = "Must use LangChain and have at least 5 commits."
    prompt = build_review_prompt(
        repo, week_number=3, assignment_title="AI Automation", custom_rubric=custom
    )
    assert "LangChain" in prompt
    assert "5 commits" in prompt


# ---------------------------------------------------------------------------
# Email service
# ---------------------------------------------------------------------------

@patch("app.services.email_service._send_smtp")
def test_send_result_email_success(mock_smtp, db_session, student_user):
    """send_result_email logs a 'sent' email record on success."""
    from app.services.email_service import send_result_email
    from app.models.email_log import EmailLog
    from app.models.base import EmailStatus

    result = send_result_email(
        db=db_session,
        student_name="Test Student",
        student_email="student_email_test@test.com",
        week_number=1,
        project_type="Streamlit Project",
        score=7.0,
        roast_text="Your code is... interesting.",
        what_worked=["Nice README", "Proper structure"],
        what_must_die=["Magic numbers", "No tests"],
        next_mission="Add unit tests immediately.",
        result_url="http://localhost:8000/student/submissions/123",
        student_id=str(student_user.id),
    )
    assert result is True
    mock_smtp.assert_called_once()

    log = db_session.query(EmailLog).filter(
        EmailLog.recipient_email == "student_email_test@test.com"
    ).first()
    assert log is not None
    assert log.status == EmailStatus.sent


@patch("app.services.email_service._send_smtp", side_effect=Exception("SMTP connection refused"))
def test_send_result_email_failure_logged(mock_smtp, db_session, student_user):
    """send_result_email returns False and logs a 'failed' record when SMTP fails."""
    from app.services.email_service import send_result_email
    from app.models.email_log import EmailLog
    from app.models.base import EmailStatus

    result = send_result_email(
        db=db_session,
        student_name="Test Student",
        student_email="student_fail_test@test.com",
        week_number=1,
        project_type="Streamlit Project",
        score=5.0,
        roast_text="Test roast",
        what_worked=["thing 1"],
        what_must_die=["thing 2"],
        next_mission="Fix everything.",
        result_url="http://localhost:8000/result/123",
    )
    assert result is False

    log = db_session.query(EmailLog).filter(
        EmailLog.recipient_email == "student_fail_test@test.com"
    ).first()
    assert log is not None
    assert log.status == EmailStatus.failed
    assert "SMTP" in log.error_message or log.error_message is not None
