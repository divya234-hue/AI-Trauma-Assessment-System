"""Sign in for tests that need an account. Not collected by discovery."""

from fastapi.testclient import TestClient


API = "/api/v1"
# Public test value that protects nothing.
PASSWORD = "Fictional-Pass-1"


def sign_in_administrator(client: TestClient) -> None:
    """Complete the first-run setup; the client keeps the session cookie."""
    response = client.post(
        f"{API}/auth/setup",
        json={"username": "admin", "display_name": "Asha Admin", "password": PASSWORD},
    )
    assert response.status_code == 201, response.text


def sign_in_as(administrator: TestClient, role: str, username: str) -> TestClient:
    """Create an account and return a new client that is signed in with it."""
    response = administrator.post(
        f"{API}/users",
        json={
            "username": username,
            "display_name": username.title(),
            "password": PASSWORD,
            "role": role,
        },
    )
    assert response.status_code == 201, response.text
    client = TestClient(administrator.app, base_url="http://localhost")
    response = client.post(
        f"{API}/auth/login", json={"username": username, "password": PASSWORD}
    )
    assert response.status_code == 200, response.text
    return client
