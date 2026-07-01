"""Cross-engine parity + data-drift guards. The scoring/pegging logic exists in
three self-contained copies (Python, dashboard JS, game JS); these tests assert
they never disagree — crib table (Python == CSV == both JS literals) and
scoreHand/pegPoints/pegMinimax (game JS == Python via Node)."""

from __future__ import annotations

import json
import os
import random
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cribbage import crib_table  # noqa: E402
from cribbage.cards import parse_card  # noqa: E402
from cribbage.game_analysis import _peg_minimax  # noqa: E402
from cribbage.scoring import pegging_points, score_hand  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = os.path.join(ROOT, "cribbage_game.html")
QMD = os.path.join(ROOT, "cribbage_dashboard.qmd")
CSV = os.path.join(ROOT, "analysis", "crib_safety.csv")

RANKS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
SUITS = ["S", "H", "D", "C"]
DECK = [r + s for s in SUITS for r in RANKS]


# --------------------------------------------------------------------------
# Crib-table drift (pure Python; no Node needed)
# --------------------------------------------------------------------------

def _first_matrix(text: str, anchor: str):
    """Parse the first 13x13 numeric matrix appearing after `anchor`."""
    start = text.index(anchor)
    nums = re.findall(r"-?\d+\.\d+", text[start:start + 2000])
    vals = [float(x) for x in nums[:169]]
    assert len(vals) == 169, "expected a 13x13 matrix"
    return [vals[i * 13:(i + 1) * 13] for i in range(13)]


def _csv_matrix():
    import csv as _csv
    grid = [[0.0] * 13 for _ in range(13)]
    with open(CSV) as f:
        for row in _csv.DictReader(f):
            grid[int(row["r1"]) - 1][int(row["r2"]) - 1] = float(row["crib_pts"])
    return grid


def test_crib_table_matches_csv():
    csvm = _csv_matrix()
    for r1 in range(1, 14):
        for r2 in range(1, 14):
            assert round(crib_table.crib_value(r1, r2), 2) == round(csvm[r1 - 1][r2 - 1], 2), \
                f"Python crib_table vs CSV mismatch at {r1},{r2}"


def test_game_and_dashboard_crib_literals_match_python():
    game_m = _first_matrix(open(GAME).read(), "const CRIB = [")
    dash_m = _first_matrix(open(QMD).read(), "crib: [")
    for r1 in range(13):
        for r2 in range(13):
            exact = round(crib_table.crib_value(r1 + 1, r2 + 1), 2)
            assert round(game_m[r1][r2], 2) == exact, f"game CRIB drift at {r1},{r2}"
            assert round(dash_m[r1][r2], 2) == exact, f"dashboard crib drift at {r1},{r2}"


# --------------------------------------------------------------------------
# JS <-> Python engine parity for the GAME (needs Node)
# --------------------------------------------------------------------------

_HARNESS = r"""
const fs = require("fs");
const html = fs.readFileSync(process.argv[2], "utf8");
const code = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const m = { exports: {} };
new Function("module", "exports", "document", code)(m, m.exports, undefined);
const E = m.exports;
const RF = {A:1,"2":2,"3":3,"4":4,"5":5,"6":6,"7":7,"8":8,"9":9,"10":10,J:11,Q:12,K:13};
const pc = t => { const s = t.slice(-1), r = RF[t.slice(0, -1)]; return { rank: r, suit: s, id: r + s }; };
const cases = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const out = { score: [], peg: [], mm: [] };
for (const c of cases.score) out.score.push(E.scoreHand(c.h.map(pc), pc(c.st), c.crib));
for (const c of cases.peg) out.peg.push(E.pegPoints(c.pile.map(pc), c.count));
for (const c of cases.mm) out.mm.push(E.pegMinimax(c.r0.map(pc), c.r1.map(pc), c.turn, c.pile.map(pc), c.count, c.last, {}));
process.stdout.write(JSON.stringify(out));
"""


def _value(tok):
    r = tok[:-1]
    if r == "A":
        return 1
    if r in ("J", "Q", "K", "10"):
        return 10
    return int(r)


@pytest.mark.skipif(not shutil.which("node"), reason="node not available")
def test_game_engine_matches_python(tmp_path):
    rng = random.Random(7)
    score, peg, mm = [], [], []

    for _ in range(600):                       # scoreHand
        cards = rng.sample(DECK, 5)
        score.append({"h": cards[:4], "st": cards[4], "crib": rng.random() < 0.5})

    for _ in range(400):                       # pegPoints
        n = rng.randint(1, 5)
        pile = rng.sample(DECK, n)
        cnt = sum(_value(t) for t in pile)
        if cnt > 31:
            continue
        peg.append({"pile": pile, "count": cnt})

    for _ in range(250):                       # pegMinimax
        k0, k1 = rng.randint(1, 3), rng.randint(1, 3)
        pool = rng.sample(DECK, k0 + k1)
        r0, r1 = pool[:k0], pool[k0:]
        mm.append({"r0": r0, "r1": r1, "turn": rng.randint(0, 1),
                   "pile": [], "count": 0, "last": None})

    cases = {"score": score, "peg": peg, "mm": mm}
    cf = tmp_path / "cases.json"
    cf.write_text(json.dumps(cases))
    hf = tmp_path / "harness.js"
    hf.write_text(_HARNESS)

    res = subprocess.run(["node", str(hf), GAME, str(cf)],
                         capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
    js = json.loads(res.stdout)

    for c, got in zip(score, js["score"]):
        exp = score_hand([parse_card(t) for t in c["h"]], parse_card(c["st"]), c["crib"])
        assert got == exp, f"scoreHand mismatch {c}: js={got} py={exp}"

    for c, got in zip(peg, js["peg"]):
        exp = pegging_points([parse_card(t) for t in c["pile"]], c["count"])
        assert got == exp, f"pegPoints mismatch {c}: js={got} py={exp}"

    for c, got in zip(mm, js["mm"]):
        exp = _peg_minimax([parse_card(t) for t in c["r0"]],
                           [parse_card(t) for t in c["r1"]],
                           c["turn"], [], c["count"], c["last"], {})
        assert abs(got - exp) < 1e-9, f"pegMinimax mismatch {c}: js={got} py={exp}"
