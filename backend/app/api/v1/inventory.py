import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.inventory import InventoryItem, StockTransaction, StockTransactionType
from app.models.menu_item import MenuItem
from app.models.recipe import Recipe, RecipeItem
from app.models.user import KITCHEN_STAFF, MANAGER, OWNER, User
from app.schemas.inventory import (
    InventoryItemCreate,
    InventoryItemOut,
    InventoryItemUpdate,
    RecipeOut,
    RecipeSet,
    StockAdjustment,
)

router = APIRouter(tags=["inventory"])

# WHY Kitchen Staff can read inventory but not create/edit/adjust it: they
# need to know what's available (spec section 6 kitchen display checks), but
# stock levels/purchasing are a Manager/Owner responsibility per spec
# section 13's role table.
CAN_VIEW = [OWNER, MANAGER, KITCHEN_STAFF]
CAN_MANAGE = [OWNER, MANAGER]


@router.get("/inventory", response_model=list[InventoryItemOut])
def list_inventory(
    current_user: User = Depends(require_roles(CAN_VIEW)),
    db: Session = Depends(get_db),
):
    return (
        db.query(InventoryItem)
        .filter(InventoryItem.restaurant_id == current_user.restaurant_id)
        .order_by(InventoryItem.name)
        .all()
    )


@router.post("/inventory", response_model=InventoryItemOut, status_code=status.HTTP_201_CREATED)
def create_inventory_item(
    payload: InventoryItemCreate,
    current_user: User = Depends(require_roles(CAN_MANAGE)),
    db: Session = Depends(get_db),
):
    item = InventoryItem(restaurant_id=current_user.restaurant_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def _get_inventory_item_or_404(db: Session, restaurant_id: uuid.UUID, item_id: uuid.UUID) -> InventoryItem:
    item = (
        db.query(InventoryItem)
        .filter(InventoryItem.id == item_id, InventoryItem.restaurant_id == restaurant_id)
        .first()
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Inventory item not found")
    return item


@router.patch("/inventory/{item_id}", response_model=InventoryItemOut)
def update_inventory_item(
    item_id: uuid.UUID,
    payload: InventoryItemUpdate,
    current_user: User = Depends(require_roles(CAN_MANAGE)),
    db: Session = Depends(get_db),
):
    item = _get_inventory_item_or_404(db, current_user.restaurant_id, item_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.post("/inventory/{item_id}/adjust", response_model=InventoryItemOut)
def adjust_stock(
    item_id: uuid.UUID,
    payload: StockAdjustment,
    current_user: User = Depends(require_roles(CAN_MANAGE)),
    db: Session = Depends(get_db),
):
    """
    WHY MANUAL_ADJUSTMENT is the transaction_type here unconditionally: this
    endpoint is explicitly the "Stock adjustment" feature from spec section
    8 — a human correcting/updating stock (received a delivery, counted
    wastage). ORDER_DEDUCTION transactions are never created through this
    endpoint; only the automatic deduction service creates those (see
    services/inventory_service.py), keeping the two transaction sources from
    ever being confused with each other in the audit trail.
    """
    item = _get_inventory_item_or_404(db, current_user.restaurant_id, item_id)
    item.current_stock = item.current_stock + payload.quantity_change
    db.add(
        StockTransaction(
            restaurant_id=current_user.restaurant_id,
            inventory_item_id=item.id,
            transaction_type=StockTransactionType.MANUAL_ADJUSTMENT,
            quantity_change=payload.quantity_change,
            note=payload.note,
        )
    )
    db.commit()
    db.refresh(item)
    return item


@router.delete("/inventory/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_inventory_item(
    item_id: uuid.UUID,
    current_user: User = Depends(require_roles(CAN_MANAGE)),
    db: Session = Depends(get_db),
):
    item = _get_inventory_item_or_404(db, current_user.restaurant_id, item_id)
    db.delete(item)
    db.commit()


# ---------------------------------------------------------------------------
# Recipes (spec section 9 - configurable per menu item)
# ---------------------------------------------------------------------------

@router.get("/menu/{menu_item_id}/recipe", response_model=RecipeOut)
def get_recipe(
    menu_item_id: uuid.UUID,
    current_user: User = Depends(require_roles(CAN_VIEW)),
    db: Session = Depends(get_db),
):
    menu_item = (
        db.query(MenuItem)
        .filter(MenuItem.id == menu_item_id, MenuItem.restaurant_id == current_user.restaurant_id)
        .first()
    )
    if menu_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")

    recipe = db.query(Recipe).filter(Recipe.menu_item_id == menu_item_id).first()
    if recipe is None:
        return RecipeOut(menu_item_id=menu_item_id, items=[])

    return RecipeOut(
        menu_item_id=menu_item_id,
        items=[
            {
                "inventory_item_id": line.inventory_item_id,
                "inventory_item_name": line.inventory_item.name,
                "unit": line.inventory_item.unit,
                "quantity_required": line.quantity_required,
            }
            for line in recipe.items
        ],
    )


@router.put("/menu/{menu_item_id}/recipe", response_model=RecipeOut)
def set_recipe(
    menu_item_id: uuid.UUID,
    payload: RecipeSet,
    current_user: User = Depends(require_roles(CAN_MANAGE)),
    db: Session = Depends(get_db),
):
    menu_item = (
        db.query(MenuItem)
        .filter(MenuItem.id == menu_item_id, MenuItem.restaurant_id == current_user.restaurant_id)
        .first()
    )
    if menu_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")

    # WHY validate every referenced inventory_item_id belongs to this
    # restaurant BEFORE writing anything: prevents a recipe from silently
    # linking to another tenant's inventory item (tenant-isolation, same
    # reasoning as the category check in menu.py's create_menu_item).
    inventory_ids = {line.inventory_item_id for line in payload.items}
    if inventory_ids:
        found = (
            db.query(InventoryItem.id)
            .filter(InventoryItem.id.in_(inventory_ids), InventoryItem.restaurant_id == current_user.restaurant_id)
            .all()
        )
        found_ids = {row.id for row in found}
        missing = inventory_ids - found_ids
        if missing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown inventory item(s): {', '.join(str(i) for i in missing)}",
            )

    recipe = db.query(Recipe).filter(Recipe.menu_item_id == menu_item_id).first()
    if recipe is None:
        recipe = Recipe(menu_item_id=menu_item_id)
        db.add(recipe)
        db.flush()
    else:
        # WHY delete-then-recreate lines instead of diffing old vs new:
        # this endpoint is an explicit "replace the whole recipe" contract
        # (see RecipeSet's docstring) — a full delete+recreate is simpler
        # and less error-prone than computing an add/update/remove diff for
        # what's typically a handful of ingredient lines.
        db.query(RecipeItem).filter(RecipeItem.recipe_id == recipe.id).delete()

    for line in payload.items:
        db.add(
            RecipeItem(
                recipe_id=recipe.id,
                inventory_item_id=line.inventory_item_id,
                quantity_required=line.quantity_required,
            )
        )
    db.commit()

    return get_recipe(menu_item_id, current_user, db)
