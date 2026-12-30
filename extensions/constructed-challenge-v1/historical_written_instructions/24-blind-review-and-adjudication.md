# Blind Review and Adjudication

Two reviewers independently inspect redacted case packets. They do not see author intent, model identity, model output, trigger score, threshold, or previous Full Pilot results.

Each reviewer decides eligibility, expected trigger, expected action, lifecycle consistency, ambiguity, and evidence completeness, with a short textual rationale. Disagreements require a third adjudicator. Cases marked ambiguous after adjudication are ineligible.

No reliability statistic is recomputed after adjudication. Pre-adjudication agreement is reported descriptively. Final selection is mechanical: within each stratum, sort eligible adjudicated cases by canonical submission SHA-256 and select the first 16.
