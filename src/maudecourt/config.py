"""Static configuration for MAUDE Court: models, thinking levels, GCP
location/project, and device-family search-term presets.

Nothing in this module makes a network or model call — it is pure data plus
one environment-driven default, so it can be imported and asserted against
without credentials or connectivity.
"""

from __future__ import annotations

import os

from google.genai.types import ThinkingLevel

# --- Vertex location -------------------------------------------------------
# Both gemini-3.5-flash-lite and gemini-3.7-flash require location='global'
# on Vertex (measured, not documented default). Never use per-region
# locations for these models.
LOCATION: str = "global"

# --- GCP project -------------------------------------------------------
# MAUDE Court is a second, parallel build sharing the already-provisioned
# `vexcourt-agent` GCP project (APIs enabled, Firestore, GCS bucket, service
# accounts already in place). Override via env var for other environments.
GCP_PROJECT: str = os.environ.get("MAUDECOURT_GCP_PROJECT", "vexcourt-agent")

# --- Models -------------------------------------------------------
# Only GA models at "Gemini 3.5 or newer", no Pro tier available at that
# range. gemini-3.5-flash is priced the same as 3.7/3.6-flash on the output
# side but with no offsetting advantage measured for this workload, so it is
# excluded from active roles below.
MODELS: dict[str, str] = {
    "advocate": "gemini-3.7-flash",
    "adjudicator": "gemini-3.7-flash",
    "tally": "gemini-3.5-flash-lite",
}

# --- Thinking levels -------------------------------------------------------
# Measured live on this account (see INFRA notes):
#   - flash-lite: MINIMAL -> 0 thinking tokens across 8 samples.
#   - 3.7-flash: MINIMAL -> HTTP 400 (unsupported); LOW is its floor,
#     0-749 tokens observed, mean ~486 across 8 samples.
THINKING_LEVELS: dict[str, ThinkingLevel] = {
    "gemini-3.5-flash-lite": ThinkingLevel.MINIMAL,
    "gemini-3.7-flash": ThinkingLevel.LOW,
}

# --- openFDA endpoints -------------------------------------------------------
OPENFDA_EVENT_URL: str = "https://api.fda.gov/device/event.json"
OPENFDA_RECALL_URL: str = "https://api.fda.gov/device/recall.json"
OPENFDA_ENFORCEMENT_URL: str = "https://api.fda.gov/device/enforcement.json"

# --- Device-family presets -------------------------------------------------------
# Search terms fed to the openFDA device/event `search` query for each
# supported device family.
DEVICE_FAMILY_PRESETS: dict[str, list[str]] = {
    "cardiac-leads": [
        "pacemaker lead",
        "ICD lead",
        "implantable cardioverter defibrillator lead",
        "cardiac resynchronization therapy lead",
        "CAPSUREFIX",
    ],
    "surgical-robots": [
        "da vinci",
        "da vinci surgical system",
        "robotic surgical system",
        "intuitive surgical",
    ],
}
