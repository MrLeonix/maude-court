"""Batch job entry point (stub).

Cloud Run job entry point that runs the full ingest -> advocate ->
adjudicate -> gate -> tally pipeline for a device family and persists
results via ``maudecourt.state``.
"""

from __future__ import annotations


async def main() -> None:
    """Run the batch pipeline.

    Not yet implemented.
    """
    raise NotImplementedError


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
