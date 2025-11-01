import pytest
from src.recommendations import RecommendationEngine, BetType


def test_generate_best_straight_bet():
    """Test finding best single bet"""
    engine = RecommendationEngine()

    game_predictions = [
        {
            "game_id": "001",
            "bet_type": BetType.MONEYLINE,
            "pick": "BOS",
            "ev": 0.08,
            "confidence": 75
        },
        {
            "game_id": "001",
            "bet_type": BetType.SPREAD,
            "pick": "BOS -5.5",
            "ev": 0.05,
            "confidence": 70
        }
    ]

    best = engine.get_best_straight_bet(game_predictions)

    assert best["bet_type"] == BetType.MONEYLINE
    assert best["ev"] == 0.08


def test_build_parlay_no_correlation():
    """Test parlay builder filters correlated bets"""
    engine = RecommendationEngine()

    available_bets = [
        {"game_id": "001", "pick": "BOS", "ev": 0.05},
        {"game_id": "001", "pick": "BOS -5.5", "ev": 0.04},  # Correlated
        {"game_id": "002", "pick": "LAL", "ev": 0.06}
    ]

    parlay = engine.build_parlay(available_bets, leg_count=2)

    # Should not include both BOS picks
    game_ids = [bet["game_id"] for bet in parlay]
    assert len(set(game_ids)) == len(game_ids)  # No duplicates
