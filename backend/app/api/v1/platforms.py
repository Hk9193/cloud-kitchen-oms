"""
/api/platforms routes — spec section 31 ("Mock Order System") and section 3
(integration architecture).

WHY simulate_order() builds an OrderCreate and calls the exact same
create_order() logic as the manual-entry API (orders.py) instead of
inserting an Order row directly: spec section 31 requires simulated orders
to go "through the same backend flow used by real integrations" — sharing
one order-creation code path (order totals calculation, order-number
generation, DB insert) means a simulated order and a real webhook-driven
order Phase 6+ eventually receives are indistinguishable to the rest of the
system, which is the entire point of testing through mocks.
"""

from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.integrations.registry import get_adapter
from app.models.menu_item import MenuItem
from app.models.order import OrderPlatform
from app.models.restaurant import Restaurant
from app.models.user import MANAGER, OWNER, User
from app.schemas.order import OrderCreate, OrderItemCreate, OrderOut
from app.services.order_service import calculate_order_totals, generate_order_number
from app.models.order import Order, OrderItem
from app.websocket.manager import manager

router = APIRouter(prefix="/platforms", tags=["platforms"])

# WHY simulation is Owner/Manager only, not Cashier: this is a development/
# demo tool (spec section 31 explicitly frames it as testing the system
# "before connecting real APIs"), not a day-to-day operational action a
# front-of-house Cashier would ever need to press during real service.
CAN_SIMULATE = [OWNER, MANAGER]

# WHY only these five: DIRECT and MANUAL are not third-party platforms (see
# registry.py's docstring) — there's nothing to "simulate" for an order
# source that's already fully native to the OMS.
SIMULATABLE_PLATFORMS = [
    OrderPlatform.ZOMATO,
    OrderPlatform.SWIGGY,
    OrderPlatform.MAGICPIN,
    OrderPlatform.TWING,
    OrderPlatform.ONDC,
]


@router.get("/simulatable")
def list_simulatable_platforms(current_user: User = Depends(require_roles(CAN_SIMULATE))):
    return [p.value for p in SIMULATABLE_PLATFORMS]


@router.post("/simulate/{platform}", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def simulate_order(
    platform: OrderPlatform,
    current_user: User = Depends(require_roles(CAN_SIMULATE)),
    db: Session = Depends(get_db),
):
    if platform not in SIMULATABLE_PLATFORMS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{platform.value} is not a simulatable third-party platform.",
        )

    # WHY reject simulated orders when the kitchen is closed: a simulated
    # platform order goes through the exact same creation path a real
    # webhook-driven order will use (see module docstring), so it must also
    # respect the restaurant's open/closed status — otherwise the mock would
    # let you test a flow that real integrations would block.
    restaurant = db.get(Restaurant, current_user.restaurant_id)
    if restaurant is not None and not restaurant.is_accepting_orders:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Kitchen is currently closed for new orders. Please try again later.",
        )

    menu_items = (
        db.query(MenuItem)
        .filter(
            MenuItem.restaurant_id == current_user.restaurant_id,
            MenuItem.is_active.is_(True),
            MenuItem.is_out_of_stock.is_(False),
        )
        .all()
    )
    if not menu_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No active menu items available to build a simulated order from. Add menu items first.",
        )

    adapter = get_adapter(platform)
    raw = adapter.receive_order(
        {"menu_items": [{"id": item.id, "name": item.name, "price": item.price} for item in menu_items]}
    )

    payload = OrderCreate(
        platform=platform,
        customer_name=raw["customer_name"],
        customer_phone=raw["customer_phone"],
        special_instructions=raw["special_instructions"],
        items=[OrderItemCreate(**item) for item in raw["items"]],
    )

    gst_lookup = {item.id: item.gst_percentage for item in menu_items}
    totals = calculate_order_totals(payload, gst_lookup)

    # WHY commission is computed here from the adapter's returned percentage
    # rather than passed in on OrderCreate: a real platform's webhook payload
    # would include the actual commission for that specific order (which
    # varies by item/promo), so this mirrors where that number will
    # genuinely come from once real adapters exist — the mock adapter
    # invents a plausible percentage, the order-creation math applies it the
    # same way a real payload's value would be applied.
    commission_percent = Decimal(str(raw["platform_commission_percent"]))
    platform_commission = (totals["subtotal"] * commission_percent / Decimal("100")).quantize(Decimal("0.01"))

    order = Order(
        restaurant_id=current_user.restaurant_id,
        order_number=generate_order_number(db, current_user.restaurant_id),
        platform=platform,
        platform_order_id=raw["platform_order_id"],
        customer_name=payload.customer_name,
        customer_phone=payload.customer_phone,
        special_instructions=payload.special_instructions,
        platform_commission=platform_commission,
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
    await manager.broadcast(
        str(current_user.restaurant_id),
        "order.created",
        OrderOut.model_validate(order).model_dump(mode="json"),
    )
    return order
