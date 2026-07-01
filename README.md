# Fifteen-Two

A 2-player, 121-point **cribbage engine** with a playable browser game, an
interactive analysis dashboard, and a tested Python package underneath. Play a
strong AI, then review any game decision-by-decision like a chess engine.

**▶ Live:** https://brycecorbett.github.io/Fifteen-Two/
&nbsp;·&nbsp; [Play the game](https://brycecorbett.github.io/Fifteen-Two/cribbage_game.html)
&nbsp;·&nbsp; [Analysis dashboard](https://brycecorbett.github.io/Fifteen-Two/cribbage_dashboard.html)

## Highlights

- **Two AI levels** — *Easy* pegs greedily; *Hard* uses imperfect-information
  expectimax (exact minimax averaged over sampled opponent hands) and beats the
  greedy baseline ~57% of games.
- **Game review** — every discard and peg graded against the best play, with a
  play-by-play, the show broken down, a pegboard, and a running score.
- **Round-trips** — the game exports a CSV of every move; the dashboard imports
  it, scrolls deal-by-deal, and re-exports it.
- **One rulebook, three engines, zero drift** — the scoring/pegging logic lives
  in Python, the dashboard, and the game (each self-contained); tests assert all
  three agree exactly.

## Quick start

```bash
pip install -e ".[dev]"     # install + dev tools
pytest -q                   # run the tests
python simulate.py --games 10000          # greedy-vs-greedy stats
python advise_discard.py --hand "5H,5S,4D,6C,JH,KS" --crib mine   # best discard
quarto render cribbage_dashboard.qmd      # build the dashboard (needs Quarto)
```

Open `cribbage_game.html` in any browser to play — no server, no build.

## Layout

```
cribbage/              the engine (cards, scoring, pegging, strategy, analysis)
cribbage_game.html     the playable browser game
cribbage_dashboard.qmd the Quarto analysis dashboard
analysis/              data-generation scripts + the AI strength test
tests/                 pytest suite incl. cross-engine parity checks
*.py                   CLIs (simulate, advise_discard, analyze_lead, analyze_game, tournament)
```

MIT licensed.
