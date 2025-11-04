"""
Combo-Aware Parlay Builder

Intelligently suggests parlay legs using:
- Market confidence (Tier 3 signals)
- Diversity scoring (avoid correlations)
- Risk-adjusted returns for compound gains
"""

from typing import Dict, List, Optional
from datetime import datetime
import logging

from src.scoring.diversity_scorer import DiversityScorer

logger = logging.getLogger(__name__)


class ComboAwareParlayBuilder:
    """
    Builds parlays iteratively with combo-awareness

    Philosophy: Optimize for consistent wins (compound gains)
    not pure EV maximization
    """

    def __init__(
        self,
        min_confidence: float = 60.0,
        max_legs: int = 10
    ):
        """
        Args:
        - min_confidence: Minimum confidence to consider (default 60%)
        - max_legs: Maximum legs allowed in parlay
        """
        self.min_confidence = min_confidence
        self.max_legs = max_legs
        self.diversity_scorer = DiversityScorer()

    def suggest_next_leg(
        self,
        existing_legs: List[Dict],
        available_bets: List[Dict],
        top_n: int = 5
    ) -> List[Dict]:
        """
        Suggest next best leg(s) considering existing parlay

        Args:
        - existing_legs: Current legs in parlay
        - available_bets: All available bets today
        - top_n: Number of suggestions to return

        Returns: List of top N suggestions with scores and reasoning
        """
        # Check max legs
        if len(existing_legs) >= self.max_legs:
            logger.warning(f"Parlay already at max legs ({self.max_legs})")
            return []

        # Filter qualified bets
        qualified = self._filter_qualified_bets(available_bets, existing_legs)

        if not qualified:
            logger.info("No qualified bets available")
            return []

        # Score each candidate
        suggestions = []
        for bet in qualified:
            scored_bet = self._score_candidate(bet, existing_legs)
            suggestions.append(scored_bet)

        # Sort by final score (descending)
        suggestions.sort(key=lambda x: x["final_score"], reverse=True)

        return suggestions[:top_n]

    def _filter_qualified_bets(
        self,
        available_bets: List[Dict],
        existing_legs: List[Dict]
    ) -> List[Dict]:
        """
        Filter bets that qualify for consideration

        Removes:
        - Bets below confidence threshold
        - Bets already in parlay
        - Bets from same game as existing legs
        """
        existing_game_ids = {leg["game_id"] for leg in existing_legs}

        qualified = []
        for bet in available_bets:
            # Must meet confidence minimum
            if bet.get("confidence", 0) < self.min_confidence:
                continue

            # Can't be same game as existing leg
            if bet["game_id"] in existing_game_ids:
                continue

            qualified.append(bet)

        return qualified

    def _score_candidate(
        self,
        candidate_bet: Dict,
        existing_legs: List[Dict]
    ) -> Dict:
        """
        Score a candidate bet for next leg

        Returns: candidate_bet with added scoring fields
        """
        # Calculate market confidence (base score)
        base_score = self._calculate_market_confidence(candidate_bet)

        # Calculate diversity multiplier
        diversity_multiplier = self.diversity_scorer.calculate_diversity_multiplier(
            candidate_bet,
            existing_legs
        )

        # Final score (risk-adjusted)
        final_score = base_score * diversity_multiplier

        # Generate reasoning
        reasoning = self._generate_reasoning(
            candidate_bet,
            existing_legs,
            base_score,
            diversity_multiplier
        )

        return {
            **candidate_bet,
            "base_score": base_score,
            "diversity_multiplier": diversity_multiplier,
            "final_score": final_score,
            "reasoning": reasoning
        }

    def _calculate_market_confidence(self, bet: Dict) -> float:
        """
        Calculate market confidence score (0-10)

        Uses Tier 3 market intelligence as primary signal
        Falls back to EV if no market data
        """
        # Check if we have market scores (Tier 3)
        home_market_score = bet.get("home_market_score", 0)
        away_market_score = bet.get("away_market_score", 0)

        # Determine which side is recommended
        pick = bet.get("recommended_pick", "")
        home_team = bet.get("home_team", "")

        # Use appropriate market score
        if home_team in pick:
            market_score = home_market_score
        else:
            market_score = away_market_score

        # If we have Tier 3 data, use it
        if market_score != 0:
            # Tier 3 scores range from -3 to +3
            # Normalize to 0-10 scale
            # +3 = 10, 0 = 5, -3 = 0
            confidence_score = ((market_score + 3) / 6) * 10
            return max(0, min(10, confidence_score))

        # Fallback: Use EV scaled to 0-10
        ev = bet.get("ev", 0)
        # EV typically 0-0.15, scale to 0-10
        # 10% EV = score of 6.7
        confidence_score = 5 + (ev * 50)  # 0% EV = 5, 10% EV = 10
        return max(0, min(10, confidence_score))

    def _generate_reasoning(
        self,
        bet: Dict,
        existing_legs: List[Dict],
        base_score: float,
        diversity_multiplier: float
    ) -> str:
        """
        Generate human-readable reasoning for suggestion
        """
        parts = []

        # Market confidence
        if base_score >= 7:
            parts.append("Strong market confidence")
        elif base_score >= 5:
            parts.append("Moderate confidence")
        else:
            parts.append("Lower confidence")

        # Sharp signal
        sharp_signal = bet.get("sharp_signal")
        if sharp_signal:
            parts.append(f"Sharp money on {sharp_signal}")

        # Diversity
        diversity_reason = self.diversity_scorer.generate_diversity_reasoning(
            bet, existing_legs, diversity_multiplier
        )
        parts.append(diversity_reason)

        # EV mention
        ev = bet.get("ev", 0)
        parts.append(f"EV: {ev:.1%}")

        return " | ".join(parts)

    def calculate_parlay_combined_odds(self, legs: List[Dict]) -> float:
        """
        Calculate combined American odds for parlay

        Note: This is approximate - actual sportsbook odds may vary
        """
        if not legs:
            return 0

        # Convert each leg's American odds to decimal
        decimal_odds = []
        for leg in legs:
            american = leg.get("american_odds", -110)  # Default to -110
            decimal = self._american_to_decimal(american)
            decimal_odds.append(decimal)

        # Multiply all decimal odds
        combined_decimal = 1.0
        for odds in decimal_odds:
            combined_decimal *= odds

        # Convert back to American
        return self._decimal_to_american(combined_decimal)

    def _american_to_decimal(self, american: int) -> float:
        """Convert American odds to decimal"""
        if american > 0:
            return (american / 100) + 1
        else:
            return (100 / abs(american)) + 1

    def _decimal_to_american(self, decimal: float) -> int:
        """Convert decimal odds to American"""
        if decimal >= 2.0:
            return int((decimal - 1) * 100)
        else:
            return int(-100 / (decimal - 1))


