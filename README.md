# PCMIP stored-record reconstruction — constructed naturalistic challenge extension

The author-approved 2026-12-30 extension adds stored case-level evidence to the historical public snapshot v1.1.0-rc1, which remains unchanged. See [extension documentation](extensions/constructed-challenge-v1/README.md) and [reproducibility scope](REPRODUCIBILITY_SCOPE.md).

The release contains 128 fictional constructed cases, 2,560 transfer records, 1,664 development predictions, 336 categorical assessments (initially produced by ChatGPT and reviewed by the authors), 168 categorical pre-freeze decisions, 1,152 fold configurations and 3,240 synthetic preservation records. It excludes the separate protected confirmatory holdout, manuscript, exact historical chat prompts, raw output, and 504 rationale strings. Four historical protocol documents are available, not verbatim prompts.

The prior snapshot's controlled reconstruction and historical negative-transfer and eligibility decisions are unchanged. Stored-record arithmetic is not neural replay, independent annotation, or independent validation of archived labels. Four competing-record cases have ambiguous normalized conditions; see extension gate audit. Older documents describe their historical access scope, not the current extension.

For the extension, run from its directory:
```
python -B verify_saved_records.py . gate-audit/ELIGIBILITY-GATE-AUDIT.csv ../record-replay.json
```
The historical controlled replay scripts remain at revision/R1-S6; use the immutable historical tag for that exact historical snapshot. See [license scope](extensions/constructed-challenge-v1/LICENSE-SCOPE.md). No DOI is asserted until an archival record exists.
