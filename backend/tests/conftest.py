# ruff: noqa: E402  (environment must be configured before importing the app)
"""Shared pytest fixtures.

The suite runs against the real FastAPI app with an in-memory MongoDB
(``mongomock-motor``) injected through ``get_db``. The app lifespan is not
started, so no external MongoDB, Groq key or Chromium is required.
"""

import os
import secrets

# Settings are instantiated at import time; provide deterministic values before
# importing anything from ``app``.
os.environ.setdefault("ENV", "development")
os.environ.setdefault("GROQ_MODEL", "test-model")
# Credentials are generated per run: the tests only need *a* value, and no
# credential-shaped literal belongs in the repo (GitGuardian flags them).
# Non-secret settings stay fixed so failures remain readable.
os.environ.setdefault("GROQ_API_KEY", secrets.token_hex(16))
os.environ.setdefault("JWT_SECRET", secrets.token_hex(32))
os.environ.setdefault("ALLOWED_ORIGINS", "http://testserver")
os.environ.setdefault("ADMIN_USERNAME", "admin")
os.environ.setdefault("ADMIN_EMAIL", "admin@example.com")
os.environ.setdefault("ADMIN_PASSWORD", secrets.token_urlsafe(24))

import pytest
from httpx import ASGITransport, AsyncClient
from mongomock_motor import AsyncMongoMockClient

from app.database import get_db
from app.limiter import limiter
from main import app


@pytest.fixture(autouse=True)
def disable_rate_limits():
    """Keep tests independent of slowapi's per-IP windows."""
    previous = limiter.enabled
    limiter.enabled = False
    yield
    limiter.enabled = previous


@pytest.fixture
async def db():
    """Fresh in-memory database wired into the app's dependency override."""
    mock_client = AsyncMongoMockClient()
    database = mock_client["axiom_test"]
    app.dependency_overrides[get_db] = lambda: database
    try:
        yield database
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
async def client(db):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as http:
        yield http
