"""openFDA fixture snapshotting for offline tests.

Fetches a small, frozen slice of real openFDA ``device/event`` (MAUDE) and
``device/recall`` responses per device-family preset (see
``maudecourt.config.DEVICE_FAMILY_PRESETS``) and writes them under
``tests/fixtures/openfda/`` so tests and local dev never require live network
access (per project rule: fixtures fetches are free, but no live model calls
happen in this workflow).

Politeness: this makes exactly one paged request per family per endpoint
(4 requests total for the two current presets) — openFDA allows 240 req/min
keyless, so this is far under any limit and never hammers the API.

MAUDE ``mdr_text`` shape (observed live, documented again in
``docs/data-sources.md``): each event record carries a ``mdr_text`` list of
zero or more entries, each shaped like::

    {
        "mdr_text_key": "315933575",
        "text_type_code": "Additional Manufacturer Narrative",
        "patient_sequence_number": "0",
        "text": "...",
    }

A single report commonly carries *multiple* entries because manufacturers
file follow-up narratives that amend, confirm, or retract an earlier one
(``text_type_code`` values seen: "Description of Event or Problem",
"Additional Manufacturer Narrative"). This module treats that list as an
ordered amendment sequence and never merges or reorders it — narrative
selection only sums text length to judge "substantial", it does not collapse
the entries into one string for storage.
"""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from maudecourt.config import (
    DEVICE_FAMILY_PRESETS,
    OPENFDA_EVENT_URL,
    OPENFDA_RECALL_URL,
)

# Repo root is four parents up from this file: src/maudecourt/tools/<file>.
REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURES_DIR = REPO_ROOT / "tests" / "fixtures" / "openfda"

EVENTS_PER_FAMILY = 25
RECALLS_PER_FAMILY = 8
# Single page, well within openFDA's per-request cap and its 240 req/min
# keyless rate limit — see module docstring "Politeness".
EVENT_FETCH_LIMIT = 100
REQUEST_TIMEOUT_SECONDS = 30.0

# Neutral, non-identifying User-Agent. openFDA invites identifying contact
# info for a higher rate limit; that invitation is declined on purpose —
# this stays keyless and anonymous. No email, name, or hostname is ever sent
# in any outbound header.
FIXTURES_USER_AGENT = "maude-court-fixtures/0.1"

# The device/recall endpoint's corpus for cardiac-lead terms is much smaller
# than device/event's (recalls are rarer than adverse-event reports), so the
# preset's event-search terms alone under-fill the 5-10 recall target for
# that family (measured: 4 of 8 requested). "pacing lead" is a fixtures-only,
# recall-search supplement (not added to DEVICE_FAMILY_PRESETS, which drives
# event search) that is on-topic for the same device family and brings the
# recall count into range — see docs/data-sources.md for the measurement.
RECALL_QUERY_SUPPLEMENTS: dict[str, list[str]] = {
    "cardiac-leads": ["pacing lead"],
}


# --- pure parsing/selection helpers (offline, unit-tested) -----------------


