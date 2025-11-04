# Best Bets Daily View Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build API endpoint that ranks top 3 straight bets by confidence (with positive EV) and generates incremental parlay builder starting with 3-leg base.

**Architecture:** Extend existing RecommendationEngine and ParlayBuilder to support ranking by confidence and incremental parlay additions. Create new API endpoint that queries predictions, ranks them, and returns structured response with top straight bets and parlay options.

**Tech Stack:** Python 3.11+, FastAPI, SQLAlchemy, pytest

---

## Task 1: Extend RecommendationEngine for Top N Straight Bets

**Files:**
- Modify: `src/recommendations.py:60-80`
- Test: `tests/test_recommendations.py`

**Step 1: Write the failing test**

Create test for `get_top_n_straight_bets` method in `tests/test_recommendations.py`:

```python
def test_get_top_n_straight_bets():
    """Test ranking straight bets by confidence with positive EV"""
    engine = RecommendationEngine()

    predictions = [
        {
            "pick": "BOS ML",
            "confidence": 68.5,
            "ev": 0.032,
            "game_id": "game1",
            "probability": 0.685
        },
        {
            "pick": "LAL ML",
            "confidence": 55.2,
            "ev": 0.051,  # Higher EV but lower confidence
            "game_id": "game2",
            "probability": 0.552
        },
        {
            "pick": "MIA +5.5",
            "confidence": 72.1,
            "ev": 0.021,
            "game_id": "game3",
            "probability": 0.721
        },
        {
            "pick": "DEN ML",
            "confidence": 45.0,
            "ev": -0.01,  # Negative EV, should be excluded
            "game_id": "game4",
            "probability": 0.45
        }
    ]

    result = engine.get_top_n_straight_bets(predictions, n=3)

    # Should rank by confidence DESC, only positive EV
    assert len(result) == 3
    assert result[0]["pick"] == "MIA +5.5"  # Highest confidence
    assert result[0]["confidence"] == 72.1
    assert result[1]["pick"] == "BOS ML"
    assert result[2]["pick"] == "LAL ML"

    # DEN ML excluded (negative EV)
    assert all(bet["pick"] != "DEN ML" for bet in result)
```

**Step 2: Run test to verify it fails**

Run: `source venv/bin/activate && pytest tests/test_recommendations.py::test_get_top_n_straight_bets -v`

Expected: FAIL with "AttributeError: 'RecommendationEngine' object has no attribute 'get_top_n_straight_bets'"

**Step 3: Write minimal implementation**

Add method to `src/recommendations.py` after existing `get_best_straight_bet` method (around line 80):

```python
def get_top_n_straight_bets(
    self,
    predictions: List[Dict],
    n: int = 3
) -> List[Dict]:
    """
    Get top N straight bets ranked by confidence with positive EV

    Args:
        predictions: List of prediction dicts with confidence, ev, pick
        n: Number of top bets to return (default 3)

    Returns:
        List of top N predictions sorted by confidence DESC
    """
    # Filter to positive EV only
    positive_ev_bets = [
        pred for pred in predictions
        if pred.get("ev", 0) > 0
    ]

    # Sort by confidence descending
    sorted_bets = sorted(
        positive_ev_bets,
        key=lambda p: p.get("confidence", 0),
        reverse=True
    )

    # Return top N
    return sorted_bets[:n]
```

**Step 4: Run test to verify it passes**

Run: `source venv/bin/activate && pytest tests/test_recommendations.py::test_get_top_n_straight_bets -v`

Expected: PASS (1 test passing)

**Step 5: Commit**

