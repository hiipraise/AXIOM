"""Health endpoint.

Regression: ``/health`` used ``service_unavailable`` without importing it, so a
failed database ping raised ``NameError`` and returned 500 instead of 503.
"""

from app.brand import API_SERVICE_LABEL


async def test_health_reports_503_when_database_is_unreachable(client):
    # The app lifespan is not started in tests, so ``app.database.db`` is None
    # and ``ping_db()`` fails - the exact branch that used to crash.
    response = await client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database connection failed"}


async def test_root_reports_service_metadata(client):
    response = await client.get("/")

    assert response.status_code == 200
    assert response.json()["service"] == API_SERVICE_LABEL
    assert response.json()["version"] == "1.0.0"
