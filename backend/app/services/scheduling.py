"""Appointment conflict detection and status state machine rules."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "scheduled": {"checked_in", "cancelled"},
    "checked_in": {"in_progress", "cancelled"},
    "in_progress": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": {"scheduled"},
}


def parse_iso_utc(raw: str) -> datetime:
    """Parse an ISO-8601 timestamp and normalize it to timezone-aware UTC."""
    normalized = raw.strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def intervals_overlap(
    start_a: str,
    duration_a_min: int,
    start_b: str,
    duration_b_min: int,
) -> bool:
    """Return True when two appointment time intervals strictly overlap."""
    a0 = parse_iso_utc(start_a)
    a1 = a0 + timedelta(minutes=duration_a_min)
    b0 = parse_iso_utc(start_b)
    b1 = b0 + timedelta(minutes=duration_b_min)
    return a0 < b1 and b0 < a1


def can_transition_status(current: str, target: str) -> bool:
    if current == target:
        return True
    return target in ALLOWED_TRANSITIONS.get(current, set())
