"""Cribbage scoring: the show (hand counting) and pegging (the play)."""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import List, Sequence

from .cards import Card


def _count_fifteens(cards: Sequence[Card]) -> int:
    pts = 0
    for r in range(2, len(cards) + 1):
        for combo in combinations(cards, r):
            if sum(c.value for c in combo) == 15:
                pts += 2
    return pts


def _count_pairs(cards: Sequence[Card]) -> int:
    pts = 0
    for n in Counter(c.rank for c in cards).values():
        if n >= 2:
            pts += n * (n - 1)  # pair=2, trips=6, quads=12
    return pts


def _count_runs(cards: Sequence[Card]) -> int:
    counts = Counter(c.rank for c in cards)
    distinct = sorted(counts)
    pts = 0
    i = 0
    while i < len(distinct):
        j = i
        while j + 1 < len(distinct) and distinct[j + 1] == distinct[j] + 1:
            j += 1
        run_len = j - i + 1
        if run_len >= 3:
            multiplier = 1
            for k in range(i, j + 1):
                # duplicates -> double/triple runs
                multiplier *= counts[distinct[k]]
            pts += run_len * multiplier
        i = j + 1
    return pts


def _count_flush(hand: Sequence[Card], starter: Card | None, is_crib: bool) -> int:
    suits = {c.suit for c in hand}
    if len(suits) != 1:
        return 0
    hand_suit = next(iter(suits))
    if starter is not None and starter.suit == hand_suit:
        return 5
    return 0 if is_crib else 4   # a 4-card flush doesn't count in the crib


def _count_nobs(hand: Sequence[Card], starter: Card | None) -> int:
    if starter is None:
        return 0
    for c in hand:
        if c.rank == 11 and c.suit == starter.suit:
            return 1
    return 0


def score_hand(hand: Sequence[Card], starter: Card | None = None, is_crib: bool = False) -> int:
    """Score a 4-card hand + optional starter. With starter=None only the four
    hand cards are scored (a fast EV approximation)."""
    all_cards: List[Card] = list(hand)
    if starter is not None:
        all_cards = all_cards + [starter]
    return (_count_fifteens(all_cards) + _count_pairs(all_cards) + _count_runs(all_cards)
            + _count_flush(hand, starter, is_crib) + _count_nobs(hand, starter))


def heels_points(starter: Card) -> int:
    """Dealer scores 2 'for his heels' if the starter is a Jack."""
    return 2 if starter.rank == 11 else 0


def pegging_points(pile: Sequence[Card], running_count: int) -> int:
    """Points for the card just played onto `pile` (the ordered cards since the
    last reset). `running_count` is the total after that card. Fifteen (2),
    thirty-one (2), pairs off the tail, and runs of 3+; the go/last-card point is
    handled by the engine."""
    pts = 0
    if running_count == 15:
        pts += 2
    if running_count == 31:
        pts += 2

    last_rank = pile[-1].rank
    same = 0
    for c in reversed(pile):
        if c.rank == last_rank:
            same += 1
        else:
            break
    if same >= 2:
        pts += same * (same - 1)

    for length in range(len(pile), 2, -1):
        ranks = sorted(c.rank for c in pile[-length:])
        if len(set(ranks)) == length and ranks[-1] - ranks[0] == length - 1:
            pts += length
            break

    return pts
