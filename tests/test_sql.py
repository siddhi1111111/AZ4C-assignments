"""Part B: my five queries, on a tiny database where I can work out every answer by hand."""
import sqlite3
from datetime import datetime

from sql.load_db import build
from sql.run_queries import read_queries
from tests.helpers import MENU, order

MENU_4 = {**MENU, "Lassi": {"category": "Drinks", "price": 35.0}}   # Lassi is never ordered


def database(tmp_path):
    d14, d15 = datetime(2026, 8, 14, 9), datetime(2026, 8, 15, 9)
    orders = [order("1", d14, "Samosa", 2, "upi", "S2"), order("2", d14, "Vada Pav", 2, "cash", "S1"),
              order("3", d14, "Masala Chai", 1, "upi", "S1"), order("4", d15, "Masala Chai", 3, "card", "S3")]
    con = sqlite3.connect(build(tmp_path / "t.db", MENU_4, orders))
    return con, read_queries()


def test_q1_revenue_per_category_highest_first_and_empty_categories_included(tmp_path):
    con, q = database(tmp_path)
    # Snacks 2*15 + 2*20 = 70, Drinks 1*12 + 3*12 = 48
    assert con.execute(q[1]).fetchall() == [("Snacks", 70.0), ("Drinks", 48.0)]


def test_q2_top_students_by_money_with_ties_by_student_id(tmp_path):
    con, q = database(tmp_path)
    # S1 = 40 + 12 = 52, S2 = 30, S3 = 36
    assert con.execute(q[2]).fetchall() == [("S1", 52.0), ("S3", 36.0), ("S2", 30.0)]


def test_q3_items_nobody_ordered(tmp_path):
    con, q = database(tmp_path)
    assert con.execute(q[3]).fetchall() == [("Lassi",)]


def test_q4_item_sold_most_each_day_with_alphabetical_tie(tmp_path):
    con, q = database(tmp_path)
    # 14 Aug: Samosa 2 and Vada Pav 2 tie -> Samosa; 15 Aug: Masala Chai 3
    assert con.execute(q[4]).fetchall() == [("2026-08-14", "Samosa", 2), ("2026-08-15", "Masala Chai", 3)]


def test_q5_payment_share_rounded_to_one_decimal_highest_first(tmp_path):
    con, q = database(tmp_path)
    # 4 orders: upi 2 (50.0), cash 1 and card 1 (25.0 each, tie -> alphabetical)
    assert con.execute(q[5]).fetchall() == [("upi", 50.0), ("card", 25.0), ("cash", 25.0)]
