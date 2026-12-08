# Proofwright — build order

_Last updated 2026-12-08_

Ranked by **risk removed or growth unlocked ÷ effort**, under two fixed
constraints: **the jobseeker never pays**, and **Nigeria first**. Nothing here is
in progress unless it says so.

## Where things stand since this list was written

- **#6 (release gate) shipped in `01538b0`.** `ruff check .` (0 findings),
  `pytest` (45 tests), `npm run lint`, `tsc --noEmit` and `npm run build` all run
  in CI and pass on the hosted runner: backend run `47035822131`, frontend run
  `47035822114`. Sentry error tracking is wired but **inert until `SENTRY_DSN`
  is set** in the deployment.
- **#14 (hygiene) is closed.** The 187 ruff findings are gone, and so is the
  last real bug: `app/prompts/__init__.py` no longer re-exports the four
  identically named `MODEL_NAME` / `TEMPERATURE` / `MAX_TOKENS` constants, so
  `app.prompts.MODEL_NAME` cannot silently resolve to the review prompt's value.
  `PRODUCT_NAME` no longer appends " CV" on the backend only. Two deliberate
  per-file carve-outs remain in `backend/ruff.toml`, documented in
  `backend/RUFF_CLEANUP.md`: `pdf_service.py` E701/E702/E741 and `main.py` E402.
- **#15, #17 and #18 shipped as tooling, not as running infrastructure.**
  `scripts/backup.sh` (archive, media sync, checksums, retention) plus the
  restore procedure and rehearsal table in `docs/OPERATIONS.md`; a weekly
  `.github/dependabot.yml`, non-blocking `pip-audit` / `npm audit` CI steps, and
  GitHub Actions pinned to commit SHAs; and `scripts/uptime-check.sh` for
  `/health` plus the public site. What remains is operational: run one restore
  rehearsal, set `SENTRY_DSN`, and point a probe at `/health`.
- **#20 is covered where it is security-relevant.** The suite grew from 45 to 82
  tests: public-CV redaction and browse cards, profile contact gating, the
  sitemap, interview session ownership, share create/reuse/revoke, share-link
  expiry, expired sessions, job-cache isolation per `nigeria_state`, saved-job
  ownership, admin role gating with the audit record, and the AI quota.
- **The new tests found a live bug.** Interview expiry compared a naive MongoDB
  datetime with an aware `now()`, so reading a session after `expires_at` would
  have raised a 500 instead of returning 410. Fixed with a single normalisation
  helper in `app/routers/interview.py`.
- **Identity is now the blocking decision.** `frontend/src/lib/brand.ts` still
  defaults `SITE_URL` to `https://axiomcv.site`, the logo to
  `public/axiom(dark).png`, and the support address to `hello@axiomcv.site`.
  Backend `PRODUCT_NAME` is `"Proofwright CV"`; the frontend `productName` is
  `"Proofwright"`. Both are constants, so the rename is cheap — once the name is
  settled.

## Tier 1 — do these before adding features

### 1. Settle the name, then own the domain
**What:** choose the name, then register the domain and matching handles.
**Evidence:** `proofwright.ai` (Proofwright AI LLC, Florida), `proofwright.eu`
(CRA compliance), a PyPI package, a GitHub org, WordPress and Drupal plugins, a
Stanford paper, and `proofwright.com` already resolving. `proofwright.ng`,
`.africa`, `.co` and `.dev` had no DNS at time of checking.
**Why:** brand equity, search results, app-store listings and email trust accrue
to someone else, and qualifying a name later is far more expensive than now.
**Cost:** a decision from you, then about a day of swapping constants
(`frontend/src/lib/brand.ts`, `backend/app/brand.py`).
**Status:** blocked on a decision.

### 2. Finish the identity plumbing the domain decision unblocks
**What:** support address on the real domain, canonical host redirects, cookie
name, artwork (`axiom*.png` in `frontend/public/`), and SPF/DKIM/DMARC.
**Why:** a password-reset email from a domain that does not match the product
reads as phishing, and mixed canonical hosts split SEO on the public CV pages
that are the only organic growth loop.
**Cost:** 1–2 days plus DNS.
**Status:** blocked on #1. Note that the auth cookie and Mongo database name are
deliberately *not* renamed — see `REBRANDING.md`.

