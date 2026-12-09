"""Run the comparison in parallel and write results/results.csv.

    python3 run.py              # full run, about 16 million rounds per row
    python3 run.py --quick      # a fast check
    python3 run.py --team       # only the team-play rows (results/team.csv)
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
    ("Basic strategy + count-based plays, flat bet", Rules(), Player("count", counts=True)),
    ("Basic strategy + count, original ramp (1 unit per true count), 1-8", Rules(), Player("count", counts=True, max_units=8, units_per_tc=1)),
    ("Basic strategy + count, bet 1-4 units", Rules(), Player("count", counts=True, max_units=4)),
    ("Basic strategy + count, bet 1-8 units", Rules(), Player("count", counts=True, max_units=8)),
    ("Basic strategy + count, bet 1-12 units", Rules(), Player("count", counts=True, max_units=12)),
    ("Basic strategy + count, bet 1-8 units, late surrender", Rules(surrender=True), Player("count", counts=True, max_units=8)),
    ("Basic strategy + count, bet 1-8 units, 6:5 blackjack", Rules(blackjack_pays=1.2), Player("count", counts=True, max_units=8)),
    ("Basic strategy + count, bet 1-8 units, 50% penetration", Rules(penetration=0.5), Player("count", counts=True, max_units=8)),
]


# Team play: a spotter keeps the count at 1 unit; the big player joins at the entry count and
# leaves when the true count falls below +1. Big player bets with the 1-8 ramp.
TEAM = [(f"Big player joins at true count +{e}", Rules(),
         Player("big", counts=True, max_units=8, entry_tc=e, exit_tc=1)) for e in (2, 3, 4, 5)]
TEAM.append(("Big player joins at +3, bets 4-12 units", Rules(),
             Player("big", counts=True, max_units=12, units_per_tc=4, entry_tc=3, exit_tc=1)))


def team_rows(pool, batches, per_batch):
    rows = []
    for i, (label, rules, player) in enumerate(TEAM):
        seeds = [(rules, player, per_batch, 50_000 + 1000 * i + b) for b in range(batches)]
        res = list(pool.map(job, seeds))
        big, spot = combine(res, "big"), combine(res, "spot")
        ror = math.log(1 / 0.05) * big["sd"] ** 2 / (2 * big["mean"]) if big["mean"] > 0 else None
        hourly = HANDS_PER_HOUR * big["per_100_all"] / 100            # per hour of one table watched
        sd_hour = math.sqrt(HANDS_PER_HOUR * big["share"]) * big["sd"]
        row = {"strategy": label, "share_of_rounds_pct": round(100 * big["share"], 1),
               "big_edge_pct": round(100 * big["edge"], 3), "big_edge_lo_pct": round(100 * big["edge_lo"], 3),
               "big_edge_hi_pct": round(100 * big["edge_hi"], 3), "big_avg_bet": round(big["avg_bet"], 2),
               "big_units_per_table_hour": round(hourly, 2), "big_sd_per_table_hour": round(sd_hour, 1),
               "spotter_units_per_table_hour": round(HANDS_PER_HOUR * spot["per_100_all"] / 100, 2),
               "hours_to_be_ahead_84pct": round((sd_hour / hourly) ** 2) if hourly > 0 else "",
               "bankroll_5pct_ruin": round(ror) if ror else ""}
        rows.append(row)
        print(f"{label:42} plays {row['share_of_rounds_pct']:5}% of rounds  edge {row['big_edge_pct']:+.3f}% "
              f"[{row['big_edge_lo_pct']:+.3f}, {row['big_edge_hi_pct']:+.3f}]  avg bet {row['big_avg_bet']}  "
              f"{hourly:+.2f} u/table-h  spotter {row['spotter_units_per_table_hour']:+.2f}  "
              f"bankroll {row['bankroll_5pct_ruin']}", flush=True)
    return rows


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def job(args):
    rules, player, rounds, seed = args
    return simulate(rules, player, rounds, seed)


def main():
    batches, per_batch = (8, 50_000) if "--quick" in sys.argv else (32, 500_000)
    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)
    rows = []
    with ProcessPoolExecutor() as pool:
        if "--team" in sys.argv:
            write(out / "team.csv", team_rows(pool, batches, per_batch))
            return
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
        team = team_rows(pool, batches, per_batch)
    write(out / "results.csv", rows)
    write(out / "team.csv", team)


if __name__ == "__main__":
    main()
