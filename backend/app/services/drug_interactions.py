"""Pairwise drug-drug interaction and allergy cross-reactivity checks."""

from __future__ import annotations

from typing import Iterable

INTERACTION_RULES: list[tuple[frozenset[str], str, str]] = [
    (
        frozenset({"warfarin", "aspirin"}),
        "high",
        "Additive bleeding risk: monitor INR closely or consider alternative analgesia.",
    ),
    (
        frozenset({"warfarin", "ibuprofen"}),
        "high",
        "NSAID + anticoagulant significantly elevates GI bleeding risk.",
    ),
    (
        frozenset({"warfarin", "naproxen"}),
        "high",
        "NSAID + anticoagulant significantly elevates GI bleeding risk.",
    ),
    (
        frozenset({"sildenafil", "nitroglycerin"}),
        "contraindicated",
        "Severe hypotension risk when combining PDE-5 inhibitors with nitrates.",
    ),
    (
        frozenset({"lisinopril", "spironolactone"}),
        "moderate",
        "Increased hyperkalemia risk; schedule serum potassium monitoring.",
    ),
    (
        frozenset({"lisinopril", "potassium chloride"}),
        "moderate",
        "ACE inhibitor with potassium supplement can elevate serum potassium.",
    ),
    (
        frozenset({"sertraline", "tramadol"}),
        "high",
        "Risk of serotonin syndrome and lowered seizure threshold.",
    ),
    (
        frozenset({"fluoxetine", "tramadol"}),
        "high",
        "Risk of serotonin syndrome and reduced analgesic conversion.",
    ),
    (
        frozenset({"metformin", "furosemide"}),
        "low",
        "Monitor renal function when co-administering loop diuretics with metformin.",
    ),
    (
        frozenset({"atorvastatin", "clarithromycin"}),
        "high",
        "CYP3A4 inhibition increases statin exposure and myopathy risk.",
    ),
    (
        frozenset({"ciprofloxacin", "tizanidine"}),
        "contraindicated",
        "Markedly elevated tizanidine levels cause severe hypotension and sedation.",
    ),
]

ALLERGY_CLASSES: dict[str, set[str]] = {
    "penicillin": {"penicillin", "amoxicillin", "ampicillin", "piperacillin"},
    "sulfa": {"sulfa", "sulfamethoxazole", "trimethoprim-sulfamethoxazole", "celecoxib"},
    "nsaid": {"nsaid", "ibuprofen", "naproxen", "aspirin", "ketorolac"},
    "statin": {"statin", "atorvastatin", "simvastatin", "rosuvastatin"},
    "fluoroquinolone": {"fluoroquinolone", "ciprofloxacin", "levofloxacin"},
}


def _normalize(name: str) -> str:
    return name.strip().lower()


def _matches_drug(med_name: str, token: str) -> bool:
    norm = _normalize(med_name)
    return token in norm


def check_prescription_safety(
    candidate_medication: str,
    active_medications: Iterable[str],
    allergies: Iterable[dict[str, str]],
) -> list[dict[str, str]]:
    """Return all detected allergy cross-reactions and pairwise drug interactions."""
    warnings: list[dict[str, str]] = []
    candidate = _normalize(candidate_medication)

    # Check allergies and known class cross-reactivity.
    for allergy in allergies:
        substance = _normalize(allergy.get("substance", ""))
        if not substance:
            continue
        severity = allergy.get("severity", "moderate")
        reaction = allergy.get("reaction", "reported reaction")
        direct_hit = substance in candidate or candidate in substance
        class_hit = False
        matched_class = ""
        for cls_name, members in ALLERGY_CLASSES.items():
            if any(m in substance for m in members) and any(m in candidate for m in members):
                class_hit = True
                matched_class = cls_name
                break
        if direct_hit or class_hit:
            label = "contraindicated" if severity == "severe" else "high"
            detail = (
                f"Documented {severity} allergy to {allergy.get('substance')} ({reaction})."
                if direct_hit
                else f"Cross-reactivity in {matched_class} class with allergy to {allergy.get('substance')} ({reaction})."
            )
            warnings.append(
                {
                    "type": "allergy",
                    "severity": label,
                    "related_to": allergy.get("substance", substance),
                    "message": detail,
                }
            )

    # Check pairwise interactions against active medications.
    for active in active_medications:
        active_norm = _normalize(active)
        if active_norm == candidate:
            warnings.append(
                {
                    "type": "duplicate_therapy",
                    "severity": "moderate",
                    "related_to": active,
                    "message": f"Patient already has an active prescription for {active}.",
                }
            )
            continue
        for pair, severity, message in INTERACTION_RULES:
            tokens = list(pair)
            if (
                (_matches_drug(candidate, tokens[0]) and _matches_drug(active_norm, tokens[1]))
                or (_matches_drug(candidate, tokens[1]) and _matches_drug(active_norm, tokens[0]))
            ):
                warnings.append(
                    {
                        "type": "drug_interaction",
                        "severity": severity,
                        "related_to": active,
                        "message": f"Interaction with {active}: {message}",
                    }
                )

    return warnings
