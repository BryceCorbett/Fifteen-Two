"""A challenger to the greedy baseline: same exact-EV discard, but pegging with
one ply of defence — it subtracts the points it expects to hand the opponent on
their immediate reply, so it avoids scoring 2 while setting up a bigger answer."""

from __future__ import annotations

import random

from . import strategy
from .cards import Card, make_deck
from .game import Player
from .scoring import pegging_points


def smart_play(hand, pile, count, rng: random.Random | None = None) -> Card | None:
    """Greedy points now, minus the expected points the opponent scores in reply."""
    legal = [c for c in hand if count + c.value <= 31]
    if not legal:
        return None

    seen = set(hand) | set(pile)
    unseen = [c for c in make_deck() if c not in seen]

    def opp_reply_ev(new_pile, new_count) -> float:
        if new_count == 31 or not unseen:
            return 0.0
        total = 0.0
        for oc in unseen:
            if new_count + oc.value <= 31:
                total += pegging_points(new_pile + [oc], new_count + oc.value)
        return total / len(unseen)

    def card_score(c: Card):
        new_pile, new_count = list(pile) + [c], count + c.value
        net = pegging_points(new_pile, new_count) - opp_reply_ev(new_pile, new_count)
        tb = 0.0
        if new_count in (5, 21):
            tb -= 0.5
        if c.rank == 5:
            tb -= 0.2
        tb -= c.value * 0.01
        return (net, tb)

    return max(legal, key=card_score)


def smart_player(name: str = "smart") -> Player:
    return Player(discard_fn=strategy.choose_discard, play_fn=smart_play, name=name)
