"""Prescription and drug interaction safety check schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

RxStatus = Literal["active", "completed", "discontinued"]


class PrescriptionCreate(BaseModel):
    patient_id: str
    medication: str = Field(..., min_length=2, max_length=120)
    dosage: str = Field(..., min_length=1, max_length=60)
    frequency: str = Field(..., min_length=2, max_length=80)
    route: str = Field(default="oral", max_length=40)
    refills_remaining: int = Field(default=1, ge=0, le=12)
    instructions: str = Field(default="", max_length=500)


class InteractionCheckRequest(BaseModel):
    patient_id: str
    medication: str = Field(..., min_length=2, max_length=120)


class PrescriptionStatusUpdate(BaseModel):
    status: RxStatus
