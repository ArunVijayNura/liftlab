import numpy as np
import pandas as pd
import pytest

from liftlab.design import check_panel, pair_cities, plan
from liftlab.read import read_test
from liftlab.simulate import HISTORY_DAYS, make_sales, one_test, run_test


@pytest.fixture(scope="module")
def sales():
    return make_sales(seed=1)


@pytest.fixture(scope="module")
def history(sales):
    return sales.iloc[:HISTORY_DAYS]


def noiseless(cities=10, days=84):
    base = np.arange(1, cities + 1) * 100.0
    return pd.DataFrame(np.tile(base, (days, 1)), index=pd.date_range("2026-01-01", periods=days), columns=[f"c{i}" for i in range(cities)])


def test_exact_answer_when_there_is_no_noise():
    df = noiseless()
    pairs = pair_cities(df.iloc[:56], 0)
    seen = run_test(df, pairs, weeks=4, lift=0.25, start_day=56)
    r = read_test(seen, pairs, df.index[56], ad_spend=1000.0)
    assert r.lift == pytest.approx(0.25)
    assert r.sales_from_ads == pytest.approx(df[pairs["ads_on"]].iloc[56:84].sum().sum() * 0.2)


def test_every_city_is_used_once_and_pairs_are_similar(history):
    pairs = pair_cities(history, 3)
    assert sorted([*pairs["ads_on"], *pairs["ads_off"]]) == sorted(history.columns)
    size = history.tail(56).sum()
    rank = size.rank().astype(int)
    assert all(abs(rank[a] - rank[b]) == 1 for a, b in zip(pairs["ads_on"], pairs["ads_off"], strict=True))


def test_the_coin_flip_depends_on_the_seed(history):
    assert not pair_cities(history, 1).equals(pair_cities(history, 2))
    assert pair_cities(history, 1).equals(pair_cities(history, 1))


def test_a_shared_season_does_not_fool_it():
    df = noiseless()
    df.iloc[56:] *= 1.4  # a festival everywhere
    pairs = pair_cities(df.iloc[:56], 0)
    assert read_test(df, pairs, df.index[56], 1000.0).lift == pytest.approx(0)


def test_the_range_is_honest():
    runs = pd.DataFrame([one_test(50_000 + s, 0.05) for s in range(120)])
    held = ((runs["low"] <= 0.05) & (runs["high"] >= 0.05)).mean()
    assert 0.90 <= held <= 0.99


def test_more_cities_find_smaller_effects():
    few, many = (plan(make_sales(c, seed=4).iloc[:HISTORY_DAYS], (4,))["smallest_lift"][0] for c in (12, 80))
    assert many < few / 1.8


def test_verdicts(sales, history):
    pairs = pair_cities(history, 0)
    seen, start = run_test(sales, pairs, 4, 0.10), sales.index[HISTORY_DAYS]
    on = seen.loc[start:, pairs["ads_on"]].sum().sum()
    assert read_test(seen, pairs, start, on * 0.01).verdict.startswith("Keep")
    assert read_test(seen, pairs, start, on * 0.50).verdict.startswith("Cut")
    assert read_test(seen, pairs, start, on * 0.09).verdict.startswith("Not clear")


@pytest.mark.parametrize("break_it, message", [
    (lambda d: d.drop(d.index[5]), "missing"),
    (lambda d: d.iloc[:, :4], "8 cities"),
    (lambda d: d.mask(d == d.iloc[0, 0]), "no gaps"),
    (lambda d: pd.concat([d, d.iloc[:1]]), "once"),
    (lambda d: d.reset_index(drop=True), "dates"),
])
def test_bad_tables_get_a_clear_error(break_it, message):
    with pytest.raises(ValueError, match=message):
        check_panel(break_it(noiseless()))


def test_too_little_history_and_no_spend_are_refused(sales, history):
    with pytest.raises(ValueError, match="history"):
        plan(history.iloc[:60])
    pairs = pair_cities(history, 0)
    with pytest.raises(ValueError, match="spend"):
        read_test(sales, pairs, sales.index[HISTORY_DAYS], 0)
