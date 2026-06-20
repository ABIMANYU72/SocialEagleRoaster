# INITIAL.md - Social Eagle Roaster AI Product Definition

> A web app where AI learners submit their GitHub assignment link and receive an instant AI-powered ROAST-style evaluation delivered directly to their email.

---

## PRODUCT

**Name:** Social Eagle Roaster AI

**Description:** Social Eagle Roaster AI is a fun, brutally honest code evaluation tool for AI learners. Students paste their GitHub repo link, enter their email, and within seconds receive a hilariously savage (but genuinely useful) AI-powered roast of their code — delivered straight to their inbox. The roast analyzes code quality, structure, README quality, commit history, and overall effort.

**Target User:** AI Learners (bootcamp students, self-taught developers, course participants)

**Type:** SaaS

---

## TECH STACK

| Layer | Choice |
|-------|--------|
| Backend | FastAPI + Python 3.11+ |
| Frontend | React + TypeScript + Vite |
| Database | PostgreSQL + SQLAlchemy |
| Auth | JWT Email/Password (admin only — students use public form) |
| UI | Chakra UI |
| AI | Claude API (claude-sonnet-4-6) |
| Email | SMTP (Gmail) |
| Payments | None |

---

## MODULES

### Module 1: Authentication (Admin Only)

**Description:** Admin login to access the submission dashboard. Students do NOT need accounts — they use the public form.

**Models:**
```
AdminUser:
  - id: UUID
  - email: str (unique)
  - hashed_password: str
  - is_active: bool
  - created_at: datetime
```

**Endpoints:**
- POST /auth/login — Admin login, returns JWT access token
- POST /auth/logout — Revoke token
- GET /auth/me — Get current admin profile

**Pages:**
- /admin/login — Admin login page

---

### Module 2: Submission (Public)

**Description:** Public-facing form where students submit their GitHub repo URL and email to receive a roast. No login required.

**Models:**
```
Submission:
  - id: UUID
  - github_url: str (validated GitHub URL)
  - student_email: str
  - student_name: str (optional)
  - status: enum ['pending', 'processing', 'completed', 'failed']
  - roast_result: text (AI-generated roast content)
  - roast_score: int (1-10 brutality score)
  - repo_metadata: JSON (language, stars, last_commit, readme_length)
  - error_message: str (nullable, for failed submissions)
  - created_at: datetime
  - completed_at: datetime (nullable)
```

**Endpoints:**
```
POST /api/submissions         - Submit GitHub link + email (public, rate-limited)
GET  /api/submissions/{id}    - Get submission status and result (public)
```

**Pages:**
```
/              - Home page with submission form (GitHub URL + email + name)
/result/{id}   - Result page showing roast + brutality score
```

---

### Module 3: Roast Engine (Internal Service)

**Description:** Core AI service that fetches GitHub repo data and generates a roast using Claude API.

**Service Logic:**
1. Fetch repo metadata via GitHub REST API (README, file tree, languages, commits)
2. Extract key files (main code files, README, package.json / requirements.txt)
3. Send structured prompt to Claude API requesting roast + score
4. Parse response and store result
5. Trigger email delivery

**Roast Criteria:**
- Code quality and structure
- README quality (does it even have one?)
- Commit history (one giant commit? shame.)
- File organization and naming
- Error handling
- Overall effort score (1-10)

**Endpoints:**
```
POST /api/roast/trigger/{submission_id}  - Internal: start roast generation (background task)
```

---

### Module 4: Email Notification

**Description:** Sends the completed roast to the student's email in a branded HTML template.

**Service Logic:**
1. Compose HTML email with roast result + brutality score
2. Include link back to /result/{id} for web view
3. Send via SMTP
4. Update submission status to completed

**Email Content:**
- Subject: "Your Code Has Been Evaluated... Brutally. 🔥"
- Full roast text
- Brutality score (1-10)
- Link to web result page
- Encouragement footer ("We roast because we care")

---

