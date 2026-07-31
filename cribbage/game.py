"""Full 121-point two-player game engine. Deterministic given a seeded RNG;
records per-deal events for later analysis. Per deal: deal 6 each, discard 2 to
the dealer's crib, cut the starter (Jack = dealer +2), pone leads the pegging,
then the show (pone, dealer, crib); dealer alternates, first to 121 wins."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Sequence, Tuple

from . import strategy
from .cards import Card, shuffled_deck
from .pegging import run_pegging
from .scoring import heels_points, score_hand

WINNING_SCORE = 121


class GameOver(Exception):
    """Raised internally to stop play the instant someone reaches 121."""

    def __init__(self, winner: int):
        self.winner = winner


@dataclass
class DealRecord:
    """Everything that happened in one deal, for later analysis."""
    dealer: int
    starter: Optional[Card] = None
    hands_dealt: Tuple[List[Card], List[Card]] = field(
        default_factory=lambda: ([], []))
    keeps: Tuple[List[Card], List[Card]] = field(
        default_factory=lambda: ([], []))
    crib: List[Card] = field(default_factory=list)
    heels: int = 0
    pegging_points: Tuple[int, int] = (0, 0)
    show_points: Tuple[int, int] = (0, 0)
    crib_points: int = 0
    scores_after: Tuple[int, int] = (0, 0)


@dataclass
class GameResult:
    winner: int
    final_scores: Tuple[int, int]
    num_deals: int
    skunk: bool
    double_skunk: bool
    deals: List[DealRecord] = field(default_factory=list)


DiscardFn = Callable[[Sequence[Card], bool], Tuple[List[Card], List[Card]]]
PlayFn = Callable[..., Optional[Card]]


@dataclass
class Player:
    discard_fn: DiscardFn = strategy.choose_discard
    play_fn: PlayFn = strategy.choose_play
    name: str = "greedy"
    context: Optional[dict] = None


class Game:
    def __init__(
        self,
        players: Optional[Tuple[Player, Player]] = None,
        rng: Optional[random.Random] = None,
        record: bool = True,
    ):
        self.players = players or (
            Player(name="greedy_0"), Player(name="greedy_1"))
        self.rng = rng or random.Random()
        self.record = record
        self.scores = [0, 0]
        self.deals: List[DealRecord] = []

    def _add(self, player: int, pts: int) -> None:
        if pts <= 0:
            return
        self.scores[player] += pts
        if self.scores[player] >= WINNING_SCORE:
            raise GameOver(player)

    def _pegging(self, hands: List[List[Card]], dealer: int) -> Tuple[int, int]:
        # on_score routes points through _add so the game ends instantly at 121
        peg = run_pegging(
            hands=hands, leader=1 - dealer,
            play_fns=[self.players[0].play_fn, self.players[1].play_fn],
            rng=self.rng, on_score=self._add,
        )
        return peg[0], peg[1]

    def play_deal(self, dealer: int) -> DealRecord:
        deck = shuffled_deck(self.rng)
        pone = 1 - dealer

        for idx, pl in enumerate(self.players):
            if pl.context is not None:
                pl.context["me"] = self.scores[idx]
                pl.context["opp"] = self.scores[1 - idx]
                pl.context["is_dealer"] = (idx == dealer)

        hands = [deck[0:6], deck[6:12]]
        starter = deck[12]

        rec = DealRecord(dealer=dealer)
        if self.record:
            rec.hands_dealt = ([c for c in hands[0]], [c for c in hands[1]])

        crib: List[Card] = []
        keeps: List[List[Card]] = [[], []]
        for p in (0, 1):
            keep, throw = self.players[p].discard_fn(
                hands[p], is_dealer=(p == dealer))
            keeps[p] = keep
            crib.extend(throw)

        rec.keeps = (keeps[0], keeps[1])
        rec.crib = list(crib)
        rec.starter = starter

        h = heels_points(starter)
        rec.heels = h
        if h:
            self._add(dealer, h)

        peg0, peg1 = self._pegging(keeps, dealer)
        rec.pegging_points = (peg0, peg1)

        pone_show = score_hand(keeps[pone], starter)
        self._add(pone, pone_show)

        dealer_show = score_hand(keeps[dealer], starter)
        self._add(dealer, dealer_show)

        crib_show = score_hand(crib, starter, is_crib=True)
        self._add(dealer, crib_show)

        show = [0, 0]
        show[pone] = pone_show
        show[dealer] = dealer_show
        rec.show_points = (show[0], show[1])
        rec.crib_points = crib_show
        rec.scores_after = (self.scores[0], self.scores[1])
        return rec

    def play(self) -> GameResult:
        dealer = self.rng.randint(0, 1)
        num_deals = 0
        winner = -1
        try:
            while True:
                rec = self.play_deal(dealer)
                num_deals += 1
                if self.record:
                    self.deals.append(rec)
                dealer = 1 - dealer
        except GameOver as go:
            winner = go.winner

        loser = 1 - winner
        loser_score = self.scores[loser]
        skunk = loser_score < 91
        double_skunk = loser_score < 61
        return GameResult(
            winner=winner,
            final_scores=(self.scores[0], self.scores[1]),
            num_deals=num_deals,
            skunk=skunk,
            double_skunk=double_skunk,
            deals=self.deals,
        )
