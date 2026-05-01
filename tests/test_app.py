import os
import sys
import sqlite3
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import app as app_module


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test_votara.db"

    def get_test_db():
        return sqlite3.connect(test_db)

    conn = sqlite3.connect(test_db)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

    monkeypatch.setattr(app_module, "get_db", get_test_db)

    app_module.app.config["TESTING"] = True
    app_module.app.config["WTF_CSRF_ENABLED"] = False

    with app_module.app.test_client() as client:
        yield client


def register_user(client, username="bappy", password="123456"):
    return client.post("/register", data={
        "username": username,
        "password": password
    }, follow_redirects=True)


def login_user(client, username="bappy", password="123456"):
    return client.post("/login", data={
        "username": username,
        "password": password
    }, follow_redirects=True)


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Your" in response.data


def test_register_page_loads(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert b"Create Account" in response.data


def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"Login" in response.data


def test_register_success(client):
    response = register_user(client)
    assert response.status_code == 200
    assert b"Registration successful" in response.data


def test_register_short_username(client):
    response = client.post("/register", data={
        "username": "ab",
        "password": "123456"
    }, follow_redirects=True)
    assert b"Username must be at least 3 characters" in response.data


def test_register_short_password(client):
    response = client.post("/register", data={
        "username": "bappy",
        "password": "123"
    }, follow_redirects=True)
    assert b"Password must be at least 6 characters" in response.data


def test_duplicate_username(client):
    register_user(client)
    response = register_user(client)
    assert b"Username already exists" in response.data


def test_login_success(client):
    register_user(client)
    response = login_user(client)
    assert response.status_code == 200
    assert b"dashboard" in response.data.lower() or b"Welcome" in response.data


def test_login_wrong_password(client):
    register_user(client)
    response = login_user(client, password="wrongpass")
    assert b"Invalid username or password" in response.data


def test_logout(client):
    register_user(client)
    login_user(client)
    response = client.get("/logout", follow_redirects=True)
    assert response.status_code == 200
    assert b"Login" in response.data


def test_dashboard_requires_login(client):
    response = client.get("/dashboard")
    assert response.status_code in [301, 302]
    assert "/login" in response.location


def test_eligibility_requires_login(client):
    response = client.get("/eligibility")
    assert response.status_code in [301, 302]
    assert "/login" in response.location


def test_score_requires_login(client):
    response = client.get("/score")
    assert response.status_code in [301, 302]
    assert "/login" in response.location


def test_timeline_requires_login(client):
    response = client.get("/timeline")
    assert response.status_code in [301, 302]
    assert "/login" in response.location


def test_guide_requires_login(client):
    response = client.get("/guide")
    assert response.status_code in [301, 302]
    assert "/login" in response.location


def test_assistant_requires_login(client):
    response = client.get("/assistant")
    assert response.status_code in [301, 302]
    assert "/login" in response.location


def test_location_requires_login(client):
    response = client.get("/location")
    assert response.status_code in [301, 302]
    assert "/login" in response.location


def test_feedback_requires_login(client):
    response = client.get("/feedback")
    assert response.status_code in [301, 302]
    assert "/login" in response.location


def test_eligibility_eligible(client):
    register_user(client)
    login_user(client)

    response = client.post("/eligibility", data={
        "age": "20",
        "citizen": "yes"
    }, follow_redirects=True)

    assert b"You are eligible to vote" in response.data


def test_eligibility_not_eligible(client):
    register_user(client)
    login_user(client)

    response = client.post("/eligibility", data={
        "age": "15",
        "citizen": "yes"
    }, follow_redirects=True)

    assert b"You are not eligible to vote" in response.data


def test_score_full_100(client):
    register_user(client)
    login_user(client)

    response = client.post("/score", data={
        "age": "20",
        "citizen": "yes",
        "registered": "yes",
        "location": "yes"
    }, follow_redirects=True)

    assert b"100/100" in response.data


def test_score_partial(client):
    register_user(client)
    login_user(client)

    response = client.post("/score", data={
        "age": "20",
        "citizen": "yes",
        "registered": "no",
        "location": "no"
    }, follow_redirects=True)

    assert b"70/100" in response.data


def test_assistant_registration_response(client):
    register_user(client)
    login_user(client)

    response = client.post("/assistant", data={
        "message": "How can I register?"
    }, follow_redirects=True)

    assert b"registration deadline" in response.data


def test_assistant_fallback_response(client):
    register_user(client)
    login_user(client)

    response = client.post("/assistant", data={
        "message": "random question xyz"
    }, follow_redirects=True)

    assert b"I can help" in response.data


def test_location_google_maps_link(client):
    register_user(client)
    login_user(client)

    response = client.post("/location", data={
        "area": "Dhaka"
    }, follow_redirects=True)

    assert b"Google Maps" in response.data
    assert b"Dhaka" in response.data


def test_feedback_without_firebase(client):
    register_user(client)
    login_user(client)

    response = client.post("/feedback", data={
        "name": "Bappy",
        "email": "bappy@example.com",
        "rating": "5",
        "feedback": "Great project"
    }, follow_redirects=True)

    assert b"Firebase" in response.data


def test_invalid_route(client):
    response = client.get("/unknown-route")
    assert response.status_code == 404

    