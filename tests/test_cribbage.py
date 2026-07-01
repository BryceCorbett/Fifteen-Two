"""Correctness tests. Run with `python -m pytest -q` or `python tests/test_cribbage.py`."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cribbage import strategy
from cribbage.cards import Card, parse_card, parse_hand
from cribbage.crib_table import crib_value
from cribbage.discard_advice import _risk_from_scores, analyze_discards
from cribbage.game_analysis import _peg_minimax, analyze_game, parse_game, simulate_game_dict
from cribbage.lead_analysis import analyze_lead
from cribbage.pegging import run_pegging
from cribbage.scoring import heels_points, pegging_points, score_hand
from cribbage.tournament import head_to_head, wilson_interval


def C(rank, suit="S"):
    return Card(rank, suit)


def test_perfect_29():
    # 5,5,5,J + starter 5 (J matches for nobs) = the best possible hand, 29
    hand = [Card(5, "H"), Card(5, "D"), Card(5, "C"), Card(11, "S")]
    assert score_hand(hand, Card(5, "S")) == 29


def test_his_nobs():
    hand = [Card(11, "H"), Card(3, "S"), Card(7, "D"), Card(13, "C")]
    assert score_hand(hand, Card(9, "H")) == 1   # nobs only


def test_double_run_with_pair():
    # 4,5,5,6 + 7: two runs of 4 (8) + pair of 5s (2) + two fifteens (4)
    hand = [Card(4), Card(5), Card(5, "H"), Card(6)]
    assert score_hand(hand, Card(7)) == 8 + 2 + 4


def test_four_card_flush_hand_not_crib():
    hand = [Card(6, "H"), Card(8, "H"), Card(12, "H"), Card(13, "H")]
    assert score_hand(hand, Card(2, "S")) == 4           # 4-card flush in hand
    assert score_hand(hand, Card(2, "S"), is_crib=True) == 0   # not allowed in crib


def test_five_card_flush():
    hand = [Card(6, "H"), Card(8, "H"), Card(12, "H"), Card(13, "H")]
    assert score_hand(hand, Card(2, "H")) == 5
    assert score_hand(hand, Card(2, "H"), is_crib=True) == 5   # 5-card flush ok in crib


def test_pair_and_fifteens():
    # 7,8,7,8: two pairs (4) + fifteens 7+8 four ways (8)
    hand = [Card(7), Card(8), Card(7, "H"), Card(8, "H")]
    assert score_hand(hand) == 4 + 8


def test_heels():
    assert heels_points(Card(11, "S")) == 2
    assert heels_points(Card(5, "S")) == 0


def test_pegging_fifteen():
    assert pegging_points([Card(7), Card(8)], 15) == 2


def test_pegging_thirtyone():
    # Ace breaks the run of tens, so only the 31 scores
    assert pegging_points([Card(10), Card(10, "H"), Card(10, "D"), Card(1)], 31) == 2
    # trip tens at the tail reaching 31: pair royal (6) + 31 (2)
    assert pegging_points([Card(1), Card(10), Card(10, "H"), Card(10, "D")], 31) == 6 + 2


def test_pegging_pair_and_run():
    assert pegging_points([Card(4), Card(5), Card(6)], 15) == 3 + 2       # run of 3 + fifteen
    assert pegging_points([Card(9), Card(3), Card(3, "H")], 15) == 2 + 2  # pair + fifteen


def test_pegging_run_unordered():
    assert pegging_points([Card(5), Card(7), Card(6)], 18) == 3   # 5,7,6 is still a run of 3


def test_discard_returns_4_and_2():
    hand = [Card(5), Card(5, "H"), Card(4), Card(6), Card(11), Card(10)]
    keep, throw = strategy.choose_discard(hand, is_dealer=True)
    assert len(keep) == 4 and len(throw) == 2
    assert set(keep) | set(throw) == set(hand)


def test_play_returns_legal():
    hand = [Card(10), Card(10, "H")]
    assert strategy.choose_play(hand, pile=[Card(10, "D")], count=25) is None   # both tens bust -> go
    assert strategy.choose_play(hand, pile=[], count=0) in hand


def test_parse_card():
    assert parse_card("5H") == Card(5, "H")
    assert parse_card("AS") == Card(1, "S")
    assert parse_card("TD") == Card(10, "D")
    assert parse_card("10d") == Card(10, "D")
    assert parse_card("Jc") == Card(11, "C")
    assert parse_card("KS") == Card(13, "S")


def test_parse_hand():
    h = parse_hand("4H,5S,5D,JC")
    assert h == [Card(4, "H"), Card(5, "S"), Card(5, "D"), Card(11, "C")]
    assert parse_hand("4H 5S 5D JC") == h


def test_run_pegging_simple_totals():
    leader = [Card(5, "S"), Card(5, "H")]
    opp = [Card(6, "S"), Card(6, "H")]
    peg = run_pegging([leader, opp], leader=0,
                      play_fns=[strategy.choose_play, strategy.choose_play],
                      forced_first=Card(5, "S"))
    assert isinstance(peg, list) and len(peg) == 2
    assert peg[0] >= 0 and peg[1] >= 0
    assert peg[0] + peg[1] >= 1   # someone gets the last-card point


def test_analyze_lead_runs_and_ranks():
    hand = [Card(4, "H"), Card(5, "S"), Card(5, "D"), Card(11, "C")]
    results = analyze_lead(hand, samples=200, seed=1)
    assert len(results) == 4
    opp = [r.opp_pts for r in results]
    assert opp == sorted(opp)
    assert results[0].lead.rank != 5   # a 5 lead hands opp easy fifteens


def test_advisor_structure():
    hand = [Card(5, "H"), Card(5, "S"), Card(4, "D"), Card(6, "C"), Card(11, "H"), Card(13, "S")]
    options, ctx = analyze_discards(hand, is_dealer=True, samples=300, seed=1)
    assert len(options) == 15
    for o in options:
        assert len(o.keep) == 4 and len(o.throw) == 2
        assert set(o.keep) | set(o.throw) == set(hand)
    scores = [o.adj_score for o in options]
    assert scores == sorted(scores, reverse=True)


def test_advisor_crib_sign():
    # your crib adds crib value; opponent's crib subtracts it
    hand = [Card(5, "H"), Card(5, "S"), Card(4, "D"), Card(6, "C"), Card(11, "H"), Card(13, "S")]
    mine, _ = analyze_discards(hand, is_dealer=True, samples=400, seed=1)
    theirs, _ = analyze_discards(hand, is_dealer=False, samples=400, seed=1)
    for o in mine:
        assert o.total_ev >= o.hand_ev - 1e-9
        assert o.your_ev == o.hand_ev + o.crib_ev
        assert o.opp_ev == 0.0
        assert abs(o.total_ev - (o.your_ev - o.opp_ev)) < 1e-9
    for o in theirs:
        assert o.total_ev <= o.hand_ev + 1e-9
        assert o.your_ev == o.hand_ev
        assert o.opp_ev == o.crib_ev
        assert abs(o.total_ev - (o.your_ev - o.opp_ev)) < 1e-9


def test_advisor_five_five_best_crib_throw():
    hand = [Card(5, "H"), Card(5, "S"), Card(4, "D"), Card(6, "C"), Card(11, "H"), Card(13, "S")]
    options, _ = analyze_discards(hand, is_dealer=True, samples=3000, seed=1)
    by_crib = max(options, key=lambda o: o.crib_ev)
    assert {c.rank for c in by_crib.throw} == {5}


def test_risk_from_scores_directions():
    _, _, risk_even_early, _ = _risk_from_scores(10, 10)
    _, _, risk_behind_late, _ = _risk_from_scores(80, 115)
    _, _, risk_ahead_late, def_ahead_late = _risk_from_scores(115, 80)
    assert abs(risk_even_early) < 0.05
    assert risk_behind_late > 0.1     # behind & late -> aggressive
    assert risk_ahead_late < -0.1     # ahead & late -> safe
    assert def_ahead_late > 0.0


def _one_deal_game(throw0):
    return {
        "players": ["A", "B"],
        "deals": [{
            "dealer": 0,
            "hands": [["5H", "5S", "4D", "6C", "JH", "KS"],
                      ["2C", "3D", "7H", "8S", "9C", "QD"]],
            "discards": [throw0, ["9C", "QD"]],
            "cut": "AS",
            "play": [],
        }],
    }


def test_analyzer_discard_loss():
    good, _ = analyze_game(_one_deal_game(["JH", "KS"]), discard_samples=1500, seed=1)
    bad, _ = analyze_game(_one_deal_game(["5H", "5S"]), discard_samples=1500, seed=1)
    assert good[0].decisions[0].loss == 0.0    # JH,KS is the best throw
    assert bad[0].decisions[0].loss > 1.0      # throwing the 5s gives up real points


def test_analyzer_accuracy_bounds():
    game = simulate_game_dict(seed=5)
    reports, decisions = analyze_game(game, discard_samples=600, peg_samples=40, seed=1)
    for r in reports:
        assert 0.0 <= r.accuracy() <= 100.0
        assert r.total_loss() >= 0.0
    assert all(d.loss >= -1e-9 for d in decisions)
    assert len(decisions) > 0


def test_analyzer_rejects_bad_input():
    bad = _one_deal_game(["AH", "KS"])   # AH isn't in player 0's hand
    try:
        parse_game(bad)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_crib_table_symmetric():
    for r1 in range(1, 14):
        for r2 in range(1, 14):
            assert crib_value(r1, r2) == crib_value(r2, r1)


def test_strategy_uses_exact_crib_table():
    assert strategy.CRIB_EV[(5, 5)] == crib_value(5, 5)
    assert crib_value(5, 5) == max(crib_value(a, b) for a in range(1, 14) for b in range(1, 14))


def test_peg_minimax_tiny():
    # P0 leads 4 (0); P1 plays 4 -> pair (2) + last card (1) = 3. Net P0-P1 = -3.
    assert _peg_minimax([Card(4, "S")], [Card(4, "H")], 0, [], 0, None, {}) == -3


def test_peg_minimax_mover_prefers_more():
    val = _peg_minimax([Card(7, "S"), Card(8, "H")], [Card(2, "D"), Card(3, "C")],
                       0, [], 0, None, {})
    assert isinstance(val, (int, float))


def test_wilson_interval():
    lo, hi = wilson_interval(20, 40)
    assert 0.0 <= lo < 0.5 < hi <= 1.0


def test_tournament_smoke():
    r = head_to_head(games=20, seed=0)
    assert r.wins_a + r.wins_b == 20
    lo, hi = r.ci_a
    assert lo <= r.win_rate_a <= hi


def test_smart_play_is_legal():
    from cribbage.strategy_smart import smart_play
    hand = [Card(10), Card(10, "H")]
    assert smart_play(hand, pile=[Card(10, "D")], count=25) is None
    assert smart_play(hand, pile=[], count=0) in hand


def _run_all():
    fns = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print(f"  ok  {fn.__name__}")
    print(f"\n{len(fns)} tests passed")


if __name__ == "__main__":
    _run_all()
