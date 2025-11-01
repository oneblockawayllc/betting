import pytest
from datetime import datetime
from src.pipeline import DailyPredictionPipeline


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
