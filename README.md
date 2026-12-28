# PCMIP R1 stored-record reconstruction — release snapshot 1.1.0-rc1

**Author-approved release snapshot (2026-12-02).** This snapshot is intended for public distribution; it excludes raw and projected Naturalistic rows, assessor materials, private revision documents, checkpoints, model weights and the separate protected confirmatory holdout. The historical P3-S9 evidence, failed transfer, ineligible redesigns and thresholds are unchanged. The historical claim matrix is preserved as a record, not a current endorsement; see the revised claim map. Ten controlled gates are record-derived; the eleventh is a historical constant. No independent neural replay, gold-label validation or independent human annotation is claimed.

Run from a freshly extracted release ZIP (not a Git working tree containing .git) with Python 3.13.5 (standard library only):

```
python -B revision/R1-S6/verify_candidate.py
python -B revision/R1-S6/run_replay.py ../controlled-results
```

The output directory must be empty and outside this snapshot. Optional aggregate plotting uses NumPy 2.3.5 and Matplotlib 3.10.8, separately installed, not bundled. `python -B scripts/build_figures.py expected ../figures-rebuilt` regenerates Figures 1–5 from stored aggregate inputs; `python -B revision/R1-S6/plot_error_matrix.py expected/s4/t12_source_stratum_errors.csv ../figures-rebuilt` renders the T12 matrix. Plotting aggregates is not independent reconstruction of restricted cases. The preserved S2/S3/S4 analysis scripts require separately authorized historical or projected inputs; neither is shipped. Do not attempt to supply the fresh holdout. The selected historical generator source is a reference excerpt, not an installable complete neural pipeline or proof of generator replay. No new generation or inference was executed here.

`data/synthetic`: exact previously licensed 720/216/360 rows and two manifests. `data/controlled`: 7,200 pseudonymized metric rows and historical reference; no free text. `expected`: frozen/post-review aggregate tables and comparison files. `tables`: derived comparison for Table 4a. `reference`: historical recorded criteria and claims, interpreted using `docs/CLAIM-EVIDENCE-MAP-20.csv`. `literature`: sanitized 46-study categorical/bibliographic material, protocol synopsis and search log; no independent recoding. Missing metadata retained. `docs`: maps and disclosure scope. `historical-generator`: selected exact source files, dependent modules are not all included.

All four construction streams and the two assessment sets are collaborative author/AI outputs, not independent people or independent ratings. Fictional cases and no external research participants are author-reported. The project representative confirmed authority to distribute the exact S9.4 inventory under the stated licenses, with aggregate-only public Naturalistic access and a separate public repository. No formal ethics approval, exemption or consent documentation is claimed. This is an author declaration, not independent legal or ethics certification. No DOI or access promise is asserted in this snapshot; cite the actual published archive record when available.

## Reproducibility scope
See [REPRODUCIBILITY_SCOPE.md](REPRODUCIBILITY_SCOPE.md) for the distinction between public record reconstruction, aggregate inspection, restricted analyses and excluded evidence.
