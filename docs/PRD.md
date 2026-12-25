# PRD: LiftLab

## Problem

Teams know they should test whether ads work. Many don't, because a test feels risky ("we'll lose sales"), slow, and hard to read. When they do test, it is often a simple pause, and the season decides the answer.

## Users

| User | What they need |
|---|---|
| **Growth lead** | A yes or no on a channel, and what the test will cost |
| **Performance marketer** | A plan they can run without a data scientist |
| **Finance partner** | A range they can trust, not a single flattering number |

*These are starting assumptions. The first step for a real version is to sit in on five budget reviews.*

## Requirements

| # | Requirement | Priority |
|---|---|---|
| 1 | Before the test, say the smallest lift it can find | Must |
| 2 | Choose test cities by a recorded coin flip, not by hand | Must |
| 3 | Always show a range, never one number alone | Must |
| 4 | Turn the result into keep, cut or not clear, using the user's own margin | Must |
| 5 | Refuse bad data with a clear message | Must |
| 6 | Estimate the sales given up during the test | Next |
| 7 | Warn when a city had an unusual event mid-test | Next |

## Metrics

- **North star:** budget decisions made from a finished test.
- **Success:** share of planned tests that end in keep or cut, not "not clear". If this is low, the planner is letting weak tests through.
- **Guardrails:** false alarms on fake tests stay near the promised rate; nobody ends a test early because the first days look good.

## Launch plan

1. **Fake tests first.** Run the planner on a team's past data and show them a test where nothing happened. If it claims an effect, stop.
2. **One channel, one market**, the one where attribution models disagree most.
3. **Agree the decision before the result.** Write down: "if the low end is above break-even we keep it, if the high end is below we cut it."
4. **Repeat** after big changes. A result gets old.

**Do not run a test** when the planner says it can only find a lift bigger than anyone believes. Say no early. It is cheaper.
