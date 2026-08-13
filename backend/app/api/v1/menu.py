"""
/api/menu and /api/categories routes — spec section 7 (Menu Management).

WHY writes are restricted to OWNER/MANAGER but reads are open to any
authenticated role: Kitchen Staff and Cashiers need to SEE the menu (to know
prep times, check if something's out of stock) but shouldn't be able to
change prices or delete items — that's an Owner/Manager decision per spec
section 13's role table ("Manager: Orders + inventory + analytics" implies
menu-adjacent write access; Kitchen Staff/Cashier do not get it).
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.models.category import Category
from app.models.menu_item import MenuItem
from app.models.user import CASHIER, KITCHEN_STAFF, MANAGER, OWNER, User
from app.schemas.menu import (
    CategoryCreate,
    CategoryOut,
    CategoryUpdate,
    CategoryWithItems,
    MenuItemCreate,
    MenuItemOut,
    MenuItemUpdate,
)

router = APIRouter(tags=["menu"])

ALL_ROLES = [OWNER, MANAGER, KITCHEN_STAFF, CASHIER]
CAN_EDIT_MENU = [OWNER, MANAGER]


# ---------------------------------------------------------------------------
# Categories
# ---------------------------------------------------------------------------

@router.get("/categories", response_model=list[CategoryOut])
def list_categories(
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    return (
        db.query(Category)
        .filter(Category.restaurant_id == current_user.restaurant_id)
        .order_by(Category.sort_order, Category.name)
        .all()
    )


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    current_user: User = Depends(require_roles(CAN_EDIT_MENU)),
    db: Session = Depends(get_db),
):
    category = Category(restaurant_id=current_user.restaurant_id, **payload.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def _get_category_or_404(db: Session, restaurant_id: uuid.UUID, category_id: uuid.UUID) -> Category:
    category = (
        db.query(Category)
        .filter(Category.id == category_id, Category.restaurant_id == restaurant_id)
        .first()
    )
    if category is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found")
    return category


@router.patch("/categories/{category_id}", response_model=CategoryOut)
def update_category(
    category_id: uuid.UUID,
    payload: CategoryUpdate,
    current_user: User = Depends(require_roles(CAN_EDIT_MENU)),
    db: Session = Depends(get_db),
):
    category = _get_category_or_404(db, current_user.restaurant_id, category_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(category, field, value)
    db.commit()
    db.refresh(category)
    return category


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: uuid.UUID,
    current_user: User = Depends(require_roles(CAN_EDIT_MENU)),
    db: Session = Depends(get_db),
):
    category = _get_category_or_404(db, current_user.restaurant_id, category_id)
    # WHY block deletion if items exist instead of cascading: silently
    # deleting an entire category's dishes because someone clicked delete on
    # the category is exactly the kind of destructive surprise spec section
    # 24's UX principles (clear error states) are meant to prevent. Owners
    # should deactivate or reassign items first.
    if category.menu_items:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a category that still has menu items. Move or delete its items first.",
        )
    db.delete(category)
    db.commit()


# ---------------------------------------------------------------------------
# Menu items
# ---------------------------------------------------------------------------

@router.get("/menu", response_model=list[CategoryWithItems])
def list_menu(
    current_user: User = Depends(require_roles(ALL_ROLES)),
    db: Session = Depends(get_db),
):
    """
    WHY this returns categories WITH nested items (not a flat item list):
    the Menu Management screen and the Kitchen Display's item lookups both
    want the menu grouped by category — returning it pre-grouped avoids the
    frontend re-implementing that grouping on every page that shows the menu.
    """
    categories = (
        db.query(Category)
        .options(joinedload(Category.menu_items))
        .filter(Category.restaurant_id == current_user.restaurant_id)
        .order_by(Category.sort_order, Category.name)
        .all()
    )
    return categories


def _get_menu_item_or_404(db: Session, restaurant_id: uuid.UUID, item_id: uuid.UUID) -> MenuItem:
    item = (
        db.query(MenuItem)
        .filter(MenuItem.id == item_id, MenuItem.restaurant_id == restaurant_id)
        .first()
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    return item


@router.post("/menu", response_model=MenuItemOut, status_code=status.HTTP_201_CREATED)
def create_menu_item(
    payload: MenuItemCreate,
    current_user: User = Depends(require_roles(CAN_EDIT_MENU)),
    db: Session = Depends(get_db),
):
    # WHY verify the category belongs to this restaurant before inserting:
    # without this check, a compromised or buggy client could attach a menu
    # item to another restaurant's category_id (relevant once Phase 33's
    # multi-tenant expansion happens) — this keeps tenant isolation real, not
    # just theoretical.
    _get_category_or_404(db, current_user.restaurant_id, payload.category_id)

    item = MenuItem(restaurant_id=current_user.restaurant_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/menu/{item_id}", response_model=MenuItemOut)
def update_menu_item(
    item_id: uuid.UUID,
    payload: MenuItemUpdate,
    current_user: User = Depends(require_roles(CAN_EDIT_MENU)),
    db: Session = Depends(get_db),
):
    item = _get_menu_item_or_404(db, current_user.restaurant_id, item_id)
    updates = payload.model_dump(exclude_unset=True)
    if "category_id" in updates:
        _get_category_or_404(db, current_user.restaurant_id, updates["category_id"])
    for field, value in updates.items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.patch("/menu/{item_id}/toggle-stock", response_model=MenuItemOut)
def toggle_stock(
    item_id: uuid.UUID,
    # WHY Kitchen Staff CAN toggle stock (unlike editing price/name): running
    # out of an ingredient mid-shift is exactly the moment a cook needs to
    # mark an item out-of-stock immediately, without waiting for a manager —
    # spec section 8/24 both emphasize fast, touch-friendly kitchen actions.
    current_user: User = Depends(require_roles([OWNER, MANAGER, KITCHEN_STAFF])),
    db: Session = Depends(get_db),
):
    item = _get_menu_item_or_404(db, current_user.restaurant_id, item_id)
    item.is_out_of_stock = not item.is_out_of_stock
    db.commit()
    db.refresh(item)
    return item


@router.delete("/menu/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_menu_item(
    item_id: uuid.UUID,
    current_user: User = Depends(require_roles(CAN_EDIT_MENU)),
    db: Session = Depends(get_db),
):
    item = _get_menu_item_or_404(db, current_user.restaurant_id, item_id)
    db.delete(item)
    db.commit()
