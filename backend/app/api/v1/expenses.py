import uuid
from datetime import date as date_type

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.expense import Expense
from app.models.user import MANAGER, OWNER, User
from app.schemas.analytics import ExpenseCreate, ExpenseOut

router = APIRouter(prefix="/expenses", tags=["expenses"])

# WHY only Owner/Manager, unlike Orders which Cashier can also create: spec
# section 13 lists expense visibility nowhere in Cashier's scope ("Orders +
# payments" — payments received, not money spent), so logging cost data
# stays with the roles who see the full financial picture.
CAN_MANAGE_EXPENSES = [OWNER, MANAGER]


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    start: date_type | None = Query(default=None),
    end: date_type | None = Query(default=None),
    current_user: User = Depends(require_roles(CAN_MANAGE_EXPENSES)),
    db: Session = Depends(get_db),
):
    query = db.query(Expense).filter(Expense.restaurant_id == current_user.restaurant_id)
    if start:
        query = query.filter(Expense.expense_date >= start)
    if end:
        query = query.filter(Expense.expense_date <= end)
    return query.order_by(Expense.expense_date.desc()).all()


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreate,
    current_user: User = Depends(require_roles(CAN_MANAGE_EXPENSES)),
    db: Session = Depends(get_db),
):
    expense = Expense(restaurant_id=current_user.restaurant_id, **payload.model_dump())
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: uuid.UUID,
    current_user: User = Depends(require_roles(CAN_MANAGE_EXPENSES)),
    db: Session = Depends(get_db),
):
    expense = (
        db.query(Expense)
        .filter(Expense.id == expense_id, Expense.restaurant_id == current_user.restaurant_id)
        .first()
    )
    if expense is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found")
    db.delete(expense)
    db.commit()
