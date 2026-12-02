# Integrating Proofwright into another web application

This guide describes how to reuse Proofwright (CV builder + AI review + job matching + interview prep)
inside an existing product, without forking the codebase.

Everything below is verified against the code in this repository:

- All backend routes are mounted under **`/api/v1`** (`backend/main.py`).
- Auth is a **24-hour JWT** delivered as an HttpOnly cookie (`axiom_token`) and optionally as a
  bearer token in the response body when the client sends **`X-Return-Token: true`**
  (`backend/app/routers/auth.py`, `backend/app/middleware/auth.py`).
- Errors are FastAPI-style: `{"detail": "..."}` with `4xx`/`5xx` status codes.
- Rate limits are per user (JWT `sub` from a bearer token) or per client IP otherwise
  (`backend/app/limiter.py`).

---

## 1. Pick an integration model

| Model | Best for | Effort | What you get |
|---|---|---|---|
| **A. Headless REST** | You have your own UI and want Proofwright's CV schema, AI and export behind your product | Medium | Full control; you render everything |
| **B. Reverse proxy / sibling subdomain** | You want Proofwright's complete UI inside your product's navigation | Low | Entire app, first-party cookies, no CORS work |
| **C. Iframe embed** | Marketing site, portal, quick "build your CV" tab | Very low | Full UI without auth/state sharing |
| **D. Public CV embed** | Recruiter pages, talent directories, portfolio sites | Very low | Read-only CV + PDF/DOCX links |

You can combine them (for example B for the app and D for shareable public pages).

### A. Headless REST
Your app authenticates to Proofwright with a bearer token, stores the CV JSON in Proofwright through
`/api/v1/cv`, calls the AI endpoints, and streams PDF/DOCX exports back to your users. Users can be
invisible to Proofwright's own UI, or you can link them to it later.

### B. Reverse proxy / sibling subdomain (recommended when you want the UI)
Serve Proofwright's built SPA and the API from **one origin**:

```
https://careers.example.com/          -> frontend/dist (SPA fallback to index.html)
https://careers.example.com/api/v1/*  -> Proofwright backend (FastAPI :8000)
```

Because the cookie is now first-party, `SameSite` restrictions, third-party cookie blocking and
CORS all disappear. Build the frontend with `VITE_API_URL=https://careers.example.com` (Vite bakes
`import.meta.env` at build time, so rebuild per environment).

> A cookie set by `api.example.com` is **not** sent to `app.example.com`: the cookie has no `Domain`
> attribute and the code does not expose one. Cross-subdomain SSO therefore needs model A or B,
> not shared cookies.

### C. Iframe embed
The SPA ships no `X-Frame-Options`/`frame-ancestors` header (only API responses carry
`X-Frame-Options: DENY`), so the frontend can be framed. Caveats:

- Browsers block third-party cookies inside cross-site iframes, so the framed app falls back to its
  bearer-token mode. The token lives in the iframe's own storage and is not visible to the parent.
- Proofwright does **not** expose a `postMessage` API. The parent page cannot read the finished CV or
  login state out of the frame; if you need that, use model A or add a small bridge you own.
- Your own page's CSP must allow the frame (`frame-src https://cv.example.com`).

### D. Public CV embed
Public CVs need no auth and are redacted server-side according to the owner's privacy flags
(`show_name`, `show_email`, `show_phone`, `show_experience`). See §6.4.

---

## 2. Deploy the backend

### Runtime requirements

| Component | Requirement |
|---|---|
| Python | 3.10+ (the Docker image uses 3.12) |
| MongoDB | 7.x with auth; indexes are created on startup |
| Chromium | Required for HTML→PDF. `python -m playwright install chromium`, or use `backend/Dockerfile` |
| Disk | `MEDIA_DIR` for interview recordings (mount a volume) |
| Egress | `api.groq.com` for AI, optional Adzuna/RapidAPI for job search, optional OAuth providers |

### Minimal production environment

