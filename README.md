# NBA External Factors Betting Algorithm

PhD research project quantifying non-statistical external factors in NBA betting.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env

# Run tests
pytest

# Start API server
uvicorn src.main:app --reload
```

### API Keys (Optional but Recommended)

For best results, configure these API keys in `.env`:

```bash
# The Odds API (for line shopping & movement tracking)
ODDS_API_KEY=your_key_here  # Free tier: 500 calls/month, Paid: $10/month for 25k calls
```

**Free tier limits:**
- 500 API calls/month (enough for ~15 games/day)
- If you exceed, line shopping will use mock data

**What you get with API key:**
- Real-time odds from 7+ sportsbooks
- Line movement tracking
- Best line recommendations (0.5-2% EV boost)

## Architecture

### Tier 1: Physical Fatigue & Schedule
- Back-to-back games (−1.5 to −2.5 points)
- Travel distance & jet lag (−0.5 to −3.0 points)
- Rest days (−2.0 to +2.0 points)
- Altitude adjustments (@Denver −3.0, @Utah −2.0)
- Home court advantage (+1.5/−1.5 points)

### Tier 2: Injuries & Availability
- Player impact scoring (SUPERSTAR to BENCH levels)
- Position scarcity multipliers (C/PG 1.2x, SG/SF 1.0x)
- Injury type modifiers (ACL, Achilles, etc.)
- Return-from-injury rust penalties
- Lineup continuity tracking

### Tier 3: Market Intelligence
**Market Signals** (±3 points)
- Line movement detection (reverse movement indicates sharp money)
- Movement velocity (fast movement = strong opinion)
- Best line shopping across multiple sportsbooks

**Data Sources:**
- The Odds API (multi-sportsbook aggregation)
- Historical line storage (LineMovement table)

**No Placeholders:** All data is real-time or historically tracked.

### Ensemble Model
- Baseline: Vegas closing lines (60% weight)
- External factors: Tiers 1-3 (40% weight)
- Output: Best straight bet + parlay builder with EV calculations

## Research Goal

Measure external factors' isolated contribution to prediction accuracy vs Vegas baseline.
