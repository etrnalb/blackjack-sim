"""Practice at home: keep the count, and pick the right move.

    python3 practice.py count      # cards appear a few at a time; give the running count
    python3 practice.py play       # a hand and the dealer's card; give your move

For practice only. Using a device to count cards or decide plays in a casino is a
crime in many places, including Nevada.
"""
import random
import sys

from bj.brain import HI_LO, Shoe, advise
from bj.game import ONE_DECK

MOVES = {"h": "HIT", "s": "STAND", "d": "DOUBLE", "p": "SPLIT", "r": "SURRENDER"}


def ask(prompt):
    try:
        return input(prompt).strip().lower()
    except EOFError:
        return "q"


def count_drill(rng, per_check=10):
    shoe = ONE_DECK * 1
    rng.shuffle(shoe)
    rc, right, asked = 0, 0, 0
    for start in range(0, len(shoe), per_check):
        cards = shoe[start:start + per_check]
        print("  ".join(cards))
        rc += sum(HI_LO[c] for c in cards)
        answer = ask("Running count? ")
        if answer == "q":
            break
        asked += 1
        try:
            ok = int(answer) == rc
        except ValueError:
            ok = False
        right += ok
        print("  correct" if ok else f"  no, it is {rc:+d}")
    print(f"{right}/{asked} correct. A full deck always ends at 0.")


def play_drill(rng, rounds=20, surrender=True):
    right = asked = 0
    for _ in range(rounds):
        hand = [rng.choice(ONE_DECK), rng.choice(ONE_DECK)]
        up = rng.choice(ONE_DECK)
        if sorted(hand) in (["10", "A"],):
            continue  # blackjack: nothing to decide
        best = advise(hand, up, Shoe(), can_surrender=surrender)
        answer = ask(f"You: {' '.join(hand)}   Dealer: {up}   (h/s/d/p/r, q to quit) ")
        if answer == "q":
            break
        asked += 1
        ok = MOVES.get(answer) == best
        right += ok
        print("  correct" if ok else f"  no, basic strategy says {best}")
    print(f"{right}/{asked} correct.")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    if mode == "count":
        count_drill(rng)
    elif mode == "play":
        play_drill(rng)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
