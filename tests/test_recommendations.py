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


def test_get_top_n_straight_bets():
    """Test ranking straight bets by confidence with positive EV"""
    engine = RecommendationEngine()

    predictions = [
        {
            "pick": "BOS ML",
            "confidence": 68.5,
            "ev": 0.032,
            "game_id": "game1",
            "probability": 0.685
        },
        {
            "pick": "LAL ML",
            "confidence": 55.2,
            "ev": 0.051,  # Higher EV but lower confidence
            "game_id": "game2",
            "probability": 0.552
        },
        {
            "pick": "MIA +5.5",
            "confidence": 72.1,
            "ev": 0.021,
            "game_id": "game3",
            "probability": 0.721
        },
        {
            "pick": "DEN ML",
            "confidence": 45.0,
            "ev": -0.01,  # Negative EV, should be excluded
            "game_id": "game4",
            "probability": 0.45
        }
    ]

    result = engine.get_top_n_straight_bets(predictions, n=3)

    # Should rank by confidence DESC, only positive EV
    assert len(result) == 3
    assert result[0]["pick"] == "MIA +5.5"  # Highest confidence
    assert result[0]["confidence"] == 72.1
    assert result[1]["pick"] == "BOS ML"
    assert result[2]["pick"] == "LAL ML"

    # DEN ML excluded (negative EV)
    assert all(bet["pick"] != "DEN ML" for bet in result)
