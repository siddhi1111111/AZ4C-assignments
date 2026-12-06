"""Part A, the manager's numbers, and the helpers behind Part C: ties, empty input, rounding."""
from datetime import datetime

from canteen.analysis import (busiest_hour, find_menu_item, item_report, revenue_by_day, top_items,
                              total_revenue)
from tests.helpers import MENU, order

DAY = datetime(2026, 8, 14)


def at(hour, minute=0, day=14):
    return datetime(2026, 8, day, hour, minute)


def test_top_items_counts_quantity_not_orders():
    orders = [order("1", at(9), "Samosa", 1), order("2", at(9), "Samosa", 1), order("3", at(9), "Vada Pav", 5)]
    assert top_items(orders, 2) == [("Vada Pav", 5), ("Samosa", 2)]


def test_top_items_tie_goes_alphabetically_and_n_larger_than_items_is_fine():
    orders = [order("1", at(9), "Vada Pav", 2), order("2", at(9), "Masala Chai", 2), order("3", at(9), "Samosa", 2)]
    assert top_items(orders, 10) == [("Masala Chai", 2), ("Samosa", 2), ("Vada Pav", 2)]
    assert top_items(orders, 1) == [("Masala Chai", 2)]


def test_top_items_with_no_orders_is_empty():
    assert top_items([], 3) == []


def test_busiest_hour_counts_orders_not_quantity():
    orders = [order("1", at(9), qty=4), order("2", at(12), qty=1), order("3", at(12, 30), qty=1)]
    assert busiest_hour(orders) == 12


def test_busiest_hour_tie_gives_the_earlier_hour():
    assert busiest_hour([order("1", at(15)), order("2", at(8)), order("3", at(8, 59)), order("4", at(15, 1))]) == 8


def test_busiest_hour_covers_midnight_hour_zero():
    assert busiest_hour([order("1", at(0, 5))]) == 0


def test_total_revenue_is_rounded_and_zero_when_empty():
    assert total_revenue([]) == 0.0
    assert total_revenue([order("1", at(9), "Samosa", 3), order("2", at(9), "Masala Chai", 2)]) == 69.0
    odd = order("3", at(9), "Samosa", 1)
    odd["price"] = 0.1 + 0.2   # float noise must not leak into the answer
    assert total_revenue([odd]) == 0.3


def test_revenue_by_day_is_in_date_order_and_skips_days_without_orders():
    orders = [order("1", at(9, day=16)), order("2", at(9, day=14), qty=2), order("3", at(10, day=16), "Vada Pav")]
    out = revenue_by_day(orders)
    assert list(out) == ["2026-08-14", "2026-08-16"]
    assert out == {"2026-08-14": 30.0, "2026-08-16": 35.0}


def test_find_menu_item_ignores_capitals_and_extra_spaces():
    assert find_menu_item(" masala   CHAI ", MENU) == "Masala Chai"
    assert find_menu_item("Pizza", MENU) is None


def test_item_report_for_an_item_nobody_ordered_is_zero():
    orders = [order("1", at(9), "Samosa", 2), order("2", at(9), "Samosa", 1)]
    assert item_report(orders, "Samosa") == {"item": "Samosa", "qty": 3, "revenue": 45.0}
    assert item_report(orders, "Vada Pav") == {"item": "Vada Pav", "qty": 0, "revenue": 0.0}
