"""Statistics for a two-group experiment. Differences are always treatment minus control."""
import math

from scipy.stats import chisquare, norm
from statsmodels.stats.multitest import multipletests


def sample_ratio_p(n_control, n_treatment):
    """P-value for the hypothesis that players were split 50/50."""
    return float(chisquare([n_control, n_treatment]).pvalue)


def two_proportions(x_control, n_control, x_treatment, n_treatment, confidence=0.95):
    """Two-sided z-test (pooled) and a Wald interval (unpooled) for a difference in rates."""
    p_c, p_t = x_control / n_control, x_treatment / n_treatment
    pooled = (x_control + x_treatment) / (n_control + n_treatment)
    z = (p_t - p_c) / math.sqrt(pooled * (1 - pooled) * (1 / n_control + 1 / n_treatment))
    margin = norm.ppf((1 + confidence) / 2) * math.sqrt(
        p_c * (1 - p_c) / n_control + p_t * (1 - p_t) / n_treatment)
    diff = p_t - p_c
    return {"control": p_c, "treatment": p_t, "diff": diff, "low": diff - margin,
            "high": diff + margin, "p": float(2 * norm.sf(abs(z))),
            "n_control": n_control, "n_treatment": n_treatment}


def sample_size(baseline, change, alpha=0.05, power=0.80):
    """Players needed per group to detect an absolute change from the baseline rate."""
    other = baseline + change
    z = norm.ppf(1 - alpha / 2) + norm.ppf(power)
    return math.ceil(z ** 2 * (baseline * (1 - baseline) + other * (1 - other)) / change ** 2)


def holm(p_values):
    """Holm-adjusted p-values, in the original order."""
    return multipletests(p_values, method="holm")[1].tolist()


def worst_case_gaps(x_control, n_control, x_treatment, n_treatment):
    """Range of the gap if the control group lost players until the groups were equal.

    Low end: every missing control player would have been retained. High end: none would.
    """
    missing = n_treatment - n_control
    rate = x_treatment / n_treatment
    return rate - (x_control + missing) / n_treatment, rate - x_control / n_treatment


def gap_split(low, high):
    """Split the overall gap by whether players got far enough to meet the gate.

    low, high: (x_control, n_control, x_treatment, n_treatment) below and above the cutoff.
    Uses the average of the two groups as weights, so the three parts add up exactly.
    """
    lc, lt = low[0] / low[1], low[2] / low[3]
    hc, ht = high[0] / high[1], high[2] / high[3]
    share_c, share_t = high[1] / (low[1] + high[1]), high[3] / (low[3] + high[3])
    reach = (share_c + share_t) / 2
    return {"before_gate": (1 - reach) * (lt - lc),
            "mix": (share_t - share_c) * ((hc + ht) / 2 - (lc + lt) / 2),
            "at_gate": reach * (ht - hc)}
