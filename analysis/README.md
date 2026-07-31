# Cribbage strategy analysis

Two questions, when you are **not the dealer (pone)**:

1. **What should you lead** in the pegging?
2. **Which two cards are safest to throw** to the opponent's crib?

## Files

| File | What it is |
|------|------------|
| `lead_pegging.py` | Simulates leads over many realistic deals → `lead_pegging.csv` |
| `crib_safety.py` | Exhaustive expected crib value per discard pair → `crib_safety.csv` |
| `js_tournament.js` | Headless smart-vs-greedy computer strength test (Node) |
| `plots.R` | Reproduces both graphs in R/ggplot2 (PNG output) |
| `lead_pegging.csv`, `crib_safety.csv` | The data, for your own analysis |
| `sample_game.json` | An example game for `analyze_game.py` |

The interactive view of all of this is the **Quarto dashboard**
(`../cribbage_dashboard.qmd`, rendered with `make dashboard`). It has the
crib-safety heatmaps with a perspective toggle (opponent's crib = minimise vs
your own = maximise), the lead chart, a discard advisor, and a game review.

## Regenerating the data

```bash
# Lead analysis. One shot:
python3 analysis/lead_pegging.py --deals 30000 --seed 1 --out analysis/lead_pegging.csv

# Or accumulate in chunks, then merge:
python3 analysis/lead_pegging.py --deals 8000 --seed 1 --raw analysis/lead_raw.jsonl
python3 analysis/lead_pegging.py --deals 8000 --seed 2 --raw analysis/lead_raw.jsonl
python3 analysis/lead_pegging.py --merge analysis/lead_raw.jsonl --out analysis/lead_pegging.csv

# Crib safety:
python3 analysis/crib_safety.py --workers 4 --out analysis/crib_safety.csv
```

## Plotting in R

```bash
Rscript analysis/plots.R  
```

## Key findings (greedy vs greedy)

- **Best leads: 3 and 4** (net ≈ −0.79). Low cards (A–4) can't be made into a
  fifteen by a single opposing card.
- **Worst lead: 5** (net ≈ −2.33): the opponent can answer with a T-K for 15.
- **Safest throws to their crib: K+10, K+9, Q+9** (~3.4 pts). High, non touching,
  off suit cards.
- **Most dangerous: a pair of fives**; 5+5 (≈9.0) is the single worst discard.

## Modeling notes

- "Net" = your pegging points − opponent's. Higher is better.
- Crib values assume the dealer's two cards and the starter are unknown
  (a defensive expectation). Real opponents throw strong cards to their own crib,
  so true give away is a bit higher; use these as a clean baseline.
- Both sides use the project's greedy strategy.
