# Proofwright — AI CV / Resume Generator

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-yellow" alt="License: MIT" />
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/react-18-blue" alt="React 18" />
  <img src="https://img.shields.io/badge/typescript-5-blue" alt="TypeScript 5" />
  <img src="https://img.shields.io/badge/FastAPI-✓-009688" alt="FastAPI" />
  <img src="https://img.shields.io/badge/MongoDB-✓-47A248" alt="MongoDB" />
  <img src="https://img.shields.io/badge/PRs-welcome-brightgreen" alt="PRs Welcome" />
</p>

Zero-cliché, ATS-safe, AI-powered CV generator with job search, cover letters and interview preparation.

## Stack
- **Frontend**: React 18 + TypeScript + Tailwind CSS (Vite), Zustand, TanStack Query, Axios
- **Backend**: Python 3.10+ (Docker image uses 3.12) + FastAPI, all routes under `/api/v1`
- **Database**: MongoDB 7 (Motor async driver)
- **AI**: Groq chat completions (configurable model)
- **PDF**: Playwright/Chromium HTML→PDF + ReportLab, QR verification, PDF/A option, DOCX/TXT export
- **Auth**: HttpOnly cookie JWT session (browser) + optional bearer token for mobile/non-cookie clients

**Integrating Proofwright into another web application?** See [INTEGRATION.md](INTEGRATION.md) for the
headless API, reverse-proxy, embedding and public-CV integration models.

---

## Quick Start

### 1. Clone and configure
```bash
cp .env.example .env
# Edit .env — set GROQ_API_KEY, GROQ_MODEL, JWT_SECRET and the ADMIN_* values
```

### 2. Run with Docker Compose
```bash
docker-compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

### 3. First login
The super admin is created on first boot from `ADMIN_USERNAME` / `ADMIN_EMAIL` /
`ADMIN_PASSWORD` and is flagged `must_change_password`. Change the password at first login.

The database is not seeded by `mongo-init.js`; indexes and the admin user are created by the
backend on startup.

---

## Local Development (without Docker)

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium   # required for HTML→PDF export
cp ../.env.example .env           # fill in values
uvicorn main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Vite serves on `0.0.0.0:5173` and proxies `/api` to `VITE_API_URL` (default
`http://localhost:8000`). The app itself calls `VITE_API_URL` directly with credentials, so that
value must be the origin the browser can reach.

### Tests
```bash
cd backend
pip install -r requirements-dev.txt
pytest
```

The suite runs the real FastAPI app against an in-memory MongoDB (`mongomock-motor`), so it needs
no MongoDB, Groq key or Chromium. The same CI job runs `ruff check .` before the tests
(`.github/workflows/backend-tests.yml`), and `.github/workflows/frontend-ci.yml` runs `npm run lint`,
`tsc --noEmit` and `npm run build` on every push and pull request that touches `frontend/`.
Both workflows also run a non-blocking dependency audit, Dependabot opens weekly bumps, and every
`uses:` is pinned to a commit SHA. Backup, restore and uptime procedures live in
[docs/OPERATIONS.md](docs/OPERATIONS.md).

To reproduce the whole gate locally:

```bash
cd backend && ruff check . && pytest && cd ../frontend && npm run lint && npx tsc --noEmit && npm run build
```

Unhandled backend exceptions are reported to Sentry when `SENTRY_DSN` is set (see
`app/utils/error_tracking.py`); without it the hook is a no-op.

---

## Environment Variables

Settings are loaded by Pydantic from `.env` (or process environment).

