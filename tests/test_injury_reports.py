import pytest
from src.data.injury_reports import InjuryReportFetcher, InjuryStatus


def test_parse_injury_status():
    """Test parsing injury status strings"""
    fetcher = InjuryReportFetcher()

    assert fetcher.parse_status("OUT") == InjuryStatus.OUT
    assert fetcher.parse_status("Doubtful") == InjuryStatus.DOUBTFUL
    assert fetcher.parse_status("questionable") == InjuryStatus.QUESTIONABLE


@pytest.mark.asyncio
async def test_fetch_injury_report():
    """Test fetching injury report for a team"""
    fetcher = InjuryReportFetcher()

    # Note: This is a real API call, may return empty if no injuries
    injuries = await fetcher.fetch_team_injuries("BOS")

    assert isinstance(injuries, list)

    if injuries:
        injury = injuries[0]
        assert "player_name" in injury
        assert "status" in injury
        assert "injury_type" in injury
