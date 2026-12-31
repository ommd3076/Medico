"""Deterministic ESI-inspired clinical symptom and vitals triage scorer."""

from __future__ import annotations

from dataclasses import dataclass

LEVEL_1_RED_FLAGS = {
    "airway_compromise": "Immediate airway compromise requires resuscitation.",
    "cardiac_arrest": "Active cardiac arrest / pulseless presentation.",
    "unresponsive": "Patient unresponsive on arrival.",
    "severe_bleeding": "Uncontrolled life-threatening hemorrhage.",
}

LEVEL_2_RED_FLAGS = {
    "chest_pain": "Acute chest pain suggests possible ACS.",
    "stroke_signs": "Focal neurologic deficit or stroke screen positive.",
    "altered_mental_status": "New confusion or altered mental status.",
    "severe_dyspnea": "Severe respiratory distress reported.",
    "anaphylaxis": "Suspected systemic anaphylactic reaction.",
    "sepsis_concern": "Clinician flagged possible sepsis.",
    "suicidal_ideation": "Active self-harm risk requires immediate safe room.",
}

LEVEL_METADATA: dict[int, tuple[str, int]] = {
    1: ("Resuscitation", 0),
    2: ("Emergent", 10),
    3: ("Urgent", 30),
    4: ("Less Urgent", 60),
    5: ("Non-Urgent", 120),
}


@dataclass(frozen=True)
class TriageDecision:
    acuity_level: int
    priority_label: str
    recommended_wait_minutes: int
    rationale: list[str]


def evaluate_triage(
    *,
    heart_rate_bpm: int,
    systolic_bp: int,
    diastolic_bp: int,
    temperature_c: float,
    spo2_pct: int,
    respiratory_rate: int,
    pain_score: int,
    red_flags: list[str],
) -> TriageDecision:
    """Compute an Emergency Severity Index (1=highest, 5=lowest) recommendation."""
    reasons: list[str] = []
    level = 5
    normalized_flags = {f.strip().lower() for f in red_flags if f.strip()}

    # Level 1 checks: immediately life-threatening.
    for flag in sorted(normalized_flags):
        if flag in LEVEL_1_RED_FLAGS:
            level = 1
            reasons.append(LEVEL_1_RED_FLAGS[flag])
    if spo2_pct < 85:
        level = 1
        reasons.append(f"Critical hypoxemia (SpO2 {spo2_pct}%).")
    if systolic_bp < 75 or heart_rate_bpm >= 165 or heart_rate_bpm <= 38:
        level = 1
        reasons.append(
            f"Unstable hemodynamics (HR {heart_rate_bpm} bpm, BP {systolic_bp}/{diastolic_bp})."
        )
    if respiratory_rate >= 38 or respiratory_rate <= 7:
        level = 1
        reasons.append(f"Critical respiratory rate ({respiratory_rate}/min).")

    # Level 2 checks: high-risk or severely abnormal vitals.
    if level > 2:
        for flag in sorted(normalized_flags):
            if flag in LEVEL_2_RED_FLAGS:
                level = 2
                reasons.append(LEVEL_2_RED_FLAGS[flag])
        if spo2_pct < 92:
            level = 2
            reasons.append(f"Significant hypoxemia (SpO2 {spo2_pct}%).")
        if systolic_bp < 90 or systolic_bp >= 210:
            level = 2
            reasons.append(f"High-risk blood pressure ({systolic_bp}/{diastolic_bp} mmHg).")
        if heart_rate_bpm >= 130 or heart_rate_bpm <= 45:
            level = 2
            reasons.append(f"Markedly abnormal heart rate ({heart_rate_bpm} bpm).")
        if temperature_c >= 40.0 or temperature_c <= 34.5:
            level = 2
            reasons.append(f"Extreme core temperature ({temperature_c:.1f} C).")
        if respiratory_rate >= 28 or respiratory_rate <= 10:
            level = 2
            reasons.append(f"Abnormal respiratory rate ({respiratory_rate}/min).")
        if pain_score >= 9:
            level = 2
            reasons.append(f"Severe acute pain score ({pain_score}/10).")

    # Level 3 checks: moderate instability / multiple resources likely.
    if level > 3:
        moderate_hits: list[str] = []
        if 92 <= spo2_pct <= 94:
            moderate_hits.append(f"Borderline oxygen saturation (SpO2 {spo2_pct}%).")
        if 105 <= heart_rate_bpm <= 129:
            moderate_hits.append(f"Elevated heart rate ({heart_rate_bpm} bpm).")
        if 38.3 <= temperature_c < 40.0:
            moderate_hits.append(f"Fever present ({temperature_c:.1f} C).")
        if systolic_bp >= 170 or 90 <= systolic_bp < 100:
            moderate_hits.append(f"Abnormal blood pressure ({systolic_bp}/{diastolic_bp} mmHg).")
        if 21 <= respiratory_rate <= 27:
            moderate_hits.append(f"Tachypnea ({respiratory_rate}/min).")
        if 6 <= pain_score <= 8:
            moderate_hits.append(f"Moderate-to-severe pain ({pain_score}/10).")
        if moderate_hits:
            level = 3
            reasons.extend(moderate_hits)

    # Level 4 checks: mild pain or single minor abnormality.
    if level > 4:
        minor_hits: list[str] = []
        if 3 <= pain_score <= 5:
            minor_hits.append(f"Mild-to-moderate pain ({pain_score}/10).")
        if 37.6 <= temperature_c < 38.3:
            minor_hits.append(f"Low-grade temperature elevation ({temperature_c:.1f} C).")
        if 95 <= heart_rate_bpm <= 104:
            minor_hits.append(f"Mildly elevated pulse ({heart_rate_bpm} bpm).")
        if normalized_flags:
            minor_hits.append("Non-critical symptom flag noted for clinician review.")
        if minor_hits:
            level = 4
            reasons.extend(minor_hits)

    if not reasons:
        reasons.append("All measured vitals within baseline range; no red flags reported.")

    label, wait_minutes = LEVEL_METADATA[level]
    return TriageDecision(
        acuity_level=level,
        priority_label=label,
        recommended_wait_minutes=wait_minutes,
        rationale=reasons,
    )