```bash
git add tests/test_recommendations.py src/recommendations.py
git commit -m "feat: add get_top_n_straight_bets to rank by confidence

Ranks all straight bets by confidence (DESC) filtering to positive EV only.
Supports configurable top N selection.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## Task 2: Create Incremental Parlay Builder

**Files:**
- Modify: `src/parlay_builder.py`
- Test: `tests/test_parlay_builder.py`

**Step 1: Write the failing test**

Add test to `tests/test_parlay_builder.py`:

```python
def test_build_incremental_parlay():
    """Test incremental parlay builder (3-leg base + additions)"""
    builder = ParlayBuilder()

    legs = [
        {"pick": "BOS ML", "odds": -150, "confidence": 68.5, "ev": 0.032, "game_id": "game1"},
        {"pick": "LAL ML", "odds": -110, "confidence": 65.0, "ev": 0.028, "game_id": "game2"},
        {"pick": "MIA +5.5", "odds": -110, "confidence": 62.0, "ev": 0.025, "game_id": "game3"},
        {"pick": "DEN ML", "odds": -200, "confidence": 70.0, "ev": 0.015, "game_id": "game4"},
        {"pick": "PHX +3", "odds": +120, "confidence": 55.0, "ev": 0.041, "game_id": "game5"},
    ]

    result = builder.build_incremental_parlay(legs, max_legs=5)

    # Check structure
    assert "base_3_leg" in result
    assert "add_4th_leg" in result
    assert "add_5th_leg" in result

    # Base 3-leg should have 3 legs
    base = result["base_3_leg"]
    assert len(base["legs"]) == 3
    assert "combined_odds" in base
    assert "combined_probability" in base
    assert "combined_ev" in base

    # 4th leg addition
    fourth = result["add_4th_leg"]
    assert "recommended_leg" in fourth
    assert "new_4_leg_parlay" in fourth
    assert len(fourth["new_4_leg_parlay"]["all_legs"]) == 4

    # Diversity check: no duplicate game_ids in any parlay
    base_game_ids = [leg["game_id"] for leg in base["legs"]]
    assert len(base_game_ids) == len(set(base_game_ids))
```

**Step 2: Run test to verify it fails**

Run: `source venv/bin/activate && pytest tests/test_parlay_builder.py::test_build_incremental_parlay -v`

Expected: FAIL with "AttributeError: 'ParlayBuilder' object has no attribute 'build_incremental_parlay'"

**Step 3: Write minimal implementation**

Add method to `src/parlay_builder.py`:

```python
def build_incremental_parlay(
    self,
    all_legs: List[Dict],
    max_legs: int = 5
) -> Dict:
    """
    Build incremental parlay structure: base 3-leg + sequential additions

    Args:
        all_legs: All available legs (sorted by preference)
        max_legs: Maximum parlay size to build (default 5)

    Returns:
        Dict with base_3_leg, add_4th_leg, add_5th_leg, etc.
    """
    from src.scoring.diversity_scorer import DiversityScorer

    diversity = DiversityScorer()
    result = {}

    # Build base 3-leg parlay (use top 3 by confidence/EV)
    base_3 = all_legs[:3]
    result["base_3_leg"] = self._format_parlay(base_3)

    # Track used legs
    used_legs = base_3.copy()
    remaining = [leg for leg in all_legs if leg not in used_legs]

    # Incrementally add legs up to max_legs
    for leg_count in range(4, max_legs + 1):
        if not remaining:
            break

        # Find best addition (highest EV * diversity score)
        best_leg = None
        best_score = -999

        for candidate in remaining:
            test_combo = used_legs + [candidate]

            # Check diversity (prevent same game, etc.)
            div_score = diversity.score_combination(test_combo)
            if div_score < 0.5:  # Too correlated, skip
                continue

            # Score by combined EV * diversity
            combined_ev = self._calculate_parlay_ev(test_combo)
            score = combined_ev * div_score

            if score > best_score:
                best_score = score
                best_leg = candidate

        if not best_leg:
            break  # No viable addition found

        # Add to result
        used_legs.append(best_leg)
        result[f"add_{leg_count}th_leg"] = {
            "recommended_leg": best_leg,
            f"new_{leg_count}_leg_parlay": self._format_parlay(used_legs)
        }

        # Remove from remaining
        remaining = [leg for leg in remaining if leg != best_leg]

    return result

