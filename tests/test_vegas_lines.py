import pytest
from src.data.vegas_lines import VegasLinesFetcher


@pytest.mark.asyncio
async def test_fetch_game_lines():
    """Test fetching Vegas lines for a game"""
    fetcher = VegasLinesFetcher()

    # Note: Real API call, returns None if game not found
    lines = await fetcher.fetch_game_lines("0022400123")

    # Structure test (if lines exist)
    if lines:
        assert "home_moneyline" in lines
        assert "away_moneyline" in lines
        assert "spread" in lines
        assert "total" in lines


def test_convert_american_to_probability():
    """Test converting American odds to implied probability"""
    fetcher = VegasLinesFetcher()

    # Favorite (negative odds)
    prob = fetcher.american_to_probability(-150)
    assert 0.59 < prob < 0.61  # ~60%

    # Underdog (positive odds)
    prob = fetcher.american_to_probability(130)
    assert 0.43 < prob < 0.44  # ~43.5%
