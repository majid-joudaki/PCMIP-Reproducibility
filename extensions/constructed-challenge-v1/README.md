# PCMIP constructed naturalistic challenge release extension

Author-approved public release extension (2026-12-30). The 128 original scored cases are fictional constructed scenarios, not observations from deployed systems. ChatGPT produced both initial assessment sets and the authors subsequently reviewed both, according to author confirmation. They are not independent human ratings.

## Contents and replay

Seven JSONL files contain 128 original selected cases, 2,560 stored transfer executions, 1,664 exposed development predictions, 336 categorical assessments, 168 pre-freeze decision records, 1,152 fold configurations and 3,240 historical synthetic preservation prediction rows (not confirmatory data). IDs are pseudonymous, not guaranteed anonymous. Four historical written protocols describe planned procedures, not verbatim ChatGPT conversations or proof of independent human review. The 40 unselected submissions have categorical assessment/decision records but no original case text here. No raw inference output, free-text rationale, exact historical prompt conversations, model weights, crosswalk, or confirmatory holdout is included. The 504 free-text rationale fields are not released in this inventory. Some historical rationale language could misleadingly imply independence. The historical protocol wording is preserved only as plans; actual disclosure above takes precedence.

Synthetic preservation IDs identify clusters: two stored prediction rows per candidate and synthetic case ID, not duplicate runs to discard. A stratum may be absent in later records. Preserve every row; use row order within a cluster if necessary.

Run with Python 3 standard library from an extracted extension:
```
python -B verify_saved_records.py . gate-audit/ELIGIBILITY-GATE-AUDIT.csv ../record-replay.json
```
The verifier independently checks saved-record joins, original transfer metrics, two-set categorical agreement, all 13 development BA values and 102 of 105 development gate observations. Three early synthetic gate observations remain historical summaries. This is record arithmetic, not re-execution, retraining, independent label validation, or model replication. The historical eligibility decisions are unchanged. Literature documentation records ten executed query strings, protocol versions and frozen 46-study inventory/coding; it is not a new search or demonstration of novelty.

## Construct and release limitations

An exact normalized-text screening identified four of sixteen competing-record cases with two additional active records bearing the same normalized condition as the target but different payloads. This does not establish a unique semantically correct action absent additional priority information. See gate-audit/CASE-CONSTRUCT-FLAGS.csv. Historical labels, exclusions, predictions, thresholds and denominators are retained, not repaired or rescored. The recorded metrics quantify agreement with archived targets, not proof of independently valid targets. Other semantically ambiguous cases may exist. See LICENSE-SCOPE.md for the file-level license scope. The corresponding author confirmed fictional provenance and distribution authority for the six flagged fictional names, brands and identifier-like cases. This is an author declaration, not independent legal or privacy certification.
