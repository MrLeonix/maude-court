"""Adjudicator agent (stub).

Cross-examines each advocate's citations against the source narrative and
produces a ranked/annotated set of claims for the deterministic gate
(``maudecourt.gate.validator``) to filter.
"""

from __future__ import annotations


async def adjudicate(narrative: str, advocate_arguments: list[dict]) -> dict:
    """Cross-examine ``advocate_arguments`` against ``narrative``.

    Not yet implemented.
    """
    raise NotImplementedError