class ParlayBuilder:
    """
    Builds incremental parlays starting with a 3-leg base
    """

    def build_incremental_parlay(
        self,
        all_legs: List[Dict],
        max_legs: int = 5
    ) -> Dict:
        """
        Build incremental parlay structure: base 3-leg + sequential additions

        Args:
            all_legs: All available legs (sorted by preference)
            max_legs: Maximum parlay size to build (default 5)

        Returns:
            Dict with base_3_leg, add_4th_leg, add_5th_leg, etc.
        """
        # Input validation
        if not all_legs:
            raise ValueError("all_legs cannot be empty")
        if len(all_legs) < 3:
            raise ValueError("Need at least 3 legs to build parlay")
        if max_legs < 3:
            raise ValueError("max_legs must be at least 3")

        # Validate required fields in each leg
        required_fields = ["game_id", "odds", "confidence"]
        for i, leg in enumerate(all_legs):
            missing = [field for field in required_fields if field not in leg]
            if missing:
                raise ValueError(
                    f"Leg {i} missing required fields: {missing}"
                )

        diversity = DiversityScorer()
        result = {}

        # Build base 3-leg parlay (use top 3 by confidence/EV)
        base_3 = all_legs[:3]
        result["base_3_leg"] = self._format_parlay(base_3)

        # Track used legs
        used_legs = base_3.copy()
        remaining = [leg for leg in all_legs if leg not in used_legs]

        # Incrementally add legs up to max_legs
        for leg_count in range(4, max_legs + 1):
            if not remaining:
                break

            # Find best addition (highest EV * diversity score)
            best_leg = None
            best_score = -999

            for candidate in remaining:
                test_combo = used_legs + [candidate]

                # Check diversity (prevent same game, etc.)
                div_score = diversity.score_combination(test_combo)
                if div_score < 0.5:  # Too correlated, skip
                    continue

                # Score by combined EV * diversity
                combined_ev = self._calculate_parlay_ev(test_combo)
                score = combined_ev * div_score

                if score > best_score:
                    best_score = score
                    best_leg = candidate

            if not best_leg:
                break  # No viable addition found

            # Add to result
            used_legs.append(best_leg)
            result[f"add_{leg_count}th_leg"] = {
                "recommended_leg": best_leg,
                f"new_{leg_count}_leg_parlay": self._format_parlay(used_legs)
            }

            # Remove from remaining
            remaining = [leg for leg in remaining if leg != best_leg]

        return result

    def _format_parlay(self, legs: List[Dict]) -> Dict:
        """Format parlay with combined odds, probability, EV"""
        combined_odds = self._calculate_parlay_odds(legs)
        combined_prob = self._calculate_parlay_probability(legs)
        combined_ev = self._calculate_parlay_ev(legs)

        # Make a copy to avoid mutation issues
        legs_copy = legs.copy()

        return {
            "legs": legs_copy,
            "all_legs": legs_copy,  # For compatibility
            "combined_odds": combined_odds,
            "combined_probability": combined_prob,
            "combined_ev": combined_ev
        }

    def _calculate_parlay_odds(self, legs: List[Dict]) -> str:
        """Calculate American odds for parlay"""
        # Convert all to decimal, multiply, convert back
        decimal_product = 1.0
        for leg in legs:
            american_odds = leg["odds"]
            if american_odds < 0:
                decimal = 1 + (100 / abs(american_odds))
            else:
                decimal = 1 + (american_odds / 100)
            decimal_product *= decimal

        # Convert back to American
        if decimal_product >= 2.0:
            american = int((decimal_product - 1) * 100)
            return f"+{american}"
        else:
            american = int(-100 / (decimal_product - 1))
            return str(american)

    def _calculate_parlay_probability(self, legs: List[Dict]) -> float:
        """Calculate combined win probability"""
        prob = 1.0
        for leg in legs:
            prob *= leg.get("confidence", 50) / 100
        return prob

    def _calculate_parlay_ev(self, legs: List[Dict]) -> float:
        """
        Calculate combined expected value using true parlay formula

        EV = (win_probability * payout) - 1
        where win_probability = product of all leg probabilities
        and payout = combined decimal odds
        """
        if not legs:
            return 0.0

        # Calculate combined win probability
        win_prob = 1.0
        for leg in legs:
            confidence = leg.get("confidence", 50)
            win_prob *= confidence / 100

        # Calculate combined payout (decimal odds)
        decimal_product = 1.0
        for leg in legs:
            american_odds = leg["odds"]
            if american_odds < 0:
                decimal = 1 + (100 / abs(american_odds))
            else:
                decimal = 1 + (american_odds / 100)
            decimal_product *= decimal

        # True parlay EV formula
        ev = (win_prob * decimal_product) - 1
        return ev
