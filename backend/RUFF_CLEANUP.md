# Backend ruff clean-up

Status: **578 → 186 → 0 findings.** `ruff check .` now passes, and it runs in CI
(`.github/workflows/backend-tests.yml`) ahead of `pytest`, so the count cannot
regress.

Ruff config: `backend/ruff.toml` (E, W, F, I, B, C4, UP; `E501` ignored).
Ruff version used: **0.4.0** (pinned in `backend/requirements-dev.txt`).

## Verify

```bash
cd backend
ruff check .                      # All checks passed!
python -m pytest -q               # 45 passed
```

Because settings are instantiated at import time, an import-tree check needs the
same environment the test suite sets:

```bash
ENV=development GROQ_MODEL=test-model GROQ_API_KEY=x JWT_SECRET=y \
ALLOWED_ORIGINS=http://testserver ADMIN_USERNAME=admin \
ADMIN_EMAIL=a@b.c ADMIN_PASSWORD=p python -c "import main; print(len(main.app.routes))"
# -> 147
```

## What was done

**`d591216` — non-semantic autofixes.** Only rules whose fix cannot change
runtime behaviour: whitespace/EOF newlines, import sorting, `Optional[X]` →
`X | None`, `List` → `list`, `datetime.timezone.utc` → `datetime.UTC`,
`dict()` → `{}`, `set(x for x in y)` → `{x for x in y}`, `isinstance` unions,
`zip(strict=)`, duplicate members in a set literal. 343 findings.

**`7d9fcb9` — dead code.** The 104 `F401`/`F841` findings ruff could prove dead
(unused imports, unused locals), plus the nits it would only fix with
`--unsafe-fixes`: the PDF theme table's `dict(...)` calls, two `set(...)`
comprehensions, trailing whitespace inside docstrings, and imports orphaned by
the removals.

**Release-gate pass — the last 187.**

| Rule | Count | Resolution |
|------|-------|-----------|
| E702 | 57 | `pdf_service.py`: config-level ignore (see below) |
| E701 | 43 | `pdf_service.py`: config-level ignore (see below) |
| E402 | 27 | 16 in `ai_prompts.py` fixed by moving the re-export imports to the top; 8 in `main.py` ignored per-file (the Windows event-loop policy must run before imports); `cv.py`, `export.py`, `interview.py` imports moved to the top |
| F401 | 22 | `ai_prompts.py` re-exports are now declared in an explicit `__all__`, which documents them as the public surface instead of hiding them |
| B904 | 18 | Every handler now chains (`raise ... from e`). The client-facing `detail` is unchanged, so no internal message reaches a user; the chain is what makes the cause visible in logs and Sentry |
| F811 | 13 | 4 dead duplicate prompt wrappers in `ai_prompts.py` deleted — the later definitions were the live ones; the 9 duplicate re-exports in `app/prompts/__init__.py` were removed on 2026-12-08 (see below) |
| E741 | 6 | 2 renamed in `ats_service.py`; 4 in `pdf_service.py` covered by the per-file ignore |
| I001 | 1 | `tests/conftest.py` import block auto-sorted |

`ai_prompts.py` kept its exported names exactly; the module's public surface was
compared before and after (`dir()` lists match, `review_system_prompt()` and
`text_system_prompt()` still return the same prompt text).

## Remaining config-level ignores (deliberate)

These are recorded in `backend/ruff.toml` with the reason next to each entry, so
the debt is visible rather than silently dropped:

- **`app/services/pdf_service.py` — E701, E702, E741.** The legacy ReportLab
  renderer is written in a compressed `if x: y` / `a; b` style (100 findings).
  Splitting it is a mechanical but large rewrite of the PDF generator, which has
  no dedicated tests; it should land on its own with a generated-PDF check.
  Plan: split `;` statements, split colon bodies, rename the four `l` loop
  variables to `lang`, then regenerate one CV per theme and eyeball the output.
- **`main.py` — E402.** The Windows `ProactorEventLoop` policy has to be set
  before any `app` import, so the imports that follow are intentionally not at
  the top of the file.
- **`__init__.py` — F401 only.** Package `__init__` modules re-export names as
  their public surface, so unused-import warnings stay off there. The former
  `F811` carve-out is gone: `app/prompts/__init__.py` no longer re-exports the
  four identically named `MODEL_NAME` / `TEMPERATURE` / `MAX_TOKENS` constants.
  Callers import them from the module they mean, so `app.prompts.MODEL_NAME` can
  no longer silently resolve to `review`'s value.

## Optional follow-ups

- `E501` is ignored because the codebase is not auto-formatted. Running
  `ruff format` would be a much larger, separate diff — worth deciding
  explicitly rather than folding into this work.
- `C901` (complexity) and `B008` (FastAPI's `Depends()` in defaults) are
  ignored in `ruff.toml`; both ignores are correct for this codebase.
