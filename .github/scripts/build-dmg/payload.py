"""Validate a build-dmg dispatch payload against the shared schema rules."""

from __future__ import annotations

import json
import re
from pathlib import Path

COMMIT_SHA = re.compile(r"^[0-9a-f]{40}$")
SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?$")
MODES = frozenset({"adhoc", "developer-id"})
# What the GitHub-hosted job can run: 0 no DMG verification, 1 the verification, 2 it plus the app launches. 3 and 4 are source
# checks run where the release starts.
EFFORTS = (0, 1, 2)
DEFAULT_EFFORT = 2
EVENT = "build-dmg"
SCHEMA = Path(__file__).resolve().parents[2] / "schemas" / "build-dmg-dispatch.schema.json"


class PayloadError(ValueError):
    pass


def parse_payload(raw) -> dict:
    data = json.loads(raw) if isinstance(raw, (str, bytes)) else raw
    if not isinstance(data, dict):
        raise PayloadError("payload must be an object")
    if set(data) != {"event_type", "client_payload"}:
        raise PayloadError("payload fields must be exactly event_type and client_payload")
    if data.get("event_type") != EVENT:
        raise PayloadError("event_type must be build-dmg")
    payload = data.get("client_payload")
    if not isinstance(payload, dict):
        raise PayloadError("client_payload must be an object")
    if not {"ref", "version", "mode"} <= set(payload) <= {"ref", "version", "mode", "effort"}:
        raise PayloadError("client_payload fields must be ref, version and mode, and optionally effort")
    if not COMMIT_SHA.fullmatch(str(payload.get("ref", ""))):
        raise PayloadError("ref must be a full 40-character commit SHA")
    if not SEMVER.fullmatch(str(payload.get("version", ""))):
        raise PayloadError("version must be X.Y.Z (optionally -suffix), with no leading v")
    if payload.get("mode") not in MODES:
        raise PayloadError("mode must be adhoc or developer-id")
    if "effort" in payload and (type(payload["effort"]) is not int or payload["effort"] not in EFFORTS):
        raise PayloadError("effort must be 0, 1 or 2")
    return {"event_type": EVENT, "client_payload": dict(payload)}


def parse_inputs(ref: str, version: str, mode: str, effort: str = "", skip_all_checks: bool = False) -> dict:
    """The validated payload, with `effort` resolved: the effort given (a digit string), else 1 when
    skip_all_checks is set (the older workflow_call flag), else 2. skip_all_checks never raises a lower
    effort back up: it caps the level at 1."""
    text = str(effort).strip()
    if text and not (text.isascii() and text.isdigit() and int(text) in EFFORTS):
        raise PayloadError("effort must be 0, 1 or 2")
    level = int(text) if text else DEFAULT_EFFORT
    if skip_all_checks:
        level = min(level, 1)
    return parse_payload({"event_type": EVENT, "client_payload": {"ref": ref, "version": version, "mode": mode, "effort": level}})
