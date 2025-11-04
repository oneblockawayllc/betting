"""
Tests for ParlayBuilder incremental parlay builder
"""

import pytest
from src.parlay_builder import ParlayBuilder


def test_build_incremental_parlay():
    """Test incremental parlay builder (3-leg base + additions)"""
    builder = ParlayBuilder()

    legs = [
        {"pick": "BOS ML", "odds": -150, "confidence": 68.5, "ev": 0.032, "game_id": "game1"},
        {"pick": "LAL ML", "odds": -110, "confidence": 65.0, "ev": 0.028, "game_id": "game2"},
        {"pick": "MIA +5.5", "odds": -110, "confidence": 62.0, "ev": 0.025, "game_id": "game3"},
        {"pick": "DEN ML", "odds": -200, "confidence": 70.0, "ev": 0.015, "game_id": "game4"},
        {"pick": "PHX +3", "odds": +120, "confidence": 55.0, "ev": 0.041, "game_id": "game5"},
    ]

    result = builder.build_incremental_parlay(legs, max_legs=5)

    # Check structure
    assert "base_3_leg" in result
    assert "add_4th_leg" in result
    assert "add_5th_leg" in result

    # Base 3-leg should have 3 legs
    base = result["base_3_leg"]
    assert len(base["legs"]) == 3
    assert "combined_odds" in base
    assert "combined_probability" in base
    assert "combined_ev" in base

    # 4th leg addition
    fourth = result["add_4th_leg"]
    assert "recommended_leg" in fourth
    assert "new_4_leg_parlay" in fourth
    assert len(fourth["new_4_leg_parlay"]["all_legs"]) == 4

    # Diversity check: no duplicate game_ids in any parlay
    base_game_ids = [leg["game_id"] for leg in base["legs"]]
    assert len(base_game_ids) == len(set(base_game_ids))
