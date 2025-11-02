import pytest
from src.data.player_stats import PlayerStatsFetcher, PlayerImpact, Position


@pytest.mark.asyncio
async def test_fetch_player_info():
    """Test fetching player usage and impact"""
    fetcher = PlayerStatsFetcher()

    # LeBron James should be SUPERSTAR/SMALL_FORWARD
    player_info = await fetcher.get_player_info("Lakers", "LeBron James")

    assert player_info is not None
    assert player_info["player_impact"] in [PlayerImpact.SUPERSTAR, PlayerImpact.STAR]
    assert player_info["position"] == Position.SMALL_FORWARD
    assert player_info["minutes_per_game"] > 30

    await fetcher.close()


@pytest.mark.asyncio
async def test_classify_player_impact():
    """Test player impact classification logic"""
    fetcher = PlayerStatsFetcher()

    # High usage rate = SUPERSTAR/STAR
    impact = fetcher.classify_player_impact(usage_rate=30, mpg=35, is_starter=True)
    assert impact in [PlayerImpact.SUPERSTAR, PlayerImpact.STAR]

    # Low usage, bench player = BENCH
    impact = fetcher.classify_player_impact(usage_rate=12, mpg=15, is_starter=False)
    assert impact == PlayerImpact.BENCH
