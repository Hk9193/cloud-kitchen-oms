"""
/api/restaurant routes — kitchen open/closed (accepting orders) status.

WHY a dedicated endpoint instead of folding this into the (future) restaurant
settings CRUD: the "currently accepting orders" toggle is a high-frequency,
operational control used on the Dashboard and Kitchen Display — it deserves a
narrow, fast endpoint that Owner/Manager can flip without exposing the rest of
the restaurant's settings.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.restaurant import Restaurant
from app.models.user import MANAGER, OWNER, User

router = APIRouter(prefix="/restaurant", tags=["restaurant"])

# WHY Owner/Manager only: flipping the kitchen open/closed is a business
# decision (spec section 13 role table) — Kitchen Staff and Cashier shouldn't
# be able to stop the kitchen from taking orders.
CAN_TOGGLE = [OWNER, MANAGER]


class RestaurantStatusOut(BaseModel):
    is_accepting_orders: bool


class RestaurantStatusUpdate(BaseModel):
    is_accepting_orders: bool


@router.get("/status", response_model=RestaurantStatusOut)
def get_restaurant_status(
    current_user: User = Depends(require_roles(CAN_TOGGLE)),
    db: Session = Depends(get_db),
):
    restaurant = db.get(Restaurant, current_user.restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    return RestaurantStatusOut(is_accepting_orders=restaurant.is_accepting_orders)


@router.patch("/status", response_model=RestaurantStatusOut)
def update_restaurant_status(
    payload: RestaurantStatusUpdate,
    current_user: User = Depends(require_roles(CAN_TOGGLE)),
    db: Session = Depends(get_db),
):
    restaurant = db.get(Restaurant, current_user.restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    restaurant.is_accepting_orders = payload.is_accepting_orders
    db.commit()
    db.refresh(restaurant)
    return RestaurantStatusOut(is_accepting_orders=restaurant.is_accepting_orders)