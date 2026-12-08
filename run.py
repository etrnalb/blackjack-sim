"""Run the comparison in parallel and write results/results.csv.

    python3 run.py              # full run, about 16 million rounds per row
    python3 run.py --quick      # a fast check
"""
import csv
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bj.game import Player, Rules, combine, simulate

HANDS_PER_HOUR = 80  # assumption for the hourly figures
CONFIGS = [
    ("Basic strategy, flat bet", Rules(), Player("basic")),
    ("Basic strategy, flat bet, late surrender", Rules(surrender=True), Player("basic")),
    ("Counting plays, flat bet", Rules(), Player("count", counts=True)),
    ("Count, original ramp (1 unit per true count), 1-8", Rules(), Player("count", counts=True, max_units=8, units_per_tc=1)),
    ("Count, bet 1-4 units", Rules(), Player("count", counts=True, max_units=4)),
    ("Count, bet 1-8 units", Rules(), Player("count", counts=True, max_units=8)),
    ("Count, bet 1-12 units", Rules(), Player("count", counts=True, max_units=12)),
    ("Count, bet 1-8 units, late surrender", Rules(surrender=True), Player("count", counts=True, max_units=8)),
    ("Count, bet 1-8 units, 6:5 blackjack", Rules(blackjack_pays=1.2), Player("count", counts=True, max_units=8)),
    ("Count, bet 1-8 units, 50% penetration", Rules(penetration=0.5), Player("count", counts=True, max_units=8)),
]


def job(args):
    rules, player, rounds, seed = args
    return simulate(rules, player, rounds, seed)


def main():
    batches, per_batch = (8, 50_000) if "--quick" in sys.argv else (32, 500_000)
    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)
    rows = []
    with ProcessPoolExecutor() as pool:
        for i, (label, rules, player) in enumerate(CONFIGS):
            seeds = [(rules, player, per_batch, 1000 * i + b) for b in range(batches)]
            s = combine(list(pool.map(job, seeds)))
            ror_bankroll = (math.log(1 / 0.05) * s["sd"] ** 2 / (2 * s["mean"])) if s["mean"] > 0 else None
            row = {"strategy": label, "rounds": s["rounds"], "edge_pct": round(100 * s["edge"], 3),
                   "edge_lo_pct": round(100 * s["edge_lo"], 3), "edge_hi_pct": round(100 * s["edge_hi"], 3),
                   "avg_bet": round(s["avg_bet"], 3), "units_per_100": round(100 * s["mean"], 2),
                   "sd_per_round": round(s["sd"], 3),
                   "units_per_hour": round(HANDS_PER_HOUR * s["mean"], 2),
                   "sd_per_hour": round(math.sqrt(HANDS_PER_HOUR) * s["sd"], 1),
                   "bankroll_5pct_ruin": round(ror_bankroll) if ror_bankroll else ""}
            rows.append(row)
            print(f"{label:42} edge {row['edge_pct']:+.3f}% [{row['edge_lo_pct']:+.3f}, {row['edge_hi_pct']:+.3f}]"
                  f"  {row['units_per_hour']:+.2f} u/h  sd/h {row['sd_per_hour']}  bankroll {row['bankroll_5pct_ruin']}",
                  flush=True)
    with open(out / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
