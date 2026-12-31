"""Appointment scheduling and status transition schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AppointmentStatus = Literal[
    "scheduled", "checked_in", "in_progress", "completed", "cancelled"
]


class AppointmentCreate(BaseModel):
    patient_id: str
    provider_id: str
    department: str = Field(..., min_length=2, max_length=80)
    reason: str = Field(..., min_length=3, max_length=240)
    scheduled_start: str = Field(..., min_length=16, max_length=40)
    duration_minutes: int = Field(default=30, ge=10, le=240)
    room: str = Field(default="Room 101", max_length=40)
    notes: str = Field(default="", max_length=1000)


class AppointmentUpdate(BaseModel):
    scheduled_start: str | None = Field(default=None, min_length=16, max_length=40)
    duration_minutes: int | None = Field(default=None, ge=10, le=240)
    room: str | None = Field(default=None, max_length=40)
    status: AppointmentStatus | None = None
    notes: str | None = Field(default=None, max_length=1000)