def _format_parlay(self, legs: List[Dict]) -> Dict:
    """Format parlay with combined odds, probability, EV"""
    combined_odds = self._calculate_parlay_odds(legs)
    combined_prob = self._calculate_parlay_probability(legs)
    combined_ev = self._calculate_parlay_ev(legs)

    return {
        "legs": legs,
        "all_legs": legs,  # For compatibility
        "combined_odds": combined_odds,
        "combined_probability": combined_prob,
        "combined_ev": combined_ev
    }

def _calculate_parlay_odds(self, legs: List[Dict]) -> str:
    """Calculate American odds for parlay"""
    # Convert all to decimal, multiply, convert back
    decimal_product = 1.0
    for leg in legs:
        american_odds = leg["odds"]
        if american_odds < 0:
            decimal = 1 + (100 / abs(american_odds))
        else:
            decimal = 1 + (american_odds / 100)
        decimal_product *= decimal

    # Convert back to American
    if decimal_product >= 2.0:
        american = int((decimal_product - 1) * 100)
        return f"+{american}"
    else:
        american = int(-100 / (decimal_product - 1))
        return str(american)

def _calculate_parlay_probability(self, legs: List[Dict]) -> float:
    """Calculate combined win probability"""
    prob = 1.0
    for leg in legs:
        prob *= leg.get("confidence", 50) / 100
    return prob

def _calculate_parlay_ev(self, legs: List[Dict]) -> float:
    """Calculate combined expected value"""
    # Simplified: average EV for MVP
    return sum(leg.get("ev", 0) for leg in legs) / len(legs)
```

**Step 4: Run test to verify it passes**

Run: `source venv/bin/activate && pytest tests/test_parlay_builder.py::test_build_incremental_parlay -v`

Expected: PASS (1 test passing)

**Step 5: Commit**

```bash
git add tests/test_parlay_builder.py src/parlay_builder.py
git commit -m "feat: add incremental parlay builder

Builds 3-leg base then sequentially finds best 4th, 5th legs using
diversity scoring to prevent correlated picks.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## Task 3: Add /api/recommendations/best-today Endpoint

**Files:**
- Modify: `src/api/routes.py:70-126` (add after existing routes)
- Test: `tests/test_api_routes.py` (create if needed)

**Step 1: Write the failing test**

Create/modify `tests/test_api_routes.py`:

```python
import pytest
from fastapi.testclient import TestClient
from datetime import datetime
from src.main import app
from src.database import Base, engine, SessionLocal
from src.models import Game, Prediction

client = TestClient(app)

@pytest.fixture
def setup_test_data():
    """Create test database with predictions"""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Create games
    game1 = Game(
        game_id="2025-11-04-BOS-LAL",
        game_date=datetime(2025, 11, 4, 19, 0),
        home_team="BOS",
        away_team="LAL",
        home_moneyline=-150,
        away_moneyline=+130
    )
    game2 = Game(
        game_id="2025-11-04-MIA-DEN",
        game_date=datetime(2025, 11, 4, 20, 0),
        home_team="DEN",
        away_team="MIA",
        home_moneyline=-200,
        away_moneyline=+170
    )
    db.add_all([game1, game2])
    db.flush()

    # Create predictions
    pred1 = Prediction(
        game_id=game1.id,
        bet_type="moneyline",
        recommended_pick="BOS ML",
        confidence=68.5,
        expected_value=0.032,
        baseline_probability=0.60,
        external_factors_adjustment=0.02,
        final_probability=0.685
    )
    pred2 = Prediction(
        game_id=game2.id,
        bet_type="spread",
        recommended_pick="MIA +5.5",
        confidence=72.1,
        expected_value=0.021,
        baseline_probability=0.65,
        external_factors_adjustment=0.015,
        final_probability=0.721
    )
    db.add_all([pred1, pred2])
    db.commit()
    db.close()

    yield

    # Cleanup
    Base.metadata.drop_all(bind=engine)

def test_best_today_endpoint(setup_test_data):
    """Test /api/recommendations/best-today endpoint"""
    response = client.get("/api/recommendations/best-today")

    assert response.status_code == 200
    data = response.json()

    # Check structure
    assert "top_straight_bets" in data
    assert "parlay_builder" in data
    assert "date" in data
    assert "games_analyzed" in data

    # Check straight bets (ranked by confidence)
    straight_bets = data["top_straight_bets"]
    assert len(straight_bets) > 0
    assert straight_bets[0]["confidence"] >= straight_bets[-1]["confidence"]

    # Check parlay builder
    parlay = data["parlay_builder"]
    assert "base_3_leg" in parlay or len(straight_bets) < 3
```

