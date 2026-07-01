"""Grade a played game (JSON) decision-by-decision, reporting points lost.

    python3 analyze_game.py mygame.json
    python3 analyze_game.py --demo --seed 3 --save analysis/sample_game.json
    python3 analyze_game.py mygame.json --min-loss 0.5

Game JSON: {"players": [name, name], "deals": [{"dealer": 0,
  "hands": [[6 cards], [6 cards]], "discards": [[2], [2]], "cut": "9D",
  "play": [[player, card], ...]}]}. The "play" list is optional (discards only)."""

from __future__ import annotations

import argparse
import json

from cribbage.game_analysis import analyze_game, simulate_game_dict


def _flag(loss: float) -> str:
    if loss >= 2.0:
        return "!!"
    if loss >= 1.0:
        return "? "
    if loss >= 0.5:
        return "~ "
    return "  "


def main() -> None:
    ap = argparse.ArgumentParser(description="Score how accurately both players played")
    ap.add_argument("gamefile", nargs="?", help="path to a game JSON file")
    ap.add_argument("--demo", action="store_true",
                    help="generate a greedy-vs-greedy game instead of reading a file")
    ap.add_argument("--save", type=str, default=None,
                    help="save the (demo or loaded) game JSON to this path")
    ap.add_argument("--discard-samples", type=int, default=3000)
    ap.add_argument("--peg-samples", type=int, default=200,
                    help="opponent hands sampled per pegging decision")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--min-loss", type=float, default=0.0,
                    help="only print decisions losing at least this many points")
    args = ap.parse_args()

    if args.demo:
        game = simulate_game_dict(seed=args.seed)
    elif args.gamefile:
        with open(args.gamefile) as f:
            game = json.load(f)
    else:
        raise SystemExit("give a game JSON file, or use --demo")

    if args.save:
        with open(args.save, "w") as f:
            json.dump(game, f, indent=2)
        print(f"Saved game to {args.save}")

    reports, decisions = analyze_game(
        game, discard_samples=args.discard_samples,
        peg_samples=args.peg_samples, seed=args.seed)

    names = [r.name for r in reports]
    n_deals = max(d.deal for d in decisions) + 1 if decisions else 0
    print(f"\nGame: {names[0]} vs {names[1]}   ({n_deals} deals)")

    last_deal = -1
    for d in decisions:
        if d.loss < args.min_loss:
            continue
        if d.deal != last_deal:
            print(f"\nDeal {d.deal + 1}")
            last_deal = d.deal
        who = names[d.player]
        verb = "threw" if d.phase == "discard" else "played"
        best = "" if d.loss < 1e-9 else f"   best {d.best}"
        print(f"  {_flag(d.loss)}{d.phase:<7} {who:<10} {verb} {d.chosen:<7}"
              f"{best:<18}  loss {d.loss:>5.2f}   ({d.detail})")

    print(f"\n{'player':<12} | {'pts lost':>8} | {'discard':>7} | {'pegging':>7} | "
          f"{'blunders':>8} | {'moves':>5} | {'quality':>7}")
    print("-" * 72)
    for r in reports:
        print(f"{r.name:<12} | {r.total_loss():>8.2f} | "
              f"{r.total_loss('discard'):>7.2f} | {r.total_loss('pegging'):>7.2f} | "
              f"{len(r.blunders()):>8} | {r.n():>5} | {r.accuracy():>6.1f}")

    print("\npts lost = expected points given up vs the best option (lower is better; "
          "this is the objective measure of play).")
    print("quality = 100*exp(-avg_loss/2.5): an optional relative index, not a win probability.")
    print("markers:  !! blunder (>=2)   ? mistake (>=1)   ~ inaccuracy (>=0.5)")


if __name__ == "__main__":
    main()
