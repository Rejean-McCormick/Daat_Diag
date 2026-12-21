"""Line-framed progress protocol for the DaAT_Diag graphical application.

Progress is based on completed diagnostic levels, never elapsed time or an
estimated percentage. It does not grant authority or change the run verdict.
"""
from __future__ import annotations

import json
import re

PREFIX = "@@DAAT_DIAG_PROGRESS@@"
ALLOWED = {"start", "phase", "begin", "level", "finish"}
LEVEL_ID = re.compile(r"^[A-Z][0-9]{2}$")


def format_event(event: dict) -> str:
    if not isinstance(event, dict) or event.get("event") not in ALLOWED:
        raise ValueError("unsupported progress event")
    return PREFIX + json.dumps(event, ensure_ascii=False, separators=(",", ":"))


def decode_event(line: str):
    """Return None for ordinary CLI output; reject malformed framed records."""
    if not isinstance(line, str) or not line.startswith(PREFIX):
        return None
    raw = line[len(PREFIX):]
    if len(raw) > 16_384:
        raise ValueError("progress event too large")
    event = json.loads(raw)
    if not isinstance(event, dict) or event.get("event") not in ALLOWED:
        raise ValueError("invalid progress event type")
    if event["event"] in {"begin", "level"}:
        if not isinstance(event.get("id"), str) or not LEVEL_ID.fullmatch(event["id"]):
            raise ValueError("invalid level ID")
    if event["event"] in {"start", "level", "finish"}:
        total = event.get("total")
        done = event.get("completed")
        if type(total) is not int or type(done) is not int or not (0 <= done <= total <= 100):
            raise ValueError("invalid progress counters")
    return event
