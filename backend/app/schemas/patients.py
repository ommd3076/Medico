"""Patient, vitals, allergy, condition, and clinical note schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Sex = Literal["female", "male", "other"]
PatientStatus = Literal["active", "discharged", "inactive"]
AllergySeverity = Literal["mild", "moderate", "severe"]
ConditionStatus = Literal["active", "resolved", "chronic"]
NoteType = Literal["soap", "progress", "discharge", "triage"]


class PatientCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    date_of_birth: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    sex: Sex
    blood_type: str = Field(default="Unknown", max_length=12)
    phone: str = Field(default="", max_length=32)
    email: str = Field(default="", max_length=160)
    emergency_contact: str = Field(default="", max_length=160)
    primary_physician_id: str | None = None


class PatientUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=160)
    emergency_contact: str | None = Field(default=None, max_length=160)
    blood_type: str | None = Field(default=None, max_length=12)
    primary_physician_id: str | None = None
    status: PatientStatus | None = None


class AllergyCreate(BaseModel):
    substance: str = Field(..., min_length=2, max_length=100)
    reaction: str = Field(..., min_length=2, max_length=160)
    severity: AllergySeverity


class ConditionCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    icd_code: str = Field(default="", max_length=20)
    status: ConditionStatus = "active"


class VitalCreate(BaseModel):
    heart_rate_bpm: int = Field(..., ge=20, le=260)
    systolic_bp: int = Field(..., ge=50, le=300)
    diastolic_bp: int = Field(..., ge=20, le=200)
    temperature_c: float = Field(..., ge=30.0, le=45.0)
    spo2_pct: int = Field(..., ge=40, le=100)
    respiratory_rate: int = Field(..., ge=4, le=80)


class ClinicalNoteCreate(BaseModel):
    note_type: NoteType = "progress"
    summary: str = Field(..., min_length=3, max_length=160)
    content: str = Field(..., min_length=5, max_length=5000)
