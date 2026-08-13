import uuid
from decimal import Decimal

from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    sort_order: int = 0


class CategoryUpdate(BaseModel):
    # WHY every field optional here (unlike Create): PATCH-style partial
    # updates are how the Menu Management screen's inline edit fields work —
    # renaming a category shouldn't require resending sort_order and
    # is_active too.
    name: str | None = Field(default=None, min_length=1, max_length=100)
    sort_order: int | None = None
    is_active: bool | None = None


class CategoryOut(BaseModel):
    id: uuid.UUID
    name: str
    sort_order: int
    is_active: bool

    model_config = {"from_attributes": True}


class MenuItemCreate(BaseModel):
    category_id: uuid.UUID
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    image_url: str | None = None
    price: Decimal = Field(gt=0)
    gst_percentage: Decimal = Field(default=Decimal("5.00"), ge=0, le=100)
    preparation_time_minutes: int = Field(default=15, ge=1)


class MenuItemUpdate(BaseModel):
    category_id: uuid.UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    image_url: str | None = None
    price: Decimal | None = Field(default=None, gt=0)
    gst_percentage: Decimal | None = Field(default=None, ge=0, le=100)
    preparation_time_minutes: int | None = Field(default=None, ge=1)
    is_active: bool | None = None
    is_out_of_stock: bool | None = None


class MenuItemOut(BaseModel):
    id: uuid.UUID
    category_id: uuid.UUID
    name: str
    description: str | None
    image_url: str | None
    price: Decimal
    gst_percentage: Decimal
    preparation_time_minutes: int
    is_active: bool
    is_out_of_stock: bool

    model_config = {"from_attributes": True}


class CategoryWithItems(CategoryOut):
    menu_items: list[MenuItemOut] = []
