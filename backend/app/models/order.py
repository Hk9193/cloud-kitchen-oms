"""
Order + OrderItem models — spec section 5 (Order Management) and section 19
(database design).

WHY Platform is a plain string column (not a foreign key to a `platforms`
table) in Phase 2: the full `platforms` + `platform_credentials` tables
belong to the integration architecture in Phase 6, where each platform also
needs adapter config, API keys, webhook secrets, etc. Introducing that whole
subsystem now, before there's a single real adapter to configure, would be
building infrastructure ahead of the need. A constrained string is enough to
tag every order's source today and is a trivial migration to a real FK later
(the values won't change, just where they're validated).

WHY OrderStatus is enforced by a Python Enum + CHECK constraint (unlike Role/
Category, which are lookup tables): the status transition rules (NEW ->
ACCEPTED -> PREPARING -> ...) are core business logic that changes rarely and
needs compile-time safety in application code (kitchen staff status buttons,
websocket broadcasts) — that safety is worth more here than the
runtime-editability a lookup table would give, unlike Role names which
genuinely might be extended by an Owner later.
"""

import enum
import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class OrderStatus(str, enum.Enum):
    NEW = "NEW"
    ACCEPTED = "ACCEPTED"
    PREPARING = "PREPARING"
    READY = "READY"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class OrderPlatform(str, enum.Enum):
    ZOMATO = "ZOMATO"
    SWIGGY = "SWIGGY"
    MAGICPIN = "MAGICPIN"
    TWING = "TWING"
    ONDC = "ONDC"
    DIRECT = "DIRECT"
    MANUAL = "MANUAL"


class PaymentStatus(str, enum.Enum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    REFUNDED = "REFUNDED"


class Order(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "orders"

    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True
    )

    # WHY a separate human-facing order_number (short string) in addition to
    # the UUID primary key: kitchen staff need to shout/write down an order
    # identifier quickly on a busy Friday night — "order a1b2c3d4-..." is
    # useless on a kitchen ticket. A short sequential-looking number
    # (e.g. "ORD-0142") is what actually gets used operationally, while the
    # UUID stays the stable internal reference for the API/DB.
    order_number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)

    platform: Mapped[OrderPlatform] = mapped_column(
        SAEnum(OrderPlatform, name="order_platform"), nullable=False, index=True
    )
    # WHY nullable platform_order_id: a MANUAL order entered by the cashier
    # has no external platform order ID to store; only orders that came
    # through a real adapter (Phase 6) will populate this.
    platform_order_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    status: Mapped[OrderStatus] = mapped_column(
        SAEnum(OrderStatus, name="order_status"), nullable=False, default=OrderStatus.NEW, index=True
    )
    payment_status: Mapped[PaymentStatus] = mapped_column(
        SAEnum(PaymentStatus, name="payment_status"), nullable=False, default=PaymentStatus.PENDING
    )

    customer_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    customer_phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    special_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    subtotal: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    tax_amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    platform_commission: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0)
    total_amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=0)

    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderItem.created_at"
    )


class OrderItem(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "order_items"

    order_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False, index=True
    )
    menu_item_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("menu_items.id"), nullable=True
    )

    # WHY item_name/unit_price are copied onto the order_item at order time
    # rather than always joining to menu_items: menu prices change over time
    # (spec section 7 "Set price"). An order placed in January must keep
    # showing January's price on the receipt/analytics even if the item's
    # price on the current menu has since changed — this is the standard
    # "snapshot at time of transaction" pattern for order line items.
    item_name: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    special_instructions: Mapped[str | None] = mapped_column(String(500), nullable=True)

    order: Mapped["Order"] = relationship(back_populates="items")
