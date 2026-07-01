# Fifteen-Two

A 2-player, 121-point cribbage engine with a **playable browser game**, an
**interactive analysis dashboard**, and a Python package underneath it all. You
can play against a genuinely strong AI, then review any game decision-by-decision
like a chess engine.

**▶ Play it / view the dashboard:** once GitHub Pages is enabled for this repo
(Settings → Pages → Source: GitHub Actions), the game and dashboard are served at
`https://<your-username>.github.io/<repo>/` — `cribbage_game.html` to play and
`cribbage_dashboard.html` for the analysis dashboard. Both are fully offline:
you can also just open `cribbage_game.html` in any browser.

### Highlights

- **Two AI levels.** *Easy* pegs greedily; *Hard* uses imperfect-information
  **expectimax** — it averages exact perfect-information minimax over many
  sampled opponent hands. The Hard AI beats the greedy baseline ~**57%** of
  games (significant over 650+ games; see `analysis/js_tournament.js`).
- **Game review.** Replay any deal: every discard and peg is graded against the
  exact best play (points lost), with the show broken down (fifteens / pairs /
  runs / flush / nobs), a pegboard, luck-vs-expected, and decision efficiency.
- **Round-trips with the game.** The game exports a CSV of every move; the
  dashboard imports it, lets you scroll deal-by-deal, and re-exports it.
- **One rulebook, three engines, zero drift.** The scoring/pegging/minimax logic
  is implemented in Python, in the dashboard, and in the game (each app ships
  self-contained). Tests assert all three stay byte-for-byte equivalent in
  behavior and that the crib-value table never desyncs (see
  `tests/test_engine_parity.py`).

## Layout

```
cribbage/
  cards.py      Card + deck primitives + parse_card/parse_hand
  scoring.py    hand (show) scoring + pegging scoring
  pegging.py    shared pegging engine (run_pegging)
  crib_table.py exact crib EV per rank pair (single source of truth)
  strategy.py   the greedy player (discard + pegging)
  strategy_smart.py  smart player (defensive one-ply pegging)
  game.py       full 121-point game engine
  lead_analysis.py  lead analyzer (analyze_lead)
  discard_advice.py discard advisor (analyze_discards)
  game_analysis.py  game accuracy analyzer (analyze_game) + minimax pegging
  tournament.py     head-to-head strategy match + Wilson CI (head_to_head)
simulate.py     CLI: summary JSON + optional CSV output
analyze_lead.py CLI: best card to lead to minimize opponent pegging
advise_discard.py CLI: best 2 cards to throw from a 6-card hand
analyze_game.py CLI: rate how accurately both players played a game
tournament.py   CLI: pit two strategies and report win-rate + CI
cribbage_game.html  playable browser game (Easy/Hard AI, stats, CSV export; offline)
cribbage_dashboard.qmd  Quarto analysis dashboard (Leads, Crib, Advisor, Game Review)
tests/
  test_cribbage.py     scoring edge cases, minimax, tournament, crib table
  test_properties.py   hypothesis invariants (score >= 0, crib flush rule, ...)
  test_js_parity.py    dashboard JS scorer == Python (via Node)
  test_engine_parity.py game JS engine == Python + crib-table drift guard (via Node)
analysis/
  sample_game.json   an example game you can analyze
  js_tournament.js   headless smart-vs-greedy AI strength test (Node)
.github/workflows/ci.yml     runs ruff + pytest on every push
.github/workflows/pages.yml  renders the dashboard + publishes the game to Pages
pyproject.toml  packaging, console scripts, ruff/pytest/mypy config
Makefile        make install / test / lint / data / dashboard
```

After `pip install -e .` the CLIs are also available as commands:
`cribbage-advise`, `cribbage-review`, `cribbage-lead`, `cribbage-simulate`,
`cribbage-tournament`.

## Quick start

```bash
# summary of 10,000 greedy-vs-greedy games
python simulate.py --games 10000

# reproducible run, dump per-game and per-deal CSVs for analysis
python simulate.py --games 5000 --seed 42 --games-csv games.csv --deals-csv deals.csv

# run the tests
python tests/test_cribbage.py        # or: python -m pytest -q
```

## Development

```bash
pip install -e ".[dev]"   # editable install + pytest, hypothesis, ruff
make test                 # pytest (unit + property-based + JS parity)
make lint                 # ruff
```

