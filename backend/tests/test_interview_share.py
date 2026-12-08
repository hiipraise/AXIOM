"""Interview sessions and share links.

Share links are served without authentication, so ownership, revocation and
session expiry are the security-relevant surface here, not just regression
insurance. Sessions are seeded directly: /interview/start calls the AI service.
"""

from datetime import UTC, datetime, timedelta

from bson import ObjectId

from tests.helpers import API, bearer, register_user


async def _user(client, username: str) -> dict:
    """Register a user and drop the session cookie (see test_public_cv)."""
    user = await register_user(client, username)
    client.cookies.clear()
    return user


def _session(user_id: str, **overrides) -> dict:
    now = datetime.now(UTC)
    doc = {
        "_id": ObjectId(),
        "user_id": user_id,
        "cv_id": "cv-1",
        "job_id": None,
        "job_title": "Backend Engineer",
        "company": "Acme",
        "mode": "behavioural",
        "status": "completed",
        "use_star": True,
        "question_count": 1,
        "answered_count": 1,
        "target_questions": 5,
        "summary": {"overall_score": 7},
        "cv_data": {},
        "job_description": "",
        "created_at": now,
        "updated_at": now,
        "expires_at": now + timedelta(hours=24),
    }
    doc.update(overrides)
    return doc


def _message(session_id: str, user_id: str, **overrides) -> dict:
    now = datetime.now(UTC)
    doc = {
        "_id": ObjectId(),
        "session_id": session_id,
        "user_id": user_id,
        "question": "Tell me about a project you shipped.",
        "answer": "I shipped a public API for a payments team.",
        "feedback": None,
        "created_at": now,
        "answered_at": now,
    }
    doc.update(overrides)
    return doc


async def _seed(db, user: dict, **overrides) -> dict:
    user_id = user["user"]["id"]
    session = _session(user_id, **overrides)
    await db.interview_sessions.insert_one(session)
    await db.interview_messages.insert_one(_message(str(session["_id"]), user_id))
    return session


def _share_url(session: dict) -> str:
    return f"{API}/interview/sessions/{session['_id']}/share"


async def test_sharing_requires_authentication(client, db):
    user = await _user(client, "jane_doe")
    session = await _seed(db, user)

    response = await client.post(_share_url(session))
    assert response.status_code == 401


async def test_only_completed_sessions_can_be_shared(client, db):
    user = await _user(client, "jane_doe")
    session = await _seed(db, user, status="active")

    response = await client.post(_share_url(session), headers=bearer(user["token"]))
    assert response.status_code == 400


async def test_a_session_cannot_be_shared_by_another_user(client, db):
    owner = await _user(client, "jane_doe")
    other = await _user(client, "john_doe")
    session = await _seed(db, owner)

    response = await client.post(_share_url(session), headers=bearer(other["token"]))
    assert response.status_code == 404
    stored = await db.interview_sessions.find_one({"_id": session["_id"]})
    assert stored.get("share_token") is None


async def test_an_invalid_session_id_is_rejected(client):
    user = await _user(client, "jane_doe")

    response = await client.post(
        f"{API}/interview/sessions/not-an-id/share", headers=bearer(user["token"])
    )
    assert response.status_code == 400


async def test_share_token_is_reused_and_readable_without_auth(client, db):
    user = await _user(client, "jane_doe")
    session = await _seed(db, user)

    first = await client.post(_share_url(session), headers=bearer(user["token"]))
    assert first.status_code == 200
    token = first.json()["share_token"]
    assert token in first.json()["share_url"]

    second = await client.post(_share_url(session), headers=bearer(user["token"]))
    assert second.status_code == 200
    assert second.json()["share_token"] == token

    shared = await client.get(f"{API}/interview/shared/{token}")
    assert shared.status_code == 200
    body = shared.json()
    assert body["username"] == "jane_doe"
    assert body["job_title"] == "Backend Engineer"
    assert body["messages"][0]["question"] == "Tell me about a project you shipped."
    # The public payload is an explicit allowlist: no owner id, no CV data.
    assert "user_id" not in body
    assert "cv_data" not in body


async def test_revoking_a_share_token_removes_public_access(client, db):
    user = await _user(client, "jane_doe")
    session = await _seed(db, user)

    token = (
        await client.post(_share_url(session), headers=bearer(user["token"]))
    ).json()["share_token"]

    revoked = await client.delete(
        f"{API}/interview/shared/{token}", headers=bearer(user["token"])
    )
    assert revoked.status_code == 200

    assert (await client.get(f"{API}/interview/shared/{token}")).status_code == 404
    stored = await db.interview_sessions.find_one({"_id": session["_id"]})
    assert stored.get("share_expires_at") is None


