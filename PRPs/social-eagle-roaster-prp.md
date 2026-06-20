# PRP: Social Eagle Roaster AI

> Implementation blueprint for parallel agent execution

---

## METADATA

| Field | Value |
|-------|-------|
| **Product** | Social Eagle Roaster AI |
| **Type** | SaaS |
| **Version** | 2.0 |
| **Created** | 2026-06-20 |
| **Complexity** | High |
| **Target** | Live by end of day with at least one real submission tested |

---

## PRODUCT OVERVIEW

**Description:** A production-grade web app for Social Eagle AI where students register into a batch, receive assignment definitions by week, submit GitHub repositories, and get an instant AI-powered roast-style technical evaluation delivered by email and visible in their student dashboard. Admins manage batches, students, assignments, deadlines, GitHub repo mappings, reviews, reminder emails, and analytics.

**Value Proposition:** Social Eagle can scale project reviews across multiple bootcamp batches with strict, funny, technically accurate AI feedback, faster turnaround, centralized student tracking, and admin analytics. Students get clear weekly feedback, score tracking, and transparent submission status instead of waiting days for mentor review.

**Core Requirement Alignment:**
- [x] Student input must include Full Name, Email, Week Number (1-6), GitHub Link
- [x] System must fetch GitHub repo contents including code files, JSON, and README
- [x] System must apply week-specific rubric evaluation
- [x] System must generate roast-style feedback with score
- [x] System must email a structured HTML result card
- [x] App must be live and at least one real submission must be tested end to end [file:1]

**Expanded Product Scope:**
- [x] Admin dashboard
- [x] Student dashboard
- [x] Batch creation and management
- [x] Student registration form tied to batch
- [x] Assignment management per batch and week
- [x] Manual repo submission flow
- [x] GitHub username/repo mapping and realistic monitoring
- [x] Deadline reminders for missing submissions
- [x] Strict technical review + roast storage
- [x] Email result card + reminder emails
- [x] Analytics charts and student/project stats
- [x] PostgreSQL persistence
- [x] Logs separated by concern
- [x] `.env` driven configuration
- [x] requirements.txt
- [x] OpenAI integration via `gpt-4o-mini`

**MVP Scope for first working release:**
- [x] Admin login
- [x] New batch / existing batch flow
- [x] Student registration form
- [x] Student dashboard with assignments and submission status
- [x] Admin creates assignments by batch/week/domain/deadline
- [x] Student submits GitHub repo URL for assignment
- [x] GitHub repo content fetch + AI evaluation + roast generation
- [x] HTML email result card
- [x] Admin dashboard with student-wise project status and review visibility
- [x] Basic analytics charts
- [x] Scheduled reminder emails for missing submissions

**Phase-2 Scope:**
- [ ] GitHub polling sync using repo mapping
- [ ] Optional webhook-ready endpoint architecture
- [ ] Leaderboard
- [ ] Shareable roast image card
- [ ] Retry email button
- [ ] Private repo support via personal access token

---

## TECH STACK

| Layer | Technology | Skill Reference |
|-------|------------|-----------------|
| Backend | FastAPI + Python 3.12+ | skills/BACKEND.md |
| Frontend | FastAPI + Jinja2 + HTMX + Tailwind CSS | skills/FRONTEND.md |
| Database | PostgreSQL + SQLAlchemy 2.0 + Alembic | skills/DATABASE.md |
| Auth | Session auth or JWT + bcrypt/passlib | skills/BACKEND.md |
| UI | Tailwind CSS + Chart.js/Plotly | skills/FRONTEND.md |
| AI | OpenAI API (`gpt-4o-mini`) | — |
| Email | Python SMTP + email + Jinja templates | — |
| Scheduling | APScheduler | skills/BACKEND.md |
| GitHub | GitHub REST API via httpx | — |
| Optional AI Orchestration | LangChain and/or AutoGen only if truly useful | — |
| Testing | pytest | skills/TESTING.md |
| Deployment | Docker + docker-compose | skills/DEPLOYMENT.md |

