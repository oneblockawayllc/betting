"""
API routes for combo-aware parlay building and betslip management
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
import json

from src.database import get_db
from src.models import Game, Prediction, Betslip
from src.parlay_builder import ComboAwareParlayBuilder

router = APIRouter()


# Request/Response models
class ParlayLeg(BaseModel):
    game_id: str
    home_team: str
    away_team: str
    bet_type: str
    recommended_pick: str
    ev: float
    confidence: float
    american_odds: Optional[int] = -110
    game_time: Optional[str] = None
    home_market_score: Optional[float] = 0.0
    away_market_score: Optional[float] = 0.0


class SuggestNextLegRequest(BaseModel):
    existing_legs: List[ParlayLeg]
    top_n: Optional[int] = 5


class CreateBetslipRequest(BaseModel):
    slip_type: str  # "straight" or "parlay"
    legs: List[ParlayLeg]
    wager_amount: Optional[float] = None
    expected_odds: Optional[int] = None


class UpdateBetslipRequest(BaseModel):
    actual_to_win: Optional[float] = None
    status: Optional[str] = None  # "won", "lost", "push"
    notes: Optional[str] = None


@router.post("/parlays/suggest-next-leg")
async def suggest_next_leg(
    request: SuggestNextLegRequest,
    db: Session = Depends(get_db)
):
    """
    Suggest next best leg for parlay using combo-aware algorithm

    Takes existing legs and returns top N suggestions
    considering market confidence and diversity
    """
    # Get today's predictions
    today = datetime.now().date()
    games = db.query(Game).filter(
        Game.game_date >= today,
        Game.game_date < datetime(today.year, today.month, today.day, 23, 59)
    ).all()

    if not games:
        return {
            "suggestions": [],
            "message": "No games available today"
        }

    # Build available bets list
    available_bets = []
    for game in games:
        predictions = db.query(Prediction).filter(
            Prediction.game_id == game.id
        ).all()

        for pred in predictions:
            available_bets.append({
                "game_id": game.game_id,
                "home_team": game.home_team,
                "away_team": game.away_team,
                "bet_type": pred.bet_type,
                "recommended_pick": pred.recommended_pick,
                "ev": pred.expected_value,
                "confidence": pred.confidence,
                "probability": pred.final_probability,
                "american_odds": game.home_moneyline if game.home_team in pred.recommended_pick else game.away_moneyline,
                "game_time": game.game_date.isoformat(),
                "home_market_score": 0.0,  # TODO: Store in prediction model
                "away_market_score": 0.0
            })

    # Convert existing legs to dict format
    existing_legs_dict = [leg.dict() for leg in request.existing_legs]

    # Use combo-aware parlay builder
    builder = ComboAwareParlayBuilder()
    suggestions = builder.suggest_next_leg(
        existing_legs_dict,
        available_bets,
        top_n=request.top_n
    )

    return {
        "suggestions": suggestions,
        "existing_leg_count": len(existing_legs_dict)
    }


@router.post("/betslips")
async def create_betslip(
    request: CreateBetslipRequest,
    db: Session = Depends(get_db)
):
    """
    Create a new betslip (virtual betslip mirroring real sportsbook bet)

    User creates this when they're satisfied with their parlay
    """
    # Convert legs to JSON
    legs_json = json.dumps([leg.dict() for leg in request.legs])

    # Calculate expected payout if odds provided
    expected_payout = None
    if request.wager_amount and request.expected_odds:
        if request.expected_odds > 0:
            expected_payout = request.wager_amount * (request.expected_odds / 100)
        else:
            expected_payout = request.wager_amount * (100 / abs(request.expected_odds))

    # Create betslip
    betslip = Betslip(
        slip_type=request.slip_type,
        wager_amount=request.wager_amount,
        expected_odds=request.expected_odds,
        expected_payout=expected_payout,
        legs=legs_json,
        status="pending"
    )

    db.add(betslip)
    db.commit()
    db.refresh(betslip)

    return {
        "id": betslip.id,
        "slip_type": betslip.slip_type,
        "created_at": betslip.created_at,
        "status": betslip.status,
        "legs": json.loads(betslip.legs)
    }


@router.get("/betslips")
async def get_betslips(
    status: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    Get all betslips, optionally filtered by status

    Query params:
    - status: Filter by status ("pending", "won", "lost", "push")
    - limit: Max results (default 50)
    """
    query = db.query(Betslip).order_by(Betslip.created_at.desc())

    if status:
        query = query.filter(Betslip.status == status)

    betslips = query.limit(limit).all()

    return [
        {
            "id": slip.id,
            "slip_type": slip.slip_type,
            "created_at": slip.created_at,
            "status": slip.status,
            "wager_amount": slip.wager_amount,
            "expected_payout": slip.expected_payout,
            "actual_to_win": slip.actual_to_win,
            "actual_payout": slip.actual_payout,
            "profit_loss": slip.profit_loss,
            "legs": json.loads(slip.legs),
            "notes": slip.notes
        }
        for slip in betslips
    ]


