"""Bigger teams: spotters each watch a table, big players move to the hottest table.

All tables deal 80 rounds an hour in step. A spotter bets the $10 minimum with basic
strategy while counting. When a table's true count reaches +2, a free big player is
signalled to the hottest unclaimed table; walking over takes 2 rounds. The big player
takes the seat, bets 1-8 units with the count, and leaves when the true count falls
below +1 (or the shoe is shuffled). The whole team shares one $30,000 bankroll.

    python3 team.py            # 300 teams per layout, about 35 minutes on 8 cores
    python3 team.py --quick    # 25 teams per layout
    python3 team.py --cached   # reuse the hands saved in .cache/ (e.g. after changing UNITS)
"""
import csv
import json
import pickle
import sys
from array import array
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bankroll import HOURS, ROUNDS_PER_HOUR, START, UNITS, bankrolls, summarise
from bj.game import Player, Rules, Table

ENTRY, EXIT, WALK = 2, 1, 2
# (people, big players); the rest are spotters, one per table
LAYOUTS = [(2, 1), (3, 1), (4, 1), (4, 2), (5, 1), (5, 2), (6, 1), (6, 2), (6, 3)]
BIG = Player("big", counts=True, max_units=8)


def play(args):
    people, bigs, first_seed, n = args
    n_tables = people - bigs
    out, stats = [], {"rounds": 0, "big_rounds": 0, "hot_rounds": 0, "hot_missed": 0}
    for seed in range(first_seed, first_seed + n):
        tables = [Table(Rules(), BIG, seed * 10 + i) for i in range(n_tables)]
        # each big player: [table index or None, rounds left walking]
        players = [[None, 0] for _ in range(bigs)]
        big_h, spot_h = array("f"), array("f")
        for _ in range(HOURS):
            b_sum = s_sum = 0.0
            for _ in range(ROUNDS_PER_HOUR):
                for t in tables:
                    t.ready()
                tcs = [t.tc() for t in tables]
                for bp in players:   # leave a cold table
                    if bp[0] is not None and bp[1] == 0 and tcs[bp[0]] < EXIT:
                        bp[0] = None
                claimed = {bp[0] for bp in players if bp[0] is not None}
                hot = sorted((i for i in range(n_tables) if tcs[i] >= ENTRY and i not in claimed), key=lambda i: -tcs[i])
                for bp in players:   # signal free big players to the hottest tables
                    if bp[0] is None and hot:
                        bp[0], bp[1] = hot.pop(0), WALK
                seated = set()
                for bp in players:
                    if bp[0] is None:
                        continue
                    if bp[1] > 0:
                        bp[1] -= 1
                    else:
                        seated.add(bp[0])
                for i, t in enumerate(tables):
                    t.seat = i in seated
                    net, _ = t.play_round()
                    if t.seat:
                        b_sum += net
                    else:
                        s_sum += net
                    if tcs[i] >= ENTRY:
                        stats["hot_rounds"] += 1
                        stats["hot_missed"] += i not in seated
                stats["rounds"] += 1
                stats["big_rounds"] += len(seated)
            big_h.append(b_sum)
            spot_h.append(s_sum)
        out.append((big_h, spot_h))
    return out, stats


def main():
    teams = 25 if "--quick" in sys.argv else 300
    block = 5 if teams < 100 else 10
    root = Path(__file__).parent
    data = {"entry": ENTRY, "exit": EXIT, "walk": WALK, "teams": teams, "layouts": []}
    rows = []
    with ProcessPoolExecutor() as pool:
        for k, (people, bigs) in enumerate(LAYOUTS):
            jobs = [(people, bigs, 1_000_000 * (k + 1) + i, block) for i in range(0, teams, block)]
            cache = root / ".cache" / f"team-{people}-{bigs}-{teams}.pkl"
            if "--cached" in sys.argv and cache.exists():
                paths, st = pickle.loads(cache.read_bytes())
            else:
                paths, st = [], {"rounds": 0, "big_rounds": 0, "hot_rounds": 0, "hot_missed": 0}
                for part, s in pool.map(play, jobs):
                    paths += part
                    for key in st:
                        st[key] += s[key]
                cache.parent.mkdir(exist_ok=True)
                cache.write_bytes(pickle.dumps((paths, st)))
            busy = 100 * st["big_rounds"] / (st["rounds"] * bigs)
            missed = 100 * st["hot_missed"] / max(1, st["hot_rounds"])
            lay = {"people": people, "bigs": bigs, "tables": people - bigs,
                   "busy_pct": round(busy, 1), "missed_pct": round(missed, 1), "byUnit": {}}
            for unit in UNITS:
                s = summarise(bankrolls(paths, unit))
                del s["samples"]
                lay["byUnit"][str(unit)] = s
                f = s["final"]
                rows.append({"people": people, "big_players": bigs, "spotters": people - bigs, "unit": unit,
                             "big_player_busy_pct": lay["busy_pct"], "hot_rounds_missed_pct": lay["missed_pct"],
                             **f, "per_person_hour": round(f["per_hour"] / people, 2)})
                print(f"{people} people ({bigs} big, {people - bigs} tables) ${unit:<4} busy {busy:4.0f}%  missed {missed:4.0f}%  "
                      f"median ${f['median']:>8,}  ahead {f['ahead_pct']:5}%  broke {f['broke_pct']:5}%  "
                      f"${f['per_hour']:+7.2f}/h  ${f['per_hour'] / people:+6.2f}/person-h", flush=True)
            data["layouts"].append(lay)
    (root / "site" / "teams.js").write_text("const TEAMS = " + json.dumps(data, separators=(",", ":")) + ";\n")
    with open(root / "results" / "teams.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