**Step 2: Run test to verify it fails**

Run: `source venv/bin/activate && pytest tests/test_api_routes.py::test_best_today_endpoint -v`

Expected: FAIL with 404 (endpoint not found)

**Step 3: Write minimal implementation**

Add to `src/api/routes.py` after existing routes:

```python
@router.get("/recommendations/best-today")
async def get_best_today(db: Session = Depends(get_db)):
    """
    Get best betting recommendations for today

    Returns:
        - top_straight_bets: Top 3 bets ranked by confidence (positive EV only)
        - parlay_builder: Incremental parlay structure (3-leg base + additions)
    """
    from datetime import datetime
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
            all_predictions.append({
                "pick": pred.recommended_pick,
                "game": f"{game.away_team} @ {game.home_team}",
                "game_id": game.game_id,
                "confidence": pred.confidence,
                "ev": pred.expected_value,
                "probability": pred.final_probability,
                "odds": game.home_moneyline if "home" in pred.recommended_pick.lower() else game.away_moneyline,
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
```

**Step 4: Run test to verify it passes**

Run: `source venv/bin/activate && pytest tests/test_api_routes.py::test_best_today_endpoint -v`

Expected: PASS (1 test passing)

**Step 5: Commit**

```bash
git add tests/test_api_routes.py src/api/routes.py
git commit -m "feat: add /api/recommendations/best-today endpoint

Returns top 3 straight bets ranked by confidence and incremental
parlay builder (3-leg + sequential additions).

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## Task 4: Fix Missing aiohttp Dependency in Main Repo

**Files:**
- Modify: `requirements.txt` (in main repo, not worktree)

**Step 1: Switch to main repo and update requirements**

```bash
cd /Users/wallymo/betting
```

Add `aiohttp>=3.9.0` to `requirements.txt` after line 9:

```txt
# Data & APIs
httpx>=0.27.0
requests>=2.32.0
aiohttp>=3.9.0
python-dotenv>=1.0.0
```

**Step 2: Commit in main repo**

```bash
git add requirements.txt
git commit -m "fix: add missing aiohttp dependency

Required by player_stats and lineup_tracker modules.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

**Step 3: Return to worktree**

```bash
cd /Users/wallymo/betting/.worktrees/best-bets-daily-view
```

---

## Task 5: Run Pipeline and Test End-to-End

**Files:**
- None (testing only)

**Step 1: Copy .env to worktree**

```bash
cp /Users/wallymo/betting/.env .env
```

**Step 2: Initialize database**

Run: `source venv/bin/activate && python -c "from src.database import init_db; init_db(); print('Database initialized')"`

Expected: "Database initialized"

**Step 3: Run pipeline to generate today's predictions**

Run: `source venv/bin/activate && python -c "from src.pipeline import DailyPredictionPipeline; import asyncio; asyncio.run(DailyPredictionPipeline().run())"`

Expected: Console output showing games processed and predictions generated

**Step 4: Start backend API**

In new terminal tab:
```bash
cd /Users/wallymo/betting/.worktrees/best-bets-daily-view
source venv/bin/activate
uvicorn src.main:app --reload
```

Expected: API running on http://localhost:8000

**Step 5: Test best-today endpoint manually**

Run: `curl http://localhost:8000/api/recommendations/best-today | python -m json.tool`

Expected: JSON response with top_straight_bets and parlay_builder

**Step 6: Verify data is real**

Check that:
- Game matchups match actual NBA schedule for today
- Odds are realistic (not placeholder values)
- Predictions have calculated confidence/EV

---

## Task 6: Update Frontend to Display Best Bets

**Files:**
- Modify: `frontend/src/App.jsx`

