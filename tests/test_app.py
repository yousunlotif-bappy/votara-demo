import os
import sys
import pytest

# Add project root folder to Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client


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

    