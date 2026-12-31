"""ESI symptom triage assessment and queue schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TriageStatus = Literal["waiting", "in_care", "escalated", "resolved"]


class TriageAssessmentCreate(BaseModel):
    patient_id: str
    chief_complaint: str = Field(..., min_length=3, max_length=240)
    heart_rate_bpm: int = Field(..., ge=20, le=260)
    systolic_bp: int = Field(..., ge=50, le=300)
    diastolic_bp: int = Field(..., ge=20, le=200)
    temperature_c: float = Field(..., ge=30.0, le=45.0)
    spo2_pct: int = Field(..., ge=40, le=100)
    respiratory_rate: int = Field(..., ge=4, le=80)
    pain_score: int = Field(..., ge=0, le=10)
    red_flags: list[str] = Field(default_factory=list)


class TriagePreviewRequest(BaseModel):
    heart_rate_bpm: int = Field(..., ge=20, le=260)
    systolic_bp: int = Field(..., ge=50, le=300)
    diastolic_bp: int = Field(..., ge=20, le=200)
    temperature_c: float = Field(..., ge=30.0, le=45.0)
    spo2_pct: int = Field(..., ge=40, le=100)
    respiratory_rate: int = Field(..., ge=4, le=80)
    pain_score: int = Field(..., ge=0, le=10)
    red_flags: list[str] = Field(default_factory=list)


class TriageStatusUpdate(BaseModel):
    status: TriageStatus
