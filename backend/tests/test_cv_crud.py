from tests.helpers import API, bearer, create_cv, cv_payload, register_user


async def test_cv_requires_authentication(client):
    assert (await client.get(f"{API}/cv")).status_code == 401
    assert (await client.post(f"{API}/cv", json={"title": "CV"})).status_code == 401


async def test_create_and_list_cvs(client):
    body = await register_user(client, username="cv_owner")
    token = body["token"]
    client.cookies.clear()

    created = await create_cv(client, token)

    assert created["title"] == "Backend Engineer CV"
    assert created["owner_username"] == "cv_owner"
    assert created["is_public"] is False
    assert created["slug"] is None
    assert created["data"]["personal_info"]["full_name"] == "Jane Doe"

    listing = await client.get(f"{API}/cv", headers=bearer(token))
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["cvs"][0]["id"] == created["id"]


async def test_get_cv_rejects_invalid_id(client):
    token = (await register_user(client, username="id_user"))["token"]
    client.cookies.clear()

    response = await client.get(f"{API}/cv/not-an-object-id", headers=bearer(token))

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid ID format"


async def test_update_cv_creates_history_snapshot(client, db):
    token = (await register_user(client, username="history_user"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token)

    response = await client.put(
        f"{API}/cv/{cv['id']}",
        json={"title": "Updated CV", "data": cv_payload(summary="Updated summary.")},
        headers=bearer(token),
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated CV"
    assert response.json()["data"]["summary"] == "Updated summary."
    assert await db.cv_history.count_documents({"cv_id": cv["id"]}) == 1

    history = await client.get(f"{API}/cv/{cv['id']}/history", headers=bearer(token))
    assert history.status_code == 200
    assert history.json()[0]["snapshot"]["summary"].startswith("Backend engineer")


async def test_update_visibility_sets_and_clears_slug(client):
    token = (await register_user(client, username="slug_user"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token, title="Backend Engineer CV")

    published = await client.put(
        f"{API}/cv/{cv['id']}", json={"is_public": True}, headers=bearer(token)
    )
    assert published.json()["slug"] == "slug_user-backend-engineer-cv"

    unpublished = await client.put(
        f"{API}/cv/{cv['id']}", json={"is_public": False}, headers=bearer(token)
    )
    assert unpublished.json()["slug"] is None


async def test_duplicate_cv_is_private_copy(client):
    token = (await register_user(client, username="dup_cv_user"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token, is_public=True)

    response = await client.post(f"{API}/cv/{cv['id']}/duplicate", headers=bearer(token))

    assert response.status_code == 200
    assert response.json()["title"] == "Backend Engineer CV (copy)"
    assert response.json()["is_public"] is False
    assert response.json()["id"] != cv["id"]


async def test_delete_cv_removes_record_and_history(client, db):
    token = (await register_user(client, username="delete_cv_user"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token)
    await client.put(f"{API}/cv/{cv['id']}", json={"title": "v2"}, headers=bearer(token))

    response = await client.delete(f"{API}/cv/{cv['id']}", headers=bearer(token))

    assert response.status_code == 200
    assert await db.cvs.count_documents({}) == 0
    assert await db.cv_history.count_documents({}) == 0


async def test_other_users_cannot_read_or_write_private_cv(client):
    owner = await register_user(client, username="owner_user")
    other = await register_user(client, username="other_user")
    client.cookies.clear()
    cv = await create_cv(client, owner["token"])

    assert (
        await client.get(f"{API}/cv/{cv['id']}", headers=bearer(other["token"]))
    ).status_code == 403
    assert (
        await client.put(
            f"{API}/cv/{cv['id']}", json={"title": "hijack"}, headers=bearer(other["token"])
        )
    ).status_code == 403
    assert (
        await client.delete(f"{API}/cv/{cv['id']}", headers=bearer(other["token"]))
    ).status_code == 403


async def test_public_cv_is_readable_by_other_users(client):
    owner = await register_user(client, username="public_owner")
    other = await register_user(client, username="public_reader")
    client.cookies.clear()
    cv = await create_cv(client, owner["token"], is_public=True)

    response = await client.get(f"{API}/cv/{cv['id']}", headers=bearer(other["token"]))

    assert response.status_code == 200
    assert response.json()["owner_username"] == "public_owner"


async def test_create_rejects_out_of_range_page_count(client):
    token = (await register_user(client, username="page_user"))["token"]
    client.cookies.clear()

    response = await client.post(
        f"{API}/cv",
        json={"title": "Bad pages", "data": cv_payload(), "page_count": 5},
        headers=bearer(token),
    )

    assert response.status_code == 422