`import cribbage` then works from anywhere (no `sys.path` shims). CI
(`.github/workflows/ci.yml`) runs ruff and the full suite on every push. The
test suite includes a **JS↔Python parity check**: it extracts the dashboard's
`window.CribJS` scorer, runs it under Node, and asserts it matches
`cribbage.scoring.score_hand` on thousands of random hands — so the browser code
can't silently drift from the package.

## Strategy tournaments

The point of a baseline is to beat it. `head_to_head` plays two strategies over
many games and reports the win rate with a 95% confidence interval, so you can
tell a real improvement from noise.

```bash
python3 tournament.py --games 2000 --seed 0      # greedy vs greedy ~ 50%
```

```python
from cribbage import Player, head_to_head, smart_player
# smart_player adds defensive one-ply pegging; compare it to greedy:
result = head_to_head(smart_player(), Player(name="greedy"), games=5000, workers=8)
print(result.summary())   # win rate + 95% CI; flags if the edge clears 50%
```

`workers > 1` spreads the match across CPU cores (no change to how games play).
The bundled `smart_player` is roughly break-even with greedy so far — the harness
is here so you can build something that *provably* beats it.

## Play the game

`cribbage_game.html` is a self-contained, offline browser game: full deal →
discard → cut → pegging → show to 121. Just open the file in a browser (no
server, no build). It reuses the same scoring/pegging logic as the package
(validated by the parity tests).

- **Start screen** with a how-to-play tab and a coin flip for first deal.
- **AI difficulty:** *Easy* (greedy) or *Hard* (imperfect-information expectimax —
  exact minimax averaged over sampled opponent hands). Hard beats greedy ~57%.
- **Hints** (optional) surface the discard advisor's pick and the engine's play.
- **Victory screen** with points by source, luck vs expected, decision
  efficiency, and the best hand/crib of the game — then export every move as CSV.

Verify the Hard AI's edge yourself:

```bash
node analysis/js_tournament.js 300 30   # smart vs greedy, games + samples
```

The per-deal CSV (`--deals-csv`) is the richer dataset: one row per deal with
dealer, starter, pegging points, show points, crib points, and running totals.

## Lead analysis (which card to lead in the blind)

When you lead the pegging, which card minimizes the points you hand the
opponent? `analyze_lead.py` answers this "in the blind" — averaging over
opponent hands drawn from the cards you can't see.

```bash
python analyze_lead.py --hand "4H,5S,5D,JC"
python analyze_lead.py --hand "4H 5S 5D JC" --starter 9H --samples 5000 --seed 1
python analyze_lead.py --hand "A,2,3,4" --exhaustive
```

For each card it forces that lead, plays out the whole pegging phase (both sides
greedy afterward) many times against sampled opponent hands, and reports:

| column   | meaning                                              |
|----------|------------------------------------------------------|
| opp_pts  | expected pegging points the **opponent** scores (lower is better) |
| your_pts | expected pegging points **you** score                |
| net      | your_pts − opp_pts (higher is better)                |

Results are ranked by `opp_pts` ascending, so the top row is the lead that gives
the opponent the least. `--exhaustive` evaluates every possible opponent hand
(exact for the model, slower); otherwise it Monte-Carlos `--samples` hands per
lead. `--starter` only changes which cards count as unseen.

From code:

```python
from cribbage import parse_hand, analyze_lead
for r in analyze_lead(parse_hand("4H,5S,5D,JC"), samples=5000, seed=1):
    print(r.as_dict())
```

Caveat: opponent hands are sampled uniformly from unseen cards. Real opponents
keep stronger-than-random cards, so read this as a clean baseline, not a solved
answer. The opponent's responses use the same greedy pegging model as the rest
of the package.

## Discard advisor (what to throw from your 6)

Give it your six cards, whose crib it is, and the current scores; it ranks all
15 discards and recommends one, factoring in how early/late the game is and
whether you're ahead or behind.

```bash
# your crib, early game (scores default to 0-0 = pure expected value)
python advise_discard.py --hand "5H,5S,4D,6C,JH,KS" --crib mine

# opponent's crib, you're ahead and late -> plays safe + defensive
python advise_discard.py --hand "5H,5S,4D,6C,JH,KS" --crib theirs --my 105 --opp 80

# behind and late -> chases a higher ceiling
python advise_discard.py --hand "5H,5S,4D,6C,JH,KS" --crib mine --my 80 --opp 110

# force a stance, or compute the crib exactly (slower)
python advise_discard.py --hand "..." --crib mine --risk -0.5
python advise_discard.py --hand "..." --crib mine --exhaustive-crib
```

