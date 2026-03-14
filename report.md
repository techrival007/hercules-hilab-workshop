# HiLabs Workshop Reliability Report

## Objective

This report evaluates extraction reliability for the provided healthcare entity JSON files without retraining or modifying the upstream model.
The scoring layer measures internal consistency between extracted entities, their metadata, and the surrounding text context.

## Dataset Snapshot

- Files analyzed: 30
- Entity records analyzed: 16566
- Duplicate records detected: 559
- Date relations evaluated: 994
- Expected QA attributes: 12331
- Captured expected QA attributes: 9230

## Methodology

The evaluator is heuristic by design because no ground-truth annotation set is provided.
Each file score is produced from the extracted JSON alone, using the embedded `text` field as the primary reference context.
The output schema follows the workshop categories: entity-type errors are reported per entity class, assertion errors per assertion label, temporality errors per temporality class, and subject errors per subject class.

- `entity_type_error_rate`: flags document/UI artifacts, billing-style prose, OCR fragments, ungrounded entities, and duplicate entity records.
- `assertion_error_rate`: checks whether `POSITIVE`, `NEGATIVE`, or `UNCERTAIN` agrees with negation and uncertainty cues in the local text.
- `temporality_error_rate`: checks whether labels match historical, current, or future/planned context cues.
- `subject_error_rate`: checks whether family-history context aligns with `PATIENT` versus `FAMILY_MEMBER`.
- `event_date_accuracy`: scores `exact_date` and `derived_date` relations by how well normalized dates are supported by literal or partial date evidence in text.
- `attribute_completeness`: measures whether expected medication, test, and vital attributes present in text are also represented in `metadata_from_qa`.

## Quantitative Summary

- Mean entity type error rate: 0.1822
- Mean assertion error rate: 0.2442
- Mean temporality error rate: 0.2145
- Mean subject error rate: 0.0427
- Mean event date accuracy: 0.7539
- Mean attribute completeness: 0.7172

## Error Heat Map

| File | Entity Type | Assertion | Temporality | Subject | Event Date | Attributes |
| --- | --- | --- | --- | --- | --- | --- |
| 019M72177_N991-796129_20241213.json | GOOD 0.1553 | GOOD 0.2208 | GOOD 0.2231 | HIGH 0.0049 | LOW 0.2500 | MIXED 0.6915 |
| 019W06677_J608-122479_20241212.json | HIGH 0.1202 | GOOD 0.2179 | HIGH 0.1020 | HIGH 0.0015 | HIGH 0.9000 | MIXED 0.6667 |
| 104W15947_J727-290663_20241213.json | HIGH 0.1484 | MIXED 0.3167 | GOOD 0.2150 | HIGH 0.0137 | HIGH 0.8933 | GOOD 0.7665 |
| 105W05861_J614-495637_20241217.json | HIGH 0.0597 | GOOD 0.1577 | HIGH 0.1202 | HIGH 0.0363 | HIGH 1.0000 | LOW 0.2083 |
| 161W10351_N993-588097_20241126.json | HIGH 0.0964 | HIGH 0.1444 | HIGH 0.1249 | HIGH 0.0017 | HIGH 1.0000 | GOOD 0.7843 |
| 218M89247_J736-108989_20241211.json | GOOD 0.2282 | GOOD 0.2062 | GOOD 0.2333 | HIGH 0.0931 | HIGH 1.0000 | MIXED 0.5556 |
| 241W15237_N991-674329_20241216.json | GOOD 0.1696 | MIXED 0.3339 | GOOD 0.2290 | HIGH 0.0077 | HIGH 0.9393 | GOOD 0.7532 |
| 279W08692_N993-538576_20241223.json | HIGH 0.0876 | GOOD 0.1894 | HIGH 0.0833 | HIGH 0.0302 | MIXED 0.6391 | GOOD 0.7426 |
| 336W08434_J721-109845_20241127.json | GOOD 0.2424 | GOOD 0.1928 | MIXED 0.3561 | HIGH 0.0000 | LOW 0.2500 | MIXED 0.6667 |
| 352M97319_J619-223143_20241126.json | HIGH 0.1011 | GOOD 0.1931 | MIXED 0.3205 | HIGH 0.0068 | HIGH 0.9869 | MIXED 0.6882 |
| 363M98433_J619-215908_20241128.json | HIGH 0.0807 | GOOD 0.1718 | HIGH 0.1457 | HIGH 0.0148 | HIGH 0.9100 | HIGH 0.8895 |
| 363W18752_J721-182830_20241128.json | MIXED 0.3181 | MIXED 0.3216 | GOOD 0.1509 | HIGH 0.0438 | LOW 0.3345 | GOOD 0.8028 |
| 371W13971_J722-244055_20241128.json | GOOD 0.2214 | GOOD 0.2170 | HIGH 0.1431 | HIGH 0.0281 | LOW 0.4952 | HIGH 0.8687 |
| 400W00699_J619-210780_20241212.json | HIGH 0.0698 | MIXED 0.3178 | GOOD 0.2942 | HIGH 0.0095 | HIGH 0.9820 | MIXED 0.6524 |
| 410M88588_J736-100205_20241217.json | HIGH 0.1453 | HIGH 0.1314 | HIGH 0.0638 | HIGH 0.0026 | HIGH 0.9000 | MIXED 0.6649 |
| 415M99841_J619-212434_20241204.json | HIGH 0.1060 | GOOD 0.1902 | GOOD 0.1593 | HIGH 0.0926 | HIGH 0.9075 | HIGH 0.9063 |
| 415M99841_J619-212434_20241205.json | HIGH 0.1174 | GOOD 0.2010 | GOOD 0.1712 | HIGH 0.0912 | GOOD 0.8458 | HIGH 0.9012 |
| 437M97350_J721-176825_20241211.json | GOOD 0.1981 | MIXED 0.3274 | HIGH 0.0942 | HIGH 0.0036 | LOW 0.0000 | HIGH 0.8535 |
| 439W18516_J721-176816_20241211.json | MIXED 0.3217 | GOOD 0.1610 | MIXED 0.3612 | HIGH 0.0087 | GOOD 0.7227 | GOOD 0.7653 |
| 463W14981_N991-678203_20241205.json | LOW 0.5824 | MIXED 0.3087 | MIXED 0.4846 | HIGH 0.0989 | GOOD 0.8041 | MIXED 0.5111 |
| 579W03668_N991-799671_20241218.json | GOOD 0.1605 | MIXED 0.3124 | GOOD 0.2612 | HIGH 0.0489 | GOOD 0.8458 | MIXED 0.6912 |
| 612M65828_N991-802560_20241218.json | GOOD 0.2090 | MIXED 0.3855 | GOOD 0.2660 | HIGH 0.0139 | HIGH 0.8947 | MIXED 0.6248 |
| 630M74464_N991-796490_20241218.json | MIXED 0.3682 | MIXED 0.3517 | GOOD 0.2338 | HIGH 0.0698 | GOOD 0.7687 | MIXED 0.6958 |
| 712W12471_J721-133074_20241212.json | GOOD 0.2281 | GOOD 0.1690 | MIXED 0.3698 | GOOD 0.1929 | LOW 0.0000 | GOOD 0.8430 |
| 735M97358_J619-210577_20241216.json | HIGH 0.0851 | MIXED 0.3513 | HIGH 0.0909 | HIGH 0.0000 | HIGH 1.0000 | HIGH 0.8509 |
| 786W17536_J730-120682_20241219.json | HIGH 0.1174 | GOOD 0.2289 | GOOD 0.2777 | HIGH 0.0200 | GOOD 0.8250 | MIXED 0.6465 |
| 791M62215_N991-802622_20241219.json | HIGH 0.1361 | GOOD 0.2919 | GOOD 0.2414 | HIGH 0.0778 | MIXED 0.5958 | GOOD 0.7128 |
| 819M83517_N991-755638_20241219.json | GOOD 0.2048 | GOOD 0.2792 | MIXED 0.3077 | HIGH 0.0049 | HIGH 0.9261 | GOOD 0.7188 |
| 943W19621_J727-317855_20241217.json | GOOD 0.1814 | GOOD 0.2291 | HIGH 0.0919 | HIGH 0.0087 | HIGH 1.0000 | MIXED 0.5385 |
| 944W15109_J721-114759_20241205.json | GOOD 0.2058 | GOOD 0.2065 | GOOD 0.2186 | GOOD 0.2532 | HIGH 1.0000 | HIGH 0.8545 |

