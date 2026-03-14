# HiLabs Workshop Submission

This repository contains a heuristic evaluation and reliability layer for the HiLabs workshop dataset.
The goal is to score the quality of extracted healthcare entities without retraining the upstream extraction model.

## Contents

- `test.py` - main evaluator entry point
- `workshop_test_data/` - provided workshop input data
- `output/` - per-file evaluation JSON outputs
- `report.md` - aggregate analysis, heat map, and guardrails

## Required Output Schema

Each generated file contains:

```json
{
  "file_name": "input.json",
  "entity_type_error_rate": {
    "MEDICINE": 0.0,
    "PROBLEM": 0.0,
    "PROCEDURE": 0.0,
    "TEST": 0.0,
    "VITAL_NAME": 0.0,
    "IMMUNIZATION": 0.0,
    "MEDICAL_DEVICE": 0.0,
    "MENTAL_STATUS": 0.0,
    "SDOH": 0.0,
    "SOCIAL_HISTORY": 0.0
  },
  "assertion_error_rate": {
    "POSITIVE": 0.0,
    "NEGATIVE": 0.0,
    "UNCERTAIN": 0.0
  },
  "temporality_error_rate": {
    "CURRENT": 0.0,
    "CLINICAL_HISTORY": 0.0,
    "UPCOMING": 0.0,
    "UNCERTAIN": 0.0
  },
  "subject_error_rate": {
    "PATIENT": 0.0,
    "FAMILY_MEMBER": 0.0
  },
  "event_date_accuracy": 0.0,
  "attribute_completeness": 0.0
}
```

All values are normalized to the range `0.0` to `1.0`.

## How It Works

The evaluator uses the extracted JSON plus each record's embedded `text` field as the primary reference context.
It scores:

- entity type reliability from grounding, OCR noise, document/admin noise, and duplicate records
- assertion reliability per assertion label from negation and uncertainty cues
- temporality reliability per temporality label from historical, current, and future context cues
- subject reliability per subject label from patient versus family-history context
- event date accuracy from textual support for `exact_date` and `derived_date`
- attribute completeness for medication, test, and vital QA metadata

## Usage

Single-file mode:

```bash
python test.py input.json output.json
```

Batch mode for the workshop dataset:

```bash
python test.py --batch-root workshop_test_data --output-dir output --report report.md
```

## Notes

- This is a reliability-scoring layer, not a ground-truth clinical validator.
- The workshop prompt does not define exact formulas, so the implementation favors interpretable heuristics.
- `report.md` summarizes the full-dataset findings and recommended guardrails.
