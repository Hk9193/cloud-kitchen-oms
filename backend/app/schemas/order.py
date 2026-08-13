import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator

from app.models.order import OrderPlatform, OrderStatus, PaymentStatus

# WHY this is defined once here and imported by the API layer instead of
# scattering the transition rules across route handlers: order status
# transitions are the crux of the entire Kitchen Display System (Phase 3),
# so the source of truth for "what moves to what" needs to live in one place
# that both /orders and the future Kitchen Display endpoints can call.
VALID_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.NEW: {OrderStatus.ACCEPTED, OrderStatus.REJECTED, OrderStatus.CANCELLED},
    OrderStatus.ACCEPTED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
    OrderStatus.PREPARING: {OrderStatus.READY, OrderStatus.CANCELLED},
    OrderStatus.READY: {OrderStatus.OUT_FOR_DELIVERY, OrderStatus.COMPLETED, OrderStatus.CANCELLED},
    OrderStatus.OUT_FOR_DELIVERY: {OrderStatus.COMPLETED, OrderStatus.CANCELLED},
    # WHY terminal states map to an empty set rather than being absent from
    # this dict: an explicit empty set makes "no further transitions
    # allowed" unambiguous in code (`VALID_TRANSITIONS.get(status, set())`
    # behaves the same either way, but this is clearer to read and edit).
    OrderStatus.COMPLETED: set(),
    OrderStatus.CANCELLED: set(),
    OrderStatus.REJECTED: set(),
}


class OrderItemCreate(BaseModel):
    # WHY menu_item_id is optional: manual/phone orders (spec section 5,
    # "Manual orders" as a platform) may include a custom line item that
    # isn't on the structured menu (e.g. a one-off discount note or a
    # combo the cashier is describing free-form).
    menu_item_id: uuid.UUID | None = None
    item_name: str = Field(min_length=1, max_length=200)
    quantity: int = Field(ge=1)
    unit_price: Decimal = Field(ge=0)
    special_instructions: str | None = None


class OrderCreate(BaseModel):
    platform: OrderPlatform = OrderPlatform.MANUAL
    customer_name: str | None = None
    customer_phone: str | None = None
    special_instructions: str | None = None
    items: list[OrderItemCreate] = Field(min_length=1)
    # WHY commission is caller-supplied instead of computed server-side in
    # Phase 2: real per-platform commission rates come from each platform's
    # contract terms (Zomato/Swiggy typically 18-25%, varies by agreement)
    # which isn't domain logic the OMS can derive on its own — Phase 6's
    # adapters will populate this automatically from platform payloads;
    # manual orders default to 0.
    platform_commission: Decimal = Field(default=Decimal("0"), ge=0)

    @field_validator("items")
    @classmethod
    def items_not_empty(cls, v: list[OrderItemCreate]) -> list[OrderItemCreate]:
        if not v:
            raise ValueError("An order must contain at least one item")
        return v


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderItemOut(BaseModel):
    id: uuid.UUID
    menu_item_id: uuid.UUID | None
    item_name: str
    quantity: int
    unit_price: Decimal
    special_instructions: str | None

    model_config = {"from_attributes": True}


class OrderOut(BaseModel):
    id: uuid.UUID
    order_number: str
    platform: OrderPlatform
    status: OrderStatus
    payment_status: PaymentStatus
    customer_name: str | None
    customer_phone: str | None
    special_instructions: str | None
    subtotal: Decimal
    tax_amount: Decimal
    platform_commission: Decimal
    total_amount: Decimal
    created_at: datetime
    items: list[OrderItemOut] = []

    model_config = {"from_attributes": True}


class PaginatedOrders(BaseModel):
    items: list[OrderOut]
    total: int
    page: int
    page_size: int
