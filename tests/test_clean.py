"""Part A, cleaning: the tricky cases (dates, duplicates, names, payments, quantities)."""
from datetime import datetime

from canteen.analysis import clean, load_orders
from tests.helpers import MENU, raw


def test_a_day_first_date_is_not_confused_with_month_first():
    out = clean([raw(ts="03/08/2026 09:30")], MENU)
    assert out[0]["ts"] == datetime(2026, 8, 3, 9, 30)   # 3 August, not 8 March


def test_impossible_and_missing_dates_are_dropped():
    rows = [raw("A", ts="32/13/2026 25:61"), raw("B", ts=""), raw("C", ts="not recorded"), raw("D", ts="2026-08-14")]
    assert clean(rows, MENU) == []


def test_only_the_first_copy_of_a_duplicate_is_kept_and_in_file_order():
    rows = [raw("B", item="Samosa"), raw("A", item="Masala Chai"), raw("B", item="Masala Chai", qty="3")]
    out = clean(rows, MENU)
    assert [(o["order_id"], o["item"], o["qty"]) for o in out] == [("B", "Samosa", 1), ("A", "Masala Chai", 1)]


def test_item_names_with_odd_spaces_and_capitals_match_the_menu():
    names = ["  SAMOSA", "samosa ", "Samosa", "sAmOsA", "MASALA   CHAI", "masala chai"]
    out = clean([raw(f"O{k}", item=name) for k, name in enumerate(names)], MENU)
    assert [o["item"] for o in out] == ["Samosa"] * 4 + ["Masala Chai"] * 2


def test_items_not_on_the_menu_are_dropped():
    assert clean([raw(item="Pizza"), raw("O2", item="")], MENU) == []


def test_bad_quantities_are_dropped():
    for qty in ("0", "-1", "", "two", "1.5", " "):
        assert clean([raw(qty=qty)], MENU) == [], qty
    assert clean([raw(qty=" 3 ")], MENU)[0]["qty"] == 3


def test_payment_is_lower_case_and_unknown_payments_are_dropped():
    out = clean([raw("A", payment=" cash"), raw("B", payment="Upi "), raw("C", payment="CARD"),
                 raw("D", payment="cheque"), raw("E", payment="")], MENU)
    assert [o["payment"] for o in out] == ["cash", "upi", "card"]


def test_the_price_comes_from_the_menu_not_from_the_raw_row():
    assert clean([raw(item="Vada Pav")], MENU)[0]["price"] == 20.0


def test_a_clean_order_has_exactly_the_agreed_keys_and_types():
    order = clean([raw()], MENU)[0]
    assert set(order) == {"order_id", "ts", "student_id", "item", "qty", "payment", "price"}
    assert isinstance(order["qty"], int) and isinstance(order["price"], float) and isinstance(order["ts"], datetime)


def test_load_orders_keeps_every_row_as_text_in_file_order(tmp_path):
    path = tmp_path / "orders.csv"
    path.write_text("order_id,timestamp,student_id,item,qty,price,payment,feedback\n"
                    "O2,2026-08-14 12:05,S1,Samosa,2,₹15,UPI,\nO1,bad,S2,Pizza,,x,y,z\n", encoding="utf-8")
    rows = load_orders(path)
    assert [r["order_id"] for r in rows] == ["O2", "O1"]
    assert rows[0]["price"] == "₹15" and rows[1]["qty"] == ""