**Important Architectural Change:**
- Prefer **FastAPI + Jinja2 + HTMX + Tailwind** over React + Chakra UI for faster delivery, simpler dashboards, lower complexity, and easier admin/student role flows.
- Use **OpenAI GPT-4o-mini**, not Anthropic Claude.
- Use **APScheduler** for deadline checks, GitHub sync polling, and email retries.
- Implement **realistic GitHub monitoring** using repo URL mapping + scheduled polling; do not pretend arbitrary-user webhook support exists.

---

## DATABASE MODELS

### Role and Status Enums
```python
class UserRole(str, enum.Enum):
    admin = "admin"
    student = "student"

class AssignmentStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    closed = "closed"

class SubmissionStatus(str, enum.Enum):
    pending = "pending"
    processing = "processing"
    submitted = "submitted"
    reviewed = "reviewed"
    emailed = "emailed"
    late = "late"
    missing = "missing"
    failed = "failed"

class EmailStatus(str, enum.Enum):
    pending = "pending"
    sent = "sent"
    failed = "failed"

class GithubSyncStatus(str, enum.Enum):
    pending = "pending"
    synced = "synced"
    failed = "failed"
```

### AdminUser Model
```python
class AdminUser(Base, TimestampMixin):
    __tablename__ = "admin_users"

    id = Column(UUID, primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

### Batch Model
```python
class Batch(Base, TimestampMixin):
    __tablename__ = "batches"

    id = Column(UUID, primary_key=True, default=uuid4)
    batch_number = Column(String(50), unique=True, nullable=False, index=True)
    batch_name = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_by_admin_id = Column(UUID, ForeignKey("admin_users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

### Student Model
```python
class Student(Base, TimestampMixin):
    __tablename__ = "students"

    id = Column(UUID, primary_key=True, default=uuid4)
    full_name = Column(String(150), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=True)
    github_username = Column(String(150), nullable=True, index=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

### BatchEnrollment Model
```python
class BatchEnrollment(Base, TimestampMixin):
    __tablename__ = "batch_enrollments"

    id = Column(UUID, primary_key=True, default=uuid4)
    batch_id = Column(UUID, ForeignKey("batches.id"), nullable=False, index=True)
    student_id = Column(UUID, ForeignKey("students.id"), nullable=False, index=True)
    enrolled_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("batch_id", "student_id", name="uq_batch_student"),
    )
```

### Assignment Model
```python
class Assignment(Base, TimestampMixin):
    __tablename__ = "assignments"

    id = Column(UUID, primary_key=True, default=uuid4)
    batch_id = Column(UUID, ForeignKey("batches.id"), nullable=False, index=True)
    week_number = Column(Integer, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    domain = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    custom_rubric = Column(Text, nullable=True)
    deadline = Column(DateTime(timezone=True), nullable=False, index=True)
    status = Column(Enum(AssignmentStatus), default=AssignmentStatus.published, nullable=False, index=True)
    created_by_admin_id = Column(UUID, ForeignKey("admin_users.id"), nullable=False)
```

### GithubAccount Model
```python
class GithubAccount(Base, TimestampMixin):
    __tablename__ = "github_accounts"

    id = Column(UUID, primary_key=True, default=uuid4)
    student_id = Column(UUID, ForeignKey("students.id"), nullable=False, index=True)
    github_username = Column(String(150), nullable=False, index=True)
    access_token_encrypted = Column(Text, nullable=True)
    is_verified = Column(Boolean, default=False, nullable=False)
```

### AssignmentSubmission Model
```python
class AssignmentSubmission(Base, TimestampMixin):
    __tablename__ = "assignment_submissions"

    id = Column(UUID, primary_key=True, default=uuid4)
    assignment_id = Column(UUID, ForeignKey("assignments.id"), nullable=False, index=True)
    student_id = Column(UUID, ForeignKey("students.id"), nullable=False, index=True)
    github_repo_url = Column(String(500), nullable=True)
    github_repo_name = Column(String(255), nullable=True)
    github_default_branch = Column(String(100), nullable=True)
    commit_hash = Column(String(100), nullable=True)
    submitted_at = Column(DateTime(timezone=True), nullable=True, index=True)
    detected_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(Enum(SubmissionStatus), default=SubmissionStatus.pending, nullable=False, index=True)
    is_late = Column(Boolean, default=False, nullable=False)
    repo_metadata = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("assignment_id", "student_id", name="uq_assignment_student_submission"),
    )
```

### EvaluationReview Model
```python
class EvaluationReview(Base, TimestampMixin):
    __tablename__ = "evaluation_reviews"

    id = Column(UUID, primary_key=True, default=uuid4)
    submission_id = Column(UUID, ForeignKey("assignment_submissions.id"), nullable=False, unique=True, index=True)
    week_number = Column(Integer, nullable=False)
    project_type = Column(String(100), nullable=False)
    score = Column(Numeric(3, 1), nullable=False)
    roast_text = Column(Text, nullable=False)
    what_worked = Column(JSON, nullable=False)      # list[str]
    what_must_die = Column(JSON, nullable=False)    # list[str]
    next_mission = Column(Text, nullable=False)
    strengths_summary = Column(Text, nullable=True)
    technical_summary = Column(Text, nullable=True)
    ai_raw_response = Column(JSON, nullable=True)
```

### EmailLog Model
```python
class EmailLog(Base, TimestampMixin):
    __tablename__ = "email_logs"

    id = Column(UUID, primary_key=True, default=uuid4)
    student_id = Column(UUID, ForeignKey("students.id"), nullable=True, index=True)
    submission_id = Column(UUID, ForeignKey("assignment_submissions.id"), nullable=True, index=True)
    assignment_id = Column(UUID, ForeignKey("assignments.id"), nullable=True, index=True)
    email_type = Column(String(100), nullable=False, index=True)  # registration, result, reminder, retry
    recipient_email = Column(String(255), nullable=False, index=True)
    subject = Column(String(255), nullable=False)
    status = Column(Enum(EmailStatus), default=EmailStatus.pending, nullable=False, index=True)
    error_message = Column(Text, nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
```

### GithubSyncEvent Model
```python
class GithubSyncEvent(Base, TimestampMixin):
    __tablename__ = "github_sync_events"

    id = Column(UUID, primary_key=True, default=uuid4)
    student_id = Column(UUID, ForeignKey("students.id"), nullable=False, index=True)
    assignment_id = Column(UUID, ForeignKey("assignments.id"), nullable=True, index=True)
    github_username = Column(String(150), nullable=True)
    github_repo_url = Column(String(500), nullable=True)
    sync_status = Column(Enum(GithubSyncStatus), default=GithubSyncStatus.pending, nullable=False, index=True)
    sync_message = Column(Text, nullable=True)
    synced_at = Column(DateTime(timezone=True), nullable=True)
```

### AuditLog Model
```python
class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id = Column(UUID, primary_key=True, default=uuid4)
    actor_type = Column(String(50), nullable=False)   # admin / student / system
    actor_id = Column(String(100), nullable=True)
    action = Column(String(255), nullable=False, index=True)
    entity_type = Column(String(100), nullable=False)
    entity_id = Column(String(100), nullable=False)
    metadata_json = Column(JSON, nullable=True)
```

**Indexes:**
- `students.email`
- `students.github_username`
- `batches.batch_number`
- `assignments.batch_id + week_number`
- `assignments.deadline`
- `assignment_submissions.assignment_id + student_id`
- `assignment_submissions.status`
- `evaluation_reviews.score`
- `email_logs.status`
- `github_sync_events.sync_status`

---

## MODULES

### Module 1: Authentication and Roles
**Agents:** DATABASE-AGENT + BACKEND-AGENT + FRONTEND-AGENT

**Backend Endpoints:**

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /auth/admin/login | Public | Admin login |
| POST | /auth/student/login | Public | Student login |
| POST | /auth/student/register | Public | Student registration from course form |
| GET | /auth/me | Session/JWT | Current authenticated user |
| POST | /auth/logout | Session/JWT | Logout current user |

**Schemas:**
```python
class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str

class StudentRegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    batch_number: str
    github_username: str | None = None
    password: str | None = None

class StudentLoginRequest(BaseModel):
    email: EmailStr
    password: str

class AuthUserResponse(BaseModel):
    id: str
    role: Literal["admin", "student"]
    email: EmailStr
    full_name: str | None
    is_active: bool
```

**Frontend Pages:**

| Route | Component | Notes |
|-------|-----------|-------|
| /admin/login | AdminLoginPage | Admin login page |
| /student/login | StudentLoginPage | Student login page |
| /register | StudentRegistrationPage | Registration form tied to batch |
| /logout | Logout action | Redirects to login |

**Startup Behavior:**
- On startup, if no admin exists, seed one from env vars
- Optionally seed demo batch and assignment for local development

---

### Module 2: Batch and Assignment Management
**Agents:** DATABASE-AGENT + BACKEND-AGENT + FRONTEND-AGENT

**Backend Endpoints:**

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /admin/batches | Admin | List batches |
| POST | /admin/batches | Admin | Create new batch |
| GET | /admin/batches/{batch_id} | Admin | Batch detail dashboard |
| GET | /admin/batches/{batch_id}/students | Admin | Students in batch |
| POST | /admin/batches/{batch_id}/assignments | Admin | Create assignment |
| GET | /admin/batches/{batch_id}/assignments | Admin | List assignments |
| PUT | /admin/assignments/{assignment_id} | Admin | Update assignment |
| GET | /student/assignments | Student | Student sees assigned work |
| GET | /student/assignments/{assignment_id} | Student | Assignment detail |

**Assignment Definition Must Include:**
- week number (1–6)
- title
- domain/category
- description
- deadline
- optional rubric override

**Week Rubric Mapping:**
```python
WEEK_PROJECT_TYPES = {
    1: "Streamlit Project",
    2: "GenAI Application",
    3: "AI Automation",
    4: "AI Agent",
    5: "Agentic AI",
    6: "MicroSaaS",
}
```

These weeks and evaluation categories must map exactly to the bootcamp rubric defined in the requirement document. [file:1]

---

### Module 3: Student Registration and Dashboard
**Agents:** BACKEND-AGENT + FRONTEND-AGENT

**Backend Endpoints:**

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /student/register | Public | Register student to a batch |
| GET | /student/dashboard | Student | Student dashboard data |
| GET | /student/profile | Student | Profile data |
| PUT | /student/profile | Student | Update profile |
| GET | /student/submissions | Student | Student submission list |

**Registration Form Fields:**
- full name
- email
- batch number
- GitHub username/account
- password (or magic-link alternative if implemented)

**Student Dashboard Must Show:**
- profile details
- current batch
- assignments by week
- deadlines
- submission status
- linked repo URL
- review score
- roast summary
- pending action
- email delivery status
- trend chart (optional in MVP)

---

### Module 4: Submission and GitHub Tracking
**Agents:** BACKEND-AGENT + FRONTEND-AGENT

**Backend Endpoints:**

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /student/assignments/{assignment_id}/submit | Student | Manual repo URL submission |
| GET | /student/submissions/{submission_id} | Student | Submission detail |
| POST | /admin/submissions/{submission_id}/re-evaluate | Admin | Trigger re-review |
| POST | /admin/submissions/{submission_id}/send-email | Admin | Re-send review email |
| POST | /github/webhooks | Public | Webhook-ready endpoint for supported flows |
| POST | /admin/github/sync | Admin | Trigger manual sync |

**Validation:**
- GitHub repo URL validation
- must map to assignment
- deadline awareness
- branch and repo metadata capture
- reject junk URLs / SSRF-like inputs
- rate limit public registration and submission endpoints

**Important Realism Requirement:**
- Do not assume webhook support for arbitrary student GitHub accounts
- Primary strategy must be manual repo submission + scheduled polling for mapped repo activity
- Webhook endpoint should be designed for future GitHub App/integration support, not fake arbitrary listener behavior

**GitHub Service Responsibilities:**
- parse GitHub URL
- fetch repo metadata
- fetch README
- fetch repo tree
- fetch relevant source/config/json files
- ignore junk folders
- handle rate limiting and retries
- support optional PAT for private repo flow
- capture commit timestamp for deadline evaluation

---

### Module 5: AI Review Engine
**Agents:** BACKEND-AGENT

**Files:**
- `app/services/github_service.py`
- `app/services/review_service.py`
- `app/services/prompt_service.py`
- `app/services/roast_service.py`
- `app/agents/` (optional if multi-agent path is chosen)

**Review Engine Requirements:**
- use `OPENAI_API_KEY`
- use model `gpt-4o-mini`
- produce structured JSON output
- evaluate based on week-specific rubric
- output:
  - score out of 10
  - roast paragraph
  - what worked (2–3)
  - what must die (2–3)
  - your mission (one actionable next step)
  - optional technical summary

**OpenAI Prompt Contract:**
```python
class ReviewOutput(BaseModel):
    score: float
    roast: str
    what_worked: list[str]
    what_must_die: list[str]
    your_mission: str
    technical_summary: str | None = None
```

**Prompt Rules Must Enforce:**
- 70% savage honest feedback, 30% genuine praise
- funny but technically accurate
- not hateful or abusive
- strict and mentor-like
- must end with one clear next step
- must align with the assignment result card fields defined in the requirement document [file:1]

**Optional Multi-Agent Architecture:**
- `repo_reader_agent`
- `rubric_evaluator_agent`
- `roast_writer_agent`
- `review_synthesizer_agent`

Use only if it makes the code cleaner. Otherwise implement modular services without unnecessary orchestration.

---

### Module 6: Email Notification System
**Agents:** BACKEND-AGENT

**Files:**
- `app/services/email_service.py`
- `app/templates/emails/`

**Required Email Types:**
- registration confirmation
- submission received
- roast result card
- missed deadline reminder
- late submission notice
- retry/failure notice (admin-facing optional)

**Result Card Email Template Must Include:**
- Header: AI Assignment Roast Result 🔥
- Student
- Week
- Score
- The Roast
- What Worked
- What Must Die
- Your Mission
- Footer: Powered by Social Eagle AI

Those fields come directly from the assignment document and should be preserved exactly in the email design. [file:1]

---

### Module 7: Admin Dashboard
**Agents:** BACKEND-AGENT + FRONTEND-AGENT

**Admin Pages:**
- login
- dashboard
- batch selector
- create batch
- batch detail
- assignment management
- students list
- student detail
- submission detail
- review detail
- analytics
- email logs
- settings

**Admin Dashboard Must Show:**
- student project stats
- GitHub links for each student project
- project reviews student-wise
- assignment deadlines
- missing/late/on-time counts
- email delivery state
- review generation state
- charts and trend summaries

**Backend Endpoints:**

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | /admin/dashboard | Admin | Aggregated dashboard data |
| GET | /admin/students | Admin | All students |
| GET | /admin/students/{student_id} | Admin | Student detail with reviews |
| GET | /admin/submissions | Admin | Submission list |
| GET | /admin/reviews/{review_id} | Admin | Review detail |
| GET | /admin/email-logs | Admin | Email status view |
| GET | /admin/analytics | Admin | Chart data |

---

### Module 8: Scheduler and Background Jobs
**Agents:** BACKEND-AGENT + DEVOPS-AGENT

**Jobs:**
- deadline checker
- missing submission reminder sender
- GitHub polling sync
- evaluation queue processor
- failed email retry
- stale submission recovery

**Scheduler Logic:**
- run reminder checks periodically
- detect assignments past deadline with no valid submission
- send reminder email and mark submission as missing
- run repo sync for mapped repos
- requeue failed review jobs if safe

**Files:**
- `app/tasks/deadline_checker.py`
- `app/tasks/github_sync.py`
- `app/tasks/evaluation_tasks.py`
- `app/tasks/email_retry.py`

---

### Module 9: Analytics
**Agents:** BACKEND-AGENT + FRONTEND-AGENT

**Charts Required:**
- students per batch
- total submissions by status
- on-time vs late vs missing
- average score by week
- average score by batch
- email sent vs failed
- top students
- lowest-scoring students

**Bonus Analytics:**
- leaderboard
- assignment completion funnel
- review turnaround time

---

## PHASE EXECUTION PLAN

### Phase 1: Foundation and Core Domain
```yaml
DATABASE-AGENT:
  tasks:
    - Create SQLAlchemy base, mixins, enums
    - Create models: AdminUser, Batch, Student, BatchEnrollment, Assignment, GithubAccount, AssignmentSubmission, EvaluationReview, EmailLog, GithubSyncEvent, AuditLog
    - Initialize Alembic
    - Create initial migration
    - Add indexes and constraints
  outputs:
    - app/models/*
    - alembic/*
    - alembic/versions/001_initial.py

BACKEND-AGENT:
  tasks:
    - Create project structure
    - Create app/main.py
    - Create app/core/config.py
    - Create app/core/database.py
    - Create app/core/logging.py
    - Create app/core/security.py
    - Create app/core/constants.py
    - Create app/core/exceptions.py
    - Setup routers, template engine, static serving
    - Seed admin startup flow
  outputs:
    - app/main.py
    - app/core/*
    - app/api/*
    - requirements.txt
    - .env.example

FRONTEND-AGENT:
  tasks:
    - Create Tailwind-integrated Jinja layout and components
    - Create base templates for auth, admin, student
    - Create reusable tables, cards, status badges, charts container
    - Create page shells for admin and student dashboards
  outputs:
    - app/templates/*
    - app/static/*
    - Tailwind build/input config if needed

DEVOPS-AGENT:
  tasks:
    - Create Dockerfile
    - Create docker-compose.yml
    - Create .gitignore
    - Create Makefile optional
    - Create root README skeleton
  outputs:
    - Dockerfile
    - docker-compose.yml
    - .gitignore
    - README.md
```

**Validation Gate 1:**
```bash
pip install -r requirements.txt
alembic upgrade head
docker-compose config
python -m app.main
curl http://localhost:8000/health
```

---

### Phase 2: Auth, Batch, Student, Assignment, Submission
```yaml
BACKEND-AGENT (Auth + Core Flows):
  tasks:
    - Implement admin login
    - Implement student registration and login
    - Implement batch CRUD
    - Implement assignment CRUD
    - Implement student dashboard queries
    - Implement manual submission flow
    - Add request validation and role protection

BACKEND-AGENT (GitHub + Review + Email):
  tasks:
    - Implement github_service.py
    - Implement review_service.py using OpenAI gpt-4o-mini
    - Implement prompt templates for each week
    - Implement email_service.py with HTML templates
    - Store structured review results
    - Trigger evaluation on submission

FRONTEND-AGENT (Admin Views):
  tasks:
    - Admin login page
    - Batch selection page
    - Create batch page
    - Batch detail dashboard
    - Students table
    - Assignment management page
    - Submission detail page
    - Review detail page

FRONTEND-AGENT (Student Views):
  tasks:
    - Registration page
    - Student login page
    - Student dashboard
    - Assignment list and detail
    - Submit repo form
    - Review result page
```

**Validation Gate 2:**
```bash
ruff check app/
python -m mypy app/ --ignore-missing-imports
pytest -q
# Manual smoke test:
# 1. create admin
# 2. create batch
# 3. register student
# 4. create assignment
# 5. submit real public GitHub repo
# 6. verify review stored
# 7. verify email received
```

---

### Phase 3: Scheduling, Analytics, Hardening
```yaml
BACKEND-AGENT:
  tasks:
    - Implement APScheduler jobs
    - Add deadline reminders
    - Add GitHub polling sync
    - Add email retry flow
    - Add analytics queries
    - Add leaderboard optional support

FRONTEND-AGENT:
  tasks:
    - Add analytics charts
    - Add email logs page
    - Add student score trends
    - Add admin filters/search/status badges
    - Improve responsive UX

TEST-AGENT:
  tasks:
    - Add auth tests
    - Add registration tests
    - Add assignment CRUD tests
    - Add submission tests
    - Add review generation mocked tests
    - Add email service tests
    - Add scheduler task tests
  target_coverage: 75%+

REVIEW-AGENT:
  tasks:
    - Validate role access
    - Validate no secrets logged
    - Validate GitHub URL parsing security
    - Validate graceful OpenAI failure handling
    - Validate reminder logic correctness
    - Validate realistic GitHub monitoring behavior
```

**Final Validation:**
```bash
docker-compose up -d
curl http://localhost:8000/health
# Create admin, batch, student, assignment
# Submit one real GitHub repo for a valid week
# Wait for evaluation
# Verify result email
# Verify admin dashboard reflects student review
# Verify student dashboard displays score and roast
```

---

## FILE MANIFEST

### Backend Files to Create
```bash
app/
├── main.py
├── core/
│   ├── config.py
│   ├── database.py
│   ├── logging.py
│   ├── security.py
│   ├── constants.py
│   └── exceptions.py
├── models/
│   ├── __init__.py
│   ├── base.py
│   ├── admin_user.py
│   ├── batch.py
│   ├── student.py
│   ├── batch_enrollment.py
│   ├── assignment.py
│   ├── github_account.py
│   ├── assignment_submission.py
│   ├── evaluation_review.py
│   ├── email_log.py
│   ├── github_sync_event.py
│   └── audit_log.py
├── schemas/
│   ├── __init__.py
│   ├── auth.py
│   ├── batch.py
│   ├── student.py
│   ├── assignment.py
│   ├── submission.py
│   ├── review.py
│   ├── analytics.py
│   └── email.py
├── repositories/
│   ├── __init__.py
│   ├── batch_repository.py
│   ├── student_repository.py
│   ├── assignment_repository.py
│   ├── submission_repository.py
│   ├── review_repository.py
│   └── email_repository.py
├── services/
│   ├── __init__.py
│   ├── auth_service.py
│   ├── batch_service.py
│   ├── student_service.py
│   ├── assignment_service.py
│   ├── github_service.py
│   ├── review_service.py
│   ├── roast_service.py
│   ├── email_service.py
│   ├── analytics_service.py
│   └── scheduler_service.py
├── agents/
│   ├── __init__.py
│   ├── orchestrator.py
│   ├── repo_reader_agent.py
│   ├── rubric_evaluator_agent.py
│   ├── roast_writer_agent.py
│   └── review_synthesizer_agent.py
├── api/
│   ├── __init__.py
│   ├── deps.py
│   └── routes/
│       ├── auth.py
│       ├── admin.py
│       ├── student.py
│       ├── assignments.py
│       ├── submissions.py
│       ├── github.py
│       ├── webhooks.py
│       └── health.py
├── tasks/
│   ├── deadline_checker.py
│   ├── github_sync.py
│   ├── evaluation_tasks.py
│   └── email_retry.py
├── templates/
│   ├── base.html
│   ├── auth/
│   ├── admin/
│   ├── student/
│   ├── emails/
│   └── components/
└── static/
    ├── css/
    ├── js/
    └── images/

alembic/
tests/
logs/
├── app/
├── api/
├── ai/
├── github/
├── email/
└── jobs/
requirements.txt
Dockerfile
.env.example
README.md
run.py
```

---

## VALIDATION GATES

| Gate | Commands | Pass Condition |
|------|----------|----------------|
| 1 — Foundation | `pip install -r requirements.txt`, `alembic upgrade head` | No errors |
| 2 — Lint | `ruff check app/` | No errors |
| 3 — Types | `python -m mypy app/ --ignore-missing-imports` | No blocking errors |
| 4 — Tests | `pytest --cov=app --cov-fail-under=75` | All pass, coverage >= 75% |
| 5 — Functional | Admin create batch → Student register → Admin create assignment → Student submit repo | Works end to end |
| 6 — Review | GitHub fetch → AI review → email sent → dashboard visible | Works end to end |
| Final | `docker-compose up -d`, `curl /health` | Containers healthy |

---

## REQUIREMENTS.TXT

```txt
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
sqlalchemy>=2.0.30
alembic>=1.13.2
psycopg2-binary>=2.9.9
pydantic>=2.8.0
pydantic-settings>=2.4.0
jinja2>=3.1.4
python-multipart>=0.0.9
httpx>=0.27.0
openai>=1.35.0
passlib[bcrypt]>=1.7.4
python-jose[cryptography]>=3.3.0
email-validator>=2.2.0
apscheduler>=3.10.4
python-dotenv>=1.0.1
itsdangerous>=2.2.0
tenacity>=8.5.0
structlog>=24.2.0
orjson>=3.10.6
pytest>=8.2.0
pytest-asyncio>=0.23.8
pytest-cov>=5.0.0
ruff>=0.5.0
mypy>=1.10.0
langchain>=0.2.10
pyautogen>=0.2.35
```

---

## ENVIRONMENT VARIABLES

```env
# App
APP_NAME=Social Eagle Roaster AI
APP_ENV=development
APP_HOST=0.0.0.0
APP_PORT=8000
LOG_LEVEL=INFO
SECRET_KEY=change-me
SCHEDULER_ENABLED=true

# Database
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/social_eagle_roaster
POSTGRES_DB=social_eagle_roaster
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres

# Auth seed
ADMIN_DEFAULT_EMAIL=admin@socialeagle.ai
ADMIN_DEFAULT_PASSWORD=change-me-now
ADMIN_DEFAULT_NAME=Social Eagle Admin

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# GitHub
GITHUB_TOKEN=ghp_...
GITHUB_API_BASE=https://api.github.com

# SMTP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM_EMAIL=noreply@socialeagle.ai
SMTP_FROM_NAME=Social Eagle AI

# App URLs
BASE_URL=http://localhost:8000
```

---

## LOGGING REQUIREMENTS

- Log every important service function entry/exit
- Separate logs by concern:
  - `logs/app/`
  - `logs/api/`
  - `logs/ai/`
  - `logs/github/`
  - `logs/email/`
  - `logs/jobs/`
- Use rotating file handlers
- Include request id / correlation id where practical
- Never log:
  - passwords
  - API keys
  - raw SMTP credentials
  - full private tokens

---

## AGENT ASSIGNMENTS SUMMARY

| Agent | Phase | Key Deliverables |
|-------|-------|-----------------|
| DATABASE-AGENT | 1 | Full schema, enums, migrations, constraints |
| BACKEND-AGENT | 1+2+3 | FastAPI app, auth, batch flows, submission, GitHub fetch, OpenAI review, email, scheduler |
| FRONTEND-AGENT | 1+2+3 | Jinja + HTMX + Tailwind admin and student dashboards |
| DEVOPS-AGENT | 1+3 | Docker, compose, env, startup docs |
| TEST-AGENT | 3 | pytest coverage for flows and services |
| REVIEW-AGENT | 3 | Security, realism, quality, performance validation |

---

## IMPLEMENTATION NOTES

- The original assignment suggests a simple HTML/Tailwind frontend, FastAPI backend, GitHub REST API, email sending, and a live end-to-end submission flow. This PRP preserves that requirement while extending it into a batch-based platform with admin and student dashboards. [file:1]
- The original problem statement centers on week-specific evaluation across six project types and a roast-style structured result card. This PRP keeps that exact rubric and email shape, while adding your requested batch management, dashboarding, and reminders. [file:1]
- The original document mentions bonus ideas such as leaderboard, private repo token support, retry email, and shareable result content; these are retained as phase-2 enhancements rather than blocking the MVP. [file:1]

---

## NEXT STEP

```bash
/execute-prp PRPs/social-eagle-roaster-prp.md
```