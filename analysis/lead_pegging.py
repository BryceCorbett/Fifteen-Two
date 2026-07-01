"""Expected pegging points by lead rank for the non-dealer (pone).

Over many random deals both sides discard greedily; each kept card is forced as
the lead and the pegging played out (greedy), recording your/opp/net points by
lead rank. Supports chunked accumulation via --raw / --merge.

    python analysis/lead_pegging.py --deals 30000 --seed 1 --out analysis/lead_pegging.csv
    python analysis/lead_pegging.py --deals 8000 --seed 1 --raw analysis/lead_raw.jsonl
    python analysis/lead_pegging.py --merge analysis/lead_raw.jsonl --out analysis/lead_pegging.csv"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor

from cribbage import strategy
from cribbage.cards import RANK_NAMES, make_deck
from cribbage.pegging import run_pegging

# Allow running from anywhere
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# Per rank accumulator: [n, sum_you, sumsq_you, sum_opp, sumsq_opp, sum_net, sumsq_net]
# (sums + sums-of-squares -> mean and standard error in one pass)
_SLOTS = 7


def _blank_acc():
    return {r: [0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0] for r in range(1, 14)}


def _run_chunk(deals: int, seed: int):
    rng = random.Random(seed)
    deck = make_deck()
    play_fns = [strategy.choose_play, strategy.choose_play]
    acc = _blank_acc()
    for _ in range(deals):
        d = deck[:]
        rng.shuffle(d)
        you, opp = d[:6], d[6:12]
        keep_you, _ = strategy.choose_discard(you, is_dealer=False)
        keep_opp, _ = strategy.choose_discard(opp, is_dealer=True)
        for lead in keep_you:   # each kept card as the opening lead
            peg = run_pegging(hands=[keep_you, keep_opp], leader=0,
                              play_fns=play_fns, rng=rng, forced_first=lead)
            y, o = peg[0], peg[1]
            net = y - o
            a = acc[lead.rank]
            a[0] += 1
            a[1] += y
            a[2] += y * y
            a[3] += o
            a[4] += o * o
            a[5] += net
            a[6] += net * net
    return acc


def _merge_into(dst, src):
    for r in range(1, 14):
        for i in range(_SLOTS):
            dst[r][i] += src[r][i]


def run_parallel(deals: int, seed: int, workers: int):
    workers = max(1, workers)
    per = [deals // workers] * workers
    for i in range(deals % workers):
        per[i] += 1
    acc = _blank_acc()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_run_chunk, per[i], seed * 1000 + i)
                for i in range(workers) if per[i] > 0]
        for f in futs:
            _merge_into(acc, f.result())
    return acc


def _mean_se(s: float, ss: float, n: int):
    m = s / n
    var = max(ss / n - m * m, 0.0)
    return m, math.sqrt(var / n)


def write_csv(acc, path: str) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rank", "name", "n", "your_pts", "your_se",
                    "opp_pts", "opp_se", "net", "net_se"])
        for r in range(1, 14):
            a = acc[r]
            n = a[0]
            if n == 0:
                continue
            ym, yse = _mean_se(a[1], a[2], n)  # Your mean + SE
            om, ose = _mean_se(a[3], a[4], n)  # Opp mean + SE
            nm, nse = _mean_se(a[5], a[6], n)  # Net mean + SE
            w.writerow([r, RANK_NAMES[r], n,
                        f"{ym:.4f}", f"{yse:.4f}",
                        f"{om:.4f}", f"{ose:.4f}",
                        f"{nm:.4f}", f"{nse:.4f}"])


def print_table(acc) -> None:
    print(f"\n{'lead':>4} | {'your':>6} | {'opp':>6} | {'net':>7} | {'n':>9}")
    print("-" * 44)
    for r in range(1, 14):
        a = acc[r]
        if a[0] == 0:
            continue
        ym, _ = _mean_se(a[1], a[2], a[0])
        om, _ = _mean_se(a[3], a[4], a[0])
        nm, _ = _mean_se(a[5], a[6], a[0])
        print(
            f"{RANK_NAMES[r]:>4} | {ym:>6.3f} | {om:>6.3f} | {nm:>7.3f} | {a[0]:>9}")


def merge_raw(raw_path: str, out_path: str) -> None:
    acc = _blank_acc()
    total_deals = 0
    with open(raw_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            total_deals += rec.get("deals", 0)
            src = {int(k): v for k, v in rec["acc"].items()}
            _merge_into(acc, src)
    write_csv(acc, out_path)
    print(f"Merged {total_deals} deals -> {out_path}")
    print_table(acc)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Expected pegging points by lead card (you = non-dealer)")
    ap.add_argument("--deals", type=int, default=30000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--out", type=str, default="analysis/lead_pegging.csv")
    ap.add_argument("--raw", type=str, default=None,
                    help="append this run's raw sums to a JSONL file instead of "
                         "writing the final CSV (for chunked accumulation)")
    ap.add_argument("--merge", type=str, default=None,
                    help="merge a raw JSONL file into the final CSV and exit")
    args = ap.parse_args()

    if args.merge:
        merge_raw(args.merge, args.out)
        return

    t0 = time.time()
    acc = run_parallel(args.deals, args.seed, args.workers)
    dt = time.time() - t0

    if args.raw:
        rec = {"seed": args.seed, "deals": args.deals,
               "acc": {str(r): acc[r] for r in range(1, 14)}}
        with open(args.raw, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"Appended {args.deals} deals (seed {args.seed}) to {args.raw} "
              f"in {dt:.1f}s ({args.deals / dt:.0f} deals/s)")
    else:
        write_csv(acc, args.out)
        print(f"Wrote {args.out}  ({args.deals} deals in {dt:.1f}s, "
              f"{args.deals / dt:.0f} deals/s)")
        print_table(acc)


if __name__ == "__main__":
    main()