```dotenv
ENV=production
MONGO_URL=mongodb://user:pass@mongo:27017/proofwright?authSource=admin
DB_NAME=proofwright
JWT_SECRET=<64+ random chars>
JWT_EXPIRE_MINUTES=1440
GROQ_API_KEY=<key>
GROQ_MODEL=<model name>
FRONTEND_URL=https://careers.example.com
ALLOWED_ORIGINS=https://careers.example.com
ADMIN_USERNAME=<admin>
ADMIN_EMAIL=<admin@example.com>
ADMIN_PASSWORD=<strong password>
MEDIA_DIR=/data/proofwright-media
```

Production startup **refuses to boot** if `JWT_SECRET`, `MONGO_URL`, `ADMIN_PASSWORD` or
`GROQ_API_KEY` is missing, or if `ALLOWED_ORIGINS` contains `*`
(`backend/main.py::_enforce_production_secrets`).

If you use `docker-compose.yml`, remember it only forwards a subset of env vars
(`MONGO_URL`, `JWT_SECRET`, `GROQ_API_KEY`, `FRONTEND_URL`, `ADMIN_*`) to the backend container —
add any extra variables to the `backend.environment` list.

### CORS for model A

```
ALLOWED_ORIGINS=https://app.example.com,https://staging.example.com
```

`allow_credentials=True` is enabled, so origins must be explicit — never `*`. Requests from any
other origin are rejected by the browser.

### Health checks

- `GET /health` → `{"status":"ok","service":"Proofwright API","playwright":true|false|null}`; returns
  `503` if MongoDB does not answer. `playwright: null` means the browser has not been started yet
  (it is lazy — the first HTML→PDF export starts it).
- `GET /` → service banner.
- `GET /docs`, `GET /openapi.json` → schema (consider blocking these at your edge in production).

---

## 3. Auth contract

### Two transports, same JWT

| Transport | How | Who uses it |
|---|---|---|
| HttpOnly cookie `axiom_token` | Set automatically on `POST /auth/login`, `/register`, `/register-with-cv` | Proofwright's SPA |
| `Authorization: Bearer <jwt>` | Read from the header; issued in the response body **only** when `X-Return-Token: true` is sent on login/register | Your server, mobile apps, iframes |

Priority: cookie first, then bearer header (`_extract_token`). Middleware also honours a revoke
list, so `POST /auth/logout` immediately kills a bearer token.

Cookie flags: `HttpOnly`, `Path=/`, `Secure` + `SameSite=None` when `ENV=production`,
`SameSite=Lax` otherwise. `IS_PROD` is read from `os.getenv("ENV")` at import time, not from
settings — set the real environment variable (docker-compose does this).

### Login for a headless client

```bash
curl -sS -X POST https://proofwright.example.com/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -H 'X-Return-Token: true' \
  -d '{"username":"jane","password":"correct horse"}'
```

```json
{
  "user": {
    "id": "665f...", "username": "jane", "email": "jane@example.com",
    "role": "user", "must_change_password": false, "is_active": true,
    "has_password": true, "is_first_login": false, "oauth_provider": null
  },
  "token": "eyJhbGciOi..."
}
```

Without `X-Return-Token`, the body has only `user`. Use `GET /api/v1/auth/me` to validate a token
at startup.

### Roles

`user` < `staff` < `admin` < `superadmin`. Admin/staff endpoints (`/admin/*`, `/analytics/*`
aggregates, `/email/*`) are gated by `require_role`. Your integration should create one Proofwright
`user` per end user; use `staff`/`admin` only for your own operators.

### SSO from your existing app

Three workable patterns, in order of preference:

1. **Server-side credential exchange (recommended).** Your backend holds an Proofwright account per
   user and logs in with `X-Return-Token` server-side, keeping the token in your session store.
   Your frontend never sees it; your BFF proxies calls to Proofwright.
2. **Guest-first, account on demand.** Let users build a CV in Proofwright's guest editor, then call
   `POST /api/v1/auth/register-with-cv` from your app to materialise an account with that CV.
