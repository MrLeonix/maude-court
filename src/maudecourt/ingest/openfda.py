"""openFDA MAUDE device/event client (stub).

Will provide a thin async httpx-based client over the openFDA
``device/event``, ``device/recall``, and ``device/enforcement`` endpoints,
paginating search results for a device-family preset from
``maudecourt.config.DEVICE_FAMILY_PRESETS``.
"""

from __future__ import annotations


async def fetch_events(search_terms: list[str], limit: int = 100) -> list[dict]:
    """Fetch MAUDE device-event records matching any of ``search_terms``.

    Not yet implemented.
    """
    raise NotImplementedError
