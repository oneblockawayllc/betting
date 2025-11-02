from enum import Enum
from typing import Dict, Optional
import aiohttp
import logging

logger = logging.getLogger(__name__)


class PlayerImpact(Enum):
    """Player impact levels for injury scoring"""
    SUPERSTAR = 1.5
    STAR = 1.2
    STARTER = 1.0
    ROTATION = 0.6
    BENCH = 0.3


class Position(Enum):
    """NBA positions with scarcity multipliers"""
    POINT_GUARD = 1.2
    SHOOTING_GUARD = 1.0
    SMALL_FORWARD = 1.0
    POWER_FORWARD = 1.1
    CENTER = 1.2


class PlayerStatsFetcher:
    """
    Fetches player statistics from NBA Stats API

    Used to determine actual player impact and position
    instead of defaulting to STARTER/SF placeholders.
    """

    BASE_URL = "https://stats.nba.com/stats"

    def __init__(self):
        self.session = None
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
            "Accept": "application/json",
            "Referer": "https://stats.nba.com/"
        }

    async def _ensure_session(self):
        """Ensure aiohttp session exists"""
        if self.session is None:
            self.session = aiohttp.ClientSession(headers=self.headers)

    async def get_player_info(
        self,
        team: str,
        player_name: str
    ) -> Optional[Dict]:
        """
        Get player usage, minutes, position, and impact level

        Returns:
        {
            "player_impact": PlayerImpact,
            "position": Position,
            "minutes_per_game": float,
            "usage_rate": float,
            "is_starter": bool
        }
        """
        await self._ensure_session()

        try:
            # For MVP: Return mock data based on known players
            # TODO: Integrate with actual NBA Stats API

            mock_data = {
                "LeBron James": {
                    "player_impact": PlayerImpact.SUPERSTAR,
                    "position": Position.SMALL_FORWARD,
                    "minutes_per_game": 35.5,
                    "usage_rate": 31.0,
                    "is_starter": True
                },
                "Anthony Davis": {
                    "player_impact": PlayerImpact.STAR,
                    "position": Position.POWER_FORWARD,
                    "minutes_per_game": 34.0,
                    "usage_rate": 28.5,
                    "is_starter": True
                }
            }

            if player_name in mock_data:
                return mock_data[player_name]

            # Default for unknown players
            return {
                "player_impact": PlayerImpact.ROTATION,
                "position": Position.SMALL_FORWARD,
                "minutes_per_game": 20.0,
                "usage_rate": 18.0,
                "is_starter": False
            }

        except Exception as e:
            logger.error(f"Error fetching player info for {player_name}: {e}")
            return None

    def classify_player_impact(
        self,
        usage_rate: float,
        mpg: float,
        is_starter: bool
    ) -> PlayerImpact:
        """
        Classify player impact based on stats

        Thresholds:
        - SUPERSTAR: usage > 28%, mpg > 32
        - STAR: usage > 24%, mpg > 28
        - STARTER: is_starter and mpg > 24
        - ROTATION: mpg > 15
        - BENCH: everyone else
        """
        if usage_rate > 28 and mpg > 32:
            return PlayerImpact.SUPERSTAR
        elif usage_rate > 24 and mpg > 28:
            return PlayerImpact.STAR
        elif is_starter and mpg > 24:
            return PlayerImpact.STARTER
        elif mpg > 15:
            return PlayerImpact.ROTATION
        else:
            return PlayerImpact.BENCH

    async def close(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()
