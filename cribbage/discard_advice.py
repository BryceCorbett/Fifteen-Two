"""Discard advisor: rank all 15 discards from a 6-card hand.

Each discard is scored by the exact expected show value of the kept hand (over
every turn card) plus/minus the crib table for the two thrown cards. The score
also reacts to the game stage: when behind and late, reward high-variance
discards; when ahead and late, reward safe ones and give the opponent's crib
fewer points. Objective: total_ev + risk * total_sd - defense * crib_ev(opp)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import combinations
from typing import List, Optional, Sequence

from .cards import Card, make_deck
from .crib_table import crib_value
from .scoring import score_hand

WINNING_SCORE = 121

_GSCALE = 25.0
_RISK_K = 0.8
_RISK_CLAMP = 0.7
_DEF_K = 0.6
_DEF_CLAMP = 0.6


@dataclass
class DiscardOption:
    keep: List[Card]
    throw: List[Card]
    hand_ev: float
    hand_sd: float
    crib_ev: float
    your_ev: float
    opp_ev: float
    total_ev: float
    total_sd: float
    adj_score: float

    @property
    def ceiling(self) -> float:
        return self.total_ev + 1.2816 * self.total_sd

    @property
    def floor(self) -> float:
        return self.total_ev - 1.2816 * self.total_sd

    def keep_str(self) -> str:
        return " ".join(str(c) for c in self.keep)

    def throw_str(self) -> str:
        return " ".join(str(c) for c in self.throw)


@dataclass
class AdviceContext:
    my_score: int
    opp_score: int
    urgency: float
    gap: int
    risk_weight: float
    defense_weight: float
    is_dealer: bool
    stage: str
    stance: str


def _risk_from_scores(my_score: int, opp_score: int):
    """Turn the two scores into (urgency, gap, risk_weight, defense_weight)."""
    leader = max(my_score, opp_score)
    urgency = min(max(leader, 0), 120) / float(WINNING_SCORE)
    gap = my_score - opp_score

    risk = -_RISK_K * urgency * (gap / _GSCALE)
    risk = max(-_RISK_CLAMP, min(_RISK_CLAMP, risk))

    defense = _DEF_K * urgency * max(gap, 0) / _GSCALE
    defense = max(0.0, min(_DEF_CLAMP, defense))
    return urgency, gap, risk, defense


def _stage_label(urgency: float) -> str:
    return "early" if urgency < 0.40 else ("mid" if urgency < 0.75 else "late")


def _stance_label(risk: float) -> str:
    return "aggressive" if risk > 0.10 else ("safe" if risk < -0.10 else "neutral")


def analyze_discards(
    hand: Sequence[Card],
    is_dealer: bool,
    my_score: int = 0,
    opp_score: int = 0,
    risk: Optional[float] = None,
    samples: int = 5000,
    seed: Optional[int] = None,
    exhaustive_crib: bool = False,
):
    """Rank all 15 discards; returns (options_best_first, context).

    `is_dealer` = the crib is ours. `risk` overrides the auto stage weight (None
    derives it from the scores). Crib value comes from the shared exact table.
    `samples`/`seed`/`exhaustive_crib` are kept for back-compat but unused.
    """
    hand = list(hand)
    if len(hand) != 6:
        raise ValueError("hand must contain exactly 6 cards")

    held = set(hand)
    unseen = [c for c in make_deck() if c not in held]

    urgency, gap, auto_risk, auto_def = _risk_from_scores(my_score, opp_score)
    if risk is None:
        risk_w, def_w = auto_risk, auto_def
    else:
        risk_w, def_w = risk, 0.0

    options: List[DiscardOption] = []
    for throw in combinations(hand, 2):
        keep = [c for c in hand if c not in throw]
        hvals = [score_hand(keep, s) for s in unseen]
        hand_ev = sum(hvals) / len(hvals)
        hand_sd = math.sqrt(
            max(sum(v * v for v in hvals) / len(hvals) - hand_ev * hand_ev, 0.0))

        crib_ev = crib_value(throw[0].rank, throw[1].rank)
        total_sd = hand_sd

        if is_dealer:
            your_ev, opp_ev = hand_ev + crib_ev, 0.0
        else:
            your_ev, opp_ev = hand_ev, crib_ev
        total_ev = your_ev - opp_ev

        adj = total_ev + risk_w * total_sd
        if not is_dealer:
            adj -= def_w * crib_ev

        options.append(DiscardOption(
            keep=keep, throw=list(throw),
            hand_ev=hand_ev, hand_sd=hand_sd, crib_ev=crib_ev,
            your_ev=your_ev, opp_ev=opp_ev,
            total_ev=total_ev, total_sd=total_sd,
            adj_score=adj,
        ))

    options.sort(key=lambda o: o.adj_score, reverse=True)
    context = AdviceContext(
        my_score=my_score, opp_score=opp_score,
        urgency=urgency, gap=gap,
        risk_weight=risk_w, defense_weight=def_w,
        is_dealer=is_dealer,
        stage=_stage_label(urgency),
        stance=_stance_label(risk_w),
    )
    return options, context


def best_ev_option(options: Sequence[DiscardOption]) -> DiscardOption:
    """The discard with the highest pure expected value (ignoring stage)."""
    return max(options, key=lambda o: o.total_ev)
