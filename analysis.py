"""Analyse the Cookie Cats gate experiment and write the results, charts and dashboard."""
import hashlib
import json
import urllib.request
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu

from abtest import gap_split, holm, sample_ratio_p, sample_size, two_proportions, worst_case_gaps

URL = ("https://raw.githubusercontent.com/ryanschaub/"
       "Mobile-Games-A-B-Testing-with-Cookie-Cats/master/cookie_cats.csv")
SHA256 = "5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd"
GATE = 30  # with fewer rounds than this, a player cannot have reached either gate
MAX_ROUNDS = 10_000  # one account logged 49,854 rounds in 14 days; the next highest is 2,961
ROOT = Path(__file__).parent
DATA, OUT = ROOT / "data" / "cookie_cats.csv", ROOT / "output"
COLORS = {"gate_30": "#6a4ce2", "gate_40": "#f47230"}


def load():
    if not DATA.exists():
        DATA.parent.mkdir(exist_ok=True)
        urllib.request.urlretrieve(URL, DATA)
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"{DATA} is not the expected file. Delete it and run again.")
    df = pd.read_csv(DATA)
    assert df.userid.is_unique and df.notna().all().all()
    assert set(df.version) == {"gate_30", "gate_40"} and (df.sum_gamerounds >= 0).all()
    return df


def counts(df, metric):
    """(x_control, n_control, x_treatment, n_treatment) for a yes/no metric."""
    g = df.groupby("version")[metric].agg(["sum", "count"])
    return tuple(int(g.loc[v, c]) for v in ("gate_30", "gate_40") for c in ("sum", "count"))


def bootstrap_mean_gap(control, treatment, draws=2000, seed=7):
    rng = np.random.default_rng(seed)
    gaps = [rng.choice(treatment, len(treatment)).mean() - rng.choice(control, len(control)).mean()
            for _ in range(draws)]
    return np.percentile(gaps, [2.5, 97.5]).tolist()


def analyse(df):
    low, high = df[df.sum_gamerounds < GATE], df[df.sum_gamerounds >= GATE]
    d1, d7 = counts(df, "retention_1"), counts(df, "retention_7")
    low7, high7 = counts(low, "retention_7"), counts(high, "retention_7")

    kept = df[df.sum_gamerounds < MAX_ROUNDS]
    rounds = {v: kept.loc[kept.version == v, "sum_gamerounds"].to_numpy() for v in COLORS}
    c, t = rounds["gate_30"], rounds["gate_40"]
    rounds_p = float(mannwhitneyu(c, t).pvalue)

    day1, day7 = two_proportions(*d1), two_proportions(*d7)
    adjusted = holm([day7["p"], day1["p"], rounds_p])
    at_gate = two_proportions(*high7)
    return {
        "players": len(df),
        "quality": {
            "zero_rounds": int((df.sum_gamerounds == 0).sum()),
            "zero_rounds_but_retained": int(
                ((df.sum_gamerounds == 0) & (df.retention_1 | df.retention_7)).sum()),
            "outliers": int((df.sum_gamerounds >= MAX_ROUNDS).sum()),
        },
        "split": {"n_control": d7[1], "n_treatment": d7[3], "p": sample_ratio_p(d7[1], d7[3]),
                  "p_before_gate": sample_ratio_p(low7[1], low7[3]),
                  "p_at_gate": sample_ratio_p(high7[1], high7[3]),
                  "worst_case": worst_case_gaps(*d7)},
        "day7": day7 | {"p_holm": adjusted[0]},
        "day1": day1 | {"p_holm": adjusted[1]},
        "before_gate": two_proportions(*low7),
        "at_gate": at_gate,
        "gap_split": gap_split(low7, high7),
        "rounds": {"control_mean": float(c.mean()), "treatment_mean": float(t.mean()),
                   "control_median": float(np.median(c)), "treatment_median": float(np.median(t)),
                   "diff": float(t.mean() - c.mean()), "ci": bootstrap_mean_gap(c, t),
                   "p": rounds_p, "p_holm": adjusted[2]},
        "rerun": {"per_group_at_gate": sample_size(at_gate["control"], at_gate["diff"]),
                  "share_at_gate": len(high) / len(df)},
    }


def charts(df, r):
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    images = OUT / "images"
    images.mkdir(parents=True, exist_ok=True)

    rows = [("All players", r["day7"]), (f"Under {GATE} rounds (never saw a gate)", r["before_gate"]),
            (f"{GATE}+ rounds (could see a gate)", r["at_gate"])]
    fig, ax = plt.subplots(figsize=(8.5, 3))
    for y, (_, e) in enumerate(rows):
        ax.plot([e["low"] * 100, e["high"] * 100], [y, y], color="#514b66", lw=2)
        ax.plot(e["diff"] * 100, y, "o", color="#514b66", ms=9)
        ax.text(0.45, y, f"{e['diff'] * 100:+.2f} pts, p = {e['p']:.3f}", va="center")
    ax.axvline(0, color="#999", ls="--", lw=1)
    ax.set(yticks=range(3), yticklabels=[n for n, _ in rows], xlim=(-2.2, 1.5),
           xlabel="Day-7 retention, gate 40 minus gate 30 (percentage points, 95% interval)")
    ax.invert_yaxis()
    fig.savefig(images / "day7_effect.png", dpi=150, bbox_inches="tight")

    fig, ax = plt.subplots(figsize=(8.5, 3.4))
    for v, color in COLORS.items():
        s = df.loc[df.version == v, "sum_gamerounds"].value_counts(normalize=True).sort_index()
        ax.plot(s.loc[15:60] * 100, color=color, lw=2, label=v.replace("_", " "))
    ax.axvline(30, color="#999", ls="--", lw=1)
    ax.axvline(40, color="#999", ls="--", lw=1)
    ax.set(xlabel="Rounds played in the first 14 days", ylabel="Share of players (%)", ylim=0)
    ax.legend(frameon=False)
    fig.savefig(images / "rounds_near_gate.png", dpi=150, bbox_inches="tight")


def dashboard(df, r):
    """Embed players, day-1 and day-7 returners per round count, so the page can recompute live."""
    g = df.groupby(["version", "sum_gamerounds"]).agg(
        n=("userid", "size"), d1=("retention_1", "sum"), d7=("retention_7", "sum")).reset_index()
    pairs = df.groupby(["version", "retention_1", "retention_7"]).size()
    data = {
        "rows": {v: g[g.version == v].iloc[:, 1:].values.tolist() for v in COLORS},
        "patterns": {v: [int(pairs[v, a, b]) for a, b in
                         ((True, True), (True, False), (False, True), (False, False))]
                     for v in COLORS},
        "r": r,
    }
    page = (ROOT / "dashboard_template.html").read_text(encoding="utf-8")
    (OUT / "dashboard.html").write_text(
        page.replace("/*DATA*/null", json.dumps(data, separators=(",", ":"))), encoding="utf-8")


if __name__ == "__main__":
    players = load()
    results = analyse(players)
    charts(players, results)
    (OUT / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    dashboard(players, results)
    print(json.dumps(results, indent=2))
