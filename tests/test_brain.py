import pytest

from bj.brain import Shoe, advise, basic_strategy, hand_total, norm, with_deviations


def test_original_examples():
    s = Shoe()
    assert advise(["10", "6"], "10", s) == "STAND"  # true count 0: stand on 16 vs 10
    s.running_count = -6
    assert advise(["10", "6"], "10", s) == "HIT"
    s.reset()
    assert advise(["A", "7"], "4", s) == "DOUBLE"
    assert advise(["A", "7"], "4", s, can_double=False) == "STAND"
    assert advise(["A", "7"], "9", s) == "HIT"
    assert advise(["8", "8"], "A", s) == "SPLIT"
    assert advise(["9", "9"], "7", s) == "STAND"
    assert advise(["5", "6"], "A", s) == "HIT"
    assert advise(["4", "5", "2"], "6", s) == "DOUBLE"
    assert advise(["10", "2"], "4", s) == "STAND"
    for c in ["2", "3", "4", "5", "6", "K", "A"]:
        s.see(c)
    assert s.running_count == 3


@pytest.mark.parametrize("label,rank", [("Kh", "K"), ("k", "K"), ("10S", "10"), ("T", "10"), ("t", "10"), ("As", "A")])
def test_norm(label, rank):
    assert norm(label) == rank


@pytest.mark.parametrize("bad", ["", "  ", "X", "1", "Zs"])
def test_norm_rejects_bad_labels(bad):
    with pytest.raises(ValueError):
        norm(bad)


def test_surrender_comes_before_standing_on_16_vs_10():
    s = Shoe()
    assert advise(["10", "6"], "10", s, can_surrender=True) == "SURRENDER"
    assert advise(["10", "6"], "10", s, can_surrender=False) == "STAND"
    assert advise(["8", "8"], "10", s, can_surrender=True) == "SPLIT"


def test_fab4_surrender_indices():
    assert with_deviations(["10", "4"], "10", 3, can_surrender=True) == "R"
    assert with_deviations(["10", "4"], "10", 2, can_surrender=True) != "R"
    assert with_deviations(["10", "5"], "9", 2, can_surrender=True) == "R"
    assert with_deviations(["10", "5"], "9", 1, can_surrender=True) == "H"


def test_true_count_rounds_down():
    s = Shoe(decks=6)
    s.running_count = -3  # about -0.5
    assert s.tc == -1
    s.running_count = 3
    assert s.tc == 0


def test_soft_hands():
    assert hand_total(["A", "6"]) == (17, True)
    assert hand_total(["A", "6", "10"]) == (17, False)
    assert hand_total(["A", "A", "9"]) == (21, True)


def test_aces_not_split_when_splitting_not_allowed():
    assert basic_strategy(["A", "A"], "6", can_split=False) == "H"