def narrative_entries(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Return a record's well-formed ``mdr_text`` entries, in API order.

    Returns ``[]`` when the key is absent or not a list, and silently drops
    any entry that is not a dict with a string ``text`` field — defensive
    against a future openFDA schema change, never seen in practice.
    """
    entries = record.get("mdr_text")
    if not isinstance(entries, list):
        return []
    return [e for e in entries if isinstance(e, dict) and isinstance(e.get("text"), str)]


def narrative_texts(record: dict[str, Any]) -> list[str]:
    """Return just the ``text`` strings from ``narrative_entries``, in order.

    Order matters: it is the amendment/follow-up sequence as MAUDE recorded
    it, not sorted or deduplicated.
    """
    return [e["text"] for e in narrative_entries(record)]


def combined_narrative_length(record: dict[str, Any]) -> int:
    """Total character length across all of a record's narrative entries.

    Used only to rank records by "substantial narrative" for fixture
    selection — never to merge the entries themselves.
    """
    return sum(len(t) for t in narrative_texts(record))


def dedupe_by_report_key(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop duplicate records by ``mdr_report_key``, keeping first occurrence.

    Records with no ``mdr_report_key`` are dropped (openFDA always sets it on
    device/event results; its absence would indicate a malformed record).
    """
    seen: set[Any] = set()
    out: list[dict[str, Any]] = []
    for record in records:
        key = record.get("mdr_report_key")
        if key is None or key in seen:
            continue
        seen.add(key)
        out.append(record)
    return out


def select_most_substantial(records: list[dict[str, Any]], n: int) -> list[dict[str, Any]]:
    """Return up to ``n`` records with the longest combined narrative text.

    Sorted descending by ``combined_narrative_length``; ties keep their
    relative input order (Python's sort is stable).
    """
    ranked = sorted(records, key=combined_narrative_length, reverse=True)
    return ranked[:n]


def build_event_search_query(terms: list[str]) -> str:
    """Build an openFDA ``device/event`` search query OR-ing ``terms`` across
    both ``device.generic_name`` and ``device.brand_name`` (device-family
    presets mix generic terms like "pacemaker lead" with brand terms like
    "CAPSUREFIX", so both fields are always checked for every term).
    """
    if not terms:
        raise ValueError("terms must be non-empty")
    clauses = [f'((device.generic_name:"{t}") OR (device.brand_name:"{t}"))' for t in terms]
    return " OR ".join(clauses)


def build_recall_search_query(terms: list[str]) -> str:
    """Build an openFDA ``device/recall`` search query OR-ing ``terms`` across
    ``product_description`` (the recall endpoint has no generic/brand name
    split field — ``product_description`` is the free-text field that
    carries both)."""
    if not terms:
        raise ValueError("terms must be non-empty")
    clauses = [f'(product_description:"{t}")' for t in terms]
    return " OR ".join(clauses)


# --- network fetch (thin; not unit-tested — exercised by running the script) --


async def _fetch_json(
    client: httpx.AsyncClient, url: str, search: str, limit: int
) -> dict[str, Any]:
    response = await client.get(url, params={"search": search, "limit": limit})
    response.raise_for_status()
    result: dict[str, Any] = response.json()
    return result


async def fetch_family_fixtures(
    client: httpx.AsyncClient,
    family: str,
    terms: list[str],
    n_events: int = EVENTS_PER_FAMILY,
    n_recalls: int = RECALLS_PER_FAMILY,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str, str]:
    """Fetch one family's event and recall records with a single paged
    request each, then select the most substantial events locally.

    Returns ``(selected_events, recalls, event_query, recall_query)`` so
    callers can record the exact queries used alongside the data. The recall
    query additionally ORs in any ``RECALL_QUERY_SUPPLEMENTS`` for ``family``
    (see its docstring) — the event query always uses ``terms`` as-is.
    """
    event_query = build_event_search_query(terms)
    recall_terms = terms + RECALL_QUERY_SUPPLEMENTS.get(family, [])
    recall_query = build_recall_search_query(recall_terms)

    event_payload = await _fetch_json(client, OPENFDA_EVENT_URL, event_query, EVENT_FETCH_LIMIT)
    recall_payload = await _fetch_json(client, OPENFDA_RECALL_URL, recall_query, n_recalls)

    raw_events = event_payload.get("results", [])
    deduped = dedupe_by_report_key(raw_events)
    selected_events = select_most_substantial(deduped, n_events)
    recalls = recall_payload.get("results", [])

    return selected_events, recalls, event_query, recall_query


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


async def fetch_fixtures() -> None:
    """Snapshot openFDA event + recall responses to ``tests/fixtures/openfda/``
    for every preset in ``DEVICE_FAMILY_PRESETS``, plus a manifest recording
    the exact queries and fetch timestamp used.
    """
    fetched_at = datetime.now(UTC).isoformat()
    manifest: dict[str, Any] = {"fetched_at": fetched_at, "families": {}}

    async with httpx.AsyncClient(
        timeout=REQUEST_TIMEOUT_SECONDS,
        headers={"User-Agent": FIXTURES_USER_AGENT},
    ) as client:
        for family, terms in DEVICE_FAMILY_PRESETS.items():
            events, recalls, event_query, recall_query = await fetch_family_fixtures(
                client, family, terms
            )

            _write_json(FIXTURES_DIR / f"{family}-events.json", events)
            _write_json(FIXTURES_DIR / f"{family}-recalls.json", recalls)

            manifest["families"][family] = {
                "search_terms": terms,
                "event_query": event_query,
                "event_count": len(events),
                "recall_query": recall_query,
                "recall_count": len(recalls),
            }

    _write_json(FIXTURES_DIR / "manifest.json", manifest)


if __name__ == "__main__":
    asyncio.run(fetch_fixtures())
