import httpx
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class VegasLinesFetcher:
    """
    Fetches Vegas closing lines from free odds API
    Uses The Odds API (free tier: 500 requests/month)
    """

    ODDS_API_URL = "https://api.the-odds-api.com/v4/sports/basketball_nba/odds"

    def __init__(self, api_key: Optional[str] = None):
        """
        Args:
        - api_key: The Odds API key (free tier available)
        """
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=30.0)

    async def fetch_game_lines(self, game_id: str) -> Optional[Dict]:
        """
        Fetch Vegas lines for a specific game

        Returns dict with:
        - home_moneyline: int (American odds)
        - away_moneyline: int
        - spread: float (positive = home favored)
        - spread_odds: int
        - total: float (over/under)
        """
        if not self.api_key:
            logger.warning("No Odds API key configured, using mock data")
            return self._get_mock_lines()

        try:
            params = {
                "apiKey": self.api_key,
                "regions": "us",
                "markets": "h2h,spreads,totals",
                "oddsFormat": "american"
            }

            response = await self.client.get(self.ODDS_API_URL, params=params)
            response.raise_for_status()
            data = response.json()

            # Find game matching game_id
            # Note: May need to match by teams + date instead
            for game in data:
                # Parse game data
                if self._match_game(game, game_id):
                    return self._parse_odds(game)

            logger.warning(f"No odds found for game {game_id}")
            return None

        except Exception as e:
            logger.error(f"Error fetching Vegas lines: {e}")
            return None

    def _match_game(self, odds_game: Dict, game_id: str) -> bool:
        """Match odds API game to NBA game ID"""
        # TODO: Implement team name matching
        # For now, return first game (mock behavior)
        return True

    def _parse_odds(self, game: Dict) -> Dict:
        """Parse The Odds API response to our format"""
        lines = {
            "home_moneyline": None,
            "away_moneyline": None,
            "spread": None,
            "spread_odds": None,
            "total": None
        }

        # Parse bookmaker odds (use consensus or first available)
        if "bookmakers" in game and game["bookmakers"]:
            bookmaker = game["bookmakers"][0]  # Use first bookmaker

            for market in bookmaker.get("markets", []):
                if market["key"] == "h2h":
                    # Moneyline
                    for outcome in market["outcomes"]:
                        if outcome["name"] == game["home_team"]:
                            lines["home_moneyline"] = outcome["price"]
                        else:
                            lines["away_moneyline"] = outcome["price"]

                elif market["key"] == "spreads":
                    # Spread
                    for outcome in market["outcomes"]:
                        if outcome["name"] == game["home_team"]:
                            lines["spread"] = outcome["point"]
                            lines["spread_odds"] = outcome["price"]

                elif market["key"] == "totals":
                    # Over/Under
                    lines["total"] = market["outcomes"][0]["point"]

        return lines

    def _get_mock_lines(self) -> Dict:
        """Return mock lines for testing without API key"""
        return {
            "home_moneyline": -150,
            "away_moneyline": 130,
            "spread": -3.5,
            "spread_odds": -110,
            "total": 215.5
        }

    def american_to_probability(self, american_odds: int) -> float:
        """
        Convert American odds to implied probability

        Formula:
        - Favorite (negative): |odds| / (|odds| + 100)
        - Underdog (positive): 100 / (odds + 100)
        """
        if american_odds < 0:
            return abs(american_odds) / (abs(american_odds) + 100)
        else:
            return 100 / (american_odds + 100)

    def probability_to_american(self, probability: float) -> int:
        """
        Convert probability to American odds

        Formula:
        - Favorite (prob > 50%): -(prob / (1 - prob)) * 100
        - Underdog (prob < 50%): ((1 - prob) / prob) * 100
        """
        if probability > 0.5:
            return int(-(probability / (1 - probability)) * 100)
        else:
            return int(((1 - probability) / probability) * 100)

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
