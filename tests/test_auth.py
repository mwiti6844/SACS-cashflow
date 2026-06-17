"""Auth: the session gate, the password round-trip, and login/logout."""
from tests.conftest import login

from app.security import hash_password, verify_password


def test_password_hash_round_trip():
    hashed = hash_password("s3cret")
    assert hashed != "s3cret"
    assert verify_password("s3cret", hashed)
    assert not verify_password("wrong", hashed)


def test_unauthenticated_request_redirects_to_login(client):
    resp = client.get("/clients", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"


def test_wrong_password_is_rejected(client):
    resp = client.post(
        "/login",
        data={"email": "andrew@windbrook.example", "password": "nope"},
        follow_redirects=False,
    )
    assert resp.status_code == 401


def test_login_then_access_and_logout(client):
    login(client)
    resp = client.get("/clients", follow_redirects=False)
    assert resp.status_code == 200

    client.post("/logout", follow_redirects=False)
    resp = client.get("/clients", follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/login"