3. **Deep-link handoff.** Proofwright's OAuth callback already redirects to
   `{FRONTEND_URL}/oauth/callback?token=<jwt>`, and `OAuthCallbackPage` accepts a `token` query
   parameter. You can reuse that contract for a handoff, but a JWT in a URL is visible in
   history, referrers and logs. If you do it: short-lived tokens only, `Referrer-Policy: no-referrer`
   on the redirect, and rotate `JWT_SECRET`/revoke on abuse. Prefer 1 or 2.

Proofwright has no SAML/OIDC provider mode and no "mint a token for arbitrary user" endpoint. Do not
try to forge tokens; issue them only through Proofwright's own auth routes.

### User identity mapping

Proofwright usernames are unique case-insensitively, 3–30 chars, `[A-Za-z0-9_-]`. Keep a mapping table in
your app (`external_user_id → proofwright_user_id/username`). Do not try to force your own user IDs into
Proofwright — IDs are Mongo ObjectIds. If your users change usernames, propagate with
`POST /api/v1/auth/change-username/*` (14-day cooldown) or keep your own display name and leave the
Proofwright username stable.

---

## 4. Data contract

### CV payload (`CVData`)

```json
{
  "personal_info": {
    "full_name": "Jane Doe", "job_title": "Backend Engineer",
    "email": "jane@example.com", "phone": "+234...", "location": "Lagos, Nigeria",
    "linkedin": "", "github": "", "portfolio": "", "website": ""
  },
  "summary": "Two to four sentences.",
  "skills": ["Python", "FastAPI"],
  "experience": [
    {
      "company": "Acme", "role": "Engineer",
      "start_date": "2022-01", "end_date": "", "current": true,
      "description": "One-line scope.",
      "achievements": ["Reduced p95 latency 38% by ..."]
    }
  ],
  "education": [
    { "institution": "Uni", "degree": "BSc", "field": "CS",
      "start_date": "2018", "end_date": "2022", "grade": "2:1", "description": "" }
  ],
  "certifications": [
    { "name": "AWS SAA", "issuer": "AWS", "date": "2024", "expiry": "",
      "credential_id": "", "url": "" }
  ],
  "projects": [
    { "name": "Indexer", "description": "", "technologies": ["Rust"],
      "url": "", "start_date": "", "end_date": "" }
  ],
  "awards": [{ "title": "", "issuer": "", "date": "", "description": "" }],
  "languages": [{ "language": "English", "proficiency": "Native" }],
  "volunteer": [{ "organization": "", "role": "", "start_date": "", "end_date": "", "description": "" }],
  "job_description": "",
  "career_level": "mid",
  "industry": "tech",
  "target_role": "Senior Backend Engineer"
}
```

`career_level` ∈ `student | graduate | mid | senior | career_switch | executive` (empty = general).
`industry` ∈ `tech | business | marketing | health | creative | engineering | education | legal | general`.
An empty string means "no level/industry-specific prompt injection". All fields are optional on
input; missing values default to empty (`CVData` in `backend/app/models/schemas.py`).

### CV object returned by the API

```json
{
  "id": "665f...", "owner_id": "665e...", "owner_username": "jane",
  "title": "Backend Engineer CV", "data": { "...": "CVData" },
  "is_public": false, "show_name": true, "show_email": false, "show_phone": false,
  "show_experience": true, "theme": "minimal", "page_count": 1,
  "template": "standard", "slug": null,
  "created_at": "2026-01-01T10:00:00+00:00", "updated_at": "2026-01-01T10:00:00+00:00"
}
```

Themes: `minimal`, `classic`, `sharp`, `executive`, `nordic`, `terracotta`, `forest`, `royal`,
`midnight`, `sunrise`, `sage`, `charcoal`, `amber`.
Templates: `standard`, `atlas`, `horizon`, `pulse`, `grid`, `minimal-pro` (see
`frontend/src/lib/cvTemplateRegistry.ts` / `cvThemes.ts`). Persist these strings if you re-render
through Proofwright's export endpoints; they only affect PDF/HTML output.

