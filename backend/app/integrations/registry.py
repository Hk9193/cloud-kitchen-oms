"""
Adapter registry — spec section 32: "If credentials/API access are
unavailable: Use mock adapters. The core OMS must remain fully functional
without external platform integrations."

WHY this lookup happens at call-time (a function) rather than building every
adapter once at app startup: settings can differ per-request in tests, and
building six adapter instances (several of which may make no sense to
construct at all without their API key) on every app boot is unnecessary
work for a system that, per spec section 21, must "work even when optional
integrations are disabled" — most of the time, in most deployments, that's
every platform.
"""

from app.core.config import settings
from app.integrations.base import PlatformAdapter
from app.integrations.mock_adapter import MockPlatformAdapter
from app.models.order import OrderPlatform

# WHY keyed by (api_key_attr) instead of hardcoding "if platform == ZOMATO":
# adding a 7th platform later means adding one line here, not touching
# branching logic — this table IS the extension point spec section 3 asks
# for ("This will allow additional platforms to be added later without
# changing the core order-management system").
_CREDENTIAL_SETTINGS = {
    OrderPlatform.ZOMATO: "ZOMATO_API_KEY",
    OrderPlatform.SWIGGY: "SWIGGY_API_KEY",
    OrderPlatform.MAGICPIN: "MAGICPIN_API_KEY",
    OrderPlatform.TWING: "TWING_API_KEY",
    OrderPlatform.ONDC: "ONDC_API_KEY",
}


def get_adapter(platform: OrderPlatform) -> PlatformAdapter:
    """
    Returns the adapter to use for a given platform.

    WHY DIRECT and MANUAL always fall through to mock/no-op regardless of
    any credential: neither is a third-party integration at all — DIRECT
    orders originate from the restaurant's own website (no external platform
    to call back to) and MANUAL orders are typed in by staff. Both still get
    a PlatformAdapter instance so order-handling code doesn't need a special
    "if no adapter" branch, but real adapter classes for them will never
    exist because there is no external API to integrate with.
    """
    credential_attr = _CREDENTIAL_SETTINGS.get(platform)
    has_real_credentials = bool(credential_attr and getattr(settings, credential_attr, None))

    if has_real_credentials:
        # WHY this raises NotImplementedError today rather than importing a
        # real adapter class: no real ZomatoAdapter/SwiggyAdapter/etc. exists
        # yet — those get built once real API access/docs are actually
        # obtained from each platform (spec section 32's stated
        # precondition). The registry's job is already done here: it
        # correctly DETECTED that real credentials are configured. Wiring in
        # the real implementation is a drop-in addition to this branch,
        # never a change to this function's callers.
        raise NotImplementedError(
            f"{platform.value} credentials are configured, but a real adapter implementation "
            f"has not been added yet. Remove the {credential_attr} env var to fall back to mock mode."
        )

    return MockPlatformAdapter(platform_name=platform.value)
