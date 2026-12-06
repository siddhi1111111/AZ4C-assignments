"""Part A: clean the canteen's orders and answer the manager's questions.

Write each function so it does exactly what its docstring says. `load_menu` is done for you.
You may use the standard library, or pandas if you prefer (add it to requirements.txt).
"""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

PAYMENTS = ("cash", "upi", "card")
TIMESTAMP_FORMATS = ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M")


def load_menu(path: str | Path) -> dict[str, dict]:
    """The menu as {item: {"category": str, "price": float}}. Done for you."""
    with open(path, newline="", encoding="utf-8") as f:
        return {r["item"]: {"category": r["category"], "price": float(r["price"])} for r in csv.DictReader(f)}


def load_orders(path: str | Path) -> list[dict]:
    """Every row of the raw orders CSV as a dict of strings (keys = the CSV's header), in file order."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def parse_timestamp(text: str) -> datetime | None:
    """A datetime from either accepted format, or None when the text is neither."""
    for fmt in TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt)
        except ValueError:
            continue
    return None


def parse_quantity(text: str) -> int | None:
    """A whole number above 0, or None."""
    try:
        qty = int(text.strip())
    except ValueError:
        return None
    return qty if qty > 0 else None


def tidy_name(name: str) -> str:
    """Single spaces and no capitals, so \"  SAMOSA\" and \"vada  pav\" can be matched to the menu."""
    return " ".join(name.split()).lower()


def parse_payment(text: str) -> str | None:
    """cash, upi or card (lower case) from any capitals and spaces, or None."""
    payment = text.strip().lower()
    return payment if payment in PAYMENTS else None


def clean_row(row: dict, menu_names: dict[str, str], menu: dict[str, dict]) -> dict | None:
    """One trusted order from one raw row, or None when the row is broken. Duplicates are handled by clean()."""
    ts = parse_timestamp(row.get("timestamp", ""))
    qty = parse_quantity(row.get("qty", ""))
    item = menu_names.get(tidy_name(row.get("item", "")))
    payment = parse_payment(row.get("payment", ""))
    if ts is None or qty is None or item is None or payment is None:
        return None
    return {"order_id": row["order_id"].strip(), "ts": ts, "student_id": row.get("student_id", "").strip(),
            "item": item, "qty": qty, "payment": payment, "price": menu[item]["price"]}


def clean(rows: list[dict], menu: dict[str, dict]) -> list[dict]:
    """The orders you can trust, in file order. For each raw row:

    - an order_id seen before is a duplicate: keep only the first;
    - the timestamp is "YYYY-MM-DD HH:MM" or "DD/MM/YYYY HH:MM"; anything else: drop the row;
    - qty must be a whole number above 0, else drop the row;
    - the item name may have extra spaces or odd capitals ("  SAMOSA", "vada  pav"): tidy it to the menu's name
      (single spaces, Title Case); an item not on the menu: drop the row;
    - payment is cash, upi or card in any case, with spaces around it: store it lower case; anything else: drop;
    - ignore the raw price column: the price is the menu's.

    Each clean order is a dict with exactly these keys:
    {"order_id": str, "ts": datetime, "student_id": str, "item": str, "qty": int, "payment": str, "price": float}
    """
    menu_names = {tidy_name(name): name for name in menu}
    seen: set[str] = set()
    orders = []
    for row in rows:
        order_id = row.get("order_id", "").strip()
        if order_id in seen:
            continue
        seen.add(order_id)
        order = clean_row(row, menu_names, menu)
        if order is not None:
            orders.append(order)
    return orders


def total_revenue(orders: list[dict]) -> float:
    """The money taken: the sum of qty * price, rounded to 2 decimals."""
    return round(float(sum(o["qty"] * o["price"] for o in orders)), 2)


def top_items(orders: list[dict], n: int = 3) -> list[tuple[str, int]]:
    """The n items sold most, as (item, total quantity), most first; a tie goes in alphabetical order."""
    return sorted(quantity_by_item(orders).items(), key=lambda pair: (-pair[1], pair[0]))[:n]


def busiest_hour(orders: list[dict]) -> int:
    """The hour of the day (0-23) with the most orders (count orders, not quantity); a tie gives the earlier hour."""
    if not orders:
        raise ValueError("no orders, so there is no busiest hour")
    counts = Counter(o["ts"].hour for o in orders)
    return min(counts, key=lambda hour: (-counts[hour], hour))


def revenue_by_day(orders: list[dict]) -> dict[str, float]:
    """Money taken per day as {"YYYY-MM-DD": revenue rounded to 2 decimals}, in date order."""
    by_day: dict[str, float] = defaultdict(float)
    for o in orders:
        by_day[o["ts"].strftime("%Y-%m-%d")] += o["qty"] * o["price"]
    return {day: round(by_day[day], 2) for day in sorted(by_day)}


def quantity_by_item(orders: list[dict]) -> dict[str, int]:
    """Total quantity sold per item."""
    totals: dict[str, int] = defaultdict(int)
    for o in orders:
        totals[o["item"]] += o["qty"]
    return dict(totals)


def find_menu_item(name: str, menu: dict[str, dict]) -> str | None:
    """The menu's own spelling of `name` (any capitals or extra spaces), or None when it isn't on the menu."""
    return {tidy_name(item): item for item in menu}.get(tidy_name(name))


def item_report(orders: list[dict], item: str) -> dict:
    """{"item": str, "qty": int, "revenue": float}: how many of one item were sold and the money from it."""
    mine = [o for o in orders if o["item"] == item]
    return {"item": item, "qty": sum(o["qty"] for o in mine), "revenue": total_revenue(mine)}
