from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Iterable


ALLOWED_ENTITY_TYPES = {
    "IMMUNIZATION",
    "MEDICAL_DEVICE",
    "MEDICINE",
    "MENTAL_STATUS",
    "PROBLEM",
    "PROCEDURE",
    "SDOH",
    "SOCIAL_HISTORY",
    "TEST",
    "VITAL_NAME",
}

ALLOWED_ASSERTIONS = {"", "NEGATIVE", "POSITIVE", "UNCERTAIN"}
ALLOWED_TEMPORALITIES = {"", "CLINICAL_HISTORY", "CURRENT", "UNCERTAIN", "UPCOMING"}
ALLOWED_SUBJECTS = {"", "FAMILY_MEMBER", "PATIENT"}

ENTITY_TYPE_SCHEMA_ORDER = [
    "MEDICINE",
    "PROBLEM",
    "PROCEDURE",
    "TEST",
    "VITAL_NAME",
    "IMMUNIZATION",
    "MEDICAL_DEVICE",
    "MENTAL_STATUS",
    "SDOH",
    "SOCIAL_HISTORY",
]
ASSERTION_SCHEMA_ORDER = ["POSITIVE", "NEGATIVE", "UNCERTAIN"]
TEMPORALITY_SCHEMA_ORDER = ["CURRENT", "CLINICAL_HISTORY", "UPCOMING", "UNCERTAIN"]
SUBJECT_SCHEMA_ORDER = ["PATIENT", "FAMILY_MEMBER"]

MEDICATION_ATTRIBUTE_TYPES = {
    "STRENGTH",
    "UNIT",
    "DOSE",
    "ROUTE",
    "FREQUENCY",
    "FORM",
    "DURATION",
    "STATUS",
}
TEST_ATTRIBUTE_TYPES = {"TEST_VALUE", "TEST_UNIT"}
VITAL_ATTRIBUTE_TYPES = {"VITAL_NAME_VALUE", "VITAL_NAME_UNIT"}
DATE_ATTRIBUTE_TYPES = {"exact_date", "derived_date"}

NEGATION_PATTERNS = [
    r"\bno\b",
    r"\bdenies\b",
    r"\bwithout\b",
    r"\bnegative for\b",
    r"\bfree of\b",
    r"\bresolved\b",
    r"\babsence of\b",
    r"\bdeclines?\b",
]

UNCERTAIN_PATTERNS = [
    r"\bpossible\b",
    r"\bpossibly\b",
    r"\bprobable\b",
    r"\blikely\b",
    r"\bmay\b",
    r"\bmight\b",
    r"\bconcern for\b",
    r"\bsuspect(?:ed)?\b",
    r"\bquestion of\b",
    r"\buncertain\b",
    r"\bappears?\b",
    r"\bcan(?:not|'t) rule out\b",
]

HISTORY_PATTERNS = [
    r"\bpast medical history\b",
    r"\bpast surgical history\b",
    r"\bfamily history\b",
    r"\bhistory of\b",
    r"\bh\/o\b",
    r"\bhx\b",
    r"\bprevious(?:ly)?\b",
    r"\bprior\b",
    r"\bs\/p\b",
    r"\bstatus post\b",
    r"\bformer\b",
]

FUTURE_PATTERNS = [
    r"\bwill\b",
    r"\bplan(?:ned)?\b",
    r"\bto start\b",
    r"\bto continue\b",
    r"\bto follow up\b",
    r"\bfollow[- ]?up\b",
    r"\bscheduled\b",
    r"\bappointment\b",
    r"\bnext\b",
    r"\bdischarge medication\b",
    r"\bdischarge medications\b",
    r"\bstart taking\b",
    r"\breturn to\b",
    r"\bneed to\b",
    r"\brecommend(?:ed|ing)?\b",
]

CURRENT_PATTERNS = [
    r"\bcurrent\b",
    r"\btoday\b",
    r"\bon exam\b",
    r"\bvital signs\b",
    r"\brecent labs\b",
    r"\binpatient\b",
    r"\bactive\b",
    r"\bpresents with\b",
    r"\bon admission\b",
]

FAMILY_PATTERNS = [
    r"\bfamily history\b",
    r"\bfather\b",
    r"\bmother\b",
    r"\bsister\b",
    r"\bbrother\b",
    r"\bdaughter\b",
    r"\bson\b",
    r"\bgrandmother\b",
    r"\bgrandfather\b",
    r"\baunt\b",
    r"\buncle\b",
    r"\bmaternal\b",
    r"\bpaternal\b",
]

