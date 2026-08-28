"""Append-only run ledger (stub).

Records each pipeline run (device family, event IDs processed, model/version
metadata) for auditability, independent of the Firestore brief store.
"""

from __future__ import annotations


def append(entry: dict) -> None:
    """Append ``entry`` to the run ledger.

    Not yet implemented.
    """
    raise NotImplementedError
