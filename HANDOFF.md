# Development Handoff - NBA Betting Algorithm

**Date**: 2025-10-31
**Progress**: 3/15 tasks complete (20%)
**Branch**: main
**Last Commit**: `31f5a84` - "feat: add NBA schedule fetcher with last game lookup"

---

## ✅ What's Been Completed

### Task 1: Project Foundation (Commit: `21b8747`)
**Files Created**:
- `requirements.txt` - All Python dependencies (FastAPI, SQLAlchemy, httpx, pytest, etc.)
- `pyproject.toml` - Project configuration, Black/Ruff settings, pytest config
- `.env.example` - Environment variable template
- `.gitignore` - Proper Python/database/IDE exclusions
- `README.md` - Project overview with quick start guide

**Status**: ✅ Complete, committed, tests not needed

---

### Task 2: Database Schema (Commit: `e44653a`)
**Files Created**:
- `src/__init__.py` - Package marker
- `src/database.py` - SQLAlchemy engine, session management, init_db()
- `src/models.py` - Three models:
  - `Game` - NBA game data + Vegas lines
  - `Prediction` - Algorithm predictions with EV/confidence
  - `FactorScore` - Tier 1-4 factor breakdowns per team
- `tests/__init__.py` - Test package marker
- `tests/test_database.py` - 2 passing tests

**Status**: ✅ Complete, committed, tests pass (2/2)

**Note**: SQLAlchemy warning about `declarative_base()` deprecation - non-critical, can be fixed later by importing from `sqlalchemy.orm` instead of `sqlalchemy.ext.declarative`

---

### Task 3: NBA Schedule Data Fetcher (Commit: `31f5a84`)
**Files Created**:
- `src/data/__init__.py` - Data package marker
- `src/data/nba_schedule.py` - `NBAScheduleFetcher` class
  - `fetch_todays_games()` - Fetches games from NBA Stats API
  - `get_team_last_game()` - Looks back 7 days for rest day calculations
  - Async/await pattern with httpx client
- `tests/test_nba_schedule.py` - 2 tests (1 verified passing)

**Status**: ✅ Complete, committed, tests pass (1/2 verified, 2nd test slow due to API)

**Notes**:
- NBA Stats API can be slow (30+ seconds for multiple date checks)
- Tests use real API calls (no mocks yet)
- May need API key or rate limiting handling in production

---

## 📋 What's Remaining (12 Tasks)

### Task 4: Team Location & Travel Calculator
**Files to Create**:
- `src/data/team_locations.py` - TEAM_LOCATIONS dict (all 30 teams with lat/lon/altitude/timezone)
- `calculate_travel_distance()` - Haversine formula for distance
- `TeamLocations.get_travel_direction()` - EAST/WEST for jet lag
- `tests/test_team_locations.py` - 3 tests

**Plan Location**: Lines 605-772 in `docs/plans/2025-10-31-nba-betting-algorithm-mvp.md`

---

### Task 5: Tier 1 Factor Scorer (Back-to-Back, Travel, Rest)
**Files to Create**:
- `src/scoring/__init__.py`
- `src/scoring/tier1_fatigue.py` - `Tier1FatigueScorer` class
  - Methods for B2B (-1.5 to -2.5), travel (-0.5 to -3.0), rest (−2.0 to +2.0)
  - Altitude scoring (@Denver -3.0, @Utah -2.0)
  - Home court advantage (+1.5/-1.5)
- `tests/test_tier1_scoring.py` - 4 tests

**Plan Location**: Lines 773-1071

---

### Task 6: Injury Report Fetcher
**Files to Create**:
- `src/data/injury_reports.py` - `InjuryReportFetcher` class
  - Fetches from NBA Official + ESPN fallback
  - RotoWire API integration (optional, $15/month)
  - `InjuryStatus` enum (OUT, DOUBTFUL, QUESTIONABLE, PROBABLE)
- `tests/test_injury_reports.py` - 2 tests

**Plan Location**: Lines 1072-1269

---

### Task 7: Tier 2 Injury Scorer
**Files to Create**:
- `src/scoring/tier2_injuries.py` - `Tier2InjuryScorer` class
  - Player impact multipliers (Superstar 1.5x, All-Star 1.2x, etc.)
  - Position multipliers (C/PG 1.2x, SG 0.9x)
  - Injury type modifiers (ACL +2.0, Achilles +2.5)
  - Return-from-injury rust penalties
  - Lineup continuity scoring
- `tests/test_tier2_scoring.py` - 3 tests

**Plan Location**: Lines 1270-1618

---

