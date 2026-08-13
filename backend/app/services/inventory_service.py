"""
Automatic inventory deduction — spec section 9.

WHY this triggers on transition INTO COMPLETED specifically (not ACCEPTED or
PREPARING): the spec says "When an order is completed/accepted, deduct
inventory according to the recipe" — we chose COMPLETED as the single
trigger point (rather than also firing on ACCEPTED) because deducting twice
for the same order would silently double-count consumption. COMPLETED is the
point at which the kitchen has definitely used the ingredients — an order
that gets CANCELLED after being ACCEPTED never should have deducted stock in
the first place.

WHY deduction failures (insufficient stock) do NOT block the order status
update: an out-of-stock ingredient shouldn't be able to trap a real,
already-cooked, already-handed-to-the-customer order in an old status. The
kitchen already made the food; the inventory count is a best-effort record
that may need a manual correction (a low-stock alert is the correct signal,
not a hard block on completing an order the kitchen physically fulfilled).
"""

import uuid

from sqlalchemy.orm import Session

from app.models.inventory import InventoryItem, StockTransaction, StockTransactionType
from app.models.order import Order
from app.models.recipe import Recipe


def deduct_inventory_for_order(db: Session, order: Order) -> None:
    for order_item in order.items:
        if order_item.menu_item_id is None:
            continue  # manual/custom line items have no recipe to deduct

        recipe = db.query(Recipe).filter(Recipe.menu_item_id == order_item.menu_item_id).first()
        if recipe is None:
            continue  # spec section 9: "Make this configurable" — no recipe means no deduction

        for line in recipe.items:
            inventory_item: InventoryItem = line.inventory_item
            total_deduction = line.quantity_required * order_item.quantity

            inventory_item.current_stock = inventory_item.current_stock - total_deduction
            db.add(
                StockTransaction(
                    restaurant_id=order.restaurant_id,
                    inventory_item_id=inventory_item.id,
                    order_id=order.id,
                    transaction_type=StockTransactionType.ORDER_DEDUCTION,
                    quantity_change=-total_deduction,
                    note=f"Auto-deducted for order {order.order_number} ({order_item.item_name} x{order_item.quantity})",
                )
            )
    # WHY no db.commit() here: the caller (orders API's status-update route)
    # is already inside a request/transaction that commits once at the end —
    # this function only stages changes so the status update and the
    # inventory deduction succeed or fail together atomically.
