"""
Inventory models — spec section 8 (Inventory Management).

WHY current_stock lives directly on InventoryItem instead of being derived
by summing StockTransactions on every read: recipe auto-deduction (section 9)
and the low-stock dashboard check both need current_stock cheaply and often
(every order completion, every dashboard load). Summing a transaction log on
every read doesn't scale past a few thousand transactions. Instead,
current_stock is a running total that every StockTransaction updates
atomically, and StockTransaction remains the audit trail of *how* it got
there — the same "maintain both a running total AND an append-only ledger"
pattern used by real inventory/accounting systems.
"""

import enum
import uuid

from sqlalchemy import Enum as SAEnum
from sqlalchemy import ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPKMixin


class StockUnit(str, enum.Enum):
    KG = "KG"
    G = "G"
    L = "L"
    ML = "ML"
    PIECE = "PIECE"
    PACK = "PACK"


class StockTransactionType(str, enum.Enum):
    PURCHASE = "PURCHASE"
    ORDER_DEDUCTION = "ORDER_DEDUCTION"
    MANUAL_ADJUSTMENT = "MANUAL_ADJUSTMENT"
    WASTAGE = "WASTAGE"


class InventoryItem(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "inventory_items"

    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    unit: Mapped[StockUnit] = mapped_column(SAEnum(StockUnit, name="stock_unit"), nullable=False)

    current_stock: Mapped[float] = mapped_column(Numeric(10, 3), nullable=False, default=0)
    minimum_stock: Mapped[float] = mapped_column(Numeric(10, 3), nullable=False, default=0)
    purchase_price: Mapped[float | None] = mapped_column(Numeric(10, 2), nullable=True)
    supplier: Mapped[str | None] = mapped_column(String(200), nullable=True)

    recipe_lines: Mapped[list["RecipeItem"]] = relationship(back_populates="inventory_item")  # noqa: F821

    @property
    def is_low_stock(self) -> bool:
        return self.current_stock <= self.minimum_stock


class StockTransaction(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "stock_transactions"

    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("restaurants.id"), nullable=False, index=True
    )
    inventory_item_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("inventory_items.id"), nullable=False, index=True
    )
    order_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("orders.id"), nullable=True
    )

    transaction_type: Mapped[StockTransactionType] = mapped_column(
        SAEnum(StockTransactionType, name="stock_transaction_type"), nullable=False
    )
    # WHY signed quantity (negative for deductions) rather than a separate
    # "direction" column: lets every consumer (this model's own history view,
    # future reporting) just SUM(quantity) over a date range to get net
    # stock movement, without a CASE statement to flip sign based on type.
    quantity_change: Mapped[float] = mapped_column(Numeric(10, 3), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
