"""Staff shift schedule schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DayOfWeek = Literal["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


class ShiftCreate(BaseModel):
    day_of_week: DayOfWeek
    shift_start: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    shift_end: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    clinic_room: str = Field(default="Wing A", max_length=40)
    max_slots: int = Field(default=12, ge=1, le=40)
