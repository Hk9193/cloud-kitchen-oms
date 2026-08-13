"""
/api/analytics/* reporting routes — spec sections 10 (Analytics), 11
(Platform Analytics), 12 (Expense Management profit calc).

WHY period boundaries are query params (start/end dates) instead of fixed
"daily/weekly/monthly" endpoints as the spec literally lists them: a single
date-range-parameterized endpoint covers all three (frontend passes
today/today for daily, last-7-days for weekly, calendar-month for monthly)
without three near-identical handlers that would drift out of sync over
time. The frontend's date filtering (spec section 10: "Allow date
filtering") maps directly onto these params either way.
"""

from datetime import date as date_type
from datetime import timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.expense import Expense
from app.models.order import Order, OrderItem, OrderStatus
from app.models.user import CASHIER, MANAGER, OWNER, User
from app.schemas.analytics import BestSellingItem, DailyRevenuePoint, PeriodSummary, PlatformBreakdownRow

router = APIRouter(prefix="/analytics", tags=["analytics"])

# WHY Cashier can view analytics but Kitchen Staff cannot: spec section 13's
# role table lists "Cashier: Orders + payments" (payments implies visibility
# into revenue) while Kitchen Staff is scoped to "Kitchen orders only" —
# financial reporting isn't part of either role's stated scope for Kitchen
# Staff.
CAN_VIEW_ANALYTICS = [OWNER, MANAGER, CASHIER]


def _default_range(start: date_type | None, end: date_type | None) -> tuple[date_type, date_type]:
    # WHY default to "last 7 days" when no range is given: matches the
    # spec's "Weekly" analytics as the sensible default view rather than an
    # arbitrary all-time query that would slow down on a mature restaurant's
    # full order history every time the page loads with no filter applied.
    if end is None:
        end = date_type.today()
    if start is None:
        start = end - timedelta(days=6)
    return start, end


@router.get("/platforms", response_model=list[PlatformBreakdownRow])
def platform_breakdown(
    start: date_type | None = Query(default=None),
    end: date_type | None = Query(default=None),
    current_user: User = Depends(require_roles(CAN_VIEW_ANALYTICS)),
    db: Session = Depends(get_db),
):
    start, end = _default_range(start, end)
    rows = (
        db.query(
            Order.platform,
            func.count(Order.id).label("orders"),
            func.coalesce(func.sum(Order.total_amount), 0).label("revenue"),
        )
        .filter(
            Order.restaurant_id == current_user.restaurant_id,
            Order.status == OrderStatus.COMPLETED,
            func.date(Order.created_at) >= start,
            func.date(Order.created_at) <= end,
        )
        .group_by(Order.platform)
        .order_by(func.sum(Order.total_amount).desc())
        .all()
    )
    return [
        PlatformBreakdownRow(
            platform=row.platform.value,
            orders=row.orders,
            revenue=Decimal(row.revenue),
            average_order_value=(Decimal(row.revenue) / row.orders) if row.orders else Decimal("0"),
        )
        for row in rows
    ]


@router.get("/summary", response_model=PeriodSummary)
def period_summary(
    start: date_type | None = Query(default=None),
    end: date_type | None = Query(default=None),
    current_user: User = Depends(require_roles(CAN_VIEW_ANALYTICS)),
    db: Session = Depends(get_db),
):
    start, end = _default_range(start, end)

    completed_row = (
        db.query(
            func.count(Order.id).label("orders"),
            func.coalesce(func.sum(Order.total_amount), 0).label("revenue"),
        )
        .filter(
            Order.restaurant_id == current_user.restaurant_id,
            Order.status == OrderStatus.COMPLETED,
            func.date(Order.created_at) >= start,
            func.date(Order.created_at) <= end,
        )
        .first()
    )

    cancelled_count = (
        db.query(func.count(Order.id))
        .filter(
            Order.restaurant_id == current_user.restaurant_id,
            Order.status.in_([OrderStatus.CANCELLED, OrderStatus.REJECTED]),
            func.date(Order.created_at) >= start,
            func.date(Order.created_at) <= end,
        )
        .scalar()
        or 0
    )

    total_expenses = (
        db.query(func.coalesce(func.sum(Expense.amount), 0))
        .filter(
            Expense.restaurant_id == current_user.restaurant_id,
            Expense.expense_date >= start,
            Expense.expense_date <= end,
        )
        .scalar()
        or 0
    )

    orders = completed_row.orders or 0
    revenue = Decimal(completed_row.revenue or 0)
    expenses = Decimal(total_expenses)

    return PeriodSummary(
        period_start=start,
        period_end=end,
        orders=orders,
        revenue=revenue,
        cancelled_orders=cancelled_count,
        average_order_value=(revenue / orders) if orders else Decimal("0"),
        total_expenses=expenses,
        # WHY "estimated" in the field name (spec section 12 says "Estimated
        # Profit" explicitly): this is revenue minus LOGGED expenses only —
        # it can't account for expenses the owner hasn't entered yet, so
        # it's an estimate by definition, not an audited profit figure.
        estimated_profit=revenue - expenses,
    )


@router.get("/revenue-trend", response_model=list[DailyRevenuePoint])
def revenue_trend(
    start: date_type | None = Query(default=None),
    end: date_type | None = Query(default=None),
    current_user: User = Depends(require_roles(CAN_VIEW_ANALYTICS)),
    db: Session = Depends(get_db),
):
    start, end = _default_range(start, end)
    rows = (
        db.query(
            func.date(Order.created_at).label("day"),
            func.count(Order.id).label("orders"),
            func.coalesce(func.sum(Order.total_amount), 0).label("revenue"),
        )
        .filter(
            Order.restaurant_id == current_user.restaurant_id,
            Order.status == OrderStatus.COMPLETED,
            func.date(Order.created_at) >= start,
            func.date(Order.created_at) <= end,
        )
        .group_by(func.date(Order.created_at))
        .order_by(func.date(Order.created_at))
        .all()
    )
    return [DailyRevenuePoint(date=row.day, revenue=Decimal(row.revenue), orders=row.orders) for row in rows]


@router.get("/best-sellers", response_model=list[BestSellingItem])
def best_sellers(
    start: date_type | None = Query(default=None),
    end: date_type | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(require_roles(CAN_VIEW_ANALYTICS)),
    db: Session = Depends(get_db),
):
    start, end = _default_range(start, end)
    rows = (
        db.query(
            OrderItem.item_name,
            func.sum(OrderItem.quantity).label("quantity_sold"),
            func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0).label("revenue"),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .filter(
            Order.restaurant_id == current_user.restaurant_id,
            Order.status == OrderStatus.COMPLETED,
            func.date(Order.created_at) >= start,
            func.date(Order.created_at) <= end,
        )
        .group_by(OrderItem.item_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(limit)
        .all()
    )
    return [
        BestSellingItem(item_name=row.item_name, quantity_sold=int(row.quantity_sold), revenue=Decimal(row.revenue))
        for row in rows
    ]
