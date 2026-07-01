"""Rank all 15 discards for a 6-card hand and recommend one, factoring in the
game stage (ahead/behind, early/late).

    python advise_discard.py --hand "5H,5S,4D,6C,JH,KS" --crib mine
    python advise_discard.py --hand "5H,5S,4D,6C,JH,KS" --crib theirs --my 105 --opp 80
    python advise_discard.py --hand "..." --crib mine --risk -0.5"""

from __future__ import annotations

import argparse

from cribbage import parse_hand
from cribbage.discard_advice import analyze_discards, best_ev_option


def main() -> None:
    ap = argparse.ArgumentParser(description="Recommend the best cribbage discard")
    ap.add_argument("--hand", required=True, help='your 6 cards, e.g. "5H,5S,4D,6C,JH,KS"')
    ap.add_argument("--crib", choices=["mine", "theirs"], required=True,
                    help="whose crib it is (mine = you deal)")
    ap.add_argument("--my", type=int, default=0, help="your current score (0-120)")
    ap.add_argument("--opp", type=int, default=0, help="opponent's current score (0-120)")
    ap.add_argument("--risk", type=float, default=None,
                    help="override the auto stance (e.g. -0.5 safe, +0.5 bold)")
    ap.add_argument("--samples", type=int, default=5000,
                    help="Monte Carlo draws per discard for the crib")
    ap.add_argument("--exhaustive-crib", action="store_true",
                    help="compute the crib exactly instead of sampling (slower)")
    ap.add_argument("--seed", type=int, default=1, help="RNG seed for reproducibility")
    args = ap.parse_args()

    hand = parse_hand(args.hand)
    if len(hand) != 6:
        raise SystemExit(f"--hand must be exactly 6 cards (got {len(hand)})")
    is_dealer = (args.crib == "mine")

    options, ctx = analyze_discards(
        hand=hand, is_dealer=is_dealer,
        my_score=args.my, opp_score=args.opp,
        risk=args.risk, samples=args.samples,
        seed=args.seed, exhaustive_crib=args.exhaustive_crib,
    )

    crib_owner = "your crib" if is_dealer else "opponent's crib"
    print(f"\nHand: {' '.join(str(c) for c in hand)}   ({crib_owner})")
    print(f"Score: you {ctx.my_score} - {ctx.opp_score} opp   "
          f"[{ctx.stage} game, {'ahead' if ctx.gap > 0 else 'behind' if ctx.gap < 0 else 'even'}]"
          f"  -> stance: {ctx.stance}")
    if abs(ctx.risk_weight) > 1e-9 or ctx.defense_weight > 1e-9:
        print(f"        risk_weight={ctx.risk_weight:+.2f} "
              f"(>0 chases ceiling, <0 protects floor), "
              f"defense_weight={ctx.defense_weight:.2f}")

    crib_to = "you" if is_dealer else "opp"
    print(f"\n{'throw':>7} | {'keep':>14} | {'hand':>5} | {'crib→'+crib_to:>8} | "
          f"{'YOU':>5} | {'OPP':>5} | {'net':>6} | {'sd':>4} | {'ceil':>5} | {'floor':>5} | {'score':>6}")
    print("-" * 95)
    for o in options:
        print(f"{o.throw_str():>7} | {o.keep_str():>14} | "
              f"{o.hand_ev:>5.2f} | {o.crib_ev:>8.2f} | "
              f"{o.your_ev:>5.2f} | {o.opp_ev:>5.2f} | {o.total_ev:>+6.2f} | {o.total_sd:>4.2f} | "
              f"{o.ceiling:>5.2f} | {o.floor:>5.2f} | {o.adj_score:>6.2f}")

    rec = options[0]
    ev_pick = best_ev_option(options)   # what pure EV alone would pick
    print(f"\nRecommended throw: {rec.throw_str()}   (keep {rec.keep_str()})")
    if is_dealer:
        print(f"  YOU score ~{rec.your_ev:.2f} (hand {rec.hand_ev:.2f} + your crib {rec.crib_ev:.2f}), "
              f"opponent gets 0 from your throw   ->  net {rec.total_ev:+.2f}, spread {rec.total_sd:.2f}")
    else:
        print(f"  YOU score ~{rec.your_ev:.2f} (your hand) and you HAND your opponent ~{rec.opp_ev:.2f} "
              f"in their crib   ->  net {rec.total_ev:+.2f}, spread {rec.total_sd:.2f}")
    if rec.throw != ev_pick.throw:
        print(f"  note: pure expected value would throw {ev_pick.throw_str()} "
              f"({ev_pick.total_ev:+.2f} EV); the {ctx.stance} stage stance "
              f"shifts the pick toward {'a higher ceiling' if ctx.risk_weight > 0 else 'a safer floor'}.")
    else:
        print("  (also the highest pure-EV discard.)")


if __name__ == "__main__":
    main()
