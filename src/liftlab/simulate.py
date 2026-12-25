"""Made-up city sales with a known answer, to check the method before trusting it.

    python -m liftlab.simulate   # writes data/results.csv
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from liftlab.design import PRE_DAYS, pair_cities, plan
from liftlab.read import read_test

RESULTS = Path(__file__).resolve().parents[2] / "data" / "results.csv"
HISTORY_DAYS = 182


def make_sales(cities: int = 40, days: int = HISTORY_DAYS + 56, seed: int = 0) -> pd.DataFrame:
    """Daily sales per city while ads run everywhere: size, weekly rhythm, a shared season, and each city's own drift."""
    rng = np.random.default_rng(seed)
    size = rng.lognormal(8, 0.8, cities)
    t = np.arange(days)
    week = np.array([0.92, 0.90, 0.94, 0.98, 1.06, 1.14, 1.06])[t % 7]
    season = 1 + 0.18 * np.sin(2 * np.pi * (t - rng.uniform(0, 120)) / 120) + 0.0006 * t
    drift = np.zeros((days, cities))
    shocks = rng.normal(0, 0.012, (days, cities))
    for d in range(1, days):
        drift[d] = 0.97 * drift[d - 1] + shocks[d]
    noise = rng.normal(0, 0.08, (days, cities))
    sales = size * week[:, None] * season[:, None] * np.exp(drift + noise)
    return pd.DataFrame(sales.round(2), index=pd.date_range("2026-03-02", periods=days), columns=[f"City {i + 1:02d}" for i in range(cities)])


def run_test(sales: pd.DataFrame, pairs: pd.DataFrame, weeks: int, lift: float, start_day: int = HISTORY_DAYS) -> pd.DataFrame:
    """The same sales, but the ads-off cities lose whatever the ads used to add."""
    out = sales.iloc[: start_day + 7 * weeks].copy()
    out.iloc[start_day:, out.columns.get_indexer(pairs["ads_off"])] /= 1 + lift
    return out


def one_test(seed: int, lift: float, weeks: int = 4) -> dict:
    sales = make_sales(seed=seed)
    history, start = sales.iloc[:HISTORY_DAYS], sales.index[HISTORY_DAYS]
    pairs = pair_cities(history, seed)
    seen = run_test(sales, pairs, weeks, lift)
    r = read_test(seen, pairs, start, ad_spend=1.0)
    # The two shortcuts people take instead.
    off, on = seen[pairs["ads_off"]], seen[pairs["ads_on"]]
    before, during = seen.index < start, seen.index >= start
    last = before & (seen.index >= start - pd.Timedelta(days=7 * weeks))
    return {"true": lift, "LiftLab": r.lift, "low": r.low, "high": r.high,
            "Before and after": off[last].to_numpy().sum() / off[during].to_numpy().sum() - 1,
            "Compare cities": on[during].to_numpy().sum() / off[during].to_numpy().sum() - 1}


def evaluate(tests: int = 400, weeks: int = 4) -> pd.DataFrame:
    """Many fake tests per true lift. The seeds were never used while building the method."""
    rows = []
    for lift in (0.0, 0.03, 0.05, 0.08):
        df = pd.DataFrame([one_test(10_000 + s, lift, weeks) for s in range(tests)])
        found = df["low"] > 0
        for m in ("Before and after", "Compare cities", "LiftLab"):
            err = df[m] - lift
            row = {"true_lift": lift, "method": m, "average_answer": df[m].mean(), "typical_miss": err.abs().median(),
                   "worst_5pct_miss": err.abs().quantile(0.95)}
            if m == "LiftLab":
                row |= {"range_holds_truth": ((df["low"] <= lift) & (df["high"] >= lift)).mean(), "found_an_effect": found.mean()}
            rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    plans = pd.concat([plan(make_sales(seed=s).iloc[:HISTORY_DAYS]) for s in range(20_000, 20_020)])
    print("Smallest lift found 80% of the time, average of 20 markets\n", plans.groupby("weeks")["smallest_lift"].mean().round(4).to_string())
    table = evaluate().round(4)
    RESULTS.parent.mkdir(exist_ok=True)
    table.to_csv(RESULTS, index=False)
    print("\n", table.to_string(index=False), f"\n\npre-period {PRE_DAYS} days")
