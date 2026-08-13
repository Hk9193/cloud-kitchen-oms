"""
/api/analytics/dashboard - Today's Overview (spec section 4).

WHY this now runs real aggregate queries instead of the Phase 1 zero-stub:
the `orders` table exists as of Phase 2, so this endpoint's contract
(TodayOverview shape) — defined and already consumed by the frontend since
Phase 1 — can now be backed by real data without any frontend changes.
"""

from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import case, func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.order import Order, OrderStatus
from app.models.user import User

router = APIRouter(prefix="/analytics", tags=["analytics"])


class TodayOverview(BaseModel):
    total_orders: int
    new_orders: int
    preparing: int
    ready: int
    completed: int
    cancelled: int
    todays_revenue: float
    average_order_value: float


@router.get("/dashboard/today", response_model=TodayOverview)
def get_today_overview(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # WHY one query with conditional SUM/COUNT (case-when) instead of six
    # separate COUNT queries per status: a single pass over today's orders
    # is far cheaper than the database re-scanning the same rows six times —
    # this matters once a busy kitchen has thousands of orders/day.
    row = (
        db.query(
            func.count(Order.id).label("total_orders"),
            func.sum(case((Order.status == OrderStatus.NEW, 1), else_=0)).label("new_orders"),
            func.sum(case((Order.status == OrderStatus.PREPARING, 1), else_=0)).label("preparing"),
            func.sum(case((Order.status == OrderStatus.READY, 1), else_=0)).label("ready"),
            func.sum(case((Order.status == OrderStatus.COMPLETED, 1), else_=0)).label("completed"),
            func.sum(case((Order.status == OrderStatus.CANCELLED, 1), else_=0)).label("cancelled"),
            # WHY revenue only counts COMPLETED orders: a NEW or CANCELLED
            # order hasn't actually generated revenue yet (or ever will, if
            # cancelled) — counting them would overstate "today's revenue"
            # with money that was never actually collected.
            func.coalesce(
                func.sum(case((Order.status == OrderStatus.COMPLETED, Order.total_amount), else_=0)), 0
            ).label("todays_revenue"),
        )
        .filter(Order.restaurant_id == current_user.restaurant_id, func.date(Order.created_at) == func.current_date())
        .one()
    )

    completed = row.completed or 0
    revenue = Decimal(row.todays_revenue or 0)
    average = (revenue / completed) if completed else Decimal("0")

    return TodayOverview(
        total_orders=row.total_orders or 0,
        new_orders=row.new_orders or 0,
        preparing=row.preparing or 0,
        ready=row.ready or 0,
        completed=completed,
        cancelled=row.cancelled or 0,
        todays_revenue=float(revenue),
        average_order_value=float(average.quantize(Decimal("0.01"))),
    )
