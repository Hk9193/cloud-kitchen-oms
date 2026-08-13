"""
Expense model — spec section 12 (Expense Management).

WHY category is a plain string (not a lookup table like Category for menu
items): the spec's expense categories (Ingredients, Packaging, Delivery,
Rent, Electricity, Staff, Marketing, Platform commissions, Other) are far
more stable/generic than menu categories an owner customizes constantly —
these read more like a fixed accounting chart-of-accounts. A CHECK-free plain
string still keeps this simple to extend without a lookup-table+FK for
something this static, while the frontend can offer the spec's list as
suggested/default options.
"""

import uuid
from datetime import date as date_type

from sqlalchemy import Date, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Expense(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "expenses"

    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    # WHY a separate `expense_date` from `created_at`: an owner often logs
    # last week's electricity bill today — the date the EXPENSE occurred
    # (for profit/loss reporting per period) must be settable independently
    # of when the row was entered into the system.
    expense_date: Mapped[date_type] = mapped_column(Date, nullable=False)
