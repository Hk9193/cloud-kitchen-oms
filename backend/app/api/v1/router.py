"""
WHY a central router aggregator: main.py stays clean (one include_router call)
and every future module just adds one line here instead of touching
main.py's app-creation logic.
"""

from fastapi import APIRouter

from app.api.v1.analytics import router as analytics_router
from app.api.v1.auth import router as auth_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.expenses import router as expenses_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.menu import router as menu_router
from app.api.v1.orders import router as orders_router
from app.api.v1.platforms import router as platforms_router
from app.api.v1.restaurant import router as restaurant_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(dashboard_router)
api_router.include_router(menu_router)
api_router.include_router(orders_router)
api_router.include_router(inventory_router)
api_router.include_router(analytics_router)
api_router.include_router(expenses_router)
api_router.include_router(platforms_router)
api_router.include_router(restaurant_router)
