import pytest
from fastapi.testclient import TestClient
from datetime import datetime
from src.main import app
from src.database import Base, engine, SessionLocal
from src.models import Game, Prediction

client = TestClient(app)

@pytest.fixture
def setup_test_data():
    """Create test database with predictions"""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Create games
    game1 = Game(
        game_id="2025-11-04-BOS-LAL",
        game_date=datetime(2025, 11, 4, 19, 0),
        home_team="BOS",
        away_team="LAL",
        home_moneyline=-150,
        away_moneyline=+130
    )
    game2 = Game(
        game_id="2025-11-04-MIA-DEN",
        game_date=datetime(2025, 11, 4, 20, 0),
        home_team="DEN",
        away_team="MIA",
        home_moneyline=-200,
        away_moneyline=+170
    )
    db.add_all([game1, game2])
    db.flush()

    # Create predictions
    pred1 = Prediction(
        game_id=game1.id,
        bet_type="moneyline",
        recommended_pick="BOS ML",
        confidence=68.5,
        expected_value=0.032,
        baseline_probability=0.60,
        external_factors_adjustment=0.02,
        final_probability=0.685
    )
    pred2 = Prediction(
        game_id=game2.id,
        bet_type="spread",
        recommended_pick="MIA +5.5",
        confidence=72.1,
        expected_value=0.021,
        baseline_probability=0.65,
        external_factors_adjustment=0.015,
        final_probability=0.721
    )
    db.add_all([pred1, pred2])
    db.commit()
    db.close()

    yield

    # Cleanup
    Base.metadata.drop_all(bind=engine)

def test_best_today_endpoint(setup_test_data):
    """Test /api/recommendations/best-today endpoint"""
    response = client.get("/api/recommendations/best-today")

    assert response.status_code == 200
    data = response.json()

    # Check structure
    assert "top_straight_bets" in data
    assert "parlay_builder" in data
    assert "date" in data
    assert "games_analyzed" in data

    # Check straight bets (ranked by confidence)
    straight_bets = data["top_straight_bets"]
    assert len(straight_bets) > 0
    assert straight_bets[0]["confidence"] >= straight_bets[-1]["confidence"]

    # Check parlay builder
    parlay = data["parlay_builder"]
    assert "base_3_leg" in parlay or len(straight_bets) < 3
