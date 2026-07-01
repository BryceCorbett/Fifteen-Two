"""Rank your leads by the opponent's expected pegging points (lowest = best).

    python analyze_lead.py --hand "4H,5S,5D,JC"
    python analyze_lead.py --hand "4H 5S 5D JC" --starter 9H --samples 5000 --seed 1
    python analyze_lead.py --hand "A,2,3,4" --exhaustive"""

from __future__ import annotations

import argparse

from cribbage import parse_card, parse_hand
from cribbage.lead_analysis import analyze_lead


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Best pegging lead to minimize opponent's expected points")
    ap.add_argument("--hand", required=True,
                    help='your 4 cards, e.g. "4H,5S,5D,JC"')
    ap.add_argument("--starter", default=None,
                    help="the cut card if known, e.g. 9H (only affects unseen cards)")
    ap.add_argument("--samples", type=int, default=3000,
                    help="random opponent hands per lead (Monte Carlo)")
    ap.add_argument("--exhaustive", action="store_true",
                    help="evaluate every possible opponent hand (slow, exact)")
    ap.add_argument("--seed", type=int, default=None, help="RNG seed")
    args = ap.parse_args()

    hand = parse_hand(args.hand)
    if len(hand) != 4:
        raise SystemExit(f"--hand must be exactly 4 cards (got {len(hand)})")
    starter = parse_card(args.starter) if args.starter else None

    results = analyze_lead(hand=hand, starter=starter, samples=args.samples,
                           exhaustive=args.exhaustive, seed=args.seed)

    mode = "exhaustive" if args.exhaustive else f"{args.samples} samples/lead"
    print(f"\nHand: {' '.join(str(c) for c in hand)}"
          f"{'   starter ' + str(starter) if starter else ''}   ({mode})\n")
    print(f"{'lead':>5} | {'opp_pts':>8} | {'your_pts':>8} | {'net':>7}")
    print("-" * 38)
    for r in results:
        print(f"{str(r.lead):>5} | {r.opp_pts:>8.3f} | {r.your_pts:>8.3f} | {r.net:>7.3f}")
    best = results[0]
    print(f"\nBest lead (min opponent pegging): {best.lead}  "
          f"(opponent ~{best.opp_pts:.2f} pts)")


if __name__ == "__main__":
    main()
