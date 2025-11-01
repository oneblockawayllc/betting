from src.scoring.tier2_injuries import Tier2InjuryScorer, PlayerImpact, Position
from src.data.injury_reports import InjuryStatus


def test_superstar_center_out():
    """Test worst case: Superstar C OUT"""
    scorer = Tier2InjuryScorer()

    score = scorer.calculate_injury_impact(
        status=InjuryStatus.OUT,
        player_impact=PlayerImpact.SUPERSTAR,
        position=Position.CENTER
    )

    # -5.0 × 1.5 × 1.2 = -9.0
    assert score == -9.0


def test_bench_player_questionable():
    """Test minimal impact: Bench SG questionable"""
    scorer = Tier2InjuryScorer()

    score = scorer.calculate_injury_impact(
        status=InjuryStatus.QUESTIONABLE,
        player_impact=PlayerImpact.BENCH,
        position=Position.SHOOTING_GUARD
    )

    # -2.0 × 0.3 × 0.9 = -0.54
    assert abs(score - (-0.54)) < 0.01


def test_multiple_injuries_compound():
    """Test multiple injuries compound penalty"""
    scorer = Tier2InjuryScorer()

    injuries = [
        {
            "status": InjuryStatus.OUT,
            "player_impact": PlayerImpact.ALL_STAR,
            "position": Position.POINT_GUARD,
            "injury_type": "Hamstring"
        },
        {
            "status": InjuryStatus.OUT,
            "player_impact": PlayerImpact.STARTER,
            "position": Position.CENTER,
            "injury_type": "Ankle"
        }
    ]

    result = scorer.calculate_total_tier2_score(
        team_injuries=injuries,
        lineup_continuity={"starters_unchanged": 3, "games_with_lineup": 2}
    )

    # Should have multiple starters penalty + lineup disruption
    assert result["total"] < -5.0
