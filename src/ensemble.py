from typing import Dict


class EnsembleCombiner:
    """
    Combines baseline (Vegas) and external factors models
    Default: 60% baseline / 40% external factors
    """

    def __init__(
        self,
        baseline_weight: float = 0.6,
        external_factors_weight: float = 0.4
    ):
        """
        Args:
        - baseline_weight: Weight for Vegas baseline (default 0.6)
        - external_factors_weight: Weight for external factors (default 0.4)
        """
        assert abs(baseline_weight + external_factors_weight - 1.0) < 0.001
        self.baseline_weight = baseline_weight
        self.external_weight = external_factors_weight

    def combine(
        self,
        baseline_probability: float,
        external_factors_adjustment: float
    ) -> float:
        """
        Combine baseline and external factors

        Args:
        - baseline_probability: Vegas implied probability (0-1)
        - external_factors_adjustment: +/- adjustment from factors

        Returns: Final probability (0-1)
        """
        # Apply external factors as adjustment to baseline
        adjusted_probability = baseline_probability + external_factors_adjustment

        # Blend weighted average
        final = (
            self.baseline_weight * baseline_probability +
            self.external_weight * adjusted_probability
        )

        # Clamp to valid probability range
        return max(0.01, min(0.99, final))

    def calculate_expected_value(
        self,
        our_probability: float,
        market_odds: int
    ) -> float:
        """
        Calculate expected value of a bet

        Formula: (our_prob * win_amount) - ((1 - our_prob) * risk_amount)

        Returns: EV as percentage (e.g., 0.05 = 5% EV)
        """
        from src.data.vegas_lines import VegasLinesFetcher

        fetcher = VegasLinesFetcher()
        market_prob = fetcher.american_to_probability(market_odds)

        # Calculate win amount per $1 risked
        if market_odds < 0:
            win_amount = 100 / abs(market_odds)
        else:
            win_amount = market_odds / 100

        # EV = (our_prob × win) - ((1 - our_prob) × 1)
        ev = (our_probability * win_amount) - ((1 - our_probability) * 1)

        return ev

    def calculate_kelly_criterion(
        self,
        our_probability: float,
        market_odds: int,
        bankroll: float
    ) -> float:
        """
        Calculate optimal bet size using Kelly Criterion

        Formula: (bp - q) / b
        where:
        - b = decimal odds - 1
        - p = our probability
        - q = 1 - p

        Returns: Bet size as fraction of bankroll (capped at 5%)
        """
        if market_odds < 0:
            decimal_odds = (100 / abs(market_odds)) + 1
        else:
            decimal_odds = (market_odds / 100) + 1

        b = decimal_odds - 1
        p = our_probability
        q = 1 - p

        kelly = (b * p - q) / b

        # Cap at 5% for safety (fractional Kelly)
        kelly_fraction = max(0, min(kelly, 0.05))

        return kelly_fraction * bankroll

    def convert_factors_to_adjustment(
        self,
        home_factor_score: float,
        away_factor_score: float
    ) -> Dict[str, float]:
        """
        Convert factor scores to probability adjustments

        Factor scores range from -9 to +3 per team
        Convert to probability shift

        Returns dict with home_adjustment and away_adjustment
        """
        # Heuristic: Each factor point = ~1% probability shift
        # Adjust based on backtesting results
        FACTOR_TO_PROBABILITY = 0.01

        home_adjustment = home_factor_score * FACTOR_TO_PROBABILITY
        away_adjustment = away_factor_score * FACTOR_TO_PROBABILITY

        # Normalize so they sum to zero (zero-sum game)
        net_adjustment = (home_adjustment - away_adjustment) / 2

        return {
            "home_adjustment": net_adjustment,
            "away_adjustment": -net_adjustment
        }
