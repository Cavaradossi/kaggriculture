# Submission Checklist

This is a timeless, per-upload checklist. Start with every item unchecked; prior
results, submission IDs, scores, hashes, and limits do not satisfy a current run.

## Candidate Evidence

- [ ] The card is `PRODUCTION_CANDIDATE`, its unique behavioral change is recorded, and all preregistered train/validation/holdout gates passed without retuning.
- [ ] The candidate is `STRICTLY_BETTER` against every required frozen control; crash, illegal-action, timeout, disaster, and preregistered tail-risk gates pass.
- [ ] A fixed-probe action trace differs from every prior submission lineage intended as a control, and its behavior fingerprint is recorded.

## Release Verification

- [ ] `.venv/bin/python -m pytest -q` passes for the current clean commit.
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
- [ ] Output campaign state `UPLOADED_WAITING_CONVERGENCE`, then stop development and polling until the preregistered multi-hour convergence window has elapsed.

`NO_QUALIFIED_CHALLENGER` is not an upload-checklist result. It is valid only when
the campaign budget is exhausted or all admissible routes are evidence-blocked and
no candidate passed this checklist. It must never be used to justify uploading an
old, behavior-equivalent, or failed artifact.
