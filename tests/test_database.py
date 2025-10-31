import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.database import Base, get_db, init_db


def test_database_initialization():
    """Test database can be initialized"""
    engine = create_engine("sqlite:///:memory:")
    init_db(engine)

    # Verify tables created
    assert Base.metadata.tables
    assert "games" in Base.metadata.tables
    assert "predictions" in Base.metadata.tables
    assert "factor_scores" in Base.metadata.tables


from datetime import datetime
from src.models import Game, Prediction, FactorScore


def test_game_model():
    """Test Game model has required fields"""
    game = Game(
        game_id="0022400123",
        game_date=datetime(2025, 10, 31, 19, 0),
        home_team="BOS",
        away_team="LAL",
        home_score=None,
        away_score=None
    )

    assert game.game_id == "0022400123"
    assert game.home_team == "BOS"
    assert game.away_team == "LAL"
