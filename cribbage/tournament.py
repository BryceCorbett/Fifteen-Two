"""Head-to-head strategy comparison: play two Players over many games and report
the win rate with a 95% Wilson interval, so you can tell a real edge from luck."""

from __future__ import annotations

import math
import random
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from typing import Optional

from .game import Game, Player


def wilson_interval(wins: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a win proportion (robust for small n)."""
    if n == 0:
        return (0.0, 0.0)
    p = wins / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


@dataclass
class MatchResult:
    games: int
    wins_a: int
    wins_b: int
    name_a: str
    name_b: str

    @property
    def win_rate_a(self) -> float:
        return self.wins_a / self.games if self.games else 0.0

    @property
    def ci_a(self) -> tuple[float, float]:
        return wilson_interval(self.wins_a, self.games)

    def summary(self) -> str:
        lo, hi = self.ci_a
        sig = "significant" if lo > 0.5 or hi < 0.5 else "not significant"
        return (f"{self.name_a} vs {self.name_b}  ({self.games} games)\n"
                f"  {self.name_a}: {self.wins_a} wins  ({self.win_rate_a:.1%}, "
                f"95% CI {lo:.1%}-{hi:.1%})\n"
                f"  {self.name_b}: {self.wins_b} wins  ({1 - self.win_rate_a:.1%})\n"
                f"  edge for {self.name_a}: {sig} (interval "
                f"{'excludes' if sig == 'significant' else 'includes'} 50%)")


def _play_chunk(args):
    a, b, n, base_seed = args
    rng = random.Random(base_seed)
    wins = [0, 0]
    for _ in range(n):
        g_rng = random.Random(rng.random())
        result = Game(players=(a, b), rng=g_rng, record=False).play()
        wins[result.winner] += 1
    return wins[0], wins[1]


def head_to_head(player_a: Optional[Player] = None,
                 player_b: Optional[Player] = None,
                 games: int = 2000, seed: int = 0, workers: int = 1) -> MatchResult:
    """Play `games` between two players; return win counts + CI for player A.
    `workers > 1` spreads games across CPU cores (players must be picklable)."""
    a = player_a or Player(name="A")
    b = player_b or Player(name="B")
    workers = max(1, workers)

    if workers == 1:
        wins_a, wins_b = _play_chunk((a, b, games, seed))
    else:
        per = [games // workers] * workers
        for i in range(games % workers):
            per[i] += 1
        jobs = [(a, b, per[i], seed * 1000 + i) for i in range(workers) if per[i] > 0]
        wins_a = wins_b = 0
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for wa, wb in ex.map(_play_chunk, jobs):
                wins_a += wa
                wins_b += wb
    return MatchResult(games=games, wins_a=wins_a, wins_b=wins_b,
                       name_a=a.name, name_b=b.name)
