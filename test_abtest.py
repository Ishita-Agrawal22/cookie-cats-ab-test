"""Checks against worked examples and published values, not against the code's own formulas."""
import pytest

from abtest import gap_split, holm, sample_ratio_p, sample_size, two_proportions, worst_case_gaps


def test_even_split_is_not_flagged():
    assert sample_ratio_p(500, 500) == pytest.approx(1)


def test_sample_ratio_matches_chi_square_table():
    # Chi-square is 3.841 at p = 0.05 with 1 degree of freedom; 531 vs 469 gives 3.844.
    assert sample_ratio_p(531, 469) == pytest.approx(0.05, abs=0.0005)


def test_two_proportions_worked_example():
    # 60/100 vs 50/100: z = 1.4213, p = 0.155; 95% interval is 10 points plus or minus 13.72.
    r = two_proportions(50, 100, 60, 100)
    assert r["diff"] == pytest.approx(0.10)
    assert r["p"] == pytest.approx(0.155, abs=0.001)
    assert (r["low"], r["high"]) == pytest.approx((-0.0372, 0.2372), abs=0.0005)


def test_difference_is_treatment_minus_control():
    assert two_proportions(20, 100, 10, 100)["diff"] < 0


def test_sample_size_by_hand():
    # (1.960 + 0.842)^2 * (0.50 * 0.50 + 0.60 * 0.40) / 0.10^2 = 384.6, rounded up.
    assert sample_size(0.50, 0.10) == 385


def test_holm_worked_example():
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_worst_case_gaps_worked_example():
    # Control 20/90, treatment 20/100, so 10 control players are missing.
    # None retained: 20% - 20/100 = 0. All retained: 20% - 30/100 = -10 points.
    assert worst_case_gaps(20, 90, 20, 100) == pytest.approx((-0.10, 0.0))


def test_gap_split_adds_up():
    # Half of control reaches the gate and 60% are for treatment, with identical rates in each group,
    # so the whole gap comes from the mix: 0.10 * (0.5 - 0.1) = 0.04.
    s = gap_split(low=(5, 50, 4, 40), high=(25, 50, 30, 60))
    assert s["mix"] == pytest.approx(0.04)
    assert s["before_gate"] == pytest.approx(0)
    assert s["at_gate"] == pytest.approx(0)
