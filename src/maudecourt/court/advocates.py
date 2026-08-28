"""Advocate agents (stub).

Three structurally disjoint advocates argue exactly one causal hypothesis
each over a single MAUDE event narrative (``mdr_text``), grounded only in
quoted spans of that text:

- Device-Fault: the device itself malfunctioned.
- Operator/Technique: the adverse event traces to how the device was used.
- Process/Institution: the adverse event traces to a facility or process
  failure (training, maintenance, protocol).
"""

from __future__ import annotations

from enum import StrEnum


class AdvocateRole(StrEnum):
    DEVICE_FAULT = "device-fault"
    OPERATOR_TECHNIQUE = "operator-technique"
    PROCESS_INSTITUTION = "process-institution"


async def argue(role: AdvocateRole, narrative: str) -> dict:
    """Produce one advocate's causal-hypothesis argument for ``narrative``.

    Not yet implemented.
    """
    raise NotImplementedError
