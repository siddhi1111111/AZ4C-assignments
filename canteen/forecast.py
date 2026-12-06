"""Part D: forecast how much of each item the canteen will sell, and turn it into a cooking plan.

Write `forecast` and `cooking_plan` so they do exactly what their docstrings say. `mae` is done for you: use it in
RESEARCH.md to compare your methods on a held-back last week of your own data.
You may use the standard library, numpy or pandas (add what you use to requirements.txt).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

import numpy as np

MIN_DAYS_FOR_REGRESSION = 14   # below this, a trend + 7 weekday levels cannot be fitted honestly
WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def forecast(orders: list[dict], days: int = 7) -> dict[str, dict[str, int]]:
    """Predict how many of each item will be sold on each of the `days` days after the last order date.

    `orders` are clean orders (what Part A's clean() returns). Return
    {"YYYY-MM-DD": {item: quantity, ...}, ...} with:

    - exactly `days` dates: the day after the last order date, the day after that, and so on, in date order;
    - every item that appears in `orders`, on every date;
    - each quantity a whole number (int), 0 or more.

    A day between the first and last order date with no orders counts as 0 sold.

    Method (compared with others in RESEARCH.md): the canteen's total quantity per day is modelled as
    exp(a + b * day_number + level of that weekday) - 1, fitted by least squares on log(1 + total) per day.
    The forecast total is then shared between the items by each item's share of all past sales.
    """
    if not orders:
        raise ValueError("cannot forecast without any orders")
    per_day = daily_quantities(orders)
    future = future_dates(sorted(per_day), days)
    totals = forecast_totals([sum(per_day[d].values()) for d in sorted(per_day)], sorted(per_day)[0], future)
    shares = item_shares(per_day)
    return {d.isoformat(): {item: max(0, round(total * share)) for item, share in shares.items()}
            for d, total in zip(future, totals)}


def daily_quantities(orders: list[dict]) -> dict[date, dict[str, int]]:
    """{date: {item: quantity}} for every day from the first to the last order, with quiet days as all zeros."""
    sold: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for o in orders:
        sold[o["ts"].date()][o["item"]] += o["qty"]
    items = sorted({item for day in sold.values() for item in day})
    first, last = min(sold), max(sold)
    every_day = [first + timedelta(days=k) for k in range((last - first).days + 1)]
    return {d: {item: sold[d].get(item, 0) for item in items} for d in every_day}


def future_dates(past_days: list[date], days: int) -> list[date]:
    """The `days` dates that follow the last of `past_days`."""
    return [past_days[-1] + timedelta(days=k) for k in range(1, days + 1)]


def item_shares(per_day: dict[date, dict[str, int]]) -> dict[str, float]:
    """Each item's share (0 to 1) of everything sold; the shares add up to 1."""
    sold: dict[str, int] = defaultdict(int)
    for day in per_day.values():
        for item, qty in day.items():
            sold[item] += qty
    grand_total = sum(sold.values())
    return {item: qty / grand_total for item, qty in sorted(sold.items())}


def forecast_totals(past_totals: list[int], first_day: date, future: list[date]) -> list[float]:
    """Predicted total quantity for each future date, from the daily totals that start on `first_day`."""
    if len(past_totals) < MIN_DAYS_FOR_REGRESSION:
        return weekday_average_totals(past_totals, first_day, future)
    y = np.log1p(past_totals)   # log(1 + total): a quiet day of 0 is fine, and 0 comes back as a forecast of 0
    X = trend_and_weekday_matrix([(first_day + timedelta(days=k)) for k in range(len(past_totals))], first_day)
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    residuals = y - X @ coef
    smearing = float(np.exp(residuals.var(ddof=X.shape[1]) / 2))   # exp(mean of log) is a little too low
    return [max(0.0, float((np.exp(row @ coef)) * smearing - 1)) for row in trend_and_weekday_matrix(future, first_day)]


def trend_and_weekday_matrix(dates: list[date], first_day: date) -> np.ndarray:
    """One row per date: [days since first_day, 1 if Mon, 1 if Tue, ... 1 if Sun]."""
    X = np.zeros((len(dates), 8))
    for row, d in enumerate(dates):
        X[row, 0] = (d - first_day).days
        X[row, 1 + d.weekday()] = 1.0
    return X


def weekday_average_totals(past_totals: list[int], first_day: date, future: list[date]) -> list[float]:
    """Fallback for very short history: the average of the same weekday, or of all days if that weekday is missing."""
    by_weekday: dict[int, list[int]] = defaultdict(list)
    for k, total in enumerate(past_totals):
        by_weekday[(first_day + timedelta(days=k)).weekday()].append(total)
    overall = sum(past_totals) / len(past_totals)
    return [sum(by_weekday[d.weekday()]) / len(by_weekday[d.weekday()]) if by_weekday[d.weekday()] else overall
            for d in future]


def cooking_plan(fc: dict[str, dict[str, int]]) -> list[str]:
    """One line per item for the cook, items in alphabetical order.

    `fc` is what forecast() returns. Each line starts with "<item>: cook <total> over the next <n> days", where
    <total> is the sum of that item's forecast and <n> is the number of dates in `fc`. After that, add anything that
    helps the cook, for example the busiest day:
    "Samosa: cook 84 over the next 7 days, most on Wed 2026-09-16 (16)"
    """
    items = sorted({item for day in fc.values() for item in day})
    return [plan_line(item, {d: day.get(item, 0) for d, day in fc.items()}) for item in items]


def plan_line(item: str, by_date: dict[str, int]) -> str:
    """The cook's line for one item, given its forecast per date."""
    line = f"{item}: cook {sum(by_date.values())} over the next {len(by_date)} days"
    busiest = min(by_date, key=lambda d: (-by_date[d], d))   # a tie: the earlier date
    if by_date[busiest] > 0:
        weekday = WEEKDAY_NAMES[date.fromisoformat(busiest).weekday()]
        line += f", most on {weekday} {busiest} ({by_date[busiest]})"
    return line


def mae(fc: dict[str, dict[str, int]], actual: dict[str, dict[str, int]]) -> float:
    """Mean absolute error: the average of |forecast - actual| over every (date, item) in `actual`. Done for you.

    A date or item missing from `fc` counts as a forecast of 0. Lower is better.
    """
    errors = [abs(fc.get(d, {}).get(i, 0) - q) for d in actual for i, q in actual[d].items()]
    return sum(errors) / len(errors)
