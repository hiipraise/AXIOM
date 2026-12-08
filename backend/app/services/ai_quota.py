"""Per-user daily AI quota and a daily spend alert.

The jobseeker never pays, so every generation on this platform is charged to the
owner's Groq account. The per-minute limiter in ``app/limiter.py`` bounds the
burst but not the day: 20 calls a minute is ~28,000 calls before midnight, from
one account. This module keeps an atomic counter per user per UTC day, refuses
the request with ``429`` once the user is over their allowance, and fires one
alert per day when total generations cross ``AI_DAILY_ALERT_CALLS``.

Counters live in ``ai_usage_daily``: ``user:<day>:<user_id>`` for a person and
``global:<day>`` for the deployment. The day is part of the key, so no cleanup
job is needed for the quota itself; old rows are inert and can be pruned.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import Depends, HTTPException
from pymongo.errors import DuplicateKeyError

from app.config import settings
from app.database import get_db
from app.middleware.auth import get_current_user

logger = logging.getLogger(__name__)

USAGE_COLLECTION = "ai_usage_daily"
ALERT_COLLECTION = "ops_alerts"


def _now() -> datetime:
    return datetime.now(UTC)


def _day(now: datetime | None = None) -> str:
    return (now or _now()).strftime("%Y-%m-%d")


def seconds_until_reset(now: datetime | None = None) -> int:
    """Seconds until the quota window rolls over at 00:00 UTC."""
    current = now or _now()
    tomorrow = (current + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(1, int((tomorrow - current).total_seconds()))


async def _bump(db, key: str, **fields: object) -> int:
    """Increment a counter and return its new value.

    ``$inc`` is atomic in MongoDB, so two concurrent requests cannot both read
    the same "last slot" and spend it. The follow-up read is only for the number
    in the error message and the alert, so a lost race there is harmless.
    """
    await db[USAGE_COLLECTION].update_one(
        {"_id": key},
        {
            "$inc": {"count": 1},
            "$set": {"updated_at": _now(), **fields},
            "$setOnInsert": {"created_at": _now()},
        },
        upsert=True,
    )
    doc = await db[USAGE_COLLECTION].find_one({"_id": key})
    return int((doc or {}).get("count", 1) or 1)


async def _post_alert(text: str) -> None:
    """Best-effort webhook delivery; silence is not worth failing a request for."""
    url = settings.alert_webhook_url
    if not url:
        logger.info("AI spend alert (no ALERT_WEBHOOK_URL configured): %s", text)
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(url, json={"text": text})
    except Exception:  # pragma: no cover - alerting must never break a request
        logger.warning("failed to deliver AI spend alert", exc_info=True)


async def _alert_once(db, day: str, total: int) -> None:
    """Alert when the day's fleet-wide count first crosses the threshold.

    The marker document is the dedupe: a second crossing the same day hits the
    unique ``_id`` and returns early, so an alert storm cannot happen.
    """
    threshold = int(settings.ai_daily_alert_calls)
    if threshold <= 0 or total < threshold:
        return

    try:
        await db[ALERT_COLLECTION].insert_one(
            {"_id": f"ai-spend:{day}", "kind": "ai_spend", "day": day, "calls": total, "created_at": _now()}
        )
    except DuplicateKeyError:
        return

    text = (
        f"AI spend alert: {total} generations on {day} UTC "
        f"(alert at {threshold}, per-user daily limit {settings.ai_daily_quota})."
    )
    logger.warning(text)
    await _post_alert(text)


async def consume(db, user_id: str) -> int:
    """Record one generation for ``user_id`` or raise 429 if they are over quota.

    Returns the number of generations the user has used today. Blocked attempts
    do not count against the fleet-wide total, because they spend nothing.
    """
    now = _now()
    day = _day(now)
    limit = max(1, int(settings.ai_daily_quota))

    used = await _bump(db, f"user:{day}:{user_id}", user_id=user_id, day=day)
    if used > limit:
        retry_after = seconds_until_reset(now)
        minutes = max(1, retry_after // 60)
        raise HTTPException(
            status_code=429,
            detail=(
                f"Daily AI limit reached ({limit} generations). "
                f"The limit resets in {minutes} minutes."
            ),
            headers={"Retry-After": str(retry_after)},
        )

    total = await _bump(db, f"global:{day}", day=day)
    await _alert_once(db, day, total)
    return used


async def enforce_ai_quota(current_user=Depends(get_current_user), db=Depends(get_db)) -> int:
    """FastAPI dependency for endpoints that call the AI service."""
    return await consume(db, str(current_user["_id"]))
