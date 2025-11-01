from enum import Enum
from typing import Dict, List
from src.data.injury_reports import InjuryStatus


class PlayerImpact(Enum):
    """Player importance multipliers"""
    SUPERSTAR = 1.5  # MVP candidate
    ALL_STAR = 1.2
    STARTER = 1.0
    ROTATION = 0.7
    BENCH = 0.3


class Position(Enum):
    """Position scarcity multipliers"""
    CENTER = 1.2
    POINT_GUARD = 1.2
    POWER_FORWARD = 1.0
    SMALL_FORWARD = 1.0
    SHOOTING_GUARD = 0.9


class Tier2InjuryScorer:
    """
    Scores Tier 2 factors: Injuries & Availability
    Range: -9 to 0
    """

    # Base scores by injury status
    STATUS_BASE_SCORES = {
        InjuryStatus.OUT: -5.0,
        InjuryStatus.DOUBTFUL: -3.5,
        InjuryStatus.QUESTIONABLE: -2.0,
        InjuryStatus.PROBABLE: -1.0,
        InjuryStatus.AVAILABLE: 0.0
    }

    # Injury type severity modifiers
    INJURY_TYPE_MODIFIERS = {
        "ACL": 2.0,
        "ACHILLES": 2.5,
        "HAMSTRING": 1.5,
        "ANKLE": 0.8,
        "CONCUSSION": 1.5
    }

    def calculate_injury_impact(
        self,
        status: InjuryStatus,
        player_impact: PlayerImpact,
        position: Position
    ) -> float:
        """
        Calculate injury impact with multipliers

        Formula: base_score × player_impact × position
        """
        base = self.STATUS_BASE_SCORES[status]
        impact_mult = player_impact.value
        position_mult = position.value

        return base * impact_mult * position_mult

    def calculate_injury_type_modifier(self, injury_type: str) -> float:
        """
        Add severity modifier for injury type

        Returns additional negative score to add to base
        """
        injury_upper = injury_type.upper()

        for key, modifier in self.INJURY_TYPE_MODIFIERS.items():
            if key in injury_upper:
                return modifier

        return 0.0  # Unknown injury type

    def calculate_return_rust_modifier(self, games_since_return: int) -> float:
        """
        Rust penalty for players recently returned from injury

        Returns:
        - 1st game: -2.5
        - 2nd-3rd: -1.5
        - 4th-7th: -0.8
        - 8+: 0.0
        """
        if games_since_return == 0:
            return 0.0  # Not returned yet
        elif games_since_return == 1:
            return -2.5
        elif games_since_return <= 3:
            return -1.5
        elif games_since_return <= 7:
            return -0.8
        else:
            return 0.0

    def calculate_minutes_restriction_modifier(
        self,
        restricted_minutes: int
    ) -> float:
        """
        Penalty for minutes restrictions

        Returns:
        - <20 min: -2.5
        - 20-25: -1.5
        - 25-30: -0.8
        - 30+: 0.0
        """
        if restricted_minutes < 20:
            return -2.5
        elif restricted_minutes < 25:
            return -1.5
        elif restricted_minutes < 30:
            return -0.8
        else:
            return 0.0

    def calculate_lineup_continuity(
        self,
        starters_unchanged_count: int,
        games_with_lineup: int
    ) -> float:
        """
        Score lineup continuity impact

        Returns:
        - Starting 5 unchanged 10+ games: +1.5
        - 1 starter changed: -1.0
        - 2+ starters changed: -2.5
        """
        if starters_unchanged_count == 5 and games_with_lineup >= 10:
            return 1.5
        elif starters_unchanged_count == 4:
            return -1.0
        elif starters_unchanged_count <= 3:
            return -2.5
        else:
            return 0.0

    def calculate_multiple_injuries_modifier(
        self,
        starters_out: int,
        rotation_out: int
    ) -> float:
        """
        Compound penalty for multiple injuries

        Returns:
        - 2 starters out: -2.0
        - 3+ rotation out: -3.5
        """
        modifier = 0.0

        if starters_out >= 2:
            modifier -= 2.0

        if rotation_out >= 3:
            modifier -= 3.5

        return modifier

    def calculate_total_tier2_score(
        self,
        team_injuries: List[Dict],
        lineup_continuity: Dict
    ) -> Dict[str, float]:
        """
        Calculate all Tier 2 factors for a team

        Args:
        - team_injuries: List of injury dicts with status, player_impact, position
        - lineup_continuity: Dict with starters_unchanged, games_with_lineup

        Returns dict with individual scores and total
        """
        scores = {
            "injury_impact": 0.0,
            "lineup_continuity": 0.0,
            "total": 0.0
        }

        # Sum all injury impacts
        for injury in team_injuries:
            impact = self.calculate_injury_impact(
                status=injury["status"],
                player_impact=injury["player_impact"],
                position=injury["position"]
            )
            scores["injury_impact"] += impact

            # Add injury type modifier if present
            if "injury_type" in injury:
                scores["injury_impact"] += self.calculate_injury_type_modifier(
                    injury["injury_type"]
                )

            # Add rust modifier if present
            if "games_since_return" in injury:
                scores["injury_impact"] += self.calculate_return_rust_modifier(
                    injury["games_since_return"]
                )

        # Lineup continuity
        scores["lineup_continuity"] = self.calculate_lineup_continuity(
            lineup_continuity.get("starters_unchanged", 5),
            lineup_continuity.get("games_with_lineup", 0)
        )

        # Multiple injuries modifier
        starters_out = sum(
            1 for inj in team_injuries
            if inj["status"] == InjuryStatus.OUT
            and inj["player_impact"] in [PlayerImpact.SUPERSTAR, PlayerImpact.ALL_STAR, PlayerImpact.STARTER]
        )
        rotation_out = sum(
            1 for inj in team_injuries
            if inj["status"] == InjuryStatus.OUT
        )

        multiple_modifier = self.calculate_multiple_injuries_modifier(
            starters_out, rotation_out
        )
        scores["injury_impact"] += multiple_modifier

        # Total (cap at -9 to 0 per design doc)
        total = scores["injury_impact"] + scores["lineup_continuity"]
        scores["total"] = max(-9.0, min(0.0, total))

        return scores
