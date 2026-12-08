"""Public CV privacy: redaction, browse cards, profile contact and the sitemap.

These are security-relevant: a public CV is served to anonymous readers, and the
owner's ``show_*`` flags are the only thing standing between a shared CV and a
scraped email address.
"""

from tests.helpers import API, bearer, create_cv, register_user


async def _user(client, username: str) -> dict:
    """Register a user and drop the session cookie.

    Registration also sets the HttpOnly cookie, and the middleware prefers the
    cookie over a bearer header. These tests authenticate with bearer tokens, so
    a leftover cookie from a second registration would silently win.
    """
    user = await register_user(client, username)
    client.cookies.clear()
    return user


async def _public_cv(client, token: str, **overrides) -> dict:
    body = {"title": "Public CV", "is_public": True}
    body.update(overrides)
    return await create_cv(client, token, **body)


async def test_public_cv_redacts_hidden_fields(client):
    user = await _user(client, "jane_doe")
    cv = await _public_cv(
        client,
        user["token"],
        show_name=False,
        show_email=False,
        show_phone=False,
        show_experience=False,
    )

    response = await client.get(f"{API}/public/cv/jane_doe/{cv['slug']}")
    assert response.status_code == 200, response.text

    data = response.json()["data"]
    info = data["personal_info"]
    assert info["full_name"] == ""
    assert info["email"] == ""
    assert info["phone"] == ""
    assert data["experience"] == []
    # Content that is not identity- or history-bearing stays visible.
    assert info["location"] == "Lagos, Nigeria"
    assert data["skills"] == ["Python", "FastAPI", "MongoDB"]


async def test_public_cv_shows_fields_the_owner_allows(client):
    user = await _user(client, "jane_doe")
    cv = await _public_cv(
        client,
        user["token"],
        show_name=True,
        show_email=True,
        show_phone=True,
    )

    response = await client.get(f"{API}/public/cv/jane_doe/{cv['slug']}")
    assert response.status_code == 200
    info = response.json()["data"]["personal_info"]
    assert info["full_name"] == "Jane Doe"
    assert info["email"] == "jane@example.com"
    assert info["phone"] == "+2348000000000"


async def test_private_cv_is_not_reachable_without_publishing(client):
    user = await _user(client, "jane_doe")
    cv = await create_cv(client, user["token"], title="Private CV")
    assert cv["slug"] is None

    response = await client.get(f"{API}/public/cv/jane_doe/private-cv")
    assert response.status_code == 404


async def test_redaction_does_not_mutate_the_stored_cv(client):
    user = await _user(client, "jane_doe")
    cv = await _public_cv(client, user["token"], show_name=False, show_email=False)

    await client.get(f"{API}/public/cv/jane_doe/public-cv")

    own = await client.get(f"{API}/cv/{cv['id']}", headers=bearer(user["token"]))
    assert own.status_code == 200
    info = own.json()["data"]["personal_info"]
    assert info["full_name"] == "Jane Doe"
    assert info["email"] == "jane@example.com"


async def test_browse_lists_only_public_cvs_and_respects_privacy(client):
    owner = await _user(client, "jane_doe")
    other = await _user(client, "john_doe")
    await _public_cv(client, owner["token"], show_name=False, show_email=False)
    await create_cv(client, owner["token"], title="Hidden CV")
    await _public_cv(client, other["token"], title="Other CV")

    response = await client.get(f"{API}/public/cvs/browse")
    assert response.status_code == 200
    payload = response.json()

    assert payload["total"] == 2
    assert {item["title"] for item in payload["items"]} == {"Public CV", "Other CV"}

    jane = next(item for item in payload["items"] if item["title"] == "Public CV")
    assert jane["name"] == ""
    assert jane["email"] == ""


async def test_public_profile_only_exposes_contact_details_the_owner_shares(client):
    user = await _user(client, "jane_doe")
    await _public_cv(client, user["token"], show_email=False, show_phone=False)

    hidden = await client.get(f"{API}/public/profile/jane_doe")
    assert hidden.status_code == 200
    contact = hidden.json()["contact"]
    assert contact["location"] == "Lagos, Nigeria"
    assert "email" not in contact
    assert "phone" not in contact


async def test_public_profile_shares_contact_when_enabled(client):
    user = await _user(client, "jane_doe")
    await _public_cv(client, user["token"], show_email=True, show_phone=True)

    response = await client.get(f"{API}/public/profile/jane_doe")
    assert response.status_code == 200
    contact = response.json()["contact"]
    assert contact["email"] == "jane@example.com"
    assert contact["phone"] == "+2348000000000"


async def test_sitemap_lists_public_cvs_only(client):
    user = await _user(client, "jane_doe")
    await _public_cv(client, user["token"])
    await create_cv(client, user["token"], title="Hidden CV")

    response = await client.get(f"{API}/public/sitemap.xml")
    assert response.status_code == 200
    assert "jane_doe-public-cv" in response.text
    assert "hidden-cv" not in response.text
