"""
Diversity Scorer for Parlay Building

Calculates correlation penalties and diversity rewards
for iterative parlay leg selection.
"""

from typing import Dict, List
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class DiversityScorer:
    """
    Scores diversity/correlation for parlay building

    Used to avoid correlated picks and promote time/team spread
    """

    def __init__(
        self,
        same_team_penalty: float = 0.3,
        time_cluster_penalty: float = 0.2,
        conference_penalty: float = 0.1,
        min_multiplier: float = 0.5
    ):
        """
        Args:
        - same_team_penalty: Penalty for same team appearing (0-1)
        - time_cluster_penalty: Penalty for games in same time window (0-1)
        - conference_penalty: Penalty for same conference (0-1)
        - min_multiplier: Floor for diversity multiplier (prevents total kill)
        """
        self.same_team_penalty = same_team_penalty
        self.time_cluster_penalty = time_cluster_penalty
        self.conference_penalty = conference_penalty
        self.min_multiplier = min_multiplier

    def calculate_diversity_multiplier(
        self,
        candidate_bet: Dict,
        existing_legs: List[Dict]
    ) -> float:
        """
        Calculate diversity multiplier for a candidate bet
        given existing parlay legs

        Returns: float (0.5 to 1.0)
        - 1.0 = perfect diversity (no correlations)
        - 0.5 = heavy correlation (floor)
        """
        if not existing_legs:
            return 1.0  # First leg always has full diversity

        penalties = []

        for leg in existing_legs:
            # Check team overlap
            if self._has_team_overlap(candidate_bet, leg):
                penalties.append(self.same_team_penalty)
                logger.debug(
                    f"Team overlap penalty: {candidate_bet['game_id']} overlaps with {leg['game_id']}"
                )

            # Check time clustering
            if self._is_time_clustered(candidate_bet, leg):
                penalties.append(self.time_cluster_penalty)
                logger.debug(
                    f"Time cluster penalty: {candidate_bet['game_id']} clusters with {leg['game_id']}"
                )

            # Check conference overlap (if data available)
            if self._is_same_conference(candidate_bet, leg):
                penalties.append(self.conference_penalty)

        # Apply penalties multiplicatively
        multiplier = 1.0
        for penalty in penalties:
            multiplier *= (1 - penalty)

        # Floor at minimum
        return max(multiplier, self.min_multiplier)

    def _has_team_overlap(self, bet1: Dict, bet2: Dict) -> bool:
        """Check if two bets share any teams"""
        # Skip check if team data not available
        if "home_team" not in bet1 or "away_team" not in bet1:
            return False
        if "home_team" not in bet2 or "away_team" not in bet2:
            return False

        bet1_teams = {bet1["home_team"], bet1["away_team"]}
        bet2_teams = {bet2["home_team"], bet2["away_team"]}

        return len(bet1_teams & bet2_teams) > 0

    def _is_time_clustered(
        self,
        bet1: Dict,
        bet2: Dict,
        window_hours: float = 1.0
    ) -> bool:
        """
        Check if two games start within time window

        Args:
        - window_hours: Time window to consider clustered (default 1 hour)
        """
        # If game_time not available, skip check
        if "game_time" not in bet1 or "game_time" not in bet2:
            return False

        time1 = bet1["game_time"]
        time2 = bet2["game_time"]

        # Handle both datetime and string formats
        if isinstance(time1, str):
            time1 = datetime.fromisoformat(time1)
        if isinstance(time2, str):
            time2 = datetime.fromisoformat(time2)

        time_diff = abs((time1 - time2).total_seconds() / 3600)

        return time_diff < window_hours

    def _is_same_conference(self, bet1: Dict, bet2: Dict) -> bool:
        """Check if both games are in same conference"""
        # Only apply if conference data exists
        if "conference" not in bet1 or "conference" not in bet2:
            return False

        return bet1["conference"] == bet2["conference"]

    def score_combination(self, legs: List[Dict]) -> float:
        """
        Score a complete combination of legs for diversity

        Returns: float (0.0 to 1.0)
        - 1.0 = perfect diversity (no duplicate games)
        - 0.0 = same game appears multiple times
        """
        if not legs:
            return 1.0

        # Check for duplicate game_ids (most critical)
        game_ids = [leg.get("game_id") for leg in legs]
        unique_game_ids = set(game_ids)

        # If duplicates exist, return 0
        if len(unique_game_ids) < len(game_ids):
            return 0.0

        # Calculate overall diversity score using existing methods
        total_penalty = 0.0
        comparison_count = 0

        # Compare each pair of legs
        for i in range(len(legs)):
            for j in range(i + 1, len(legs)):
                comparison_count += 1

                # Check team overlap
                if self._has_team_overlap(legs[i], legs[j]):
                    total_penalty += self.same_team_penalty

                # Check time clustering
                if self._is_time_clustered(legs[i], legs[j]):
                    total_penalty += self.time_cluster_penalty

                # Check conference overlap
                if self._is_same_conference(legs[i], legs[j]):
                    total_penalty += self.conference_penalty

        # Calculate average penalty per comparison
        if comparison_count > 0:
            avg_penalty = total_penalty / comparison_count
            # Convert penalty to score (higher penalty = lower score)
            score = max(0.0, 1.0 - avg_penalty)
        else:
            score = 1.0

        return score

    def generate_diversity_reasoning(
        self,
        candidate_bet: Dict,
        existing_legs: List[Dict],
        multiplier: float
    ) -> str:
        """
        Generate human-readable explanation of diversity score

        Returns: str explaining why diversity is high/low
        """
        if not existing_legs:
            return "First leg - perfect diversity"

        if multiplier >= 0.9:
            return "Excellent diversity - different teams, time window, conference"
        elif multiplier >= 0.75:
            return "Good diversity - minimal correlation"
        elif multiplier >= 0.6:
            return "Moderate correlation - some team or time overlap"
        else:
            return "High correlation - same teams or clustered times"
