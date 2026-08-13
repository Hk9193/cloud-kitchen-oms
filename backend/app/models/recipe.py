"""
Recipe + RecipeItem models — spec section 9 (Automatic Inventory Deduction).

WHY Recipe is its own table (1:1 with MenuItem) rather than putting
`recipe_items` directly on MenuItem: keeps MenuItem focused on customer-facing
concerns (price, description, category) separate from kitchen-facing
concerns (what it's made of). It also matches spec section 9's explicit
requirement: "Make this configurable" — a menu item might have NO recipe at
all (deduction simply doesn't fire for it), which a nullable/optional Recipe
relationship expresses cleanly.
"""

import uuid

from sqlalchemy import ForeignKey, Numeric
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class Recipe(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "recipes"

    menu_item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("menu_items.id"), unique=True, nullable=False
    )

    items: Mapped[list["RecipeItem"]] = relationship(back_populates="recipe", cascade="all, delete-orphan")


class RecipeItem(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "recipe_items"

    recipe_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("recipes.id"), nullable=False)
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("inventory_items.id"), nullable=False
    )
    # WHY quantity_required is per ONE unit of the menu item (not per order):
    # an order line for "3x Burger" multiplies this by 3 at deduction time
    # (see services/inventory_service.py) — storing it per-order-line would
    # duplicate the same number across every order instead of defining it
    # once on the recipe.
    quantity_required: Mapped[float] = mapped_column(Numeric(10, 3), nullable=False)

    recipe: Mapped["Recipe"] = relationship(back_populates="items")
    inventory_item: Mapped["InventoryItem"] = relationship(back_populates="recipe_lines")  # noqa: F821
