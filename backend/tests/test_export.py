from tests.helpers import API, bearer, create_cv, cv_payload, register_user


async def test_export_returns_pdf_bytes(client, db):
    token = (await register_user(client, username="pdf_export"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token)

    response = await client.get(
        f"{API}/export/export/{cv['id']}?format=pdf", headers=bearer(token)
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
    assert ".pdf" in response.headers["content-disposition"]
    assert await db.export_events.count_documents({"type": "cv-pdf"}) == 1


async def test_export_returns_docx_bytes(client):
    token = (await register_user(client, username="docx_export"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token)

    response = await client.get(
        f"{API}/export/export/{cv['id']}?format=docx", headers=bearer(token)
    )

    assert response.status_code == 200
    assert response.content.startswith(b"PK")  # DOCX is a zip archive
    assert ".docx" in response.headers["content-disposition"]


async def test_export_returns_plain_text(client):
    token = (await register_user(client, username="txt_export"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token)

    response = await client.get(
        f"{API}/export/export/{cv['id']}?format=txt", headers=bearer(token)
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    body = response.text
    assert "JANE DOE" in body  # plain-text export upper-cases the name
    assert "Backend Engineer" in body
    assert "Python" in body


async def test_export_rejects_unknown_format(client):
    token = (await register_user(client, username="bad_format"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token)

    response = await client.get(
        f"{API}/export/export/{cv['id']}?format=exe", headers=bearer(token)
    )

    assert response.status_code == 422


async def test_export_rejects_invalid_cv_id(client):
    token = (await register_user(client, username="bad_export_id"))["token"]
    client.cookies.clear()

    response = await client.get(
        f"{API}/export/export/not-an-id?format=pdf", headers=bearer(token)
    )

    assert response.status_code == 400


async def test_export_hides_private_cv_from_other_users(client):
    owner = await register_user(client, username="export_owner")
    other = await register_user(client, username="export_other")
    client.cookies.clear()
    cv = await create_cv(client, owner["token"])

    forbidden = await client.get(
        f"{API}/export/export/{cv['id']}?format=pdf", headers=bearer(other["token"])
    )
    assert forbidden.status_code == 403

    await client.put(
        f"{API}/cv/{cv['id']}", json={"is_public": True}, headers=bearer(owner["token"])
    )

    allowed = await client.get(
        f"{API}/export/export/{cv['id']}?format=pdf", headers=bearer(other["token"])
    )
    assert allowed.status_code == 200
    assert allowed.content.startswith(b"%PDF")


async def test_pdf_export_is_cached_on_second_request(client, db):
    token = (await register_user(client, username="cache_export"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token)

    first = await client.get(f"{API}/export/pdf/{cv['id']}", headers=bearer(token))
    second = await client.get(f"{API}/export/pdf/{cv['id']}", headers=bearer(token))

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.content == first.content
    assert await db.pdf_cache.count_documents({}) == 1

    events = await db.export_events.find({"cv_id": cv["id"]}).to_list(10)
    assert [event.get("cached") for event in events] == [False, True]


async def test_public_export_needs_no_auth(client):
    token = (await register_user(client, username="public_export"))["token"]
    client.cookies.clear()
    cv = await create_cv(client, token, is_public=True)

    response = await client.get(
        f"{API}/export/export-public/public_export/{cv['slug']}?format=txt"
    )

    assert response.status_code == 200
    assert "JANE DOE" in response.text


async def test_public_export_404s_for_private_cv(client):
    token = (await register_user(client, username="private_export"))["token"]
    client.cookies.clear()
    await create_cv(client, token)

    response = await client.get(
        f"{API}/export/export-public/private_export/private-export-backend-engineer-cv?format=txt"
    )

    assert response.status_code == 404


async def test_pdf_preview_generates_pdf(client):
    token = (await register_user(client, username="preview_user"))["token"]
    client.cookies.clear()

    response = await client.post(
        f"{API}/export/pdf-preview",
        json={"data": cv_payload(), "title": "Preview", "username": "guest"},
        headers=bearer(token),
    )

    assert response.status_code == 200
    assert response.content.startswith(b"%PDF")


async def test_html_pdf_requires_auth(client):
    response = await client.post(f"{API}/export/html-pdf", json={"html": "<h1>Hi</h1>"})

    assert response.status_code == 401


async def test_html_pdf_returns_generated_pdf(client, db, monkeypatch):
    token = (await register_user(client, username="html_pdf_user"))["token"]
    client.cookies.clear()

    async def fake_html_to_pdf(html: str) -> bytes:
        assert "<h1>" in html
        return b"%PDF-1.4 fake"

    monkeypatch.setattr("app.routers.export.html_to_pdf", fake_html_to_pdf)

    response = await client.post(
        f"{API}/export/html-pdf",
        json={"html": "<h1>Hi</h1>"},
        headers=bearer(token),
    )

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content == b"%PDF-1.4 fake"
    assert await db.export_events.count_documents({"type": "html-pdf"}) == 1
