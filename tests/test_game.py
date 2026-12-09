from bj.game import ONE_DECK, Player, Rules, Table

BASIC = Player("basic")


def rigged(cards, rules=Rules(), player=BASIC):
    """A table whose shoe starts with these cards: player, dealer up, player, dealer hole, then draws."""
    t = Table(rules, player, seed=0)
    t.shoe = list(cards) + ["2"] * 40
    t.pos, t.rc, t.cut = 0, 0, 10 ** 9
    return t


def test_hi_lo_count_is_zero_after_a_whole_shoe():
    t = Table(Rules(decks=6), BASIC, seed=1)
    for _ in range(len(t.shoe)):
        t.draw()
    assert t.rc == 0


def test_shoe_composition():
    assert len(ONE_DECK) == 52 and ONE_DECK.count("10") == 16 and ONE_DECK.count("A") == 4


def test_blackjack_pays_3_to_2_and_6_to_5():
    assert rigged(["A", "9", "K", "7"]).play_round() == (1.5, 1)
    assert rigged(["A", "9", "K", "7"], Rules(blackjack_pays=1.2)).play_round() == (1.2, 1)


def test_dealer_blackjack_after_peek():
    assert rigged(["10", "A", "9", "K"]).play_round() == (-1, 1)   # loses one bet, no double or split
    assert rigged(["A", "A", "K", "K"]).play_round() == (0.0, 1)   # both blackjack: push


def test_dealer_stands_on_soft_17():
    # player 10,8 = 18 stands; dealer A,6 = soft 17 stands
    assert rigged(["10", "A", "8", "6"]).play_round() == (1, 1)


def test_double_wins_two_units():
    # player 6,5 = 11 vs 6: double, draws 10 -> 21; dealer 6,10 then draws 10 -> bust
    assert rigged(["6", "6", "5", "10", "10", "10"]).play_round() == (2, 1)


def test_split_aces_get_one_card_each():
    # A,A vs 6: split; each ace gets one card (9 and 9) -> two 20s; dealer 6,10 draws 7 -> 23 bust
    t = rigged(["A", "6", "A", "10", "9", "9", "7"])
    assert t.play_round() == (2, 1)
    assert t.pos == 7


def test_late_surrender_loses_half():
    # 10,6 vs 10 with surrender; dealer 10,7 (no blackjack)
    assert rigged(["10", "10", "6", "7"], Rules(surrender=True)).play_round() == (-0.5, 1)


def test_insurance_pays_when_counting_at_high_count():
    counter = Player("count", counts=True, max_units=8)
    t = rigged(["10", "A", "9", "K"], player=counter)
    t.rc = 30  # true count about +5 -> bet 8 units, insure 4
    net, bet = t.play_round()
    assert bet == 8 and net == -8 + 2 * 4


def test_bet_ramps():
    p = Player("count", counts=True, max_units=8)
    assert [p.bet(tc) for tc in (-3, 0, 1, 2, 3, 4, 5, 9)] == [1, 1, 1, 2, 4, 6, 8, 8]
    old = Player("count", counts=True, max_units=8, units_per_tc=1)
    assert [old.bet(tc) for tc in (1, 2, 5, 9, 12)] == [1, 1, 4, 8, 8]


def test_big_player_joins_at_entry_and_leaves_below_exit():
    p = Player("big", counts=True, max_units=8, entry_tc=3, exit_tc=1)
    t = rigged([], player=p)
    t.shoe = ["10", "9", "8", "7"] * 4 + ["2"] * 300
    for rc, expect_big in [(0, False), (25, True), (8, True), (0, False), (12, False)]:
        t.rc = rc  # true count is about rc / 6 decks
        t.play_round()
        assert t.last_big is expect_big, (rc, t.tc())


def test_spotter_bets_one_unit_and_never_insures():
    p = Player("big", counts=True, max_units=8, entry_tc=5)
    t = rigged(["10", "A", "9", "K"], player=p)
    t.shoe = ["10", "A", "9", "K"] + ["2"] * 308  # full 6-deck length so the true count is realistic
    t.rc = 18  # true count 3: below entry, so the spotter plays
    net, bet = t.play_round()
    assert (net, bet) == (-1, 1) and t.last_big is False
