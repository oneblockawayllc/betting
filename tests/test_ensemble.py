from src.ensemble import EnsembleCombiner


def test_combine_predictions_60_40():
    """Test 60/40 ensemble blend"""
    combiner = EnsembleCombiner(
        baseline_weight=0.6,
        external_factors_weight=0.4
    )

    result = combiner.combine(
        baseline_probability=0.60,  # Vegas says 60% home win
        external_factors_adjustment=-0.10  # Factors say -10% (tired team)
    )

    # Should blend to ~56% (0.6 * 0.60 + 0.4 * 0.50)
    assert 0.55 < result < 0.57


def test_calculate_expected_value():
    """Test EV calculation"""
    combiner = EnsembleCombiner()

    ev = combiner.calculate_expected_value(
        our_probability=0.55,
        market_odds=-150  # Implied 60%
    )

    # Positive EV since we think 55% but market implies 60%
    assert ev < 0  # Actually negative EV in this case
