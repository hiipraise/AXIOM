"""Product identity (server side).

Single source of truth for the name the API and outgoing mail present. The
frontend equivalent is ``frontend/src/lib/brand.ts``. Renaming the product means
changing the defaults here and there — see REBRANDING.md.

Deliberately NOT derived from the brand: the Mongo database name, the auth cookie
name, JWT claim/lookup keys and other persisted identifiers. Those are data, and
renaming them would invalidate existing sessions and rows.
"""

import os

BRAND_NAME = os.getenv("BRAND_NAME", "Proofwright")
PRODUCT_NAME = os.getenv("BRAND_PRODUCT_NAME", f"{BRAND_NAME} CV")
API_TITLE = os.getenv("BRAND_API_TITLE", f"{BRAND_NAME} API")
API_SERVICE_LABEL = f"{BRAND_NAME} CV Generator API"
TAGLINE = "Evidence over adjectives."
SUPPORT_EMAIL = os.getenv("BRAND_SUPPORT_EMAIL", "hello@axiomcv.site")

# Placeholder used inside the static prompt text. Prompt modules call
# ``branded()`` at import time so the persona name is never hardcoded there.
BRAND_TOKEN = "{brand}"


def branded(text: str) -> str:
    """Return ``text`` with the brand placeholder replaced by the product name."""
    return text.replace(BRAND_TOKEN, BRAND_NAME)