DOCUMENT_NOISE_PATTERNS = [
    r"\bpatient documents\b",
    r"\bquick search\b",
    r"\bfax inbox\b",
    r"\breadmission risk score\b",
    r"\brisk model\b",
    r"\bcode status\b",
    r"\badd description\b",
    r"\bscanned by\b",
    r"\bview in external viewer\b",
    r"\bcover page\b",
    r"\bencounter \d+\b",
    r"\bdischarge summary\b",
    r"\badmission information\b",
    r"\bvisit codes?\b",
    r"\bprocedure codes?\b",
    r"\baccount number\b",
    r"\bmrn\b",
    r"\bdob\b",
    r"\bweb mode\b",
    r"\bask eva\b",
    r"\binfo hub\b",
]

ADMIN_TEXT_PATTERNS = [
    r"\bmedically appropriate history\b",
    r"\bmedical decision making\b",
    r"\bwhen using total time\b",
    r"\bmust be met or exceeded\b",
    r"\btransition of care\b",
    r"\bauthor(?:ization)? number\b",
    r"\bplease change the referral\b",
    r"\bprinted by\b",
]

ROUTE_PATTERN = re.compile(
    r"\b(po|oral(?:ly)?|iv|intravenous(?:ly)?|im|intramuscular(?:ly)?|subq|subcutaneous(?:ly)?|"
    r"topical(?:ly)?|inhal(?:ation|ed)|nasal(?:ly)?|rectal(?:ly)?|sublingual(?:ly)?|"
    r"ophthalmic|otic)\b"
)
FREQUENCY_PATTERN = re.compile(
    r"\b(once daily|twice daily|three times (?:a )?day|daily|weekly|monthly|bid|tid|qid|"
    r"q\d+h|every \d+ hours?|at bedtime|prn|as needed)\b"
)
FORM_PATTERN = re.compile(
    r"\b(tablet|tablets|capsule|capsules|inhaler|injection|cream|ointment|solution|"
    r"suspension|patch|patches|drop|drops|spray|syringe|suppository|powder|gel|chewable)\b"
)
DOSE_PATTERN = re.compile(
    r"\b(take \d+(?:\.\d+)?|\d+(?:\.\d+)?\s?(?:tab(?:let)?s?|caps?(?:ule)?s?|puffs?|"
    r"drops?|sprays?|patch(?:es)?|ml|units?))\b"
)
STRENGTH_UNIT_PATTERN = re.compile(
    r"\b\d+(?:\.\d+)?\s?(mg|mcg|g|kg|ml|l|units?|iu|meq|mmol|%)\b"
)
STRENGTH_PATTERN = re.compile(r"\b\d+(?:\.\d+)?\b")
MED_STATUS_PATTERN = re.compile(
    r"\b(current|active|discontinued|held|stopped|continue|continued|resume|resumed|completed|past)\b"
)
MED_DURATION_PATTERN = re.compile(
    r"\b(x ?\d+ days?|\d+ days?|\d+ weeks?|\d+ months?|ongoing|for \d+ days?)\b"
)

BP_PATTERN = re.compile(r"\b\d{2,3}/\d{2,3}\b")
NUMERIC_PATTERN = re.compile(r"\b\d+(?:\.\d+)?\b")
TEST_UNIT_PATTERN = re.compile(
    r"\b(mg\/dl|mmol\/l|g\/dl|ng\/ml|pg\/ml|u\/l|iu\/l|meq\/l|cells\/ul|x10\^?\d+|%)\b"
)
VITAL_UNIT_PATTERN = re.compile(
    r"\b(mmhg|bpm|kg|lb|lbs|cm|mm|f|c|l\/min|%|kg\/m2|kg\/m)\b"
)
SHORT_ENTITY_ALLOWED = {
    "bp",
    "hr",
    "rr",
    "wt",
    "ht",
    "na",
    "k",
    "ca",
    "mg",
    "phos",
    "inr",
    "pt",
}


@dataclass
class FileDiagnostics:
    reason_counts: Counter = field(default_factory=Counter)
    files_processed: int = 0
    record_count: int = 0
    duplicate_count: int = 0
    date_relation_count: int = 0
    expected_attribute_count: int = 0
    captured_attribute_count: int = 0


@dataclass
class FileEvaluation:
    payload: dict
    summary: dict[str, float]


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def round_metric(value: float) -> float:
    return round(clamp(value), 4)


