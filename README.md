# Does card counting actually work?

A blackjack simulator that plays millions of rounds to measure what Hi-Lo card counting is really worth,
alone and as a team: the edge, the swings, and the bankroll you'd need. Standard library Python only.

## Results

16 million rounds per row, 6 decks, dealer stands on soft 17, double after split, 3:2 blackjack,
75% of the shoe dealt, one player heads-up. Edge is profit as a share of money bet. Ranges are 95%.

Every counting row plays basic strategy and keeps the count at the same time: it raises the bet when the
count is high, and changes a move only where the count calls for it.

| Strategy | Edge | Units per 100 rounds | Bankroll for a 5% chance of going broke |
|---|---|---|---|
| Basic strategy, flat bet | −0.44% (−0.51 to −0.37) | −0.44 | – |
| Basic strategy, late surrender | −0.38% (−0.43 to −0.32) | −0.38 | – |
| Basic strategy + count-based plays, flat bet | −0.34% (−0.39 to −0.29) | −0.34 | – |
| Basic strategy + count, bet 1–4 units | +0.12% (+0.06 to +0.18) | +0.15 | 3,159 units |
| Basic strategy + count, bet 1–8 units, one unit per true count | +0.13% (+0.05 to +0.21) | +0.16 | 2,483 units |
| **Basic strategy + count, bet 1–8 units** | **+0.45% (+0.36 to +0.54)** | **+0.65** | **1,260 units** |
| Basic strategy + count, bet 1–12 units | +0.52% (+0.46 to +0.59) | +0.79 | 1,262 units |
| Basic strategy + count, bet 1–8 units, late surrender | +0.61% (+0.54 to +0.67) | +0.88 | 892 units |
| Basic strategy + count, bet 1–8 units, only 50% of the shoe dealt | −0.09% (−0.14 to −0.03) | −0.10 | – |
| Basic strategy + count, bet 1–8 units, 6:5 blackjack | −1.01% (−1.07 to −0.94) | −1.47 | – |

Full numbers: [results/results.csv](results/results.csv).

