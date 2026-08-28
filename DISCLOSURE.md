# Disclosure

## Build provenance

- This repository was created 2026-08-29, inside the submission window for
  the Google All Things Agentic Hackathon (Taskmaster track candidacy).
- All code in this repository was written within that window. There is no
  pre-existing code carried over from other projects (including Leo de
  Sousa's prior hackathon projects `setback` and `vexcourt`) — greenfield
  implementation only. Where conventions are shared with those projects
  (repo layout, tooling choices), the code itself is freshly written.

## Data provenance

- Live data source: [openFDA](https://open.fda.gov/) `device/event` (MAUDE —
  Manufacturer and User Facility Device Experience) and the `device/recall`
  / `device/enforcement` endpoints, operated by the U.S. Food and Drug
  Administration.
- This dataset is public domain U.S. government data, published
  specifically for public device-safety surveillance and research use, and
  is already de-identified — MAUDE narratives contain no patient-identifying
  information (PHI). No re-identification, scraping-behind-a-login, or
  private data of any kind is used anywhere in this project.
- Fixture files under `fixtures/` (frozen slices of openFDA API responses,
  used so tests and offline development don't depend on live network calls)
  are verbatim or lightly-trimmed excerpts of this same public data. They
  are safe to display and safe to commit to a public repository.
- No PII/PHI, credentials, or proprietary third-party data appear anywhere
  in this repository.

## Output framing

MAUDE Court's output is explicitly scoped as an investigation worklist for a
human reviewer — a set of causal hypotheses anchored to quoted narrative
text — and is never presented, described, or intended as an automated
safety verdict, a diagnosis, or a determination of fault. See `README.md`
for the framing statement carried through the product itself.
