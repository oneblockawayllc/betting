import httpx
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class NBAScheduleFetcher:
    """Fetches NBA schedule data from NBA Stats API (free)"""

    BASE_URL = "https://stats.nba.com/stats"
    HEADERS = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json",
        "Referer": "https://www.nba.com/"
    }

    def __init__(self):
        self.client = httpx.AsyncClient(headers=self.HEADERS, timeout=30.0)

    async def fetch_todays_games(self, date: Optional[datetime] = None) -> List[Dict]:
        """
        Fetch games for a specific date (defaults to today)

        Returns list of dicts with:
        - game_id: str
        - game_date: datetime
        - home_team: str (3-letter code)
        - away_team: str (3-letter code)
        """
        target_date = date or datetime.now()
        date_str = target_date.strftime("%Y-%m-%d")

        try:
            # NBA Stats API endpoint for scoreboard
            url = f"{self.BASE_URL}/scoreboardV2"
            params = {
                "GameDate": date_str,
                "LeagueID": "00",
                "DayOffset": "0"
            }

            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

            games = []
            if "resultSets" in data:
                game_header = next(
                    (rs for rs in data["resultSets"] if rs["name"] == "GameHeader"),
                    None
                )

                if game_header and game_header["rowSet"]:
                    for row in game_header["rowSet"]:
                        # Parse NBA API response format
                        games.append({
                            "game_id": row[2],  # GAME_ID
                            "game_date": datetime.strptime(row[0], "%Y-%m-%dT%H:%M:%S"),
                            "home_team": row[6],  # HOME_TEAM_ABBREVIATION
                            "away_team": row[7],  # VISITOR_TEAM_ABBREVIATION
                        })

            logger.info(f"Fetched {len(games)} games for {date_str}")
            return games

        except Exception as e:
            logger.error(f"Error fetching schedule: {e}")
            return []

    async def get_team_last_game(
        self,
        team: str,
        before_date: datetime
    ) -> Optional[datetime]:
        """
        Get the date of a team's last game before a specific date
        Used for calculating back-to-backs and rest days
        """
        # Check previous 7 days
        for days_back in range(1, 8):
            check_date = before_date - timedelta(days=days_back)
            games = await self.fetch_todays_games(check_date)

            for game in games:
                if game["home_team"] == team or game["away_team"] == team:
                    return game["game_date"]

        return None

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
