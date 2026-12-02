import io
import json

from docx import Document
from reportlab.pdfgen import canvas

from tests.helpers import API, bearer, cv_payload, register_user


def make_pdf(text: str = "Jane Doe Backend Engineer") -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 720, text)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def make_docx(text: str = "Jane Doe Backend Engineer") -> bytes:
    document = Document()
    document.add_paragraph(text)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


async def test_upload_requires_authentication(client):
    response = await client.post(
        f"{API}/cv/upload-cv",
        files={"file": ("cv.json", json.dumps(cv_payload()), "application/json")},
    )

    assert response.status_code == 401


async def test_upload_json_returns_parsed_cv_data(client):
    """Regression: the JSON branch used ``json.loads`` without importing json."""
    token = (await register_user(client, username="json_importer"))["token"]
    client.cookies.clear()

    response = await client.post(
        f"{API}/cv/upload-cv",
        files={"file": ("cv.json", json.dumps(cv_payload()), "application/json")},
        headers=bearer(token),
    )

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert data["personal_info"]["full_name"] == "Jane Doe"
    assert data["skills"] == ["Python", "FastAPI", "MongoDB"]


async def test_upload_json_defaults_missing_sections(client):
    token = (await register_user(client, username="json_defaults"))["token"]
    client.cookies.clear()

    response = await client.post(
        f"{API}/cv/upload-cv",
        files={
            "file": (
                "minimal.json",
                json.dumps({"summary": "Only a summary."}),
                "application/json",
            )
        },
        headers=bearer(token),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["summary"] == "Only a summary."
    assert data["skills"] == []
    assert data["personal_info"]["full_name"] == ""


async def test_upload_rejects_invalid_json(client):
    token = (await register_user(client, username="bad_json"))["token"]
    client.cookies.clear()

    response = await client.post(
        f"{API}/cv/upload-cv",
        files={"file": ("cv.json", b"{not valid json", "application/json")},
        headers=bearer(token),
    )

    assert response.status_code == 400
    assert "Invalid JSON" in response.json()["detail"]


async def test_upload_rejects_json_that_does_not_match_schema(client):
    token = (await register_user(client, username="schema_json"))["token"]
    client.cookies.clear()

    response = await client.post(
        f"{API}/cv/upload-cv",
        files={"file": ("cv.json", b'{"skills": "not-a-list"}', "application/json")},
        headers=bearer(token),
    )

    assert response.status_code == 400
    assert "does not match CV schema" in response.json()["detail"]


async def test_upload_rejects_unsupported_file_type(client):
    token = (await register_user(client, username="txt_uploader"))["token"]
    client.cookies.clear()

    response = await client.post(
        f"{API}/cv/upload-cv",
        files={"file": ("cv.txt", b"plain text", "text/plain")},
        headers=bearer(token),
    )

    assert response.status_code == 400
    assert "Unsupported file type" in response.json()["detail"]


async def test_upload_rejects_files_over_the_size_limit(client):
    token = (await register_user(client, username="big_uploader"))["token"]
    client.cookies.clear()

    response = await client.post(
        f"{API}/cv/upload-cv",
        files={
            "file": ("cv.json", b"x" * (5 * 1024 * 1024 + 1), "application/json")
        },
        headers=bearer(token),
    )

    assert response.status_code == 413


async def test_upload_pdf_extracts_text_and_returns_ai_data(client, monkeypatch):
    token = (await register_user(client, username="pdf_uploader"))["token"]
    client.cookies.clear()
    captured = {}

    async def fake_extract(text: str) -> dict:
        captured["text"] = text
        return cv_payload(summary="Imported from PDF")

    monkeypatch.setattr("app.services.ai_service.extract_cv_from_text", fake_extract)

    response = await client.post(
        f"{API}/cv/upload-cv",
        files={"file": ("cv.pdf", make_pdf(), "application/pdf")},
        headers=bearer(token),
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["summary"] == "Imported from PDF"
    assert "Jane Doe Backend Engineer" in captured["text"]


async def test_upload_docx_extracts_text_and_returns_ai_data(client, monkeypatch):
    token = (await register_user(client, username="docx_uploader"))["token"]
    client.cookies.clear()
    captured = {}

    async def fake_extract(text: str) -> dict:
        captured["text"] = text
        return cv_payload(summary="Imported from DOCX")

    monkeypatch.setattr("app.services.ai_service.extract_cv_from_text", fake_extract)

    response = await client.post(
        f"{API}/cv/upload-cv",
        files={
            "file": (
                "cv.docx",
                make_docx(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=bearer(token),
    )

    assert response.status_code == 200, response.text
    assert response.json()["data"]["summary"] == "Imported from DOCX"
    assert "Jane Doe Backend Engineer" in captured["text"]
