# Decisions and limits

## Decisions

**Matched pairs and a simple t-test, not a complex model.** A growth lead can explain it in one sentence: "similar cities, one kept ads, compare the change." Methods such as synthetic control can be more precise with few cities. They are the next thing to compare.

**Switch ads off, not on.** It answers the question people actually have about money they already spend.

**Eight weeks of history.** Long enough to steady the comparison, short enough that cities haven't changed much.

**Ask for margin.** A 9% lift sounds like a win. Whether it pays depends on ad spend and profit per sale.

## How it was tested

- 400 simulated markets, 40 cities, 4-week tests. The same 400 markets were reused for true lifts of 0%, 3%, 5% and 8%, so these are not 1,600 independent tests.
- With 400 markets, the 95.5% figure is itself uncertain by about 2 points either way.
- The markets include weekly rhythm, a shared season, daily noise and slow drift in each city.
- All results: [results.csv](../data/results.csv).

## What this does not prove

- **Real cities are messier.** Local festivals, stock-outs and competitor offers are not simulated. They would widen the range.
- **The noise level is mine.** The lift you can detect depends on your own sales. Use the planner on real history, not the numbers in this README.
- It assumes ads in one city don't affect another. Commuters and national media break that.
- It measures sales during the test. Ads that build slowly, or whose effect lasts after they stop, will look weaker than they are.
- Each pair counts equally, so the answer describes a typical city, not the biggest one.