### 3. Fill the job shelf with Nigerian supply
**What:** employer/community-submitted listings with light verification (company
domain, recruiter email), free employer posting during launch.
**Why:** the code accepts `nigeria_state`, but inventory comes only from Adzuna
and RapidAPI, which are thin for Lagos, Abuja and Port Harcourt. An opportunity
platform with an empty shelf cannot retain anyone.
**Cost:** 2–3 weeks, mostly content operations rather than code.

### 4. Make "Proofwright" literally true — an evidence layer
**What:** attach proof to claims — GitHub/portfolio/certificate links per bullet,
referee confirmation links, and an employer-facing view separating *claimed* from
*confirmed*.
**Why:** a "verified" CV is currently a QR code pointing at a page you wrote.
This is the only durable moat against a free ChatGPT CV, and it is what lets you
charge employers instead of jobseekers.
**Cost:** 4–6 weeks. This is the product thesis.

## Tier 2 — cheap, compounding

### 5. NDPA 2023 compliance for interview recordings
**What:** lawful basis, privacy notice, consent captured at record-start,
automatic deletion after N days (a TTL exists in the DB, not on the promise),
and a visible "delete my recordings" control.
**Why:** candidate voice and video are sensitive data; recordings sit under
`MEDIA_DIR`. Legal exposure plus a trust story you can market.
**Cost:** days.

