"""Expected crib points given away by each two-card discard.

Exhaustive mode (default) averages the crib score over every combination of the
dealer's 2 crib cards + 1 starter from the remaining 50 (58,800 deals/pair).
Writes a symmetric 13x13 CSV ready for a heatmap and feeds cribbage/crib_table.py.

    python analysis/crib_safety.py --out analysis/crib_safety.csv
    python analysis/crib_safety.py --samples 8000 --seed 1 --out ..."""

from __future__ import annotations

import argparse
import csv
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

from cribbage.cards import RANK_NAMES, Card, make_deck
from cribbage.scoring import score_hand

# Allow running from anywhere
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def crib_ev(r1: int, r2: int, samples: int | None, rng: random.Random) -> tuple[float, int]:
    """Expected opponent-crib score from throwing ranks r1, r2 -> (mean, n)."""
    a, b = Card(r1, "S"), Card(r2, "H")   # off-suit so no 5-card flush
    remaining = [c for c in make_deck() if c != a and c != b]

    total = n = 0
    if samples is None:
        for c1, c2 in combinations(remaining, 2):
            rest = [c for c in remaining if c is not c1 and c is not c2]
            crib = [a, b, c1, c2]
            for starter in rest:
                total += score_hand(crib, starter, is_crib=True)
                n += 1
    else:
        for _ in range(samples):
            picks = rng.sample(remaining, 3)
            total += score_hand([a, b, picks[0], picks[1]],
                                picks[2], is_crib=True)
            n += 1
    return total / n, n


def _worker(args_tuple):
    r1, r2, samples, seed = args_tuple
    rng = random.Random(seed)
    mean, n = crib_ev(r1, r2, samples, rng)
    return r1, r2, mean, n


def compute_matrix(samples=None, workers=None, seed=1, progress=True):
    """Return (cell, ncell) dicts keyed by (r1, r2), 1..13, symmetric."""
    workers = workers or os.cpu_count() or 4
    cell: dict[tuple[int, int], float] = {}
    ncell: dict[tuple[int, int], int] = {}
    pairs = [(r1, r2) for r1 in range(1, 14) for r2 in range(r1, 14)]
    jobs = [(r1, r2, samples, seed * 1000 + i)
            for i, (r1, r2) in enumerate(pairs)]
    t0 = time.time()
    done = 0
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for r1, r2, mean, n in ex.map(_worker, jobs):
            cell[(r1, r2)] = mean
            cell[(r2, r1)] = mean
            ncell[(r1, r2)] = n
            done += 1
            if progress and (done % 20 == 0 or done == len(pairs)):
                print(f"  {done}/{len(pairs)} rank pairs "
                      f"({time.time() - t0:.0f}s)", flush=True)
    return cell, ncell


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Expected points handed to opponent's crib per two-card discard")
    ap.add_argument("--samples", type=int, default=None,
                    help="random samples per rank pair (omit = exhaustive)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--out", type=str, default="analysis/crib_safety.csv")
    args = ap.parse_args()

    mode = "exhaustive" if args.samples is None else f"{args.samples} samples/pair"
    print(
        f"Computing crib safety ({mode}, {args.workers} workers)...", flush=True)

    cell, ncell = compute_matrix(args.samples, args.workers, args.seed)

    with open(args.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["r1", "r2", "name1", "name2", "crib_pts", "n"])
        for r1 in range(1, 14):
            for r2 in range(1, 14):
                key = (min(r1, r2), max(r1, r2))
                w.writerow([
                    r1, r2, RANK_NAMES[r1], RANK_NAMES[r2],
                    f"{cell[(r1, r2)]:.4f}", ncell[key],
                ])

    print(f"\nWrote {args.out}")

    print("\nAvg crib points given away, by discard rank (lower = safer):")
    per_rank = []
    for r in range(1, 14):
        vals = [cell[(r, r2)] for r2 in range(1, 14)]
        per_rank.append((sum(vals) / len(vals), r))
    for avg, r in sorted(per_rank):
        print(f"  {RANK_NAMES[r]:>2}: {avg:.3f}")


if __name__ == "__main__":
    main()
