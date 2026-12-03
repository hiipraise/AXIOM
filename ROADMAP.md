# Proofwright — build order

_Last updated 2026-12-03 · HEAD `01538b0`_

Ranked by **risk removed or growth unlocked ÷ effort**, under two fixed
constraints: **the jobseeker never pays**, and **Nigeria first**. Nothing here is
in progress unless it says so.

## Where things stand since this list was written

- **#6 (release gate) shipped in `01538b0`.** `ruff check .` (0 findings),
  `pytest` (45 tests), `npm run lint`, `tsc --noEmit` and `npm run build` all run
  in CI and pass on the hosted runner: backend run `47035822131`, frontend run
  `47035822114`. Sentry error tracking is wired but **inert until `SENTRY_DSN`
  is set** in the deployment.
- **#14 (hygiene) is mostly closed.** The 187 ruff findings are gone. Three
  genuine exceptions are per-file ignores with reasons in `backend/ruff.toml`
  and documented in `backend/RUFF_CLEANUP.md`: `pdf_service.py` E701/E702/E741,
  `main.py` E402, and `app/prompts/__init__.py` F811 — the last is the real
  `MODEL_NAME` collision and is deliberately still open.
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
**Still open:** set `SENTRY_DSN` in production (otherwise the hook is a no-op),
and cover the untested surface — see #20.
**Why it mattered:** every UI change in recent sessions shipped with no automated
check that could catch a regression.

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

### 14. Hygiene — one real bug left
`app/prompts/__init__.py` re-exports `MODEL_NAME` from four modules, so the last
import wins: `app.prompts.MODEL_NAME` silently resolves to the review prompt's
value while `__all__` advertises it as generic. `PRODUCT_NAME` still appends
" CV" on the backend only. The rest of the ruff debt is a documented carve-out in
`pdf_service.py` (100 findings, no PDF tests) and is deferred on purpose.

## Added since this list was written

### 15. Backups and a rehearsed restore
**What:** scheduled `mongodump` plus `MEDIA_DIR` sync, retention policy, and one
documented restore rehearsal.
**Why:** there is no backup story in the repo, and the data at risk is users' CVs
and recordings. A backup nobody has restored is a belief, not a backup.
**Cost:** half a day plus storage, no product change.

### 16. AI spend ceiling and abuse control
**What:** a Groq spend cap, per-user daily generation quota, and an alert when
daily spend crosses a threshold.
**Why:** "the jobseeker never pays" means *you* pay for every AI call, and the
`/api/v1/cv/ai` surface is rate-limited only per minute. One abuser can burn a
month of budget in an afternoon.
**Cost:** a day.

### 17. Dependency and supply-chain scanning
**What:** Dependabot for `pip` and `npm`, `pip-audit` and `npm audit` as
non-blocking CI steps, and pinning GitHub Actions to commit SHAs.
**Why:** two workflows now hold repo-write tokens, and there is no vulnerability
feed at all today. Cheap risk removal.
**Cost:** half a day.

### 18. Uptime monitoring that is not error tracking
**What:** an external monitor on `/health` (it already reports Mongo and
Playwright), a second probe on a real page, and an alert channel.
**Why:** Sentry tells you a request failed, not that the process is down, the
browser pool is wedged, or Mongo is unreachable. Those are the failures users
report as "the site is not working".
**Cost:** an hour.

### 19. Offline-tolerant drafting
**What:** autosave the CV draft locally (IndexedDB) and recover it after a
reload; optionally a service worker for the editor shell.
**Why:** intermittent, metered connections are the norm, and losing a
half-written CV at the export step is the most expensive failure the product can
inflict.
**Cost:** 2–3 days.

### 20. Cover the untested surface
**What:** tests for interview sessions and share tokens, jobs (including
`nigeria_state` filtering), public CV redaction, and admin authorisation.
Redaction and share-token expiry are security-relevant, not just regression
insurance.
**Why:** 45 tests cover auth, CV CRUD, export, upload and health only; every
other router can regress silently.
**Cost:** 2–3 days.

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

## Deliberately not now

Payments from jobseekers (violates the core principle), native apps, multilingual
UI, more CV themes, and additional AI chat surfaces. Each adds surface area
without moving activation or supply.

## If only three things happen

1. **The name decision (#1–2)** — protects everything built after it.
2. **Nigerian job supply (#3)** — the thing users actually come for.
3. **Backups (#15) and the untested surface (#20)** — cheap insurance on the two
   things that turn a bad day into a lost product.

## Open decisions only you can make

| Decision | Blocks | Why it is yours |
|---|---|---|
| Product name and domain | #1, #2, #14 | Brand commitment and a purchase |
| `SENTRY_DSN` in production | #6 open end | Account and secret handling |
| NDPA registration scope | #5 | Legal risk appetite and cost |
| Phone OTP provider (Termii vs Africa's Talking) | #10 | Commercial terms, and it rides on #2 |
| Employer pricing model | #13 | Business model, not code |