### Errors

```json
{ "detail": "Invalid or expired token" }
```

Common codes: `400` validation, `401` missing/expired/revoked token, `403` wrong owner or role,
`404` unknown CV/job/user, `413` upload too large, `429` rate limited, `503` database down.

---

## 5. Endpoint map for integrators

| Need | Endpoint |
|---|---|
| Login / token | `POST /api/v1/auth/login` (+ `X-Return-Token: true`) |
| Who am I | `GET /api/v1/auth/me` |
| Logout (revoke) | `POST /api/v1/auth/logout` |
| List / create CV | `GET /api/v1/cv`, `POST /api/v1/cv` |
| Read / update / delete CV | `GET|PUT|DELETE /api/v1/cv/{id}` |
| Duplicate / history / restore | `POST /api/v1/cv/{id}/duplicate`, `GET /api/v1/cv/{id}/history`, `POST /api/v1/cv/{id}/history/restore` |
| Import PDF/JSON | `POST /api/v1/cv/upload-cv` (multipart `file`, ≤5 MB) |
| AI chat / edit / tone | `POST /api/v1/cv/ai/chat`, `/ai/edit`, `/ai/adjust-tone` |
| AI review / ATS | `POST /api/v1/cv/ai/review`, `/ai/ats-preview` |
| Job match / keyword gap | `POST /api/v1/cv/ai/match-job`, `/ai/keyword-gap`, `POST /api/v1/jobs/match-cv` |
| Skill gap / courses | `POST /api/v1/cv/ai/skill-gap` (auth), `GET /api/v1/cv/ai/courses/{skill}` (public) |
| Cover letter | `POST /api/v1/jobs/cover-letter` |
| Job search / saved | `GET /api/v1/jobs/search`, `GET|POST|DELETE /api/v1/jobs/saved[...]` |
| Interview session | `POST /api/v1/interview/start`, `/answer`, `GET /api/v1/interview/sessions/{id}` |
| Export CV | `GET /api/v1/export/export/{id}?format=pdf|docx|txt` |
| Export public CV | `GET /api/v1/export/export-public/{username}/{slug}?format=...` |
| PDF/A | `GET /api/v1/export/pdf/{id}?pdfa=true` |
| HTML→PDF | `POST /api/v1/export/html-pdf` (auth, ≤5 MB HTML) |
| Public CV / profile / browse | `GET /api/v1/public/cv/{username}/{slug}`, `/profile/{username}`, `/cvs/browse` |
| Notifications | `GET /api/v1/notifications`, `PUT /api/v1/notifications/{id}/read` |

Login-specific request bodies:

```jsonc
// POST /cv/ai/review
{ "cv_data": { /* CVData */ }, "job_description": "optional" }

// POST /cv/ai/keyword-gap and /jobs/match-cv
{ "cv_data": { /* CVData */ }, "job_description": "required" }

// POST /cv/ai/skill-gap
{ "cv_data": { /* CVData */ }, "target_role": "Data Engineer" }

// POST /jobs/cover-letter
{ "cv_data": { /* CVData */ }, "job_title": "Backend Engineer",
  "company": "Acme", "job_description": "..." }

// POST /interview/start
{ "cv_id": "<id>", "mode": "behavioural", "use_star": true, "job_description": "optional" }
```

---

## 6. Recipes

### 6.1 Headless TypeScript client

Node 18+ (global `fetch`), no dependencies.

