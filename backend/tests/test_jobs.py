"""Jobs: cached search responses, per-state cache isolation and saved jobs.

The external boards are never called here. Anything that would go to the network
is replaced with a stub, so these tests cover this application's cache and
ownership rules rather than a provider's uptime.
"""

from datetime import UTC, datetime, timedelta

from app.models.schemas import SourceHealth
from app.services import job_service
from tests.helpers import API, bearer, register_user


async def _user(client, username: str) -> dict:
    """Register a user and drop the session cookie (see test_public_cv)."""
    user = await register_user(client, username)
    client.cookies.clear()
    return user


def _job(job_id: str = "lagos-1") -> dict:
    return {
        "id": job_id,
        "title": "Backend Engineer",
        "company": "Acme",
        "location": "Lagos, Nigeria",
        "remote": False,
        "salary_min": None,
        "salary_max": None,
        "currency": "NGN",
        "description": "Build and operate public APIs.",
        "apply_url": "https://example.com/jobs/1",
        "posted_at": datetime.now(UTC).isoformat(),
        "source": "adzuna-ng",
        "category": "engineering",
        "logo_url": None,
    }


async def _cache_search(
    db,
    jobs: list[dict],
    *,
    region: str = "nigeria",
    nigeria_state: str = "lagos",
    query: str = "",
) -> str:
    cache_key = job_service.make_search_cache_key(query, "", None, 1, 20, region, nigeria_state)
    now = datetime.now(UTC)
    await db.job_cache.insert_one({
        "cache_key": cache_key,
        "kind": "search",
        "payload": jobs,
        "cached_at": now,
        "expires_at": now + timedelta(minutes=30),
    })
    return cache_key


async def test_search_serves_a_cached_shelf_without_calling_a_provider(client, db):
    await _cache_search(db, [_job()])

    response = await client.get(
        f"{API}/jobs/search",
        params={"region": "nigeria", "nigeria_state": "lagos"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["cached"] is True
    assert [item["id"] for item in body["items"]] == ["lagos-1"]
    assert body["items"][0]["location"] == "Lagos, Nigeria"


async def test_a_different_nigeria_state_does_not_reuse_another_states_cache(
    client, db, monkeypatch
):
    await _cache_search(db, [_job()], nigeria_state="lagos")

    calls: list[tuple] = []

    async def fake_search(*args, **kwargs):
        calls.append((args, kwargs))
        return [], SourceHealth()

    monkeypatch.setattr(job_service, "search_jobs", fake_search)

    response = await client.get(
        f"{API}/jobs/search",
        params={"region": "nigeria", "nigeria_state": "rivers"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["cached"] is False
    assert body["items"] == []
    assert len(calls) == 1


async def test_expired_cache_entries_are_dropped(db):
    key = "expired-search"
    now = datetime.now(UTC)
    await db.job_cache.insert_one({
        "cache_key": key,
        "kind": "search",
        "payload": [],
        "cached_at": now - timedelta(hours=2),
        "expires_at": now - timedelta(hours=1),
    })

    assert await job_service.fetch_cached_search(db, key) is None
    assert await db.job_cache.find_one({"cache_key": key}) is None


async def test_saved_jobs_require_a_known_job_and_stay_per_user(client, db):
    owner = await _user(client, "jane_doe")
    other = await _user(client, "john_doe")

    missing = await client.post(
        f"{API}/jobs/saved/does-not-exist", headers=bearer(owner["token"])
    )
    assert missing.status_code == 404

    now = datetime.now(UTC)
    await db.job_cache.insert_one({
        "job_id": "lagos-1",
        "kind": "job",
        "payload": _job(),
        "cached_at": now,
        "expires_at": now + timedelta(minutes=30),
    })

    saved = await client.post(f"{API}/jobs/saved/lagos-1", headers=bearer(owner["token"]))
    assert saved.status_code == 200
    assert saved.json()["saved"] is True

    mine = await client.get(f"{API}/jobs/saved", headers=bearer(owner["token"]))
    assert [item["job_id"] for item in mine.json()] == ["lagos-1"]

    theirs = await client.get(f"{API}/jobs/saved", headers=bearer(other["token"]))
    assert theirs.json() == []

    removed = await client.delete(f"{API}/jobs/saved/lagos-1", headers=bearer(owner["token"]))
    assert removed.json()["saved"] is False
    assert (await client.get(f"{API}/jobs/saved", headers=bearer(owner["token"]))).json() == []


async def test_job_detail_reads_the_cache_and_404s_when_unknown(client, db):
    assert (await client.get(f"{API}/jobs/nope")).status_code == 404

    now = datetime.now(UTC)
    await db.job_cache.insert_one({
        "job_id": "lagos-1",
        "kind": "job",
        "payload": _job(),
        "cached_at": now,
        "expires_at": now + timedelta(minutes=30),
    })

    response = await client.get(f"{API}/jobs/lagos-1")
    assert response.status_code == 200
    assert response.json()["title"] == "Backend Engineer"
