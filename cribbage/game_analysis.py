"""Grade how well each player played a game, decision by decision.

Given a full played game (both hands, discards, cut, ordered plays), each
decision is compared to the best option and the expected points lost recorded.
Discards are graded on exact expected show value (+/- the crib). Pegging is
graded by exact perfect-information minimax over both known hands (a review sees
both hands, so the rest of the play is a solvable zero-sum game); forced moves
aren't graded. The cut is luck, so it's never scored."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from . import strategy
from .cards import Card, parse_card, shuffled_deck
from .discard_advice import analyze_discards
from .pegging import run_pegging
from .scoring import heels_points, pegging_points, score_hand

_ACC_SCALE = 2.5   # bigger = more forgiving accuracy curve
_BLUNDER = 2.0     # a decision losing >= this many expected points is a "blunder"


@dataclass
class DealInput:
    dealer: int
    hands: List[List[Card]]
    discards: List[List[Card]]
    cut: Card
    play: List[Tuple[int, Card]]   # ordered (player, card); may be empty


@dataclass
class Decision:
    deal: int
    player: int
    phase: str          # "discard" or "pegging"
    chosen: str
    best: str
    chosen_ev: float
    best_ev: float
    loss: float         # best_ev - chosen_ev, >= 0
    detail: str = ""


@dataclass
class PlayerReport:
    name: str
    decisions: List[Decision] = field(default_factory=list)

    def _subset(self, phase=None):
        return [d for d in self.decisions if phase is None or d.phase == phase]

    def total_loss(self, phase=None) -> float:
        return sum(d.loss for d in self._subset(phase))

    def n(self, phase=None) -> int:
        return len(self._subset(phase))

    def avg_loss(self, phase=None) -> float:
        n = self.n(phase)
        return self.total_loss(phase) / n if n else 0.0

    def accuracy(self) -> float:
        # 0-100 relative quality index (not a win probability); compare to each other
        return 100.0 * math.exp(-self.avg_loss() / _ACC_SCALE)

    def blunders(self) -> List[Decision]:
        return [d for d in self.decisions if d.loss >= _BLUNDER]


def _cards(tokens) -> List[Card]:
    return [parse_card(t) for t in tokens]


def parse_game(data: dict) -> Tuple[List[str], List[DealInput]]:
    """Turn the JSON dict into (player_names, [DealInput]). Validates as it goes."""
    names = data.get("players", ["Player 0", "Player 1"])
    deals: List[DealInput] = []
    for di, d in enumerate(data["deals"]):
        dealer = int(d["dealer"])
        hands = [_cards(d["hands"][0]), _cards(d["hands"][1])]
        discards = [_cards(d["discards"][0]), _cards(d["discards"][1])]
        cut = parse_card(d["cut"])
        play = [(int(p), parse_card(c)) for p, c in d.get("play", [])]

        seen = set()
        for p in (0, 1):
            if len(hands[p]) != 6:
                raise ValueError(f"deal {di}: player {p} must have 6 cards")
            if len(discards[p]) != 2 or any(c not in hands[p] for c in discards[p]):
                raise ValueError(
                    f"deal {di}: player {p} discards must be 2 cards from their hand")
            for c in hands[p]:
                if c in seen:
                    raise ValueError(f"deal {di}: duplicate card {c}")
                seen.add(c)
        if cut in seen:
            raise ValueError(f"deal {di}: cut {cut} duplicates a dealt card")
        kept = [[c for c in hands[p] if c not in discards[p]] for p in (0, 1)]
        used = [set(), set()]
        for p, c in play:
            if c not in kept[p] or c in used[p]:
                raise ValueError(
                    f"deal {di}: illegal play {Card.__str__(c)} by player {p}")
            used[p].add(c)

        deals.append(DealInput(dealer=dealer, hands=hands, discards=discards,
                               cut=cut, play=play))
    return names, deals


# Perfect-information pegging minimax: value = optimal net pegging (P0 - P1),
# P0 maximising, P1 minimising. <=8 cards, memoised, so it's instant.

def _peg_children(rem0, rem1, turn, pile, count, memo):
    """For each legal card the mover can play, return (card, resulting net)."""
    opp = 1 - turn
    mover = rem0 if turn == 0 else rem1
    out = []
    for c in [x for x in mover if count + x.value <= 31]:
        pts = pegging_points(pile + [c], count + c.value)
        signed = pts if turn == 0 else -pts  # net is always player0 - player1
        if turn == 0:
            n0, n1 = [x for x in rem0 if x != c], rem1
        else:
            n0, n1 = rem0, [x for x in rem1 if x != c]
        nc = count + c.value
        if nc == 31:
            sub = signed + _peg_minimax(n0, n1, opp, [], 0, None, memo)
        elif not n0 and not n1:  # that was the last card -> +1 to the mover
            sub = signed + (1 if turn == 0 else -1)
        else:
            sub = signed + _peg_minimax(n0, n1, opp,
                                        pile + [c], nc, turn, memo)
        out.append((c, sub))
    return out


def _peg_minimax(rem0, rem1, turn, pile, count, last, memo) -> float:
    """Optimal net pegging (player0 - player1) from this state under best play."""
    if not rem0 and not rem1:
        return 0.0
    key = (frozenset(rem0), frozenset(rem1), tuple(
        x.rank for x in pile), count, turn, last)
    if key in memo:
        return memo[key]
    opp = 1 - turn
    mover = rem0 if turn == 0 else rem1
    legal = [x for x in mover if count + x.value <= 31]
    if not legal:
        other = rem1 if turn == 0 else rem0
        opp_legal = [x for x in other if count + x.value <= 31]
        if not opp_legal:
            net = 0.0
            if last is not None and count != 31:
                net += 1 if last == 0 else -1
            nxt = (1 - last) if last is not None else opp
            val = net + _peg_minimax(rem0, rem1, nxt, [], 0, None, memo)
        else:
            val = _peg_minimax(rem0, rem1, opp, pile, count, last, memo)
        memo[key] = val
        return val
    nets = [v for _, v in _peg_children(rem0, rem1, turn, pile, count, memo)]
    val = max(nets) if turn == 0 else min(nets)
    memo[key] = val
    return val


def _grade_discard(di, deal: DealInput, player: int, samples: int, seed: int) -> Decision:
    """Compare the discard played to the best by expected show points."""
    options, _ = analyze_discards(
        deal.hands[player], is_dealer=(player == deal.dealer),
        samples=samples, seed=seed)
    thrown = set(deal.discards[player])
    chosen = next(o for o in options if set(o.throw) == thrown)
    best = max(options, key=lambda o: o.total_ev)
    return Decision(
        deal=di, player=player, phase="discard",
        chosen=chosen.throw_str(), best=best.throw_str(),
        chosen_ev=chosen.total_ev, best_ev=best.total_ev,
        loss=max(best.total_ev - chosen.total_ev, 0.0),
        detail=f"keep {chosen.keep_str()}",
    )


def _grade_pegging(di, deal: DealInput) -> List[Decision]:
    """Replay the recorded pegging and grade each genuine (>=2 legal) choice
    against the perfect-information minimax best play."""
    if not deal.play:
        return []
    kept = [[c for c in deal.hands[p] if c not in deal.discards[p]]
            for p in (0, 1)]
    rem = [list(kept[0]), list(kept[1])]
    turn = 1 - deal.dealer
    pile: List[Card] = []
    count = 0
    last_to_play: Optional[int] = None
    idx = 0
    decisions: List[Decision] = []

    while rem[0] or rem[1]:
        opp = 1 - turn
        cur_legal = [c for c in rem[turn] if count + c.value <= 31]
        if cur_legal:
            p, card = deal.play[idx]
            if p != turn:
                raise ValueError(
                    f"deal {di}: play order expected player {turn}, got {p}")
            if len(cur_legal) >= 2:
                decisions.append(_grade_one_play(
                    di, turn, rem, pile, count, card))
            rem[turn].remove(card)
            pile.append(card)
            count += card.value
            last_to_play = turn
            idx += 1
            if count == 31:
                pile, count, last_to_play = [], 0, None
                turn = opp
            elif not (rem[0] or rem[1]):
                break
            else:
                turn = opp
        else:
            opp_legal = [c for c in rem[opp] if count + c.value <= 31]
            if not opp_legal:
                turn = (1 - last_to_play) if last_to_play is not None else opp
                pile, count, last_to_play = [], 0, None
            else:
                turn = opp
    return decisions


def _grade_one_play(di, player, rem, pile, count, actual_card) -> Decision:
    """Grade one pegging choice by exact minimax over both known hands."""
    memo: dict = {}
    children = _peg_children(rem[0], rem[1], player, list(pile), count, memo)
    sign = 1 if player == 0 else -1

    vals = {c: sign * net for c, net in children}
    best_card = max(vals, key=vals.get)
    best_ev = vals[best_card]
    chosen_ev = vals[actual_card]
    return Decision(
        deal=di, player=player, phase="pegging",
        chosen=str(actual_card), best=str(best_card),
        chosen_ev=chosen_ev, best_ev=best_ev,
        loss=max(best_ev - chosen_ev, 0.0),
        detail=f"count {count}",
    )


def analyze_game(data: dict, discard_samples: int = 3000, peg_samples: int = 200,
                 seed: int = 1) -> Tuple[List[PlayerReport], List[Decision]]:
    """Analyze a whole game. Returns (per-player reports, all decisions in order).

    Discards are graded on exact expected show value; pegging is graded by exact
    perfect-information minimax over both hands. `peg_samples` is accepted for
    backwards compatibility but no longer used (pegging is solved exactly).
    """
    names, deals = parse_game(data)
    reports = [PlayerReport(name=names[0]), PlayerReport(name=names[1])]
    all_decisions: List[Decision] = []

    for di, deal in enumerate(deals):
        for p in (0, 1):
            d = _grade_discard(di, deal, p, discard_samples, seed)
            reports[p].decisions.append(d)
            all_decisions.append(d)
        for d in _grade_pegging(di, deal):
            reports[d.player].decisions.append(d)
            all_decisions.append(d)

    return reports, all_decisions


def simulate_game_dict(seed: int = 0, names=("Greedy A", "Greedy B")) -> dict:
    """Play a full greedy-vs-greedy game and return it as an analyzable dict."""
    rng = random.Random(seed)
    scores = [0, 0]
    dealer = rng.randint(0, 1)
    deals = []
    while max(scores) < 121:
        deck = shuffled_deck(rng)
        hands = [deck[0:6], deck[6:12]]
        cut = deck[12]
        keeps, throws = [None, None], [None, None]
        for p in (0, 1):
            keeps[p], throws[p] = strategy.choose_discard(
                hands[p], is_dealer=(p == dealer))

        play: List[Tuple[int, str]] = []
        peg = run_pegging([keeps[0], keeps[1]], leader=1 - dealer,
                          play_fns=[strategy.choose_play,
                                    strategy.choose_play], rng=rng,
                          on_play=lambda pl, c: play.append([pl, str(c)]))

        deals.append({
            "dealer": dealer,
            "hands": [[str(c) for c in hands[0]], [str(c) for c in hands[1]]],
            "discards": [[str(c) for c in throws[0]], [str(c) for c in throws[1]]],
            "cut": str(cut),
            "play": play,
        })

        pone = 1 - dealer
        scores[dealer] += heels_points(cut)
        scores[0] += peg[0]
        scores[1] += peg[1]
        scores[pone] += score_hand(keeps[pone], cut)
        scores[dealer] += score_hand(keeps[dealer], cut)
        scores[dealer] += score_hand(throws[0] + throws[1], cut, is_crib=True)
        dealer = 1 - dealer

    return {"players": list(names), "deals": deals}
