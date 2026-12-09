"""Blackjack table simulator, one player heads-up against the dealer.

Fixed rules (they match the strategy tables in brain.py): dealer stands on soft
17, dealer peeks for blackjack, double on any two cards including after a split,
resplit to 4 hands, split aces get one card each and cannot be resplit.
Configurable: decks, penetration, late surrender, blackjack payout.

Money is in betting units. A "round" is one deal, including any split hands.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .brain import HI_LO, VALUE, basic_strategy, hand_total, resolve, take_insurance, with_deviations

ONE_DECK = [r for r in ["2", "3", "4", "5", "6", "7", "8", "9", "10", "10", "10", "10", "A"] for _ in range(4)]


@dataclass(frozen=True)
class Rules:
    decks: int = 6
    penetration: float = 0.75  # share of the shoe dealt before a reshuffle
    surrender: bool = False    # late surrender
    blackjack_pays: float = 1.5
    max_hands: int = 4


@dataclass(frozen=True)
class Player:
    name: str
    counts: bool = False   # use count-based plays and insurance
    max_units: int = 1     # 1 means a flat bet
    units_per_tc: int = 2  # bet ramp: 1 unit up to true count 1, then this many units per point, capped
    # Team "big player": joins a shoe when the true count reaches entry_tc and leaves when it falls
    # below exit_tc. Other rounds are played by a spotter at 1 unit with basic strategy.
    entry_tc: int | None = None
    exit_tc: int = 1

    def bet(self, tc: int) -> int:
        return max(1, min(self.max_units, self.units_per_tc * (tc - 1)))


class Table:
    def __init__(self, rules: Rules, player: Player, seed: int) -> None:
        self.rules, self.player = rules, player
        self.rng = random.Random(seed)
        self.shoe = ONE_DECK * rules.decks
        self.cut = int(len(self.shoe) * rules.penetration)
        self.seat: bool | None = None  # set by a multi-table team: True = big player seated, False = spotter
        self.shuffle()

    def shuffle(self) -> None:
        self.rng.shuffle(self.shoe)
        self.pos = 0
        self.rc = 0
        self.big_in = False

    def ready(self) -> None:
        """Reshuffle now if the cut card has come out, so the count is current before seating decisions."""
        if self.pos >= self.cut:
            self.shuffle()

    def draw(self, seen: bool = True) -> str:
        card = self.shoe[self.pos]
        self.pos += 1
        if seen:
            self.rc += HI_LO[card]
        return card

    def tc(self) -> int:
        remaining = max(0.5, (len(self.shoe) - self.pos) / 52)
        return math.floor(self.rc / remaining)

    def decide(self, cards, up, can_double, can_split, can_surrender) -> str:
        if self.counting:
            a = with_deviations(cards, up, self.tc(), can_double, can_split, can_surrender)
        else:
            a = basic_strategy(cards, up, can_double, can_split, can_surrender)
        return resolve(a, can_double)

    def play_round(self) -> tuple[float, int]:
        """Play one round. Returns (net result, initial bet), both in units."""
        if self.pos >= self.cut:
            self.shuffle()
        r, p = self.rules, self.player
        tc = self.tc()
        if self.seat is not None:
            big = self.seat
        elif p.entry_tc is None:
            big = True
        else:
            if not self.big_in and tc >= p.entry_tc:
                self.big_in = True
            elif self.big_in and tc < p.exit_tc:
                self.big_in = False
            big = self.big_in
        self.last_big = big  # who played this round: the player (or big player) or the spotter
        self.counting = p.counts and big
        bet = p.bet(tc) if big else 1

        first = self.draw()
        up = self.draw()
        second = self.draw()
        hole = self.draw(seen=False)
        net = 0.0

        insurance = bet / 2 if up == "A" and self.counting and take_insurance(self.tc()) else 0.0
        dealer_bj = VALUE[up] + VALUE[hole] == 21
        player_bj = VALUE[first] + VALUE[second] == 21

        if dealer_bj:  # the dealer peeks with an ace or a ten up
            self.rc += HI_LO[hole]
            return (0.0 if player_bj else -bet) + 2 * insurance, bet
        net -= insurance
        if player_bj:
            self.rc += HI_LO[hole]
            return net + bet * r.blackjack_pays, bet

        # Each hand: [cards, bet, from split aces, surrendered]
        hands = [[[first, second], bet, False, False]]
        i = 0
        while i < len(hands):
            hand = hands[i]
            cards = hand[0]
            if len(cards) == 1:  # second card for a split hand
                cards.append(self.draw())
            if hand[2]:
                i += 1
                continue
            while True:
                total, _ = hand_total(cards)
                if total >= 21:
                    break
                two = len(cards) == 2
                can_split = (two and VALUE[cards[0]] == VALUE[cards[1]] and len(hands) < r.max_hands)
                can_surrender = r.surrender and two and len(hands) == 1
                move = self.decide(cards, up, two, can_split, can_surrender)
                if move == "STAND":
                    break
                if move == "HIT":
                    cards.append(self.draw())
                elif move == "DOUBLE":
                    hand[1] *= 2
                    cards.append(self.draw())
                    break
                elif move == "SURRENDER":
                    hand[3] = True
                    break
                elif move == "SPLIT":
                    aces = cards[0] == "A"
                    hands.append([[cards.pop()], hand[1], aces, False])
                    cards.append(self.draw())
                    if aces:
                        hand[2] = True
                        break
            i += 1

        self.rc += HI_LO[hole]
        dealer = [up, hole]
        live = [h for h in hands if not h[3] and hand_total(h[0])[0] <= 21]
        if live:
            while hand_total(dealer)[0] < 17:
                dealer.append(self.draw())
        dt = hand_total(dealer)[0]

        for cards, b, _, surrendered in hands:
            pt = hand_total(cards)[0]
            if surrendered:
                net -= b / 2
            elif pt > 21:
                net -= b
            elif dt > 21 or pt > dt:
                net += b
            elif pt < dt:
                net -= b
        return net, bet


def _stats() -> dict:
    return {"rounds": 0, "net": 0.0, "net_sq": 0.0, "wagered": 0.0}


def simulate(rules: Rules, player: Player, rounds: int, seed: int) -> dict:
    """Totals for one batch: "big" is the player (or big player), "spot" the spotter.
    Combine batches with combine()."""
    t = Table(rules, player, seed)
    out = {"rounds": rounds, "big": _stats(), "spot": _stats()}
    for _ in range(rounds):
        net, bet = t.play_round()
        s = out["big" if t.last_big else "spot"]
        s["rounds"] += 1
        s["net"] += net
        s["net_sq"] += net * net
        s["wagered"] += bet
    return out


def combine(batches: list[dict], role: str = "big") -> dict:
    """Stats for one role across batches: per round played, share of all rounds, edge with a 95% range."""
    total_rounds = sum(b["rounds"] for b in batches)
    parts = [b[role] for b in batches if b[role]["rounds"]]
    n = sum(b["rounds"] for b in parts)
    if n == 0:
        return {"rounds": 0, "share": 0.0}
    net = sum(b["net"] for b in parts)
    wagered = sum(b["wagered"] for b in parts)
    mean = net / n
    var = sum(b["net_sq"] for b in parts) / n - mean ** 2
    edges = [b["net"] / b["wagered"] for b in parts]
    k = len(edges)
    if k > 1:
        m = sum(edges) / k
        se = math.sqrt(sum((e - m) ** 2 for e in edges) / (k - 1) / k)
    else:
        se = float("nan")
    return {"rounds": n, "share": n / total_rounds, "mean": mean, "sd": math.sqrt(var),
            "avg_bet": wagered / n, "per_100_all": 100 * net / total_rounds,
            "edge": net / wagered, "edge_lo": net / wagered - 1.96 * se, "edge_hi": net / wagered + 1.96 * se}
