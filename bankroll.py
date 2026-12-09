"""What happens to a $30,000 bankroll? Writes site/data.js and results/bankroll.csv.

Each simulated player starts with $30,000 and plays 1,000 hours at 80 rounds an hour,
dealt hand by hand from a real shoe. A player who runs out of money stops (checked at the
end of each hour). The team is one big player and one spotter at one table; the spotter
always bets the $10 table minimum.

    python3 bankroll.py            # 1,000 players per strategy, about 4 minutes on 8 cores
    python3 bankroll.py --quick    # 100 players per strategy
    python3 bankroll.py --cached   # reuse the hands saved in .cache/ (e.g. after changing UNITS)
"""
import csv
import json
import pickle
import sys
from array import array
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bj.game import Player, Rules, Table

START = 30_000
HOURS = 1_000
ROUNDS_PER_HOUR = 80
SPOTTER_BET = 10
UNITS = [10, 25, 50, 75, 100]
STEP = 10  # hours between saved chart points
SAMPLES = 12
STRATEGIES = {
    "basic": ("Basic strategy, flat bet", Player("basic")),
    "solo": ("Basic strategy + counting, bet 1-8 units", Player("count", counts=True, max_units=8)),
    "team": ("Team: big player joins at +2, spotter at $10", Player("big", counts=True, max_units=8, entry_tc=2, exit_tc=1)),
}


def play(args):
    """Hourly results in units for a block of players: [(big per hour, spotter per hour), ...]."""
    key, first_seed, n = args
    out = []
    for seed in range(first_seed, first_seed + n):
        t = Table(Rules(), STRATEGIES[key][1], seed)
        big, spot = array("f"), array("f")
        for _ in range(HOURS):
            b = s = 0.0
            for _ in range(ROUNDS_PER_HOUR):
                net, _ = t.play_round()
                if t.last_big:
                    b += net
                else:
                    s += net
            big.append(b)
            spot.append(s)
        out.append((big, spot))
    return out


def pct(sorted_vals, q):
    i = q * (len(sorted_vals) - 1)
    lo = int(i)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)


def bankrolls(paths, unit):
    """Bankroll after each hour for every player, in dollars. Broke players stay at 0."""
    rows = []
    for big, spot in paths:
        money, line = float(START), [float(START)]
        for b, s in zip(big, spot):
            if money > 0:
                money += b * unit + s * SPOTTER_BET
                money = max(money, 0.0)
            line.append(money)
        rows.append(line)
    return rows


def summarise(rows):
    points = list(range(0, HOURS + 1, STEP))
    bands = {q: [] for q in ("p5", "p25", "p50", "p75", "p95")}
    broke = []
    for h in points:
        col = sorted(r[h] for r in rows)
        for name, q in (("p5", .05), ("p25", .25), ("p50", .5), ("p75", .75), ("p95", .95)):
            bands[name].append(round(pct(col, q)))
        broke.append(round(100 * sum(v <= 0 for v in col) / len(col), 1))
    final = sorted(r[-1] for r in rows)
    n = len(final)
    return {
        **bands,
        "broke": broke,
        "samples": [[round(r[h]) for h in points] for r in rows[:SAMPLES]],
        "final": {
            "median": round(pct(final, .5)), "mean": round(sum(final) / n),
            "p5": round(pct(final, .05)), "p95": round(pct(final, .95)),
            "ahead_pct": round(100 * sum(v > START for v in final) / n, 1),
            "broke_pct": round(100 * sum(v <= 0 for v in final) / n, 1),
            "doubled_pct": round(100 * sum(v >= 2 * START for v in final) / n, 1),
            "per_hour": round((sum(final) / n - START) / HOURS, 2),
        },
    }


def main():
    players = 100 if "--quick" in sys.argv else 1_000
    block = 25 if players >= 100 else players
    root = Path(__file__).parent
    data = {"start": START, "hours": HOURS, "roundsPerHour": ROUNDS_PER_HOUR, "players": players,
            "spotterBet": SPOTTER_BET, "units": UNITS, "step": STEP, "strategies": {}}
    csv_rows = []
    with ProcessPoolExecutor() as pool:
        for k, (key, (label, _)) in enumerate(STRATEGIES.items()):
            jobs = [(key, 100_000 * (k + 1) + i, block) for i in range(0, players, block)]
            cache = root / ".cache" / f"bankroll-{key}-{players}.pkl"
            if "--cached" in sys.argv and cache.exists():
                paths = pickle.loads(cache.read_bytes())
            else:
                paths = [p for part in pool.map(play, jobs) for p in part]
                cache.parent.mkdir(exist_ok=True)
                cache.write_bytes(pickle.dumps(paths))
            data["strategies"][key] = {"label": label, "byUnit": {}}
            for unit in UNITS:
                s = summarise(bankrolls(paths, unit))
                data["strategies"][key]["byUnit"][str(unit)] = s
                csv_rows.append({"strategy": label, "unit": unit, **s["final"]})
                f = s["final"]
                print(f"{label:48} ${unit:<4} median ${f['median']:>8,}  ahead {f['ahead_pct']:5}%  "
                      f"broke {f['broke_pct']:5}%  doubled {f['doubled_pct']:5}%  ${f['per_hour']:+.2f}/h", flush=True)
    (root / "site").mkdir(exist_ok=True)
    (root / "site" / "data.js").write_text("const DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")
    with open(root / "results" / "bankroll.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0]))
        w.writeheader()
        w.writerows(csv_rows)


if __name__ == "__main__":
    main()
