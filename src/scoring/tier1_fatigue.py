from typing import Dict, Optional
from src.data.team_locations import calculate_travel_distance, TeamLocations


class Tier1FatigueScorer:
    """
    Scores Tier 1 factors: Physical Fatigue & Schedule
    Range: -5 to +2
    """

    def __init__(self):
        self.team_locations = TeamLocations()

    def calculate_back_to_back_score(
        self,
        last_game_home: bool,
        current_game_home: bool
    ) -> float:
        """
        Score back-to-back games based on home/away sequence

        Returns:
        - Away→Home: -1.5 (best B2B)
        - Home→Home: -2.0 (fatigue only)
        - Away→Away: -2.5 (fatigue + road)
        - Home→Away: -2.5 (poor sequence)
        """
        if not last_game_home and current_game_home:
            return -1.5  # Away→Home
        elif last_game_home and current_game_home:
            return -2.0  # Home→Home
        else:
            return -2.5  # Away→Away or Home→Away

    def calculate_travel_score(
        self,
        from_team: str,
        to_team: str,
        distance_miles: Optional[float] = None
    ) -> float:
        """
        Score travel impact based on distance and direction
        Eastward travel = worse (jet lag/circadian disruption)

        Returns: -3.0 to -0.5
        """
        if distance_miles is None:
            distance_miles = calculate_travel_distance(from_team, to_team)

        direction = self.team_locations.get_travel_direction(from_team, to_team)

        # Apply design doc scoring rules
        if distance_miles < 500:
            return -0.5
        elif distance_miles < 1500:
            return -1.5 if direction == "EAST" else -0.5
        elif distance_miles < 2500:
            return -2.5 if direction == "EAST" else -1.0
        else:  # >2500 miles
            return -3.0 if direction == "EAST" else -1.5

    def calculate_rest_score(self, rest_days: int) -> float:
        """
        Score rest days impact

        Returns:
        - 0 days (B2B): -2.0
        - 1 day: -1.0
        - 2 days: +1.5 (optimal)
        - 3+ days: +2.0 (peak)
        """
        if rest_days == 0:
            return -2.0
        elif rest_days == 1:
            return -1.0
        elif rest_days == 2:
            return 1.5
        else:  # 3+
            return 2.0

    def calculate_altitude_score(
        self,
        team: str,
        opponent: str,
        is_home: bool
    ) -> float:
        """
        Score altitude advantage/disadvantage

        Returns:
        - Visitor @Denver: -3.0
        - Visitor @Utah: -2.0
        - Denver/Utah on road: +0.5 (altitude trained)
        - Other: 0.0
        """
        team_loc = self.team_locations.get_location(team)
        opp_loc = self.team_locations.get_location(opponent)

        if not team_loc or not opp_loc:
            return 0.0

        if not is_home:
            # Visiting high altitude
            if opponent == "DEN":
                return -3.0
            elif opponent == "UTA":
                return -2.0
        else:
            # High altitude team on road gets bonus
            if team in ["DEN", "UTA"] and not is_home:
                return 0.5

        return 0.0

    def calculate_home_court_score(self, is_home: bool) -> float:
        """
        Baseline home court advantage

        Returns:
        - Home: +1.5
        - Away: -1.5
        """
        return 1.5 if is_home else -1.5

    def calculate_total_tier1_score(
        self,
        team: str,
        opponent: str,
        is_home: bool,
        rest_days: int,
        last_game_home: Optional[bool] = None,
        travel_from_team: Optional[str] = None
    ) -> Dict[str, float]:
        """
        Calculate all Tier 1 factors for a team

        Returns dict with individual scores and total
        """
        scores = {
            "back_to_back": 0.0,
            "travel": 0.0,
            "rest": 0.0,
            "altitude": 0.0,
            "home_court": 0.0,
            "total": 0.0
        }

        # Back-to-back (only if rest_days == 0)
        if rest_days == 0 and last_game_home is not None:
            scores["back_to_back"] = self.calculate_back_to_back_score(
                last_game_home, is_home
            )

        # Travel (if coming from another city)
        if travel_from_team:
            game_location = team if is_home else opponent
            scores["travel"] = self.calculate_travel_score(
                travel_from_team, game_location
            )

        # Rest days
        scores["rest"] = self.calculate_rest_score(rest_days)

        # Altitude
        scores["altitude"] = self.calculate_altitude_score(team, opponent, is_home)

        # Home court
        scores["home_court"] = self.calculate_home_court_score(is_home)

        # Total (cap at -5 to +2 per design doc)
        total = sum(scores.values())
        scores["total"] = max(-5.0, min(2.0, total))

        return scores
