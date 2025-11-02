from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class Tier3MarketScorer:
    """
    Scores market intelligence signals for betting edge

    Tier 3 factors:
    - Line movement direction and velocity
    - Reverse line movement (sharp money indicator)
    - Best line availability across sportsbooks

    Score range: -3.0 to +3.0 points
    """

    def detect_reverse_movement(
        self,
        opening_line: int,
        current_line: int,
        public_percentage: Optional[float] = None
    ) -> Dict:
        """
        Detect reverse line movement (line moves opposite to expected)

        Without public % data, we use simple heuristics:
        - Heavy favorite (> -200) moving toward dog = sharp on dog
        - Dog moving toward favorite = sharp on favorite
        - Movement > 10 points = significant

        Returns:
        {
            "is_reverse": bool,
            "sharp_side": "home" | "away",
            "significance": float (0-1)
        }
        """
        movement = current_line - opening_line

        # No movement, no signal
        if abs(movement) < 3:
            return {
                "is_reverse": False,
                "sharp_side": None,
                "significance": 0.0
            }

        # Heavy favorite moving toward dog (line getting worse for favorite)
        # This suggests sharp money on the dog
        if opening_line < -200 and movement > 0:
            return {
                "is_reverse": True,
                "sharp_side": "away",
                "significance": min(abs(movement) / 20, 1.0)
            }

        # Heavy dog moving toward favorite
        # This suggests sharp money on the dog
        if opening_line > 200 and movement < 0:
            return {
                "is_reverse": True,
                "sharp_side": "home",
                "significance": min(abs(movement) / 20, 1.0)
            }

        # Moderate line movement (>= 10 points)
        if abs(movement) >= 10:
            sharp_side = "away" if movement > 0 else "home"
            return {
                "is_reverse": True,
                "sharp_side": sharp_side,
                "significance": min(abs(movement) / 30, 1.0)
            }

        return {
            "is_reverse": False,
            "sharp_side": None,
            "significance": 0.0
        }

    def calculate_movement_velocity(
        self,
        opening_line: int,
        current_line: int,
        hours_elapsed: float
    ) -> float:
        """
        Calculate line movement speed in points per hour

        Fast movement (> 2 pts/hr) indicates strong opinion
        """
        if hours_elapsed == 0:
            return 0.0

        movement = abs(current_line - opening_line)
        return movement / hours_elapsed

    def score_market_signals(
        self,
        movements: List[Dict],
        best_line: int
    ) -> Dict:
        """
        Score all market intelligence signals

        Args:
        - movements: List of line snapshots ordered by time
        - best_line: Best available line from line shopping

        Returns:
        {
            "home_market_score": float (-3 to +3),
            "away_market_score": float (-3 to +3),
            "sharp_signal": str ("home" | "away" | None),
            "movement_velocity": float,
            "best_line_ev_boost": float
        }
        """
        if not movements or len(movements) < 2:
            return {
                "home_market_score": 0.0,
                "away_market_score": 0.0,
                "sharp_signal": None,
                "movement_velocity": 0.0,
                "best_line_ev_boost": 0.0
            }

        # Get opening and current lines
        opening = movements[0]["home_moneyline"]
        current = movements[-1]["home_moneyline"]

        # Validate data before processing
        if opening is None or current is None:
            logger.warning("Missing moneyline data in movements")
            return {
                "home_market_score": 0.0,
                "away_market_score": 0.0,
                "sharp_signal": None,
                "movement_velocity": 0.0,
                "best_line_ev_boost": 0.0
            }

        # Calculate time elapsed
        time_diff = movements[-1]["timestamp"] - movements[0]["timestamp"]
        hours_elapsed = time_diff.total_seconds() / 3600

        # Detect reverse movement
        reverse = self.detect_reverse_movement(opening, current)

        # Calculate velocity
        velocity = self.calculate_movement_velocity(opening, current, hours_elapsed)

        # Score based on signals
        home_score = 0.0
        away_score = 0.0

        if reverse["is_reverse"]:
            # Sharp signal detected
            signal_strength = reverse["significance"] * 2.0  # 0-2 points

            if reverse["sharp_side"] == "home":
                home_score += signal_strength
            else:
                away_score += signal_strength

        # Fast movement adds confidence
        if velocity > 2.0 and reverse["sharp_side"] is not None:
            # Add up to 1 point for very fast movement
            velocity_bonus = min(velocity / 5.0, 1.0)
            if reverse["sharp_side"] == "home":
                home_score += velocity_bonus
            else:
                away_score += velocity_bonus

        return {
            "home_market_score": home_score,
            "away_market_score": away_score,
            "sharp_signal": reverse["sharp_side"],
            "movement_velocity": velocity,
            "best_line_ev_boost": 0.0  # Placeholder, calculated elsewhere
        }
