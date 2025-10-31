import pytest
from datetime import datetime
from src.data.nba_schedule import NBAScheduleFetcher


@pytest.mark.asyncio
async def test_fetch_todays_games():
    """Test fetching today's NBA games"""
    fetcher = NBAScheduleFetcher()
    games = await fetcher.fetch_todays_games()

    assert isinstance(games, list)
    if games:  # If there are games today
        game = games[0]
        assert "game_id" in game
        assert "home_team" in game
        assert "away_team" in game
        assert "game_date" in game


@pytest.mark.asyncio
async def test_get_team_last_game():
    """Test getting team's last game date"""
    fetcher = NBAScheduleFetcher()
    last_game = await fetcher.get_team_last_game("BOS", datetime(2025, 10, 31))

    assert last_game is None or isinstance(last_game, datetime)
