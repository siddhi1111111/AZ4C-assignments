"""Part D: the forecast's shape and sense, and the cooking plan's wording."""
from datetime import datetime, timedelta

from canteen.forecast import cooking_plan, daily_quantities, forecast, item_shares, mae
from tests.helpers import MONDAY, daily_orders, order


def weekly_pattern_orders(weeks=6, pattern=(20, 20, 30, 20, 10, 0, 5)):
    """The same quantity of Samosa every week: pattern[0] on Mondays ... pattern[6] on Sundays (0 = no orders).
    Saturdays are quiet; the data ends on a Sunday (13 Sept)."""
    return daily_orders(MONDAY, list(pattern) * weeks)


def test_forecast_has_exactly_the_requested_days_after_the_last_order():
    fc = forecast(weekly_pattern_orders(), days=3)
    assert list(fc) == ["2026-09-14", "2026-09-15", "2026-09-16"]   # the data ends Sunday 13 Sept
    assert len(forecast(weekly_pattern_orders())) == 7


def test_forecast_knows_busy_and_slow_weekdays():
    fc = forecast(weekly_pattern_orders())
    assert [fc[d]["Samosa"] for d in sorted(fc)] == [20, 20, 30, 20, 10, 0, 5]   # the pattern repeats exactly


def test_a_quiet_day_inside_the_data_counts_as_zero_sold():
    # Saturdays have no orders at all: they count as 0 sold, the forecast for a Saturday is 0, and log(0) cannot crash
    fc = forecast(weekly_pattern_orders())
    assert fc["2026-09-19"]["Samosa"] == 0
    per_day = daily_quantities(weekly_pattern_orders())
    assert per_day[datetime(2026, 8, 8).date()] == {"Samosa": 0}


def test_every_item_in_the_orders_appears_on_every_date_even_a_rare_one():
    orders = weekly_pattern_orders() + [order("R", MONDAY + timedelta(days=3), "Vada Pav", 1)]
    fc = forecast(orders)
    assert all(set(day) == {"Samosa", "Vada Pav"} for day in fc.values())


def test_quantities_are_whole_numbers_never_negative_even_when_demand_is_falling_fast():
    falling = daily_orders(MONDAY, [40 - 2 * k for k in range(20)])
    fc = forecast(falling)
    assert all(isinstance(q, int) and q >= 0 for day in fc.values() for q in day.values())


def test_a_growing_canteen_gets_a_bigger_forecast_than_a_flat_one():
    flat = daily_orders(MONDAY, [20] * 28)
    growing = daily_orders(MONDAY, [20 + k for k in range(28)])
    assert sum(forecast(growing)["2026-08-31"].values()) > sum(forecast(flat)["2026-08-31"].values())


def test_very_short_history_still_gives_a_forecast():
    fc = forecast(daily_orders(MONDAY, [10, 12, 14]))
    assert len(fc) == 7 and all(q >= 0 for day in fc.values() for q in day.values())


def test_item_shares_add_up_to_one():
    shares = item_shares(daily_quantities([order("1", MONDAY, "Samosa", 3), order("2", MONDAY, "Vada Pav", 1)]))
    assert shares == {"Samosa": 0.75, "Vada Pav": 0.25}


def test_cooking_plan_is_alphabetical_with_totals_and_the_busiest_day():
    fc = {"2026-08-24": {"Samosa": 10, "Lassi": 3}, "2026-08-25": {"Samosa": 12, "Lassi": 4}}
    assert cooking_plan(fc) == ["Lassi: cook 7 over the next 2 days, most on Tue 2026-08-25 (4)",
                                "Samosa: cook 22 over the next 2 days, most on Tue 2026-08-25 (12)"]


def test_cooking_plan_busiest_day_tie_is_the_earlier_date_and_zero_items_have_no_busiest_day():
    fc = {"2026-08-24": {"A": 5, "B": 0}, "2026-08-25": {"A": 5, "B": 0}}
    assert cooking_plan(fc) == ["A: cook 10 over the next 2 days, most on Mon 2026-08-24 (5)",
                                "B: cook 0 over the next 2 days"]


def test_mae_counts_missing_forecasts_as_zero():
    assert mae({"d": {"a": 3}}, {"d": {"a": 5, "b": 2}}) == 2.0
