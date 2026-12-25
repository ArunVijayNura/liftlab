"""After the test: one estimate, one honest range, and a plain verdict."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats

from liftlab.design import PRE_DAYS, check_panel, pair_gaps


@dataclass(frozen=True)
class Reading:
    lift: float  # extra sales caused by ads, as a share of sales without ads
    low: float
    high: float
    sales_from_ads: float  # in the cities that kept ads, during the test
    sales_from_ads_low: float
    sales_from_ads_high: float
    return_on_ads: float  # sales caused per $1 of ads
    return_low: float
    return_high: float
    verdict: str


def read_test(sales: pd.DataFrame, pairs: pd.DataFrame, start: pd.Timestamp, ad_spend: float, break_even: float = 1.0) -> Reading:
    """``ad_spend``: ads in the ads-on cities during the test. ``break_even``: sales needed per $1 of ads to make money."""
    if ad_spend <= 0:
        raise ValueError("ad spend must be more than zero")
    sales = check_panel(sales)
    pre, during = sales[sales.index < start].tail(PRE_DAYS), sales[sales.index >= start]
    if len(pre) < PRE_DAYS or len(during) < 7:
        raise ValueError(f"need {PRE_DAYS} days before the test and at least 7 days of it")
    gaps = pair_gaps(pre, during, pairs)
    mean, se = gaps.mean(), gaps.std(ddof=1) / np.sqrt(len(gaps))
    t = stats.t.ppf(0.975, len(gaps) - 1)
    lift, low, high = (float(np.expm1(mean + k * t * se)) for k in (0, -1, 1))

    seen = float(during[pairs["ads_on"]].sum().sum())
    caused = [seen * (1 - 1 / (1 + x)) for x in (lift, low, high)]
    back = [c / ad_spend for c in caused]
    if back[1] > break_even:
        verdict = "Keep the ads: even the low end pays back"
    elif back[2] < break_even:
        verdict = "Cut the ads: even the high end does not pay back"
    else:
        verdict = "Not clear yet: the range includes break-even"
    return Reading(lift, low, high, *caused, *back, verdict)
