"""Before the test: pair up similar cities, pick which half goes dark, and say what the test can detect."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

PRE_DAYS = 56  # eight weeks of history to compare against


def check_panel(sales: pd.DataFrame) -> pd.DataFrame:
    """Wide table, one row per day and one column per city. Raises a clear error if it can't be used."""
    if not isinstance(sales.index, pd.DatetimeIndex):
        raise ValueError("the first column must be dates")
    if sales.index.has_duplicates:
        raise ValueError("each date may appear only once")
    sales = sales.sort_index()
    if len(pd.date_range(sales.index[0], sales.index[-1])) != len(sales):
        raise ValueError("some days are missing")
    if sales.isna().any().any() or (sales < 0).any().any():
        raise ValueError("sales must be zero or more, with no gaps")
    if sales.shape[1] < 8:
        raise ValueError("at least 8 cities are needed")
    return sales


def pair_cities(history: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Pairs cities of similar size, then a coin flip decides which one stops seeing ads."""
    order = history.tail(PRE_DAYS).sum().sort_values(ascending=False).index
    order = order[: len(order) // 2 * 2]  # an odd city out is left alone
    flip = np.random.default_rng(seed).integers(0, 2, len(order) // 2)
    return pd.DataFrame([{"pair": i, "ads_on": order[2 * i + f], "ads_off": order[2 * i + 1 - f]} for i, f in enumerate(flip)])


def pair_gaps(pre: pd.DataFrame, during: pd.DataFrame, pairs: pd.DataFrame) -> np.ndarray:
    """For each pair: growth of the city with ads minus growth of the city without, on a log scale."""
    growth = np.log(during.mean()) - np.log(pre.mean())
    if not np.isfinite(growth[[*pairs["ads_on"], *pairs["ads_off"]]]).all():
        raise ValueError("a city has no sales in one of the periods; drop it or use longer periods")
    return growth[pairs["ads_on"]].to_numpy() - growth[pairs["ads_off"]].to_numpy()


def plan(history: pd.DataFrame, weeks: tuple[int, ...] = (2, 3, 4, 6, 8), power: float = 0.8) -> pd.DataFrame:
    """Smallest lift each test length can reliably detect, from fake tests run on past data where nothing changed."""
    history = check_panel(history)
    rows = []
    for w in weeks:
        days, noise = 7 * w, []
        for end in range(len(history), PRE_DAYS + days - 1, -7):  # slide a fake test back through history
            pre, during = history.iloc[end - days - PRE_DAYS : end - days], history.iloc[end - days : end]
            pairs = pair_cities(pre, seed=0)
            noise.append(np.var(pair_gaps(pre, during, pairs), ddof=1))
        if not noise:
            continue
        n = history.shape[1] // 2
        se = np.sqrt(np.mean(noise) / n)
        need = stats.t.ppf(0.975, n - 1) + stats.t.ppf(power, n - 1)
        off_share = float(history[pairs["ads_off"]].tail(PRE_DAYS).sum().sum() / history.tail(PRE_DAYS).sum().sum())
        rows.append({"weeks": w, "pairs": n, "smallest_lift": float(np.expm1(need * se)), "share_of_sales_without_ads": off_share})
    if not rows:
        raise ValueError(f"need at least {PRE_DAYS + 7 * min(weeks)} days of history")
    return pd.DataFrame(rows)
