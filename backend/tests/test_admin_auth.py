"""Admin authorisation.

The admin router can read every user and CV in the deployment, so role gating is
tested from the outside: anonymous, regular user, staff and admin.
"""

from bson import ObjectId

from tests.helpers import API, bearer, register_user


async def _user(client, username: str) -> dict:
    """Register a user and drop the session cookie (see test_public_cv)."""
    user = await register_user(client, username)
    client.cookies.clear()
    return user


async def _set_role(db, user_id: str, role: str) -> None:
    await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"role": role}})


async def test_admin_endpoints_reject_anonymous_requests(client):
    response = await client.get(f"{API}/admin/stats")
    assert response.status_code == 401


async def test_admin_endpoints_reject_regular_users(client):
    user = await _user(client, "jane_doe")

    for path in ("/admin/stats", "/admin/users/search", "/admin/audit-log"):
        response = await client.get(f"{API}{path}", headers=bearer(user["token"]))
        assert response.status_code == 403, path


async def test_staff_can_read_stats_but_not_admin_only_routes(client, db):
    staff = await _user(client, "staff_user")
    await _set_role(db, staff["user"]["id"], "staff")

    stats = await client.get(f"{API}/admin/stats", headers=bearer(staff["token"]))
    assert stats.status_code == 200
    assert stats.json()["total_users"] == 1

    audit = await client.get(f"{API}/admin/audit-log", headers=bearer(staff["token"]))
    assert audit.status_code == 403


async def test_admin_can_change_a_role_and_the_change_is_audited(client, db):
    admin = await _user(client, "admin_user")
    await _set_role(db, admin["user"]["id"], "admin")
    target = await _user(client, "jane_doe")

    response = await client.put(
        f"{API}/admin/users/{target['user']['id']}/role",
        json={"role": "staff"},
        headers=bearer(admin["token"]),
    )
    assert response.status_code == 200, response.text

    stored = await db.users.find_one({"_id": ObjectId(target["user"]["id"])})
    assert stored["role"] == "staff"

    entry = await db.audit_log.find_one({"action": "set_role"})
    assert entry is not None
    assert entry["target"] == target["user"]["id"]
    assert entry["detail"] == {"previous_role": "user", "new_role": "staff"}


async def test_a_user_cannot_change_their_own_role(client, db):
    user = await _user(client, "jane_doe")

    response = await client.put(
        f"{API}/admin/users/{user['user']['id']}/role",
        json={"role": "admin"},
        headers=bearer(user["token"]),
    )
    assert response.status_code == 403

    stored = await db.users.find_one({"_id": ObjectId(user["user"]["id"])})
    assert stored["role"] == "user"