```ts
type Json = Record<string, unknown>;

export class ProofwrightClient {
  private token: string | null = null;

  constructor(private readonly baseUrl: string) {}

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const res = await fetch(`${this.baseUrl}/api/v1${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(this.token ? { Authorization: `Bearer ${this.token}` } : {}),
        ...(init.headers ?? {}),
      },
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(`Proofwright ${res.status}: ${(body as Json).detail ?? res.statusText}`);
    }
    return (await res.json()) as T;
  }

  async login(username: string, password: string) {
    const data = await this.request<{ user: Json; token?: string }>("/auth/login", {
      method: "POST",
      headers: { "X-Return-Token": "true" },
      body: JSON.stringify({ username, password }),
    });
    if (!data.token) throw new Error("Proofwright did not return a bearer token");
    this.token = data.token;
    return data.user;
  }

  logout() {
    return this.request("/auth/logout", { method: "POST" });
  }

  createCv(title: string, data: Json) {
    return this.request<{ id: string }>("/cv", {
      method: "POST",
      body: JSON.stringify({ title, data, is_public: false, theme: "minimal", page_count: 1 }),
    });
  }

  review(cvData: Json, jobDescription?: string) {
    return this.request("/cv/ai/review", {
      method: "POST",
      body: JSON.stringify({ cv_data: cvData, job_description: jobDescription ?? null }),
    });
  }

  keywordGap(cvData: Json, jobDescription: string) {
    return this.request("/cv/ai/keyword-gap", {
      method: "POST",
      body: JSON.stringify({ cv_data: cvData, job_description: jobDescription }),
    });
  }

  /** Returns the raw file bytes (PDF default). */
  async exportCv(cvId: string, format: "pdf" | "docx" | "txt" = "pdf") {
    const res = await fetch(
      `${this.baseUrl}/api/v1/export/export/${cvId}?format=${format}`,
      { headers: this.token ? { Authorization: `Bearer ${this.token}` } : {} },
    );
    if (!res.ok) throw new Error(`Export failed: ${res.status}`);
    return new Uint8Array(await res.arrayBuffer());
  }
}
```

Import an existing CV, then create the record:

```ts
const fd = new FormData();
fd.append("file", pdfFile); // .pdf or .json, ≤5 MB
const res = await fetch(`${base}/api/v1/cv/upload-cv`, {
  method: "POST",
  headers: { Authorization: `Bearer ${token}` }, // do NOT set Content-Type
  body: fd,
});
const { data } = await res.json();      // CVData
await proofwright.createCv("Imported CV", data);
```

### 6.2 Express BFF proxy (first-party cookie)

Keeps Proofwright's cookie on your origin and keeps the Proofwright origin off the browser.

```ts
import express from "express";

const app = express();
const Proofwright = "https://careers.example.com"; // the public Proofwright origin (model B)

app.use("/proofwright-api", express.json(), async (req, res) => {
  const upstream = await fetch(`${Proofwright}/api/v1${req.url}`, {
    method: req.method,
    headers: {
      "content-type": req.headers["content-type"] ?? "application/json",
      // Forward the browser's Proofwright cookie if you are fronting the same origin
      cookie: req.headers.cookie ?? "",
    },
    body: ["GET", "HEAD"].includes(req.method) ? undefined : JSON.stringify(req.body),
  });

  const setCookie = upstream.headers.getSetCookie?.() ?? [];
  if (setCookie.length) res.setHeader("Set-Cookie", setCookie);
  res.status(upstream.status);
  res.setHeader("content-type", upstream.headers.get("content-type") ?? "application/json");
  res.send(Buffer.from(await upstream.arrayBuffer()));
});
```

For file downloads (`/export/...`) skip `express.json()` and pipe the body through unchanged.

### 6.3 Iframe embed

```html
<div style="position:relative;width:100%;max-width:1280px">
  <iframe
    src="https://cv.example.com/guest"
    title="Build your CV with Proofwright"
    style="width:100%;height:900px;border:0"
    allow="clipboard-write"
    loading="lazy"
  ></iframe>
</div>
```

Routes worth framing: `/guest` (no account, session-only), `/login`, `/register`,
`/cv/:username/:slug` (public CV). Add `frame-src https://cv.example.com` to your CSP and note the
no-`postMessage` limitation from §1C.

