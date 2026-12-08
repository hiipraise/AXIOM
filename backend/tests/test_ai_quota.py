"""Per-user daily AI quota and the fleet-wide spend alert.

Every AI call on this platform is charged to the owner's Groq account, so the
quota is the control that stops one account from spending the month's budget in
an afternoon. The AI service itself is monkeypatched: these tests are about the
counting and the refusal, not about Groq.
"""

from datetime import UTC, datetime, timedelta

import pytest
from bson import ObjectId

from app.config import settings
from app.services import ai_quota, ai_service
from tests.helpers import API, bearer, cv_payload, register_user

AI_SUMMARY = f"{API}/cv/ai/generate-summary"


async def _user(client, username: str = "jane_doe") -> dict:
    """Register a user and drop the session cookie (see test_public_cv)."""
    user = await register_user(client, username)
    client.cookies.clear()
    return user


def _summary_body() -> dict:
    return {"message": "Summarise this CV", "cv_data": cv_payload()}


def _today() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%d")


@pytest.fixture
def fake_ai(monkeypatch):
    """Replace the Groq call with a fixed answer."""

    async def generate_summary(cv_data):
        return "Backend engineer focused on reliable APIs and data pipelines."

    monkeypatch.setattr(ai_service, "generate_summary", generate_summary)


async def test_a_user_is_cut_off_after_their_daily_allowance(client, db, fake_ai, monkeypatch):
    monkeypatch.setattr(settings, "ai_daily_quota", 2)
    user = await _user(client)

    for _ in range(2):
        response = await client.post(AI_SUMMARY, json=_summary_body(), headers=bearer(user["token"]))
        assert response.status_code == 200

    blocked = await client.post(AI_SUMMARY, json=_summary_body(), headers=bearer(user["token"]))
    assert blocked.status_code == 429
    assert "Daily AI limit" in blocked.json()["detail"]
    assert int(blocked.headers["retry-after"]) >= 1

    # A refused request spends nothing, so it must not inflate the fleet total.
    total = await db.ai_usage_daily.find_one({"_id": f"global:{_today()}"})
    assert total["count"] == 2


async def test_the_allowance_is_per_user(client, db, fake_ai, monkeypatch):
    monkeypatch.setattr(settings, "ai_daily_quota", 1)
    jane = await _user(client, "jane_doe")
    john = await _user(client, "john_doe")

    assert (await client.post(AI_SUMMARY, json=_summary_body(), headers=bearer(jane["token"]))).status_code == 200
    assert (await client.post(AI_SUMMARY, json=_summary_body(), headers=bearer(jane["token"]))).status_code == 429
    # One user hitting the ceiling must not lock anybody else out.
    assert (await client.post(AI_SUMMARY, json=_summary_body(), headers=bearer(john["token"]))).status_code == 200


async def test_yesterdays_usage_does_not_count_against_today(client, db, fake_ai, monkeypatch):
    monkeypatch.setattr(settings, "ai_daily_quota", 1)
    user = await _user(client)
    yesterday = (datetime.now(UTC) - timedelta(days=1)).strftime("%Y-%m-%d")
    await db.ai_usage_daily.insert_one(
        {"_id": f"user:{yesterday}:{user['user']['id']}", "count": 99}
    )

    response = await client.post(AI_SUMMARY, json=_summary_body(), headers=bearer(user["token"]))
    assert response.status_code == 200


async def test_the_spend_alert_is_sent_once_per_day(client, db, fake_ai, monkeypatch):
    monkeypatch.setattr(settings, "ai_daily_quota", 50)
    monkeypatch.setattr(settings, "ai_daily_alert_calls", 2)
    sent: list[str] = []

    async def fake_post(text: str) -> None:
        sent.append(text)

    monkeypatch.setattr(ai_quota, "_post_alert", fake_post)

    jane = await _user(client, "jane_doe")
    john = await _user(client, "john_doe")
    for user in (jane, jane, john):
        assert (
            await client.post(AI_SUMMARY, json=_summary_body(), headers=bearer(user["token"]))
        ).status_code == 200

    # The threshold is crossed on the second call; the third must not page again.
    assert len(sent) == 1
    assert "generations" in sent[0]

    marker = await db.ops_alerts.find_one({"_id": f"ai-spend:{_today()}"})
    assert marker is not None
    assert marker["kind"] == "ai_spend"


async def test_interview_generation_draws_on_the_same_allowance(client, db, monkeypatch):
    monkeypatch.setattr(settings, "ai_daily_quota", 1)
    user = await _user(client)
    user_id = user["user"]["id"]
    await db.ai_usage_daily.insert_one({"_id": f"user:{_today()}:{user_id}", "count": 1})

    response = await client.post(
        f"{API}/interview/start",
        json={
            "cv_id": str(ObjectId()),
            "job_description": "Build and run public APIs.",
            "mode": "behavioural",
        },
        headers=bearer(user["token"]),
    )
    assert response.status_code == 429
    assert "Daily AI limit" in response.json()["detail"]