### Module 5: Admin Panel

**Description:** Protected dashboard for admins to monitor submissions and platform health.

**Endpoints:**
```
GET /api/admin/submissions       - List all submissions (paginated, filterable by status)
GET /api/admin/submissions/{id}  - View full submission detail + roast
GET /api/admin/stats             - Platform statistics
```

**Pages:**
```
/admin/dashboard   - Submission list (status, email, GitHub URL, date, score)
/admin/stats       - Analytics: totals, avg score, top languages, trend chart
```

---

## MVP SCOPE

### Must Have (MVP — Live by end of day)
- [x] Public submission form (GitHub URL + email + optional name)
- [x] GitHub repo content fetching (README, file list, languages)
- [x] Claude AI roast generation with brutality score
- [x] Email delivery of roast to student
- [x] Result page at /result/{id}
- [x] Async processing (submit returns immediately, frontend polls for result)
- [x] Admin login + submission list

### Nice to Have (Post-MVP)
- [ ] Roast sharing to Twitter/LinkedIn
- [ ] Multiple roast styles (savage / constructive / poetic)
- [ ] Rate limiting per email (max 3 roasts/day)
- [ ] Leaderboard of most-roasted repos

---

## ACCEPTANCE CRITERIA

### Submission Flow
- [ ] Student submits GitHub URL + email via public form
- [ ] Invalid GitHub URLs are rejected with clear error
- [ ] Submission returns immediately with a submission ID
- [ ] Frontend polls /api/submissions/{id} for status updates
- [ ] Student receives roast email within 60 seconds of submission

### Roast Engine
- [ ] GitHub repo content is fetched correctly
- [ ] Claude API generates a roast of at least 200 words
- [ ] Roast includes a brutality score (1-10)
- [ ] Private/non-existent repos return a user-friendly error

### Email
- [ ] Student receives email with full roast text
- [ ] Email contains a link to the result page
- [ ] Email renders correctly (HTML, not plain text)

### Admin
- [ ] Admin can log in with email/password
- [ ] Admin can view all submissions with status and score
- [ ] Admin can view full roast for any submission

### Quality
- [ ] Rate limiting on POST /api/submissions (5 per minute per IP)
- [ ] All API endpoints return proper HTTP status codes
- [ ] Backend type hints throughout
- [ ] Frontend TypeScript strict mode passes

---

## SPECIAL REQUIREMENTS

### Security
- [x] Rate limiting on submission endpoint (prevent abuse)
- [x] GitHub URL validation (must be valid github.com URL)
- [x] Email validation before sending
- [x] Admin routes protected by JWT
- [x] All secrets in environment variables

### Integrations
- [x] Anthropic Claude API — roast generation
- [x] GitHub REST API — repo content fetching (public repos, no auth required)
- [x] SMTP — email delivery

### Performance
- [x] Roast generation runs as a FastAPI BackgroundTask (non-blocking)
- [x] Submission endpoint returns immediately with submission ID
- [x] Frontend polls every 3 seconds for status updates

---

## ENVIRONMENT VARIABLES

```env
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/social_eagle_roaster

# Auth
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Claude AI
ANTHROPIC_API_KEY=sk-ant-...

# GitHub API (optional — increases rate limit from 60 to 5000 req/hr)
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

## AGENTS

| Agent | Role | Works On |
|-------|------|----------|
| DATABASE-AGENT | Creates all models and migrations | Submission, AdminUser models |
| BACKEND-AGENT | Builds API, roast engine, email service | All modules' backends |
| FRONTEND-AGENT | Creates submission form, result page, admin UI | All modules' frontends |
| DEVOPS-AGENT | Sets up Docker, environment config | Infrastructure |
| TEST-AGENT | Writes unit and integration tests | All code |
| REVIEW-AGENT | Security and code quality audit | All code |

---

## RUN

```bash
/generate-prp INITIAL.md
/execute-prp PRPs/social-eagle-roaster-prp.md
```
