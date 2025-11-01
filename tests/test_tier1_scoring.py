import pytest
from datetime import datetime, timedelta
from src.scoring.tier1_fatigue import Tier1FatigueScorer


def test_back_to_back_away_to_home():
    """Test B2B away→home scenario"""
    scorer = Tier1FatigueScorer()

    score = scorer.calculate_back_to_back_score(
        last_game_home=False,
        current_game_home=True
    )

    assert score == -1.5  # Best B2B scenario


def test_back_to_back_worst_case():
    """Test B2B home→away scenario"""
    scorer = Tier1FatigueScorer()

    score = scorer.calculate_back_to_back_score(
        last_game_home=True,
        current_game_home=False
    )

    assert score == -2.5


def test_travel_distance_and_direction():
    """Test travel scoring with distance and direction"""
    scorer = Tier1FatigueScorer()

    # LAL to BOS (>2500mi EAST) = worst case
    score = scorer.calculate_travel_score(
        from_team="LAL",
        to_team="BOS",
        distance_miles=2800
    )

    assert score == -3.0  # Worst travel scenario


def test_worst_case_scenario():
    """Test compounding worst case: B2B + East travel >1500mi"""
    scorer = Tier1FatigueScorer()

    result = scorer.calculate_total_tier1_score(
        team="LAL",
        opponent="BOS",
        is_home=False,  # Away game
        rest_days=0,  # Back-to-back
        last_game_home=True,  # Home→Away B2B
        travel_from_team="LAL"  # Coast-to-coast east
    )

    # Should hit the -5.0 floor
    assert result["total"] <= -5.0
    assert result["back_to_back"] < 0
    assert result["travel"] < 0
