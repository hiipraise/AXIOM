# Backend ruff clean-up

Status: **578 → 186 findings** (68% cleared), in two reviewable commits. The 186
left all require a human decision about behaviour or file structure, so they are
listed below as a sequenced plan rather than swept in.

Ruff config: `backend/ruff.toml` (E, W, F, I, B, C4, UP; `E501` ignored).
Ruff version used: **0.4.0** (now pinned in `backend/requirements-dev.txt`).
Ruff is not in CI yet — `backend-tests.yml` runs pytest only.

## Verify

```bash
cd backend
ruff check .                      # the finding count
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

## What is already done

**`d591216` — non-semantic autofixes.** Only rules whose fix cannot change
runtime behaviour: whitespace/EOF newlines, import sorting, `Optional[X]` →
`X | None`, `List` → `list`, `datetime.timezone.utc` → `datetime.UTC`,
`dict()` → `{}`, `set(x for x in y)` → `{x for x in y}`, `isinstance` unions,
`zip(strict=)`, duplicate members in a set literal. 343 findings.

**`7d9fcb9` — dead code.** The 104 `F401`/`F841` findings ruff could prove dead
(unused imports, unused locals), plus the nits it would only fix with
`--unsafe-fixes`: the PDF theme table's `dict(...)` calls, two `set(...)`
comprehensions, trailing whitespace inside docstrings, and imports orphaned by
the removals. Verified by the suite and the import-tree check above.

Both commits were checked with `pytest` (45 passed) and a 147-route import of
`main.app`.

## What is left (186 findings)

| Rule  | Count | Where | Why it is not automated |
|-------|-------|-------|-------------------------|
| E702  | 57 | `app/services/pdf_service.py` | No autofix. Semicolon-separated statements must be split by hand. |
| E701  | 43 | `app/services/pdf_service.py` | No autofix. Colon statements must be split by hand. |
| E402  | 27 | `ai_prompts.py` 16, `main.py` 8, `cv.py`, `export.py`, `interview.py` | Moving imports can change side-effect order. |
| F401  | 22 | `app/services/ai_prompts.py` | Deliberate re-exports, not dead imports. Needs a decision. |
| B904  | 18 | `cv.py` 5, `ai_service.py` 4, `export.py` 4, `email.py` 2, `admin.py` 2, `email_service.py` 1 | `raise ... from err` vs `from None` is a deliberate choice per handler. |
| F811  | 13 | `app/prompts/__init__.py` 9, `ai_prompts.py` 4 | Duplicate definitions: removing one is a behaviour change. |
| E741  | 6 | `pdf_service.py` 4, `ats_service.py` 2 | Renaming `l` touches expressions, not just the binding. |

### Step 1 — `main.py` imports (E402 ×8)

`main.py` assigns `logger = logging.getLogger(__name__)` at line 20, before the
`app.*` imports at lines 23–45, so every one of those imports is "not at top of
file". Move the logger assignment below the import block (keeping the
`win32` asyncio-policy block at the top, which genuinely must run first, and
adding a short comment saying so). Behaviour-neutral; clears 8 findings.

### Step 2 — re-export blocks (F401 ×22, F811 ×13)

This is the only bucket where ruff is reporting a real latent bug, not style.

- `app/services/ai_prompts.py` lines ~145–192 re-export four prompt modules
  under `*_MAX_TOKENS` / `*_MODEL_NAME` / `*_TEMPERATURE` / `*_build_prompt`
  aliases "for backwards compatibility". Nothing imports them:
  `grep -rn "from app.services.ai_prompts import\|from app.prompts import"`
  finds **zero** matches, and `app/services/ai_service.py` imports straight
  from `app.prompts.<module>`. The block is also mid-file, which is what the
  16 E402 findings in this file are.
- `app/prompts/__init__.py` re-exports `MAX_TOKENS`, `MODEL_NAME`,
  `TEMPERATURE` from four modules into the same three names. Only the last
  import wins, so `app.prompts.MODEL_NAME` is silently `review`'s value while
  `__all__` advertises it as if it were generic. That is the F811 ×9, and it is
  an ambiguity bug rather than an intentional alias.

Recommended: delete the dead block in `ai_prompts.py` (clears F401 ×22 and
E402 ×16) and delete the three colliding names from `app/prompts/__init__.py`
plus their `__all__` entries, keeping the four distinct `*_build_prompt`
aliases (clears F811 ×9). Alternative if you would rather keep the public
names: declare the surviving aliases in an explicit `__all__` in
`ai_prompts.py` and give the four modules' constants distinct names — more
code, same lint result. Either way this is one commit, reviewable on its own.

### Step 3 — `pdf_service.py` statement splitting (E701 ×43, E702 ×57, E741 ×4)

`pdf_service.py` is written in a compressed style — `if x: y` and `a; b` — with
several one-line helpers such as
`def _lang_items(cv):  return [l for l in cv.languages if _ok(l.language)]`.
100 of the 186 remaining findings are this file. The rewrite is mechanical but
must be done by hand (no autofix), and the PDF generator has no dedicated
tests, so the diff is only safe to land with a visual check of a generated PDF.

Suggested shape of that change, one file, one commit:

1. Split each `;` into separate lines (57).
2. Split each `if/for/def ...: stmt` into a block body (43).
3. Rename the four `l` loop variables to `lang` (4) — read each expression
   before renaming, since `l` appears inside the list comprehensions.
4. Regenerate one CV per theme (8 themes in `THEMES`) and eyeball the PDF.

Do it after step 2 so the file is the only thing in the diff.

### Step 4 — exception chaining (B904 ×18)

Each site is `except SomeError:` followed by `raise HTTPException(...)`. Decide
per handler:

- `raise ... from e` when the original error is useful context in logs.
- `raise ... from None` when the original message must not reach the client
  (the AI service handlers deliberately never surface the Groq key — keep that
  property).

Six files, ~2 lines each. Worth reading with the client-facing message in view
rather than scripted.

### Step 5 — remaining E402 (3) and E741 (2)

`cv.py:764` (`from pydantic import BaseModel` inside a function region),
`export.py:64` (a deferred import of `cache_key_for_pdf` — likely deliberate to
avoid a circular import), `interview.py:666` (`import secrets`). For each: move
to the top if there is no cycle, otherwise add `# noqa: E402` with a one-line
reason. `ats_service.py`'s two `l` variables are renames.

## Optional follow-ups

- Add `ruff check .` to `backend-tests.yml` so the count cannot regress (needs
  the pin, which is now in `requirements-dev.txt`).
- `E501` is ignored because the codebase is not auto-formatted. Running
  `ruff format` would be a much larger, separate diff — worth deciding
  explicitly rather than folding into this work.
- `C901` (complexity) and `B008` (FastAPI's `Depends()` in defaults) are
  ignored in `ruff.toml`; both ignores are correct for this codebase.
