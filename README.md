# 🧪 LiftLab

**Did the ads cause those sales, or were they coming anyway?** LiftLab plans a test that switches ads off in some cities, then reads the result with an honest range and a plain verdict.

**[▶ Try it live](https://liftlab-geotest.streamlit.app/)** · [![CI](https://github.com/ArunVijayNura/liftlab/actions/workflows/ci.yml/badge.svg)](https://github.com/ArunVijayNura/liftlab/actions/workflows/ci.yml)

![Reading a test](docs/img/read.png)

> The sample markets are simulated, so the true answer is known and the method can be checked against it.

## Why a test

Attribution reports show who clicked before buying. They can't show who would have bought without the ad ([AttributionLab](https://github.com/ArunVijayNura/attributionlab) shows how badly that can go). Turning ads off for some people is the direct way to find out, and cities are the easiest groups to switch.

## Does it work?

4-week tests in 400 simulated markets of 40 cities:

| How you measure | Typical miss |
|---|--:|
| Before and after: "sales fell when we paused ads" | 14 points |
| Compare cities with and without ads | 5 points |
| **LiftLab: matched pairs, change against change** | **1 point** |

The range LiftLab gives held the true answer in **95.5%** of markets, against a promised 95%. When ads did nothing, it wrongly claimed a positive effect 2% of the time.

## What I found

1. **Add cities before you add weeks.** Going from 2 weeks to 8 only improves the smallest detectable lift from 4.5% to 4.2%. Cities slowly drift apart, so waiting stops helping.
2. **"Not clear" is not "no effect".** A true 3% lift is found only half the time. The planner says so *before* you spend the money.
3. **Lift is not the decision. Payback is.** Ads can clearly work and still lose money. The verdict compares the low and high ends with your break-even point.

![Planning a test](docs/img/plan.png)

## How it works

1. **Plan.** Runs fake tests on your past sales, where nothing really changed, to measure natural noise. This gives the smallest lift you could find.
2. **Pair.** Matches cities of similar size, then flips a coin to choose which one in each pair goes dark.
3. **Read.** Compares growth within each pair, so seasons and festivals that hit every city cancel out.
4. **Decide.** Keep, cut, or not clear yet.

## Try it

```bash
git clone https://github.com/ArunVijayNura/liftlab && cd liftlab
pip install -e ".[app,dev]"
streamlit run app/app.py
pytest                        # 13 tests
python -m liftlab.simulate    # rebuild the results table
```

With your own data (dates down the side, one column per city):

```python
import pandas as pd
from liftlab.design import pair_cities, plan
from liftlab.read import read_test

sales = pd.read_csv("sales.csv", index_col=0, parse_dates=True)
print(plan(sales))                       # what can I detect?
pairs = pair_cities(sales, seed=2026)    # save this before the test starts
# ...run the test, then load the updated file:
print(read_test(sales, pairs, pd.Timestamp("2027-02-01"), ad_spend=50_000, break_even=1.7))
```

## Product docs

- [PRD](docs/PRD.md): users, requirements, metrics, launch plan
- [Decisions and limits](docs/DECISIONS.md): choices, and what this does not prove

MIT licence.