| Variable | Description |
|---|---|
| `ENV` | `development` or `production` (production enables HTTPS redirect, secure cookies and startup secret checks) |
| `MONGO_URL` | MongoDB connection string |
| `DB_NAME` | Database name (default `proofwright`) |
| `JWT_SECRET` | JWT signing secret. **Required in production**; in development a random per-process secret is generated, so sessions die on restart |
| `JWT_EXPIRE_MINUTES` | Token lifetime, default `1440` (24 hours) |
| `GROQ_API_KEY` | Groq API key (required for AI features, required in production) |
| `GROQ_MODEL` | Groq model name (required — no default) |
| `FRONTEND_URL` | Public frontend base URL, used for OAuth redirects, QR/public links and the sitemap |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins. Wildcards are rejected at startup; always list explicit origins |
| `ADMIN_USERNAME` / `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Bootstrap super admin (password required in production) |
| `MEDIA_DIR` | Directory for interview recordings (default `media`, mount a volume in production) |
| `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` | Adzuna job provider keys (optional) |
| `RAPIDAPI_KEY` / `RAPIDAPI_HOST` | RapidAPI job provider keys (optional) |
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | Google OAuth login (optional) |
| `LINKEDIN_CLIENT_ID` / `LINKEDIN_CLIENT_SECRET` | LinkedIn OAuth login (optional) |
| `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` / `VAPID_CLAIM_EMAIL` | Web push keys (optional) |
| `SENDHIIV_API_KEY` / `SENDHIIV_FROM_ADDRESS` / `SENDHIIV_FROM_NAME` | Admin email sending (optional) |
| `SENTRY_DSN` | Error tracking endpoint (optional). Unset disables it; when set, unhandled backend exceptions are reported with the request path and method only |
| `SENTRY_RELEASE` / `SENTRY_TRACES_SAMPLE_RATE` | Optional release tag and performance-sampling rate (default `0`, errors only) |
| `VITE_API_URL` | Frontend build/runtime API origin |
| `VITE_FORMSPREE_ENDPOINT` | Landing-page contact form endpoint (optional) |
| `VITE_VAPID_PUBLIC_KEY` | Public VAPID key exposed to the browser |

OAuth callback URLs to register with the providers:
`{API_ORIGIN}/api/v1/auth/oauth/{google|linkedin}/callback`.

---

## Features

### CV Builder
- 10 structured sections: Personal Info, Summary, Skills, Experience, Education, Certifications, Projects, Awards, Languages, Volunteer
- Targeting context per CV: career level, industry, target role, pasted job description
- AI interview mode — answer questions, AI builds the structure
- Import an existing PDF or Proofwright JSON export
- AI Assist panel: chat, apply edits, align to a job description, per-section suggestions, tone adjustment
- ATS simulation and keyword-gap analysis with saved analytics history
- Skill-gap engine with market demand data, course suggestions and peer endorsements
- 13 themes, 6 templates, 1–3 page length control
- Version history (snapshot on every update, with restore)
- PDF (with QR verification, optional PDF/A), DOCX and TXT export, cached for 1 hour
- Public / private visibility toggle with per-field redaction, plus public browse and profile pages

### Zero-Cliché Policy
The AI is instructed to **never** use: versatile, passionate, dynamic, modern, scalable, specialize,
streamline, leveraged, results-driven, team player, detail-oriented, innovative, synergy,
cutting-edge, or similar filler language.

### Cover Letters
- AI-generated tailored cover letters with tone and style control
- Match CV content to job requirements

### Job Search
- Live job search through Adzuna / RapidAPI with a MongoDB result cache
- Match CV to a posting (ATS score, present/missing keywords, verdict)
- Save jobs for later

### Interview Practice
- Behavioural, technical or full mock interviews with AI scoring
- STAR coaching, timer, voice capture, media recording (stored under `MEDIA_DIR`)
- Spaced-repetition review cards, topic heatmap, shareable result pages
- Difficulty levels and session history

### Account System
- Username + password registration (email optional), optional secret question for recovery
- Google / LinkedIn OAuth with password setting afterwards
- Sessions: HttpOnly `axiom_token` cookie; bearer token returned only when the client sends
  `X-Return-Token: true`. The SPA keeps the bearer token in `sessionStorage` (or `localStorage`
  when "remember me" is chosen) for non-cookie clients
- Token revocation list (`jti`) so logout invalidates a bearer token immediately
- GDPR data export and immediate account deletion
- Guest editor at `/guest` with session-only CV data and registration-with-CV import

### Admin Panel (`/admin`)
Dashboard, user search/roles/activation/deletion, CV browser, AI/security/export/engagement stats,
audit log, feedback, announcements, push subscriptions and email composition.

---

## Project Structure

```
proofwright/
├── backend/
│   ├── main.py                 # app factory, CORS, security headers, router mounting (/api/v1)
│   ├── requirements.txt
│   ├── Dockerfile              # python:3.12 + Chromium for Playwright
│   ├── ruff.toml
│   ├── mongo-init.js
│   └── app/
│       ├── config.py           # Pydantic settings + production guards
│       ├── database.py         # Motor client, indexes, admin bootstrap
│       ├── limiter.py          # slowapi limits (user id from bearer, else IP)
│       ├── middleware/         # auth deps, security headers, id validation
│       ├── models/schemas.py   # Pydantic request/response + CVData
│       ├── prompts/            # CV, cover letter, interview, review prompts
│       ├── routers/            # auth, cv, export, jobs, interview, public, admin, ...
│       ├── services/           # AI, ATS, PDF/DOCX, jobs, email, notifications, OAuth
│       └── utils/errors.py     # HTTP error helpers
├── frontend/
│   ├── src/
│   │   ├── api/index.ts        # Axios client (baseURL `${VITE_API_URL}/api/v1`, credentials)
│   │   ├── store/auth.ts       # Zustand auth state + session persistence
│   │   ├── types/index.ts      # CVData, CV, jobs, interview, notification types
│   │   ├── components/         # cv sections & templates, UI kit, landing, admin, jobs, interview
│   │   ├── pages/              # landing, auth, dashboard, cv, jobs, interview, public, admin
│   │   ├── hooks/              # print, media, voice, timers, tour
│   │   └── lib/                # themes, template registry, query client, markdown
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
├── scripts/                    # backup.sh, uptime-check.sh
├── docs/OPERATIONS.md          # backups, restore rehearsal, uptime, alerting
├── .env.example
├── INTEGRATION.md              # how to embed/consume Proofwright from another app
└── README.md
```

---

## API Reference

Interactive docs: `/docs` (OpenAPI schema at `/openapi.json`) when the backend is running.
Every route is mounted under **`/api/v1`** and errors use FastAPI's `{"detail": "..."}` shape.

Auth transport: the browser flow uses the HttpOnly `axiom_token` cookie (`withCredentials`).
Non-cookie clients send `Authorization: Bearer <jwt>` and must request the token by sending
`X-Return-Token: true` on login/register.

### Auth — `/api/v1/auth`
- `POST /register`, `POST /register-with-cv`, `POST /login` (5/min, 10/min)
- `POST /logout` (revokes the bearer token, clears the cookie)
- `GET /me`, `PUT /change-password`, `PUT /update-profile`
- `POST /forgot-username`, `POST /recover-account`
- `GET /download-my-data`, `DELETE /delete-account`
- `POST /set-password`, `POST /onboarding-complete`
- `GET|POST /roadmap-progress`
- `POST /change-username/init|confirm|cancel` (14-day cooldown, 15-minute edit window)
- `GET /oauth/providers`, `GET /oauth/{provider}`, `GET /oauth/{provider}/callback`

### CV — `/api/v1/cv`
- `GET ""` (list, `skip`/`limit`), `POST ""` (create)
- `GET|PUT|DELETE /{cv_id}`, `POST /{cv_id}/duplicate`
- `GET /{cv_id}/history`, `POST /{cv_id}/history/restore`
- `GET /{cv_id}/analytics`, `POST /{cv_id}/analytics`
- `GET /my-endorsements`

### AI (CV) — `/api/v1/cv/ai` (auth required, 20/min)
- `POST /chat`, `POST /chat/stream` (SSE)
- `POST /generate-summary`, `POST /edit`, `POST /adjust-tone`
- `POST /match-job`, `POST /review`, `POST /ats-preview`
- `POST /optimize-bullets`, `POST /keyword-gap`, `POST /skill-gap`, `POST /section-suggestions`
- `POST /skill-endorsements`, `GET|DELETE /skill-endorsements/{skill_name}`
- `GET /courses/{skill_name}`
- `POST /api/v1/cv/upload-cv` — PDF or JSON import (5 MB max), returns `{ "data": CVData }`

### Export — `/api/v1/export`
- `GET /export/{cv_id}?format=pdf|docx|txt`
- `GET /export-public/{username}/{slug}?format=pdf|docx|txt`
- `GET /pdf/{cv_id}?pdfa=true`, `GET /public-pdf/{username}/{slug}?pdfa=true`
- `POST /html-pdf` (auth, HTML→PDF), `POST /pdf-preview` / `POST /preview`
- `GET /analytics/{cv_id}`, `POST /invalidate-cache/{cv_id}`

### Public (no auth)
- `GET /api/v1/public/cv/{username}/{slug}` — redacted public CV JSON
- `GET /api/v1/public/profile/{username}`
- `GET /api/v1/public/cvs/browse?q=&skills=&page=&per_page=`
- `GET /api/v1/public/sitemap.xml`

### Jobs — `/api/v1/jobs`
- `GET /search?q=&location=&remote=&region=&nigeria_state=&page=&per_page=`
- `POST /match-cv`, `POST /cover-letter`
- `GET /saved`, `POST /saved/{job_id}`, `DELETE /saved/{job_id}`
- `GET /{job_id}`

### Interview — `/api/v1/interview`
- `POST /start`, `POST /answer`
- `GET /sessions`, `GET /sessions/{id}`, `POST /sessions/{id}/pause`
- `POST /sessions/{id}/share`, `GET|DELETE /shared/{share_token}`
- `POST /upload-recording/{session_id}`, `GET /recordings/{file_name}`
- `POST /review/generate`, `GET /review/cards`, `GET /review/cards/all`, `POST /review/rate`, `GET /review/stats`
- `GET /topics`, `GET /difficulty?mode=`

### Comments — `/api/v1/cv/{cv_id}/comments`
- `POST ""`, `GET ""`, `GET /count`, `PUT /{comment_id}`, `DELETE /{comment_id}`

### Search — `/api/v1/search`
- `GET /?q=&limit=` — CVs and jobs

### Feedback — `/api/v1/feedback`
- `POST ""`, `GET ""`, `GET /summary`

### Notifications — `/api/v1/notifications`
- `GET ""`, `GET /count`, `PUT /{id}/read`, `PUT /read-all`
- `GET|PUT /preferences`, `GET /quiet-hours`
- `POST|DELETE /push/subscribe`, `POST /review-due-check`

### Announcements — `/api/v1/announcements`
- `GET /active`, `GET ""`, `POST ""`, `PUT /{id}`, `PUT /{id}/activate|deactivate`, `DELETE /{id}`

### Analytics — `/api/v1/analytics`
- `POST /event`, `POST /page-event`
- `GET /overview`, `GET /daily`, `GET /top-pages`, `GET /top-referrers`, `GET /hourly` (staff/admin)

### Email (staff/admin) — `/api/v1/email`
- `POST /send`, `POST /batch`

### Admin — `/api/v1/admin` (staff/admin)
Users search/roles/activate/deactivate/delete, CV browser, `stats`, `ai-stats`, `security-stats`,
`export-stats`, `engagement-stats`, `interview-stats`, push stats/subscriptions, VAPID status and
generation, `audit-log`.

### Rate limits
`slowapi`, keyed by JWT `sub` when a bearer token is present, otherwise client IP:
default **100/min**, auth **5/min** (login **10/min**), AI **20/min**.

---

## Security Notes

- Passwords hashed with bcrypt (72-byte safe truncation)
- JWT lifetime is 24 hours by default (`JWT_EXPIRE_MINUTES`); logout revokes the `jti`
- Browser sessions use an HttpOnly cookie (`Secure` + `SameSite=None` when `ENV=production`,
  `SameSite=Lax` otherwise)
- The SPA persists a bearer token in `sessionStorage` (or `localStorage` with "remember me") so
  non-cookie clients survive reloads; it is not "memory only"
- CORS requires explicit origins; `*` raises at startup, and credentials are enabled
- Production startup refuses to boot without `JWT_SECRET`, `MONGO_URL`, `ADMIN_PASSWORD` and `GROQ_API_KEY`; HTTPS redirect is enabled
- Security headers on API responses: nosniff, `X-Frame-Options: DENY`, referrer policy, restrictive CSP/Permissions-Policy
- Generated PDFs are cached in MongoDB (`pdf_cache`) for at most 1 hour; CV source data is JSON only
- Public CVs are redacted per `show_name` / `show_email` / `show_phone` / `show_experience` and carry a QR code to the verified public profile
- Interview recordings live on disk under `MEDIA_DIR` with DB-tracked TTL cleanup

---

## Integration

To consume Proofwright from an existing product — headless REST, reverse proxy/subdomain, iframe embed,
or read-only public CV embedding — read [INTEGRATION.md](INTEGRATION.md). It covers the auth
contract, CORS/cookie rules, the CV JSON schema, endpoint map, code samples, multi-tenant limits,
rate limits and deployment checklist.

---

## License

MIT