@router.patch("/betslips/{betslip_id}")
async def update_betslip(
    betslip_id: int,
    request: UpdateBetslipRequest,
    db: Session = Depends(get_db)
):
    """
    Update betslip with actual results

    Used next day to enter:
    - actual_to_win (if odds differed)
    - status (won/lost/push)
    - notes
    """
    betslip = db.query(Betslip).filter(Betslip.id == betslip_id).first()

    if not betslip:
        raise HTTPException(status_code=404, detail="Betslip not found")

    # Update fields
    if request.actual_to_win is not None:
        betslip.actual_to_win = request.actual_to_win

    if request.status is not None:
        betslip.status = request.status
        betslip.settled_at = datetime.utcnow()

        # Calculate profit/loss
        if request.status == "won" and betslip.actual_to_win:
            betslip.actual_payout = betslip.actual_to_win
            betslip.profit_loss = betslip.actual_to_win - (betslip.wager_amount or 0)
        elif request.status == "lost":
            betslip.actual_payout = 0
            betslip.profit_loss = -(betslip.wager_amount or 0)
        elif request.status == "push":
            betslip.actual_payout = betslip.wager_amount
            betslip.profit_loss = 0

        # Calculate ROI
        if betslip.wager_amount and betslip.wager_amount > 0:
            betslip.roi = (betslip.profit_loss / betslip.wager_amount) * 100

    if request.notes is not None:
        betslip.notes = request.notes

    betslip.result_entered_at = datetime.utcnow()

    db.commit()
    db.refresh(betslip)

    return {
        "id": betslip.id,
        "status": betslip.status,
        "profit_loss": betslip.profit_loss,
        "roi": betslip.roi
    }


@router.get("/betslips/stats")
async def get_betslip_stats(db: Session = Depends(get_db)):
    """
    Get performance statistics across all betslips

    Returns:
    - Total bets
    - Win rate
    - ROI
    - Profit/Loss
    - Success rate by slip type
    """
    all_betslips = db.query(Betslip).filter(
        Betslip.status.in_(["won", "lost", "push"])
    ).all()

    if not all_betslips:
        return {
            "total_bets": 0,
            "win_rate": 0,
            "roi": 0,
            "total_profit_loss": 0,
            "total_wagered": 0,
            "by_type": {}
        }

    total_bets = len(all_betslips)
    wins = len([s for s in all_betslips if s.status == "won"])
    losses = len([s for s in all_betslips if s.status == "lost"])
    pushes = len([s for s in all_betslips if s.status == "push"])

    total_wagered = sum(s.wager_amount or 0 for s in all_betslips)
    total_profit_loss = sum(s.profit_loss or 0 for s in all_betslips)

    win_rate = (wins / total_bets * 100) if total_bets > 0 else 0
    roi = (total_profit_loss / total_wagered * 100) if total_wagered > 0 else 0

    # Stats by slip type
    straight_slips = [s for s in all_betslips if s.slip_type == "straight"]
    parlay_slips = [s for s in all_betslips if s.slip_type == "parlay"]

    def calc_type_stats(slips):
        if not slips:
            return {"count": 0, "win_rate": 0, "roi": 0}

        wins = len([s for s in slips if s.status == "won"])
        wagered = sum(s.wager_amount or 0 for s in slips)
        profit = sum(s.profit_loss or 0 for s in slips)

        return {
            "count": len(slips),
            "win_rate": (wins / len(slips) * 100) if slips else 0,
            "roi": (profit / wagered * 100) if wagered > 0 else 0,
            "profit_loss": profit
        }

    return {
        "total_bets": total_bets,
        "wins": wins,
        "losses": losses,
        "pushes": pushes,
        "win_rate": win_rate,
        "roi": roi,
        "total_profit_loss": total_profit_loss,
        "total_wagered": total_wagered,
        "by_type": {
            "straight": calc_type_stats(straight_slips),
            "parlay": calc_type_stats(parlay_slips)
        }
    }
