# Social Eagle Roaster AI

> AI-powered roast-style code evaluation for AI learners

Students submit their GitHub repos -> AI generates a brutal, funny, technically accurate review -> Result delivered via email

## Quick Start

### Prerequisites
- Python 3.12+
- PostgreSQL 16+
- OpenAI API key
- Gmail account (for SMTP)

### Local Setup

```bash
# 1. Clone and install
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your credentials

# 3. Run database migrations
alembic upgrade head

# 4. Start the server
make dev
# OR
python run.py
```

### Docker Setup

```bash
cp .env.example .env
# Edit .env with your credentials
docker-compose up -d
```

### Access
- App: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Admin Login: http://localhost:8000/admin/login

## Environment Variables

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `SECRET_KEY` | JWT signing secret (change in production!) |
| `OPENAI_API_KEY` | Your OpenAI API key |
| `GITHUB_TOKEN` | Optional: GitHub PAT to increase API rate limit |
| `SMTP_USERNAME` | Gmail address for sending emails |
| `SMTP_PASSWORD` | Gmail App Password |
| `ADMIN_DEFAULT_EMAIL` | Initial admin email (seeded on startup) |
| `ADMIN_DEFAULT_PASSWORD` | Initial admin password |

## Architecture

```
FastAPI + Jinja2 + HTMX + Tailwind CSS
PostgreSQL + SQLAlchemy 2.0 + Alembic
OpenAI GPT-4o-mini for roast generation
APScheduler for deadline reminders
SMTP for email delivery
```

## Modules

1. **Auth** -- Admin login, student login/registration
2. **Batch Management** -- Create and manage cohort batches
3. **Assignment Management** -- Week-based assignments with deadlines
4. **Student Dashboard** -- View assignments, submit repos, see results
5. **GitHub Integration** -- Fetch repo content for review
6. **AI Review Engine** -- Week-specific rubric evaluation via OpenAI
7. **Email System** -- Result cards, registration confirmations, reminders
8. **Admin Dashboard** -- Full oversight of submissions and reviews
9. **Analytics** -- Charts, stats, leaderboard data
10. **Scheduler** -- Deadline checks, email retries, GitHub polling

## Development Commands

```bash
make dev          # Start with hot reload
make migrate      # Run DB migrations
make lint         # Lint with ruff
make test         # Run pytest with coverage
make docker-up    # Start with Docker
make logs         # Tail app logs
```

## Roast Output Format

Each AI review produces:
- **Score**: 1-10 brutality score
- **The Roast**: 200+ word savage-but-useful critique
- **What Worked**: 2-3 genuine positives
- **What Must Die**: 2-3 things to fix immediately
- **Your Mission**: One clear next step

Delivered by email and visible in the student dashboard.
