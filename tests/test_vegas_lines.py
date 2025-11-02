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


@pytest.mark.asyncio
async def test_fetch_best_line():
    """Test finding best line across multiple sportsbooks"""
    fetcher = VegasLinesFetcher()

    best_line = await fetcher.fetch_best_line(
        game_id="0022400123",
        pick="BOS ML"
    )

    assert best_line is not None
    assert "sportsbook" in best_line
    assert "odds" in best_line
    assert "ev_boost" in best_line  # Expected EV improvement from shopping

    await fetcher.close()


@pytest.mark.asyncio
async def test_fetch_all_sportsbooks():
    """Test fetching odds from multiple books"""
    fetcher = VegasLinesFetcher()

    all_odds = await fetcher.fetch_all_sportsbooks(game_id="0022400123")

    assert len(all_odds) >= 3  # Should have at least 3 sportsbooks
    assert all("sportsbook" in book for book in all_odds)
    assert all("home_moneyline" in book for book in all_odds)

    await fetcher.close()
