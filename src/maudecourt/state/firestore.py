"""Firestore-backed persistence (stub).

Wraps ``google.cloud.firestore`` for storing per-event briefs and run
metadata against the ``(default)`` FIRESTORE_NATIVE database in the
configured GCP project (see ``maudecourt.config.GCP_PROJECT``).
"""

from __future__ import annotations


class FirestoreStore:
    """Not yet implemented."""

    def __init__(self, project: str) -> None:
        raise NotImplementedError
