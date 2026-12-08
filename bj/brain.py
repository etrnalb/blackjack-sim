"""Hi-Lo card counting and basic strategy.

Rules assumed by the strategy tables: 6 decks, dealer stands on soft 17 (S17),
double after split allowed (DAS), late surrender optional.

Cards are rank strings: "2".."10", "J", "Q", "K", "A". Detected labels such as
"Kh", "t" or "10s" can be cleaned with norm().
"""
from __future__ import annotations

import math
from dataclasses import dataclass

RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
VALUE = {**{r: int(r) for r in RANKS[:9]}, "J": 10, "Q": 10, "K": 10, "A": 11}
HI_LO = {**{r: +1 for r in "23456"}, **{r: 0 for r in "789"},
         **{r: -1 for r in ["10", "J", "Q", "K", "A"]}}


def norm(label: str) -> str:
    """Clean a label like 'Kh', 'k', '10S' or 'T' into a rank string."""
    r = str(label).strip().upper()
    if r.startswith("10"):
        return "10"
    if not r:
        raise ValueError("empty card label")
    r = "10" if r[0] == "T" else r[0]
    if r not in VALUE:
        raise ValueError(f"not a card rank: {label!r}")
    return r


def value(rank: str) -> int:
    v = VALUE.get(rank)
    return v if v is not None else VALUE[norm(rank)]


@dataclass
class Shoe:
    """Tracks the count. It does not hold cards; feed it every card you see."""
    decks: int = 6
    running_count: int = 0
    cards_seen: int = 0

    def see(self, rank: str) -> None:
        self.running_count += HI_LO[rank] if rank in HI_LO else HI_LO[norm(rank)]
        self.cards_seen += 1

    @property
    def decks_remaining(self) -> float:
        return max(0.5, (self.decks * 52 - self.cards_seen) / 52)

    @property
    def true_count(self) -> float:
        return self.running_count / self.decks_remaining

    @property
    def tc(self) -> int:
        """True count rounded down, as used for index plays and bets."""
        return math.floor(self.true_count)

    def bet_units(self, min_units: int = 1, max_units: int = 8) -> int:
        """1 unit at true count 1 or below, then (true count - 1) units, capped."""
        return max(min_units, min(max_units, self.tc - 1))

    def reset(self) -> None:
        self.running_count = 0
        self.cards_seen = 0


def hand_total(cards) -> tuple[int, bool]:
    """(total, soft). Soft means an ace is still counted as 11."""
    total = 0
    aces = 0
    for c in cards:
        v = value(c)
        total += v
        aces += v == 11
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total, aces > 0


# Actions: H hit, S stand, D double (else hit), Ds double (else stand),
#          P split, R surrender (else hit)

def basic_strategy(player, dealer_up, can_double=True, can_split=True, can_surrender=False) -> str:
    d = value(dealer_up)  # 2..11
    total, soft = hand_total(player)

    if can_split and len(player) == 2 and value(player[0]) == value(player[1]):
        split = {
            11: True,
            10: False,
            9: d in (2, 3, 4, 5, 6, 8, 9),
            8: True,
            7: d <= 7,
            6: d <= 6,
            5: False,
            4: d in (5, 6),
            3: d <= 7,
            2: d <= 7,
        }[value(player[0])]
        if split:
            return "P"

    if soft:
        if total >= 19:
            return "S"
        if total == 18:
            if 3 <= d <= 6:
                return "Ds"
            return "S" if d in (2, 7, 8) else "H"
        if total == 17:
            return "D" if 3 <= d <= 6 else "H"
        if total in (15, 16):
            return "D" if 4 <= d <= 6 else "H"
        if total in (13, 14):
            return "D" if 5 <= d <= 6 else "H"
        return "H"

    if can_surrender and len(player) == 2:
        if total == 16 and d in (9, 10, 11):
            return "R"
        if total == 15 and d == 10:
            return "R"
    if total >= 17:
        return "S"
    if 13 <= total <= 16:
        return "S" if d <= 6 else "H"
    if total == 12:
        return "S" if 4 <= d <= 6 else "H"
    if total == 11:
        return "D" if d <= 10 else "H"
    if total == 10:
        return "D" if d <= 9 else "H"
    if total == 9:
        return "D" if 3 <= d <= 6 else "H"
    return "H"


def with_deviations(player, dealer_up, tc: int, can_double=True, can_split=True, can_surrender=False) -> str:
    """Basic strategy plus the most valuable Hi-Lo index plays (S17).

    tc is the true count rounded down. Surrender plays (the "Fab 4") come first,
    because surrendering beats standing on 16 against a 10.
    """
    total, soft = hand_total(player)
    d = value(dealer_up)
    is_pair = len(player) == 2 and value(player[0]) == value(player[1])

    if can_surrender and len(player) == 2 and not soft and not (is_pair and can_split and value(player[0]) == 8):
        if total == 16 and d in (9, 10, 11):
            return "R"
        if total == 15 and ((d == 10 and tc >= 0) or (d == 9 and tc >= 2) or (d == 11 and tc >= 1)):
            return "R"
        if total == 14 and d == 10 and tc >= 3:
            return "R"

    if not soft and not is_pair:
        if total == 16 and d == 10 and tc >= 0:
            return "S"
        if total == 15 and d == 10 and tc >= 4:
            return "S"
        if total == 12 and d == 3 and tc >= 2:
            return "S"
        if total == 12 and d == 2 and tc >= 3:
            return "S"
        if total == 10 and d in (10, 11) and tc >= 4:
            return "D"
    if is_pair and can_split and value(player[0]) == 10:
        if d == 5 and tc >= 5:
            return "P"
        if d == 6 and tc >= 4:
            return "P"
    return basic_strategy(player, dealer_up, can_double, can_split, can_surrender)


def take_insurance(tc: int) -> bool:
    return tc >= 3


MOVES = {"H": "HIT", "S": "STAND", "P": "SPLIT", "R": "SURRENDER"}


def resolve(action: str, can_double: bool) -> str:
    """Turn D/Ds into a playable move when doubling isn't allowed."""
    if action == "D":
        return "DOUBLE" if can_double else "HIT"
    if action == "Ds":
        return "DOUBLE" if can_double else "STAND"
    return MOVES[action]


def advise(player, dealer_up, shoe: Shoe, can_double=True, can_split=True, can_surrender=False) -> str:
    a = with_deviations(player, dealer_up, shoe.tc, can_double, can_split, can_surrender)
    return resolve(a, can_double)