### 6.4 Public CV embed (no auth)

```html
<article id="cv-card">Loading…</article>
<script type="module">
  const res = await fetch(
    "https://cv.example.com/api/v1/public/cv/jane/backend-engineer"
  );
  if (res.ok) {
    const cv = await res.json();
    const { full_name, job_title, location } = cv.data.personal_info;
    document.getElementById("cv-card").innerHTML = `
      <h2>${full_name || cv.title}</h2>
      <p>${job_title}${location ? ` · ${location}` : ""}</p>
      <p>${cv.data.summary}</p>
      <ul>${cv.data.skills.slice(0, 8).map((s) => `<li>${s}</li>`).join("")}</ul>
      <a href="https://cv.example.com/cv/jane/backend-engineer">Open full CV</a> ·
      <a href="https://cv.example.com/api/v1/export/export-public/jane/backend-engineer?format=pdf">PDF</a> ·
      <a href="https://cv.example.com/api/v1/export/export-public/jane/backend-engineer?format=docx">DOCX</a>
    `;
  }
</script>
```

Redacted fields arrive as empty strings, so always fall back to the CV title. Owners control
visibility per CV with `is_public` plus the `show_*` flags.

### 6.5 Guest CV → account handoff

```ts
// Guest data lives in the browser session while the user is unregistered.
await fetch(`${proofwright}/api/v1/auth/register-with-cv`, {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-Return-Token": "true" },
  body: JSON.stringify({
    username: "jane_doe",
    password: "…",
    email: "jane@example.com",           // optional
    cv_title: "My CV",
    cv_data: guestCvData,
  }),
});
```

This creates the user with `is_first_login: false` and inserts the CV in one call. Validation
matches `/auth/register` (username pattern/length, unique username and email, password 6–72).

---

## 7. Multi-tenancy and data isolation

Proofwright is a **single-tenant application with per-user isolation**, not a multi-tenant SaaS:

- Every CV, saved job, notification and interview session is scoped by `owner_id`/`user_id` and
  checked in each route; there are no "organisations" or team workspaces.
- Public CVs are globally browsable through `/api/v1/public/cvs/browse`.
- Admin endpoints (`/api/v1/admin/*`) can read all users and CVs. Never give your end users a
  `staff`/`admin`/`superadmin` role.
- Interviews are tied to a `cv_id`, so one Proofwright account per end user keeps data clean.

If you need tenant isolation, run **one Proofwright deployment per tenant** (separate Mongo database and
`JWT_SECRET`), or keep tenant data in your own system and use Proofwright only for the AI/export calls
in model A.

---

## 8. Limits, quotas and cost control

| Limit | Value | Scope |
|---|---|---|
| Default API | 100/min | Per user (bearer `sub`) or IP |
| Register / recover / change-password | 5/min | Per IP when unauthenticated |
| Login | 10/min | Per IP when unauthenticated |
| AI endpoints | 20/min | Per user or IP |
| Upload | 5 MB | `POST /cv/upload-cv` |
| HTML→PDF payload | 5 MB | `POST /export/html-pdf` |
| Page count | 1–3 | `CVCreate.page_count` |

`slowapi` storage is in-process, so behind multiple backend replicas the effective limit is
per replica. Budget Groq tokens yourself: each AI call is a Groq completion billed to your
`GROQ_API_KEY`; key prompts are in `backend/app/prompts/` if you need to estimate length.

---

## 9. Events and notifications

There are **no outbound webhooks or event streams**. Integration options:

- Poll `GET /api/v1/notifications?skip=0&limit=50` and `GET /api/v1/notifications/count`.
- Use Proofwright's web push: `POST /api/v1/notifications/push/subscribe` with the browser's
  `PushSubscription` (requires `VAPID_*` keys). Subscriptions are per user and per browser.
- Stream AI chat tokens from `POST /api/v1/cv/ai/chat/stream` (SSE) if you proxy it; proxies must
  not buffer that route.
