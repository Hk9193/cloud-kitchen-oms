"""
/api/orders routes — spec section 5 (Order Management).

WHY status changes go through a dedicated PATCH .../status endpoint instead
of the general-purpose order update endpoint: status transitions have
business rules (VALID_TRANSITIONS in schemas/order.py) that a generic field
update would bypass. A separate endpoint also gives Kitchen Staff a narrow,
safe permission surface — they can move an order through its lifecycle
without being able to edit its price or customer details.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.menu_item import MenuItem
from app.models.order import Order, OrderItem, OrderStatus
from app.models.restaurant import Restaurant
from app.models.user import CASHIER, KITCHEN_STAFF, MANAGER, OWNER, User
from app.schemas.order import (
    VALID_TRANSITIONS,
    OrderCreate,
    OrderOut,
    OrderStatusUpdate,
    PaginatedOrders,
)
from app.services.inventory_service import deduct_inventory_for_order
from app.services.order_service import calculate_order_totals, generate_order_number
from app.websocket.manager import manager

router = APIRouter(prefix="/orders", tags=["orders"])

ALL_ROLES = [OWNER, MANAGER, KITCHEN_STAFF, CASHIER]
# WHY Kitchen Staff is excluded from order creation: taking a manual/phone
# order is a front-of-house or ownership decision (spec section 13: "Cashier:
# Orders + payments"); Kitchen Staff's role is explicitly "Kitchen orders
# only" — they consume orders, they don't create them.
CAN_CREATE_ORDERS = [OWNER, MANAGER, CASHIER]


@router.get("", response_model=PaginatedOrders)
def list_orders(
    status_filter: OrderStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.restaurant_id == current_user.restaurant_id)
    )
    if status_filter is not None:
        query = query.filter(Order.status == status_filter)

    total = query.distinct(Order.id).count()
    orders = (
        query.order_by(Order.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedOrders(items=orders, total=total, page=page, page_size=page_size)


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(
    payload: OrderCreate,
    current_user: User = Depends(require_roles(CAN_CREATE_ORDERS)),
    db: Session = Depends(get_db),
):
    # WHY reject new orders when the kitchen is closed: the owner/manager can
    # flip the restaurant to "not accepting orders" (see /api/restaurant/status)
    # to stop the flow of new business while the kitchen finishes the current
    # rush. Existing orders keep flowing through their lifecycle — only NEW
    # order creation is blocked.
    restaurant = db.get(Restaurant, current_user.restaurant_id)
    if restaurant is not None and not restaurant.is_accepting_orders:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Kitchen is currently closed for new orders. Please try again later.",
        )

    # WHY fetch GST rates for referenced menu items in one query: avoids an
    # N+1 query pattern (one SELECT per line item) when calculating tax —
    # see calculate_order_totals in app/services/order_service.py.
    menu_item_ids = [item.menu_item_id for item in payload.items if item.menu_item_id]
    gst_lookup = {}
    if menu_item_ids:
        rows = (
            db.query(MenuItem.id, MenuItem.gst_percentage)
            .filter(MenuItem.id.in_(menu_item_ids), MenuItem.restaurant_id == current_user.restaurant_id)
            .all()
        )
        gst_lookup = {row.id: row.gst_percentage for row in rows}

    totals = calculate_order_totals(payload, gst_lookup)

    order = Order(
        restaurant_id=current_user.restaurant_id,
        order_number=generate_order_number(db, current_user.restaurant_id),
        platform=payload.platform,
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        special_instructions=payload.special_instructions,
        platform_commission=payload.platform_commission,
        **totals,
    )
    order.items = [
        OrderItem(
            menu_item_id=item.menu_item_id,
            item_name=item.item_name,
            quantity=item.quantity,
            unit_price=item.unit_price,
            special_instructions=item.special_instructions,
        )
        for item in payload.items
    ]

    db.add(order)
    db.commit()
    db.refresh(order)

    # WHY broadcast AFTER commit, not before: broadcasting a not-yet-durable
    # order would let a kitchen tablet display an order that a concurrent
    # failure could then roll back — clients must only ever be told about
    # state that's actually persisted.
    await manager.broadcast(
        str(current_user.restaurant_id),
        "order.created",
        OrderOut.model_validate(order).model_dump(mode="json"),
    )
    return order


def _get_order_or_404(db: Session, restaurant_id: uuid.UUID, order_id: uuid.UUID) -> Order:
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order_id, Order.restaurant_id == restaurant_id)
        .first()
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


@router.get("/{order_id}", response_model=OrderOut)
def get_order(
    order_id: uuid.UUID,
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    return _get_order_or_404(db, current_user.restaurant_id, order_id)


@router.patch("/{order_id}/status", response_model=OrderOut)
async def update_order_status(
    order_id: uuid.UUID,
    payload: OrderStatusUpdate,
    # WHY all four roles can update status: Kitchen Staff drive NEW->READY
    # transitions from the Kitchen Display (Phase 3); Cashiers/Owners/
    # Managers handle READY->COMPLETED at the counter. Restricting this
    # further would block the exact people spec section 5 says should be
    # doing it ("Kitchen staff should be able to update order status").
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    order = _get_order_or_404(db, current_user.restaurant_id, order_id)

    allowed_next = VALID_TRANSITIONS.get(order.status, set())
    if payload.status not in allowed_next:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot move an order from {order.status.value} to {payload.status.value}. "
            f"Valid next steps: {', '.join(s.value for s in allowed_next) or 'none (terminal status)'}",
        )

    order.status = payload.status

    # WHY this check compares against OrderStatus.COMPLETED directly rather
    # than "if new status is terminal": only COMPLETED should trigger
    # deduction — CANCELLED/REJECTED are also terminal but must NOT deduct
    # stock (see services/inventory_service.py docstring for the full
    # reasoning on why COMPLETED is the single correct trigger point).
    if payload.status == OrderStatus.COMPLETED:
        deduct_inventory_for_order(db, order)

    db.commit()
    db.refresh(order)
    await manager.broadcast(
        str(current_user.restaurant_id),
        "order.status_changed",
        OrderOut.model_validate(order).model_dump(mode="json"),
    )
    return order
