"""
Category model — spec section 7 requires categories (Biryani, Pizza, Burgers,
Snacks, Beverages, Desserts) to be editable, not a hardcoded enum.

WHY a table instead of a Python Enum/CHECK constraint on menu_items.category:
An enum would need a migration every time the owner wants to rename or add a
category from the admin UI. A lookup table lets that happen with a plain
INSERT/UPDATE — no deploy required. This is the same reasoning as Role in
Phase 1 (see app/models/user.py).
"""

import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Category(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "categories"

    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # WHY a manual sort_order column instead of relying on created_at or name
    # ordering: owners expect to control the order categories appear in the
    # Kitchen Display / menu editor (e.g. Biryani before Beverages because
    # that's the kitchen's prep priority), which alphabetical or
    # chronological ordering can't guarantee.
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(default=True)

    menu_items: Mapped[list["MenuItem"]] = relationship(back_populates="category")  # noqa: F821
