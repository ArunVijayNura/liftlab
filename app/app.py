"""LiftLab demo.  streamlit run app/app.py"""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from liftlab.design import pair_cities, plan  # noqa: E402
from liftlab.read import read_test  # noqa: E402
from liftlab.simulate import HISTORY_DAYS, make_sales, run_test  # noqa: E402

BLUE, ORANGE = "#257de0", "#f47230"
st.set_page_config(page_title="LiftLab", page_icon="🧪", layout="wide")
st.title("🧪 LiftLab")
st.markdown("**Did the ads cause those sales, or were they coming anyway?** Switch ads off in some cities and find out.")
st.caption("Sample sales are simulated, so the true answer is known and the method can be checked.")
tab_plan, tab_run, tab_score = st.tabs(["1 · Plan a test", "2 · Run and read one", "How good is it?"])


@st.cache_data(max_entries=50)
def sample(cities: int, seed: int) -> pd.DataFrame:
    return make_sales(cities, seed=seed)


@st.cache_data(max_entries=50, show_spinner="Running fake tests on past sales…")
def planned(history: pd.DataFrame) -> pd.DataFrame:
    return plan(history)


with tab_plan:
    a, b = st.columns([1, 2])
    cities = a.slider("Cities you can use", 10, 100, 40, 2)
    up = b.file_uploader("Or use your own past sales (CSV: a date column, then one column per city)", type="csv")
    try:
        history = pd.read_csv(up, index_col=0, parse_dates=True) if up else sample(cities, 7).iloc[:HISTORY_DAYS]
        p = planned(history)
    except (ValueError, TypeError, pd.errors.ParserError) as err:
        st.error(f"This file can't be used: {err}")
    else:
        four = p.set_index("weeks")["smallest_lift"].get(4, p["smallest_lift"].iloc[-1])
        st.subheader(f"A 4-week test can reliably find a lift of {four:.1%} or more" if 4 in set(p["weeks"]) else f"Smallest lift: {four:.1%}")
        fig = go.Figure(go.Scatter(x=p["weeks"], y=p["smallest_lift"], mode="lines+markers+text",
                                   line={"width": 2, "color": BLUE}, marker={"size": 9},
                                   text=[f"{v:.1%}" for v in p["smallest_lift"]], textposition="top center", cliponaxis=False,
                                   hovertemplate="%{x} weeks: %{y:.1%}<extra></extra>"))
        fig.update_layout(title="Smallest lift the test finds 8 times out of 10", height=330, plot_bgcolor="#ffffff", font_color="#191919",
                          margin={"l": 10, "r": 10, "t": 50, "b": 10})
        fig.update_yaxes(tickformat=".0%", gridcolor="#e7e7e7", range=[0, float(p["smallest_lift"].max()) * 1.35])
        fig.update_xaxes(title="Weeks", tickvals=p["weeks"], showgrid=False, linecolor="#c2c2c2")
        st.plotly_chart(fig, width="stretch")
        st.info("**Add cities before you add weeks.** After a few weeks, waiting longer barely helps, because cities slowly drift apart. "
                "Move the slider to see what more cities do.")
        st.dataframe(pair_cities(history, seed=0).rename(columns={"pair": "Pair", "ads_on": "Keeps ads", "ads_off": "Ads off"}),
                     hide_index=True, height=220)

with tab_run:
    a, b, c, d = st.columns(4)
    truth = a.slider("True lift from ads (hidden in real life)", 0.0, 0.20, 0.08, 0.01, format="percent")
    weeks = b.select_slider("Weeks", [2, 3, 4, 6, 8], 4)
    share = c.slider("Ad spend as a share of sales", 0.01, 0.15, 0.03, 0.01, format="percent")
    margin = d.slider("Profit margin before ads", 0.10, 0.90, 0.60, 0.05, format="percent")
    seed = st.number_input("Market number (random seed)", 1, 9999, 12)
    sales = sample(40, int(seed))
    start = sales.index[HISTORY_DAYS]
    pairs = pair_cities(sales.iloc[:HISTORY_DAYS], int(seed))
    seen = run_test(sales, pairs, weeks, truth)
    spend = float(seen.loc[start:, pairs["ads_on"]].sum().sum()) * share
    r = read_test(seen, pairs, start, spend, break_even=1 / margin)
    (st.success if r.verdict.startswith("Keep") else st.error if r.verdict.startswith("Cut") else st.warning)(f"**{r.verdict}.**")
    m = st.columns(3)
    m[0].metric("Lift from ads", f"{r.lift:.1%}", f"range {r.low:.1%} to {r.high:.1%}", delta_color="off", delta_arrow="off")
    m[1].metric("Sales caused per $1 of ads", f"${r.return_on_ads:.2f}", f"range ${r.return_low:.2f} to ${r.return_high:.2f}",
                delta_color="off", delta_arrow="off")
    m[2].metric("Needed to break even", f"${1 / margin:.2f}", f"at {margin:.0%} margin", delta_color="off", delta_arrow="off")
    window = seen.iloc[HISTORY_DAYS - 56:]
    fig = go.Figure()
    fig.add_vrect(x0=start, x1=window.index[-1], fillcolor="#efefef", line_width=0, layer="below", annotation_text="Ads off in half the cities",
                  annotation_position="top left", annotation_font_color="#666666")
    for name, col, color in (("Cities with ads", "ads_on", BLUE), ("Cities without ads", "ads_off", ORANGE)):
        total = window[pairs[col]].sum(axis=1).rolling(7).mean()
        fig.add_scatter(x=total.index, y=100 * total / window.loc[window.index < start, pairs[col]].sum(axis=1).mean(), name=name, mode="lines",
                        line={"width": 2, "color": color}, hovertemplate="%{y:.0f}")
    fig.update_layout(title="Sales, 7-day average (100 = the 8 weeks before the test)", height=360, hovermode="x unified", plot_bgcolor="#ffffff",
                      font_color="#191919", legend={"orientation": "h", "y": -0.15}, margin={"l": 10, "r": 10, "t": 50, "b": 10})
    fig.update_yaxes(gridcolor="#e7e7e7")
    fig.update_xaxes(showgrid=False, linecolor="#c2c2c2")
    st.plotly_chart(fig, width="stretch")

with tab_score:
    st.markdown("4-week tests in 400 simulated markets of 40 cities, repeated for each true lift. "
                "**Typical miss** is how far off the answer usually is.")
    res = pd.read_csv(ROOT / "data" / "results.csv")
    miss = res.pivot(index="true_lift", columns="method", values="typical_miss")[["Before and after", "Compare cities", "LiftLab"]]
    st.dataframe(miss.reset_index().rename(columns={"true_lift": "True lift"}), hide_index=True, width="stretch",
                 column_config={c: st.column_config.NumberColumn(format="percent") for c in ["True lift", *miss.columns]})
    lab = res[res["method"] == "LiftLab"][["true_lift", "range_holds_truth", "found_an_effect"]]
    lab = lab.set_axis(["True lift", "Range holds the truth", "Test finds an effect"], axis=1)
    st.dataframe(lab, hide_index=True, width="stretch", column_config={c: st.column_config.NumberColumn(format="percent") for c in lab})
    st.markdown("- **Before and after** mixes the ads up with the season.\n- **Compare cities** mixes the ads up with city size.\n"
                "- **A 3% lift is found only half the time.** \"Not clear\" is a real answer, and it does not mean \"no effect\".")
