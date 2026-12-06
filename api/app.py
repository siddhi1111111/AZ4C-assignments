"""Part C (stretch): a small API over your cleaned data.

    uvicorn api.app:app --reload      then open http://127.0.0.1:8000/docs
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException

from canteen.analysis import (busiest_hour, clean, find_menu_item, item_report, load_menu, load_orders, top_items,
                              total_revenue)

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Canteen")


def orders() -> list[dict]:
    menu = load_menu(ROOT / "data" / "menu.csv")
    return clean(load_orders(ROOT / "data" / "orders.csv"), menu)


@app.get("/summary")
def summary() -> dict:
    """{"total_revenue": float, "busiest_hour": int, "top_items": [{"item": str, "qty": int}, ...] (the top 3)}"""
    clean_orders = orders()
    return {"total_revenue": total_revenue(clean_orders), "busiest_hour": busiest_hour(clean_orders),
            "top_items": [{"item": name, "qty": qty} for name, qty in top_items(clean_orders, 3)]}


@app.get("/items/{name}")
def item(name: str) -> dict:
    """{"item": str, "qty": int, "revenue": float} for one menu item (any capitals); 404 when it isn't on the menu."""
    menu = load_menu(ROOT / "data" / "menu.csv")
    menu_item = find_menu_item(name, menu)
    if menu_item is None:
        raise HTTPException(404, f"{name!r} is not on the menu")
    return item_report(orders(), menu_item)
