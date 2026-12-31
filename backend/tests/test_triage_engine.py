"""Unit tests for the deterministic ESI-5 triage acuity scoring engine."""

from app.services.triage_engine import evaluate_triage


def test_level_1_resuscitation_on_critical_hypoxemia():
    res = evaluate_triage(
        heart_rate_bpm=140,
        systolic_bp=95,
        diastolic_bp=60,
        temperature_c=37.0,
        spo2_pct=80,
        respiratory_rate=30,
        pain_score=8,
        red_flags=[],
    )
    assert res.acuity_level == 1
    assert res.recommended_wait_minutes == 0


def test_level_2_emergent_on_chest_pain_flag():
    res = evaluate_triage(
        heart_rate_bpm=88,
        systolic_bp=128,
        diastolic_bp=80,
        temperature_c=36.8,
        spo2_pct=98,
        respiratory_rate=16,
        pain_score=6,
        red_flags=["chest_pain"],
    )
    assert res.acuity_level == 2
    assert any("ACS" in r for r in res.rationale)


def test_level_5_non_urgent_on_normal_vitals():
    res = evaluate_triage(
        heart_rate_bpm=72,
        systolic_bp=118,
        diastolic_bp=74,
        temperature_c=36.6,
        spo2_pct=99,
        respiratory_rate=14,
        pain_score=0,
        red_flags=[],
    )
    assert res.acuity_level == 5
    assert res.priority_label == "Non-Urgent"
