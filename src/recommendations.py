from enum import Enum
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class BetType(Enum):
    """Types of bets supported"""
    MONEYLINE = "moneyline"
    SPREAD = "spread"
    PLAYER_PROP = "player_prop"


class RecommendationEngine:
    """
    Generates betting recommendations from predictions
    """

    def __init__(self, min_ev: float = 0.03, min_confidence: float = 60.0):
        """
        Args:
        - min_ev: Minimum expected value to recommend (default 3%)
        - min_confidence: Minimum confidence score (default 60%)
        """
        self.min_ev = min_ev
        self.min_confidence = min_confidence

    def get_best_straight_bet(
        self,
        predictions: List[Dict]
    ) -> Optional[Dict]:
        """
        Find single best bet by EV

        Args:
        - predictions: List of prediction dicts with ev, confidence

        Returns: Best bet dict or None
        """
        # Filter by minimums
        qualified = [
            p for p in predictions
            if p["ev"] >= self.min_ev and p["confidence"] >= self.min_confidence
        ]

        if not qualified:
            return None

        # Sort by EV descending
        qualified.sort(key=lambda x: x["ev"], reverse=True)

        return qualified[0]

    def get_top_n_straight_bets(
        self,
        predictions: List[Dict],
        n: int = 3
    ) -> List[Dict]:
        """
        Get top N straight bets ranked by confidence with positive EV

        Args:
            predictions: List of prediction dicts with confidence, ev, pick
            n: Number of top bets to return (default 3)

        Returns:
            List of top N predictions sorted by confidence DESC
        """
        # Filter to positive EV only
        positive_ev_bets = [
            pred for pred in predictions
            if pred.get("ev", 0) > 0
        ]

        # Sort by confidence descending
        sorted_bets = sorted(
            positive_ev_bets,
            key=lambda p: p.get("confidence", 0),
            reverse=True
        )

        # Return top N
        return sorted_bets[:n]

    def build_parlay(
        self,
        available_bets: List[Dict],
        leg_count: int = 2
    ) -> List[Dict]:
        """
        Build parlay with specified number of legs
        Filters out correlated bets (same game)

        Args:
        - available_bets: List of qualified bets
        - leg_count: Number of legs in parlay (2-4 recommended)

        Returns: List of bets for parlay
        """
        # Filter qualified bets
        qualified = [
            bet for bet in available_bets
            if bet["ev"] >= self.min_ev and bet.get("confidence", 100) >= self.min_confidence
        ]

        # Sort by EV
        qualified.sort(key=lambda x: x["ev"], reverse=True)

        # Build parlay avoiding same-game bets
        parlay = []
        used_games = set()

        for bet in qualified:
            if len(parlay) >= leg_count:
                break

            game_id = bet["game_id"]

            # Skip if same game already in parlay
            if game_id in used_games:
                continue

            parlay.append(bet)
            used_games.add(game_id)

        return parlay

    def calculate_parlay_ev(self, parlay: List[Dict]) -> float:
        """
        Calculate combined EV for parlay
        Note: This is simplified, assumes independence
        """
        if not parlay:
            return 0.0

        # Multiply probabilities
        combined_prob = 1.0
        for bet in parlay:
            combined_prob *= bet.get("probability", 0.5)

        # Calculate parlay odds (simplified)
        # TODO: Get actual parlay odds from sportsbook

        return combined_prob  # Placeholder

    def format_recommendation(
        self,
        bet: Dict,
        kelly_bet_size: Optional[float] = None
    ) -> Dict:
        """
        Format bet recommendation for display

        Returns dict with:
        - pick: str
        - reasoning: str (factor explanations)
        - ev: float
        - confidence: float
        - suggested_bet_size: float (if kelly provided)
        """
        reasoning_parts = []

        # Extract factor details
        if "factor_details" in bet:
            import json
            details = json.loads(bet["factor_details"])

            # Tier 1 factors
            if details.get("tier1_total", 0) != 0:
                reasoning_parts.append(
                    f"Fatigue/Schedule: {details['tier1_total']:+.1f}"
                )

            # Tier 2 factors
            if details.get("tier2_total", 0) != 0:
                reasoning_parts.append(
                    f"Injuries: {details['tier2_total']:+.1f}"
                )

        return {
            "pick": bet["recommended_pick"],
            "bet_type": bet["bet_type"],
            "reasoning": " | ".join(reasoning_parts) if reasoning_parts else "Baseline model",
            "ev": bet["ev"],
            "confidence": bet["confidence"],
            "suggested_bet_size": kelly_bet_size
        }
