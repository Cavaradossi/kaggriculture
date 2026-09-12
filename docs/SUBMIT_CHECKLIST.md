# Submission Checklist

Default production is shop-router-0909: root `main.py` plus `actions.json` and
`LICENSE.txt`. `tools/package.py` packages those files; `--legacy` explicitly
selects Hungarian. `tools/print_build_id.py` identifies the actual production
source SHA-256. Canonical package identity and behavior fingerprints remain
separate checks. An action-equivalent cleanup is not a new challenger and does
not authorize another upload.

This is a timeless, per-upload checklist. Start with every item unchecked; prior
results, submission IDs, scores, hashes, and limits do not satisfy a current run.

## Candidate Evidence

Isolated public-agent copy (no new fitted policy):

- [ ] Unique change is the frozen extract package; git root may stay unchanged.
- [ ] Seed 0 vs PASS fingerprint differs from every prior submission lineage.
- [ ] Package smoke is schema-valid; `submission_guard` returns `allowed: true`.
- [ ] Do **not** run train/validation/holdout or overnight paired panels for the copy.

Own policy change:

- [ ] Own policy: preregistered **8/8/8** (unless the card names `budget_class=overnight`) H2H vs frozen control passed without retuning; train fail stops the card.
- [ ] The candidate is `STRICTLY_BETTER` against every required frozen control; crash, illegal-action, timeout, disaster, and preregistered tail-risk gates pass.
- [ ] A fixed-probe action trace differs from every prior submission lineage intended as a control, and its behavior fingerprint is recorded.

## Release Verification

- [ ] `.venv/bin/python -m pytest -q` passes the default fast/integration set.
- [ ] `.venv/bin/python -m pytest -q -m release` passes the explicit release set.
- [ ] `.venv/bin/python tools/boundary_scan.py` passes.
- [ ] `.venv/bin/python tools/smoke720.py` completes 720 turns with no crash or illegal action.
- [ ] `.venv/bin/python tools/print_build_id.py` records the current clean BUILD_ID.
- [ ] `.venv/bin/python tools/package.py` creates `sub.tar.gz`, passes the empty-directory smoke, and prints its canonical SHA-256.

## Online And Duplicate Safety

- [ ] Query current Kaggle submission limits and latest-two state; do not infer either from repository prose.
- [ ] Update or audit `replay_catalog/submission_artifacts.json` against `docs/SUBMISSIONS.md` and locally retained packages.
- [ ] Run `tools/submission_guard.py` with the package, role, behavior fingerprint, current latest-two, and frozen incumbent identity; it returns `allowed: true`.
- [ ] For `challenger`, neither canonical package hash nor behavior fingerprint matches a prior artifact.
- [ ] For `incumbent_restore`, latest-two lacks the frozen incumbent and the package hash exactly matches it. Restore is an exception, not a scheduled rotation slot.

## After Upload

- [ ] Record submission ID, artifact ID, commit/tag, BUILD_ID, canonical package SHA-256, behavior fingerprint, upload time, role, and latest-two snapshot in `docs/SUBMISSIONS.md` and the artifact registry.
- [ ] Convert the CLI `date` from UTC before judging elapsed time (Asia/Shanghai = UTC+8). Wait at least 2 hours and enough public matches. Do not rotate on minute-scale movement. A first public loss does not lock the publicScore; later wins can still raise Bradley-Terry. An early spike also does not authorize rotation.