def average_or_zero(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def round_grouped_metrics(
    grouped: dict[str, list[float]], order: list[str]
) -> dict[str, float]:
    return {key: round_metric(average_or_zero(grouped[key])) for key in order}


def normalize(text: str) -> str:
    if not text:
        return ""
    text = text.lower().replace("_", " ")
    text = text.replace("\u00b2", "2")
    text = re.sub(r"[^a-z0-9/%:\-.]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def has_any(patterns: Iterable[str], text: str) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


def safe_text(record: dict, key: str) -> str:
    value = record.get(key)
    return value if isinstance(value, str) else ""


def parse_iso_date(value: str) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def parse_file_date(path: Path) -> date | None:
    match = re.search(r"_(\d{8})$", path.stem)
    if not match:
        return None
    raw = match.group(1)
    try:
        return date(int(raw[:4]), int(raw[4:6]), int(raw[6:8]))
    except ValueError:
        return None


def date_candidates(dt: date) -> set[str]:
    year_short = str(dt.year)[2:]
    return {
        dt.isoformat(),
        f"{dt.month}/{dt.day}/{dt.year}",
        f"{dt.month:02d}/{dt.day:02d}/{dt.year}",
        f"{dt.month}/{dt.day}/{year_short}",
        f"{dt.month:02d}/{dt.day:02d}/{year_short}",
        f"{dt.month:02d}-{dt.day:02d}-{dt.year}",
        f"{dt.month}-{dt.day}-{dt.year}",
    }


def month_day_present(text: str, dt: date) -> bool:
    month = dt.month
    day = dt.day
    patterns = [
        rf"\b0?{month}[/-]0?{day}\b",
        rf"\b{month:02d}[/-]{day:02d}\b",
    ]
    return any(re.search(pattern, text) for pattern in patterns)


def year_present(text: str, year: int) -> bool:
    return re.search(rf"\b{year}\b", text) is not None


def entity_grounded(entity: str, text: str) -> bool:
    entity_norm = normalize(entity)
    text_norm = normalize(text)
    if not entity_norm or not text_norm:
        return False
    if entity_norm in text_norm:
        return True
    if entity_norm in {
        "blood pressure",
        "systolic blood pressure",
        "diastolic blood pressure",
    }:
        return (
            BP_PATTERN.search(text_norm) is not None
            or "blood pressure" in text_norm
            or " bp " in f" {text_norm} "
        )
    if entity_norm in {"weight", "wt"}:
        return "weight" in text_norm or re.search(r"\bwt\b", text_norm) is not None
    if entity_norm in {"height", "ht"}:
        return "height" in text_norm or re.search(r"\bht\b", text_norm) is not None
    if entity_norm == "bmi":
        return "bmi" in text_norm
    return False


def document_noise_signal(entity: str, text: str, heading: str) -> bool:
    combined = " ".join([normalize(entity), normalize(text), normalize(heading)])
    return has_any(DOCUMENT_NOISE_PATTERNS, combined) or has_any(
        ADMIN_TEXT_PATTERNS, combined
    )


def short_noisy_entity(entity: str) -> bool:
    entity_norm = normalize(entity)
    if not entity_norm:
        return True
    if len(entity_norm) <= 2 and entity_norm not in SHORT_ENTITY_ALLOWED:
        return True
    return entity_norm in {"x", "t", "bpp"}


def score_entity_type(record: dict, duplicate_count: int, reasons: Counter) -> float:
    entity = safe_text(record, "entity")
    text = safe_text(record, "text")
    heading = safe_text(record, "heading")
    entity_type = record.get("entity_type")
    error = 0.0

    if entity_type not in ALLOWED_ENTITY_TYPES:
        reasons["invalid_entity_type"] += 1
        return 1.0

    grounded = entity_grounded(entity, text)
    noisy = document_noise_signal(entity, text, heading)
    short_entity = short_noisy_entity(entity)
    entity_norm = normalize(entity)
    text_norm = normalize(text)

    if noisy:
        error += 0.75
        reasons["document_or_admin_noise"] += 1
    if not grounded:
        error += 0.3
        reasons["entity_not_grounded_in_text"] += 1
    if short_entity:
        error += 0.45
        reasons["very_short_or_ocr_entity"] += 1
    if len(entity) > 140:
        error += 0.55
        reasons["overlong_billing_like_entity"] += 1

    if entity_type == "PROCEDURE" and (
        noisy
        or "evaluation and management" in text_norm
        or "medical decision making" in text_norm
        or "discharge summary" in entity_norm
    ):
        error += 0.35
        reasons["procedure_likely_document_metadata"] += 1

    if entity_type == "TEST" and short_entity:
        error += 0.3
        reasons["test_likely_ocr_noise"] += 1

    if entity_type == "VITAL_NAME" and not grounded:
        error += 0.25
        reasons["vital_requires_semantic_inference"] += 1

    if duplicate_count > 1:
        error += min(0.25, 0.05 * (duplicate_count - 1))
        reasons["duplicate_record"] += 1

    return clamp(error)


def score_assertion(record: dict, reasons: Counter) -> float:
    assertion = record.get("assertion")
    text = normalize(safe_text(record, "text"))

    if assertion not in ALLOWED_ASSERTIONS:
        reasons["invalid_assertion_label"] += 1
        return 1.0
    if assertion == "":
        reasons["blank_assertion_label"] += 1
        return 0.75

    negated = has_any(NEGATION_PATTERNS, text)
    uncertain = has_any(UNCERTAIN_PATTERNS, text)

    if assertion == "NEGATIVE":
        if negated:
            return 0.0
        reasons["negative_without_negation_cue"] += 1
        return 0.8

    if assertion == "UNCERTAIN":
        if uncertain:
            return 0.0
        if negated:
            reasons["uncertain_but_context_negated"] += 1
            return 0.75
        reasons["uncertain_without_uncertainty_cue"] += 1
        return 0.6

    if assertion == "POSITIVE":
        if negated and not uncertain:
            reasons["positive_conflicts_with_negation"] += 1
            return 1.0
        if uncertain:
            reasons["positive_in_uncertain_context"] += 1
            return 0.4

    return 0.0


def infer_temporality_candidates(record: dict) -> set[str]:
    text = normalize(safe_text(record, "text"))
    heading = normalize(safe_text(record, "heading"))
    combined = f"{heading} {text}".strip()
    entity_type = record.get("entity_type")

    has_history = has_any(HISTORY_PATTERNS, combined)
    has_future = has_any(FUTURE_PATTERNS, combined)
    has_current = has_any(CURRENT_PATTERNS, combined)

    if "family history" in combined:
        return {"CLINICAL_HISTORY"}
    if has_history and not has_future:
        candidates = {"CLINICAL_HISTORY"}
        if has_current:
            candidates.add("CURRENT")
        return candidates
    if has_future and not has_history:
        return {"UPCOMING"}
    if entity_type in {"VITAL_NAME", "TEST"}:
        return {"CURRENT"}
    if has_current:
        return {"CURRENT"}
    if has_history and has_future:
        return {"CLINICAL_HISTORY", "UPCOMING", "CURRENT"}
    return set()


def score_temporality(record: dict, reasons: Counter) -> float:
    temporality = record.get("temporality")

    if temporality not in ALLOWED_TEMPORALITIES:
        reasons["invalid_temporality_label"] += 1
        return 1.0
    if temporality == "":
        reasons["blank_temporality_label"] += 1
        return 0.7

    candidates = infer_temporality_candidates(record)
    if not candidates:
        return 0.0
    if temporality in candidates:
        return 0.0

    if temporality == "UNCERTAIN":
        reasons["uncertain_temporality_with_strong_context"] += 1
        return 0.75

    reasons["temporality_conflicts_with_context"] += 1
    return 1.0


def score_subject(record: dict, reasons: Counter) -> float:
    subject = record.get("subject")
    text = normalize(safe_text(record, "text"))
    heading = normalize(safe_text(record, "heading"))
    combined = f"{heading} {text}".strip()
    family_context = has_any(FAMILY_PATTERNS, combined)

    if subject not in ALLOWED_SUBJECTS:
        reasons["invalid_subject_label"] += 1
        return 1.0
    if subject == "":
        reasons["blank_subject_label"] += 1
        return 0.75
    if family_context and subject != "FAMILY_MEMBER":
        reasons["family_history_subject_mismatch"] += 1
        return 1.0
    if not family_context and subject == "FAMILY_MEMBER":
        reasons["family_member_without_family_context"] += 1
        return 1.0
    return 0.0


def score_date_relation(
    relation: dict, text: str, file_date: date | None, reasons: Counter
) -> float:
    relation_type = relation.get("entity_type")
    raw_entity = relation.get("entity")
    raw_value = raw_entity if isinstance(raw_entity, str) else ""
    dt = parse_iso_date(raw_value)
    text_norm = normalize(text)

    if relation_type not in DATE_ATTRIBUTE_TYPES:
        return 0.0
    if dt is None:
        reasons["unparseable_date_relation"] += 1
        return 0.0

    literal_candidates = date_candidates(dt)
    has_literal = any(candidate in text_norm for candidate in literal_candidates)
    has_month_day = month_day_present(text_norm, dt)
    has_year = year_present(text_norm, dt.year)
    file_year_matches = file_date is not None and dt.year == file_date.year

    if relation_type == "exact_date":
        if has_literal:
            return 1.0
        if has_month_day and (has_year or file_year_matches):
            reasons["normalized_exact_date"] += 1
            return 0.85
        if has_year:
            reasons["year_only_exact_date_support"] += 1
            return 0.55
        reasons["exact_date_not_supported_by_text"] += 1
        return 0.15

    if has_month_day and (has_year or file_year_matches):
        return 0.95
    if has_month_day:
        reasons["derived_date_month_day_only"] += 1
        return 0.8
    if has_year and dt.month == 1 and dt.day == 1:
        reasons["year_level_derived_date"] += 1
        return 0.9
    if has_year:
        reasons["derived_date_year_only_support"] += 1
        return 0.65
    if file_year_matches:
        reasons["derived_date_uses_document_year"] += 1
        return 0.5
    reasons["derived_date_not_supported_by_text"] += 1
    return 0.25


def expected_attribute_types(record: dict) -> set[str]:
    entity_type = record.get("entity_type")
    text = normalize(safe_text(record, "text"))
    expected: set[str] = set()

    if entity_type == "MEDICINE":
        if STRENGTH_UNIT_PATTERN.search(text):
            expected.update({"STRENGTH", "UNIT"})
        elif STRENGTH_PATTERN.search(text) and FORM_PATTERN.search(text):
            expected.add("STRENGTH")
        if DOSE_PATTERN.search(text):
            expected.add("DOSE")
        if ROUTE_PATTERN.search(text):
            expected.add("ROUTE")
        if FREQUENCY_PATTERN.search(text):
            expected.add("FREQUENCY")
        if FORM_PATTERN.search(text):
            expected.add("FORM")
        if MED_DURATION_PATTERN.search(text):
            expected.add("DURATION")
        if MED_STATUS_PATTERN.search(text):
            expected.add("STATUS")

    elif entity_type == "TEST":
        if NUMERIC_PATTERN.search(text):
            expected.add("TEST_VALUE")
        if TEST_UNIT_PATTERN.search(text):
            expected.add("TEST_UNIT")

    elif entity_type == "VITAL_NAME":
        if BP_PATTERN.search(text) or NUMERIC_PATTERN.search(text):
            expected.add("VITAL_NAME_VALUE")
        if VITAL_UNIT_PATTERN.search(text):
            expected.add("VITAL_NAME_UNIT")

    return expected


def captured_attribute_types(record: dict) -> set[str]:
    captured: set[str] = set()
    meta = record.get("metadata_from_qa") or {}
    for relation in meta.get("relations", []) or []:
        relation_type = relation.get("entity_type")
        entity = relation.get("entity")
        if isinstance(entity, str) and entity.strip() and relation_type:
            captured.add(relation_type)
    return captured


def overall_entity_type_error(payload: dict) -> float:
    values = [
        payload["entity_type_error_rate"][key] for key in ENTITY_TYPE_SCHEMA_ORDER
    ]
    return round_metric(sum(values) / len(values))


def overall_assertion_error(payload: dict) -> float:
    values = [payload["assertion_error_rate"][key] for key in ASSERTION_SCHEMA_ORDER]
    return round_metric(sum(values) / len(values))


def overall_temporality_error(payload: dict) -> float:
    values = [
        payload["temporality_error_rate"][key] for key in TEMPORALITY_SCHEMA_ORDER
    ]
    return round_metric(sum(values) / len(values))


def overall_subject_error(payload: dict) -> float:
    values = [payload["subject_error_rate"][key] for key in SUBJECT_SCHEMA_ORDER]
    return round_metric(sum(values) / len(values))


def nested_schema_example() -> dict:
    return {
        "file_name": "input.json",
        "entity_type_error_rate": {key: 0.0 for key in ENTITY_TYPE_SCHEMA_ORDER},
        "assertion_error_rate": {key: 0.0 for key in ASSERTION_SCHEMA_ORDER},
        "temporality_error_rate": {key: 0.0 for key in TEMPORALITY_SCHEMA_ORDER},
        "subject_error_rate": {key: 0.0 for key in SUBJECT_SCHEMA_ORDER},
        "event_date_accuracy": 0.0,
        "attribute_completeness": 0.0,
    }


def evaluate_records(
    records: list[dict], input_path: Path, diagnostics: FileDiagnostics
) -> FileEvaluation:
    record_count = len(records)
    duplicate_map = Counter(
        (
            safe_text(record, "entity"),
            record.get("entity_type"),
            record.get("assertion"),
            record.get("temporality"),
            record.get("subject"),
            safe_text(record, "heading"),
            safe_text(record, "text"),
        )
        for record in records
    )
    file_date = parse_file_date(input_path)

    entity_type_errors: list[float] = []
    assertion_errors: list[float] = []
    temporality_errors: list[float] = []
    subject_errors: list[float] = []
    entity_type_grouped: dict[str, list[float]] = defaultdict(list)
    assertion_grouped: dict[str, list[float]] = defaultdict(list)
    temporality_grouped: dict[str, list[float]] = defaultdict(list)
    subject_grouped: dict[str, list[float]] = defaultdict(list)
    date_scores: list[float] = []
    expected_attributes = 0
    captured_attributes = 0

    local_reasons: Counter = Counter()

    for record in records:
        duplicate_count = duplicate_map[
            (
                safe_text(record, "entity"),
                record.get("entity_type"),
                record.get("assertion"),
                record.get("temporality"),
                record.get("subject"),
                safe_text(record, "heading"),
                safe_text(record, "text"),
            )
        ]

        entity_type = record.get("entity_type")
        assertion = record.get("assertion")
        temporality = record.get("temporality")
        subject = record.get("subject")

        entity_score = score_entity_type(record, duplicate_count, local_reasons)
        assertion_score = score_assertion(record, local_reasons)
        temporality_score = score_temporality(record, local_reasons)
        subject_score = score_subject(record, local_reasons)

        entity_type_errors.append(entity_score)
        assertion_errors.append(assertion_score)
        temporality_errors.append(temporality_score)
        subject_errors.append(subject_score)

        if entity_type in ENTITY_TYPE_SCHEMA_ORDER:
            entity_type_grouped[entity_type].append(entity_score)
        if assertion in ASSERTION_SCHEMA_ORDER:
            assertion_grouped[assertion].append(assertion_score)
        if temporality in TEMPORALITY_SCHEMA_ORDER:
            temporality_grouped[temporality].append(temporality_score)
        if subject in SUBJECT_SCHEMA_ORDER:
            subject_grouped[subject].append(subject_score)

        text = safe_text(record, "text")
        for relation in (record.get("metadata_from_qa") or {}).get(
            "relations", []
        ) or []:
            relation_type = relation.get("entity_type")
            if relation_type in DATE_ATTRIBUTE_TYPES:
                date_scores.append(
                    score_date_relation(relation, text, file_date, local_reasons)
                )

        expected = expected_attribute_types(record)
        captured = captured_attribute_types(record)
        expected_attributes += len(expected)
        captured_attributes += len(expected & captured)
        if expected:
            missing = expected - captured
            for relation_type in missing:
                local_reasons[f"missing_attribute_{relation_type.lower()}"] += 1

    duplicate_count = sum(count - 1 for count in duplicate_map.values() if count > 1)
    entity_error_rate = sum(entity_type_errors) / record_count if record_count else 0.0
    if record_count:
        entity_error_rate = clamp(
            entity_error_rate + min(0.1, duplicate_count / record_count)
        )

    event_date_accuracy = sum(date_scores) / len(date_scores) if date_scores else 1.0
    attribute_completeness = (
        captured_attributes / expected_attributes if expected_attributes else 1.0
    )

    diagnostics.reason_counts.update(local_reasons)
    diagnostics.files_processed += 1
    diagnostics.record_count += record_count
    diagnostics.duplicate_count += duplicate_count
    diagnostics.date_relation_count += len(date_scores)
    diagnostics.expected_attribute_count += expected_attributes
    diagnostics.captured_attribute_count += captured_attributes

    payload = {
        "file_name": input_path.name,
        "entity_type_error_rate": round_grouped_metrics(
            entity_type_grouped, ENTITY_TYPE_SCHEMA_ORDER
        ),
        "assertion_error_rate": round_grouped_metrics(
            assertion_grouped, ASSERTION_SCHEMA_ORDER
        ),
        "temporality_error_rate": round_grouped_metrics(
            temporality_grouped, TEMPORALITY_SCHEMA_ORDER
        ),
        "subject_error_rate": round_grouped_metrics(
            subject_grouped, SUBJECT_SCHEMA_ORDER
        ),
        "event_date_accuracy": round_metric(event_date_accuracy),
        "attribute_completeness": round_metric(attribute_completeness),
    }

    summary = {
        "entity_type_error_rate": round_metric(entity_error_rate),
        "assertion_error_rate": round_metric(average_or_zero(assertion_errors)),
        "temporality_error_rate": round_metric(average_or_zero(temporality_errors)),
        "subject_error_rate": round_metric(average_or_zero(subject_errors)),
        "event_date_accuracy": round_metric(event_date_accuracy),
        "attribute_completeness": round_metric(attribute_completeness),
    }

    return FileEvaluation(payload=payload, summary=summary)


def evaluate_file(input_path: Path, diagnostics: FileDiagnostics) -> FileEvaluation:
    with input_path.open("r", encoding="utf-8") as handle:
        records = json.load(handle)
    if not isinstance(records, list):
        raise ValueError(f"Expected a JSON list in {input_path}")
    return evaluate_records(records, input_path, diagnostics)


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def metric_heat(value: float, invert: bool = False) -> str:
    score = 1.0 - value if invert else value
    if score >= 0.85:
        return "HIGH"
    if score >= 0.7:
        return "GOOD"
    if score >= 0.5:
        return "MIXED"
    return "LOW"


def render_report(
    results: list[FileEvaluation], diagnostics: FileDiagnostics, report_path: Path
) -> None:
    if not results:
        raise ValueError("No results to report")

    avg = {
        key: sum(item.summary[key] for item in results) / len(results)
        for key in (
            "entity_type_error_rate",
            "assertion_error_rate",
            "temporality_error_rate",
            "subject_error_rate",
            "event_date_accuracy",
            "attribute_completeness",
        )
    }

    ranked = sorted(
        results,
        key=lambda item: (
            item.summary["entity_type_error_rate"]
            + item.summary["assertion_error_rate"]
            + item.summary["temporality_error_rate"]
            + item.summary["subject_error_rate"]
            + (1.0 - item.summary["event_date_accuracy"])
            + (1.0 - item.summary["attribute_completeness"])
        ),
        reverse=True,
    )

    top_reasons = diagnostics.reason_counts.most_common(12)

    lines = [
        "# HiLabs Workshop Reliability Report",
        "",
        "## Objective",
        "",
        "This report evaluates extraction reliability for the provided healthcare entity JSON files without retraining or modifying the upstream model.",
        "The scoring layer measures internal consistency between extracted entities, their metadata, and the surrounding text context.",
        "",
        "## Dataset Snapshot",
        "",
        f"- Files analyzed: {diagnostics.files_processed}",
        f"- Entity records analyzed: {diagnostics.record_count}",
        f"- Duplicate records detected: {diagnostics.duplicate_count}",
        f"- Date relations evaluated: {diagnostics.date_relation_count}",
        f"- Expected QA attributes: {diagnostics.expected_attribute_count}",
        f"- Captured expected QA attributes: {diagnostics.captured_attribute_count}",
        "",
        "## Methodology",
        "",
        "The evaluator is heuristic by design because no ground-truth annotation set is provided.",
        "Each file score is produced from the extracted JSON alone, using the embedded `text` field as the primary reference context.",
        "The output schema follows the workshop categories: entity-type errors are reported per entity class, assertion errors per assertion label, temporality errors per temporality class, and subject errors per subject class.",
        "",
        "- `entity_type_error_rate`: flags document/UI artifacts, billing-style prose, OCR fragments, ungrounded entities, and duplicate entity records.",
        "- `assertion_error_rate`: checks whether `POSITIVE`, `NEGATIVE`, or `UNCERTAIN` agrees with negation and uncertainty cues in the local text.",
        "- `temporality_error_rate`: checks whether labels match historical, current, or future/planned context cues.",
        "- `subject_error_rate`: checks whether family-history context aligns with `PATIENT` versus `FAMILY_MEMBER`.",
        "- `event_date_accuracy`: scores `exact_date` and `derived_date` relations by how well normalized dates are supported by literal or partial date evidence in text.",
        "- `attribute_completeness`: measures whether expected medication, test, and vital attributes present in text are also represented in `metadata_from_qa`.",
        "",
        "## Quantitative Summary",
        "",
        f"- Mean entity type error rate: {avg['entity_type_error_rate']:.4f}",
        f"- Mean assertion error rate: {avg['assertion_error_rate']:.4f}",
        f"- Mean temporality error rate: {avg['temporality_error_rate']:.4f}",
        f"- Mean subject error rate: {avg['subject_error_rate']:.4f}",
        f"- Mean event date accuracy: {avg['event_date_accuracy']:.4f}",
        f"- Mean attribute completeness: {avg['attribute_completeness']:.4f}",
        "",
        "## Error Heat Map",
        "",
        "| File | Entity Type | Assertion | Temporality | Subject | Event Date | Attributes |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]

    for item in sorted(results, key=lambda row: row.payload["file_name"]):
        summary = item.summary
        lines.append(
            "| {file} | {etype} {etype_v:.4f} | {assertion} {assert_v:.4f} | {temp} {temp_v:.4f} | {subject} {subject_v:.4f} | {date_h} {date_v:.4f} | {attr_h} {attr_v:.4f} |".format(
                file=item.payload["file_name"],
                etype=metric_heat(summary["entity_type_error_rate"], invert=True),
                etype_v=summary["entity_type_error_rate"],
                assertion=metric_heat(summary["assertion_error_rate"], invert=True),
                assert_v=summary["assertion_error_rate"],
                temp=metric_heat(summary["temporality_error_rate"], invert=True),
                temp_v=summary["temporality_error_rate"],
                subject=metric_heat(summary["subject_error_rate"], invert=True),
                subject_v=summary["subject_error_rate"],
                date_h=metric_heat(summary["event_date_accuracy"]),
                date_v=summary["event_date_accuracy"],
                attr_h=metric_heat(summary["attribute_completeness"]),
                attr_v=summary["attribute_completeness"],
            )
        )

    lines.extend(
        [
            "",
            "## Top Systemic Weaknesses",
            "",
        ]
    )

    for reason, count in top_reasons:
        lines.append(f"- {reason.replace('_', ' ')}: {count}")

    lines.extend(
        [
            "",
            "## Highest-Risk Files",
            "",
        ]
    )

    for item in ranked[:8]:
        summary = item.summary
        lines.append(
            f"- `{item.payload['file_name']}`: entity_type={summary['entity_type_error_rate']:.4f}, "
            f"assertion={summary['assertion_error_rate']:.4f}, temporality={summary['temporality_error_rate']:.4f}, "
            f"subject={summary['subject_error_rate']:.4f}, event_date={summary['event_date_accuracy']:.4f}, "
            f"attributes={summary['attribute_completeness']:.4f}"
        )

    lines.extend(
        [
            "",
            "## Proposed Guardrails",
            "",
            "- Filter document-navigation, UI, and billing prose before entity scoring or downstream clinical reasoning.",
            "- Suppress ultra-short OCR fragments unless they resolve to a whitelisted clinical abbreviation.",
            "- Deduplicate identical entity records before summarization and analytics.",
            "- Apply special post-processing for blood pressure, BMI, and other structured vitals where a single literal span maps to multiple semantic values.",
            "- Normalize dates before evaluation, but require literal or partial textual support for `exact_date` and `derived_date` confidence.",
            "- Use entity-type-specific QA completeness checks so medications, tests, and vitals are evaluated with different attribute expectations.",
            "",
            "## Limitations",
            "",
            "- Scores are reliability estimates, not ground-truth clinical accuracy labels.",
            "- The workshop prompt does not define exact target formulas, so the implementation favors interpretable heuristics over opaque scoring.",
            "- Embedded `text` was treated as the main reference context; the OCR markdown files were not required for per-file scoring.",
            "",
        ]
    )

    report_path.write_text("\n".join(lines), encoding="utf-8")


def batch_evaluate(
    input_root: Path, output_dir: Path, report_path: Path | None = None
) -> list[FileEvaluation]:
    diagnostics = FileDiagnostics()
    results: list[FileEvaluation] = []
    input_files = sorted(input_root.glob("*/*.json"))
    if not input_files:
        raise ValueError(f"No input JSON files found under {input_root}")

    for input_path in input_files:
        result = evaluate_file(input_path, diagnostics)
        results.append(result)
        write_json(output_dir / input_path.name, result.payload)

    if report_path is not None:
        render_report(results, diagnostics, report_path)

    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate reliability metrics for HiLabs workshop entity JSON files."
    )
    parser.add_argument("input", nargs="?", help="Path to a single input JSON file")
    parser.add_argument(
        "output", nargs="?", help="Path to write a single output JSON file"
    )
    parser.add_argument(
        "--batch-root",
        default=None,
        help="Directory containing workshop subfolders with JSON files",
    )
    parser.add_argument(
        "--output-dir", default="output", help="Output directory for batch mode"
    )
    parser.add_argument(
        "--report", default=None, help="Optional report path for batch mode"
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.input and args.output:
        diagnostics = FileDiagnostics()
        result = evaluate_file(Path(args.input), diagnostics)
        write_json(Path(args.output), result.payload)
        return

    if args.input or args.output:
        parser.error("Single-file mode requires both input and output paths.")

    batch_root = (
        Path(args.batch_root) if args.batch_root else Path("workshop_test_data")
    )
    output_dir = Path(args.output_dir)
    report_path = Path(args.report) if args.report else Path("report.md")
    batch_evaluate(batch_root, output_dir, report_path)


if __name__ == "__main__":
    main()
