"""Run greedy-vs-greedy cribbage simulations and dump results.

    python simulate.py --games 10000
    python simulate.py --games 5000 --seed 42 --games-csv games.csv --deals-csv deals.csv

Both players use the identical greedy strategy, so any win-rate skew reflects the
dealer advantage and variance, not strategy differences."""

from __future__ import annotations

import argparse
import csv
import json
import random
import time
from dataclasses import dataclass, field
from typing import List, Optional

from cribbage import Game, Player
from cribbage.game import GameResult


@dataclass
class Summary:
    games: int = 0
    wins: List[int] = field(default_factory=lambda: [0, 0])
    skunks: List[int] = field(default_factory=lambda: [0, 0])
    double_skunks: List[int] = field(default_factory=lambda: [0, 0])
    total_deals: int = 0
    total_margin: int = 0

    def add(self, r: GameResult) -> None:
        self.games += 1
        self.wins[r.winner] += 1
        if r.skunk:
            self.skunks[r.winner] += 1
        if r.double_skunk:
            self.double_skunks[r.winner] += 1
        self.total_deals += r.num_deals
        self.total_margin += r.final_scores[r.winner] - r.final_scores[1 - r.winner]

    def as_dict(self) -> dict:
        g = max(self.games, 1)
        return {
            "games": self.games,
            "p0_wins": self.wins[0],
            "p1_wins": self.wins[1],
            "p0_win_rate": self.wins[0] / g,
            "p1_win_rate": self.wins[1] / g,
            "p0_skunks": self.skunks[0],
            "p1_skunks": self.skunks[1],
            "double_skunks": self.double_skunks[0] + self.double_skunks[1],
            "avg_deals_per_game": self.total_deals / g,
            "avg_win_margin": self.total_margin / g,
        }


def _game_row(idx: int, r: GameResult) -> dict:
    return {
        "game": idx, "winner": r.winner,
        "p0_score": r.final_scores[0], "p1_score": r.final_scores[1],
        "num_deals": r.num_deals, "skunk": int(r.skunk), "double_skunk": int(r.double_skunk),
    }


def _deal_rows(game_idx: int, r: GameResult):
    for di, d in enumerate(r.deals):
        yield {
            "game": game_idx, "deal": di, "dealer": d.dealer,
            "starter": str(d.starter) if d.starter else "", "heels": d.heels,
            "p0_peg": d.pegging_points[0], "p1_peg": d.pegging_points[1],
            "p0_show": d.show_points[0], "p1_show": d.show_points[1],
            "crib_points": d.crib_points,
            "p0_total": d.scores_after[0], "p1_total": d.scores_after[1],
        }


def run(games: int, seed: Optional[int] = None, record_deals: bool = False,
        games_csv: Optional[str] = None, deals_csv: Optional[str] = None) -> Summary:
    master = random.Random(seed)
    summary = Summary()

    gfile = open(games_csv, "w", newline="") if games_csv else None
    dfile = open(deals_csv, "w", newline="") if deals_csv else None
    gwriter = dwriter = None   # created lazily once the columns are known

    try:
        for i in range(games):
            rng = random.Random(master.random())
            players = (Player(name="greedy_0"), Player(name="greedy_1"))
            result = Game(players=players, rng=rng,
                          record=(record_deals or deals_csv is not None)).play()
            summary.add(result)

            if gfile is not None:
                row = _game_row(i, result)
                if gwriter is None:
                    gwriter = csv.DictWriter(gfile, fieldnames=list(row))
                    gwriter.writeheader()
                gwriter.writerow(row)

            if dfile is not None:
                for row in _deal_rows(i, result):
                    if dwriter is None:
                        dwriter = csv.DictWriter(dfile, fieldnames=list(row))
                        dwriter.writeheader()
                    dwriter.writerow(row)
    finally:
        if gfile:
            gfile.close()
        if dfile:
            dfile.close()

    return summary


def main() -> None:
    ap = argparse.ArgumentParser(description="Cribbage greedy-vs-greedy simulator")
    ap.add_argument("--games", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=None, help="RNG seed (reproducible)")
    ap.add_argument("--games-csv", type=str, default=None, help="write one row per game")
    ap.add_argument("--deals-csv", type=str, default=None, help="write one row per deal")
    args = ap.parse_args()

    t0 = time.time()
    summary = run(games=args.games, seed=args.seed,
                  deals_csv=args.deals_csv, games_csv=args.games_csv)
    dt = time.time() - t0

    print(json.dumps(summary.as_dict(), indent=2))
    print(f"\n{args.games} games in {dt:.2f}s ({args.games / dt:.0f} games/s)")


if __name__ == "__main__":
    main()
