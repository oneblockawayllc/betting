from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from src.database import get_db
from src.models import Game, Prediction
from src.recommendations import RecommendationEngine

router = APIRouter()


@router.get("/recommendations/today")
async def get_todays_recommendations(
    leg_count: int = 2,
    db: Session = Depends(get_db)
):
    """
    Get today's betting recommendations

    Query params:
    - leg_count: Number of parlay legs (default 2)
    """
    today = datetime.now().date()

    # Get today's games with predictions
    games = db.query(Game).filter(
        Game.game_date >= today,
        Game.game_date < datetime(today.year, today.month, today.day, 23, 59)
    ).all()

    if not games:
        return {
            "best_straight_bet": None,
            "parlays": [],
            "message": "No games scheduled for today"
        }

    # Get predictions for today's games
    predictions = []
    for game in games:
        game_predictions = db.query(Prediction).filter(
            Prediction.game_id == game.id
        ).all()

        for pred in game_predictions:
            predictions.append({
                "game_id": pred.game_id,
                "bet_type": pred.bet_type,
                "recommended_pick": pred.recommended_pick,
                "ev": pred.expected_value,
                "confidence": pred.confidence,
                "probability": pred.final_probability,
                "best_available_line": game.home_moneyline,  # Simplified - stored in game
                "sharp_signal": None  # TODO: Store in prediction model
            })

    # Generate recommendations
    engine = RecommendationEngine()

    best_straight = engine.get_best_straight_bet(predictions)
    parlay = engine.build_parlay(predictions, leg_count=leg_count)

    return {
        "best_straight_bet": best_straight,
        "parlays": [parlay] if parlay else [],
        "games_analyzed": len(games),
        "predictions_generated": len(predictions)
    }


@router.get("/games/today")
async def get_todays_games(db: Session = Depends(get_db)):
    """Get all games scheduled for today"""
    today = datetime.now().date()

    games = db.query(Game).filter(
        Game.game_date >= today,
        Game.game_date < datetime(today.year, today.month, today.day, 23, 59)
    ).all()

    return [
        {
            "game_id": game.game_id,
            "game_date": game.game_date,
            "matchup": f"{game.away_team} @ {game.home_team}",
            "home_team": game.home_team,
            "away_team": game.away_team
        }
        for game in games
    ]


@router.get("/predictions/{game_id}")
async def get_game_predictions(
    game_id: str,
    db: Session = Depends(get_db)
):
    """Get predictions for a specific game"""
    game = db.query(Game).filter(Game.game_id == game_id).first()

    if not game:
        raise HTTPException(status_code=404, detail="Game not found")

    predictions = db.query(Prediction).filter(
        Prediction.game_id == game.id
    ).all()

    return {
        "game": {
            "game_id": game.game_id,
            "matchup": f"{game.away_team} @ {game.home_team}",
            "game_date": game.game_date
        },
        "predictions": [
            {
                "bet_type": pred.bet_type,
                "pick": pred.recommended_pick,
                "confidence": pred.confidence,
                "ev": pred.expected_value,
                "probability": pred.final_probability
            }
            for pred in predictions
        ]
    }


@router.get("/recommendations/best-today")
async def get_best_today(db: Session = Depends(get_db)):
    """
    Get best betting recommendations for today

    Returns:
        - top_straight_bets: Top 3 bets ranked by confidence (positive EV only)
        - parlay_builder: Incremental parlay structure (3-leg base + additions)
    """
    from src.parlay_builder import ParlayBuilder

    today = datetime.now().date()

    # Get today's games with predictions
    games = db.query(Game).filter(
        Game.game_date >= today,
        Game.game_date < datetime(today.year, today.month, today.day, 23, 59)
    ).all()

    if not games:
        return {
            "date": str(today),
            "games_analyzed": 0,
            "top_straight_bets": [],
            "parlay_builder": {}
        }

    # Gather all predictions
    all_predictions = []
    for game in games:
        preds = db.query(Prediction).filter(Prediction.game_id == game.id).all()

        for pred in preds:
            # Determine which team is in the pick
            pick_team = None
            for team in [game.home_team, game.away_team]:
                if team in pred.recommended_pick:
                    pick_team = team
                    break

            # Assign correct odds
            if pick_team == game.home_team:
                odds = game.home_moneyline
            elif pick_team == game.away_team:
                odds = game.away_moneyline
            else:
                # Fallback for unclear picks
                odds = game.home_moneyline

            all_predictions.append({
                "pick": pred.recommended_pick,
                "game": f"{game.away_team} @ {game.home_team}",
                "game_id": game.game_id,
                "confidence": pred.confidence,
                "ev": pred.expected_value,
                "probability": pred.final_probability,
                "odds": odds,
                "bet_type": pred.bet_type
            })

    # Rank top 3 straight bets
    engine = RecommendationEngine()
    top_straight = engine.get_top_n_straight_bets(all_predictions, n=3)

    # Format for response
    formatted_straight = []
    for rank, bet in enumerate(top_straight, 1):
        formatted_straight.append({
            "rank": rank,
            "pick": bet["pick"],
            "game": bet["game"],
            "confidence": bet["confidence"],
            "ev": round(bet["ev"] * 100, 2),  # Convert to percentage
            "odds": bet["odds"]
        })

    # Build incremental parlays if enough bets
    parlay_builder = {}
    if len(all_predictions) >= 3:
        builder = ParlayBuilder()

        # Filter to positive EV
        viable_legs = [p for p in all_predictions if p["ev"] > 0]

        if len(viable_legs) >= 3:
            parlay_builder = builder.build_incremental_parlay(
                viable_legs,
                max_legs=min(5, len(viable_legs))
            )

    return {
        "date": str(today),
        "games_analyzed": len(games),
        "top_straight_bets": formatted_straight,
        "parlay_builder": parlay_builder
    }
