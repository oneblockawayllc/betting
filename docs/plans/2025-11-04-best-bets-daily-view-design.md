# Best Bets Daily View Design

**Date:** 2025-11-04
**Status:** Approved for implementation

## Problem Statement

Current system generates predictions per game, but users need:
1. **Top 3 straight bets** across ALL games (not one per game)
2. **Incremental parlay builder** starting with 3-leg base, showing best additions

Users want "best of the best" regardless of which specific games they come from.

## Design Goals

- Rank all predictions across entire day's slate
- Show highest confidence bets with positive EV (safer picks)
- Build parlays incrementally (3-leg → 4-leg → 5-leg) with diversity enforcement
- Keep implementation simple: API endpoint does ranking on-the-fly

## Architecture

### Data Flow

```
Predictions (DB) → API Query → Rank & Filter → Response
                                    ↓
                            diversity_scorer (parlays)
```

### API Endpoint

**Route:** `GET /api/recommendations/best-today`

**Query Parameters:** None (always shows today's best)

**Response Structure:**

```json
{
  "date": "2025-11-04",
  "games_analyzed": 8,
  "top_straight_bets": [
    {
      "rank": 1,
      "pick": "BOS ML",
      "game": "LAL @ BOS",
      "confidence": 68.5,
      "ev": 3.2,
      "odds": -150,
      "tier_breakdown": {
        "tier1": 2.0,
        "tier2": 1.5,
        "tier3": 0.5
      }
    }
    // ... top 3 total
  ],
  "parlay_builder": {
    "base_3_leg": {
      "legs": [
        {
          "pick": "BOS ML",
          "game": "LAL @ BOS",
          "odds": -150,
          "confidence": 68.5,
          "ev": 3.2
        }
        // ... 3 total
      ],
      "combined_odds": "+450",
      "combined_probability": 0.423,
      "combined_ev": 8.1,
      "diversity_score": 0.85
    },
    "add_4th_leg": {
      "recommended_leg": {
        "pick": "MIA +5.5",
        "game": "MIA @ DEN",
        "odds": -110,
        "confidence": 55.2,
        "ev": 2.1
      },
      "new_4_leg_parlay": {
        "combined_odds": "+850",
        "combined_probability": 0.233,
        "combined_ev": 12.5,
        "diversity_score": 0.78
      }
    },
    "add_5th_leg": {
      // ... same structure
    }
  }
}
```

## Implementation Details

### Straight Bets Ranking

**Algorithm:**
```python
# Get all predictions for today with positive EV
predictions = db.query(Prediction).join(Game).filter(
    Game.game_date == today,
    Prediction.expected_value > 0
).all()

# Sort by confidence descending
sorted_predictions = sorted(
    predictions,
    key=lambda p: p.confidence,
    reverse=True
)

# Return top 3
top_3 = sorted_predictions[:3]
```

### Parlay Builder

**Algorithm:**
```python
# Use existing parlay_builder but modify output structure
from src.parlay_builder import ParlayBuilder
from src.scoring.diversity_scorer import DiversityScorer

builder = ParlayBuilder()
diversity = DiversityScorer()

# Get all viable legs (positive EV)
all_legs = [format_leg(p) for p in predictions if p.expected_value > 0]

# Build base 3-leg
base_3_leg = builder.build_optimal_parlay(all_legs, leg_count=3)

# Remove used legs
remaining_legs = [leg for leg in all_legs if leg not in base_3_leg["legs"]]

# Find best 4th addition
best_4th = None
best_score = -999
for leg in remaining_legs:
    test_combo = base_3_leg["legs"] + [leg]
    div_score = diversity.score_combination(test_combo)
    combined_ev = calculate_parlay_ev(test_combo)

    # Score = EV * diversity (penalize correlated)
    score = combined_ev * div_score
    if score > best_score:
        best_score = score
        best_4th = leg

# Repeat for 5th, 6th, etc.
```

### Existing Code Reuse

- `src/parlay_builder.py`: Already has parlay combination logic
- `src/scoring/diversity_scorer.py`: Already prevents correlated legs
- `src/recommendations.py`: Has `get_best_straight_bet()` - extend to top N

**Changes needed:**
1. Modify `RecommendationEngine.get_best_straight_bet()` → `get_top_n_straight_bets(n=3)`
2. Modify `ParlayBuilder.build_parlay()` to return incremental structure
3. Create new route in `src/api/routes.py`

## Testing Strategy

1. **Unit test:** Ranking logic with mock predictions
2. **Integration test:** Full pipeline → database → API response
3. **Manual verification:** Run with today's real games, inspect output

## Success Criteria

✅ API returns top 3 straight bets ranked by confidence (with positive EV)
✅ Parlay builder shows 3-leg base + incremental additions
✅ Diversity scorer prevents same-game or highly-correlated picks
✅ Frontend displays results cleanly (separate ticket)

## Future Enhancements (Out of Scope)

- User preference weighting (some prefer high-EV risk, others high-confidence)
- Bankroll-based bet sizing recommendations
- Historical performance tracking of ranked picks
