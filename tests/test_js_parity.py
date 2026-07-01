"""Parity guard: the dashboard's window.CribJS scoreHand must match Python's
score_hand (extracted from the .qmd and run under Node). Skipped without Node."""

import os
import random
import shutil
import subprocess
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cribbage.cards import make_deck, parse_card  # noqa: E402
from cribbage.scoring import score_hand  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QMD = os.path.join(ROOT, "cribbage_dashboard.qmd")


def _extract_cribjs(text: str) -> str:
    """Pull the `window.CribJS = (function () { ... })();` block out of the qmd."""
    start = text.index("window.CribJS = (function")
    end = text.index("})();", start) + len("})();")
    return text[start:end]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_js_scorehand_matches_python():
    cribjs = _extract_cribjs(open(QMD).read())

    deck = make_deck()
    rng = random.Random(12345)
    hands = [[str(c) for c in rng.sample(deck, 5)] for _ in range(2000)]

    py = [score_hand([parse_card(s) for s in h[:4]], parse_card(h[4]), False)
          for h in hands]

    harness = "var window={};\n" + cribjs + """
const fs = require('fs');
const hands = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const J = window.CribJS;
const out = hands.map(h => {
  const c = h.map(J.parseCard);
  return J.scoreHand(c.slice(0, 4), c[4], false);
});
process.stdout.write(JSON.stringify(out));
"""
    with tempfile.TemporaryDirectory() as d:
        js_path = os.path.join(d, "harness.js")
        hands_path = os.path.join(d, "hands.json")
        with open(js_path, "w") as f:
            f.write(harness)
        with open(hands_path, "w") as f:
            import json
            json.dump(hands, f)
        out = subprocess.run(["node", js_path, hands_path],
                             capture_output=True, text=True, check=True)
        import json
        js = json.loads(out.stdout)

    assert js == py, "JS scoreHand drifted from Python score_hand"
