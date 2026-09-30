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
- [ ] Order the registry write **after** the upload, never before. The guard deduplicates from `replay_catalog/submission_artifacts.json`, and `fingerprint_v1` only probes one passive opponent on two seeds, so two bytes that differ in real play can share a digest. If the scored in-slot package has no registry row and the challenger shares its blind digest, adding that row first makes the guard refuse a challenger that a paired reading separates. Upload, then write both rows. If the row already exists, take the collision to the operator **with** the paired cluster readings; never delete a row or edit a fingerprint to get past the guard.
- [ ] A rebuild is acceptable only when it reproduces the retained archive byte for byte: same archive sha256, same single-member list, same payload content hash. `--file-agent` plus `--expect-entry` has been observed to reproduce an already-uploaded archive exactly; a rebuild that differs in any of the three is a different package and must be measured as one.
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


## 默认打包路径打出来的不是在场的那份字节（上传前必查）

- 根 `main.py` 与在槽血统的载荷是**两份不同的程序**，而 `tools/package.py` 默认打前者；
  前者对后者在 64 簇里输 63 簇、每簇少约九千金币。带次、簇数、Wilson 区间与逐簇分布都在
  `docs/RESEARCH.md` 的判定段，`docs/CLOSED_AXES.md` 的行名是
  `DECIDED_DEFAULT_ENTRY_IS_FAR_WEAKER_THAN_THE_IN_SLOT_BYTE`。
- 重建是可行的，但**必须显式声明入口名**：`tools/package.py --file-agent <载荷> --expect-entry <入口名>`
  （Kaggle 取的是最后一个被绑定的可调用对象，与它叫什么名字无关；在槽血统的入口名不是 `agent`，
  所以缺省检查会拒）。载荷自己不带 `agent` 这个名字绑定时再加 `--declare-agent-name`。
- **失败的构建会在磁盘上留下一个"看起来像包"的残缺归档**：入口检查在写归档**之后**才跑，
  被拒的那次仍然写出了只含 `main.py` 的 tar，缺 `actions.json` 与 `LICENSE.txt`
  （运行时规则第 1 条要求三件都在）⇒ 构建失败后必须删掉那个文件，或至少先验成员再谈上传。
- 上传前用一条命令查两件事（只读，不上传）：归档成员三件齐；包内 `main.py` 的 sha256 前 12 位
  等于注册表里那条 artifact 登记的载荷身份。

  ```bash
  .venv/Scripts/python.exe -c "import sys,tarfile,hashlib; t=tarfile.open(sys.argv[1]); names=t.getnames();   n=[m for m in names if m.endswith('main.py')][0]; print('archive members:', names);   print('payload identity', n, hashlib.sha256(t.extractfile(n).read()).hexdigest()[:12])" <归档路径>
  ```

  期望：`archive members` 列出 `actions.json`、`LICENSE.txt`、`main.py` 三件；`payload identity` 的后 12 位
  与注册表登记的载荷身份逐字相同。**任一不符就不要上传。** 比的是包内 `main.py` 的字节哈希，
  不是 tar 的哈希（tar 哈希随时间戳变，比不出身份）。
- 这一步之后才轮到既有的 guard／指纹／`--confirm-restore` 流程；顺序颠倒就等于让"自洽但传错"的包过关。
- **指纹相同不等于行为相同。** `tools/fingerprint_v1.py` 的定义是"对 `"pass"` 对手、两个 seed、
实测过一次：两份内容哈希不同的载荷（`531a423a4318` 与 `03165654e70b`）拿到**同一个** `fingerprint_v1` digest，而它们在 64 簇镜像双座上被分开到配对得分 0.7188、Wilson 下界 0.5987（`RESEARCH §4.126`、`DECIDED_HARVEST_LEDGER_WINS_HEAD_TO_HEAD_ON_TWO_BANDS_EXAMINER_EDGE_UNRESOLVED`）。
原因是 v1 只对 `"pass"` 对手、两个 seed 探针 ⇒ 它证明的只是"这两局里没差别"，不是"行为等价"。
所以：指纹相同**不许**当作去重通过或不通过的理由；要判等价必须给配对读数（簇数＋胜平负＋Wilson），指纹碰撞一律**连读数一起交操作者**，不自行绕过守卫、也不自行判等价。
  取双方动作流做 sha256"，所以两份只在"面对真对手"或"季末"才分歧的字节会得到**逐字相同**的指纹，
  而它们在天梯上可以是 30 胜／15 平／3 负的关系。⇒ 指纹碰撞只能当作"这套探针分不开它们"，
  不能当作"行为等价"；去重据此拒绝一件时，**把冲突连同已有的对局读数一起交操作者裁定，不要绕过守卫**，
  也不要把它当成"这件是重复件"的证据写进台账。
