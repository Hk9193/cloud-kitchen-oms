import uuid
from datetime import date as date_type
from decimal import Decimal

from pydantic import BaseModel, Field


class ExpenseCreate(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    description: str | None = None
    amount: Decimal = Field(gt=0)
    expense_date: date_type


class ExpenseOut(BaseModel):
    id: uuid.UUID
    category: str
    description: str | None
    amount: Decimal
    expense_date: date_type

    model_config = {"from_attributes": True}


class PlatformBreakdownRow(BaseModel):
    platform: str
    orders: int
    revenue: Decimal
    average_order_value: Decimal


class PeriodSummary(BaseModel):
    period_start: date_type
    period_end: date_type
    orders: int
    revenue: Decimal
    cancelled_orders: int
    average_order_value: Decimal
    total_expenses: Decimal
    estimated_profit: Decimal


class DailyRevenuePoint(BaseModel):
    date: date_type
    revenue: Decimal
    orders: int


class BestSellingItem(BaseModel):
    item_name: str
    quantity_sold: int
    revenue: Decimal