async def test_share_response_reports_the_expiry(client, db):
    user = await _user(client, "jane_doe")
    session = await _seed(db, user)

    first = (await client.post(_share_url(session), headers=bearer(user["token"]))).json()
    expires_at = datetime.fromisoformat(first["expires_at"])
    remaining = expires_at - datetime.now(UTC)
    assert timedelta(days=29) < remaining <= timedelta(days=30)

    stored = await db.interview_sessions.find_one({"_id": session["_id"]})
    assert stored.get("share_expires_at") is not None
    cached = await db.interview_share_cache.find_one({"share_token": first["share_token"]})
    assert cached.get("share_expires_at") is not None

    # Reusing a live link keeps the original deadline instead of extending it.
    second = (await client.post(_share_url(session), headers=bearer(user["token"]))).json()
    assert second["share_token"] == first["share_token"]
    # Mongo stores milliseconds, so compare to the stored value with tolerance.
    reused = datetime.fromisoformat(second["expires_at"])
    assert abs(reused - expires_at) < timedelta(seconds=1)


async def test_an_expired_share_link_is_gone(client, db):
    user = await _user(client, "jane_doe")
    session = await _seed(db, user)
    token = (
        await client.post(_share_url(session), headers=bearer(user["token"]))
    ).json()["share_token"]

    past = datetime.now(UTC) - timedelta(minutes=1)
    await db.interview_share_cache.update_one(
        {"share_token": token}, {"$set": {"share_expires_at": past}}
    )
    assert (await client.get(f"{API}/interview/shared/{token}")).status_code == 410

    # The session record is the backstop when the cache is gone.
    await db.interview_share_cache.delete_many({"share_token": token})
    await db.interview_sessions.update_one(
        {"_id": session["_id"]}, {"$set": {"share_expires_at": past}}
    )
    assert (await client.get(f"{API}/interview/shared/{token}")).status_code == 410


async def test_resharing_after_expiry_mints_a_new_link(client, db):
    user = await _user(client, "jane_doe")
    session = await _seed(db, user)
    stale = (
        await client.post(_share_url(session), headers=bearer(user["token"]))
    ).json()["share_token"]

    past = datetime.now(UTC) - timedelta(minutes=1)
    await db.interview_sessions.update_one(
        {"_id": session["_id"]}, {"$set": {"share_expires_at": past}}
    )
    await db.interview_share_cache.update_one(
        {"share_token": stale}, {"$set": {"share_expires_at": past}}
    )

    fresh = (await client.post(_share_url(session), headers=bearer(user["token"]))).json()
    assert fresh["share_token"] != stale
    assert (await client.get(f"{API}/interview/shared/{stale}")).status_code == 404
    assert (await client.get(f"{API}/interview/shared/{fresh['share_token']}")).status_code == 200


async def test_a_token_without_a_deadline_is_treated_as_expired(client, db):
    """Tokens minted before expiry existed must not stay public forever."""
    user = await _user(client, "jane_doe")
    await _seed(db, user, share_token="legacy-token")

    assert (await client.get(f"{API}/interview/shared/legacy-token")).status_code == 410


async def test_only_the_owner_can_revoke_a_share_token(client, db):
    owner = await _user(client, "jane_doe")
    other = await _user(client, "john_doe")
    session = await _seed(db, owner)

    token = (
        await client.post(_share_url(session), headers=bearer(owner["token"]))
    ).json()["share_token"]

    response = await client.delete(
        f"{API}/interview/shared/{token}", headers=bearer(other["token"])
    )
    assert response.status_code == 404
    # The link must survive the failed attempt.
    assert (await client.get(f"{API}/interview/shared/{token}")).status_code == 200


async def test_session_detail_is_owner_only(client, db):
    owner = await _user(client, "jane_doe")
    other = await _user(client, "john_doe")
    session = await _seed(db, owner)

    theirs = await client.get(
        f"{API}/interview/sessions/{session['_id']}", headers=bearer(other["token"])
    )
    assert theirs.status_code == 404

    mine = await client.get(
        f"{API}/interview/sessions/{session['_id']}", headers=bearer(owner["token"])
    )
    assert mine.status_code == 200
    assert mine.json()["messages"][0]["answer"].startswith("I shipped")


async def test_session_list_is_scoped_to_the_user(client, db):
    owner = await _user(client, "jane_doe")
    other = await _user(client, "john_doe")
    await _seed(db, owner)
    await _seed(db, other)

    response = await client.get(f"{API}/interview/sessions", headers=bearer(owner["token"]))
    assert response.status_code == 200
    assert len(response.json()) == 1


async def test_expired_sessions_return_gone(client, db):
    user = await _user(client, "jane_doe")
    session = await _seed(db, user, expires_at=datetime.now(UTC) - timedelta(hours=1))

    detail = await client.get(
        f"{API}/interview/sessions/{session['_id']}", headers=bearer(user["token"])
    )
    assert detail.status_code == 410

    answer = await client.post(
        f"{API}/interview/answer",
        json={"session_id": str(session["_id"]), "answer": "An answer."},
        headers=bearer(user["token"]),
    )
    assert answer.status_code == 410
