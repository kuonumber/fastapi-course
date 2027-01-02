from secrets import token_hex

from core.config import settings
from tests.utils.users import TEST_LOGIN_PASSWORD


def test_login_and_signing_key_rotation(client, monkeypatch):
    username = f"{token_hex(8)}@example.com"
    password = token_hex(24)
    registration = client.post(
        "/users/", json={"username": username, "email": username, "password": password}
    )
    assert registration.status_code == 200

    bad_login = client.post("/login/token", data={"username": username, "password": TEST_LOGIN_PASSWORD})
    assert bad_login.status_code == 401

    login_form = {"username": username, "password": password}
    login = client.post("/login/token", data=login_form)
    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"
    assert login.json()["access_token"]
    assert "httponly" in login.headers["set-cookie"].lower()

    job = {
        "title": "Test role",
        "company": "Test company",
        "company_url": "https://example.com",
        "location": "Remote",
        "description": "Test description",
        "date_posted": "2025-01-01",
    }
    assert client.post("/job/create-job", json=job).status_code == 200

    monkeypatch.setattr(settings, "SECRET_KEY", token_hex(32))
    assert client.post("/job/create-job", json=job).status_code == 401
    assert client.post("/login/token", data=login_form).status_code == 200
    assert client.post("/job/create-job", json=job).status_code == 200
