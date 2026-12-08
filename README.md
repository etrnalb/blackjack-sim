# Does card counting actually work?

A blackjack simulator that plays millions of rounds to measure what Hi-Lo card counting is really worth:
the edge, the swings, and the bankroll you'd need. Standard library Python only.

## Results

16 million rounds per row, 6 decks, dealer stands on soft 17, double after split, 3:2 blackjack,
75% of the shoe dealt, one player heads-up. Edge is profit as a share of money bet. Ranges are 95%.

| Strategy | Edge | Units per 100 rounds | Bankroll for a 5% chance of going broke |
|---|---|---|---|
| Basic strategy, flat bet | −0.44% (−0.51 to −0.37) | −0.44 | – |
| Basic strategy, late surrender | −0.38% (−0.43 to −0.32) | −0.38 | – |
| Counting plays, flat bet | −0.34% (−0.39 to −0.29) | −0.34 | – |
| Count, bet 1–4 units | +0.12% (+0.06 to +0.18) | +0.15 | 3,159 units |
| Count, bet 1–8 units, one unit per true count | +0.13% (+0.05 to +0.21) | +0.16 | 2,483 units |
| **Count, bet 1–8 units** | **+0.45% (+0.36 to +0.54)** | **+0.65** | **1,260 units** |
| Count, bet 1–12 units | +0.52% (+0.46 to +0.59) | +0.79 | 1,262 units |
| Count, bet 1–8 units, late surrender | +0.61% (+0.54 to +0.67) | +0.88 | 892 units |
| Count, bet 1–8 units, only 50% of the shoe dealt | −0.09% (−0.14 to −0.03) | −0.10 | – |
| Count, bet 1–8 units, 6:5 blackjack | −1.01% (−1.07 to −0.94) | −1.47 | – |

Full numbers: [results/results.csv](results/results.csv).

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
python3 run.py                  # full run (16 million rounds per row; about 9 minutes on 8 cores)
python3 -m pytest               # tests (needs pytest)
python3 practice.py count       # practise keeping the count
python3 practice.py play        # practise basic strategy
```

| File | What it does |
|---|---|
| `bj/brain.py` | Hi-Lo count, basic strategy and count-based plays |
| `bj/game.py` | The table: shoe, dealing, rules, payouts |
| `run.py` | Runs every strategy in parallel and writes the results |
| `practice.py` | Count and strategy drills for practice at home |

Counting cards in your head is legal, though casinos can refuse to let you play. Using a device to count
or to decide plays in a casino is a crime in many places, including Nevada. This project is for analysis
and practice only.
