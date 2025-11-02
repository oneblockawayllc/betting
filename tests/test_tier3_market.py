import pytest
from datetime import datetime, timedelta
from src.scoring.tier3_market import Tier3MarketScorer


def test_detect_reverse_line_movement():
    """Test detection of reverse line movement (sharp signal)"""
    scorer = Tier3MarketScorer()

    # Line moved FROM -150 TO -140 (toward dog)
    # This is reverse movement if public is on favorite
    signal = scorer.detect_reverse_movement(
        opening_line=-150,
        current_line=-140,
        public_percentage=None  # Don't have betting % data
    )

    assert signal is not None
    assert signal["is_reverse"] == True
    assert signal["sharp_side"] == "away"


def test_calculate_movement_velocity():
    """Test line movement speed calculation"""
    scorer = Tier3MarketScorer()

    velocity = scorer.calculate_movement_velocity(
        opening_line=-150,
        current_line=-165,
        hours_elapsed=12
    )

    # Moved 15 points in 12 hours = 1.25 pts/hr
    assert velocity == pytest.approx(1.25, rel=0.1)


def test_score_market_signals():
    """Test overall market signal scoring"""
    scorer = Tier3MarketScorer()

    movements = [
        {
            "timestamp": datetime.now() - timedelta(hours=12),
            "home_moneyline": -150
        },
        {
            "timestamp": datetime.now() - timedelta(hours=2),
            "home_moneyline": -165
        },
        {
            "timestamp": datetime.now(),
            "home_moneyline": -170
        }
    ]

    score = scorer.score_market_signals(
        movements,
        best_line=-165
    )

    assert "home_market_score" in score
    assert "away_market_score" in score
    assert "sharp_signal" in score
