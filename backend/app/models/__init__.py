# WHY import every model here: Alembic's `--autogenerate` inspects
# Base.metadata to diff against the live database. If a model module is never
# imported anywhere, SQLAlchemy never registers its table, and Alembic will
# silently "forget" to create it. Centralizing imports in this __init__.py
# means `from app.models import Base` (via env.py) always sees every table.
from app.core.database import Base  # noqa: F401
from app.models.restaurant import Restaurant  # noqa: F401
from app.models.user import Role, User  # noqa: F401
from app.models.category import Category  # noqa: F401
from app.models.menu_item import MenuItem  # noqa: F401
from app.models.order import Order, OrderItem, OrderPlatform, OrderStatus, PaymentStatus  # noqa: F401
from app.models.inventory import InventoryItem, StockTransaction, StockTransactionType, StockUnit  # noqa: F401
from app.models.recipe import Recipe, RecipeItem  # noqa: F401
from app.models.expense import Expense  # noqa: F401

__all__ = [
    "Base",
    "Restaurant",
    "Role",
    "User",
    "Category",
    "MenuItem",
    "Order",
    "OrderItem",
    "OrderPlatform",
    "OrderStatus",
    "PaymentStatus",
    "InventoryItem",
    "StockTransaction",
    "StockTransactionType",
    "StockUnit",
    "Recipe",
    "RecipeItem",
    "Expense",
]
