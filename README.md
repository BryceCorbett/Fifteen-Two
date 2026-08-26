# Fifteen-Two

A 2-player, 121-point playable browser game with an interactive analysis dashboard. Play against a
strong computer opponent, then review any game play-by-play, like a
chess engine.

**▶ Live:** https://bryce-corbett.github.io/Fifteen-Two/
&nbsp;·&nbsp; [Play the game](https://bryce-corbett.github.io/Fifteen-Two/cribbage_game.html)
&nbsp;·&nbsp; [Analysis dashboard](https://bryce-corbett.github.io/Fifteen-Two/cribbage_dashboard.html)

## Browser Game

Open [the game](https://bryce-corbett.github.io/Fifteen-Two/cribbage_game.html)
(or the `cribbage_game.html` file) and play. 

- **Choose your opponent.** *Easy* pegs greedily; *Hard* plans ahead (sampled
  minimax). Then press
  **Flip coin & start**. The coin flip decides whose crib comes first.
- **Play a hand.** Discard two cards to the crib, peg out the play, then count
  the hands. Press **How to play** at the top for the rules any time.
- **Everything is saved.** Your record and every game stay in your browser. If you left a game unfinished, a
  **Resume game** button appears on the start screen.
- **Game Review.** Finished a game? Press *See my stats* to open the dashboard and review how you played.

## Dashboard

The [analysis dashboard](https://bryce-corbett.github.io/Fifteen-Two/cribbage_dashboard.html)
allows you to review games, get advice on what to lead, and see your match history and stats. On the live site it reads your saved games
automatically; if you open the files locally instead, use **Export all to
dashboard** in the game to save a file, then load it in *Career Stats*.

- **Leads.** Expected pegging points for every opening lead, so you can see
  which cards are the best to lead for a given hand.
- **Crib Throws.** Heat maps of how much each pair of discards is worth to a
  crib.
- **Discard Advisor.** Type in your six cards and it will tell you what two cards to
  throw to optimize your expected points.
- **Play By Play.** Replay a single deal decision by decision, each discard and
  peg graded against the best play.
- **Single Game Stats.** Drop one game's CSV for a full breakdown: points by
  source, luck on the cut, decision efficiency, biggest mistakes, and the best hands during the game.
- **Career Stats.** Your numbers across every game you've played.

## Quick start (developers)

```bash
pip install -e ".[dev]"     # install + dev tools
pytest -q                   # run the tests
python simulate.py --games 10000          # greedy-vs-greedy stats
python advise_discard.py --hand "5H,5S,4D,6C,JH,KS" --crib mine   # best discard
quarto render cribbage_dashboard.qmd      # build the dashboard (needs Quarto)
```

Open `cribbage_game.html` in any browser to play. No server, no build.

## Layout

```
cribbage/              the engine (cards, scoring, pegging, strategy, analysis)
cribbage_game.html     the playable browser game
cribbage_dashboard.qmd the Quarto analysis dashboard
analysis/              data-generation scripts + the computer strength test
tests/                 pytest suite incl. cross-engine parity checks
*.py                   CLIs (simulate, advise_discard, analyze_lead, analyze_game, tournament)
```

MIT licensed.
