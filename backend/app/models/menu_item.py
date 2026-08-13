"""
MenuItem model — spec section 7 (Menu Management).

WHY separate `is_active` and `is_out_of_stock` booleans instead of one status
flag: they mean different things to an owner. `is_active` = "this item is on
the menu at all" (a seasonal item taken off the menu for months). `is_out_of_stock`
= "we normally sell this but ran out today" (toggled multiple times a day by
kitchen staff). Collapsing them into one enum would make it impossible to
tell "permanently retired" apart from "temporarily 86'd" in the UI or in
analytics ("how often does item X run out" is a genuinely useful report that
needs this distinction).

WHY price and tax as separate columns (not tax-inclusive pricing baked in):
GST reporting (spec section 7 "Set GST/tax") requires knowing the pre-tax
price and rate separately for invoicing/compliance — a single tax-inclusive
number can't be un-mixed reliably once discounts or multiple tax slabs enter
the picture in later phases.
"""

import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class MenuItem(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "menu_items"

    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("categories.id"), nullable=False, index=True
    )

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # WHY Numeric(10, 2) instead of Float for money: floating point can't
    # represent currency exactly (0.1 + 0.2 != 0.3 in binary float), which
    # compounds into real accounting discrepancies over thousands of orders.
    # Numeric is the standard choice for any monetary column.
    price: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    gst_percentage: Mapped[float] = mapped_column(Numeric(5, 2), default=5.00)

    preparation_time_minutes: Mapped[int] = mapped_column(Integer, default=15)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_out_of_stock: Mapped[bool] = mapped_column(Boolean, default=False)

    category: Mapped["Category"] = relationship(back_populates="menu_items")  # noqa: F821
