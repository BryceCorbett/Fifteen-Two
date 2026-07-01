"""Greedy baseline strategy. Discard by exact expected show-value of the kept
hand (over every unseen starter) plus/minus the crib table; peg the card scoring
the most immediate points, with light conventional tie-breaks."""

from __future__ import annotations

import random
from itertools import combinations
from typing import List, Sequence, Tuple

from .cards import Card, make_deck
from .crib_table import crib_value
from .scoring import pegging_points, score_hand

# Expected crib points by thrown-card ranks; same numbers as the advisor + dashboard.
CRIB_EV = {(r1, r2): crib_value(r1, r2) for r1 in range(1, 14) for r2 in range(1, 14)}


def expected_hand_score(keep: Sequence[Card], unseen: Sequence[Card]) -> float:
    """Exact expected show-score of `keep` averaged over every unseen starter."""
    return sum(score_hand(keep, starter) for starter in unseen) / len(unseen)


def choose_discard(hand: Sequence[Card], is_dealer: bool) -> Tuple[List[Card], List[Card]]:
    """Greedy discard -> (keep[4], throw[2]). `is_dealer` = the crib is ours."""
    hand = list(hand)
    held = set(hand)
    unseen = [c for c in make_deck() if c not in held]

    best = None
    best_ev = float("-inf")
    crib_sign = 1.0 if is_dealer else -1.0

    for throw in combinations(hand, 2):
        keep = [c for c in hand if c not in throw]
        net = expected_hand_score(keep, unseen) + crib_sign * CRIB_EV[(throw[0].rank, throw[1].rank)]
        if net > best_ev:
            best_ev = net
            best = (keep, list(throw))

    return best


def _legal_plays(hand: Sequence[Card], count: int) -> List[Card]:
    return [c for c in hand if count + c.value <= 31]


def choose_play(hand: Sequence[Card], pile: Sequence[Card], count: int,
                rng: random.Random | None = None) -> Card | None:
    """Greedy pegging play; returns the chosen card, or None for a "go"."""
    legal = _legal_plays(hand, count)
    if not legal:
        return None

    def card_score(c: Card) -> Tuple[int, float]:
        pts = pegging_points(list(pile) + [c], count + c.value)
        # tie-breaks: avoid leaving the count at 5/21, hold 5s, prefer low cards
        tb = 0.0
        if count + c.value in (5, 21):
            tb -= 1.0
        if c.rank == 5:
            tb -= 0.3
        tb -= c.value * 0.01
        return (pts, tb)

    return max(legal, key=card_score)
