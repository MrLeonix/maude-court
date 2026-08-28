"""Tests for maudecourt.config."""

from __future__ import annotations

import importlib

import pytest
from google.genai.types import ThinkingLevel

from maudecourt import config


def test_location_is_global() -> None:
    """Vertex requires location='global' for flash-lite and 3.7-flash."""
    assert config.LOCATION == "global"


def test_default_gcp_project_is_vexcourt_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    """MAUDE Court shares the fully-provisioned vexcourt-agent GCP project for dev."""
    monkeypatch.delenv("MAUDECOURT_GCP_PROJECT", raising=False)
    importlib.reload(config)
    assert config.GCP_PROJECT == "vexcourt-agent"


def test_gcp_project_is_env_overridable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAUDECOURT_GCP_PROJECT", "some-other-project")
    importlib.reload(config)
    assert config.GCP_PROJECT == "some-other-project"
    monkeypatch.delenv("MAUDECOURT_GCP_PROJECT", raising=False)
    importlib.reload(config)


def test_model_ids_are_ga_eligible() -> None:
    """Only GA 'Gemini 3.5 or newer' models, no Pro tier, ever gemini-3.5-flash used."""
    eligible = {
        "gemini-3.7-flash",
        "gemini-3.6-flash",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
    }
    for model_id in config.MODELS.values():
        assert model_id in eligible


def test_advocate_and_adjudicator_models_avoid_costly_3_5_flash() -> None:
    """gemini-3.5-flash is priced worse than 3.7/3.6-flash for equivalent tier - never use."""
    assert config.MODELS["advocate"] != "gemini-3.5-flash"
    assert config.MODELS["adjudicator"] != "gemini-3.5-flash"


def test_thinking_levels_are_valid_enum_members() -> None:
    for level in config.THINKING_LEVELS.values():
        assert isinstance(level, ThinkingLevel)


def test_flash_lite_thinking_level_is_minimal() -> None:
    """Measured: flash-lite MINIMAL = 0 thinking tokens across 8 samples."""
    assert config.THINKING_LEVELS["gemini-3.5-flash-lite"] == ThinkingLevel.MINIMAL


def test_flash_37_thinking_level_is_low_not_minimal() -> None:
    """Measured: 3.7-flash MINIMAL -> HTTP 400; LOW is its floor."""
    assert config.THINKING_LEVELS["gemini-3.7-flash"] == ThinkingLevel.LOW


def test_device_family_presets_contain_cardiac_leads() -> None:
    assert "cardiac-leads" in config.DEVICE_FAMILY_PRESETS
    terms = config.DEVICE_FAMILY_PRESETS["cardiac-leads"]
    assert isinstance(terms, list)
    assert any("lead" in t.lower() for t in terms)
    assert any("pacemaker" in t.lower() or "icd" in t.lower() for t in terms)


def test_device_family_presets_contain_surgical_robots() -> None:
    assert "surgical-robots" in config.DEVICE_FAMILY_PRESETS
    terms = config.DEVICE_FAMILY_PRESETS["surgical-robots"]
    assert isinstance(terms, list)
    assert any("da vinci" in t.lower() for t in terms)


def test_device_family_presets_are_nonempty_lists_of_str() -> None:
    for terms in config.DEVICE_FAMILY_PRESETS.values():
        assert terms
        assert all(isinstance(t, str) and t for t in terms)


def test_openfda_base_url_is_the_device_event_endpoint() -> None:
    assert config.OPENFDA_EVENT_URL == "https://api.fda.gov/device/event.json"
