"""Card and deck primitives. Rank is 1-13 (1=Ace..13=King); value is the pip
value used for fifteens/31 (face cards count as 10)."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List

SUITS = ("S", "H", "D", "C")
RANK_NAMES = {
    1: "A", 2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7",
    8: "8", 9: "9", 10: "10", 11: "J", 12: "Q", 13: "K",
}


@dataclass(frozen=True)
class Card:
    rank: int
    suit: str = "S"

    @property
    def value(self) -> int:
        return min(self.rank, 10)

    def __str__(self) -> str:
        return f"{RANK_NAMES[self.rank]}{self.suit}"

    def __repr__(self) -> str:
        return f"Card({self.rank},{self.suit!r})"


_RANK_FROM_STR = {
    "A": 1, "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7,
    "8": 8, "9": 9, "10": 10, "T": 10, "J": 11, "Q": 12, "K": 13,
}
_SUIT_FROM_STR = {"S": "S", "H": "H", "D": "D", "C": "C"}


def parse_card(token: str) -> Card:
    """Parse a card from a string like '5H', 'TD', '10D', 'AS' (any case)."""
    t = token.strip().upper()
    if not t:
        raise ValueError("empty card token")
    suit, rank_str = t[-1], t[:-1]
    if suit not in _SUIT_FROM_STR:
        raise ValueError(f"bad suit in {token!r}")
    if rank_str not in _RANK_FROM_STR:
        raise ValueError(f"bad rank in {token!r}")
    return Card(_RANK_FROM_STR[rank_str], _SUIT_FROM_STR[suit])


def parse_hand(text: str) -> List[Card]:
    """Parse a comma- or space-separated hand, e.g. '5H,5D,JC,4S'."""
    cards = [parse_card(t) for t in text.replace(",", " ").split() if t]
    if len(set(cards)) != len(cards):
        raise ValueError("duplicate cards in input")
    return cards


def make_deck() -> List[Card]:
    return [Card(rank, suit) for suit in SUITS for rank in range(1, 14)]


def shuffled_deck(rng: random.Random | None = None) -> List[Card]:
    rng = rng or random
    deck = make_deck()
    rng.shuffle(deck)
    return deck