**Scoring model** (expected *show* points; the turn card is always factored in):

| column | meaning |
|--------|---------|
| hand   | exact expected show score of your kept 4, averaged over every turn card |
| crib→  | expected crib points from your 2 thrown cards, and who gets them (you/opp) |
| YOU    | points that go to you (hand, plus the crib if it's yours) |
| OPP    | points you hand the opponent (the crib, if it's theirs — else 0) |
| net    | YOU − OPP — the net swing in your favour for the deal |
| sd     | spread of that net over the turn card (the "variance") |
| ceil / floor | ~90th / 10th-percentile net (normal approx) |
| score  | the stage-adjusted ranking objective |

So on the **opponent's** crib the table makes the give-away explicit: a discard
might score you 9.4 but hand them 3.6, for a net of +5.8. On **your** crib the
crib points fold into YOU and OPP stays 0.

**Game stage** is read from the two scores (target 121): `urgency = leader/121`
and `gap = you − opponent`. The ranking objective is

```
score = total_ev + risk_weight · sd  −  defense_weight · crib   (defense: opp crib only)
```

- **Early game** → `risk_weight ≈ 0`, so it ranks by pure expected value.
- **Late & behind** → `risk_weight > 0`, rewarding high-ceiling (high-variance)
  discards to catch up.
- **Late & ahead** → `risk_weight < 0`, rewarding safe (low-variance) discards,
  plus a `defense_weight` that penalizes points handed to the opponent's crib.

Pass `--risk <float>` to override the automatic stance (negative = safer,
positive = bolder). The coefficients live at the top of `discard_advice.py`.

From code:

```python
from cribbage import parse_hand, analyze_discards
options, ctx = analyze_discards(parse_hand("5H,5S,4D,6C,JH,KS"),
                                is_dealer=True, my_score=80, opp_score=110)
best = options[0]
print(best.throw_str(), best.total_ev, best.total_sd)
```

Caveat (same as the crib analysis): the other two crib cards and the turn card
are treated as unknown and averaged over. Real opponents stack their own crib,
so own-crib values are a slightly conservative baseline.

## Game accuracy analyzer (engine-style review)

Like chess engine analysis, but for a whole cribbage game: feed in both players'
hands, discards, the cut, and the pegging plays, and it grades every decision
against the best option, reports the expected points lost on each, and turns that
into a 0-100 accuracy score per player.

```bash
# generate a demo greedy-vs-greedy game, save it, and analyze it
python3 analyze_game.py --demo --seed 3 --save analysis/sample_game.json

# analyze your own game file, showing only real mistakes
python3 analyze_game.py analysis/sample_game.json --min-loss 0.5
```

**How "best" is judged (info-aware — each player is graded only on what they
could know at the time):**

- **Discards** are scored on exact expected *show* points (kept hand ± crib,
  averaged over the unknown cut), with the crib value coming from the shared
  exact table (`cribbage/crib_table.py`) — the same numbers the advisor and
  dashboard use.
- **Pegging** (leads and pegs) is scored by **exact perfect-information
  minimax**: because a reviewed game gives us both hands, the rest of the play
  is a finite zero-sum game, solved exactly (instant with ≤8 cards). The loss is
  the net pegging given up versus optimal. Forced moves (0–1 legal cards) aren't
  graded. The cut is luck, so it's never graded.

Each decision's **loss** is the expected points given up versus the best move
(the objective number). Per player you also get a 0–100 **quality** index
(`100·exp(−avg_loss/2.5)` — a relative measure, *not* a win probability) and a
**blunder** count (loss ≥ 2). Markers in the move list: `!!` blunder, `?`
mistake (≥1), `~` inaccuracy (≥0.5).

**Game JSON schema:**

```json
{
  "players": ["Alice", "Bob"],
  "deals": [
    {
      "dealer": 0,
      "hands":    [["5H","5S","4D","6C","JH","KS"], ["...6..."]],
      "discards": [["JH","KS"], ["...2..."]],
      "cut": "9D",
      "play": [[1,"4D"],[0,"5H"], "...ordered [player, card]..."]
    }
  ]
}
```

`play` is optional (omit it and only discards are graded for that deal). See
`analysis/sample_game.json` for a complete example. From code:

```python
from cribbage import analyze_game, simulate_game_dict
reports, decisions = analyze_game(simulate_game_dict(seed=3))
for r in reports:
    print(r.name, round(r.accuracy(), 1), round(r.total_loss(), 2))
```

Note: discard grading scores *show* points only — the pegging potential of the
kept hand isn't folded into the discard number (a deliberate, documented
simplification). The dashboard's Game Review is a lighter client-side version
that uses greedy continuation for pegging "best"; the Python analyzer here is the
exact minimax one.

## Interactive dashboard (Quarto)

`cribbage_dashboard.qmd` ties everything together into one self-contained,
**offline** interactive HTML dashboard. The interactive tools all compute live
in the browser (shared card logic lives in `window.CribJS`), so the rendered file
needs no server and no CDN.

Pages:

- **Overview** — the rules of cribbage and what each page does.
- **Leads** — type your 4 pegging cards + the cut; it rates each card as a lead
  by expected pegging points for you and your opponent (samples opponent hands).
- **Crib Throws** — two grids, **Your Crib** (maximise) and **Opponent's Crib**
  (minimise), each with an explanations box.
- **Discard Advisor** — your 6-card hand + whose crib + the scores → a scrollable
  ranked list of all 15 discards (mirrors `advise_discard.py`).
- **Game Review** — enter one deal (both hands, discards, cut, pegging order) →
  play-by-play with each decision graded and an accuracy score per player.

Prerequisites: just [Quarto](https://quarto.org) — the document uses
`engine: markdown`, so no Python, R, or Jupyter is needed to render it. Render with:

```bash
quarto render cribbage_dashboard.qmd      # -> cribbage_dashboard.html
# or live-preview while editing:
quarto preview cribbage_dashboard.qmd
```

How it's structured (kept deliberately readable): the Overview page's "About"
card defines the data (`window.DASH`, the crib table) and the shared card/pegging
logic (`window.CribJS`) once; every other page is plain HTML + JavaScript in
`{=html}` blocks that read those globals. You can read the whole document top to
bottom. The crib numbers are inlined — regenerate them anytime with
`python3 analysis/crib_safety.py` and paste the matrix into the `window.DASH`
block.

Notes: the browser tools port the same scoring/pegging logic as the Python
package (hand values are exact). Two deliberate approximations match the CLIs:
the Discard Advisor's crib term uses the average crib-value table (the CLI does
exact per-suit sampling), and Game Review's pegging "best" assumes greedy
continuation with both hands known.

## The greedy strategy

**Discard.** For each of the 15 ways to throw two cards to the crib, the player
computes the *exact* expected show-score of the four kept cards, averaged over
every possible starter from the unseen cards. It then adds an expected-value
term for the two thrown cards (`+` if it's the player's own crib, `−` if the
opponent's) using a transparent heuristic crib-value table (`strategy.CRIB_EV`).
The discard maximizing this net EV is chosen.

**Pegging.** Among legal cards, the player plays the one scoring the most
immediate pegging points (15s, 31s, pairs, runs), with light, conventional
tie-breaking: avoid leaving the count at 5 or 21, mildly avoid dumping 5s, and
prefer lower cards otherwise. It never looks ahead beyond the current trick — it
is deliberately greedy.

This is a baseline, not an optimal solver. The kept-hand EV is exact; the crib
term and pegging are approximate. That's intentional — it gives you a clean,
fast reference player to measure other strategies (or your own analysis)
against.

## Rules implemented

Standard 2-player cribbage to 121: 6 cards dealt, 2 to the crib each, starter
cut (Jack = 2 for the dealer's heels), pegging with go/last-card points, then
the show counted pone → dealer → crib. Skunk (loser < 91) and double-skunk
(loser < 61) are flagged on each result. Scoring stops the instant a player
reaches 121.

## Plugging in your own strategy

A `Player` just holds two callables:

```python
from cribbage import Game, Player

def my_discard(hand, is_dealer):
    ...           # return (keep_4_cards, throw_2_cards)

def my_play(hand, pile, count, rng=None):
    ...           # return a Card to play, or None for "go"

p0 = Player(discard_fn=my_discard, play_fn=my_play, name="mine")
p1 = Player(name="greedy")          # default greedy
result = Game(players=(p0, p1)).play()
print(result.final_scores, result.winner)
```

> Note: this code was written but not executed in the environment it was
> generated in (the sandbox shell was unavailable). Run the test suite first —
> it covers the tricky scoring cases (29 hand, nobs, double runs, flush vs crib
> flush, pegging runs/pairs/31).
