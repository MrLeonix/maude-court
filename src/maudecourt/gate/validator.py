"""Deterministic citation-anchoring gate (stub).

Pure code, no model calls: strips any claim whose cited span is not an
actual substring of the source ``mdr_text`` narrative. This gate can only
remove claims, never add or confirm one — it is the mechanism that keeps
MAUDE Court's output an investigation worklist rather than a verdict.
"""

from __future__ import annotations


def validate_claim(narrative: str, cited_span: str) -> bool:
    """Return True iff ``cited_span`` is an actual substring of ``narrative``.

    Not yet implemented.
    """
    raise NotImplementedError
