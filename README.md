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

## Phase 1 MVP (Current)

- Tier 1: Physical Fatigue & Schedule
- Tier 2: Injuries & Availability
- Baseline: Vegas closing lines
- Ensemble: 60/40 blend
- Output: Best straight bet + parlay builder

## Research Goal

Measure external factors' isolated contribution to prediction accuracy vs Vegas baseline.
