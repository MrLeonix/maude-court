"""Tests for the offline parsing/selection helpers in ``fetch_fixtures``.

These exercise only pure functions that operate on already-fetched JSON
shapes; no network calls happen here (per project rule: no live model calls
in this workflow, and these tests must run entirely offline).
"""

from __future__ import annotations

from maudecourt.tools import fetch_fixtures as ff

# --- narrative_entries / narrative_texts -----------------------------------


def test_narrative_entries_returns_list_for_normal_record() -> None:
    record = {
        "mdr_text": [
            {
                "mdr_text_key": "1",
                "text_type_code": "Description of Event or Problem",
                "patient_sequence_number": "0",
                "text": "THE DEVICE FAILED.",
            },
            {
                "mdr_text_key": "2",
                "text_type_code": "Additional Manufacturer Narrative",
                "patient_sequence_number": "0",
                "text": "FOLLOW-UP CONFIRMS FAILURE.",
            },
        ]
    }
    entries = ff.narrative_entries(record)
    assert len(entries) == 2
    assert entries[0]["text_type_code"] == "Description of Event or Problem"
    assert entries[1]["text"] == "FOLLOW-UP CONFIRMS FAILURE."


def test_narrative_entries_missing_key_returns_empty_list() -> None:
    assert ff.narrative_entries({}) == []


def test_narrative_entries_non_list_value_returns_empty_list() -> None:
    """Defensive: openFDA has never sent a non-list mdr_text, but a stray
    malformed record (e.g. from a future schema change) should not crash
    fixture selection."""
    assert ff.narrative_entries({"mdr_text": "not a list"}) == []


def test_narrative_entries_drops_malformed_entries() -> None:
    record = {
        "mdr_text": [
            {"text": "GOOD ENTRY"},
            {"text_type_code": "no text key"},
            "not even a dict",
            {"text": 12345},  # text must be a string
        ]
    }
    entries = ff.narrative_entries(record)
    assert entries == [{"text": "GOOD ENTRY"}]


def test_narrative_texts_extracts_just_the_text_strings() -> None:
    record = {"mdr_text": [{"text": "A"}, {"text": "B"}]}
    assert ff.narrative_texts(record) == ["A", "B"]


def test_narrative_texts_preserves_amendment_order() -> None:
    """MAUDE amendment sequences (initial + follow-ups) must not be reordered
    or merged: downstream advocates need to see them in submission order."""
    record = {
        "mdr_text": [
            {"text": "INITIAL SUBMISSION TEXT"},
            {"text": "FIRST FOLLOWUP AMENDS INITIAL"},
            {"text": "SECOND FOLLOWUP RETRACTS FIRST"},
        ]
    }
    assert ff.narrative_texts(record) == [
        "INITIAL SUBMISSION TEXT",
        "FIRST FOLLOWUP AMENDS INITIAL",
        "SECOND FOLLOWUP RETRACTS FIRST",
    ]


# --- combined_narrative_length ----------------------------------------------


def test_combined_narrative_length_sums_all_entries() -> None:
    record = {"mdr_text": [{"text": "AAAA"}, {"text": "BBB"}]}
    assert ff.combined_narrative_length(record) == 7


def test_combined_narrative_length_zero_for_no_narrative() -> None:
    assert ff.combined_narrative_length({}) == 0


# --- dedupe_by_report_key ----------------------------------------------------


def test_dedupe_by_report_key_removes_duplicates_keeping_first() -> None:
    records = [
        {"mdr_report_key": "1", "tag": "first"},
        {"mdr_report_key": "2", "tag": "second"},
        {"mdr_report_key": "1", "tag": "duplicate-of-first"},
    ]
    deduped = ff.dedupe_by_report_key(records)
    assert [r["tag"] for r in deduped] == ["first", "second"]


def test_dedupe_by_report_key_skips_records_missing_the_key() -> None:
    records = [{"mdr_report_key": "1"}, {"no_key": "oops"}, {"mdr_report_key": "2"}]
    deduped = ff.dedupe_by_report_key(records)
    assert [r.get("mdr_report_key") for r in deduped] == ["1", "2"]


# --- select_most_substantial --------------------------------------------------


def test_select_most_substantial_orders_by_narrative_length_desc() -> None:
    records = [
        {"mdr_report_key": "short", "mdr_text": [{"text": "AB"}]},
        {"mdr_report_key": "long", "mdr_text": [{"text": "A" * 50}]},
        {"mdr_report_key": "medium", "mdr_text": [{"text": "A" * 10}]},
    ]
    selected = ff.select_most_substantial(records, n=3)
    assert [r["mdr_report_key"] for r in selected] == ["long", "medium", "short"]


def test_select_most_substantial_truncates_to_n() -> None:
    records = [{"mdr_report_key": str(i), "mdr_text": [{"text": "A" * i}]} for i in range(10)]
    selected = ff.select_most_substantial(records, n=3)
    assert len(selected) == 3
    assert selected[0]["mdr_report_key"] == "9"


def test_select_most_substantial_handles_fewer_records_than_n() -> None:
    records = [{"mdr_report_key": "only", "mdr_text": [{"text": "X"}]}]
    selected = ff.select_most_substantial(records, n=25)
    assert len(selected) == 1


# --- build_event_search_query -----------------------------------------------


def test_build_event_search_query_ors_across_generic_and_brand_name() -> None:
    query = ff.build_event_search_query(["da vinci"])
    assert query == '((device.generic_name:"da vinci") OR (device.brand_name:"da vinci"))'


def test_build_event_search_query_ors_multiple_terms() -> None:
    query = ff.build_event_search_query(["a", "b"])
    assert " OR " in query
    assert query.count("device.generic_name") == 2
    assert query.count("device.brand_name") == 2


def test_build_event_search_query_rejects_empty_terms() -> None:
    import pytest

    with pytest.raises(ValueError):
        ff.build_event_search_query([])


# --- build_recall_search_query -----------------------------------------------


def test_build_recall_search_query_uses_product_description_field() -> None:
    query = ff.build_recall_search_query(["da vinci"])
    assert query == '(product_description:"da vinci")'


def test_build_recall_search_query_ors_multiple_terms() -> None:
    query = ff.build_recall_search_query(["a", "b"])
    assert query == '(product_description:"a") OR (product_description:"b")'


def test_build_recall_search_query_rejects_empty_terms() -> None:
    import pytest

    with pytest.raises(ValueError):
        ff.build_recall_search_query([])


# --- RECALL_QUERY_SUPPLEMENTS ------------------------------------------------


def test_recall_query_supplements_only_widen_recall_search_not_event_presets() -> None:
    """The supplement dict is fixtures-local scaffolding for the sparser
    recall corpus; it must never leak into the event-search terms."""
    for family, extra_terms in ff.RECALL_QUERY_SUPPLEMENTS.items():
        assert family in ff.DEVICE_FAMILY_PRESETS
        for term in extra_terms:
            assert term not in ff.DEVICE_FAMILY_PRESETS[family]
