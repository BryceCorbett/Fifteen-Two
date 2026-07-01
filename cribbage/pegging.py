"""Shared pegging ("the play") engine — the single home for the tricky
go / last-card / 31 logic, used by both the game engine and the lead analyzer."""

from __future__ import annotations

import random
from typing import Callable, List, Optional, Sequence

from .cards import Card
from .scoring import pegging_points


def run_pegging(
    hands: Sequence[Sequence[Card]],
    leader: int,
    play_fns: Sequence[Callable],
    rng: Optional[random.Random] = None,
    forced_first: Optional[Card] = None,
    on_score: Optional[Callable[[int, int], None]] = None,
    on_play: Optional[Callable[[int, Card], None]] = None,
) -> List[int]:
    """Play out the pegging for two 4-card hands; return [pts0, pts1].

    `leader` plays first (the pone in a real deal). `play_fns[p](hand, pile,
    count, rng)` chooses a card. `forced_first` forces the opening lead (the
    analyzer uses it). `on_score(player, pts)` may raise to abort (the game stops
    at 121); `on_play(player, card)` records a transcript.
    """
    peg = [0, 0]
    remaining = [list(hands[0]), list(hands[1])]
    turn = leader
    pile: List[Card] = []
    count = 0
    last_to_play: Optional[int] = None
    first_move = True

    def award(player: int, pts: int) -> None:
        if pts:
            peg[player] += pts
            if on_score is not None:
                on_score(player, pts)

    while remaining[0] or remaining[1]:
        opp = 1 - turn
        cur_legal = [c for c in remaining[turn] if count + c.value <= 31]

        if cur_legal:
            if (first_move and forced_first is not None and turn == leader
                    and forced_first in remaining[turn]
                    and count + forced_first.value <= 31):
                card = forced_first
            else:
                card = play_fns[turn](remaining[turn], pile, count, rng)
                if card is None or card not in remaining[turn] or (count + card.value > 31):
                    card = cur_legal[0]
            first_move = False

            remaining[turn].remove(card)
            pile.append(card)
            count += card.value
            last_to_play = turn
            if on_play is not None:
                on_play(turn, card)

            award(turn, pegging_points(pile, count))

            if count == 31:
                pile, count, last_to_play = [], 0, None
                turn = opp
            elif not (remaining[0] or remaining[1]):
                award(turn, 1)
                break
            else:
                turn = opp
        else:
            opp_legal = [c for c in remaining[opp] if count + c.value <= 31]
            if not opp_legal:
                if last_to_play is not None and count != 31:
                    award(last_to_play, 1)
                turn = (1 - last_to_play) if last_to_play is not None else opp
                pile, count, last_to_play = [], 0, None
            else:
                turn = opp

    return peg
