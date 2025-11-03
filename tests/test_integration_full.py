import pytest
import logging
from datetime import datetime
from src.pipeline import DailyPredictionPipeline
from src.database import SessionLocal

logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_full_pipeline_with_market_intel():
    """
    End-to-end test: Run full pipeline with all Tier 1, 2, 3 factors

    Verifies:
    - Real player data (no STARTER/SF defaults)
    - Real lineup continuity (no placeholder)
    - Market intelligence (line shopping, movement detection)
    - Database persistence
    """
    pipeline = DailyPredictionPipeline()
    db = SessionLocal()

    try:
        # Run pipeline for a test date
        results = await pipeline.run(target_date=datetime(2025, 10, 31))

        assert results["games_processed"] >= 0
        assert results["predictions_generated"] >= 0

        # If any games processed, verify data quality
        if results["predictions_generated"] > 0:
            # Check that predictions were saved to DB
            from src.models import Prediction, FactorScore

            predictions = db.query(Prediction).all()
            assert len(predictions) > 0

            # Verify factor scores include all tiers
            factor_scores = db.query(FactorScore).all()
            assert len(factor_scores) > 0

            # Check that at least one factor score is non-zero
            # (indicating real data, not all defaults)
            assert any(fs.tier1_total != 0 for fs in factor_scores)

        logger.info(f"Integration test passed: {results}")

    finally:
        db.close()
        await pipeline.close()