### 6. ~~A release gate and error visibility~~ — done, with two open ends
**What shipped:** ruff + pytest in `.github/workflows/backend-tests.yml`;
lint/typecheck/build in `.github/workflows/frontend-ci.yml`; Sentry hook in
`backend/app/utils/error_tracking.py`, enabled by `SENTRY_DSN`.
**Still open:** set `SENTRY_DSN` in production (otherwise the hook is a no-op).
The untested surface (#20) is covered.
**Why it mattered:** every UI change in recent sessions shipped with no automated
check that could catch a regression.
**Known gaps:** `SENTRY_DSN` is unset, so the Sentry path has never reported a
real production error. The hosted CI runs cited above predate the last four
commits, and nothing here re-confirms that they passed on GitHub.

### 7. Mobile and low-bandwidth performance
**What:** a "lite" landing path with no chart bundle, AVIF/WebP artwork, and a
per-route JS budget enforced in CI.
**Why:** the build still warns about chunks over 500 kB and `vendor-charts` is
618 kB on its own, for users on entry Android and metered data. Retention
feature, not polish.
**Cost:** 2–4 days.

### 8. One north-star metric and the funnel that feeds it
**What:** define activation, then instrument signup → first CV → first export →
first application. The analytics router already stores page events and referrers;
nothing defines what "activated" means.
**Why:** the backlog needs a number to cut against, otherwise it gets built in
order of enthusiasm.
**Cost:** a day.

## Tier 3 — differentiators, later

### 9. Trust and safety on listings and public profiles
Report flow, employer verification badge, and a standing "you should never pay
for a job" notice. Public CV browsing exposes real contact data; one scam listing
costs more brand damage than ten features earn.

### 10. Account recovery that actually works
Email is optional at signup and recovery leans on a secret question. Phone OTP or
magic-link login also lowers signup friction on mobile. Needs a provider decision
(Termii, Africa's Talking) — do it alongside #2 so the sending domain is settled.

### 11. A Nigerian CV schema, not a translated American one
NYSC service year, WAEC/secondary, polytechnic vs university, NGN salary
expectation and availability. Cheap, concrete, and something US-built competitors
will not do.

### 12. WhatsApp distribution
`wa.me` sharing for public CVs and job posts. Hiring in Nigeria moves through
WhatsApp groups; this is a day of work for reach you cannot buy.

### 13. The employer side
A shortlist view over verified CVs, paid through recruiter seats or sponsored
listings. Depends on #3 and #4; design now, build after them. This is the only
monetisation compatible with the never-pays rule.

### 14. ~~Hygiene — one real bug left~~ — done
`app/prompts/__init__.py` now exports only the four `build_prompt` aliases, so
callers must import `MODEL_NAME` from the module they actually mean. The `F811`
carve-out is gone from `backend/ruff.toml` and `PRODUCT_NAME` no longer appends
" CV". The remaining carve-outs (`pdf_service.py`, `main.py`) are deliberate.

## Added since this list was written

### 15. Backups and a rehearsed restore — tooling done, rehearsal pending
**What shipped:** `scripts/backup.sh` (gzipped `mongodump` archive, `MEDIA_DIR`
sync, `SHA256SUMS`, a manifest and a retention window) and `docs/OPERATIONS.md`
with the step-by-step restore, verification queries and a rehearsal record.
**Still open:** run the rehearsal once against a real backup and fill in the
table. Until then the backup is a belief, not a backup.
**Why it mattered:** the data at risk is users' CVs and interview recordings.
**Known gaps:** the script has only been syntax-checked (`bash -n`), never run
against a real `mongodump`, MongoDB or `MEDIA_DIR`. No restore has been
rehearsed, and the rehearsal table in `docs/OPERATIONS.md` is still empty.

### 16. ~~AI spend ceiling and abuse control~~ — quota and alert shipped
Every AI-spending route now draws on a per-user daily allowance
(`AI_DAILY_QUOTA`, default 100) enforced by `app/services/ai_quota.py`: an
atomic per-UTC-day counter, `429` with `Retry-After` past the limit, and no
count against the fleet total for a refused call. Covered: `/cv/ai/*`, CV file
extraction, `/jobs/match-cv`, `/jobs/cover-letter`, interview start and answer,
and review-card generation. When fleet-wide generations cross
`AI_DAILY_ALERT_CALLS` (default 500), one alert per day is logged and posted to
`ALERT_WEBHOOK_URL` if set; the dedupe marker is in `ops_alerts`. 82 tests. See
`docs/OPERATIONS.md` for the operator view.
**Still open:** the Groq console spend cap is set in their dashboard, not here.
The quota bounds one account; the console cap bounds the month.
**Known gaps:** the counter counts generations, not tokens, so a call that
reaches Groq and then fails still spends allowance, and spend outside these
routes is invisible to it. Webhook delivery is stubbed in tests and has never
posted to a real Slack or Discord URL. No screen tells a user how much of their
allowance is left; they only meet the limit as a `429`.

### 17. ~~Dependency and supply-chain scanning~~ — done
Weekly Dependabot updates for `pip`, `npm` and `github-actions`
(`.github/dependabot.yml`); `pip-audit` and `npm audit --audit-level=high` run as
`continue-on-error` CI steps; and every `uses:` is pinned to a commit SHA so a
moved tag cannot change what runs with the repository token.
**Known gaps:** the audit steps inform and cannot fail a build. Dependabot has
not yet opened or merged a pull request on this repository, so the update path is
configured but unproven.

### 18. Uptime monitoring that is not error tracking — probe done, deployment pending
**What shipped:** `scripts/uptime-check.sh` probes `/health` (200, `status: ok`,
no `playwright: false`) and the public site, exits non-zero on failure, and can
post to a webhook; `docs/OPERATIONS.md` gives the cron line and the alert story.
**Still open:** schedule it on a host that is not the one being monitored.
**Why it mattered:** Sentry reports a failed request, not a dead process, a
wedged browser pool or an unreachable Mongo.
**Known gaps:** the probe has only been syntax-checked, never pointed at a
deployed host, and nothing schedules it yet. It also cannot report its own host
being dead — that is what the external monitor in `docs/OPERATIONS.md` is for.

### 19. Offline-tolerant drafting
**What:** autosave the CV draft locally (IndexedDB) and recover it after a
reload; optionally a service worker for the editor shell.
**Why:** intermittent, metered connections are the norm, and losing a
half-written CV at the export step is the most expensive failure the product can
inflict.
**Cost:** 2–3 days.

### 20. ~~Cover the untested surface~~ — done, one gap left
**What shipped:** `tests/test_public_cv.py` (redaction, browse cards, profile
contact, sitemap, redaction does not mutate the stored CV),
`tests/test_interview_share.py` (ownership, share create/reuse/revoke, expired
sessions), `tests/test_jobs.py` (cache hits, per-`nigeria_state` isolation,
saved-job ownership, job detail) and `tests/test_admin_auth.py` (401/403 role
gating and the audited role change). 82 tests total.
**Still untested:** the provider-level state→city mapping inside
`_search_adzuna_nigeria`; it needs a recorded response fixture to run offline.
**Why it mattered:** redaction and share-token ownership are security-relevant.
**Known gaps:** the suite runs on `mongomock-motor`, so anything where real
MongoDB differs from the mock — indexes, TTL expiry, server-side date handling —
is unverified. There are no frontend tests at all: lint, `tsc` and a build are the
only checks on the UI.

### 21. Public-profile identity hygiene
**What:** username impersonation and squatting checks, a report link on public
profiles, and a takedown path.
**Why:** the public CV and profile pages are user-facing real identities on your
domain. A squatted username or an impostor profile is a trust incident you cannot
undo with a feature.
**Cost:** 1–2 days, mostly policy text plus a report endpoint.

### 22. Accessibility and mobile-form pass
**What:** keyboard and screen-reader pass on auth and CV forms, visible focus
states, 44px touch targets, and a contrast audit of the editor.
**Why:** the CV builder is a form-heavy product on phone-first traffic; broken
focus and tiny targets cost completions, and public CV pages carry an
accessibility obligation the moment employers read them.
**Cost:** 1–2 days.

### 23. Cohort distribution
**What:** NYSC camp groups, campus career centres and vocational programmes as
launch channels, with a shareable "build your first CV" link per cohort.
**Why:** Nigerian hiring and early-career distribution is group-based; one camp
group beats a month of organic posts, and it costs coordination rather than
engineering.
**Cost:** ongoing content operations, a day of linking work.

### 24. ~~Expire interview share links~~ — done
Share tokens from `POST /interview/sessions/{id}/share` now carry a
`share_expires_at` 30 days out (`SHARE_TTL_DAYS` in
`app/routers/interview.py`), returned as `expires_at` alongside `share_url`.
`GET /interview/shared/{token}` answers **410 Gone** after that deadline, and
tokens with no recorded deadline (minted before this change) are treated as
expired. Re-sharing a live link reuses it and keeps its original deadline;
re-sharing an expired one mints a new token and drops the stale snapshot.
**Why it mattered:** the payload contains the owner's username, their answers
and the AI scoring. A link pasted into a group chat outlived the job hunt.
The share modal now shows the deadline next to the link (`share_expires_at` on
the session payload) and, once it passes, replaces the dead link with a warning
and a "Create a new link" button.
**Known gaps:** the modal change is typechecked and linted but was never rendered
in a browser, so the expiry line and the lapsed panel are unverified visually.
No frontend test covers it. Tokens minted before this shipped get their 30 days
from the moment they were created, not from the deploy.

## Deliberately not now

Payments from jobseekers (violates the core principle), native apps, multilingual
UI, more CV themes, and additional AI chat surfaces. Each adds surface area
without moving activation or supply.

## If only a few things happen

1. **The name decision (#1–2)** — protects everything built after it.
2. **Nigerian job supply (#3)** — the thing users actually come for.
3. **Backups (#15) and the untested surface (#20)** — tooling and tests now
   ship; the restore rehearsal is the one step left.
4. **Expiring share links (#24)** — shipped; a transcript can no longer stay
   public indefinitely without the owner noticing.

## Open decisions only you can make

| Decision | Blocks | Why it is yours |
|---|---|---|
| Product name and domain | #1, #2, #14 | Brand commitment and a purchase |
| `SENTRY_DSN` in production | #6 open end | Account and secret handling |
| NDPA registration scope | #5 | Legal risk appetite and cost |
| Phone OTP provider (Termii vs Africa's Talking) | #10 | Commercial terms, and it rides on #2 |
| Employer pricing model | #13 | Business model, not code |
