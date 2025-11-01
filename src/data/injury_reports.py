import httpx
from enum import Enum
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class InjuryStatus(Enum):
    """NBA injury report status levels"""
    OUT = "OUT"
    DOUBTFUL = "DOUBTFUL"  # 25% chance
    QUESTIONABLE = "QUESTIONABLE"  # 50% chance
    PROBABLE = "PROBABLE"  # 75% chance
    AVAILABLE = "AVAILABLE"


class InjuryReportFetcher:
    """
    Fetches injury reports from NBA Official Injury Report (free)
    Fallback to ESPN injury page
    """

    NBA_INJURY_URL = "https://cdn.nba.com/static/json/staticData/injuries.json"
    ESPN_INJURY_URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams/{team}/injuries"

    HEADERS = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "application/json"
    }

    def __init__(self, rotowire_api_key: Optional[str] = None):
        self.client = httpx.AsyncClient(headers=self.HEADERS, timeout=30.0)
        self.rotowire_key = rotowire_api_key

    def parse_status(self, status_str: str) -> InjuryStatus:
        """Parse injury status string to enum"""
        status_upper = status_str.upper().strip()

        if "OUT" in status_upper:
            return InjuryStatus.OUT
        elif "DOUBT" in status_upper:
            return InjuryStatus.DOUBTFUL
        elif "QUEST" in status_upper or "GTD" in status_upper:
            return InjuryStatus.QUESTIONABLE
        elif "PROB" in status_upper:
            return InjuryStatus.PROBABLE
        else:
            return InjuryStatus.AVAILABLE

    async def fetch_team_injuries(self, team: str) -> List[Dict]:
        """
        Fetch injury report for a specific team

        Returns list of dicts:
        - player_name: str
        - status: InjuryStatus
        - injury_type: str (e.g. "Hamstring", "ACL")
        - return_date: Optional[str]
        """
        injuries = []

        try:
            # Try NBA Official source first
            response = await self.client.get(self.NBA_INJURY_URL)
            response.raise_for_status()
            data = response.json()

            # Parse NBA injury report format
            team_injuries = data.get("injuries", {}).get(team, [])

            for injury in team_injuries:
                injuries.append({
                    "player_name": injury.get("playerName", "Unknown"),
                    "status": self.parse_status(injury.get("status", "AVAILABLE")),
                    "injury_type": injury.get("injuryType", "Unknown"),
                    "return_date": injury.get("returnDate")
                })

        except Exception as e:
            logger.warning(f"NBA API failed, trying ESPN: {e}")

            try:
                # Fallback to ESPN
                # Note: ESPN uses full team names, need mapping
                espn_id = self._get_espn_team_id(team)
                url = self.ESPN_INJURY_URL.format(team=espn_id)

                response = await self.client.get(url)
                response.raise_for_status()
                data = response.json()

                for injury in data.get("injuries", []):
                    injuries.append({
                        "player_name": injury.get("athlete", {}).get("displayName", "Unknown"),
                        "status": self.parse_status(injury.get("status", "AVAILABLE")),
                        "injury_type": injury.get("details", {}).get("type", "Unknown"),
                        "return_date": None
                    })

            except Exception as e2:
                logger.error(f"All injury sources failed: {e2}")

        return injuries

    def _get_espn_team_id(self, team_abbr: str) -> str:
        """Map 3-letter code to ESPN team identifier"""
        # ESPN uses team names in URLs
        mapping = {
            "ATL": "hawks", "BOS": "celtics", "BKN": "nets",
            "CHA": "hornets", "CHI": "bulls", "CLE": "cavaliers",
            "DAL": "mavericks", "DEN": "nuggets", "DET": "pistons",
            "GSW": "warriors", "HOU": "rockets", "IND": "pacers",
            "LAC": "clippers", "LAL": "lakers", "MEM": "grizzlies",
            "MIA": "heat", "MIL": "bucks", "MIN": "timberwolves",
            "NOP": "pelicans", "NYK": "knicks", "OKC": "thunder",
            "ORL": "magic", "PHI": "76ers", "PHX": "suns",
            "POR": "blazers", "SAC": "kings", "SAS": "spurs",
            "TOR": "raptors", "UTA": "jazz", "WAS": "wizards"
        }
        return mapping.get(team_abbr, team_abbr.lower())

    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
