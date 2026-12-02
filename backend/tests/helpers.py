"""Helpers shared by the API tests."""

import secrets

from httpx import AsyncClient

API = "/api/v1"

# Generated per run — tests only need *a* password, never a known one.
TEST_PASSWORD = secrets.token_urlsafe(18)


def cv_payload(**overrides) -> dict:
    """A complete, valid CVData payload."""
    data = {
        "personal_info": {
            "full_name": "Jane Doe",
            "job_title": "Backend Engineer",
            "email": "jane@example.com",
            "phone": "+2348000000000",
            "location": "Lagos, Nigeria",
            "linkedin": "",
            "github": "",
            "portfolio": "",
            "website": "",
        },
        "summary": "Backend engineer focused on reliable APIs and data pipelines.",
        "skills": ["Python", "FastAPI", "MongoDB"],
        "experience": [
            {
                "company": "Acme",
                "role": "Backend Engineer",
                "start_date": "2022-01",
                "end_date": "",
                "current": True,
                "description": "Owns the public API.",
                "achievements": ["Cut p95 latency by 38%"],
            }
        ],
        "education": [
            {
                "institution": "University of Lagos",
                "degree": "BSc",
                "field": "Computer Science",
                "start_date": "2017",
                "end_date": "2021",
                "grade": "2:1",
                "description": "",
            }
        ],
        "certifications": [],
        "projects": [],
        "awards": [],
        "languages": [{"language": "English", "proficiency": "Native"}],
        "volunteer": [],
        "job_description": "",
        "career_level": "mid",
        "industry": "tech",
        "target_role": "Senior Backend Engineer",
    }
    data.update(overrides)
    return data


def bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def register_user(
    client: AsyncClient,
    username: str = "jane_doe",
    password: str | None = None,
    **extra,
) -> dict:
    """Register a user and return the full response body (includes ``token``)."""
    response = await client.post(
        f"{API}/auth/register",
        json={"username": username, "password": password or TEST_PASSWORD, **extra},
        headers={"X-Return-Token": "true"},
    )
    assert response.status_code == 200, response.text
    return response.json()


async def create_cv(client: AsyncClient, token: str, **overrides) -> dict:
    body = {
        "title": "Backend Engineer CV",
        "data": cv_payload(),
        "is_public": False,
        **overrides,
    }
    response = await client.post(f"{API}/cv", json=body, headers=bearer(token))
    assert response.status_code == 200, response.text
    return response.json()
