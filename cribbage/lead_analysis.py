"""Lead analysis: rank each opening lead by the opponent's expected pegging.

You lead "in the blind", so opponent hands are averaged over the unseen cards
(uniform sampling — real opponents keep stronger cards, so treat as a baseline)."""

from __future__ import annotations

import random
from dataclasses import dataclass
from itertools import combinations
from typing import Callable, List, Optional, Sequence

from . import strategy
from .cards import Card, make_deck
from .pegging import run_pegging


@dataclass
class LeadResult:
    lead: Card
    opp_pts: float          # expected opponent pegging points (lower = better)
    your_pts: float
    net: float              # your_pts - opp_pts (higher = better)
    samples: int

    def as_dict(self) -> dict:
        return {
            "lead": str(self.lead),
            "opp_pts": round(self.opp_pts, 4),
            "your_pts": round(self.your_pts, 4),
            "net": round(self.net, 4),
            "samples": self.samples,
        }


def _unseen(hand: Sequence[Card], starter: Optional[Card]) -> List[Card]:
    known = set(hand)
    if starter is not None:
        known.add(starter)
    return [c for c in make_deck() if c not in known]


def analyze_lead(
    hand: Sequence[Card],
    starter: Optional[Card] = None,
    samples: int = 3000,
    exhaustive: bool = False,
    seed: Optional[int] = None,
    your_play: Callable = strategy.choose_play,
    opp_play: Callable = strategy.choose_play,
) -> List[LeadResult]:
    """Rank each lead by the opponent's expected pegging points (best first).

    `exhaustive` evaluates every possible opponent hand instead of sampling.
    """
    hand = list(hand)
    if len(hand) != 4:
        raise ValueError("hand must contain exactly 4 cards")

    unseen = _unseen(hand, starter)
    rng = random.Random(seed)
    play_fns = [your_play, opp_play]
    results: List[LeadResult] = []

    opp_hands = [list(c) for c in combinations(
        unseen, 4)] if exhaustive else None
    for lead in hand:
        opp_total = you_total = 0.0
        n = 0
        iterable = opp_hands if exhaustive else (
            rng.sample(unseen, 4) for _ in range(samples))
        for opp_hand in iterable:
            peg = run_pegging(hands=[hand, list(opp_hand)], leader=0,
                              play_fns=play_fns, rng=rng, forced_first=lead)
            you_total += peg[0]
            opp_total += peg[1]
            n += 1
        results.append(LeadResult(lead=lead, opp_pts=opp_total / n,
                                  your_pts=you_total / n, net=(you_total - opp_total) / n, samples=n))

    results.sort(key=lambda r: r.opp_pts)
    return results
