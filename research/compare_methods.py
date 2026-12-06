"""RESEARCH helper: compares forecasting methods on weeks that were hidden from them.

    python research/compare_methods.py                      # numbers for data/orders.csv, printed
    python research/compare_methods.py --update-research    # ... and written into RESEARCH.md
    python research/compare_methods.py --study 30           # the same comparison on 30 other made-up canteens

For every test week the methods see only the orders before it, forecast its 7 days, and are scored with `mae()`.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from canteen.analysis import clean, load_menu, load_orders  # noqa: E402
from canteen.forecast import (daily_quantities, forecast, future_dates, item_shares, mae,  # noqa: E402
                              trend_and_weekday_matrix)

TEST_WEEKS = 4                      # rolling tests: the last 4 weeks, each forecast from the weeks before it


# ---- the methods: each takes the past per-day quantities and the future dates, returns {iso date: {item: qty}} ----

def last_week_same_day(per_day, future):
    """The simple guess: next Monday = last Monday."""
    last = max(per_day)
    return {d.isoformat(): dict(per_day[last - timedelta(days=(last - d).days % 7 or 7)]) for d in future}


def weekday_average(per_day, future, last_weeks=None):
    """Next Monday = the average of past Mondays (all of them, or only the last `last_weeks`)."""
    out = {}
    for d in future:
        same = [per_day[p] for p in sorted(per_day) if p.weekday() == d.weekday()]
        same = same[-last_weeks:] if last_weeks else same
        out[d.isoformat()] = {i: round(sum(day[i] for day in same) / len(same)) for i in same[0]}
    return out


def moving_average_with_weekday(per_day, future, window=14):
    """Average daily total of the last `window` days, times how busy that weekday usually is; split by item share."""
    days = sorted(per_day)
    totals = {d: sum(per_day[d].values()) for d in days}
    recent = sum(totals[d] for d in days[-window:]) / window
    mean_all = sum(totals.values()) / len(days)
    index = {w: np.mean([totals[d] for d in days if d.weekday() == w]) / mean_all for w in range(7)}
    shares = item_shares(per_day)
    return {d.isoformat(): {i: round(recent * index[d.weekday()] * s) for i, s in shares.items()} for d in future}


def regression_per_item(per_day, future):
    """A straight-line trend plus a level per weekday, fitted separately for every item on its own daily counts."""
    days = sorted(per_day)
    X = trend_and_weekday_matrix(days, days[0])
    Xf = trend_and_weekday_matrix(future, days[0])
    out: dict[str, dict[str, int]] = {d.isoformat(): {} for d in future}
    for item in per_day[days[0]]:
        coef, *_ = np.linalg.lstsq(X, np.array([per_day[d][item] for d in days], float), rcond=None)
        for d, row in zip(future, Xf):
            out[d.isoformat()][item] = max(0, round(float(row @ coef)))
    return out


def regression_total_split_by_item(per_day, future):
    """The method in canteen/forecast.py: log-linear trend + weekday on the daily total, split by item share."""
    orders = [{"ts": _noon(d), "item": i, "qty": q} for d, day in per_day.items() for i, q in day.items() if q]
    return forecast(orders, days=len(future)) if future[0] == max(per_day) + timedelta(days=1) else {}


def _noon(d: date):
    from datetime import datetime
    return datetime(d.year, d.month, d.day, 12)


METHODS = {
    "Simple guess: last week's same day": last_week_same_day,
    "Same-weekday average (all past weeks)": weekday_average,
    "Same-weekday average (last 4 weeks)": lambda pd_, fut: weekday_average(pd_, fut, last_weeks=4),
    "Moving average (14 days) x weekday": moving_average_with_weekday,
    "Regression per item (trend + weekday)": regression_per_item,
    "Regression on daily total, split by item": regression_total_split_by_item,
}


# ---- the test bench ----

def load_per_day(data_dir: Path):
    menu = load_menu(data_dir / "menu.csv")
    return daily_quantities(clean(load_orders(data_dir / "orders.csv"), menu))


def test_weeks(per_day, weeks=TEST_WEEKS):
    """Yield (name, past per-day data, the 7 future dates, the real quantities), oldest test week first."""
    days = sorted(per_day)
    items = per_day[days[0]]
    for w in range(weeks, 0, -1):
        cut = len(days) - 7 * w
        past = {d: per_day[d] for d in days[:cut]}
        future = days[cut:cut + 7]
        actual = {d.isoformat(): {i: per_day[d].get(i, 0) for i in items} for d in future}
        yield f"{future[0]} to {future[-1]}", past, future, actual


def score(per_day, weeks=TEST_WEEKS) -> dict[str, list[float]]:
    """{method name: [MAE for each test week, oldest first]}."""
    results: dict[str, list[float]] = defaultdict(list)
    for _, past, future, actual in test_weeks(per_day, weeks):
        for name, method in METHODS.items():
            results[name].append(mae(method(past, future), actual))
    return dict(results)


# ---- reports ----

def observations(per_day) -> str:
    days = sorted(per_day)
    totals = {d: sum(per_day[d].values()) for d in days}
    mean_all = sum(totals.values()) / len(days)
    names = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
    by_weekday = {w: np.mean([totals[d] for d in days if d.weekday() == w]) for w in range(7)}
    busiest, slowest = max(by_weekday, key=by_weekday.get), min(by_weekday, key=by_weekday.get)
    week_totals = [sum(totals[d] for d in days[i:i + 7]) for i in range(0, len(days) - 6, 7)]
    growth = (week_totals[-1] / week_totals[0]) ** (1 / (len(week_totals) - 1)) - 1
    return (f"- {len(days)} days of clean orders ({days[0]} to {days[-1]}), {mean_all:.0f} items a day on average.\n"
            f"- Busiest weekday: **{names[busiest]}** ({by_weekday[busiest]:.0f} items, {by_weekday[busiest] / mean_all:.2f}x the "
            f"average). Slowest: **{names[slowest]}** ({by_weekday[slowest]:.0f} items, {by_weekday[slowest] / mean_all:.2f}x).\n"
            f"- Weekly totals: {', '.join(map(str, week_totals))}: demand is "
            f"{'growing' if growth > 0 else 'falling'} about **{abs(growth) * 100:.1f}% a week**.\n")


def hidden_week_label(per_day) -> str:
    first, last = [label for label, *_ in test_weeks(per_day)][-1].split(" to ")
    return f"from {first} to {last}"


def results_markdown(per_day) -> str:
    results = score(per_day)
    weeks = [label for label, *_ in test_weeks(per_day)]
    guess = results["Simple guess: last week's same day"]
    chosen = results["Regression on daily total, split by item"]
    lines = [f"MAE = average mistake in items, per item per day (lower is better). Besides the hidden week ({weeks[-1]}) "
             f"I also tested the 3 weeks before it, each time forecasting from the weeks before that week.\n",
             "| Method | Hidden week | Mean of 4 test weeks |", "| --- | --- | --- |"]
    for name, maes in results.items():
        lines.append(f"| {name} | {maes[-1]:.2f} | {np.mean(maes):.2f} |")
    cut = (1 - chosen[-1] / guess[-1]) * 100
    cut_all = (1 - np.mean(chosen) / np.mean(guess)) * 100
    lines.append(f"\n**One number:** on the hidden week the chosen method's error is **{cut:.0f}% lower** than the simple "
                 f"guess ({chosen[-1]:.2f} vs {guess[-1]:.2f}); over all 4 test weeks it is {cut_all:.0f}% lower.\n")
    return "\n".join(lines)


def study(count: int) -> str:
    """The same comparison on `count` other made-up canteens, to see whether one lucky week fooled us."""
    sys.path.insert(0, str(ROOT / "data"))
    from generate import make
    wins = {name: [] for name in METHODS}
    for k in range(count):
        with tempfile.TemporaryDirectory() as tmp:
            make(f"study{k}@example.com", Path(tmp))
            for name, maes in score(load_per_day(Path(tmp))).items():
                wins[name].append(np.mean(maes))
    best_count = sum(1 for k in range(count) if min(wins, key=lambda n: wins[n][k]) == "Regression on daily total, split by item")
    lines = [f"Average over {count} other canteens (mean MAE of the 4 test weeks):\n", "| Method | Mean MAE |", "| --- | --- |"]
    lines += [f"| {name} | {np.mean(v):.2f} |" for name, v in wins.items()]
    lines.append(f"\nThe chosen method had the lowest error in {best_count} of {count} canteens.")
    return "\n".join(lines)


def update_research_md(blocks: dict[str, str]) -> None:
    """Replace the text between <!-- NAME:START --> and <!-- NAME:END --> in RESEARCH.md for each block."""
    path = ROOT / "RESEARCH.md"
    text = path.read_text(encoding="utf-8")
    for name, block in blocks.items():
        start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
        if start not in text or end not in text:
            sys.exit(f"RESEARCH.md has no {name} markers to fill")
        head, rest = text.split(start, 1)
        _, tail = rest.split(end, 1)
        text = f"{head}{start}\n{block.strip()}\n{end}{tail}"
    path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--update-research", action="store_true", help="write the results into RESEARCH.md")
    ap.add_argument("--study", type=int, metavar="N", help="compare on N other made-up canteens instead")
    args = ap.parse_args()
    if args.study:
        print(study(args.study))
    else:
        data = load_per_day(ROOT / "data")
        blocks = {"OBSERVATIONS": observations(data), "RESULTS": results_markdown(data),
                  "HIDDEN_WEEK": hidden_week_label(data)}
        print("\n\n".join(blocks.values()))
        if args.update_research:
            update_research_md(blocks)
            print("\nRESEARCH.md updated")
