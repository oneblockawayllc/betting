# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PhD research project quantifying non-statistical external factors (fatigue, injuries, market intelligence) in NBA betting predictions. The system combines a 60% Vegas baseline with 40% external factors through an ensemble model.

## Common Commands

### Python Backend

```bash
# Run tests
pytest

# Run specific test file
pytest tests/test_ensemble.py

# Run tests with coverage
pytest --cov=src tests/

# Start API server (development)
uvicorn src.main:app --reload

# Start API server (production)
uvicorn src.main:app --host 0.0.0.0 --port 8000

# Lint/format
black src/ tests/
ruff check src/ tests/

# Run daily prediction pipeline
python -c "from src.pipeline import DailyPredictionPipeline; import asyncio; asyncio.run(DailyPredictionPipeline().run())"

# Virtual environment
source venv/bin/activate  # Activate
deactivate                # Deactivate
```

### Frontend

```bash
# Install dependencies
cd frontend && npm install

# Run development server (http://localhost:5173)
npm run dev

# Build for production
npm run build

# Lint
npm run lint
```

### Database

```bash
# Initialize database
python -c "from src.database import init_db; init_db()"

# Inspect database
sqlite3 nba_betting.db
# Then: .tables, .schema games, SELECT * FROM games LIMIT 5;
```

## Architecture

### Tier System (External Factors)

**Tier 1: Physical Fatigue** (`src/scoring/tier1_fatigue.py`)
- Back-to-back penalties, travel distance, rest days, altitude adjustments, home court advantage
- Range: -9 to +3 points per team

**Tier 2: Injuries & Lineup** (`src/scoring/tier2_injuries.py`)
- Player impact scoring (SUPERSTAR to BENCH), position scarcity, injury type modifiers
- Lineup continuity tracking from real game logs
- Uses `src/data/player_stats.py` and `src/data/lineup_tracker.py`

**Tier 3: Market Intelligence** (`src/scoring/tier3_market.py`)
- Line movement detection, sharp money signals, best line shopping
- Stores historical odds in `LineMovement` table
- Uses The Odds API (`src/data/vegas_lines.py`)

### Pipeline Flow

1. **Data Fetching** (`src/data/`)
   - `nba_schedule.py`: Scrapes NBA.com for game schedules
   - `injury_reports.py`: Fetches injury reports (RotoWire or mock data)
   - `vegas_lines.py`: Fetches odds from The Odds API or mock data
   - `player_stats.py`: Real player impact ratings
   - `lineup_tracker.py`: Real lineup continuity from game logs

2. **Scoring** (`src/scoring/`)
   - Each tier scorer calculates adjustments independently
   - Scores are point-based (e.g., -2.5 for back-to-back)

3. **Ensemble** (`src/ensemble.py`)
   - Converts factor scores to probability adjustments (~1% per point)
   - Combines: `60% × Vegas + 40% × (Vegas + adjustments)`
   - Calculates EV and Kelly Criterion for bet sizing

4. **Recommendations** (`src/recommendations.py`)
   - Identifies best straight bets (highest EV)
   - Builds parlays using diversity scorer to avoid correlated legs

5. **Pipeline** (`src/pipeline.py`)
   - `DailyPredictionPipeline` orchestrates entire flow
   - Saves results to database (`src/models.py`)

### Database Schema

**Key Models** (`src/models.py`):
- `Game`: Schedule, scores, Vegas lines
- `Prediction`: Algorithm recommendations with EV and confidence
- `FactorScore`: Breakdown of Tier 1/2/3 scores per team
- `LineMovement`: Odds snapshots for movement tracking
- `Betslip`: User bet tracking (virtual betslips)

Uses SQLAlchemy ORM with SQLite (configurable to PostgreSQL via `DATABASE_URL`).

### API Endpoints

**Main API** (`src/api/routes.py`):
- `GET /api/recommendations/today?leg_count=2`: Best bets for today
- `GET /api/games/today`: Today's NBA games
- `GET /api/predictions/{game_id}`: Predictions for specific game

**Parlay Builder** (`src/api/parlay_routes.py`):
- `GET /api/parlay/combos?min_ev=0.05&max_legs=4`: Generate parlay combinations with diversity scoring

**Health Check**:
- `GET /health`: Returns `{"status": "healthy", "version": "0.1.0"}`

### Frontend Structure

React + Vite app in `frontend/`:
- `src/App.jsx`: Main app with combo-aware parlay builder
- `src/components/`: UI components
- Tailwind CSS for styling
- Fetches from backend API at `http://localhost:8000`

## Development Notes

### API Keys (Optional)

The system works without API keys (uses mock data). For production:
- `ODDS_API_KEY`: The Odds API for real-time odds (free tier: 500 calls/month)
- `ROTOWIRE_API_KEY`: Real injury reports (optional)

Configure in `.env` (see `.env.example`).

### Testing Philosophy

- Tests use real data structures, not mocks
- Each tier has isolated unit tests (`tests/test_tier1_scoring.py`, etc.)
- Integration test: `tests/test_integration.py` runs full pipeline
- Database tests use in-memory SQLite (`:memory:`)

### Mock Data Fallbacks

When API keys are missing:
- `VegasLinesFetcher`: Returns mock odds (LAL -150, BOS +130 style)
- `InjuryReportFetcher`: Returns mock injuries
- `NBAScheduleFetcher`: Returns mock schedule

This ensures development without paid APIs.

### Ensemble Weights

Default: 60% baseline / 40% external factors (`src/ensemble.py:11-14`)
Configurable via `EnsembleCombiner(baseline_weight=0.6, external_factors_weight=0.4)`

Research goal: Measure isolated contribution of external factors vs Vegas baseline.

### Parlay Diversity

`src/scoring/diversity_scorer.py` prevents correlated legs:
- Avoids same game multiple times
- Penalizes same-day games (shared travel/fatigue)
- Encourages bet type diversity
- Used by `src/parlay_builder.py` to generate smart combos

## Code Style

- Line length: 100 characters
- Python 3.11+ required
- Use Black for formatting, Ruff for linting
- Async/await for API calls
- Type hints encouraged but not enforced
