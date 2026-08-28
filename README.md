# MAUDE Court

> **This tool produces an investigation worklist, not a safety verdict.**
> Every brief it generates is a set of causal hypotheses for a human reviewer to
> investigate against the full case file — never an automated determination of
> device fault, operator error, or institutional failure. MAUDE Court is
> designed to be human-last-resort by construction: its deterministic gate can
> only *remove* unsupported claims, never add or confirm one.

## What it is

MAUDE Court is an adversarial causal adjudicator over FDA MAUDE (Manufacturer
and User Facility Device Experience) adverse-event narratives. Given a device
family — a cardiac implant lead, the da Vinci surgical system — it:

1. Pulls real event records from the public [openFDA device event
   endpoint](https://api.fda.gov/device/event.json) and cross-references the
   openFDA device recall/enforcement endpoints.
2. Runs three structurally disjoint advocate agents against each event
   narrative (`mdr_text`), each arguing exactly one causal hypothesis:
   - **Device-Fault** — the device itself malfunctioned.
   - **Operator/Technique** — the adverse event traces to how the device was
     used.
   - **Process/Institution** — the adverse event traces to a facility or
     process failure (training, maintenance, protocol).
3. Has an adjudicator agent cross-examine each advocate's citations against
   the source narrative.
4. Runs every surviving claim through a **deterministic gate** that strips any
   claim not anchored to an actual quoted span of the report text — the gate
   is code, not a model call, and it only deletes, never invents or upgrades
   a claim.
5. Emits a causal-attribution brief per event, plus an aggregate pattern
   summary across events, both framed strictly as leads for a human
   investigator.

## Why adversarial

A single model asked "why did this device event happen" tends to anchor on
whichever cause is easiest to narrate. Three advocates forced into
structurally disjoint hypotheses, cross-examined by a fourth agent, and
gated by a deterministic citation check produce a brief that shows its work
and cannot claim more than the source narrative actually supports.

## Data

- **Source**: [openFDA](https://open.fda.gov/) `device/event` (MAUDE) and
  `device/recall` / `device/enforcement` endpoints. Live and verified: e.g.
  737,725 total event records, 310 matching "da vinci" as of 2026-08-28.
- **No PHI**: MAUDE is de-identified regulatory data, published by the FDA
  for public safety-surveillance use.
- Fixture data (a frozen slice of API responses used for offline dev/tests)
  is derived entirely from this public, US-government, de-identified
  dataset — see `DISCLOSURE.md`.

## Status

Scaffold stage — package layout, config, and CI-facing plumbing are in
place; ingest, advocate, adjudicator, gate, and console/job surfaces are
stubs pending implementation. See `DISCLOSURE.md` for build provenance.

## Development

```bash
uv sync              # install pinned deps (see pyproject.toml)
make test            # pytest
make lint            # ruff
make typecheck       # mypy
make fixtures        # refresh local openFDA fixtures
make run-local       # run the console app locally
```

## Project layout

```
src/maudecourt/
  config.py           # model IDs, thinking levels, device-family presets
  ingest/openfda.py    # openFDA device/event + recall client
  court/
    advocates.py       # Device-Fault / Operator / Process advocate agents
    adjudicator.py      # cross-examination agent
    tally.py            # aggregate pattern summary across events
  gate/validator.py     # deterministic citation-anchoring gate
  state/
    firestore.py        # Firestore-backed persistence
    ledger.py           # append-only run ledger
  console/app.py         # interactive console surface
  job/main.py             # batch job entry point
  tools/fetch_fixtures.py # openFDA fixture snapshotting for offline tests
tests/                    # mirrors src/maudecourt/ 1:1
```

## License

MIT — see `LICENSE`.
