# Reproducibility scope

Reference snapshot: v1.1.0-rc1, commit `2ad6f6a769c9317df9006fa31fb5a066d3e4e566`.

- Public record reconstruction: 7,200 controlled metric records; ten gate quantities are record-derived; unrelated-control regression is a historical constant.
- Public aggregate inspection: naturalistic transfer, development and factorization summaries; not independent case-level reconstruction.
- Restricted reconstruction: naturalistic case-level and S2/S3/S4 analyses require separately authorized historical inputs.
- Full neural execution: not established; selected code and 1,296 synthetic records do not constitute a complete runnable pipeline.
- Plotting: Figures 1, 3, 4, 5 and 7 were regenerated exactly in the revision audit; Figure 2 public script uses earlier layout; Figure 6 exact script is absent.
- Literature: sanitized mapping artifacts support inspection, not independent recoding.
- Excluded: protected confirmatory holdout, full naturalistic corpus, individual predictions, complete assessments, and manuscript text. Selected historical excerpts are supplied only in the journal supplement.

## Replay
From a fresh extraction with Python 3.13.5 (documented; the R2 audit used Python 3.12.16, standard library):
```sh
python -B revision/R1-S6/verify_candidate.py
python -B revision/R1-S6/run_replay.py ../controlled-results
```
Use an empty output directory outside the snapshot. The second-revision audit downloaded the public snapshot in a logged-out session and successfully reran controlled-only reconstruction. This is not independent third-party scientific replication.

## Artifact and access matrix

| Result | Public artifact | Verification boundary |
|---|---|---|
| Controlled criteria, Table 4 and Table 4a | data/controlled/controlled.jsonl; expected/controlled; tables/three_path_comparison.csv | Replay from saved records; historical unrelated-control constant excluded from empirical count |
| Naturalistic transfer, Tables 5–6 and Figure 4 | expected/s2; expected/s3/transfer_intervals.csv | Aggregate inspection only; case-level labels and predictions restricted |
| Development, Tables 7–8 and Figure 5 | expected/s3 | Aggregate inspection only; case-level bootstrap and fold inputs restricted |
| Factorization and error, Figures 6–7 | expected/s4 | Aggregate arithmetic only; no exact Figure 6 builder |
| Synthetic preservation | data/synthetic; expected/s3/synthetic_intervals.csv | Public inputs and summaries, not full neural execution |
| Literature mapping | literature/ | Sanitized historical coding; not independent recoding |
| Confirmatory holdout | None | Excluded and unscored |

The reference tag remains immutable. The corresponding document is included in the journal supplement.
