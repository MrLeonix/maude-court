# MAUDE Court — status

Last integration checkpoint: 2026-08-29, commit `f4ad1c3`.

> **Build priority note:** this project builds ONLY WHEN SETBACK WAVES ARE
> GREEN. Setback is the primary hackathon submission and has priority for
> agent/compute time; MAUDE Court is Leo's parallel passion build and
> possible second submission. Do not dispatch further MAUDE Court waves
> while a Setback wave is in flight or red.

## What exists (implemented, tested, green)

- `src/maudecourt/config.py` — `DEVICE_FAMILY_PRESETS` (cardiac-leads,
  surgical-robots search terms), openFDA endpoint URL constants.
- `src/maudecourt/tools/fetch_fixtures.py` — full openFDA fixture fetcher:
  builds event/recall search queries, fetches one page per family/endpoint
  (4 requests total, keyless, neutral User-Agent
  `maude-court-fixtures/0.1`), dedupes by `mdr_report_key`, ranks events by
  combined narrative length, writes frozen JSON snapshots + a manifest
  recording the exact queries and fetch timestamp.
- `tests/tools/test_fetch_fixtures.py` — unit tests for all pure
  parsing/selection helpers (`narrative_entries`, `narrative_texts`,
  `combined_narrative_length`, `dedupe_by_report_key`,
  `select_most_substantial`, query builders). Network fetch itself is thin
  and intentionally not unit-tested.
- `tests/fixtures/openfda/` — committed, frozen snapshots: 25 events + 8
  recalls each for `cardiac-leads` and `surgical-robots`, plus
  `manifest.json`. Real, public, de-identified openFDA data (no PHI, no live
  calls needed for any future test/dev work).
- `docs/data-sources.md` — full provenance: endpoints, exact queries per
  family, licence (US public domain), selection method, `mdr_text`
  amendment-sequence shape, and the recall/event join field notes
  (`product_description` vs `device[].generic_name`/`brand_name`).
- `docs/DISCLOSURE.md`, `README.md`, `LICENSE`, `Makefile`, `pyproject.toml`
  — scaffold-level project files (pins: `google-adk==2.8.0`,
  `google-genai==2.20.0`, Python 3.12 via `uv`).

## What remains (stubs only — `raise NotImplementedError`)

- `src/maudecourt/ingest/openfda.py` — live openFDA MAUDE `device/event`
  client (the fixtures fetcher is a one-shot script; this is the
  runtime-facing ingest module the court will call).
- `src/maudecourt/court/advocates.py` — the three structurally disjoint
  advocate agents (Device-Fault, Operator/Technique, Process/Institution),
  each arguing one causal hypothesis grounded only in quoted `mdr_text`
  spans.
- `src/maudecourt/court/adjudicator.py` — cross-examines advocate citations.
- `src/maudecourt/gate/validator.py` — deterministic gate stripping any
  claim not anchored to actual quoted report text.
- `src/maudecourt/court/tally.py` — aggregate pattern tally across events
  for the worklist-level output.
- `src/maudecourt/state/firestore.py`, `src/maudecourt/state/ledger.py` —
  persistence and append-only run ledger.
- `src/maudecourt/job/main.py` — batch job entry point wiring
  ingest → court → gate → tally → state.
- `src/maudecourt/console/app.py` — interactive console surface for
  reviewing a causal-attribution brief (explicitly an investigation
  worklist, never an automated safety verdict).
- Deploy (Cloud Run job + console service) — not started. GCP project
  `vexcourt-agent` is provisioned (APIs, Firestore, bucket, service
  accounts) but no secrets are bound and nothing has been deployed yet.

## Verification run at this checkpoint

- `uv run pytest -q` → **32 passed**, 0 failed, 0 skipped.
- `uv run ruff check .` → **All checks passed!**
- `uv run mypy src` → **Success: no issues found in 19 source files.**
- Collision check: only one lane's changes were pending (fixture fetcher +
  its tests + fixtures + docs); no overlapping edits to resolve.
- Security scan of the staged diff: no email localpart, no hostnames
  (kratos/mimir), no credential patterns found. The only `token`/`api_key`
  hits are prose noting openFDA was queried *without* an API key, and
  FDA-supplied `distribution_pattern` country lists in recall fixture data
  (public regulatory text, not PII). Outbound HTTP in `fetch_fixtures.py`
  uses a neutral `User-Agent: maude-court-fixtures/0.1` — no personal
  identifiers.
- Committed as `f4ad1c3` (`feat(tools): implement openFDA fixture fetcher
  and snapshots`) and pushed to `origin/main`
  (`git@github.com:MrLeonix/maude-court.git`).
