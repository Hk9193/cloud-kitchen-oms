"""
Idempotent seed script.

WHY a seed script instead of relying on a UI signup flow for the very first
user: cloud kitchen OMS deployments start with zero rows, and there's a
chicken-and-egg problem — you need an Owner account to log in and create more
users, but nothing creates that first Owner. This script is meant to run once
after `alembic upgrade head` on a fresh database (see README / docker-compose
entrypoint).

WHY idempotent (checks "does this already exist" before inserting): so it's
safe to run again accidentally (e.g. re-run in CI or on container restart)
without crashing on a duplicate-key error or creating duplicate demo data.
"""

from decimal import Decimal

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.category import Category
from app.models.menu_item import MenuItem
from app.models.order import Order, OrderItem, OrderPlatform, OrderStatus, PaymentStatus
from app.models.restaurant import Restaurant
from app.models.user import DEFAULT_ROLES, OWNER, Role, User
from app.services.order_service import calculate_order_totals, generate_order_number
from app.schemas.order import OrderCreate, OrderItemCreate


def seed() -> None:
    db = SessionLocal()
    try:
        # 1. Roles
        existing_role_names = {r.name for r in db.query(Role).all()}
        for role_name in DEFAULT_ROLES:
            if role_name not in existing_role_names:
                db.add(Role(name=role_name))
        db.commit()

        roles_by_name = {r.name: r for r in db.query(Role).all()}

        # 2. Demo restaurant
        restaurant = db.query(Restaurant).filter(Restaurant.name == "Demo Cloud Kitchen").first()
        if restaurant is None:
            restaurant = Restaurant(name="Demo Cloud Kitchen", address="Pune, Maharashtra, India")
            db.add(restaurant)
            db.commit()
            db.refresh(restaurant)

        # 3. Demo owner user (email/password are DEV-ONLY placeholders — change immediately)
        owner_email = "owner@demo-kitchen.com"
        owner = db.query(User).filter(User.email == owner_email).first()
        if owner is None:
            owner = User(
                restaurant_id=restaurant.id,
                role_id=roles_by_name[OWNER].id,
                full_name="Demo Owner",
                email=owner_email,
                hashed_password=hash_password("ChangeMe123!"),
                is_active=True,
            )
            db.add(owner)
            db.commit()
            print(f"Seeded demo owner: {owner_email} / ChangeMe123!  (CHANGE THIS PASSWORD)")
        else:
            print("Seed data already present — nothing to do.")

        # 4. Sample categories + menu items (Phase 2) — WHY only seeded if no
        # categories exist yet: keeps this script idempotent/safe to re-run
        # without creating duplicate menu data on every restart.
        if db.query(Category).filter(Category.restaurant_id == restaurant.id).count() == 0:
            seed_menu(db, restaurant.id)
            print("Seeded sample categories and menu items.")

        if db.query(Order).filter(Order.restaurant_id == restaurant.id).count() == 0:
            seed_orders(db, restaurant.id)
            print("Seeded sample orders for today's dashboard.")
    finally:
        db.close()


def seed_menu(db, restaurant_id) -> None:
    """
    WHY these specific categories/items: they match spec section 7's example
    categories (Biryani, Pizza, Burgers, Snacks, Beverages, Desserts)
    verbatim, so a fresh demo install immediately shows a realistic-looking
    cloud kitchen menu instead of an empty state.
    """
    catalog = {
        "Biryani": [("Chicken Biryani", "450.00", 5.0, 25), ("Veg Biryani", "320.00", 5.0, 20)],
        "Pizza": [("Margherita Pizza", "349.00", 5.0, 18), ("Farmhouse Pizza", "429.00", 5.0, 20)],
        "Burgers": [("Classic Chicken Burger", "199.00", 5.0, 12), ("Veg Burger", "159.00", 5.0, 10)],
        "Snacks": [("French Fries", "129.00", 5.0, 8), ("Chicken Nuggets", "179.00", 5.0, 10)],
        "Beverages": [("Cold Coffee", "99.00", 12.0, 5), ("Fresh Lime Soda", "79.00", 12.0, 3)],
        "Desserts": [("Chocolate Brownie", "149.00", 5.0, 5), ("Gulab Jamun (2 pc)", "89.00", 5.0, 3)],
    }

    for sort_order, (category_name, items) in enumerate(catalog.items()):
        category = Category(restaurant_id=restaurant_id, name=category_name, sort_order=sort_order)
        db.add(category)
        db.flush()  # WHY flush (not commit) here: need category.id for the FK below without ending the transaction

        for name, price, gst, prep_time in items:
            db.add(
                MenuItem(
                    restaurant_id=restaurant_id,
                    category_id=category.id,
                    name=name,
                    price=Decimal(price),
                    gst_percentage=Decimal(str(gst)),
                    preparation_time_minutes=prep_time,
                )
            )
    db.commit()


def seed_orders(db, restaurant_id) -> None:
    """
    WHY a handful of orders across different statuses/platforms: gives the
    dashboard (Today's Overview) and the future Orders screen real numbers to
    display immediately after a fresh install, instead of an all-zero state
    that makes it hard to tell if the aggregation queries even work.
    """
    menu_items = db.query(MenuItem).filter(MenuItem.restaurant_id == restaurant_id).limit(4).all()
    if not menu_items:
        return

    sample_orders = [
        (OrderPlatform.ZOMATO, OrderStatus.COMPLETED, PaymentStatus.PAID),
        (OrderPlatform.SWIGGY, OrderStatus.COMPLETED, PaymentStatus.PAID),
        (OrderPlatform.DIRECT, OrderStatus.PREPARING, PaymentStatus.PENDING),
        (OrderPlatform.MANUAL, OrderStatus.NEW, PaymentStatus.PENDING),
        (OrderPlatform.SWIGGY, OrderStatus.CANCELLED, PaymentStatus.REFUNDED),
    ]

    for platform, order_status, payment_status in sample_orders:
        item = menu_items[hash(platform.value) % len(menu_items)]
        payload = OrderCreate(
            platform=platform,
            items=[
                OrderItemCreate(
                    menu_item_id=item.id, item_name=item.name, quantity=2, unit_price=item.price
                )
            ],
            platform_commission=Decimal("30.00") if platform != OrderPlatform.MANUAL else Decimal("0"),
        )
        totals = calculate_order_totals(payload, {item.id: item.gst_percentage})
        order = Order(
            restaurant_id=restaurant_id,
            order_number=generate_order_number(db, restaurant_id),
            platform=platform,
            status=order_status,
            payment_status=payment_status,
            platform_commission=payload.platform_commission,
            **totals,
        )
        order.items = [
            OrderItem(menu_item_id=item.id, item_name=item.name, quantity=2, unit_price=item.price)
        ]
        db.add(order)
        db.flush()
    db.commit()


if __name__ == "__main__":
    seed()
