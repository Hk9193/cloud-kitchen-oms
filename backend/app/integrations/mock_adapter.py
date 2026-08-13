"""
MockPlatformAdapter — spec section 31 ("Mock Order System") and section 32
("If credentials/API access are unavailable: Use mock adapters").

WHY one generic MockPlatformAdapter class parameterized by platform name,
instead of a separate MockZomatoAdapter/MockSwiggyAdapter/etc. class per
platform: every platform's MOCK behavior is identical — generate a plausible
random order — only the label differs. A real ZomatoAdapter and a real
SwiggyAdapter will genuinely differ (different webhook payload shapes,
different auth schemes), which is exactly why the real ones (Phase 6+,
post-credential-acquisition) will be separate classes implementing
PlatformAdapter directly. Until then, this one class safely stands in for
all six platforms without duplicating six nearly-identical mock classes.
"""

import random
import uuid
from typing import Any

from app.integrations.base import PlatformAdapter

_SAMPLE_CUSTOMERS = ["Rahul Sharma", "Priya Patel", "Amit Kumar", "Sneha Reddy", "Vikram Singh", "Anjali Gupta"]
_SAMPLE_NOTES = [None, None, None, "Extra spicy please", "No onions", "Ring the bell twice", "Leave at the door"]


class MockPlatformAdapter(PlatformAdapter):
    def __init__(self, platform_name: str):
        self.platform_name = platform_name

    @property
    def is_mock(self) -> bool:
        return True

    def receive_order(self, raw_payload: dict[str, Any]) -> dict[str, Any]:
        # WHY this ignores raw_payload and generates its own data: the
        # "Simulate Order" button (spec section 31) calls this with no real
        # payload — receive_order's job in mock mode IS the generator. A
        # real adapter's receive_order, by contrast, would parse an actual
        # webhook body here instead of fabricating one.
        return self._generate_sample_order(raw_payload.get("menu_items", []))

    def _generate_sample_order(self, available_menu_items: list[dict]) -> dict[str, Any]:
        if not available_menu_items:
            raise ValueError("No menu items available to simulate an order from")

        num_items = random.randint(1, 3)
        chosen = random.sample(available_menu_items, k=min(num_items, len(available_menu_items)))

        items = [
            {
                "menu_item_id": item["id"],
                "item_name": item["name"],
                "quantity": random.randint(1, 3),
                "unit_price": float(item["price"]),
                "special_instructions": random.choice(_SAMPLE_NOTES),
            }
            for item in chosen
        ]

        return {
            "platform": self.platform_name,
            "platform_order_id": f"MOCK-{self.platform_name}-{uuid.uuid4().hex[:8].upper()}",
            "customer_name": random.choice(_SAMPLE_CUSTOMERS),
            "customer_phone": f"9{random.randint(100000000, 999999999)}",
            "special_instructions": random.choice(_SAMPLE_NOTES),
            "items": items,
            # WHY a random commission range per platform-ish (18-25%): real
            # commission rates vary by platform and contract; a plausible
            # random range in mock mode is enough to exercise the
            # profit/expense reporting without pretending to know any real
            # platform's actual current rate.
            "platform_commission_percent": round(random.uniform(18, 25), 1),
        }

    # WHY every remaining method just returns a canned success value: in
    # mock mode there's no real external system to call — these exist purely
    # so the OMS's order-management code (accept/reject/status-update flows)
    # can call adapter.accept_order(...) etc. unconditionally, the same way
    # it will for a real adapter, without special-casing "is this mock?"
    # logic outside the adapter itself.
    def acknowledge_order(self, platform_order_id: str) -> bool:
        return True

    def accept_order(self, platform_order_id: str) -> bool:
        return True

    def reject_order(self, platform_order_id: str, reason: str) -> bool:
        return True

    def update_order_status(self, platform_order_id: str, status: str) -> bool:
        return True

    def cancel_order(self, platform_order_id: str, reason: str) -> bool:
        return True

    def get_order(self, platform_order_id: str) -> dict[str, Any] | None:
        return None

    def get_orders(self) -> list[dict[str, Any]]:
        return []

    def sync_orders(self) -> list[dict[str, Any]]:
        return []
