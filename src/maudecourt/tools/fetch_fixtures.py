"""openFDA fixture snapshotting for offline tests (stub).

Fetches a small, frozen slice of real openFDA ``device/event`` (and recall)
responses per device-family preset and writes them under ``fixtures/`` so
tests and local dev never require live network calls (per project rule:
fixtures fetches are free, but no live model calls happen in this
workflow).
"""

from __future__ import annotations


async def fetch_fixtures() -> None:
    """Snapshot openFDA responses to ``fixtures/``.

    Not yet implemented.
    """
    raise NotImplementedError


if __name__ == "__main__":
    import asyncio

    asyncio.run(fetch_fixtures())
