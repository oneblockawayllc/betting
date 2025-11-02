import pytest
from datetime import datetime
from src.pipeline import DailyPredictionPipeline
from src.data.injury_reports import InjuryStatus


@pytest.mark.asyncio
async def test_pipeline_run():
    """Test running daily prediction pipeline"""
    pipeline = DailyPredictionPipeline()

    results = await pipeline.run()

    assert "games_processed" in results
    assert "predictions_generated" in results


@pytest.mark.asyncio
async def test_process_single_game():
    """Test processing a single game"""
    pipeline = DailyPredictionPipeline()

    game_data = {
        "game_id": "0022400123",
        "home_team": "BOS",
        "away_team": "LAL",
        "game_date": datetime(2025, 10, 31, 19, 0)
    }

    prediction = await pipeline.process_game(game_data)

    assert prediction is not None
    assert "recommended_pick" in prediction


@pytest.mark.asyncio
async def test_tier2_uses_real_player_data():
    """Test that Tier 2 scoring uses actual player stats, not placeholders"""
    pipeline = DailyPredictionPipeline()

    # Mock injury with specific player
    async def mock_fetch_injuries(team):
        return [
            {
                "player_name": "LeBron James",
                "status": InjuryStatus.OUT,
                "injury_type": "ankle"
            }
        ]

    pipeline.injury_fetcher.fetch_team_injuries = mock_fetch_injuries

    tier2 = await pipeline.calculate_tier2_factors("LAL", datetime(2025, 11, 1))

    # Should use real player impact (SUPERSTAR for LeBron)
    # Not the old default (STARTER)
    assert tier2["injury_impact"] < -5.0  # SUPERSTAR out is severe

    await pipeline.close()


@pytest.mark.asyncio
async def test_tier2_uses_real_lineup_continuity():
    """Test that Tier 2 scoring uses actual lineup continuity, not placeholders"""
    pipeline = DailyPredictionPipeline()

    tier2 = await pipeline.calculate_tier2_factors("BOS", datetime(2025, 11, 1))

    # Should have real continuity data, not {"starters_unchanged": 5, "games_with_lineup": 10}
    assert "lineup_continuity" in tier2
    assert tier2["lineup_continuity"] != 0  # Should have some score

    await pipeline.close()


@pytest.mark.asyncio
async def test_process_game_includes_market_signals():
    """Test that predictions include Tier 3 market intelligence"""
    pipeline = DailyPredictionPipeline()

    game_data = {
        "game_id": "0022400123",
        "home_team": "BOS",
        "away_team": "LAL",
        "game_date": datetime(2025, 10, 31, 19, 0)
    }

    prediction = await pipeline.process_game(game_data)

    assert prediction is not None
    assert "best_available_line" in prediction  # Line shopping result
    assert "sharp_signal" in prediction  # Market movement signal

    await pipeline.close()
