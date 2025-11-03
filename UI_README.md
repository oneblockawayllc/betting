# Betting Dashboard UI

A modern, dark-themed UI for your betting backend with combo-aware parlay building.

## Features

✓ **Bets of the Day** - View top straight bets ranked by market confidence
✓ **Interactive Parlay Builder** - Add legs with AI-suggested next best bets
✓ **Combo-Aware Algorithm** - Considers diversity and correlation when suggesting legs
✓ **Betslip Management** - Track your bets and enter results manually
✓ **Performance Stats** - View win rate, ROI, and profit/loss tracking

## Quick Start

### 1. Start Backend (Terminal 1)

```bash
# Make sure you're in the betting directory
cd /Users/wallymo/betting

# Activate virtual environment
source venv/bin/activate

# Start FastAPI server
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be running at: http://localhost:8000

### 2. Start Frontend (Terminal 2)

```bash
# Navigate to frontend directory
cd /Users/wallymo/betting/frontend

# Start Vite dev server
npm run dev
```

Frontend will be running at: http://localhost:5173

### 3. Open Browser

Go to: http://localhost:5173

## Workflow

### Building a Parlay

1. **View Bets** - Top straight bets shown based on market intelligence (Tier 3 scorer)
2. **Start Parlay** - Click "Add to Parlay" on any bet
3. **Add More Legs** - Algorithm suggests next best legs considering:
   - Market confidence (sharp money signals)
   - Diversity (avoids same teams, same time windows)
   - Risk-adjusted scoring for compound gains
4. **Create Betslip** - When satisfied (min 3 legs), click "Create Betslip"

### Tracking Results

1. Go to "My Betslips" tab
2. Click "Enter Result" on pending betslips
3. Enter:
   - Actual "To Win" amount (if odds differed from expected)
   - Result (Won/Lost/Push)
   - Optional notes
4. Submit to update stats

### Viewing Performance

1. Go to "Performance Stats" tab
2. See:
   - Overall win rate and ROI
   - Profit/Loss breakdown
   - Straight bets vs Parlays comparison
   - Actionable insights

## Architecture

### Backend (`/src`)
- `parlay_builder.py` - Combo-aware parlay algorithm
- `scoring/diversity_scorer.py` - Correlation and diversity scoring
- `api/parlay_routes.py` - Parlay and betslip endpoints
- `models.py` - Betslip data model

### Frontend (`/frontend/src`)
- `App.jsx` - Main app with tab navigation
- `components/BetsOfTheDay.jsx` - Bets display + parlay builder orchestration
- `components/ParlayBuilder.jsx` - Interactive parlay building UI
- `components/BetslipManager.jsx` - Betslip CRUD and result entry
- `components/StatsDisplay.jsx` - Performance metrics and insights
- `api.js` - Backend API client

## API Endpoints

### Recommendations
- `GET /api/recommendations/today` - Get today's predictions

### Parlays
- `POST /api/parlays/suggest-next-leg` - Get combo-aware next leg suggestions

### Betslips
- `POST /api/betslips` - Create betslip
- `GET /api/betslips` - List betslips (filterable by status)
- `PATCH /api/betslips/{id}` - Update betslip with results
- `GET /api/betslips/stats` - Performance statistics

## Notes

- **Min 3 legs for parlays** (configurable in ParlayBuilder.jsx)
- **Max 10 legs** (configurable in parlay_builder.py)
- **Dark theme** optimized for long viewing sessions
- **Combo-aware algorithm** prioritizes market confidence + diversity over pure EV
- **Manual result entry** - Upload screenshots if you want, but input results manually

## Next Steps

1. Run your prediction pipeline to populate today's games
2. Start both servers
3. Build some parlays!
4. Track your results and watch your ROI grow

## Troubleshooting

**No bets showing?**
- Make sure you've run the daily prediction pipeline
- Check that games exist in database for today

**API errors?**
- Verify backend is running on port 8000
- Check CORS settings in `src/main.py`

**Frontend not loading?**
- Run `npm install` in frontend directory
- Check that Vite dev server is running
