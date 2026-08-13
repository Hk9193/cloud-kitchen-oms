import uuid
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.inventory import StockUnit


class InventoryItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    unit: StockUnit
    current_stock: Decimal = Field(default=Decimal("0"), ge=0)
    minimum_stock: Decimal = Field(default=Decimal("0"), ge=0)
    purchase_price: Decimal | None = Field(default=None, ge=0)
    supplier: str | None = None


class InventoryItemUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    unit: StockUnit | None = None
    minimum_stock: Decimal | None = Field(default=None, ge=0)
    purchase_price: Decimal | None = Field(default=None, ge=0)
    supplier: str | None = None


class StockAdjustment(BaseModel):
    # WHY a signed `quantity_change` here instead of "new absolute stock
    # level": spec section 8 frames this as "Stock adjustment" (a delta
    # action — received a delivery, wasted some product), which is also how
    # StockTransaction records history. An absolute-value API would require
    # the frontend to compute the delta itself before displaying it in the
    # transaction log anyway.
    quantity_change: Decimal
    note: str | None = None


class InventoryItemOut(BaseModel):
    id: uuid.UUID
    name: str
    unit: StockUnit
    current_stock: Decimal
    minimum_stock: Decimal
    purchase_price: Decimal | None
    supplier: str | None
    is_low_stock: bool

    model_config = {"from_attributes": True}


class RecipeItemInput(BaseModel):
    inventory_item_id: uuid.UUID
    quantity_required: Decimal = Field(gt=0)


class RecipeSet(BaseModel):
    # WHY a full replace-the-list operation (PUT-style) instead of
    # add/remove-one-line endpoints: a recipe's ingredient list is edited as
    # a whole unit in the UI (spec section 9's example shows the complete
    # "Burger requires: Bun, Patty, Cheese, Sauce" list at once) — the owner
    # naturally thinks in terms of "here's the full recipe now," not
    # incremental line edits.
    items: list[RecipeItemInput]


class RecipeItemOut(BaseModel):
    inventory_item_id: uuid.UUID
    inventory_item_name: str
    unit: StockUnit
    quantity_required: Decimal


class RecipeOut(BaseModel):
    menu_item_id: uuid.UUID
    items: list[RecipeItemOut]