- Listen to your own DB changes; Proofwright writes CVs synchronously through the REST API.

---

## 10. Operations

- **Statelessness:** API requests are stateless except for `MEDIA_DIR` (interview recordings on
  local disk), the in-process rate limiter, and the lazy Playwright browser. Run one replica per
  node with a shared Mongo, or mount `MEDIA_DIR` on shared storage.
- **PDF generation:** the first HTML→PDF request starts Chromium (hundreds of MB RAM). Cache hits
  are served from MongoDB (`pdf_cache`, 1-hour TTL) and invalidated by
  `POST /api/v1/export/invalidate-cache/{cv_id}` — Proofwright calls this after CV updates.
- **Backups:** MongoDB is the system of record (users, CV JSON, history, analytics). Back up
  `MEDIA_DIR` only if interview recordings matter to you.
- **Migrations:** indexes and the super admin are created at startup; there are no migration
  scripts. Keep `MONGO_URL`/`DB_NAME` stable across releases.
- **Upgrades:** all routes are versioned under `/api/v1`. Watch for additive fields in `CVData`;
  unknown fields you send are ignored by Pydantic defaults, but always send the documented shape.

---

## 11. Security checklist for the host application

- [ ] `ENV=production`, HTTPS only; `ALLOWED_ORIGINS` lists exact origins (no `*`).
- [ ] Long random `JWT_SECRET`; rotate on suspected leak (invalidates all sessions).
- [ ] Never ship `GROQ_API_KEY`, `JWT_SECRET` or admin credentials to the browser.
- [ ] Keep bearer tokens server-side when possible; never log `Authorization` headers or
      `?token=` URLs.
- [ ] Create end users with role `user`; reserve `staff`/`admin` for operators.
- [ ] Block `/docs` and `/openapi.json` at your edge if the API is public.
- [ ] Rate limit your own BFF as well — Proofwright's limiter is a backstop, not a WAF.
- [ ] If embedding, set `frame-src` deliberately and be aware the app has no `postMessage` bridge.
- [ ] Treat `<` `>` and HTML from CV text as untrusted when rendering public CV data yourself
      (Proofwright's own PDF pipeline escapes it).
- [ ] For GDPR-style deletion, call `DELETE /api/v1/auth/delete-account` (removes CVs, history,
      jobs, notifications, interviews) rather than deleting Mongo documents by hand.

---

## 12. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Browser requests fail with CORS, cookie not set | Origin missing from `ALLOWED_ORIGINS`, or `withCredentials` not enabled client-side |
| Cookie set but `/auth/me` returns 401 | Third-party/cross-site context, or `ENV=production` without HTTPS (`Secure` cookie dropped) |
| `401 Token revoked` after logout | Expected: `jti` revocation. Log in again for a fresh token |
| `503` from `/health` | MongoDB unreachable or wrong `MONGO_URL`/`DB_NAME` |
| Export returns 500 mentioning Playwright/Chromium | Chromium not installed in the image (`python -m playwright install chromium`) |
| PDF export times out | First request boots Chromium; warm it with one export after deploy |
| `429` during bulk AI work | 20/min AI limit per user; queue work or split across users |
| AI endpoints return 502/503 | Missing/invalid `GROQ_API_KEY`, wrong `GROQ_MODEL`, or Groq outage |
| Public CV link 404s | CV not `is_public`, or the `slug` never generated (slug is set on public create/update) |
| Frontend calls `localhost:8000` in production | `VITE_API_URL` was not set at build time; rebuild the SPA |
| Admin account missing | `ADMIN_*` empty at first boot, or the username already exists with another password |

---

## 13. Versioning

The API is exposed at `/api/v1` and reports `1.0.0` from `GET /`. Treat `CVData` additions as
backward compatible; any breaking change should ship under a new prefix rather than editing
`/api/v1` in place. Pin your integration to the OpenAPI schema (`/openapi.json`) generated by the
exact commit you deploy.
