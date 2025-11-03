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
