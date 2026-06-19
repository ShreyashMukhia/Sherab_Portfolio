"""Backend API tests for Football Player Portfolio."""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://football-highlights-15.preview.emergentagent.com').rstrip('/')


@pytest.fixture
def api_client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# ---- Health ----
class TestHealth:
    def test_root(self, api_client):
        r = api_client.get(f"{BASE_URL}/api/")
        assert r.status_code == 200
        assert r.json() == {"message": "Hello World"}


# ---- Status existing endpoints ----
class TestStatus:
    def test_create_status(self, api_client):
        r = api_client.post(f"{BASE_URL}/api/status", json={"client_name": "TEST_client"})
        assert r.status_code == 200
        d = r.json()
        assert d["client_name"] == "TEST_client"
        assert "id" in d and "timestamp" in d

    def test_list_status(self, api_client):
        r = api_client.get(f"{BASE_URL}/api/status")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


# ---- Contact ----
class TestContact:
    created_id = None

    def test_create_contact_message(self, api_client):
        payload = {
            "name": "TEST_John",
            "email": "test_john@example.com",
            "subject": "TEST_Subject",
            "message": "This is a TEST message body."
        }
        r = api_client.post(f"{BASE_URL}/api/contact", json=payload)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["name"] == payload["name"]
        assert d["email"] == payload["email"]
        assert d["subject"] == payload["subject"]
        assert d["message"] == payload["message"]
        assert "id" in d and "created_at" in d
        TestContact.created_id = d["id"]

    def test_get_contact_returns_created(self, api_client):
        r = api_client.get(f"{BASE_URL}/api/contact")
        assert r.status_code == 200
        msgs = r.json()
        assert isinstance(msgs, list)
        assert any(m.get("id") == TestContact.created_id for m in msgs), "Created message not found in list"

    def test_contact_missing_message_returns_422(self, api_client):
        payload = {"name": "TEST_Jane", "email": "test_jane@example.com", "subject": "x"}
        r = api_client.post(f"{BASE_URL}/api/contact", json=payload)
        assert r.status_code == 422

    def test_contact_invalid_email_returns_422(self, api_client):
        payload = {"name": "TEST_Jake", "email": "not-an-email", "message": "hi"}
        r = api_client.post(f"{BASE_URL}/api/contact", json=payload)
        assert r.status_code == 422

    def test_contact_empty_message_returns_422(self, api_client):
        payload = {"name": "TEST_Z", "email": "z@example.com", "message": ""}
        r = api_client.post(f"{BASE_URL}/api/contact", json=payload)
        assert r.status_code == 422
