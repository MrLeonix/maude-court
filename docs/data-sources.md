# Data sources

MAUDE Court's fixtures are a small, frozen slice of two public **openFDA**
endpoints. All data is US federal government public-domain regulatory data
(MAUDE reports are de-identified by law before publication — no PHI).
Fetched with `python -m maudecourt.tools.fetch_fixtures`
(`src/maudecourt/tools/fetch_fixtures.py`).

## Fetch dates

Both families were fetched **2026-08-29** (UTC timestamp recorded per-run in
`tests/fixtures/openfda/manifest.json`, field `fetched_at`).

## Endpoints

- Events (MAUDE adverse-event reports): `https://api.fda.gov/device/event.json`
- Recalls: `https://api.fda.gov/device/recall.json`

Both are queried **keyless and anonymous** — no `api_key` parameter, no
identifying contact info in the query string (openFDA's documentation
suggests adding contact info for a higher rate limit; that is declined on
purpose here). Every request sends the neutral header
`User-Agent: maude-court-fixtures/0.1` — no email, name, or hostname is ever
transmitted. openFDA allows 240 requests/minute keyless; fetching both
families makes exactly **4 requests total** (one events + one recalls
request per family, single page each), far under any limit and never
hammering the API.

## Licence

openFDA data is US Government work and is in the **public domain** in the
United States (no copyright restriction on reuse). See
https://open.fda.gov/license/ for openFDA's own statement of this.

## Device-family presets and exact queries used

Search terms per family live in `DEVICE_FAMILY_PRESETS` in
`src/maudecourt/config.py`. The exact query strings actually sent (built by
`build_event_search_query` / `build_recall_search_query` in
`fetch_fixtures.py`) are recorded per-run in `manifest.json`; the versions
used for the committed fixtures are reproduced below.

### surgical-robots ("da vinci")

- Search terms: `da vinci`, `da vinci surgical system`, `robotic surgical
  system`, `intuitive surgical`
- Event query (`device.generic_name` OR `device.brand_name` OR'd across all
  terms):

  ```
  ((device.generic_name:"da vinci") OR (device.brand_name:"da vinci")) OR ((device.generic_name:"da vinci surgical system") OR (device.brand_name:"da vinci surgical system")) OR ((device.generic_name:"robotic surgical system") OR (device.brand_name:"robotic surgical system")) OR ((device.generic_name:"intuitive surgical") OR (device.brand_name:"intuitive surgical"))
  ```

- Recall query (`product_description`, same terms — the recall endpoint has
  no generic/brand-name split field):

  ```
  (product_description:"da vinci") OR (product_description:"da vinci surgical system") OR (product_description:"robotic surgical system") OR (product_description:"intuitive surgical")
  ```

- Fetched 25 events (of 100 requested and deduplicated by
  `mdr_report_key`, ranked by combined narrative length — see below) and 8
  recalls.

### cardiac-leads (pacemaker/ICD lead narratives)

- Search terms: `pacemaker lead`, `ICD lead`, `implantable cardioverter
  defibrillator lead`, `cardiac resynchronization therapy lead`,
  `CAPSUREFIX`
- Event query:

  ```
  ((device.generic_name:"pacemaker lead") OR (device.brand_name:"pacemaker lead")) OR ((device.generic_name:"ICD lead") OR (device.brand_name:"ICD lead")) OR ((device.generic_name:"implantable cardioverter defibrillator lead") OR (device.brand_name:"implantable cardioverter defibrillator lead")) OR ((device.generic_name:"cardiac resynchronization therapy lead") OR (device.brand_name:"cardiac resynchronization therapy lead")) OR ((device.generic_name:"CAPSUREFIX") OR (device.brand_name:"CAPSUREFIX"))
  ```

- Recall query: the same terms plus a fixtures-only supplement,
  `"pacing lead"` (see "Recall supplement" below):

  ```
  (product_description:"pacemaker lead") OR (product_description:"ICD lead") OR (product_description:"implantable cardioverter defibrillator lead") OR (product_description:"cardiac resynchronization therapy lead") OR (product_description:"CAPSUREFIX") OR (product_description:"pacing lead")
  ```

- Fetched 25 events and 8 recalls.

### Recall supplement (measured, not a preset change)

The `device/recall` corpus for cardiac-lead terms is much smaller than
`device/event`'s (recalls are far rarer than adverse-event reports):
querying the cardiac-leads event-search terms as-is against
`product_description` returned only 4 of the 8 requested recalls. To bring
the count into the work package's 5-10 target, `fetch_fixtures.py` ORs in
one additional, on-topic term for the recall query only —
`"pacing lead"` (`RECALL_QUERY_SUPPLEMENTS` in `fetch_fixtures.py`). This
term is **not** added to `DEVICE_FAMILY_PRESETS`, so it never affects event
search, model prompts, or anything outside fixture generation.

## Selection method (events)

For each family: fetch one page of up to 100 events matching the query,
deduplicate by `mdr_report_key` (openFDA occasionally returns the same
report more than once across amendment records), then keep the 25 records
with the longest **combined narrative length** — the summed character count
across all of a record's `mdr_text` entries (`combined_narrative_length` /
`select_most_substantial` in `fetch_fixtures.py`). This favors records with
substantial narrative text, per the work package, without needing a second
request.

## `mdr_text` shape (amendment sequence)

Each MAUDE event record carries an `mdr_text` list of zero or more entries.
Observed live shape:

```json
{
  "mdr_text_key": "315933575",
  "text_type_code": "Additional Manufacturer Narrative",
  "patient_sequence_number": "0",
  "text": "..."
}
```

A single report commonly carries **multiple** entries because manufacturers
file follow-up narratives that amend, confirm, or retract an earlier one.
`text_type_code` values observed in the fetched fixtures include
`"Description of Event or Problem"` and `"Additional Manufacturer
Narrative"`. The parsing helpers in `fetch_fixtures.py`
(`narrative_entries`, `narrative_texts`) treat this list as an **ordered
amendment sequence** and never merge, sort, or deduplicate the entries —
only `combined_narrative_length` sums their lengths, purely to rank records
for fixture selection; downstream advocates are expected to see the
original ordered list, not a collapsed string.

## Recall/event join field

`device/event` records expose `device[].generic_name` and
`device[].brand_name`. `device/recall` records have no equivalent
structured device-name field — `product_description` is the free-text field
that carries the same information, which is why recall queries above search
`product_description` with the same terms used for the event query's
generic/brand-name search. `device/recall` records also expose
`product_code`, `recalling_firm`, and `code_info` (lot/model numbers) for
finer-grained joins where a fixture's `product_code` matches an event's
`device[].device_report_product_code`.

## Fixture files

- `tests/fixtures/openfda/surgical-robots-events.json` — 25 records
- `tests/fixtures/openfda/surgical-robots-recalls.json` — 8 records
- `tests/fixtures/openfda/cardiac-leads-events.json` — 25 records
- `tests/fixtures/openfda/cardiac-leads-recalls.json` — 8 records
- `tests/fixtures/openfda/manifest.json` — fetch timestamp, search terms, and
  exact query strings used per family (machine-readable counterpart to this
  document)

All are static JSON snapshots (pretty-printed, sorted keys) checked into the
repo; no test or local dev flow requires live network access.
