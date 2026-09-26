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
- [ ] The candidate is `STRICTLY_BETTER` under the preregistered W/D/L promotion gates against every required frozen promotion control and passes the protection gates on diverse executable examiners. Local cash improvement, non-inferiority during capability reproduction, a saturated public screen, or a historical `STRICTLY_BETTER` result against a different control does not satisfy this item. Crash, illegal-action, timeout, disaster, and preregistered tail-risk gates pass.
- [ ] Candidate/control source, package and payload hashes, lineage/payload/behavior families, engine version/source hash, seeds/seats, splits and external provenance are frozen in the card. Required missing opponents block the gate; an optional CI skip is not an experiment result. Panel refreshes belong to a new card and preserve historical panels.
- [ ] A fixed-probe action trace differs from the prior submission lineages used for duplicate checking, and its behavior fingerprint is recorded in `fingerprint_v1` grammar, produced by `tools/fingerprint_v1.py` as `fingerprint_v1:<16hex>:<16hex>`. Compare the same probe inputs and digest definition; different source hashes, seeds, opponents or summary formats do not by themselves prove a behavior difference. `tools/submission_guard.py` treats only v1-grammar values as comparable and reads `behavior_fingerprint_v1` for rows whose original probe predates that tool; a probe in any other format is a recorded blind spot, not evidence of a difference.

## Release Verification

Run each command below with the project virtualenv interpreter: activate it first
(`source .venv/bin/activate` on POSIX, `.venv\Scripts\activate` on Windows), because the bare
`python` these lines assume is not the system one.

- [ ] `python -m pytest -q` passes the default fast/integration set.
- [ ] `python -m pytest -q -m release` passes the explicit release set.
- [ ] `python tools/boundary_scan.py` passes.
- [ ] `python tools/smoke720.py` completes 720 turns with no crash or illegal action.
- [ ] `python tools/print_build_id.py` records the current clean BUILD_ID.
- [ ] `python tools/package.py` creates `sub.tar.gz`, passes the empty-directory smoke, and prints its canonical SHA-256.

These default commands exercise root production. When uploading an isolated file
agent, additionally verify the actual candidate archive through the Kaggle loader,
its required sidecars, runtime and package checks. Root production passing release
tests is not evidence that a different uploaded archive passed them. Record fast
and release results separately; the default pytest selection excludes release.

## Online And Duplicate Safety

- [ ] Query current Kaggle submission limits and latest-two state; do not infer either from repository prose.
- [ ] For every `PRODUCTION_CANDIDATE`, record separate `mechanism_control` and `promotion_control` roles, following `TESTING.md §1.2`. Identify the strongest recoverable package currently in latest-two from relevant evidence, verify its source/package identity, and pass the preregistered direct paired H2H gate. A version label or dynamic publicScore does not establish the strongest package; if the two in-slot packages cannot be ranked, require both as frozen promotion controls. An older mechanism control or heterogeneous examiners cannot substitute. Missing, identity-mismatched or failing required evidence blocks upload.
- [ ] Update or audit `replay_catalog/submission_artifacts.json` against `docs/SUBMISSIONS.md` and locally retained packages.
- [ ] Run `tools/submission_guard.py` with the package, role, behavior fingerprint, current latest-two, and frozen incumbent identity; it returns `allowed: true`. That is not `kaggle submit`.
- [ ] For `challenger`, neither canonical package hash nor behavior fingerprint matches a prior artifact.
- [ ] For `incumbent_restore`, the operator names the registry `current_incumbent_artifact_id` in the same request; latest-two lacks that lineage; the package hash matches; the artifact is not `RETIRED_LEGACY`; `--confirm-restore` is set. Ledger `role=incumbent restore` is not an upload order. Do not infer restore from `champion-lineage.json` or an old table row. Restore of any pack over the current latest-two still needs that explicit name.

## After Upload

- [ ] Record submission ID, artifact ID, commit/tag, BUILD_ID, canonical package SHA-256, behavior fingerprint, upload time, role, and latest-two snapshot in `docs/SUBMISSIONS.md` and the artifact registry **as part of the upload action, not as session cleanup afterwards**. The guard deduplicates from the registry, so an upload without its row is invisible to every later duplicate check: measured on a real case, `tools/submission_guard.py` answered `allowed: true` for a package that had already been uploaded and held a scored slot, and returned `allowed: false` once the row existed.
- [ ] Convert the CLI `date` from UTC before judging elapsed time (Asia/Shanghai = UTC+8). Wait at least 2 hours and enough public matches. Do not rotate on minute-scale movement. A first public loss does not lock the publicScore; later wins can still raise Bradley-Terry. An early spike also does not authorize rotation.
- [ ] Re-read the two quantities the wait is about, with the commands that answer them without a download: `python tools/kaggle_cli.py competitions submissions <competition> --csv` for status and publicScore, and `python tools/sync_submission_replays.py <submission-id> --list-only` for public episode counts, states and games per hour. Record both readings with their capture times. `--list-only` reports `self_play_excluded: null` by design: the episodes endpoint names no teams, so self-play exclusion needs the two-seat fields inside raw replays and must be stated as open, never assumed. The half that needs raw bytes is answerable too: pulling
the whole window for `56470272` cost 99 episodes, 3.26 GB and about 12 minutes and wrote
`replay_catalog/submissions/<submission-id>.json`, whose summary separates the single two-seat-ours
validation episode from the 98 games it rates — price that cost before promising the check for more
than one submission. Readings on a submission still generating episodes are mid-drift — measured on `56470272`, three reads in 91 minutes went 2349.5, 2365.1, 2348.7 — so no single number from this step is a result.
