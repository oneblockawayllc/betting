import httpx
from typing import Dict, Optional, List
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

    async def fetch_all_sportsbooks(self, game_id: str) -> List[Dict]:
        """
        Fetch odds from ALL available sportsbooks for line shopping

        Returns list of dicts:
        [
            {
                "sportsbook": "fanduel",
                "home_moneyline": -150,
                "away_moneyline": +130,
                ...
            },
            ...
        ]
        """
        if not self.api_key:
            logger.warning("No Odds API key, returning mock multi-book data")
            return self._get_mock_multibook_lines()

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

            # Find matching game
            for game in data:
                if self._match_game(game, game_id):
                    # Parse all sportsbooks
                    all_books = []

                    for bookmaker in game.get("bookmakers", []):
                        book_name = bookmaker.get("key")
                        markets = bookmaker.get("markets", [])

                        # Extract moneyline
                        h2h_market = next((m for m in markets if m["key"] == "h2h"), None)
                        home_ml = None
                        away_ml = None
                        if h2h_market:
                            outcomes = h2h_market.get("outcomes", [])
                            for outcome in outcomes:
                                if outcome.get("name") == game.get("home_team"):
                                    home_ml = outcome.get("price")
                                else:
                                    away_ml = outcome.get("price")

                        # Extract spread
                        spread_market = next((m for m in markets if m["key"] == "spreads"), None)
                        spread = None
                        if spread_market:
                            outcomes = spread_market.get("outcomes", [])
                            home_outcome = next((o for o in outcomes if o.get("name") == game.get("home_team")), None)
                            if home_outcome:
                                spread = home_outcome.get("point")

                        # Extract total
                        totals_market = next((m for m in markets if m["key"] == "totals"), None)
                        total = None
                        if totals_market:
                            outcomes = totals_market.get("outcomes", [])
                            if outcomes:
                                total = outcomes[0].get("point")

                        all_books.append({
                            "sportsbook": book_name,
                            "home_moneyline": home_ml,
                            "away_moneyline": away_ml,
                            "spread": spread,
                            "total": total
                        })

                    return all_books

            logger.warning(f"No odds found for game {game_id}")
            return self._get_mock_multibook_lines()

        except Exception as e:
            logger.error(f"Error fetching multi-book odds: {e}")
            return self._get_mock_multibook_lines()

    def _get_mock_multibook_lines(self) -> List[Dict]:
        """Mock data for testing without API key"""
        return [
            {
                "sportsbook": "fanduel",
                "home_moneyline": -145,
                "away_moneyline": 125,
                "spread": -3.0,
                "total": 220.5
            },
            {
                "sportsbook": "draftkings",
                "home_moneyline": -150,
                "away_moneyline": 130,
                "spread": -3.5,
                "total": 221.0
            },
            {
                "sportsbook": "betmgm",
                "home_moneyline": -140,
                "away_moneyline": 120,
                "spread": -3.0,
                "total": 220.0
            }
        ]

    async def fetch_best_line(
        self,
        game_id: str,
        pick: str  # e.g. "BOS ML", "LAL +3.5", "UNDER 220"
    ) -> Dict:
        """
        Find best available line for a specific pick across all sportsbooks

        Returns:
        {
            "sportsbook": "fanduel",
            "odds": -140,
            "ev_boost": 0.015  # 1.5% EV improvement vs worst line
        }
        """
        all_books = await self.fetch_all_sportsbooks(game_id)

        if not all_books:
            return None

        # Determine bet type from pick string
        if "ML" in pick:
            # Moneyline bet
            team = pick.split(" ")[0]
            # For now, assume home team (would need game data to determine)
            odds_key = "home_moneyline"
        elif "+" in pick or "-" in pick:
            # Spread bet
            odds_key = "home_moneyline"  # Simplified for MVP
        else:
            # Total bet
            odds_key = "total"

        # Find best odds (highest for positive, closest to 0 for negative)
        valid_books = [b for b in all_books if b.get(odds_key) is not None]
        if not valid_books:
            return None

        best_book = max(valid_books, key=lambda b: b[odds_key])
        worst_book = min(valid_books, key=lambda b: b[odds_key])

        best_odds = best_book[odds_key]
        worst_odds = worst_book[odds_key]

        # Calculate EV boost from line shopping
        best_prob = self.american_to_probability(best_odds)
        worst_prob = self.american_to_probability(worst_odds)
        ev_boost = abs(best_prob - worst_prob)

        return {
            "sportsbook": best_book["sportsbook"],
            "odds": best_odds,
            "ev_boost": ev_boost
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
