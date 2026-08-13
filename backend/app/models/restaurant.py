"""
Restaurant model.

WHY this table exists even for a single-kitchen v1 (spec section 33):
Every tenant-scoped table (orders, menu_items, inventory_items, users, ...)
carries a `restaurant_id` foreign key from day one. This costs almost nothing
now (one extra column + one extra JOIN) but means turning this into a
multi-restaurant SaaS later requires ZERO schema migrations on existing
tables — we'd just start inserting more rows into `restaurants` and enforcing
restaurant_id filters in queries (which we should already be doing for
security, not just for future-proofing).
"""

import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Restaurant(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "restaurants"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    gst_number: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    # WHY is_accepting_orders: lets the owner/manager flip the kitchen to
    # "closed" so new orders (manual and simulated platform orders) are
    # rejected while existing ones still flow to completion — the kitchen
    # can finish the current rush before taking new business.
    is_accepting_orders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
