"""Small builders shared by my own tests."""
from datetime import datetime, timedelta

MENU = {
    "Samosa": {"category": "Snacks", "price": 15.0},
    "Masala Chai": {"category": "Drinks", "price": 12.0},
    "Vada Pav": {"category": "Snacks", "price": 20.0},
}


def raw(order_id="ORD1", ts="2026-08-14 12:05", item="Samosa", qty="1", payment="UPI", student="S001"):
    """One raw billing-machine row (every value a string, the raw price is always wrong on purpose)."""
    return {"order_id": order_id, "timestamp": ts, "student_id": student, "item": item, "qty": qty,
            "price": "₹999", "payment": payment, "feedback": ""}


def order(order_id, ts, item="Samosa", qty=1, payment="upi", student="S001"):
    """One clean order, as clean() returns it."""
    return {"order_id": order_id, "ts": ts, "student_id": student, "item": item, "qty": qty, "payment": payment,
            "price": MENU[item]["price"]}


def daily_orders(start, quantities, item="Samosa"):
    """One clean order a day starting at `start` (a datetime); quantities[k] is day k's quantity (0 = no order)."""
    return [order(f"O{k}", start + timedelta(days=k), item, qty) for k, qty in enumerate(quantities) if qty > 0]


MONDAY = datetime(2026, 8, 3, 12, 0)
