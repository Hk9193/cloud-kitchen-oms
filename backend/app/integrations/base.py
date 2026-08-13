"""
PlatformAdapter — the common interface spec section 3 requires so "the main
application should NOT depend directly on one specific platform."

WHY an ABC (Python's abc module) instead of a Protocol or duck-typed
convention: platform adapters are a genuine plugin architecture — each one
gets instantiated and swapped in based on config (see get_adapter() in
registry.py), so failing loudly at class-definition time if an adapter
forgets to implement a required method (via abstractmethod) is more useful
here than a Protocol's structural, opt-in typing, which only complains at
type-check time and only if someone bothers to run one.

WHY every method takes/returns plain dicts instead of the OMS's own Pydantic
schemas: adapters are the boundary between OUR domain model (Order,
OrderStatus, ...) and whatever shape each external platform's real API
actually uses (which we don't control and varies per platform). Keeping the
interface schema-agnostic here means adding a 7th platform later never
requires changing this base class — only that platform's own adapter needs
to know how to translate its shape into ours.
"""

from abc import ABC, abstractmethod
from typing import Any


class PlatformAdapter(ABC):
    """One instance per (platform, restaurant) — see registry.py."""

    platform_name: str

    @abstractmethod
    def receive_order(self, raw_payload: dict[str, Any]) -> dict[str, Any]:
        """Translate a platform-native order payload (webhook body, poll
        response, or — in mock mode — a synthetic payload) into the OMS's
        normalized order-creation shape (matches schemas.order.OrderCreate)."""
        raise NotImplementedError

    @abstractmethod
    def acknowledge_order(self, platform_order_id: str) -> bool:
        """Tell the platform "we've received this" — many platforms require
        an explicit ack within a time window or the order auto-cancels."""
        raise NotImplementedError

    @abstractmethod
    def accept_order(self, platform_order_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def reject_order(self, platform_order_id: str, reason: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def update_order_status(self, platform_order_id: str, status: str) -> bool:
        """Push a status change (e.g. PREPARING, READY) back to the
        platform, so the customer's tracking screen on Zomato/Swiggy/etc.
        stays in sync with what's actually happening in the kitchen."""
        raise NotImplementedError

    @abstractmethod
    def cancel_order(self, platform_order_id: str, reason: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def get_order(self, platform_order_id: str) -> dict[str, Any] | None:
        raise NotImplementedError

    @abstractmethod
    def get_orders(self) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def sync_orders(self) -> list[dict[str, Any]]:
        """Pull-based reconciliation — for platforms without reliable
        webhooks, this is called on a schedule to catch anything a missed
        webhook would otherwise lose."""
        raise NotImplementedError

    @property
    @abstractmethod
    def is_mock(self) -> bool:
        """WHY every adapter must declare this explicitly: the API layer
        (see api/v1/platforms.py) uses it to label simulated orders clearly
        in the response, so nobody mistakes a demo order for a real one once
        real credentials are eventually configured alongside mock mode."""
        raise NotImplementedError