**[See what happens to a $30,000 bankroll →](https://etrnalb.github.io/blackjack-sim/)** 1,000 simulated players per strategy, each playing 1,000 hours. Numbers in [results/bankroll.csv](results/bankroll.csv).

## What it shows

1. **Counting works, barely.** A 1–8 bet spread turns a 0.44% house edge into a 0.45% player edge.
2. **The money is in the bet size, not the playing decisions.** Using the count only to change plays,
   with a flat bet, still loses (−0.34%).
3. **The swings dwarf the profit.** At $10 a unit and 80 rounds an hour, the 1–8 spread earns about
   **$5 an hour** with a standard deviation of about **$209 an hour**. It takes about 1,600 hours before
   you are ahead with 84% probability, and a **$12,600 bankroll** to keep the chance of going broke at 5%.
4. **Game conditions decide everything.** The same player loses if the dealer shuffles at half the shoe,
   or if blackjack pays 6:5. Late surrender adds about 0.15 points.
5. **A timid bet ramp wastes the edge.** The ramp in the first version of this code (one unit per true
   count point) reached its maximum only at a true count of 9 and earned a quarter as much.

## Team play: only bet big when the count is high

A spotter plays the seat at 1 unit with basic strategy and keeps the count. When the true count reaches
the entry level, the big player joins and bets with the count (1–8 units), then leaves when the true count
falls below +1. 16 million rounds per row; hourly figures are per table watched, at 80 rounds an hour.

| Big player joins at | Share of rounds played | Big player's edge | Big player, units per table-hour | Spotter, units per table-hour | Bankroll for 5% ruin |
|---|---|---|---|---|---|
| **+2** | 18% | +2.12% (+1.95 to +2.29) | **+1.10** | −0.54 | 481 units |
| +3 | 12% | +2.09% (+1.91 to +2.28) | +0.90 | −0.49 | 552 units |
| +4 | 7% | +2.32% (+2.13 to +2.52) | +0.75 | −0.44 | 568 units |
| +5 | 4% | +2.90% (+2.62 to +3.19) | +0.62 | −0.42 | 511 units |
| +3, betting 4–12 units | 12% | +2.27% (+2.05 to +2.49) | +1.74 | −0.50 | 865 units |

Full numbers: [results/team.csv](results/team.csv).

- **The big player's edge jumps from 0.45% to about 2–3%,** because they never sit through the low counts.
- **Waiting for higher counts raises the edge but earns less,** because those shoes are rare. Joining at +2
  earns the most per table, and needs less than half the solo counter's bankroll (481 units against 1,260).
- **On one table, the team earns about the same as one counter.** The spotter's losses (−0.54) take
  back most of the gain (+1.10), because the spotter is playing the same bad hands the solo counter would.
- **The real gains come from scale.** Spotters bet the table minimum while the big player's unit can be
  much bigger, and one big player can cover about five tables at +2. For example, with $10 spotter bets,
  a $50 big-player unit and four tables: about **$200 an hour for the team**, or $40 each for five people,
  with a bankroll of about **$24,000**.
- Not modelled: time spent walking between tables, tables that don't allow joining mid-shoe, how
  quickly casinos notice a player who only appears with big bets, and splitting money fairly.

### Bigger teams sharing $30,000

Spotters each watch their own table and big players move to the hottest one (2 hands to walk over).
At a $25 unit, 300 teams per layout, 1,000 hours each. Full numbers: [results/teams.csv](results/teams.csv).

| Team | Big player seated | Hot hands missed | Team per hour | Per person per hour | Broke |
|---|---|---|---|---|---|
| 2 people: 1 big, 1 spotter | 15% | 19% | $18 | $9.20 | 0% |
| 3 people: 1 big, 2 spotters | 27% | 26% | $36 | $11.84 | 0.3% |
| 4 people: 1 big, 3 spotters | 37% | 33% | $48 | $12.10 | 0% |
| 4 people: 2 big, 2 spotters | 15% | 19% | $37 | $9.27 | 0.7% |
| 5 people: 1 big, 4 spotters | 45% | 38% | $59 | $11.83 | 0.7% |
| 5 people: 2 big, 3 spotters | 22% | 20% | $56 | $11.10 | 1.3% |
| 6 people: 1 big, 5 spotters | 52% | 43% | $70 | $11.70 | 0% |
| **6 people: 2 big, 4 spotters** | 29% | 22% | **$76** | **$12.61** | 0.3% |
| 6 people: 3 big, 3 spotters | 15% | 19% | $57 | $9.47 | 0% |

Team income grows with every table watched, but pay per person levels off at $11–13 an hour from three
people on. About one big player per two to four spotters works best; more big players just sit idle.

Bigger bets for the best layout (6 people: 2 big players, 4 spotters), same $30,000:

| Big player unit | Per person per hour | Finished ahead | Went broke |
|---|---|---|---|
| $25 | $12.61 | 99.7% | 0.3% |
| $50 | $27.73 | 96.7% | 3.3% |
| $75 | $41.05 | 91.3% | 8.7% |
| $100 | $52.51 | 85.7% | 14.3% |

## Checking the simulator

- Basic strategy with these rules came out at −0.44%, and −0.38% with late surrender. Commonly published
  house edges for these rules are about 0.4% and 0.33%.
- Tests deal rigged hands with known outcomes (blackjack payouts, dealer peek, soft 17, doubles, split
  aces, surrender, insurance) and check that the Hi-Lo count of a full shoe ends at zero.

## Limits

- One player heads-up. Other players at the table mean fewer rounds an hour and more cards to count.
- The simulated counter estimates the remaining decks perfectly and never makes a mistake.
- It includes only the most valuable count-based plays (Illustrious 18 subset and Fab 4 surrenders).
- Casinos can limit bets, shuffle early or ban counters. None of that is modelled.
- The bankroll figures use the standard risk-of-ruin approximation, which assumes the game never changes.

## Use it

```bash
python3 run.py --quick          # small run, about a minute
python3 run.py                  # full run (16 million rounds per row; about 13 minutes on 8 cores)
python3 run.py --team           # only the team-play rows (about 4 minutes)
python3 bankroll.py             # the $30,000 bankroll page data (about 12 minutes)
python3 team.py                 # bigger-team layouts for the page (about 35 minutes)
python3 -m pytest               # tests (needs pytest)
python3 practice.py count       # practise keeping the count
python3 practice.py play        # practise basic strategy
```

| File | What it does |
|---|---|
| `bj/brain.py` | Hi-Lo count, basic strategy and count-based plays |
| `bj/game.py` | The table: shoe, dealing, rules, payouts |
| `run.py` | Runs every strategy in parallel and writes the results |
| `bankroll.py` | Plays $30,000 bankrolls for 1,000 hours and writes `site/data.js` |
| `team.py` | Multi-table teams: spotters per table, big players moving between them |
| `site/` | The results page |
| `practice.py` | Count and strategy drills for practice at home |

Counting cards in your head is legal, though casinos can refuse to let you play. Using a device to count
or to decide plays in a casino is a crime in many places, including Nevada. This project is for analysis
and practice only.
