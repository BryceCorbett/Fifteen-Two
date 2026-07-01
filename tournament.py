"""Head-to-head strategy match with win rate + 95% CI. Default is greedy vs
greedy (should land near 50%); --smart pits defensive pegging against it.

    python3 tournament.py --games 2000 --seed 0 --smart"""

from __future__ import annotations

import argparse
import os
import time

from cribbage import Player, head_to_head, smart_player


def main() -> None:
    ap = argparse.ArgumentParser(description="Head-to-head strategy match")
    ap.add_argument("--games", type=int, default=2000, help="number of games")
    ap.add_argument("--seed", type=int, default=0, help="RNG seed (reproducible)")
    ap.add_argument("--smart", action="store_true",
                    help="player A = smart (defensive pegging) vs greedy; "
                         "default is greedy vs greedy")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1,
                    help="CPU cores to spread games across")
    args = ap.parse_args()

    a = smart_player("smart") if args.smart else Player(name="greedy A")
    b = Player(name="greedy")

    t0 = time.time()
    result = head_to_head(a, b, games=args.games, seed=args.seed, workers=args.workers)
    print(result.summary())
    print(f"\n{args.games} games in {time.time() - t0:.1f}s ({args.workers} workers)")


if __name__ == "__main__":
    main()
