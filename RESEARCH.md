# Research note: forecasting the canteen's demand

All numbers below come from my own data (`python data/generate.py --me <my email>`) and can be reproduced with
`python research/compare_methods.py` (`--update-research` rewrites the marked numbers in this file).

## 1. What I noticed in the data

<!-- OBSERVATIONS:START -->
- 63 days of clean orders (2026-07-09 to 2026-09-09), 105 items a day on average.
- Busiest weekday: **Wed** (152 items, 1.45x the average). Slowest: **Sun** (32 items, 0.30x).
- Weekly totals: 566, 567, 681, 675, 720, 779, 835, 880, 908: demand is growing about **6.1% a week**.
<!-- OBSERVATIONS:END -->

So a good forecast needs **two** things: a level for each weekday, and a trend over the weeks. A plain average of all
past days would be too high on Sundays and too low on Wednesdays.

## 2. The methods I compared

I hid my last 7 days (<!-- HIDDEN_WEEK:START -->
from 2026-09-03 to 2026-09-09
<!-- HIDDEN_WEEK:END -->), forecast them from the weeks before, and measured the error with `mae()`.

| Method | How it works, in one line |
| --- | --- |
| Simple guess: last week's same day | Next Monday = last Monday |
| Same-weekday average (all past weeks) | Next Monday = the average of all past Mondays, per item |
| Same-weekday average (last 4 weeks) | The same, but only the last 4 Mondays |
| Moving average (14 days) x weekday | Average daily total of the last 14 days, times how busy that weekday usually is, split between items by their share |
| Regression per item (trend + weekday) | For every item separately: a straight line through time plus a level per weekday (least squares) |
| **Regression on daily total, split by item** (chosen) | One model for the canteen's total per day: `log(total) = a + b x day + level of the weekday`, then split between items by their share of past sales |

<!-- RESULTS:START -->
MAE = average mistake in items, per item per day (lower is better). Besides the hidden week (2026-09-03 to 2026-09-09) I also tested the 3 weeks before it, each time forecasting from the weeks before that week.

| Method | Hidden week | Mean of 4 test weeks |
| --- | --- | --- |
| Simple guess: last week's same day | 4.13 | 4.26 |
| Same-weekday average (all past weeks) | 3.27 | 3.47 |
| Same-weekday average (last 4 weeks) | 3.36 | 3.58 |
| Moving average (14 days) x weekday | 2.76 | 3.18 |
| Regression per item (trend + weekday) | 3.23 | 3.52 |
| Regression on daily total, split by item | 2.79 | 3.22 |

**One number:** on the hidden week the chosen method's error is **33% lower** than the simple guess (2.79 vs 4.13); over all 4 test weeks it is 24% lower.
<!-- RESULTS:END -->

### Does one lucky week decide it? (30 other made-up canteens)

One test week is noisy, so I repeated the same 4-week test on 30 other canteens made with `generate.py` (command:
`python research/compare_methods.py --study 30`; mean MAE over the 4 test weeks):

| Method | Mean MAE |
| --- | --- |
| Simple guess: last week's same day | 4.16 |
| Same-weekday average (all past weeks) | 3.30 |
| Same-weekday average (last 4 weeks) | 3.35 |
| Regression per item (trend + weekday) | 3.36 |
| Moving average (14 days) x weekday | 3.07 |
| **Regression on daily total, split by item** (chosen) | 3.10 |

## 3. What I chose and why

I chose **regression on the daily total, split by item**.

- **Accuracy:** it cuts the error of the simple guess by about a quarter, and on average it beats the same-weekday averages
  and the per-item regression (it is not the best method in every single canteen: the differences are small).
- **Honest caveat:** the 14-day moving average x weekday is as good. The two are within about 1% of each other, which is
  smaller than the week-to-week noise, so on accuracy alone I cannot separate them. I did not pick on one lucky week.
- **Why regression then:** it models the two things I saw in the data directly. The manager can read it as "a normal
  Wednesday is X, and every day demand grows by Y%". The moving average only follows the trend with a delay, and it
  needs whole weeks to get the weekday levels right.
- **Why not one regression per item:** an item sells only about 3 to 10 a day, so the counts are very noisy
  (Poisson noise) and 8 parameters per item are fitted to a few dozen points. Fitting the total (about 100 a day) is
  much steadier, and in this data an item's share of sales hardly moves.
- **Easy to explain to the manager:** yes: busy weekdays, a growth rate, and each item's usual share.

## 4. One number that shows it works

See "One number" under the table in section 2: the chosen method's error against the simple guess on the hidden week.

## 5. What I would try next

- Holidays, exam weeks and weather: a canteen is quiet in vacations, and no weekday pattern can predict that.
- Cooking quantity is not the same as the best guess: running out costs lost sales, throwing away costs food. With real
  costs, I would cook a little above or below the expected number (a quantile, not the average).
- Check the growth: a straight trend in the log cannot go on for ever, so with a longer history I would let it flatten.
