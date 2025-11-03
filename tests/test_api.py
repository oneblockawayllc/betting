import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.database import init_db

# Initialize database before tests
init_db()

client = TestClient(app)


def test_health_check():
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_get_todays_recommendations():
    """Test getting today's recommendations"""
    response = client.get("/api/recommendations/today")
    assert response.status_code == 200

    data = response.json()
    assert "best_straight_bet" in data
    assert "parlays" in data


def test_recommendations_include_market_intel():
    """Test that recommendations include market intelligence"""
    response = client.get("/api/recommendations/today")
    assert response.status_code == 200

    data = response.json()

    if data["best_straight_bet"]:
        bet = data["best_straight_bet"]
        assert "best_available_line" in bet
        assert "sharp_signal" in bet