**Step 1: Update API call to use new endpoint**

Replace existing recommendations fetch with:

```javascript
const fetchBestBets = async () => {
  try {
    const response = await fetch('http://localhost:8000/api/recommendations/best-today');
    const data = await response.json();
    setBestBets(data);
  } catch (error) {
    console.error('Error fetching best bets:', error);
  }
};
```

**Step 2: Update UI to show top 3 straight bets**

Add section to display ranked straight bets:

```jsx
<div className="mb-8">
  <h2 className="text-2xl font-bold mb-4">Top 3 Straight Bets Today</h2>
  {bestBets?.top_straight_bets?.map((bet) => (
    <div key={bet.rank} className="bg-white rounded-lg shadow p-4 mb-3">
      <div className="flex justify-between items-start">
        <div>
          <span className="text-3xl font-bold text-blue-600">#{bet.rank}</span>
          <h3 className="text-xl font-semibold">{bet.pick}</h3>
          <p className="text-gray-600">{bet.game}</p>
        </div>
        <div className="text-right">
          <div className="text-lg font-bold">{bet.odds > 0 ? '+' : ''}{bet.odds}</div>
          <div className="text-sm text-gray-600">{bet.confidence}% confidence</div>
          <div className="text-sm text-green-600">+{bet.ev}% EV</div>
        </div>
      </div>
    </div>
  ))}
</div>
```

**Step 3: Add incremental parlay display**

```jsx
<div className="mb-8">
  <h2 className="text-2xl font-bold mb-4">Recommended Parlays</h2>

  {bestBets?.parlay_builder?.base_3_leg && (
    <div className="bg-white rounded-lg shadow p-4 mb-4">
      <h3 className="text-lg font-semibold mb-2">3-Leg Parlay (Base)</h3>
      <div className="space-y-2">
        {bestBets.parlay_builder.base_3_leg.legs.map((leg, idx) => (
          <div key={idx} className="flex justify-between border-b pb-2">
            <span>{leg.pick}</span>
            <span className="font-mono">{leg.odds}</span>
          </div>
        ))}
      </div>
      <div className="mt-3 pt-3 border-t">
        <div className="flex justify-between text-lg font-bold">
          <span>Combined Odds:</span>
          <span className="text-green-600">{bestBets.parlay_builder.base_3_leg.combined_odds}</span>
        </div>
      </div>
    </div>
  )}

  {bestBets?.parlay_builder?.add_4th_leg && (
    <div className="bg-gray-50 rounded-lg p-4 mb-4">
      <h3 className="text-lg font-semibold mb-2">+ Add 4th Leg</h3>
      <p className="text-sm text-gray-600 mb-2">Best addition:</p>
      <div className="bg-white rounded p-3 mb-2">
        {bestBets.parlay_builder.add_4th_leg.recommended_leg.pick}
      </div>
      <div className="text-sm">
        <span>New odds: </span>
        <span className="font-bold">{bestBets.parlay_builder.add_4th_leg.new_4_leg_parlay.combined_odds}</span>
      </div>
    </div>
  )}
</div>
```

**Step 4: Test in browser**

Run frontend: `cd frontend && npm run dev`

Visit: http://localhost:5173

Expected: See top 3 straight bets and incremental parlay builder

**Step 5: Commit**

```bash
git add frontend/src/App.jsx
git commit -m "feat: update UI to display best bets and incremental parlays

Shows top 3 straight bets ranked by confidence and parlay builder
with sequential leg additions.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"
```

---

## Success Criteria

✅ Pipeline runs without errors
✅ Database contains today's predictions with real NBA games
✅ API endpoint returns top 3 straight bets (ranked by confidence, positive EV)
✅ API endpoint returns incremental parlay structure (3-leg + additions)
✅ Frontend displays best bets and parlays
✅ All data is real (not mock)

## Notes

- If no NBA games today, use `target_date` parameter in pipeline for testing
- Diversity scorer prevents same-game or highly-correlated parlay legs
- Frontend styling uses Tailwind CSS classes
- API runs on port 8000, frontend on port 5173
