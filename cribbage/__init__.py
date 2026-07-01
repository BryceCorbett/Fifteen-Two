"""Cribbage simulation package: engine, scoring, strategies, and analysis."""

from . import strategy
from .cards import Card, make_deck, parse_card, parse_hand, shuffled_deck
from .discard_advice import (
    AdviceContext,
    DiscardOption,
    analyze_discards,
    best_ev_option,
)
from .game import DealRecord, Game, GameResult, Player
from .game_analysis import (
    DealInput,
    Decision,
    PlayerReport,
    analyze_game,
    parse_game,
    simulate_game_dict,
)
from .lead_analysis import LeadResult, analyze_lead
from .pegging import run_pegging
from .scoring import heels_points, pegging_points, score_hand
from .strategy_smart import smart_play, smart_player
from .tournament import MatchResult, head_to_head, wilson_interval

__all__ = [
    "Card", "make_deck", "shuffled_deck", "parse_card", "parse_hand",
    "score_hand", "pegging_points", "heels_points",
    "run_pegging",
    "strategy",
    "Game", "Player", "GameResult", "DealRecord",
    "analyze_lead", "LeadResult",
    "analyze_discards", "best_ev_option", "DiscardOption", "AdviceContext",
    "analyze_game", "simulate_game_dict", "parse_game",
    "PlayerReport", "Decision", "DealInput",
    "head_to_head", "MatchResult", "wilson_interval",
    "smart_player", "smart_play",
]
