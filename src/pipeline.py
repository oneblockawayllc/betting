from datetime import datetime
from typing import Dict, List, Optional
import logging

from src.data.nba_schedule import NBAScheduleFetcher
from src.data.injury_reports import InjuryReportFetcher
from src.data.vegas_lines import VegasLinesFetcher
from src.data.player_stats import PlayerStatsFetcher
from src.data.lineup_tracker import LineupTracker
from src.scoring.tier1_fatigue import Tier1FatigueScorer
from src.scoring.tier2_injuries import Tier2InjuryScorer, PlayerImpact, Position
from src.scoring.tier3_market import Tier3MarketScorer
from src.ensemble import EnsembleCombiner
from src.recommendations import RecommendationEngine, BetType
from src.database import SessionLocal
from src.models import Game, Prediction, FactorScore, LineMovement

logger = logging.getLogger(__name__)


class DailyPredictionPipeline:
    """
    Orchestrates daily prediction generation

    Steps:
    1. Fetch today's games
    2. For each game:
       a. Fetch Tier 1 data (schedule, travel)
       b. Fetch Tier 2 data (injuries)
       c. Fetch Vegas baseline
       d. Score factors
       e. Combine ensemble
       f. Generate recommendations
    3. Save to database
    """

    def __init__(self):
        self.schedule_fetcher = NBAScheduleFetcher()
        self.injury_fetcher = InjuryReportFetcher()
        self.vegas_fetcher = VegasLinesFetcher()
        self.player_stats_fetcher = PlayerStatsFetcher()
        self.lineup_tracker = LineupTracker()
        self.tier1_scorer = Tier1FatigueScorer()
        self.tier2_scorer = Tier2InjuryScorer()
        self.tier3_scorer = Tier3MarketScorer()
        self.ensemble = EnsembleCombiner()
        self.recommender = RecommendationEngine()

    async def run(self, target_date: Optional[datetime] = None) -> Dict:
        """
        Run daily prediction pipeline

        Returns dict with:
        - games_processed: int
        - predictions_generated: int
        - best_bets: List[Dict]
        """
        db = SessionLocal()

        try:
            # Fetch today's games
            games = await self.schedule_fetcher.fetch_todays_games(target_date)
            logger.info(f"Found {len(games)} games to process")

            predictions_generated = 0

            for game_data in games:
                try:
                    # Process game
                    prediction = await self.process_game(game_data, db)

                    if prediction:
                        predictions_generated += 1

                except Exception as e:
                    logger.error(f"Error processing game {game_data['game_id']}: {e}")
                    continue

            db.commit()

            return {
                "games_processed": len(games),
                "predictions_generated": predictions_generated
            }

        finally:
            db.close()

    async def process_game(
        self,
        game_data: Dict,
        db = None
    ) -> Optional[Dict]:
        """
        Process a single game and generate predictions

        Args:
        - game_data: Dict with game_id, home_team, away_team, game_date
        - db: Database session (optional)

        Returns: Prediction dict or None
        """
        if db is None:
            db = SessionLocal()
            close_db = True
        else:
            close_db = False

        try:
            game_id = game_data["game_id"]
            home_team = game_data["home_team"]
            away_team = game_data["away_team"]
            game_date = game_data["game_date"]

            logger.info(f"Processing {away_team} @ {home_team}")

            # 1. Calculate Tier 1 factors
            home_tier1 = await self.calculate_tier1_factors(
                home_team, away_team, True, game_date
            )
            away_tier1 = await self.calculate_tier1_factors(
                away_team, home_team, False, game_date
            )

            # 2. Calculate Tier 2 factors
            home_tier2 = await self.calculate_tier2_factors(home_team, game_date)
            away_tier2 = await self.calculate_tier2_factors(away_team, game_date)

            # 3. Fetch Vegas lines
            vegas_lines = await self.vegas_fetcher.fetch_game_lines(game_id)

            if not vegas_lines or not vegas_lines.get("home_moneyline"):
                logger.warning(f"No Vegas lines for {game_id}, skipping")
                return None

            # NEW: Calculate Tier 3 market signals
            market_signals = await self.calculate_tier3_market(game_id, vegas_lines, db)

            # 4. Combine with ensemble
            home_baseline_prob = self.vegas_fetcher.american_to_probability(
                vegas_lines["home_moneyline"]
            )

            # ADD TIER 3 TO FACTOR TOTALS
            home_factor_total = home_tier1["total"] + home_tier2["total"] + market_signals["home_market_score"]
            away_factor_total = away_tier1["total"] + away_tier2["total"] + market_signals["away_market_score"]

            adjustments = self.ensemble.convert_factors_to_adjustment(
                home_factor_total, away_factor_total
            )

            home_final_prob = self.ensemble.combine(
                home_baseline_prob,
                adjustments["home_adjustment"]
            )

            # 5. Calculate EV
            home_ev = self.ensemble.calculate_expected_value(
                home_final_prob,
                vegas_lines["home_moneyline"]
            )

            # 6. Save to database
            game_record = self.save_game(db, game_data, vegas_lines)
            self.save_factor_scores(db, game_record.id, home_team, home_tier1, home_tier2)
            self.save_factor_scores(db, game_record.id, away_team, away_tier1, away_tier2)

            prediction_record = self.save_prediction(
                db,
                game_record.id,
                home_team,
                home_final_prob,
                home_ev,
                home_baseline_prob,
                adjustments["home_adjustment"]
            )

            logger.info(
                f"Generated prediction: {home_team} ML "
                f"(prob: {home_final_prob:.2%}, EV: {home_ev:.2%})"
            )

            return {
                "game_id": game_id,
                "recommended_pick": f"{home_team} ML",
                "bet_type": BetType.MONEYLINE.value,
                "probability": home_final_prob,
                "ev": home_ev,
                "confidence": home_final_prob * 100,
                "best_available_line": market_signals["best_line"],
                "sharp_signal": market_signals["sharp_signal"]
            }

        finally:
            if close_db:
                db.close()

    async def calculate_tier1_factors(
        self,
        team: str,
        opponent: str,
        is_home: bool,
        game_date: datetime
    ) -> Dict:
        """Calculate all Tier 1 factors for a team"""

        # Get team's last game for rest days
        last_game_date = await self.schedule_fetcher.get_team_last_game(
            team, game_date
        )

        if last_game_date:
            rest_days = (game_date - last_game_date).days
            last_game_home = True  # TODO: Track this properly
        else:
            rest_days = 3  # Default to well-rested
            last_game_home = None

        # Calculate scores
        scores = self.tier1_scorer.calculate_total_tier1_score(
            team=team,
            opponent=opponent,
            is_home=is_home,
            rest_days=rest_days,
            last_game_home=last_game_home,
            travel_from_team=team if not is_home else None
        )

        return scores

    async def calculate_tier2_factors(self, team: str, game_date: datetime) -> Dict:
        """Calculate all Tier 2 factors for a team"""

        # Fetch injury report
        injuries_raw = await self.injury_fetcher.fetch_team_injuries(team)

        # Convert to scoring format with REAL player data
        injuries_processed = []
        for inj in injuries_raw:
            # Fetch actual player stats
            player_info = await self.player_stats_fetcher.get_player_info(
                team, inj.get("player_name", "Unknown")
            )

            if player_info:
                injuries_processed.append({
                    "status": inj["status"],
                    "player_impact": player_info["player_impact"],
                    "position": player_info["position"],
                    "injury_type": inj.get("injury_type", "general")
                })
            else:
                # Fallback if player not found
                logger.warning(f"Player not found: {inj.get('player_name')}, using defaults")
                injuries_processed.append({
                    "status": inj["status"],
                    "player_impact": PlayerImpact.ROTATION,
                    "position": Position.SMALL_FORWARD,
                    "injury_type": inj.get("injury_type", "general")
                })

        # Fetch REAL lineup continuity
        lineup_continuity = await self.lineup_tracker.calculate_lineup_continuity(
            team, game_date
        )

        # Calculate scores
        scores = self.tier2_scorer.calculate_total_tier2_score(
            team_injuries=injuries_processed,
            lineup_continuity=lineup_continuity  # NOW USING REAL DATA
        )

        return scores

    async def calculate_tier3_market(
        self,
        game_id: str,
        current_vegas_lines: Dict,
        db
    ) -> Dict:
        """
        Calculate Tier 3 market intelligence factors

        Returns:
        {
            "home_market_score": float,
            "away_market_score": float,
            "best_line": Dict,
            "sharp_signal": str
        }
        """
        # Fetch historical line movements from database
        movements = db.query(LineMovement).filter(
            LineMovement.game_id == game_id
        ).order_by(LineMovement.timestamp).all()

        # If no historical data, create opening snapshot
        if not movements or len(movements) == 0:
            # Store current as "opening" line
            opening_snapshot = LineMovement(
                game_id=game_id,
                timestamp=datetime.utcnow(),
                snapshot_type="open",
                sportsbook="consensus",
                home_moneyline=current_vegas_lines.get("home_moneyline"),
                away_moneyline=current_vegas_lines.get("away_moneyline"),
                spread=current_vegas_lines.get("spread"),
                total=current_vegas_lines.get("total")
            )
            db.add(opening_snapshot)
            db.flush()

            # Not enough data for movement analysis yet
            return {
                "home_market_score": 0.0,
                "away_market_score": 0.0,
                "best_line": current_vegas_lines,
                "sharp_signal": None
            }

        # Convert SQLAlchemy models to dicts for scorer
        movements_list = [
            {
                "timestamp": m.timestamp,
                "home_moneyline": m.home_moneyline,
                "away_moneyline": m.away_moneyline
            }
            for m in movements
        ]

        # Fetch best line across all sportsbooks
        best_line_info = await self.vegas_fetcher.fetch_best_line(
            game_id, "home ML"  # Simplified for MVP
        )

        best_line = best_line_info if best_line_info else current_vegas_lines

        # Score market signals
        market_scores = self.tier3_scorer.score_market_signals(
            movements_list,
            current_vegas_lines.get("home_moneyline")
        )

        return {
            "home_market_score": market_scores["home_market_score"],
            "away_market_score": market_scores["away_market_score"],
            "best_line": best_line,
            "sharp_signal": market_scores["sharp_signal"]
        }

    def save_game(self, db, game_data: Dict, vegas_lines: Dict) -> Game:
        """Save or update game record"""
        game = db.query(Game).filter(
            Game.game_id == game_data["game_id"]
        ).first()

        if not game:
            game = Game(
                game_id=game_data["game_id"],
                game_date=game_data["game_date"],
                home_team=game_data["home_team"],
                away_team=game_data["away_team"]
            )
            db.add(game)

        # Update Vegas lines
        game.home_moneyline = vegas_lines.get("home_moneyline")
        game.away_moneyline = vegas_lines.get("away_moneyline")
        game.spread = vegas_lines.get("spread")
        game.total = vegas_lines.get("total")

        db.flush()
        return game

    def save_factor_scores(
        self,
        db,
        game_id: int,
        team: str,
        tier1: Dict,
        tier2: Dict
    ):
        """Save factor scores for a team"""
        import json

        factor_score = FactorScore(
            game_id=game_id,
            team=team,
            back_to_back_score=tier1.get("back_to_back", 0),
            travel_score=tier1.get("travel", 0),
            rest_score=tier1.get("rest", 0),
            altitude_score=tier1.get("altitude", 0),
            home_court_score=tier1.get("home_court", 0),
            tier1_total=tier1.get("total", 0),
            injury_score=tier2.get("injury_impact", 0),
            lineup_continuity_score=tier2.get("lineup_continuity", 0),
            tier2_total=tier2.get("total", 0),
            total_score=tier1.get("total", 0) + tier2.get("total", 0),
            factor_details=json.dumps({**tier1, **tier2})
        )

        db.add(factor_score)

    def save_prediction(
        self,
        db,
        game_id: int,
        pick: str,
        final_prob: float,
        ev: float,
        baseline_prob: float,
        adjustment: float
    ) -> Prediction:
        """Save prediction record"""
        prediction = Prediction(
            game_id=game_id,
            bet_type=BetType.MONEYLINE.value,
            recommended_pick=f"{pick} ML",
            confidence=final_prob * 100,
            expected_value=ev,
            baseline_probability=baseline_prob,
            external_factors_adjustment=adjustment,
            final_probability=final_prob
        )

        db.add(prediction)
        db.flush()
        return prediction

    async def close(self):
        """Close all API clients"""
        await self.schedule_fetcher.close()
        await self.injury_fetcher.close()
        await self.vegas_fetcher.close()
        await self.player_stats_fetcher.close()
        await self.lineup_tracker.close()
