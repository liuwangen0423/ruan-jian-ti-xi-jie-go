from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return utc_now().isoformat().replace("+00:00", "Z")


def make_event(
    event_type: str,
    source: str,
    payload: dict[str, Any],
    *,
    version: str = "1.0",
    trace_id: str | None = None,
    sequence: int | None = None,
    occurred_at: str | None = None,
) -> dict[str, Any]:
    return {
        "eventId": str(uuid4()),
        "eventType": event_type,
        "version": version,
        "traceId": trace_id or str(uuid4()),
        "source": source,
        "occurredAt": occurred_at or iso_now(),
        "sequence": sequence,
        "payload": payload,
    }
