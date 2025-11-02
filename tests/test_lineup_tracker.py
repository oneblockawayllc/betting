import pytest
from datetime import datetime
from src.data.lineup_tracker import LineupTracker


@pytest.mark.asyncio
async def test_fetch_team_lineup():
    """Test fetching current starting lineup"""
    tracker = LineupTracker()

    lineup = await tracker.get_starting_lineup("LAL")

    assert lineup is not None
    assert len(lineup) == 5  # 5 starters
    assert all("player_name" in p for p in lineup)

    await tracker.close()


@pytest.mark.asyncio
async def test_calculate_lineup_continuity():
    """Test lineup continuity calculation"""
    tracker = LineupTracker()

    continuity = await tracker.calculate_lineup_continuity(
        team="BOS",
        current_date=datetime(2025, 11, 1)
    )

    assert "starters_unchanged" in continuity
    assert "games_with_lineup" in continuity
    assert continuity["starters_unchanged"] >= 0
    assert continuity["starters_unchanged"] <= 5

    await tracker.close()
