# CLAUDE.md - Social Eagle Roaster AI Project Rules

> Rules Claude follows in every conversation for this project.

---

## Project Overview

**Project Name:** Social Eagle Roaster AI
**Description:** Web app where AI learners submit a GitHub repo link and receive an AI-powered roast-style code evaluation via email.
**Tech Stack:**
- Backend: FastAPI + Python 3.11+
- Frontend: React + TypeScript + Vite
- Database: PostgreSQL + SQLAlchemy
- Auth: JWT Email/Password (admin only)
- UI: Chakra UI
- AI: Anthropic Claude API (claude-sonnet-4-6)
- Email: SMTP (Gmail)

---

## Project Structure

```
social_eagle_roaster/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/
│   │   │   ├── admin_user.py
│   │   │   └── submission.py
│   │   ├── schemas/
│   │   │   ├── admin_user.py
│   │   │   └── submission.py
│   │   ├── routers/
│   │   │   ├── auth.py
│   │   │   ├── submissions.py
│   │   │   └── admin.py
│   │   ├── services/
│   │   │   ├── roast_engine.py    # Claude API + GitHub fetching
│   │   │   ├── email_service.py   # SMTP email delivery
│   │   │   └── github_service.py  # GitHub API wrapper
│   │   └── auth/
│   │       ├── jwt.py
│   │       └── dependencies.py
│   ├── alembic/
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── SubmissionForm.tsx
│   │   │   ├── RoastResult.tsx
│   │   │   └── StatusPoller.tsx
│   │   ├── pages/
│   │   │   ├── HomePage.tsx
│   │   │   ├── ResultPage.tsx
│   │   │   └── admin/
│   │   │       ├── LoginPage.tsx
│   │   │       ├── DashboardPage.tsx
│   │   │       └── StatsPage.tsx
│   │   ├── hooks/
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── context/
│   │   └── types/
│   │       └── index.ts
│   └── package.json
├── .claude/
│   └── commands/
├── skills/
├── agents/
└── PRPs/
```

---

## Code Standards

### Python (Backend)
```python
# ALWAYS use type hints
def get_submission(db: Session, submission_id: UUID) -> Submission:
    pass

# ALWAYS use async endpoints
@router.post("/submissions")
async def create_submission(
    data: SubmissionCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> SubmissionResponse:
    pass

# Background tasks for non-blocking roast generation
background_tasks.add_task(roast_engine.process, submission_id, db)
```

### TypeScript (Frontend)
```typescript
// ALWAYS define interfaces — NO any types
interface Submission {
  id: string;
  github_url: string;
  student_email: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  roast_result?: string;
  roast_score?: number;
}

const fetchSubmission = async (id: string): Promise<Submission> => { ... };
```

---

## Module-Specific Rules

### Submission Module
- GitHub URL must match pattern: `https://github.com/{owner}/{repo}`
- Status flow: pending → processing → completed | failed
- Never block the HTTP response on roast generation — always use BackgroundTasks
- Frontend polls GET /api/submissions/{id} every 3 seconds until status is terminal

### Roast Engine
- Always use `claude-sonnet-4-6` model for roast generation
- Roast must be at minimum 200 words
- Brutality score must be an integer 1-10
- If GitHub repo is private or 404, set status to failed with a friendly error_message
- Fetch README, top-level file tree, and primary language before prompting Claude

### Email Service
- Send email only after roast is complete and stored in DB
- Always include result page link in email body
- Use HTML template — never plain text
- Log failures but do not crash the background task (set status to failed)

### Admin Panel
- All /admin/* and /api/admin/* routes require valid JWT
- Seed a default admin user on first startup (from env vars ADMIN_EMAIL, ADMIN_PASSWORD)

---

## Forbidden Patterns

### Backend
- Never use `print()` — use `logging` module
- Never store passwords in plain text — use bcrypt
- Never hardcode secrets — use environment variables via `config.py`
- Never block on roast generation in the HTTP request handler

### Frontend
- Never use `any` type
- Never leave `console.log` in production code
- Never use inline styles — use Chakra UI props
- Never poll indefinitely — stop polling after status is `completed` or `failed`

---

## API Conventions

- All endpoints prefixed with `/api/`
- Public endpoints: `/api/submissions` (POST, GET by ID)
- Admin endpoints: `/api/admin/*` (JWT required)
- Auth endpoints: `/api/auth/*`
- HTTP status codes:
  - 200: Success
  - 201: Created
  - 400: Bad Request (validation error)
  - 401: Unauthorized
  - 404: Not Found
  - 429: Too Many Requests (rate limit)
  - 500: Internal Server Error

---

## Authentication

### JWT Configuration
- Access token expires: 60 minutes
- Algorithm: HS256
- Admin-only: students use the public form without any auth

### Seeded Admin
On startup, if no admin user exists, create one using:
- `ADMIN_EMAIL` env var
- `ADMIN_PASSWORD` env var (bcrypt-hashed before storing)

---

## Environment Variables

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/social_eagle_roaster

# Auth
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Admin seed
ADMIN_EMAIL=admin@socialeagleroaster.com
ADMIN_PASSWORD=change-me-in-production

# Claude AI
ANTHROPIC_API_KEY=sk-ant-...

# GitHub API (optional — increases rate limit)
GITHUB_TOKEN=ghp_...

# Email SMTP
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAIL_FROM=Social Eagle Roaster <noreply@socialeagleroaster.com>

# Frontend
VITE_API_URL=http://localhost:8000
```

---

## Development Commands

```bash
# Backend
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev

# Docker
docker-compose up -d

# Tests
pytest backend/tests -v

# Linting
ruff check backend/
cd frontend && npm run lint && npm run type-check
```

---

## Commit Message Format

```
feat(submission): add GitHub URL validation
fix(roast): handle private repo 404 gracefully
feat(email): add HTML email template for roast delivery
feat(admin): add submission list with status filter
```

---

## Workflow

```
1. Edit INITIAL.md (done)
2. /generate-prp INITIAL.md
3. /execute-prp PRPs/social-eagle-roaster-prp.md
```

---

## Skills Reference

| Task | Skill |
|------|-------|
| Database models | skills/DATABASE.md |
| API + Auth | skills/BACKEND.md |
| React + UI | skills/FRONTEND.md |
| Testing | skills/TESTING.md |
| Deployment | skills/DEPLOYMENT.md |

---

## Agents

| Agent | Role |
|-------|------|
| DATABASE-AGENT | Models + migrations (Submission, AdminUser) |
| BACKEND-AGENT | API endpoints, roast engine, email service |
| FRONTEND-AGENT | Submission form, result page, admin UI |
| DEVOPS-AGENT | Docker + environment config |
| TEST-AGENT | Unit + integration tests |
| REVIEW-AGENT | Security + code quality audit |

---

## Validation

```bash
ruff check backend/ && pytest
npm run lint && npm run type-check
docker-compose build
```
