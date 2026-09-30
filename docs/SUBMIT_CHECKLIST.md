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


## 默认打包路径不是在场字节（2026-09-30 量出，上传前必查）

根 `main.py`（`118f1ca60b4d`，258 行）与当前在槽提交 `56700358` 的载荷 `03165654e70b`（9,264 行）
是**两份不同的程序**，且默认那份在 64 簇里输 63 簇、每簇少 9,280 金币
（`src/agent/experiments/results/production_entry_versus_in_slot_20260930/edge_vs_in_slot.json`，`RESEARCH §4.124`）。
`tools/submission_guard.py` 验的是"包与登记是否自洽"，验不了"你想传的是哪份字节"，所以这一步只能人做：

1. **不要重建这份包。** 实测（2026-09-30T14:59Z）两条重建路都不通：
   `tools/package.py` 不带参数打的是根 `main.py`（就是上面量出 63/64 簇更弱的那份）；
   带 `--file-agent .research/oss_reproduce_20260921/payloads/03165654e70b.py` 会被它自己的入口检查拒：
   "The LAST callable bound in main.py must be the entry this package was measured through"
   （在槽载荷的入口是 `step1010_step1009_fixed_point_agent`，不是 `agent(observation, configuration)`）。
   `tools/package_candidate.py` 是 legacy Hungarian spec 专用，也不适用。
   ⇒ 要再传在槽血统，用**已有的那份包**（Kaggle 侧 ref `56700358`，或注册表登记的 restore 件），不要现打包。

2. **失败的重建会在磁盘上留下一个"看起来像包"的残缺归档。** 上面那条被拒的命令仍然写出了
   `sub_inslot.tar.gz`，里面**只有 `main.py`**，缺 `actions.json` 与 `LICENSE.txt`（运行时规则第 1 条要求三件都在）。
   ⇒ 任何上传前先列归档成员，再比载荷哈希；两件事一条命令做完（只读，不上传）：

   ```bash
   .venv/Scripts/python.exe -c "import sys,tarfile,hashlib; t=tarfile.open(sys.argv[1]); names=t.getnames();    n=[m for m in names if m.endswith('main.py')][0]; print('archive members:', names);    print('payload identity', n, hashlib.sha256(t.extractfile(n).read()).hexdigest()[:12])" <归档路径>
   ```

   期望输出两行：`archive members: ['actions.json', 'LICENSE.txt', 'main.py']`（三件齐）与
   `payload identity main.py 03165654e70b`（身份对在槽血统）。**任一不符就不要上传。**
   比的是包内 `main.py` 的字节哈希，不是 tar 的哈希（tar 哈希随时间戳变，比不出身份）。

3. 这一步之后才轮到既有的 guard／指纹／`--confirm-restore` 流程；顺序颠倒就等于让"自洽但传错"的包过关。