## Top Systemic Weaknesses

- temporality conflicts with context: 3395
- positive conflicts with negation: 3068
- document or admin noise: 2438
- procedure likely document metadata: 1232
- positive in uncertain context: 1078
- duplicate record: 1009
- missing attribute test value: 666
- family history subject mismatch: 484
- missing attribute status: 473
- negative without negation cue: 437
- missing attribute vital name unit: 293
- missing attribute strength: 292

## Highest-Risk Files

- `463W14981_N991-678203_20241205.json`: entity_type=0.5824, assertion=0.3087, temporality=0.4846, subject=0.0989, event_date=0.8041, attributes=0.5111
- `712W12471_J721-133074_20241212.json`: entity_type=0.2281, assertion=0.1690, temporality=0.3698, subject=0.1929, event_date=0.0000, attributes=0.8430
- `336W08434_J721-109845_20241127.json`: entity_type=0.2424, assertion=0.1928, temporality=0.3561, subject=0.0000, event_date=0.2500, attributes=0.6667
- `437M97350_J721-176825_20241211.json`: entity_type=0.1981, assertion=0.3274, temporality=0.0942, subject=0.0036, event_date=0.0000, attributes=0.8535
- `363W18752_J721-182830_20241128.json`: entity_type=0.3181, assertion=0.3216, temporality=0.1509, subject=0.0438, event_date=0.3345, attributes=0.8028
- `019M72177_N991-796129_20241213.json`: entity_type=0.1553, assertion=0.2208, temporality=0.2231, subject=0.0049, event_date=0.2500, attributes=0.6915
- `630M74464_N991-796490_20241218.json`: entity_type=0.3682, assertion=0.3517, temporality=0.2338, subject=0.0698, event_date=0.7687, attributes=0.6958
- `791M62215_N991-802622_20241219.json`: entity_type=0.1361, assertion=0.2919, temporality=0.2414, subject=0.0778, event_date=0.5958, attributes=0.7128

## Proposed Guardrails

- Filter document-navigation, UI, and billing prose before entity scoring or downstream clinical reasoning.
- Suppress ultra-short OCR fragments unless they resolve to a whitelisted clinical abbreviation.
- Deduplicate identical entity records before summarization and analytics.
- Apply special post-processing for blood pressure, BMI, and other structured vitals where a single literal span maps to multiple semantic values.
- Normalize dates before evaluation, but require literal or partial textual support for `exact_date` and `derived_date` confidence.
- Use entity-type-specific QA completeness checks so medications, tests, and vitals are evaluated with different attribute expectations.

## Limitations

- Scores are reliability estimates, not ground-truth clinical accuracy labels.
- The workshop prompt does not define exact target formulas, so the implementation favors interpretable heuristics over opaque scoring.
- Embedded `text` was treated as the main reference context; the OCR markdown files were not required for per-file scoring.
