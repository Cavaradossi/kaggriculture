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

- [ ] The card is `PRODUCTION_CANDIDATE`, its unique behavioral change is recorded, and all preregistered train/validation/holdout gates passed without retuning.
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
- [ ] For every `PRODUCTION_CANDIDATE`, record separate `mechanism_control` and `promotion_control`. The promotion control is the strongest recoverable package currently in latest-two, its source/package identity is hash-verified, and a preregistered direct paired H2H gate against it has passed. A gate against an older mechanism control or heterogeneous examiners cannot substitute. If this evidence is absent, saturated, identity-mismatched, or losing, stop before upload.
- [ ] Update or audit `replay_catalog/submission_artifacts.json` against `docs/SUBMISSIONS.md` and locally retained packages.
- [ ] Run `tools/submission_guard.py` with the package, role, behavior fingerprint, current latest-two, and frozen incumbent identity; it returns `allowed: true`. That is not `kaggle submit`.
- [ ] For `challenger`, neither canonical package hash nor behavior fingerprint matches a prior artifact.
- [ ] For `incumbent_restore`, the operator names the registry `current_incumbent_artifact_id` in the same request; latest-two lacks that lineage; the package hash matches; the artifact is not `RETIRED_LEGACY`; `--confirm-restore` is set. Ledger `role=incumbent restore` is not an upload order. Do not infer restore from `champion-lineage.json` or an old table row. Restore of any pack over the current latest-two still needs that explicit name.

## After Upload

- [ ] Record submission ID, artifact ID, commit/tag, BUILD_ID, canonical package SHA-256, behavior fingerprint, upload time, role, and latest-two snapshot in `docs/SUBMISSIONS.md` and the artifact registry.
- [ ] Convert the CLI `date` from UTC before judging elapsed time (Asia/Shanghai = UTC+8). Wait at least 2 hours and enough public matches. Do not rotate on minute-scale movement. A first public loss does not lock the publicScore; later wins can still raise Bradley-Terry. An early spike also does not authorize rotation.