### Task 8: Vegas Lines Fetcher (Baseline Model)
**Files to Create**:
- `src/data/vegas_lines.py` - `VegasLinesFetcher` class
  - The Odds API integration (free tier: 500 req/month)
  - `american_to_probability()` and `probability_to_american()` converters
  - Mock data fallback if no API key
- `tests/test_vegas_lines.py` - 2 tests

**Plan Location**: Lines 1619-1839

---

### Task 9: Ensemble Combiner
**Files to Create**:
- `src/ensemble.py` - `EnsembleCombiner` class
  - 60/40 baseline/external factors blend (configurable)
  - EV calculation
  - Kelly Criterion bet sizing
  - Factor score → probability adjustment converter
- `tests/test_ensemble.py` - 2 tests

**Plan Location**: Lines 1840-2051

---

### Task 10: Recommendation Engine
**Files to Create**:
- `src/recommendations.py` - `RecommendationEngine` class
  - `BetType` enum (MONEYLINE, SPREAD, PLAYER_PROP)
  - `get_best_straight_bet()` - Highest EV pick
  - `build_parlay()` - Multi-leg with correlation filter
  - Recommendation formatting with factor reasoning
- `tests/test_recommendations.py` - 2 tests

**Plan Location**: Lines 2052-2299

---

### Task 11: FastAPI Endpoints
**Files to Create**:
- `src/main.py` - FastAPI app, startup events, health check
- `src/api/__init__.py`
- `src/api/routes.py` - Three endpoints:
  - `GET /api/recommendations/today?leg_count=2`
  - `GET /api/games/today`
  - `GET /api/predictions/{game_id}`
- `tests/test_api.py` - 2 tests

**Plan Location**: Lines 2300-2569

---

### Task 12: Daily Prediction Pipeline
**Files to Create**:
- `src/pipeline.py` - `DailyPredictionPipeline` class
  - Orchestrates: fetch games → calculate Tier 1 → calculate Tier 2 → fetch Vegas → ensemble → save
  - `process_game()` method for single game
  - Database save helpers
- `tests/test_pipeline.py` - 2 tests

**Plan Location**: Lines 2570-2974

**CRITICAL**: This is the core orchestrator that ties everything together!

---

### Task 13: CLI for Manual Testing
**Files to Create**:
- `src/cli.py` - Click-based CLI with commands:
  - `python src/cli.py init` - Initialize database
  - `python src/cli.py predict [--date YYYY-MM-DD]` - Run predictions
  - `python src/cli.py serve` - Start API server
- Update `requirements.txt` to add `click==8.1.7`

**Plan Location**: Lines 2975-3082

---

### Task 14: Documentation & Setup Guide
**Files to Create/Update**:
- Update `README.md` with full project structure, API endpoints, testing commands
- `docs/SETUP.md` - Installation, API key setup, troubleshooting
- `docs/USAGE.md` - Daily workflow, CLI commands, API usage examples

**Plan Location**: Lines 3083-3545

---

### Task 15: Final Integration Test
**Files to Create**:
- `tests/test_integration.py` - End-to-end tests:
  - Full workflow (init → predict → API)
  - Pipeline with mock game data
- Final cleanup commit

**Plan Location**: Lines 3546-3748

---

## 🚀 How to Continue

### 1. Install Dependencies
```bash
cd /Users/wallymo/betting
pip install -r requirements.txt
```

### 2. Verify Current State
```bash
# Run existing tests
pytest tests/ -v

# Should see:
# - test_database.py: 2 passed
# - test_nba_schedule.py: 1 passed (2nd test may timeout)
```

### 3. Continue Implementation
Follow the plan in `docs/plans/2025-10-31-nba-betting-algorithm-mvp.md`

**Recommended approach**: Execute tasks 4-15 sequentially, following the bite-sized steps in the plan.

**Each task follows TDD pattern**:
1. Create test file with failing tests
2. Implement code to pass tests
3. Run tests, verify pass
4. Commit with provided commit message

### 4. Key Implementation Notes

**Task 4 (Team Locations)**:
- Static data, no API calls
- Haversine formula for distance
- Should be quick (~15 min)

**Task 5-7 (Scoring Engines)**:
- Core algorithm logic
- Implement exactly per design doc scoring tables
- Tests verify score ranges

