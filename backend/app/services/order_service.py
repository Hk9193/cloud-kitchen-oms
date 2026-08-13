"""
Order business logic that doesn't belong in a route handler.

WHY this lives in services/ rather than inline in the API route: Phase 6's
platform adapters (ZomatoAdapter.receive_order(), etc.) will need to create
orders through this exact same logic — order numbering and total calculation
must be identical whether an order came from the manual-entry API or a
webhook. Putting it here now means the route handler and the future adapters
both call the same function instead of duplicating (and risking drift in)
the calculation.
"""

import random
import string
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.order import Order
from app.schemas.order import OrderCreate


def generate_order_number(db: Session, restaurant_id) -> str:
    """
    WHY "ORD-<count+1>" derived from today's order count, with a random
    suffix as a tie-breaker: kitchen staff want short, sequential-looking
    numbers per spec section 5/6 order cards ("Order number"), not a UUID.
    We don't rely on the count alone as the final number (no UNIQUE
    guarantee under concurrent inserts) — the random suffix plus the
    unique DB constraint on order_number is what actually prevents
    collisions; the sequential prefix is purely for human readability.
    """
    today_count = (
        db.query(func.count(Order.id))
        .filter(Order.restaurant_id == restaurant_id, func.date(Order.created_at) == func.current_date())
        .scalar()
        or 0
    )
    suffix = "".join(random.choices(string.digits, k=3))
    return f"ORD-{today_count + 1:04d}{suffix}"


def calculate_order_totals(payload: OrderCreate, gst_lookup: dict) -> dict:
    """
    WHY gst_lookup (menu_item_id -> gst_percentage) is passed in rather than
    queried here: keeps this function pure/testable (no DB session needed)
    — the route handler does the one query for all items' GST rates and
    hands the result in, rather than this function issuing N+1 queries.

    WHY unknown/manual items default to a flat 5% GST assumption: most
    Indian cloud-kitchen food items fall under the 5% GST slab; this is a
    reasonable default for line items with no matching menu_item_id
    (custom/manual entries) rather than leaving tax uncalculated.
    """
    subtotal = Decimal("0")
    tax_amount = Decimal("0")

    for item in payload.items:
        line_total = item.unit_price * item.quantity
        subtotal += line_total
        gst_rate = gst_lookup.get(item.menu_item_id, Decimal("5.00"))
        tax_amount += line_total * (gst_rate / Decimal("100"))

    total_amount = subtotal + tax_amount
    return {
        "subtotal": subtotal.quantize(Decimal("0.01")),
        "tax_amount": tax_amount.quantize(Decimal("0.01")),
        "total_amount": total_amount.quantize(Decimal("0.01")),
    }