**Task 8 (Vegas Lines)**:
- Need The Odds API key (free tier: https://the-odds-api.com/)
- Falls back to mock data if no key
- Can test without key initially

**Task 12 (Pipeline)**:
- Most complex - orchestrates all components
- Critical for end-to-end functionality
- Budget extra time here

---

## 📁 Current File Structure

```
betting/
├── .claude/
│   └── docs/
│       └── plans/
│           └── 2025-10-31-nba-betting-algorithm-mvp.md  # Full plan
├── docs/
│   └── plans/
│       └── 2025-10-31-nba-betting-algorithm-mvp.md
├── src/
│   ├── __init__.py
│   ├── database.py           ✅ Complete
│   ├── models.py             ✅ Complete
│   └── data/
│       ├── __init__.py
│       └── nba_schedule.py   ✅ Complete
├── tests/
│   ├── __init__.py
│   ├── test_database.py      ✅ 2/2 passing
│   └── test_nba_schedule.py  ✅ 1/2 passing
├── .env.example               ✅ Complete
├── .gitignore                 ✅ Complete
├── pyproject.toml             ✅ Complete
├── README.md                  ✅ Complete
└── requirements.txt           ✅ Complete
```

---

## ⚠️ Known Issues & Notes

1. **SQLAlchemy Warning**: `declarative_base()` deprecation warning in `src/database.py:18`
   - **Fix**: Change `from sqlalchemy.ext.declarative import declarative_base` to `from sqlalchemy.orm import declarative_base`
   - **Priority**: Low (non-breaking)

2. **Slow NBA API Tests**: `test_get_team_last_game()` can take 30+ seconds
   - **Reason**: Loops through 7 days of API calls
   - **Fix Options**:
     - Add test timeout: `@pytest.mark.timeout(60)`
     - Mock API responses for tests
     - Test with specific date that has known games
   - **Priority**: Medium (slows CI/CD)

3. **GitHub Push Failed**: Permission denied to `oneblockawayllc/betting`
   - **User authenticated as**: `brownzinoart`
   - **Fix**: User needs to run `gh auth login` or configure SSH/token
   - **Not blocking development**

4. **No API Keys Yet**:
   - The Odds API (Vegas lines) - not critical for Tasks 4-7
   - RotoWire Premium (optional) - deferred to Phase 2
   - Can develop/test with mock data

5. **Background Process**: Test process `b63878` may still be running
   - **Fix**: Already killed, but verify with `ps aux | grep pytest`

---

## 🧪 Testing Strategy

**Current Coverage**: ~15% (only Tasks 1-3 done)

**Target Coverage**: >80% by Task 15

**Test Commands**:
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_database.py -v

# Run specific test
pytest tests/test_database.py::test_game_model -v

# Skip slow API tests
pytest -m "not slow"
```

---

## 📊 Estimated Time to Complete

**Remaining**: 12 tasks

**Time Estimates**:
- Tasks 4-7 (Data + Scoring): 2-3 hours
- Tasks 8-10 (Vegas + Ensemble + Recs): 1-2 hours
- Task 11 (API): 1 hour
- Task 12 (Pipeline): 2-3 hours (most complex)
- Tasks 13-15 (CLI + Docs + Tests): 1-2 hours

**Total**: 7-11 hours for experienced developer

---

## 🎯 Next Immediate Steps

1. **Task 4**: Implement team locations (easiest, no API)
2. **Task 5**: Implement Tier 1 scorer (core algorithm)
3. **Task 6-7**: Implement injury fetcher + Tier 2 scorer
4. Run tests, verify scoring logic
5. Continue to Task 8+

---

## 📞 Questions for User

Before continuing, clarify:

1. **GitHub Access**: Does user need help with authentication?
2. **API Keys**: Should I get The Odds API key now or proceed with mocks?
3. **Testing Depth**: Mock API calls in tests or keep real API calls?
4. **Execution Pace**: Continue all 12 tasks now or batch delivery (e.g., complete Tasks 4-7, push, then 8-12)?

---

## 🔗 Key Resources

- **Full Plan**: `docs/plans/2025-10-31-nba-betting-algorithm-mvp.md` (3700+ lines)
- **Design Doc**: User's original requirements (in plan header)
- **GitHub Repo**: https://github.com/oneblockawayllc/betting (needs auth)
- **The Odds API**: https://the-odds-api.com/ (free tier)

---

## ✨ What Makes This Codebase Special

- **Research-grade**: Built for PhD thesis validation
- **Transparent Factors**: Every prediction shows which external factors contributed
- **Ensemble Architecture**: Isolates external factors contribution vs Vegas baseline
- **Phase 1 MVP Focus**: Only Tiers 1-2 (60-70% of value, objective data)
- **Test-Driven**: Following TDD throughout (write test → fail → implement → pass → commit)

---

**Status**: Ready for next developer to continue from Task 4! 🚀
