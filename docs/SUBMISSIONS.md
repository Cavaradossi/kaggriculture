# Kaggriculture Submission Ledger

本文只记录实际上传和基于已审计证据的 artifact 复盘。每个 Kaggle submission 必须有一行；相同策略重复上传仍单列，但复盘只写一次。动态 publicScore 必须带观察时间或标为“最终留存观测”，不能作为跨时间消融。

> **Owner**：发布与证据维护者。实际上传触发新增不可变台账行；新审计证据触发带时间的复盘补充；终评后冻结。当前状态索引只在 [RESEARCH.md](RESEARCH.md)，本文件不维护第二套活动卡或发布指令。
>
> **时态**：台账和复盘中的 `PENDING`、`WAITING`、latest-two、“安全锚”“下一次上传”等均限定在所附观察窗口。旧状态保留为历史，不是今天的状态或授权；今日状态/额度须经 `tools/kaggle_cli.py` 现查。旧分数无完整时间与 provenance 时不可引用。包级结果也不自动验证作者标注的每个机制。

| 查询 | 入口 |
|---|---|
| 某次上传与包身份 | §1，按 submission ID 检索；完整哈希由对应结构化证据核验 |
| 同策略重复上传及结果边界 | §3，按 Artifact ID 检索 |
| 可恢复性、restore 资格 | `replay_catalog/submission_artifacts.json` 与实际包核验；历史角色不构成资格 |
| 当前在槽、production、缺失审计 | [RESEARCH.md](RESEARCH.md)；根入口与隔离上传包分别识别 |
| 本地研究过程与负例 | [EXPERIMENT_HISTORY.md](EXPERIMENT_HISTORY.md)，不在此重复扩写 |

### 2026-09-26 Melon chassis with a population late takeover

`56575557` was uploaded by the operator at 2026-09-26T09:23:24Z from
`dist/sub-melon-chassis-population-late-takeover-isolated.tar.gz`. Re-hashing that archive on
2026-09-26T19:47Z gives package SHA-256
`d2a7eff6ebdfa8c66194da7922fd6ff0714a158b5f3d60f782b53ac8aad7c8e8`, which equals the registry field
`package_sha256` of `ART-OSS-MELON-CHASSIS-POPULATION-LATE-TAKEOVER-20260926`, so the archive on disk
is the package that was uploaded. Its member `main.py` is `d84bb60b0547...`, the same short hash card
54 ran its paired gate on.

**Shape.** The melon threshold-squeeze chassis (`goodpjw2008/kaggriculture-melon-threshold-squeeze-2749`,
chassis `3a6f9948ab10`) hands over to the population-robust economy agent
(`nihilisticneuralnet/kaggriculture-population-robust-economy`, donor `98df1455ad92`) at step 480.

**Local evidence before the upload.**
`src/agent/experiments/results/oss_melon_chassis_public_late_takeover_20260926/takeover_paired.json`:
128 games, 0 errors, 8 clusters per cell, both seats, composite margin median per cell.

| examiner | candidate | chassis alone | clusters won/lost | verdict |
|---|---:|---:|---|---|
| melon chassis `3a6f9948ab10` | `+2,099` | 0 | 7/1 | `MIXED` |
| ahmed v53 `20fe549dd457` | `-1,374` | `-4,382` | 1/7 | `LOSS` |
| shepherds-ledger `80b97ae30c0f` | `-2,256` | `-5,238` | 2/6 | `LOSS` |
| population donor `98df1455ad92` | `+19,858` | `+19,726` | 8/0 | `WIN` |

`g2_beats_every_examiner: false`, and the follow-up donor scan (48 games, five donors, `abb27e2`)
found no donor that beats v53, which is what closed the calendar-takeover lane. So this upload is an
observation challenger: ahead of its own chassis on three of four cells, behind two of the three
external examiners.

**Public reading, with its capture time.** At **2026-09-26T19:39:04Z** the read-only submission list
(`python tools/kaggle_cli.py competitions submissions --competition=kaggriculture`) reports `COMPLETE`
with publicScore **1400.4**, after 10.3 hours holding a slot. Every line we still hold the bytes for
reads higher: pipe18 `56445007` 2533.1, farmer-john `56426854` 2535.0, yummers `56426863` 2483.4,
big3 `56380573` 2352.3, v15 `56480046` 2347.6, v7m1-onto-pipe18 `56470272` 2221.7. Those are frozen
readings taken when each left latest-two, so they are not comparable with a live one across time, and
a public score is a dynamic external observation rather than a mechanism proof. The reading is written
because the ledger requires a timestamped observation, and it agrees with the local gate, which already
had this package losing to both of the two strongest examiners. The upload squeezed `56506970` out of
latest-two, so the pair now in the slots is `56575557` and `56506987`.

**Public readings taken at 2026-09-26T19:39Z-20:07Z, and the one they refuted.** The read-only list
(`python tools/kaggle_cli.py competitions submissions --competition=kaggriculture`) gave this submission
**1400.4**; `56506987` 1842.1; the package it displaced, `56506970`, 1923.0. Every package that had
already left latest-two read higher (2221.7 to 2535.0) and a first reading of those numbers says "our
in-slot pair is our weakest pair". That reading is invalid: a frozen score and a live score are not on
the same scale, and this submission's own 44 public games against real opponents, already in
`replay_catalog/submissions/56575557.json`, show **40 wins, 4 losses**, our mean final cash 110,043
against opponents' 90,264, a mean margin of +19,779 and a median of +11,191. A package winning 0.909
of its public games is not the weakest thing we hold; the 1400.4 is the rating still climbing
(60 episodes after 10.57 hours at 5.58 an hour, read with
`tools/sync_submission_replays.py 56575557 --list-only`). Limits at the same moment:
`competitions submission-limits kaggriculture` reports 1 used today, **4 remaining**, 69 lifetime.
Displacement confirmed by timestamp: `56506970`'s last episode ended 2026-09-26T09:18:47Z, four and a
half minutes before this upload. Top of the public board, first page only
(`replay_catalog/references/leaderboard-2026-09-26T2007Z.json`), spans 3073.0 down to 2825.2.

**The local paired matrix behind the slot choice, taken 2026-09-26T20:18Z-20:32Z.** Choosing which
two packages to leave in latest-two at the deadline has to rest on paired games between artifacts we
can actually upload; subtracting public scores read at different times is not that evidence, and the
paragraph above shows why. Driver: `.research/slot_matrix_20260927/round_robin_slot_matrix.py`
(one-off, deliberately not merged into `tools/`). Every edge, both controls and the reading are
registered with provenance in
`replay_catalog/references/56575557-slot-pair-local-matrix-20260926.json`.

Seven held, uploadable payloads were paired head to head. Round one: 7 packages x 21 edges x 8 seeds
x both seat orders = 336 games. Round two added the two arrivals that had not been in round one, the
09-26 refresh of `nb1-shepherds-ledger` and `nb3-population-robust-economy`, for 160 more games. The
seven bytes are the registry rows for submissions `56575557` (in-slot, referred to below as `the
in-slot package`), `56506987` (`nb2-2965-hybrid`), `56401279` (`v53-opening-signature`), `56445007`
(`pipe18`), `56480046` (`v15-market-stack`), `56470272` (`v7m1-onto-pipe18`) and `56506970`
(`nb1-shepherds-ledger`); the two added packages are loadable files we hold but have never uploaded.
Seed band `8700-8707`: proved free with `tools/check_seed_band_free.py --band 8700-8707 --strict`
against 224 registry copies plus every ref and every worktree, then appended to `do_not_reuse` in
`src/agent/experiments/prereg/seed_registry.json`. All 496 games ran 719 steps with 0 errors and 0
illegal states.

One observation on an edge is the mean cash difference at one seed across the two seat orders, and
**the two seat orders are not two observations**: 16 of 16 sampled (edge, seed) pairs gave
byte-identical cash for both assignments. Two drivers ran the same job list into one output file, and
all 335 repeated games agreed to the coin, which is the fourth independent cross-process determinism
check on this instrument.

**The same-bytes control runs first, because it decides which rows below may be cited at all.** Each
of two packages was copied under two file names and played against itself over 8 seeds. The in-slot
bytes read **+140.1 coins per cluster (se 199.6, only 2 of 8 clusters positive)** and the
`nb1-shepherds-ledger` bytes read **+113.8 (se 166.6)**. Neither passes, so the instrument's own noise
floor is about **±400 coins per cluster**, carrying a **+120..140 bias toward whichever file loads
first**. Anything under roughly 1,000 coins is a tendency, not a finding.

| Edge (A − B, coins per cluster) | Mean | SE | Same-sign clusters | Reading |
|---|---:|---:|---|---|
| in-slot package − `v15-market-stack` | +13,804 | 1,656 | 8/8 | decided (35x the control floor) |
| in-slot package − `nb2-2965-hybrid` | +13,220 | 2,252 | 8/8 | decided |
| in-slot package − `pipe18` | +13,032 | 2,159 | 8/8 | decided |
| in-slot package − `v7m1-onto-pipe18` | +11,659 | 1,896 | 8/8 | decided |
| in-slot package − `nb1-shepherds-ledger` | −6,092 | 2,421 | 3/8 | decided, against the in-slot package |
| in-slot package − 09-26 refresh of `nb1-shepherds-ledger` | −6,302 | 2,597 | 3/8 | decided, against the in-slot package |
| in-slot package − `v53-opening-signature` | −6,528 | 3,561 | 4/8 | not decided: 2x SE is 7,122 |
| `nb2-2965-hybrid` − `v53-opening-signature` | +906 | 306 | 7/8 | tendency only |
| `pipe18` − `v53-opening-signature` | +797 | 330 | 7/8 | tendency only |
| `nb2-2965-hybrid` − `pipe18` | +728 | 303 | 7/8 | tendency only |
| `nb1-shepherds-ledger` − 09-26 refresh of itself | −211 | 258 | 2/8 | no decided difference |
| the remaining 12 edges of round one | all inside ±540 | 158-566 | — | same size as the floor, no judgement |

The three "tendency only" rows survive the 500-coin resolution floor after the +140 load-order bias
is subtracted, but they are only 1.6-1.8 times the measured control floor, so they are reported as
tendencies and not as edges. And the refresh of `nb1-shepherds-ledger` has **not** been shown to be
stronger than the bytes we uploaded as `56506970`: the point estimate favours the refresh by 211
coins per cluster, which is inside the floor.

Two structural facts have to be said together with the table:

- **`v15-market-stack` and `nb3-population-robust-economy` are one behaviour body.** Across 11 matched
  (opponent, seed) games their cash came out identical, although the two loadable files have different
  bytes. The seven packages are six behaviours, and the 09-21 dedup instrument did not group this pair.
- **The cycle is real, and it lives at exactly this magnitude.** On this band the in-slot package beats
  `v15-market-stack` by 13,804, `nb1-shepherds-ledger` beats the in-slot package by 6,092, and
  `nb1-shepherds-ledger` versus `v15-market-stack` reads 12 coins apart, which is inside the floor. The
  closed triangle therefore rests on the older three-generation panel of 6,336 games (cards 50-51), which
  measured it with a decided edge on every side; this band alone shows two decided sides and one
  unresolved side, and the same shape appears in the public-notebook reports of a kernel winning 12/12 on
  one opponent and losing 0/12 to another. **So this section ranks nothing and fits no
  Bradley-Terry model.**

All this section can say responsibly about the slots is that among the bytes we hold, the only family
with a decided winning edge against the current in-slot package is `nb1-shepherds-ledger` — both its
09-24 bytes (`56506970`) and its 09-26 refresh. The other five lose to the in-slot package by
11,700-13,800 coins per cluster with 8/8 clusters the same sign. `nb1-shepherds-ledger` stopped
accumulating games only because it was pushed out of latest-two at 2026-09-26T09:18:47Z.

**A later reading, taken 2026-09-26T20:48Z, points the other way, and it is the one the score is made
of.** `python tools/submission_episode_snapshot.py` over eight submissions and
`python tools/live_slot_strength_panel.py` (both commands recorded in
`replay_catalog/references/live_slot_strength_panel_2026-09-26T2048Z.json`) rank our held packages by
the win rate each is holding over its last 40 public games. Under rating-based matchmaking that
statistic measures the gap between a package's score and the strength the field accepts, so above 0.5
means its score is still climbing:

| Submission | Package | Score | Last-40 win rate | SE | Median margin | Whole-life | Still playing |
|---|---|---:|---:|---:|---:|---:|---|
| `56575557` | in-slot package | 1415.7 | **0.800** | 0.063 | +7,609 | 0.836 | yes, climbing |
| `56401279` | `v53-opening-signature` | 2306.6 | 0.688 | 0.073 | +493 | 0.817 | no, frozen |
| `56480046` | `v15-market-stack` | 2347.6 | 0.550 | 0.079 | +9 | 0.684 | no, frozen |
| `56470272` | `v7m1-onto-pipe18` | 2221.7 | 0.400 | 0.077 | −72 | 0.495 | no, frozen |
| `56506970` | `nb1-shepherds-ledger` | 1923.0 | 0.338 | 0.075 | −64 | 0.419 | yes, falling |
| `56445007` | `pipe18` | 2533.1 | 0.287 | 0.072 | −217 | 0.486 | no, frozen |
| `56506987` | `nb2-2965-hybrid` | 1830.4 | 0.275 | 0.071 | −694 | 0.407 | yes, falling |
| `56445003` | `farmer-wheat` | 2369.0 | 0.237 | 0.067 | −214 | 0.503 | no, frozen |

Read as trajectories these are consistent with everything above, but read as a strength statement they
contradict the local matrix: `nb1-shepherds-ledger` holds a **decided +6,092 local edge** over the
in-slot package and yet wins only 0.338 of its games at a rating 500 points **above** it, while the
in-slot package wins 0.800 at a rating 500 points below. Two different opponent sets give opposite
answers, and only one of them is the set the official score is computed from.

**Precedence used here:** for a slot decision, the live reading outranks the local paired edge, because
the leaderboard score and the post-deadline tournament are both produced by the live matched pool. The
local matrix is the right instrument for checking our own code against a named opponent and for
attributing mechanisms; it is the wrong instrument for choosing which two packages to leave in the
slots. The sentence earlier in this section ("the only family with a decided winning edge against the
current in-slot package is `nb1-shepherds-ledger`") is therefore **not** an argument for putting
`nb1-shepherds-ledger` in a slot, and it should not be read as one; the pooled two-band reading below
additionally shows that sentence was wrong on its own terms.

The registry forecloses the alternatives anyway, as of this reading: `current_incumbent_artifact_id` is
`null` and every one of these rows carries `restore_eligible: false`, so no displaced package can be
restored under `AGENTS.md`'s restore clause; changing a slot requires a fresh upload of new code, and no
package we hold is both new and stronger than what is already in the slots.

**One band is not a measurement, and a second band took two of the numbers above back (21:19Z).** The
arrival screen registered a fresh band, `8720-8727`, and played it against four of the same held bodies,
so the internal edges that the table above measured on `8700-8707` now have sixteen clusters instead of
eight. The pooling script and its output are
`src/agent/experiments/results/oss_night_arrival_screen_20260927/{pool_two_bands.py,pooled_two_band.json}`
on branch `exp/win/oss-night-arrival-screen`; its per-band means reproduce the numbers in the table above
to the coin, which is the check that the two files describe the same games.

| Edge (A − B, coins per cluster) | 16-cluster mean | SE | Median | band 8700 | band 8720 | Reading |
|---|---:|---:|---:|---:|---:|---|
| in-slot package − `v15-market-stack` | +11,475 | 1,907 | +12,368 | +13,804 | +9,146 | decided |
| in-slot package − `nb1-shepherds-ledger` | −4,506 | 1,576 | **−1,098** | −6,092 | −2,919 | decided, tail-carried |
| in-slot package − `v53-opening-signature` | −4,427 | 1,926 | −1,594 | −6,528 | −2,327 | **decided, was not decided on one band** |
| `nb1-shepherds-ledger` − `v15-market-stack` | −614 | 315 | −520 | −12 | −1,216 | not decided |

Three consequences for how the table above may be used:

1. `v53-opening-signature` also holds a decided winning edge against the bytes currently in the slot, so
   the sentence "the only family with a decided winning edge is `nb1-shepherds-ledger`" was an artefact of
   a single band and is withdrawn.
2. The in-slot package's gap to `nb1-shepherds-ledger` is carried by a tail: mean −4,506 against median
   −1,098, and the two bands differ by 3,173 coins on the same edge. Its direction is reproducible, its
   size is not a level.
3. This is the second time the same instrument has over-claimed from one band of eight clusters. Card 47
   measured a byte-identical pair reading anywhere between −2,669 and −4,818 across six bands and closed
   by demanding a multi-band design before any 500-coin edge is priced; tonight's own numbers confirm the
   requirement rather than the earlier readings. **No single-band edge in this document should be quoted
   as a magnitude, only as a sign.**

**This section is not an upload instruction.** Re-uploading bytes we already shipped is not a
challenger path under the gates: the restore clause in `AGENTS.md` requires the operator to name the
registry `current_incumbent_artifact_id` in the same request, that field is `null`, and these rows carry
`restore_eligible: false`. Slot choice, uploads, tags and merges belong to the operator.

No `sub/` tag exists for this upload yet. Submission tags, slot changes and any merge are
operator-owned.

### 2026-09-24 Shepherds-Ledger and 2965 Hybrid observation challengers

Two isolated whole-package challengers were uploaded by the operator by hand on
2026-09-24 (archives written 08:14 and 08:17 Beijing). Neither was recorded at
the time and the sandbox cannot read the submission list, so the submission IDs
were read on **2026-09-26T19:39:04Z** from the read-only submission list: Shepherds-Ledger is `56506970` and 2965 Hybrid is `56506987`, both `COMPLETE` with publicScore `1923.0` and `1842.1`. This section records identity and evidence only.

| pipeline label | archive | archive SHA-256 | canonical SHA-256 | member `main.py` SHA-256 | fingerprint_v1 |
|---|---|---|---|---|---|
| nb1 Shepherds-Ledger | `dist/sub-nb1-shepherds-ledger-isolated.tar.gz` | `4bde11cd9d905a3968a3d2efa3a8b52ca03fac905c82b889301abd51ccf3f7ff` | `c5bfcda1f5adfccef8600257a9e67c30a0465915b93cc40be287f0a8f0ed9299` | `80b97ae30c0fd5ec8ef333c5dfd97ee363a0abff13c1a7481c6ae15d941994a7` | `fingerprint_v1:070fe31bbf1c38ce:93c8f446551f1742` |
| nb2 2965 Hybrid | `dist/sub-nb2-2965-hybrid-isolated.tar.gz` | `61e082f25ea467a863a626dd204872252aba8127768e542b7f0c2f45c64fe435` | `3d2bb1aad263d344ecefbcb6206239887526b8656e059b79df1588d52ae3a8fd` | `661d35ff851282875e9a1a1eb9d430b21198e338ba6d3e41a50acd20aaf6e137` | `fingerprint_v1:77a95640ba8e8576:c0c6c50ef8aede2c` |

**Upstream identity.** Shepherds-Ledger is `haideptry/the-shepherds-ledger-herd-safe-sovereign`,
ingest SHA-256 `8ca23c1b8622adb03b2bfddd084c7f767e43a38f016c57385d43ef33187ad0f4`
at 1,040,778 bytes, and re-running `tools.opponent_shelf.extract_notebook` on the
stored notebook reproduces that hash exactly. The member hash above is **not** the
extracted upstream file: the extraction declares no `__name__` for the final
callable, so the upload carries a local loader patch that appends
`agent.__name__ = "agent"`. That patch adds 69 bytes and rewrites CRLF to LF, which
is the whole difference from the ingest hash. 2965 Hybrid is
`haideptry/the-2965-master-hybrid-engine`, ingest SHA-256
`661d35ff851282875e9a1a1eb9d430b21198e338ba6d3e41a50acd20aaf6e137`, which the
extracted file still matches, so it needed no patch. The derived Shepherds-Ledger
build used for the upload is retained at
`.research/open_source/derived_for_upload/haideptry__the-shepherds-ledger-herd-safe-sovereign.agent_name_declared.py`.

**Local head-to-head results, and why they are not promotion.** Both packages were run against
`lynnsakurai/farmer-john-and-the-idle-seller` on 8 seed clusters and both returned
`7W/0D/1L`. The paired Wilson lower bound is `0.5291`; the two-sided sign test is
`p = 0.0703`; the dense paired cash delta is `+556.6` for Shepherds-Ledger and
`+545.4` for 2965 Hybrid, each with a 95% interval that contains zero
(`[-397, +1510]` and `[-403, +1493]`). So neither channel is significant alone, the
pass sits exactly on the n=8 threshold `paired >= 0.875`, and one further loss puts
it at `0.416` and fails. The two packages are also one behaviour family: their
per-seed deltas track to within 8-29 cash, so uploading both spends two of the two
tracked slots on one lineage. The anchor is additionally out of slot, and by the
repository rule an intra-family head-to-head can surface a candidate but cannot rank
one. Both are observations, not established strength.

**Guarded re-run against the in-slot packages (2026-09-24, complete).** With
`reload_on_reset` enabled and on 16 fresh seed clusters (6360-6375), neither uploaded
package beats either package that is currently in the slot, and the reference arm
explains why the earlier result looked favourable.

| candidate | opponent | W/D/L | paired | Wilson lower | mean delta | 95% interval |
|---|---|---|---|---|---|---|
| Shepherds-Ledger | `56470272` v7m1-onto-pipe18 | `10W/0D/6L` | 0.625 | `0.3864` | `-19.8` | `[-474.6, 435.0]` |
| Shepherds-Ledger | `56480046` v15-market-stack | `6W/0D/10L` | 0.375 | `0.1848` | `-341.9` | `[-790.2, 106.4]` |
| Shepherds-Ledger | pipe18 | `15W/0D/1L` | 0.938 | `0.7167` | `+298.8` | `[-60.2, 657.8]` |
| 2965 Hybrid | `56470272` v7m1-onto-pipe18 | `10W/0D/6L` | 0.625 | `0.3864` | `-93.9` | `[-506.8, 319.0]` |
| 2965 Hybrid | `56480046` v15-market-stack | `5W/0D/11L` | 0.312 | `0.1416` | `-431.2` | `[-847.7, -14.7]` |
| 2965 Hybrid | pipe18 | `13W/0D/3L` | 0.812 | `0.5699` | `+160.9` | `[-154.0, 475.8]` |
| farmer-john (reference) | `56470272` v7m1-onto-pipe18 | `6W/0D/10L` | 0.375 | `0.1848` | `-362.2` | `[-768.9, 44.5]` |
| farmer-john (reference) | `56480046` v15-market-stack | `1W/0D/15L` | 0.062 | `0.0111` | `-607.9` | `[-1099.0, -116.8]` |
| farmer-john (reference) | pipe18 | `0W/15D/1L` | 0.000 | `0.0000` | `-2.6` | `[-8.8, 3.6]` |

All four in-slot cells have a Wilson lower bound below `0.5`, so both uploads fail the
promotion gate against both in-slot packages; the 2965 Hybrid arm against v15 is worse
than that, with an interval entirely below zero. The reason the earlier `7W/0D/1L` looked
favourable is visible in the last row: the reference package farmer-john draws pipe18 on
15 of 16 seed clusters with a mean delta of `-2.6`, so it is behaviourally the pipe
chassis, and beating it therefore says nothing about beating another family. The earlier
result is withdrawn as support; the two uploads are observations only.

**Evidence boundary.** The first screen ran without `reload_on_reset` while both
packages lack a `reset_sessions` hook, so cross-game state could leak, and it used a
single out-of-slot anchor. Identity is established above; strength is not.

**Where the two uploads sit against the packages they displaced (2026-09-24).** A guarded
round robin on 16 fresh seed clusters, both seats, puts the candidates we hold in this
order, and every interval below excludes zero:

| A | B | W/D/L | Wilson lower | mean (A minus B) | 95% interval |
|---|---|---|---|---|---|
| v15-market-stack | v7m1-onto-pipe18 | `15W/0D/1L` | `0.7167` | `+849.1` | `[434.1, 1264.1]` |
| v15-market-stack | pipe18 | `14W/0D/2L` | `0.6398` | `+547.9` | `[182.8, 913.0]` |
| v7m1-onto-pipe18 | pipe18 | `14W/0D/2L` | `0.6398` | `+356.4` | `[38.5, 674.3]` |
| pipe18 | farmer-john-idle-seller | `5W/11D/0L` | `0.1416` | `+18.9` | `[-8.0, 45.8]` |

So `v15 > v7m1 > pipe18 ~ farmer-john`. The last row is eleven draws and no loss, so those
two are behaviourally the same package, which is the third independent confirmation that
the earlier anchor was the pipe chassis itself. Note that this order **inverts the public
score snapshot**, which ranked pipe18 above both v15 and v7m1; the pairwise result is the
one that matches how the final placement is scored. The uploaded pair is below the pair it
displaced, so a restore of v15 and v7m1 is the supported action.

### 2026-09-23 OSS-Direct v15 market stack

`harveyel/kaggriculture-v15-market-stack` was uploaded as an operator-authorized
observation challenger `56480046` at **2026-09-23T02:30:14.830000+00:00**.
The isolated package contains `main.py`, `LICENSE.txt`, and `NOTICE.txt`.
Canonical package SHA-256 is
`a143cc171e06939974a52b897e2d961d9fd1ced52aaf44002170001b06e7c634`;
the archive SHA-256 is
`61cf92fc00921f7610dce665beca64957e0f46eb8cc98cdcbbcd286edaa7a950`;
the fixed-probe behavior fingerprint is
`fingerprint_v1:95cbf82a6cde4065:75381939293fbd35`.
The source was screened at `7W/0D/1L` against both Pipe18 and Farmer Wheat on
8 seed clusters, with zero crashes. Heterogeneous protection was not completed,
so this upload is not a strict promotion claim, not an incumbent replacement,
and not evidence that v15 is globally strongest. At the upload-time CLI
observation the submission was `PENDING`, latest-two was
`{56480046, 56470272}`, and four submission slots remained.

| 查询 | 入口 |
|---|---|
| 某次上传与包身份 | §1，按 submission ID 检索；完整哈希由对应结构化证据核验 |
| 同策略重复上传及结果边界 | §3，按 Artifact ID 检索 |
| 可恢复性、restore 资格 | `replay_catalog/submission_artifacts.json` 与实际包核验；历史角色不构成资格 |
| 当前在槽、production、缺失审计 | [RESEARCH.md](RESEARCH.md)；根入口与隔离上传包分别识别 |
| 本地研究过程与负例 | [EXPERIMENT_HISTORY.md](EXPERIMENT_HISTORY.md)，不在此重复扩写 |

### 2026-09-22 OSS refresh: Farmer Wheat and Pipe18

- `56445003`: `lynnsakurai/farmer-john-and-the-wheat-seller`; uploaded
  `2026-09-21T22:54:28.387000+00:00`; package
  `dist/oss-refresh-20260922/farmer-wheat.tar.gz`; canonical v3
  `d690b7c82ec27632be22695dcc04dae77deed929ea2d0b3a42385436d6c766d4`;
  source/main SHA-256 `3abd40ee...9ceb5e`; behavior fingerprint
  `fingerprint_v1:569cdbb0fc2d7dd1:cb6e12d23e3e2591`; role `observation challenger`;
  license `UNVERIFIED_NO_LICENSE_CAPTURED`.
- `56445007`: `nathanjacob/kaggriculture-pipe-18-six-layers`; uploaded
  `2026-09-21T22:54:56.927000+00:00`; package
  `dist/oss-refresh-20260922/pipe18.tar.gz`; canonical v3
  `dca85cb116aa4cb7d7093e2a5cb9d19e3043f08b56053cb972abb764300fd478`;
  source/main SHA-256 `a4a563c6...20d7`; behavior fingerprint
  `fingerprint_v1:ce73bdd24de20e0b:0ad97762c07ac01a`; role `observation challenger`;
  license `UNVERIFIED_NO_LICENSE_CAPTURED`.
- At the `2026-09-21T22:56:17.8077747Z` CLI observation, both were `PENDING`;
  the in-slot controls were Farmer John `56426854` at `2541.1` and Yummers
  `56426863` at `2483.4`. Farmer Wheat screened `8W/0D/0L` seed clusters
  against each control (15W/0D/1L games, zero crashes). Pipe18 screened
  `7W/0D/1L` clusters against each (13W/0D/3L games, zero crashes; Wilson
  lower `0.5291`). These are observation screens, not a claim that Pipe18
  passed the strict promotion gate.
- Both packages are single-file captures and have no captured license sidecar.
  The upload preserves that caveat. The exact evidence and semantic-dedup
  decision are in `replay_catalog/references/oss-refresh-2026-09-22.json`.
- A follow-up CLI/episode observation at `2026-09-21T23:02:53.7802360Z` found
  one completed public episode plus one validation episode for each upload:
  Farmer Wheat `56445003` was `600.0`, Pipe18 `56445007` was `687.1`. These
  scores are one-public-game observations, not convergence evidence and do not
  rank either candidate against the older latest-two.
- **Live re-sample `2026-09-25T07:13Z`** (`kaggle competitions submissions -c kaggriculture -v`, source `replay_catalog/references/live-submissions-2026-09-25.json`): Pipe18 `56445007` converged to `COMPLETE` publicScore **2533.1**; Farmer Wheat `56445003` **2369.0**. The `687.1`/`PENDING` figures above were the single first-episode reads and are superseded. **Correction of record:** our highest live publicScore is Ahmed V45 `56266203` = **2703.5**, not Pipe18 (V42 2675.4 / V43 2649.1 / V44 2618.3 also rank above it), so Pipe18 is not "the strongest in the vault". PublicScore is dynamic Bradley-Terry and time-varying; out-of-slot readings freeze and must not be subtracted from in-slot ones to infer strength. Pipe18 remains a captured OSS reproduction (`nathanjacob/kaggriculture-pipe-18-six-layers`), an observation challenger that was already uploaded — re-uploading it is not a challenger action.

### 2026-09-28 上传 `56632891` 的身份更正与留存观测（读数带时刻）

**CLI 描述串写错了，包字节没错。** 上传时的 `-m` 文案是 `melon chassis + base-donor family takeover at step 192`，
而 `candidate-e9f4024bd018.tar.gz` 的 donor 是 **population**（`98df1455ad92`），不是基座：
`dist/candidate-e9f4024bd018.tar.gz` 只有 `main.py` 一个成员（1,006,745 B），
member SHA-256 `e9f4024bd0186561c194e64abacb309173c2f7a80ab9aa272eadb3a79ccec3cb`，
archive SHA-256 `ac0f20858fb184ea8f1136ae85e6423bb786ae0989979bd3779447704937d94d`，
canonical v1/v2/v3 `2939b35a…bc6d / 9bb445ed…4845 / 59c38bcb…8bb`，
行为指纹 `fingerprint_v1:fd965d2bbe8f2917:56283d19a3ec5de6`，
`tools/submission_guard.py --role challenger` 回 `allowed: true`（reason：new challenger package and behavior fingerprint）。
文案是我在交命令时写错的（把"population donor"写成"base-donor family"），**台账行按字节登记，不改写历史描述串**。

**本地依据（同字节，跑在上传之前）**：`src/agent/experiments/results/nb3-versus-held-powered/powered_edge.json`
（对在槽那支 513 簇中位 **+738.0**、se 362.1 ⇒ 过门，但 2SE＝724.2 只低 13.8 金币＝薄）；
`src/agent/experiments/results/nb3-versus-top-two-edges/last_two_edges.json`
（对 v53 **+664.0**、se 87.7、CI [+492,+836] 过门；对基座 **−86.0**、se 78.2、CI [−239,+67] 平手）；
`src/agent/experiments/results/base-ridge-head-gate/takeover_gate_band9800.json`
（对 melon 薄底盘 +3,152、population/v15 +15,920、pipe18 +19,116，16 簇全过门）；
时延 719 拍均值 1.65 ms／最差 180.4 ms＝actTimeout 的 18%／整局 1.18 s
（`src/agent/experiments/results/takeover-versus-slot-rival/candidate_latency.json`）。

**线上观测（现查命令：`python tools/kaggle_cli.py competitions submissions -c kaggriculture --csv`
＋ `python tools/submission_episode_snapshot.py --submission-id 56632891 … --out .scratch/snap_0849z.json`
＋ `python tools/live_slot_strength_panel.py --submissions … --snapshot … --min-public-games 20`）**：
08:49:56Z 读到 26 场公开局、last-held **0.769（se 0.083）**、中位差 **+8,290**、攒局 **16.7 场/小时**。
两条必须同时说的保留：① **0.769 是早期易局段的读数**——本仓 6 支包逐局实测每支第一段都在 0.77-0.95、
最后一段 0.28-0.71，中位差同步塌到 ≈0（`docs/CLOSED_AXES.md` 的"终身/早期胜率当强度"那一行，其证据指针是 `RESEARCH §6`），
所以现在还不能当强度；
② 16.7 场/小时是刚上线的速率：同一支仪器在 09-27 18:24Z 读到攒了 87 场的那支只有 **2.64 场/小时**、
434 场的那支 **4.83**；09-28 08:49Z 读到在槽两支 **2.21** 与 **4.52**、已停的 `56506970` **5.11**
（`replay_catalog/references/live_slot_strength_panel_20260927T182412Z.json` 与
`replay_catalog/references/live_slot_strength_panel_20260928T0849Z.json`）⇒ 早期速率会在几小时内掉一个数量级，
"越早上传攒越多"这句老结论仍然成立，但**窗口里有谁**只由截止时刻的最后两次提交决定（`docs/ROUTE.md` §4）。
**榜分口径**：这支当前 publicScore 1637.6 高于在槽那支 1458.2，但两者都远低于历史冻结读数（`56506970` 1923.0、
`56445007` 2533.1），而**冻结读数与活读数不可排强弱**——终评只看截止时刻最后两次提交，现在它们是
`56632891` 与 `56575557`，`56506987` 已被挤出且不再攒局。额度：`competitions submission-limits kaggriculture`
在 08:49Z 报 **numAllowedNow 4**、numTotal 70。

| 日期 | Kaggle ID | Artifact ID | 角色 | Git/tag | 包关系 | 最终留存观测 | 复盘状态 |
|---|---:|---|---|---|---|---|---|
| 2026-09-24 | `56506987` | `ART-OSS-NB2-2965-HYBRID` (unregistered) | observation challenger | 无本地 tag/捕获 | `sub-nb2-2965-hybrid-isolated.tar.gz`; OSS nb2 2965-hybrid isolated; canonical hash + behavior fingerprint **未本地恢复** | Uploaded **2026-09-24T00:21:16Z**; live publicScore **2148.6** COMPLETE（现读 `2026-09-25T07:13Z`，见 `replay_catalog/references/live-submissions-2026-09-25.json`）；现役 latest-two 之一 | `UNREGISTERED_POSTHOC` — 行由线上 CLI 重采补记，非事后补造预注册；身份字段缺失，**不得据此 restore/promotion** |
| 2026-09-24 | `56506970` | `ART-OSS-NB1-SHEPHERDS-LEDGER` (unregistered) | observation challenger | 无本地 tag/捕获 | `sub-nb1-shepherds-ledger-isolated.tar.gz`; OSS nb1 shepherds-ledger isolated; canonical hash + behavior fingerprint **未本地恢复** | Uploaded **2026-09-24T00:20:27Z**; live publicScore **2125.2** COMPLETE（现读同上）；现役 latest-two 之一 | `UNREGISTERED_POSTHOC` — 行由线上 CLI 重采补记；身份字段缺失，**不得据此 restore/promotion** |
| 2026-09-22 | `56445003` | `ART-OSS-FARMER-WHEAT-20260922` | observation challenger | `sub/2026-09-22-farmer-wheat-56445003` | `lynnsakurai/farmer-john-and-the-wheat-seller`; single-file capture; new canonical package and fixed-probe behavior fingerprint | Uploaded **2026-09-21T22:54:28.387000+00:00**; `PENDING` at **2026-09-21T22:56:17.8077747Z**; latest-two then `{56426854, 56426863}`; remaining one slot | `UPLOADED_WAITING_PUBLIC`; strict promotion was not claimed |
| 2026-09-22 | `56445007` | `ART-OSS-PIPE18-20260922` | observation challenger | `sub/2026-09-22-pipe18-56445007` | `nathanjacob/kaggriculture-pipe-18-six-layers`; single-file capture; new canonical package and fixed-probe behavior fingerprint | Uploaded **2026-09-21T22:54:56.927000+00:00**; `PENDING` at **2026-09-21T22:56:17.8077747Z**; latest-two then `{56426854, 56426863}`; remaining one slot | `UPLOADED_WAITING_PUBLIC`; 7/8 cluster screen is non-inferiority/observation evidence, not strict promotion |
| 2026-09-22 | `56470272` | `ART-SELF-V7M1-ONTO-PIPE18-20260922` | observation challenger, self-developed increment on an OSS parent | `sub/2026-09-22-v7m1-onto-pipe18-56470272` (commit `f016851`) | reactive-v7 market microstructure (`advance_sales` -> front-load) ported onto the pipe18 parent; single-file package; canonical `2c84e108...60935` re-derived from the retained tarball and matching the hash the submission description itself quotes; package `24913484...e4fb`; `fingerprint_v1:4bb83cf2...:97a66f02...` differs from the pipe18 parent's `fingerprint_v1:ce73bdd2...:0ad97762...`, so this is not a behavior-equivalent capture | Uploaded **2026-09-22T17:11:14.837000+00:00**; `COMPLETE` with publicScore **2349.5** at **2026-09-22T21:02:34Z**; it displaced `56445003` and the scored window is now `{56470272, 56445007}`; team displays the higher of the two, **2576.7**, rank **480** | **This row was written at 21:05Z, four hours after the upload**: the tagged commit carried the tag but no artifact row and no ledger row, so a scored slot was held by an upload the register did not describe. Not a strict promotion claim; the port's own gate reported its magnitude below the pre-registered floor. Unmerged `7fbd9d7` registers the same upload under a second id with a 17:20Z single-game reading; merge time must keep one row. |

### 2026-09-22T21:02Z slot reading, replacing the 15:13Z note above

- Live `latest-two` is `{56470272, 56445007}` (`tools/kaggle_cli.run_kaggle('competitions','submissions','kaggriculture','--csv')`, both `COMPLETE`); the pair recorded at 15:13Z `{56445007, 56445003}` is superseded, and `replay_catalog/submission_artifacts.json` now carries the refreshed anchor fields with this timestamp.
- Only one of the two slot occupants is above the other: the self-developed port scores **2349.5** while its OSS parent scores **2576.7**, so the slot's value is currently carried by the parent lineage, not by our increment. That is an observation, not a rotation decision; the two-hour and public-window rules still apply and daily rotation is forbidden.
- Team display **2576.7** at rank **480** of 9491 rows, leader `DSM` **3120.6** (submitted 15:54Z) at the same moment; gap **543.9** points, a dynamic reading, not a mechanism.
- Recoverability of both occupants was measured and recorded in `replay_catalog/references/artifact-recoverability-2026-09-22T2105Z.json`: both rebuild byte-for-byte from tarballs retained in the gitignored `dist/`, and **neither** rebuilds from a clone. The six fixture-backed rows are the ones whose bytes are both tracked and equal to the register, which is why naming a clone-reproducible incumbent is still an operator decision rather than a mechanical step.
- **Episode counts behind the "not converged" sentence, read 2026-09-22T22:23Z** (`replay_catalog/references/episode-window-2026-09-22T2223Z.json`): the self-developed port has 83 public games in 4.9 hours, about 16.8 an hour, while its parent lineage has 160 in 23.3 hours, about 6.9. All episodes are COMPLETED, so neither occupant is converged and neither rate is a final-evaluation quantity - the official pass scores episodes generated after the 09-30 deadline, so nothing here authorises rotation. The displaced `56445003` stopped pairing at 16:59:28Z, which is the mechanism behind score freezing after displacement; one more publicScore read is still needed before "frozen" may be stated as measured. Self-play exclusion is not covered: the episodes endpoint names no teams, and the two-seat team fields live in raw replays that would cost about 2 GB to pull, so it stays open rather than assumed.
- **22:34Z re-read: a displaced `publicScore` does hold still, and an in-slot one does not.** Same endpoint, one pass over four submissions (`replay_catalog/references/live-slot-state-2026-09-22T2234Z.json`). Out of the window: `56445003` read 2369.0 at both 21:45Z and 22:34Z, having generated no episode since 16:59:28Z, and `56401279` (V53) read 2306.6 at 15:13Z, 21:45Z and 22:34Z. In the window: the self-developed port moved 2365.1 → **2348.7** and its pipe18 parent 2582.2 → **2583.8** in the same interval. So the sentence the previous bullet had to leave as an assumption — a displaced score freezes — is now an observation, and the safety-slot value of an out-of-window artifact is its last read rather than a moving target. What stays inference is *why*: repeated point readings on two lineages cannot separate "Bradley-Terry is re-estimated only as episodes land" from "a displaced submission simply stops contributing episodes". The port's own drift is non-monotonic (2349.5 → 2365.1 → 2348.7), which is the second reason not to read any single number here as a result.
- **01:18Z continuation of those two readings** (`replay_catalog/references/live-slot-state-2026-09-23T0118Z.json`). In the window: the port 2348.7 -> **2325.2** and its parent 2583.8 -> **2552.7**, so the last three intervals gave 2365.1/2582.2, 2348.7/2583.8, 2325.2/2552.7 - both fell together and the gap held near 220-235 points. Episode generation continues (96 public games in 7.91 h, 12.14 an hour, last ending 01:11:08Z), so the port is still mid-drift and its rate has decayed from 16.4. Out of the window all four lineages held their previous values exactly: farmer-wheat 2369.0 for a third read, V53 2306.6 for a fourth across 10 hours, yummers 2483.4 and farmer-john 2535.0. Displaced stability therefore repeats on four lineages rather than two, which is still not a mechanism proof. Two limits stated plainly: the port's deficit to its own parent is a public reading over a drifting opponent pool, not counterfactual value, so it neither promotes nor demotes the increment; and `submission-limits` reported `numTotal` 65 where 21:02Z read 64 while the newest list row is still the 17:11:14Z upload - an unexplained counter that must be re-read before any upload rather than reused.
- **Self-play exclusion is now measured for `56470272` rather than assumed** (09-23 01:56Z, evidence `replay_catalog/submissions/56470272.json`, built by `python tools/sync_submission_replays.py 56470272` at 99 episodes, 3.26 GB, about 12 minutes). Exactly one episode in the window carries both seats under our aliases, and the API types that one `EPISODE_TYPE_VALIDATION` — the single self-pairing Kaggle runs per submission — and the manifest excludes it from the rated set by construction rather than by a later filter. The 98 rated public games read **58 wins, 4 ties, 36 losses**: win rate 0.5918 with a 95 % interval of [0.495, 0.689], reward margin median +105, p10 −1,339, p90 +7,266, worst −8,354, best +83,253. So the sample is still consistent with a coin flip at its lower bound, the wins are narrow, and the right tail is long — this is our own distribution against a live pool, not a control comparison and not promotion evidence, and it changes nothing about the slot. The pipe18 parent was deliberately not pulled (160 more episodes, about 4 GB, against 31 GB free), so its self-play status stays open; any citation of the 0.59 figure has to carry that limit as well as the interval.
- **Both halves of discipline item 9 are now one command each, and one of them was broken.** `python tools/sync_submission_replays.py <submission-id> --list-only` prints the episode window (counts by type and state, span, public games per hour) and downloads nothing; previously the only way to ask that question was to run the full sync, which refuses to run without ~22 MB per missing episode. `python tools/kaggle_cli.py <kaggle arguments...>` used to exit 0 printing nothing at all, because the module defined helpers but no entry point — a read-only query and an unusable command looked identical in the terminal, and the first 22:34Z attempt produced an empty CSV that read as "no submissions". Both are covered by t0 contract tests now, including a subprocess check that the script boundary itself answers.
- **The register is what the guard dedups against, so the missing row was an active hazard, not a filing gap.** One command, the fail-closed submission guard run against the retained `56470272` tarball as if it were a new challenger: against the register before this section it returned `allowed: true`, `"new challenger package and behavior fingerprint"`, for a package that had already been uploaded and held a scored slot; after the row below was written the same command returns `allowed: false`, `"exact package was already submitted"`. Restore stays refused independently of this: `--role incumbent_restore` exits 2 with `"restore requires registry current_incumbent_artifact_id"`, which is still `null`.
- **A measured weakness in the equivalence gate, and its correction.** `tools/submission_guard.py` compares behavior fingerprints, but only in `fingerprint_v1` grammar, and its `behavior_dedup_blind_spot_artifact_ids` list reported **17** artifacts. That list is built from rows which have a fingerprint string at all, so it silently omitted the **7** rows carrying none: the true measurement was **24 of 28 rows uncomparable**. `tools/register_fingerprint_v1_backfill.py` then recomputed the probe from the retained package bytes for the **22** rows whose packages are still on disk (two probe episodes each, pinned env, `[candidate, pass]`, seeds 424242/777001), recording the value in a new `behavior_fingerprint_v1` field and leaving each row's legacy attestation untouched; **6** lineages have no bytes anywhere and stay permanently uncomparable. `tools/submission_guard.py` now compares a challenger against whichever field holds a v1-grammar value, and reports blind spots as rows with no comparable value in either, so the recomputed data actually participates in the gate instead of sitting inertly in the register. Two of the recomputed values reproduce fingerprints an earlier session recorded independently (`ART-OSS-V53-OPENING-SIGNATURE-20260921` `60ae5b4bbd8b85ed`, `ART-OSS-V50-EARLY-YARN-20260920` `4ce49a4b614e4ffb`), which is the probe's own reproducibility check. Per-row evidence: `replay_catalog/references/fingerprint-v1-backfill-2026-09-22T2130Z.json`.

## 1. 上传台账

### 2026-09-21T22:54Z 至 2026-09-26T09:23Z：七次上传的总表行（2026-09-27T03:47Z 补登）

§1 的总表在此前最后一行是 2026-09-21T11:07Z 那两支；此后七次上传（含当下在槽的两支）没有总表行，包身份只在
`replay_catalog/submission_artifacts.json` 和本文件上方的身份小节里。下表逐行由 registry 字段与 `git tag`
生成（哈希取 registry 字段的短形式，不做手抄），publicScore 一列一律带采集时刻；`COMPLETE` 状态同样来自
那条只读命令，不是推断。

| 日期 | Kaggle ID | Artifact ID | 角色 | Git/tag | 包关系 | 最终留存观测 | 复盘状态 |
|---|---:|---|---|---|---|---|---|
| 2026-09-21 | `56445003` | `ART-OSS-FARMER-WHEAT-20260922` | observation challenger | `sub/2026-09-22-farmer-wheat-56445003` | lynnsakurai/farmer-john-and-the-wheat-seller；package `9db6046a...f7a03bb2`；canonical `d690b7c8...d6c766d4`；fingerprint_v1:569cdbb0fc2d7dd1:cb6e12d23e3e2591 | 上传 **2026-09-21T22:54:28Z**；2026-09-26T19:39:04+00:00 读到 `status=COMPLETE`、publicScore **2369.0**（读数带时刻，命令见 `latest_public_observation.source`） | 行为与 `56445007` 同一件（11 _draw_0_loss 对 farmer-john），已被 `56470272` 挤出 latest-two |
| 2026-09-21 | `56445007` | `ART-OSS-PIPE18-20260922` | observation challenger | `sub/2026-09-22-pipe18-56445007` | nathanjacob/kaggriculture-pipe-18-six-layers；package `c4058314...45ce6210`；canonical `dca85cb1...300fd478`；fingerprint_v1:ce73bdd24de20e0b:0ad97762c07ac01a | 上传 **2026-09-21T22:54:56Z**；2026-09-26T19:39:04+00:00 读到 `status=COMPLETE`、publicScore **2533.1**（读数带时刻，命令见 `latest_public_observation.source`） | observation challenger；冻结读数不可跨时刻相减 |
| 2026-09-22 | `56470272` | `ART-SELF-V7M1-ONTO-PIPE18-20260922` | self-developed increment on an OSS parent | `sub/2026-09-22-v7m1-onto-pipe18-56470272` | 见该 artifact 的 identity 小节；package `24913484...d6bae4fb`；canonical `2c84e108...d3f60935`；fingerprint_v1:4bb83cf2828b6095:97a66f02235f1fa3 | 上传 **2026-09-22T17:11:14Z**；2026-09-26T19:39:04+00:00 读到 `status=COMPLETE`、publicScore **2221.7**（读数带时刻，命令见 `latest_public_observation.source`） | 自身门禁报出量级低于预注册地板，非严格 promotion |
| 2026-09-23 | `56480046` | `ART-OSS-V15-MARKET-STACK-20260923` | observation challenger | `sub/2026-09-23-v15-market-stack-56480046` | harveyel/kaggriculture-v15-market-stack；package `61cf92fc...daa7a950`；canonical `a143cc17...06e7c634`；fingerprint_v1:95cbf82a6cde4065:75381939293fbd35 | 上传 **2026-09-23T02:30:14Z**；2026-09-26T19:39:04+00:00 读到 `status=COMPLETE`、publicScore **2347.6**（读数带时刻，命令见 `latest_public_observation.source`） | observation challenger；16 簇配对把它排在 pipe18 之上 |
| 2026-09-24 | `56506970` | `ART-OSS-NB1-SHEPHERDS-LEDGER-20260924` | observation challenger | 无 `sub/` tag（tag 归操作者） | haideptry/the-shepherds-ledger-herd-safe-sovereign；member `main.py` `80b97ae3...941994a7`；package `4bde11cd...ccf3f7ff`；canonical `c5bfcda1...f0ed9299`；fingerprint_v1:070fe31bbf1c38ce:93c8f446551f1742 | 上传 **2026-09-24T00:20:27Z**；2026-09-26T19:39:04+00:00 读到 `status=COMPLETE`、publicScore **1923.0**（读数带时刻，命令见 `latest_public_observation.source`） | observation challenger；被 `56575557` 挤出 latest-two 后攒局归零 |
| 2026-09-24 | `56506987` | `ART-OSS-NB2-2965-HYBRID-20260924` | observation challenger | 无 `sub/` tag（tag 归操作者） | haideptry/the-2965-master-hybrid-engine；member `main.py` `661d35ff...aaf6e137`；package `61e082f2...c64fe435`；canonical `3d2bb1aa...2ae3a8fd`；fingerprint_v1:77a95640ba8e8576:c0c6c50ef8aede2c | 上传 **2026-09-24T00:21:16Z**；2026-09-26T19:39:04+00:00 读到 `status=COMPLETE`、publicScore **1842.1**（读数带时刻，命令见 `latest_public_observation.source`） | observation challenger；在槽 |
| 2026-09-26 | `56575557` | `ART-OSS-MELON-CHASSIS-POPULATION-LATE-TAKEOVER-20260926` | observation challenger | 无 `sub/` tag（tag 归操作者） | composed: goodpjw2008/kaggriculture-melon-threshold-squeeze-2749 + nihilisticneuralnet/kaggriculture-population-robust-economy；member `main.py` `d84bb60b...d4511d6c`；package `d2a7eff6...aad7c8e8`；canonical `cf049678...1f1c40a0`；fingerprint_v1:09a9e72fbc7cb743:b9fdbf95fe5a4aba | 上传 **2026-09-26T09:23:24Z**；2026-09-26T19:39:04+00:00 读到 `status=COMPLETE`、publicScore **1400.4**（读数带时刻，命令见 `latest_public_observation.source`） | 第54卡产物：四格里只赢 population donor 一格，对 v53 与 shepherds-ledger 分别 1W/7L、2W/6L，`g2_beats_every_examiner=false` ⇒ 观察性 challenger，不是晋级主张 |
| 2026-09-28 | `56632891` | `ART-OSS-MELON-CHASSIS-POPULATION-STEP-192-TAKEOVER-20260928` | self-developed composition on frozen OSS parents (whole-package late handover) | 无 `sub/` tag（tag 归操作者） | composed: goodpjw2008/kaggriculture-melon-threshold-squeeze 底盘 `a46d3f67db60` ＋ haideptry/the-shepherds-ledger-population-robust-economy `98df1455ad92` 在第 192 拍接管；member `main.py` `e9f4024bd018...9ccec3cb`（1,006,745 B）；package `ac0f20858fb1...4937d94d`；canonical v3 `59c38bcb951d...576a8bb`；fingerprint_v1:fd965d2bbe8f2917:56283d19a3ec5de6 | 上传 **2026-09-28T07:12:36.887Z**；2026-09-28T08:49:56Z 现查 `status=COMPLETE`、publicScore **1637.6**、26 场公开局、last-held 胜率 **0.769（se 0.083）**、中位差 **+8,290**、攒局 16.7 场/小时（命令与产物见下） | observation challenger；**把 `56506987` 挤出 latest-two**，现窗口＝`56632891`＋`56575557`
| 2026-09-28 | `56642868` | `ART-OSS-SHEPHERDS-BASE-VALVE-CLOSED-20260928` | observation challenger（基座上只改一行常数） | 无 `sub/` tag（tag 归操作者） | member `main.py` `75fa1c89dde488a9…3580ea5` ＝ 基座 `80b97ae30c0f` 加一行 `V9_RACEGATE_MARGIN = -1000`；package `e127282ac23d0c9b…89d2f549`；canonical v1 `8bfd4008f0008808…`／v2 `92ff064d34dce0a2…`／v3 `f52d6f4482f63a18…6a6c05d2`；`fingerprint_v1:0b835113c3742e42:e96dcfcf73712276`；归档成员只有 `main.py` 一个（无 `actions.json`、无 `LICENSE.txt`） | 上传 2026-09-28T13:55:19.533Z；2026-09-28T18:47:17Z 现读 publicScore 1605.3、68 场公开局、held 胜率 0.600（se 0.077）、中位差 +382、攒局 15.8 场/时、在升（读数是机器本地件 `replay_catalog/references/live_slot_strength_panel_2026-09-28T1847Z.json`，引用前按 `docs/HANDOVER.md` §2 现跑一遍）；本地边：对基座 −17／−54 两带次打平、对 `56632891` 的本体 +853（se 73.1、513 簇）、对 v53 本体 +966（se 50.8、513 簇）、对 melon 薄底盘 +3,974（16 簇），pipe18 与 population 未分辨 | observation challenger；上传后与 `56646184` 一起构成终评 latest-two 窗口；判定见 `docs/RESEARCH.md` §4.35／§4.36 |
| 2026-09-28 | `56646184` | `ART-OSS-V53-OPENING-SIGNATURE-20260921`（与 `56401279` 同一件字节，评审复用该行） | exact resubmit（不是 challenger） | 无 `sub/` tag；建议名 `sub/2026-09-28-oss-v53-opening-signature-56646184` | package `a4ccafb698b3ce5d…c473c399`、canonical v3 `690e61d5353bae31…c1c3f5f`、`fingerprint_v1:60ae5b4bbd8b85ed:bea55e1dcdac850b` —— 三个值与 2026-09-20 那行逐位相同，本轮从 `dist/oss-v53-opening-signature-20260921.tar.gz` 重算；归档成员只有 `main.py` | 上传 2026-09-28T16:03:02.173Z（CLI 描述写作 reupdate）；2026-09-28T18:47:17Z 现读 publicScore 1543.5、40 场、held 胜率 0.675（se 0.074）、中位差 +658、15.1 场/时、在升；20:33Z 列表再读 1522.7，与另一槽 1620.2 取较大＝队分 1620.2 | 这次重传把 `56632891` 挤出 latest-two（该支冻结在 1726.5 且不再攒局）。**传与不传、槽里留谁归操作者**；本行只记已发生的事实与身份 |
| 2026-09-29 | `56662072` | `ART-SELF-V9-3-IG-AGENT-ONTO-V39-20260929` | observation challenger（该字节第一次上线） | 无 `sub/` tag；建议名 `sub/2026-09-29-v9-3-ig-agent-56662072` | member `main.py` `36812d632b181fee…dd3582aa`、package `c98a1792fbb7a107…bd24dc77`、canonical v3 `5aba3cf0e37b945b…afb93cb`、`fingerprint_v1:8617f4b3df5e207d:71fa93bea5af8d6f`（按位置入口算的那一枚；同一字节按名字入口另有一枚，见 `docs/RESEARCH.md` §4.46 第 5 条）。归档字节建在工作树 `D:/project/kaggriculture-wt/v9-3-release-readiness`，`dist/` 不被跟踪 ⇒ 身份靠 member 哈希断言 | 上传 2026-09-29T04:03:58.587Z；04:26:53Z 现读 publicScore **703.6**，公开局不足 40 场 ⇒ **面板不给胜率读数**，按 AGENTS.md 至少等到 06:04Z 之后再判 | 这次上传把 `56642868`（关阀 `75fa1c89dde4`，04:26:53Z 现读 80 场 held 0.550、榜分 1607.1、窗口对窗口 **level**（held 0.550 对前一窗 0.650，差 −0.10、0.9 个 se））挤出 latest-two，展示队分从 1622.9 降到 1507.4。**这是已发生的事实登记，不是对它的判断**；**传与不传、槽里留谁、`restore_eligible`、`current_incumbent_artifact_id` 归操作者** |
| 2026-09-29 | `56681645` | `ART-CLAMP-SELLS-GUARDED-20260929` | self-developed variant of `56662072` | 无 `sub/` tag（tag 归操作者） | 与 v9-3 只差 2 块：`_SETTINGS` 中 `clamp_sells: False->True`（唯一行为改动）＋ 19 行 `release_agent` 异常兜底包装器；member `main.py` `3a7dd74daeae413c...`（495,004 B）；package `11029ee286fbab97...` | 上传 **2026-09-29T16:15:06Z**；2026-09-29T17:45Z 现查（`.venv/Scripts/python.exe tools/kaggle_cli.py competitions submissions -c kaggriculture --csv`）`status=COMPLETE`、publicScore **1640.1**（16:4xZ 那次读到 1325.4，是同一包的早期读数，不可与本次相减） | **判负后仍上传**：同一开关的候选 `e2401921cf69` 实测对 melon 基座 **-22,488（0/16，过 2×SE）**、对 nb3 **-1,042（2/14）** ⇒ 打开该机制是显著负效应；本次上传挤掉 `56646184`（v53-new）。17:40:55Z 被 `56683565` 挤出窗口 |
| 2026-09-29 | `56682503` | `ART-OSS-MELON-CHASSIS-POPULATION-STEP-192-TAKEOVER-20260928`（**exact resubmit**） | exact resubmit of `56632891` | 无 `sub/` tag（tag 归操作者） | 与 `56632891` 同字节：member `main.py` `e9f4024bd0186561...`（1,006,745 B）、package `ac0f20858fb184ea...` | 上传 **2026-09-29T16:52:44Z**；2026-09-29T17:45Z 现查 `status=COMPLETE`、publicScore **1611.4** | **它当初的上传依据已作废**：那条例外读数是 8 seed 带次 `9290-9297` 的 **+1,558（当时判成 STRICTLY_BETTER）**，而同一个比较在 **1,154 簇、三条独立带次**（`17800-18312`／`30000-30512`／`37000-37127`）上是 **−1,427／−1,311／−1,303**，e9f4 侧每簇胜率 **0.047（CI 0.022–0.098）** ⇒ 按 `docs/TESTING.md` §1.2 的三条外推判据（>2×SE＋逐局同号＋第二条带次复现）它一条都不满足，**不得用作换槽证据**。线上 0.643 与 v9-3 的 0.536 分属不同时刻与不同对手池，按红线一与红线四不得相减排序。**把 `56662072` 挤出 latest-two**，17:40:55Z 起被 `56683565` 挤回原字节 |
| 2026-09-29 | `56683565` | `ART-SELF-V9-3-IG-AGENT-ONTO-V39-20260929`（与 `56662072` 同一件字节，评审复用该行） | exact resubmit（不是 challenger） | 无 `sub/` tag；建议名 `sub/2026-09-29-v9-3-ig-agent-exact-resubmit-56683565` | `dist/candidate-v9-3-36812d632b18.tar.gz`；member `main.py` `36812d632b181fee…dd3582aa`、package `c98a1792fbb7a107…bd24dc77`、canonical v3 `5aba3cf0e37b945b…afb93cb` —— 三个值与 04:03:58Z 那行逐位相同 | 上传 **2026-09-29T17:40:55.183Z**；17:45Z 现查 `status=PENDING`、publicScore 空（不足 40 场 ⇒ 面板不给胜率读数） | 这次重传把 `56681645` 挤出 latest-two，窗口回到 `56683565`（v9-3）＋`56682503`（e9f4）。**它把 16:52Z 起被挤出窗口的现役最强字节放了回去**；§4.43 的四条 513 簇边里 v9-3 是唯一没有被过门判负的一支 ⇒ 现窗口里较强那条 bot 就是它。**传与不传、槽里留谁、`restore_eligible`、`current_incumbent_artifact_id` 归操作者**；本行登记时刻（17:45Z）现查额度＝今日已用 4、剩 1，UTC 00:00 重置（`.venv/Scripts/python.exe tools/kaggle_cli.py competitions submission-limits -c kaggriculture`） |

| 2026-09-30 | `56700358` | `ART-OSS-FIXED-POINT-STEP1010-20260930`（本行是这件字节在台账里的第一行身份） | 第68卡出货件＝`flexonafft/kaggriculture-multi-route-farming-agent` 与 `guruprasaathas111/game-theoretic-master-discrete-optimization` 的同一份整包（120 票／33 票，09-29 重跑） | 无 `sub/` tag；建议名 `sub/2026-09-30-fixed-point-step1010-56700358` | `dist/candidate-fixedpoint-03165654e70b.tar.gz` 650,796 B（sha256 `cb794edb91c9eec2f21235a38b07426958ec77974120a6dbf1e7b5f3675d419b`）；唯一成员 `main.py`，内容哈希前缀 `03165654e70b`；行为指纹 `fingerprint_v1:41dbd2fc638334de:00f0d8ad84d71333`；`submission_guard --role challenger` 判 `allowed: true`，不需要注册表行 | 上传 **2026-09-30T07:10:15.583Z**（操作者执行）；07:53Z 现查 `status=COMPLETE`、publicScore **1362.2**、今日额度已用 1／剩 4（`.venv/Scripts/python.exe tools/kaggle_cli.py competitions submissions -c kaggriculture`、`... competitions submission-limits -c kaggriculture`）。**41 分钟的早期读数，不作强弱依据** | 这次上传把 `56682503`（e9f4）挤出 latest-two，窗口＝`56683565`（v9-3）＋`56700358`（本行）。上线依据是本地配对：对在槽 `e9f4024bd018` **+1,238.8/簇**（64 簇、59胜5负、份额 0.922）、对 v9-3 全深度 **+639.2/簇**（128 簇、110胜18负、份额 0.859、p25 **+354.2**＝下四分位仍为正）⇒ 第 28 条两条边齐。**下一格槽位仍归操作者**：若终评按两槽**合池**计，再传一次同一字节可把 v9-3 换成第二份最强件；若按 **max** 计，这一步收益为零、且会失去 v9-3 这个可回退锚。两种语义未定，见 `RESEARCH §4.101` |

`56662072`、`56681645`、`56682503`、`56683565` 四支没有 `sub/` tag；tag 归操作者，建议名
`sub/2026-09-29-v9-3-ig-agent-56662072`、`sub/2026-09-29-clamp-sells-guarded-56681645`、
`sub/2026-09-29-melon-chassis-step192-exact-resubmit-56682503`、`sub/2026-09-29-v9-3-ig-agent-exact-resubmit-56683565`。

`56506970`、`56506987`、`56575557` 三支没有 `sub/` tag；tag 归操作者，建议名
`sub/2026-09-24-shepherds-ledger-isolated-56506970`、`sub/2026-09-24-2965-hybrid-isolated-56506987`、
`sub/2026-09-26-melon-chassis-population-late-takeover-56575557`。

### 2026-09-21 Farmer John and Yummers observation challengers

- `56426854`: `lynnsakurai/farmer-john-and-the-idle-seller`; package SHA-256 `a89970bfcc5ddacd2ee1ce88209b3a9450418cd4e858b6b2c7ef88f7281cf4ae`; `main.py` SHA-256 `2e614aa25ce95a8c854bc99e9081c24d0d1328ae59be2467bbee347ad6072f69`; uploaded `2026-09-21T11:06:56.610000+00:00`; status `PENDING`; observation challenger.
- `56426863`: `romantamrazov/kaggriculture-yummers`; package SHA-256 `6f5dc6868618e39a9529e5a186b6d6352308020a4c23c4ce40fe46aef9eea962`; `main.py` SHA-256 `254eba4713f092e7bbdd6efe8b2b31ee8cf2873fcfbdf16ca7c530628a0f51ef`; uploaded `2026-09-21T11:07:13.233000+00:00`; status `PENDING`; observation challenger; captured `LICENSE.txt` and `NOTICE.txt`.
- Both candidates completed the same local V53 paired screen on seeds `0..7`: `5W/0D/3L` seed clusters, `10W/0D/6L` games, zero crashes. Their identical outcome and margin profile is evidence of a shared behavior family or common semantic ancestry, not two independent trials; no exact-source equivalence has been established.
- Farmer John was uploaded as a single `main.py` because no license file was present in the captured artifact; this is a provenance/license caveat, not an assertion of independent licensing clearance. Neither upload is an incumbent replacement or a self-research result. Wait at least two hours from each UTC upload time and collect a meaningful public window before comparing them.

| 日期 | Kaggle ID | Artifact ID | 角色 | Git/tag | 包关系 | 最终留存观测 | 复盘状态 |
|---|---:|---|---|---|---|---|---|
| 2026-09-21 | `56426854` | `ART-OSS-FARMER-JOHN-IDLE-SELLER-20260921` | observation challenger | `sub/2026-09-21-farmer-john-idle-seller-56426854` | `lynnsakurai/farmer-john-and-the-idle-seller`; single-file capture; package SHA-256 `a89970bf...1cf4ae`; source SHA-256 `2e614aa2...d6072f69`; suspected shared behavior family with Yummers and the current strong OSS screen | Uploaded **2026-09-21T11:06:56.610000+00:00**; `PENDING` at capture; remaining submissions `4` immediately after upload | `UPLOADED_WAITING_PUBLIC`; local screen is an observation filter, not a strict promotion proof; no captured license file |
| 2026-09-21 | `56426863` | `ART-OSS-YUMMERS-20260921` | observation challenger | `sub/2026-09-21-yummers-56426863` | `romantamrazov/kaggriculture-yummers`; `main.py` + `LICENSE.txt` + `NOTICE.txt`; package SHA-256 `6f5dc686...eea962`; source SHA-256 `254eba47...0f51ef`; suspected shared behavior family with Farmer John and the current strong OSS screen | Uploaded **2026-09-21T11:07:13.233000+00:00**; `PENDING` at capture; remaining submissions `3` immediately after upload | `UPLOADED_WAITING_PUBLIC`; local screen is an observation filter, not a strict promotion proof; upstream notice preserved |

### 2026-09-20 V53 opening signature

- Kaggle submission: `56401279`, artifact `ART-OSS-V53-OPENING-SIGNATURE-20260921`, role `challenger`.
- Package: `dist/oss-v53-opening-signature-20260921.tar.gz`; source SHA-256 `20fe549d...9d0e`; tar SHA-256 `a4ccafb6...c399`; canonical v3 `690e61d5...c3f5f`; seed-0 fingerprint `6696ddff...6cf73`.
- Source: statically restored `ahmedberatozer/kaggriculture-v53-opening-signature` from its notebook `SOURCE_BLOB`; `zlib + base85` decoding only, no notebook execution.
- Local screen: V53 versus V50 was `8W/0D/0L` seed clusters, `16W/0D/0L` games, Wilson lower `0.6756`, 0 crash. Extra protection versus Peak Farm was `6W/0D/2L`; this is not proof of beating every uploaded OSS package.
- Uploaded `2026-09-20T16:33:42.113000+00:00`; status `PENDING`; latest-two `{56401279, 56383801}`; remaining submissions `1`. Wait until at least `2026-09-20T18:33:42.113000+00:00` and enough public games before judging.
- This is an OSS whole-package challenger, not a self-developed result.


| 日期 | Kaggle ID | Artifact ID | 角色 | Git/tag | 包关系 | 最终留存观测 | 复盘状态 |
|---|---:|---|---|---|---|---|---|
| 2026-09-20 | `56401279` | `ART-OSS-V53-OPENING-SIGNATURE-20260921` | challenger | 本地 `dist/oss-v53-opening-signature-20260921.tar.gz`；tag/registry 完整性另核 | 隔离 OSS V53 整包；来源与哈希见上方原始上传备注 | 上传 **2026-09-20T16:33:42.113000+00:00**；上方 `PENDING`、latest-two 和额度为上传当时记录，不代表当前值 | `PARTIAL_REVIEW`；本次文档维护不补造上线收敛或审计结论 |
| 2026-09-20 | `56383801` | `ART-OSS-V50-EARLY-YARN-20260920` | challenger | `sub/2026-09-20-v50-early-yarn-isolated-56383801`（补建于记录提交 `118a769`）；本地 `dist/oss-v50-early-yarn-20260920.tar.gz` | 隔离 `ahmedberatozer/kaggriculture-v50-early-yarn-commit`；源码 SHA-256 `044a2660...ac1e8a5`；tar SHA-256 `af7492a2...402a08e0`；canonical v3 `773795bf...1efb26a2`；seed-0 PASS fingerprint `57d16ec0...02c1d908` | 上传 **2026-09-20T06:46:54.087000+00:00**；上传后状态 `PENDING`，latest-two `{56383801, 56380573}`，剩余 2。上传前对 V49 `56344682` 为 `8W/0D/0L` seed clusters、`16W/0D/0L` games、Wilson lower `0.6756`，0 crash；submission guard 放行，理由为 new challenger package and behavior fingerprint | `UPLOADED_WAITING_PUBLIC`；至少等到 **2026-09-20T08:46:54.087000+00:00** 且有足够公开局再判断；包级胜利不证明 `v233x` 或 `weedlag` 的独立因果价值 |
| 2026-09-20 | `56380573` | `ART-OSS-COUNTERING-BIG3-20260920` | observation challenger | `sub/2026-09-20-countering-big3-isolated-56380573`（补建于 `d8d8528`）；本地 `dist/oss-countering-big3-20260920.tar.gz` | 隔离 `haideptry/countering-the-big-3-meta` / `laveshjadon/kagriculture-winning-notebook` 重复行为族；源码 SHA-256 `bd5edbf3...6161da0e`；canonical v3 `15ffe635...1889a6`；seed-0 PASS fingerprint `826d85f3...47f60fab` | 上传 **2026-09-20T04:39:17.517000+00:00**；上传后状态 `PENDING`，latest-two `{56380573, 56380562}`，剩余 3。上传前 8-seed 观测筛选对 V49 `56344682` 为 `5W/0D/3L` seed clusters、`10W/0D/6L` games、0 crash；该上传由操作者基于“本地门禁低功效、需看线上后效”明确授权，不是严格 promotion gate 通过 | `UPLOADED_WAITING_PUBLIC`；至少等到 **2026-09-20T06:39:17.517000+00:00** 且有足够公开局再判断；notebook 自报 100-game audit 未独立复现 |
| 2026-09-20 | `56380562` | `ART-OSS-PEAK-FARM-20260920` | observation challenger | `sub/2026-09-20-peak-farm-isolated-56380562`（补建于 `d8d8528`）；本地 `dist/oss-peak-farm-20260920.tar.gz` | 隔离 `haideptry/the-2950-peak-farm`；源码 SHA-256 `125c113f...28fc8c3`；canonical v3 `7d45ce35...7b47b3b`；seed-0 PASS fingerprint `744cab3a...7ae87a5` | 上传 **2026-09-20T04:38:43.027000+00:00**；上传后状态 `PENDING`，latest-two `{56380562, 56344682}`，剩余 4。上传前 8-seed 观测筛选对 V49 `56344682` 为 `6W/0D/2L` seed clusters、`12W/0D/4L` games、0 crash；该上传由操作者基于“本地门禁低功效、需看线上后效”明确授权，不是严格 promotion gate 通过 | `UPLOADED_WAITING_PUBLIC`；至少等到 **2026-09-20T06:38:43.027000+00:00** 且有足够公开局再判断；notebook 自报 2950+ / +1045 未独立复现 |
| 2026-09-17 | `56289850` | `ART-AHMED-V46-ISOLATED` | challenger | `sub/2026-09-17-ahmed-v46-isolated-56289850` | 隔离 Ahmed V46；源码 SHA-256 `735c3703...acedb6`；tar SHA-256 `51ebf80c...6f2d17`；canonical v3 `4ea7b773...15275`；seed-0 PASS fingerprint `2d397e9a...65c72d` | 上传 **2026-09-17T00:23:26.957000+00:00**；CLI 上传后状态 `PENDING`，latest-two `{56289850, 56280528}`，今日剩余 4。上传前 direct H2H 对 Pipe7 repaired `56280528` 为 `16W/0D/0L` seed clusters、`32W/0D/0L` games，Wilson lower `0.806`，0 crash。CLI **2026-09-17T05:03:18.897539+00:00**：V46 `2809.8`、Pipe7 `2675.5`，latest-two unchanged，额度 `numAllowedNow=4`；证据 `replay_catalog/references/submissions-2026-09-17T0503Z.json`。catalog `replay_catalog/submissions/56289850.json` 审计通过，当前窗口 79 public + 1 validation，public `62W/2D/15L`，win rate `0.7975`；新增败局 `109918367=-123`、`109920675=-588` 未超过已分析尾部 `109915729=-1208` | `COMPLETE_OBSERVED_CONTINUING` / `READY_FOR_REVIEW_NOT_CONVERGENCE`；包级结果不证明单个 V46 机制因果价值；早期 `1675.5` 与后续波动都不是收敛或失败证据；当前高于 Pipe7 的 publicScore 也不是最终强弱证明 |
| 2026-09-16 | `56280528` | `ART-OSS-PIPE7-REPAIRED-ISOLATED` | challenger | `sub/2026-09-16-pipe7-repaired-isolated-56280528`；source commit `c0d941a` | 公开 Pipe7 repaired-source reproduction；原始提取 `main.py` SHA-256 `3ee672a4...0d64a3` 因反斜杠续行后空行不可运行；跟踪修复版 SHA-256 `5f558cd3...8b95d0` 仅删除 1 个续行空行；tar SHA-256 `44738db0...7040bf`；canonical v3 `37fed1c1...db23a`；fresh fingerprint `ac809203...2886cbf` | 上传 **2026-09-16T14:13:57.300000+00:00**；CLI 上传后状态 `PENDING`，latest-two `{56280528, 56277621}`，今日剩余 2。上传前 fresh promotion H2H 对在槽最强 V45 `56266203` 为 `15W/1D/0L` seed clusters、`31W/0D/1L` games，Wilson lower `0.759`，0 crash。污染诊断 seed `5522–5532` 不作授权依据 | `UPLOADED_WAITING_PUBLIC`；至少等到 **2026-09-16T16:13:57.300000+00:00** 且有足够公开局再判断；修复版不是 byte-exact upstream capture |
| 2026-09-16 | `56277621` | `ART-SELF-H5-SALE-RACE` | challenger | `sub/2026-09-16-self-h5-sale-race-56277621`；source commit `1aa21c9` | 自研 h5 clone-gated sale-reservation；source SHA-256 `bb352cc9...1585b3`；tar SHA-256 `319e34e6...18a41d`；canonical v3 `8873d224...57152`；48-probe fingerprint `656d078f...1f54e3` | 上传 **2026-09-16T11:37:48.727000+00:00**；CLI/episode listing **2026-09-16T11:46:09.299720+00:00** 观测 `COMPLETE`、publicScore `600.0`、latest-two `{56277621, 56266203}`，但只有 1 局 validation、**0 局 public**，因此该分数不是强度证据。上传前 fresh confirmation `13W/10D/1L` seed clusters，paired score `0.75`，Wilson lower `0.551002`，0 failure | `UPLOADED_WAITING_PUBLIC`；至少等到 **2026-09-16T13:37:48.727000+00:00** 且有足够公开局再判断；不按零公开局的早期分数轮换 |
| 2026-09-16 | `56266203` | `ART-AHMED-V45-ISOLATED` | challenger | `sub/2026-09-16-ahmed-v45-isolated-56266203`；本地 `dist/sub-v45-isolated.tar.gz` | 隔离 Ahmed V45；源码 SHA-256 `2536d41e...f210d94`；tar SHA-256 `8225b202...96cb146`；canonical v3 `c6cd3dd6...a7c1a1`；固定闭环 fingerprint `73f9d929...47770` | 上传 **2026-09-16T01:27:43.820000+00:00**；CLI **2026-09-16T01:46:58.6976309Z** 观测 `COMPLETE`、publicScore `873.8`；CLI **2026-09-16T08:36:33+00:00** 观测 publicScore **2720.5**、latest-two `{56266203, 56258575}`。上传前 V45/V44 为 train `8W/0D/0L` 与 confirmation `8W/0D/0L` seed clusters，confirmation Wilson lower `0.676`，0 crash。catalog `replay_catalog/submissions/56266203.json` 为 107 局，其中 106 public + 1 validation self-play | `COMPLETE_OBSERVED_CONTINUING`；发布验证完整通过；`EXP284` 机制未单独消融，包级结果不作机制因果证明；源码/归档主要在 gitignored 本地路径，新 clone 不能仅靠 tag 重建上传包 |
| 2026-09-15 | `56258575` | `ART-AHMED-V44-ISOLATED` | challenger | `sub/2026-09-15-ahmed-v44-isolated-56258575`；本地 `dist/sub-v44-isolated.tar.gz` | 隔离 Ahmed V44；源码 SHA-256 `797d9bca...10264e2f`；tar SHA-256 `562c175b...070cf6`；canonical v3 `b46d83d7...32454e`；固定闭环 fingerprint `92c58138...fc6f15` | 上传 **2026-09-15T16:07:13.717000+00:00**；CLI 同刻状态 `PENDING`，无 publicScore；CLI **2026-09-16T08:36:33+00:00** 观测 `COMPLETE`、publicScore **2680.7**、latest-two `{56266203, 56258575}`。上传前 V44/V43 和 V44/V42 均为 `16W/0D/0L` seed clusters、`32W/0D/0L` games，Wilson lower `0.806`，0 crash。catalog `replay_catalog/submissions/56258575.json` 为 140 局，其中 139 public + 1 validation self-play | `COMPLETE_OBSERVED_CONTINUING`；发布验证完整通过；`_EXP283` 机制未单独消融，包级结果不作机制因果证明；V44 prereg 时间戳晚于 decision/upload，确认合同实际为 V43+V42 而非 V42+两个独立参考；源码/归档主要在 gitignored 本地路径，新 clone 不能仅靠 tag 重建上传包 |
| 2026-09-19 | `56344682` | `ART-AHMED-V49-ISOLATED` | challenger | 本地 `dist/sub-v49-isolated.tar.gz` | 隔离 Ahmed V49；源码 SHA-256 `7d577797...7058b960`；tar SHA-256 `e9e1cf5c...f24cafaecb`；canonical v3 `4f26d8ac...f5984fa`；固定指纹 `5fabb9a2...c16dc` | 上传 **2026-09-19T01:07:14.877000+00:00 UTC**；上传后状态 `PENDING`，latest-two 当时 `{56289850, 56280528}`，剩余 4。对在槽最强 V46 `56289850` 的确认为 seeds `5–20`、`16W/0D/0L` seed clusters、`32W/0D/0L` games、Wilson lower `0.8064`，0 crash；V49 的 funded-sale 机制尚未单独消融 |
| 2026-09-15 | `56246289` | `ART-AHMED-V43-ISOLATED` | challenger | `sub/2026-09-15-ahmed-v43-isolated-56246289`；本地 `dist/sub-v43-isolated.tar.gz` | 隔离 Ahmed V43；源码 SHA-256 `919fc1d6…a08ed`；tar SHA-256 `3964a33c…902b87`；canonical v3 `5a420c1e…d5ce85`；固定 probe `08b57dc4…de45c` | 上传 **2026-09-15T05:21:59.153000+00:00**；CLI 同刻状态 `PENDING`，无 publicScore。上传前 V43/V42 双座位 128 局为 `73W/54D/1L`，seed clusters `36W/28D/0L`，0 crash。当前 latest-two 观测 `{56246289, 56235304}`；至少 **2026-09-15T07:21:59.153000+00:00** 后再观察，不按早期分数轮换 | `WAITING_FOR_CONVERGENCE`；发布验证完整通过；机制因果尚未拆分；该 H2H 面板 `SATURATED_NO_RESOLUTION` |
| 2026-09-14 | `56227059` | `ART-AHMED-V41-ISOLATED` | challenger | `sub/2026-09-14-ahmed-v41-isolated-56227059`（补记证据标签；非可重建源码标签）；本地 `dist/sub-v41-isolated.tar.gz` | 隔离 Ahmed V41；tar SHA-256 `309f2908…c8185`，canonical v3 `1c7be08c…370aa`，成员 main.py SHA-256 `8951ff93…10f3`；与本地来源逐字节相同 | 上传 `2026-09-14T08:56:33.793000Z`；CLI **2026-09-14T11:08:53.897647+00:00**：COMPLETE，公开分 **2681.3**；同刻 `56207479` **2494.7**，两者 latest-two。未判断收敛 | `PARTIAL_REVIEW`；未重建发布门 |
| 2026-09-13 | `56207479` | `ART-AURAX7-REACTIVE-V4-ISOLATED` | challenger | `sub/2026-09-13-aurax7-reactive-v4-isolated-56207479`（指向 `a59bf7a`）；本机保留 `dist/sub-aurax7v4-isolated.tar.gz`，canonical v3 `070a9bd9…` | 隔离 `aurax7/kaggriculture-shop-router-reactive-v4`；不是 git 根生产 | 上传 `2026-09-13 13:03:33.923000` UTC。CLI `captured_at` **2026-09-14T03:19:52Z** publicScore **2534.1** COMPLETE（00:12Z 曾为 2559.5）。满 2h 已过。latest-two `{56207479, 56207467}`。分数仍可动，不轮换。catalog snapshot **2026-09-14T03:40:34Z**：本地 135 局（1 自对弈）公开 **74W/7D/53L** | `PARTIAL_REVIEW` / 本地 catalog |
| 2026-09-13 | `56207467` | `ART-AHMED-V40-ISOLATED` | challenger | `sub/2026-09-13-ahmed-v40-isolated-56207467`（指向 `a59bf7a`）；本机保留 `dist/sub-v40-isolated.tar.gz`，canonical v3 `7d3dd3fa…` | 隔离 `ahmedberatozer/kaggriculture-v40`；不是 git 根生产；公开 notebook 2026-09-14 pull `403` | 上传 `2026-09-13 13:03:07.310000` UTC。CLI `captured_at` **2026-09-14T03:19:52Z** publicScore **1814.8** COMPLETE（00:12Z 曾为 1770.0）。满 2h 已过。与 `56207479` 同为 latest-two。操作者预测最终会靠近 aurax7，**不是**已测收敛。catalog snapshot **2026-09-14T03:44:59Z**：API 窗口 93 局里最近 32 局 **29W/1D/2L**（`local_raw_only`） | `PARTIAL_REVIEW` / 局部 catalog |
| 2026-09-13 | `56205001` | `ART-TOP1-CAP2` | incumbent restore（事故） | `sub/2026-09-13-top1-cap2-56205001`；源 `6ad08fe` | 与 `55475353` 同一 Hungarian lineage；canonical v3 `a6bc4d8b…`；包 SHA-256 `D4583D42DCDEB77C47B80A84AD709E1F721E36C86950F8C3C7A5FCC294E5312F` | 上传 `2026-09-13 10:32:12.077000` UTC。CLI `captured_at` **2026-09-14T00:12:36Z** publicScore **696.3**（已挤出 latest-two）。不是现行 restore 资格。 | `RESTORE_ONLY` / `RETIRED_LEGACY` |
| 2026-09-13 | `56203590` | `ART-SALE-DEPTH-PRIORITY-E01` | challenger | 无 `sub/` tag（原包未留存；artifacts JSON 为 `RECONSTRUCTED`） | 2700 底盘 + 残缺 Gluzdov 深度排序；`sale_horizon=3` 对 OSS `5`；不是晋级 | 上传 `2026-09-13 09:04:47.443000` UTC。CLI `captured_at` **2026-09-14T00:12:36Z** publicScore **2187.5** COMPLETE，已出槽。 | `PARTIAL_REVIEW` / `RECONSTRUCTED` / 缺 catalog |
| 2026-09-12 | `56178485` | `ART-OSS-HERD-SAFE-2700-ISOLATED` | active challenger; **not an incumbent** | `sub/2026-09-12-herd-safe-2700-isolated-56178485`（指向 `e49cfaa`）；冻结 fixture `tests/fixtures/submissions/herd-safe-2700/` | 五成员包 `main.py` / `policy.py` / `router.py` / `settings.json` / `actions.json`；tar SHA-256 `c39aaffa…a38aa1f`；canonical v3 `b98b6402…844b4e1`。归档和 fixture 均**不含 `LICENSE.txt`**。 | 上传 `2026-09-12 04:29:45.643000` UTC。observer CLI `captured_at` **2026-09-13T04:56:18.542275Z**：COMPLETE，动态分 **2325.3**；有界 8 局样本 `2W/0D/6L` 已审计于 `onlyfarms-56178485-bounded-2026-09-13.json`，不是 API 全量，仍 `WAITING_FOR_OBSERVATIONS`。 | `PARTIAL_REVIEW` / 包与源码 fixture、有界 raw manifest 已核验；`sub/` tag 已于 2026-09-14 补齐；仍缺覆盖 API 窗口的 submission catalog，不能作 latest-two 安全锚。 |
| 2026-09-12 | `56176853` | `ART-OSS-TWO-COINS-ISOLATED` | active challenger; **not an incumbent** | `sub/2026-09-12-two-coins-isolated-56176853`（指向 `a2614b2`）；冻结 fixture `tests/fixtures/opponents/oss-two-coins-lb-2650/` | 五成员包；tar SHA-256 `93fb8400…b5d9cc`；canonical v3 `f5a5b6ea…45b26f`。与 Herd-Safe 的 `main.py` / `policy.py` / `router.py` / parsed `actions.json` 相同，唯一配置差异为 `sale_horizon: 2`（Herd-Safe 为 3）。归档和 fixture 均**不含 `LICENSE.txt`**。 | 上传 `2026-09-12 02:45:55.817000` UTC。observer CLI `captured_at` **2026-09-13T04:57:24.719863Z**：COMPLETE，动态分 **2256.5**；有界 8 局样本 `2W/2D/4L` 已审计于 `onlyfarms-56176853-bounded-2026-09-13.json`，不是 API 全量，仍 `WAITING_FOR_OBSERVATIONS`。 | `PARTIAL_REVIEW` / 上传 payload、有界 raw manifest 已核验；`sub/` tag 已于 2026-09-14 补齐；仍缺覆盖 API 窗口的 submission catalog，不能作 latest-two 安全锚。 |
| 2026-09-10 | `56146840` | `ART-OSS-0909-ISOLATED` | challenger | `sub/2026-09-10-oss-0909-isolated-56146840`；源 `add829c` | 隔离 shop-router-0909 整包（`main.py` + `actions.json` + Apache `LICENSE.txt`）；canonical v3 `f63d529e…`；fingerprint `f86af8b5…` | 上传 `2026-09-10 15:07:24` UTC，CLI PENDING。人授权挤掉 King restore `56114315`。latest-two `{56146840, 56120209}`。额度 `numToday=1` `numAllowedNow=4` `numTotal=40`。满 2h 最早 **17:07:24Z**（北京 09-11 01:07）。禁止分钟轮换。 | `WAITING` / 未满 2h |
| 2026-09-09 | `56120209` | `ART-KING-OPENING-WHEAT-BUY16-HOLD0` | challenger | `sub/2026-09-09-king-opening-wheat-buy16-hold0-56120209` | King 家族开局买 16 / 留 0；夹具 `tests/fixtures/opponents/buy16-hold0` | CLI `captured_at` **2026-09-10T15:07:28Z** publicScore **1250.5**（仍在 latest-two，与 `56146840` 配对）。不是源码买 30 对照。 | `PARTIAL_REVIEW` / 缺 catalog |
| 2026-09-09 | `56114315` | `ART-PUBLIC-KING-V4E-RC4` | incumbent restore | 未为本 ID 单打 `sub/` tag；与 `56079669` 同 canonical v3 `149971cf…` | King restore | CLI `captured_at` **2026-09-10T15:07:28Z** publicScore **1867.0**（已被 `56146840` 挤出 latest-two）。 | `RESTORE_ONLY` / `PARTIAL_REVIEW` |
| 2026-09-09 | `56114304` | `ART-KING-WHEAT-PROBE-Q32` | challenger | 无 `sub/` tag；`sub/2026-09-09-king-opening-wheat-buy16-hold0-56120209` **不是**它的 tag。夹具 `tests/fixtures/opponents/q32-buy32-hold5` | Q=32 买 32 / 留 5；King 家族线上峰值（操作者观察，2026-09-10） | CLI `captured_at` **2026-09-10T03:43:09Z** publicScore **1962.5**（已挤出冻结）。禁止与活跃分排序，不授权灌回生产。 | `PARTIAL_REVIEW` / 缺 catalog |
| 2026-09-07 | `56079695` | `ART-PUBLIC-TSCHINKEL-ROUTER` | incumbent restore | `sub/2026-09-07-tschinkel-restore-56079695` | 与 `56073606` 同 canonical v3 `25209e3c…`；fingerprint `a26889f3…`；包名 `sub.tar.gz` | 上传 `2026-09-07 15:21:23` UTC，CLI PENDING。King `56079669` 挤出 `56073606` 后的安全槽。满 2h 最早 **17:21:23Z**（北京 09-08 01:21）。不是策略改进。 | `RESTORE_ONLY` / 等 2h |
| 2026-09-07 | `56079669` | `ART-PUBLIC-KING-V4E-RC4` | challenger | `sub/2026-09-07-king-v4e-rc4-56079669` | 隔离 `main.py` 包，canonical v3 `149971cf…`；fingerprint `2861fa46…`；包名 `sub.tar.gz` | 上传 `2026-09-07 15:20:22` UTC，CLI PENDING。人授权占用当日剩余槽，**没有**对 `56073606` 的 paired STRICTLY_BETTER。满 2h 最早 **17:20:22Z**（北京 09-08 01:20）。禁止分钟轮换。 | `WAITING` / 未满 2h |
| 2026-09-01 | `55931105` | `ART-SHIP-MAIN-PRODUCTION` | challenger | `sub/2026-09-01-ship-main-55931105`；源 `4010e04`，与 main `dfc2aa1` 字节等价（canonical 复现一致） | 独立包，canonical `5199b0cd…`，fingerprint `edfd4d4a…`；BUILD_ID `0.1+4010e04.c46195f1.cf2f1a8d.839e5ecb.470a9ac4` | 上传 `2026-09-01 03:46:14` UTC（北京 11:46）。CLI `2026-09-01T15:24:59Z` publicScore **822.3**（活跃漂移：同日约 `07:20Z` 观测 813.5，8h 内 **+8.8**）。latest-2 `{55931105, 55772526}`；额度 `numToday=1` `numAllowedNow=4` `numTotal=30`。37 局（1 validation + 36 public）。**同刻唯一可比对** `55772526` **830.5**，差 8.2 < 自身 8h 漂移量 8.8 → **不可判定**。已 exit 冻结包（914.2 / 931.4 等）跨退出日期**不可比**，禁止据此排序。 | `REVIEWED` / 公开窗已过，胜负证据待快照 |
| 2026-08-25 | `55772526` | `ART-UNRECOVERED-55772526` | challenger (CLI description) | 未打 tag；上传文件 `repaired-yarn14-seat1-repaired.tar.gz` | artifact/raw package unavailable locally; no hash reconstructed | CLI `2026-08-26T15:37:04Z` COMPLETE, publicScore **860.3** (dynamic observation; earlier snapshots differed) | `LEGACY_NO_REVIEW` / artifact unavailable |
| 2026-08-19 | `55611330` | `ART-YARN-HERD14` | challenger | 未打 tag；`exp/win/yarn-herd14`；melon12 本体 + `yarn_branch_animals` 18→14 | 独立包，canonical `32e9224c…`，fingerprint `9944b577…`（seed 18020 vs pass，day≥12 动作） | 上传 `2026-08-19 00:42:37` UTC。CLI `2026-08-19T03:41:29Z` publicScore **886.2**（COMPLETE）。同刻 melon12 `55604954` **888.4**、dump `55599729` **914.2**。catalog 36 局（1 自对弈）；35 公开 **19W/16L**（0.543）。我方 35 场 `max_quadrants=3`，land2 仅 day 8/9。已出现公开败局，将该分视为实际上限已锁定。禁止按分钟轮换。 | `REVIEWED` / 未过 melon12 或 dump |
| 2026-08-18 | `55604954` | `ART-MELON12-PREREG` | challenger | 未打 tag；`exp/win/melon12-prereg`；`55599729` 本体 + `melon_early_cap` 15→12 | 独立包，canonical `6d78b4ef…`，fingerprint `96efa724…` | 上传 `16:32:14` UTC；CLI ~23:19 UTC / 8/19 07:19 北京 publicScore **903.4**（COMPLETE）。同刻 dump `55599729` **906.7**，sticky `55594744` **902.9**。latest-2 `{55604954, 55599729}`。额度 `numToday=4` `numAllowedNow=1` `numTotal=27`。catalog `2026-08-18T23:30:06Z`：API 窗口 37 public + 1 validation 自对弈；非自对弈 **19W/18L**（win_rate 0.514）；`listing_complete=false` | `WAITING` / 分数已过 2h |
| 2026-08-18 | `55599729` | `ART-OVERLAY-FORCESELL` | challenger | 未打 tag；`exp/win/overlay-window`；P3-port body + always `force_sell` | 独立包，canonical `6a91bd72…` | 上传 `11:24:56` UTC；同刻 CLI **906.7**（早先 16:32 UTC 快照 874.7） | `WAITING` |
| 2026-08-18 | `55594768` | `ART-TOP1-CAP2` | incumbent restore | 未打 tag；源 `6ad08fe`；`exp/win/p3-port` @ `3db76c2` 工作区打包 | same-strategy rebuild | CLI 2026-08-18 ~09:47 UTC / 17:47 北京 publicScore **883.5**（更早快照 891.8）；不作消融 | `RESTORE_ONLY` / `WAITING` |
| 2026-08-18 | `55594744` | `ART-P3-LOOKUP` | challenger | 未打 tag；`exp/win/p3-port` @ `3db76c2` | 冻结 15-bucket 表端口到当时 production | CLI 2026-08-18 ~11:24 UTC publicScore **902.9**（早先 940.9）；将被 latest-2 新 challenger挤出 | `WAITING` |
| 2026-08-17 | `55575319` | `ART-P3-LOOKUP` | challenger | `sub/2026-08-17-p3-lookup-55575319`；`2c6ea81` | 独立包，gzip `8c0b1238…` | 曾约 `941.5`；2026-08-18 CLI **889.0**（已挤出 latest-2） | `REVIEWED` |
| 2026-08-17 | `55575310` | `ART-TOP1-CAP2` | incumbent restore | `sub/2026-08-17-incumbent-restore-55575310`；`6ad08fe` | 同策略重建，gzip `f73c52e1…` | publicScore 约 `894.7` | `RESTORE_ONLY` |
| 2026-08-16 | `55554071` | `ART-OPENING-OFF` | challenger | `sub/2026-08-16-opening-book-off-55554071`；`5110519` | 独立包，gzip `e106414b…` | publicScore 约 `893.3`，已收敛观察 | `REVIEWED` |
| 2026-08-15 | `55519807` | `ART-TERMINAL-SWEEP` | challenger | `sub/2026-08-15-terminal-sweep-55519807` | 独立策略增量 | publicScore 约 `853.3`（2026-08-17 快照） | `PARTIAL_REVIEW` |
| 2026-08-14 | `55514254` | `ART-TOP1-CAP2` | incumbent restore | `sub/2026-08-14-incumbent-restore-55514254`；`6ad08fe` | 同策略重建；不是逐字节同包 | publicScore `889.9`（2026-08-15 快照） | `RESTORE_ONLY` |
| 2026-08-14 | `55498624` | `ART-DISTILLED-V1` | challenger | `sub/2026-08-14-a`；`3382e86` | 独立包 | 轨迹 `1069.6 -> 916.4 -> 926.1` | `REVIEWED` |
| 2026-08-13 | `55476302` | `ART-TOP1-JOINT` | exact resubmit | `sub/2026-08-13-top1-joint-resubmit-55476302`；`c224927` | 与 `55475042` 原始归档逐字节相同 | publicScore `874.3`（当日快照） | `DUPLICATE_REVIEW` |
| 2026-08-13 | `55475353` | `ART-TOP1-CAP2` | incumbent | `sub/2026-08-13-top1-cap2-55475353`；`6ad08fe` | 原始策略 lineage | publicScore 后续留存 `931.4` | `REVIEWED` |
| 2026-08-13 | `55475147` | `ART-CAP1` | restore | `sub/2026-08-13-anchor-restore-55475147`；`970a8b4` | 与 cap1 同代码 lineage | publicScore `832.3`（当日快照） | `RESTORE_ONLY` |
| 2026-08-13 | `55475042` | `ART-TOP1-JOINT` | challenger | `sub/2026-08-13-top1-joint-55475042`；`c224927` | 原始归档 SHA `b26f939d…` | 早期 5 场 `4W/1L`；publicScore `874.0` | `REVIEWED_WITH_DUPLICATE` |
| 2026-08-13 | `55471421` | `ART-CAP1` | incumbent/challenger milestone | `sub/2026-08-13-cap1-55471421`；`970a8b4` | 原始 cap1 lineage | publicScore `930.4`（2026-08-13 快照） | `REVIEWED` |
| 2026-08-12 | `55459330` | `ART-STRA-ACRE` | challenger | `f54f705` | 独立包 | publicScore `826.1`（2026-08-12 快照） | `REVIEWED` |
| 2026-08-12 | `55455634` | `ART-FERT-PAIR` | challenger | `sub/2026-08-12-c`；`af14b0f` | 独立包 | publicScore `818.3`（当日快照） | `REVIEWED` |
| 2026-08-12 | `55450941` | `ART-HYBRID-CROP` | challenger | `sub/2026-08-12-b`；`979d146` | 独立包 | publicScore `771.5`（当日快照） | `PARTIAL_REVIEW` |
| 2026-08-12 | `55448422` | `ART-INCUMBENT-LOCK` | restore/control | `sub/2026-08-12-a`；`0443629` | 独立重建 | publicScore `739.7`（当日快照） | `PARTIAL_REVIEW` |
| 2026-08-12 | `55445472` | `ART-E6-MARKET-TIMING` | challenger | 未打 tag；ship commit `b8edfba`，记录 commit `c77c6e2`；CLI description 未带 SHA | 独立包 `sub.tar.gz` | 上传 `2026-08-12 00:57:14` UTC。CLI `2026-08-30` publicScore **741.3**（COMPLETE）。同刻 Hungarian `55438265` **780.3**，即本机 promotion gate 的 8/8/8 未转为线上增益 | `LEGACY_NO_REVIEW` |
| 2026-08-11 | `55438265` | `ART-HUNGARIAN` | challenger | 未打 tag；ship commit `8dae59f`，记录 commit `9165e93`；CLI description 未带 SHA | 独立包 `sub.tar.gz` | 上传 `2026-08-11 17:06:44` UTC。CLI `2026-08-30` publicScore **780.3**（COMPLETE）。该分是当日高点，随后 `55445472` 回落至 741.3 | `LEGACY_NO_REVIEW` |
| 2026-08-11 | `55436502` | `ART-SELLCAP16` | challenger | 未打 tag；ship commit `96c4703`。CLI description 记 `@420564c`，那是**记录**该候选的 docs commit，非 ship commit | 独立包 `sub.tar.gz` | 上传 `2026-08-11 15:34:17` UTC。CLI `2026-08-30` publicScore **713.3**（COMPLETE） | `LEGACY_NO_REVIEW` |
| 2026-08-11 | `55430463` | `ART-INTERACTION-OFF` | challenger | 未打 tag；HEAD `7b3c936`（交互层 default-OFF 的 ship commit 为 `068be19`）；CLI description 记 `@7b3c936` | 独立包 `sub.tar.gz` | 上传 `2026-08-11 10:49:25` UTC。CLI `2026-08-30` publicScore **685.8**（COMPLETE） | `LEGACY_NO_REVIEW` |
| 2026-08-11 | `55422258` | `ART-HERD13` | challenger | `sub/2026-08-11-b`；`bdb5889` | 独立包 | publicScore `663.0`（历史 catalog） | `PARTIAL_REVIEW` |
| 2026-08-11 | `55413748` | `ART-LIVE-RECOVERY` | challenger | `sub/2026-08-11-a`；`84d490f` | 独立包 | publicScore `616.5`（历史 CLI） | `PARTIAL_REVIEW` |
| 2026-08-10 | `55405320` | `ART-DIAGNOSTIC` | diagnostic | `sub/2026-08-10-b`；`ce45fd0` | 独立包 | publicScore `477.5`（历史 CLI） | `LEGACY_NO_REVIEW` |
| 2026-08-10 | `55397849` | `ART-BROKEN-ENTRY` | invalid submission | `sub/2026-08-10-a`；`fbd29c3` | 入口未接线 | 初始 `372.9`，后续 `217.6` | `INCIDENT_REVIEWED` |

缺失可靠 package、replay 或上下文的更早提交不在此补写推断；发现实际上传证据后可增加一行并标 `LEGACY_NO_REVIEW`。

**时区约定（绑定上传与 commit 时必须遵守）**：Kaggle CLI 的时间戳是 **UTC**；本仓库 git 的 author/commit 时间是 **+0800 北京**。两者相差 8 小时，不换算会把 commit 误判为"晚于上传"而错误排除。校准锚点：`55475353` CLI `2026-08-13 05:44:23` UTC == commit `6ad08fe` 的 `2026-08-13 13:43:58 +0800`，相差 25 秒。另注意 CLI description 里的 `@<sha>` 常是打包时的 **HEAD**，往往等于"记录该候选的 docs commit"而非真正改动代码的 ship commit，两者都要记。

### 2026-09-29T17:40Z 至 2026-09-30T22:59Z：最后五次上传的补登（2026-12-02 补）

`PERSPECTIVES_ANALYSIS.md` §18.10 记下的缺口是：这五发当天没有台账行、没有 `sub/` tag、也没有 registry 行，
而它们正是终评的候选与在槽。本节补齐台账行与 registry 行，不是事后编造预注册：

- 时间与分数来自 CLI 事后清单 `replay_catalog/references/own-submissions-inventory-2026-10-04T1608Z.json`
  （`captured_at = 2026-10-04T16:08:00Z`），不是回忆。
- 字节身份在 2026-12-02 重新核验：`package`＝归档 sha256，`canonical`＝`tools.package.canonical_content_sha256_v3`，
  `member`＝包内 `main.py` 的 sha256，指纹＝`tools/fingerprint_v1.py`（固定 seed 424242 / 777001）。
- **两发的归档已不在本机**，因此那两行不写任何哈希：文件名里的 12 位只能证明"作者声称的载荷"，不能当字节凭据。
- 终评两支（`56720725`、`56720825`）的归档已提交进 `dist/`，registry 置 `restore_eligible: true`，
  并指定 `56720725` 为 `current_incumbent_artifact_id`（它是显示队分的那一件）。这是归档指定，不是晋级。

| 日期 | Kaggle ID | Artifact ID | 角色 | Git/tag | 包关系 | 最终留存观测 | 复盘状态 |
|---|---:|---|---|---|---|---|---|
| 2026-09-29 | `56683565` | `ART-SELF-V9-3-IG-AGENT-ONTO-V39-20260929` | 原字节重传（在槽） | **无 tag**（缺口） | v9-3 `36812d632b18` 原字节；package `c98a1792`；canonical `5aba3cf0`；fingerprint_v1:8617f4b3df5e207d:71fa93bea5af8d6f | 上传 **2026-09-29T17:40:55Z**；2026-10-04T16:08Z 读到 `COMPLETE`、publicScore **1534.5**。同一条目在 09-29T20:27Z 与 09-29T23:21Z 分别读到 1626.7 与 1589.2，读数各带时刻，不跨期比较 | `UNREGISTERED_POSTHOC`：行由 2026-12-02 补记；字节已与 registry 三项哈希逐位对上 |
| 2026-09-30 | `56700358` | `ART-FIXEDPOINT-03165654E70B-20260930` | observation challenger | **无 tag** | fixedpoint；仅文件名可证载荷前缀 `03165654e70b`；**归档未留存** | 上传 **2026-09-30T07:10:15Z**；2026-10-04T16:08Z 读到 `COMPLETE`、publicScore **1663.0** | `UNRECOVERABLE_NO_LOCAL_ARCHIVE`：无可重算哈希，不得据此 restore |
| 2026-09-30 | `56714553` | `ART-HARVEST-LEDGER-20260930` | observation challenger | **无 tag** | harvest-ledger 基线；文件名不含哈希；**归档未留存** | 上传 **2026-09-30T17:29:32Z**；publicScore **1226.0**（同上采集） | `UNRECOVERABLE_NO_LOCAL_ARCHIVE`；唯一留存物是 32 局回放 `replay_catalog/submissions/56714553.json` |
| 2026-09-30 | `56720725` | `ART-HARVEST-LEDGER-DEADSTOCK-547E5C2E27C4` | **终评在槽（显示队分）** | **无 tag** | deadstock 臂；package `a9c76015`；canonical `f49dae40`；member `547e5c2e27c4`；fingerprint_v1:80067b8e9ed5526f:b35163cbfb123970 | 上传 **2026-09-30T22:53:38Z**；publicScore **1681.4**；终评两支之一，队分取它 | `FINAL_ARTIFACT_RESTORABLE`：归档已提交、指纹已测，guard 可核验恢复 |
| 2026-09-30 | `56720825` | `ART-HARVEST-LEDGER-DEADSTOCK-COOPFIX-BF1D54998579` | **终评在槽** | **无 tag** | deadstock＋coopfix；package `42acbe0c`；canonical `810cfd95`；member `bf1d54998579`；fingerprint_v1:80067b8e9ed5526f:962b58b36166e7b7 | 上传 **2026-09-30T22:59:00Z**（距上一发 6 分钟）；publicScore **1643.0** | 同上；与 `56720725` 第一 seed 指纹相同、第二 seed 不同，符合"coop 只在一个 seed 带点火" |

两发包内 `main.py` 与文件名 12 位前缀逐字节相符（`547e5c2e27c4`、`bf1d54998579`），所以"文件名＝载荷哈希"这两条成立；
`56700358` 的同名规则也成立，但归档已不在，只有前缀可引。

## 2. Artifact 复盘格式

每个复盘使用以下字段：

```text
Artifact ID / submission IDs / source commit
唯一策略变化
本地证据
线上证据与观察窗口
已知风险或反证
结论与适用边界
```

策略相同但重新打包的 restore 共用 Artifact ID，并在上传台账保留各自 gzip hash。只有归档字节相同才标 `exact resubmit`。

## 3. Artifact 复盘

以下复盘按写入时的证据范围阅读。后续 tag/包恢复修复以对应台账的带日期补记为准；旧段落仍称“无 tag/无原包”时不能覆盖较新的恢复证据。旧 V45/Pipe7 的指定对照要求不自动成为今日所有候选的永久门禁；现行控制选择见 STRATEGY，具体名单由当前卡冻结。

### ART-SELF-H5-SALE-RACE

- **Submissions/source**：`56277621`；source commit `1aa21c9`；冻结源码
  `stage_p_h5.py` SHA-256
  `bb352cc94f6ea1966b5efd00b506d775dc937b875ae8f767042fd718d71585b3`。
- **唯一策略变化**：在 source-locked V43 上，仅当公开位置历史与布局相似度
  满足 clone gate 时，把 native future-sale reservation horizon 从 4 提到 5；
  无在线 ledger、搜索、拟合或 IO。非触发 trajectory 与 parent action-equivalent。
- **本地证据**：前卡 Stage P train/validation 与 Stage S holdout 均过门；fresh
  release confirmation seeds `5472–5479` 为 `13W/10D/1L` clusters，paired
  score `0.75`，Wilson95 lower `0.551002`，分层 Lynn `1.0`、Tschinkel
  `0.5625`、Two Coins `0.6875`，0 failure。default/release/boundary/package
  gates 与 submission guard 均通过。
- **线上证据**：CLI/episode listing `captured_at`
  **2026-09-16T11:46:09.299720+00:00** 确认 `COMPLETE`、publicScore `600.0`
  与 latest-two 身份，但当时只有 1 局 validation、**0 局 public**；见
  `replay_catalog/references/submission-56277621-episode-snapshot-2026-09-16T1145Z.json`。
  未到 2h 窗口且没有公开对局，不作强度判断。
- **独立复核（2026-09-16 20:4x，第三方执行；只补证据，不改上方不可变台账行）**：对**在槽最强 V45**
  的直接 H2H —— seeds `5500–5507` × 双座位 = 16 局，**`0W/0D/16L`**（一局未胜），mean margin
  `−2497.2`，**8/8 seed 全负**（逐 seed `−4990/−1543/−1919/−2582/−4192/−1451.5/−1559/−1741`），
  Wilson95 `[0.0, 0.324]`，0 crash，`panel_resolution = RESOLVED`。两侧 main.py 均从登记 tar 解出并
  **逐字节校验身份**（h5 `bb352cc9…85b3` / 324,001 B；V45 `2536d41e…0d94` / 329,112 B）。
  证据：`src/agent/experiments/results/h5_vs_v45_promotion_control/{decision.json,h2h.jsonl,h2h_summary.json}`。
  ⇒ 该候选对控制 V44 是 `13W/10D/1L`，但对在槽 V45 一局未胜 ⇒ **本 artifact 不应继续占用 latest-two 槽位**；
  后续任何上传必须先在与 V45 的直接 H2H 中取胜。（seeds `5500–5507` 已消耗并登记进
  `seed_registry.do_not_reuse`。）
- **结论**：`UPLOADED_FAILED_PROMOTION_CONTROL`。这是自研行为增量，不是 V44 重包装，
  但上传后补做的在槽最强包门明确失败；不得继续等待 publicScore 来推翻该闭环否定证据，
  也不得把对 V44 的机制门写成晋级、公开榜或最终排名保证。

### ART-AHMED-V41-ISOLATED

- **Submissions/source**：`56227059`，上传于 `2026-09-14T08:56:33.793000Z`；完整上游 V41 隔离包，非根 production，非本轮模块移植候选。
- **身份**：本地 tar 仅包含 `main.py`，其 SHA-256 与本地 V41 提取物一致；CLI description 记录的源码/包哈希前缀均吻合。完整哈希与同刻 latest-two 见 `replay_catalog/references/onlyfarms-submission-closeout-2026-09-14.json`。没有下载服务器端归档，不能将前缀核对写成服务器全字节核验。
- **本地证据**：来源整包的旧 train screen 与后续 V39 移植消融分开；后者的装配缺陷不适用于这个完整来源包，也不能替它补造发布门禁。
- **线上证据**：CLI `captured_at` **2026-09-14T11:08:53.897647+00:00**：V41 **2681.3**、`56207479` **2494.7**，均 COMPLETE；只更新事实台账，不据此晋级、回退或判断收敛。
- **结论**：`PARTIAL_REVIEW`。补记标签标识证据提交，源码仍在 gitignored 路径，签出标签不能独立重建上传包。没有命名 incumbent；恢复通道保持关闭。来源与归因保留。


### ART-OSS-HERD-SAFE-2700 / ART-OSS-TWO-COINS-ISOLATED

- **Submissions/source**：`56178485` Herd-Safe（horizon 3）与 `56176853` Two Coins（horizon 2）；两份本地上传归档分别为 `dist/sub-herd-safe-2700-isolated-56178485.tar.gz` 和 `dist/sub-two-coins-isolated-56176853.tar.gz`。Herd-Safe fixture 在 `tests/fixtures/submissions/herd-safe-2700/`；Two Coins fixture 在 `tests/fixtures/opponents/oss-two-coins-lb-2650/`。
- **身份与差异**：`tests/t0_contract/test_latest_two_fixture_integrity.py` 固定：规范化的 `main.py`、`policy.py`、`router.py` 与 parsed action payload 相同；唯一有效配置差异是 `settings.json` 的 `sale_horizon` 为 3 或 2。不得把共享的 wrapper 层写成两包之间的因果差异。
- **本地证据**：`src/agent/experiments/results/oss_sale_window_h2h/{train,validation,holdout}.json`，各双座 8 seed：horizon 3 对 horizon 2 均 `8W/0D/0L`、零 crash，采集于 `2026-09-12T03:45:19Z`、`03:48:40Z`、`03:51:56Z`。这是诊断 H2H，不是 field-wide 或线上晋级证明。
- **线上证据与观察窗口**：observer CLI 快照为 Herd-Safe `2026-09-13T04:56:21.908976Z`、Two Coins `2026-09-13T04:57:24.719863Z`，均 COMPLETE。两个 8 局有界 raw manifest 分别在 `replay_catalog/references/onlyfarms-56178485-bounded-2026-09-13.json` 与 `onlyfarms-56176853-bounded-2026-09-13.json`，各已通过同目录 raw audit；结果为 `2W/0D/6L` 与 `2W/2D/4L`。样本不是完整 API 窗口，仍没有 `replay_catalog/submissions/<id>.json`。
- **已知风险或反证**：初次复盘时两包尚无 annotated `sub/` tag；2026-09-14 已补齐，见对应台账，不能再把缺 tag 当作现存事实。archive 根缺 `LICENSE.txt` 和有界 replay 窗口仍是独立限制；补 tag 本身不授予 incumbent 资格。
- **结论与适用边界**：`PARTIAL_REVIEW` / `WAITING_FOR_CONVERGENCE`。先完成 lineage、包重建和 replay catalog 审计，才可重新评估安全锚身份。
- **2026-09-14 指定变更（操作者决定）**：**不再指定任何命名 incumbent**。线上安全锚＝当前 latest-two 的两个槽位（`captured_at` **2026-09-14T00:12:36Z**：`56207479` aurax7 reactive-v4 **2559.5**、`56207467` Ahmed v40 **1770.0**）。`replay_catalog/submission_artifacts.json` 的 `current_incumbent_artifact_id` 置为 `null`，因此 `submission_guard` 会拒绝一切 restore（它只在该指针非空且被点名时才放行）——这是**有意冻结 restore 通道**，避免 2026-09-13 把 Hungarian 包拉回槽位的事故重演。本小节与 Two Coins 自此只作历史谱系记录，**不再是安全锚**。
### ART-AURAX7-REACTIVE-V4-ISOLATED

- **Submissions/source**：`56207479`；上传文件 `sub-aurax7v4-isolated.tar.gz`。早期“本机无原包、无 tag”的记录已被恢复补记取代：本地归档与 `sub/2026-09-13-aurax7-reactive-v4-isolated-56207479` 存在，完整身份与恢复限制见台账。
- **唯一策略变化**：隔离公开 notebook `aurax7/kaggriculture-shop-router-reactive-v4`。不是根 `main.py` 生产。
- **本地证据**：无本仓闭环门。不得写入 `tests/fixtures`。
- **线上证据与观察窗口**：上传 `2026-09-13 13:03:33.923000` UTC。CLI `captured_at` **2026-09-14T03:19:52Z** publicScore **2534.1** COMPLETE（同日 00:12Z 为 2559.5）。满 2h 已过。latest-two 与 `56207467` 配对。禁止按分钟轮换。公开分不是机制证明。
- **已知风险或反证**：catalog `replay_catalog/submissions/56207479.json` snapshot **2026-09-14T03:40:34Z**：本地 135 局（1 VALIDATION 自对弈），公开 **74W/7D/53L**，胜率 0.552；现金均值 99876 / 中位 96362 / 最小 45555。败局对手分散。不得写成已收敛。
- **结论与适用边界**：`PARTIAL_REVIEW`。challenger 观察；不授权替换 git 根生产。

### ART-AHMED-V40-ISOLATED

- **Submissions/source**：`56207467`；上传文件 `sub-v40-isolated.tar.gz`。早期“本机无原包、无 tag”的记录已被恢复补记取代：本地归档与 `sub/2026-09-13-ahmed-v40-isolated-56207467` 存在，完整身份与恢复限制见台账。
- **唯一策略变化**：隔离公开 notebook `ahmedberatozer/kaggriculture-v40`。不是根 `main.py` 生产。
- **本地证据**：无本仓闭环门。不得写入 `tests/fixtures`。
- **线上证据与观察窗口**：上传 `2026-09-13 13:03:07.310000` UTC。CLI `captured_at` **2026-09-14T03:19:52Z** publicScore **1814.8** COMPLETE（同日 00:12Z 为 1770.0）。满 2h 已过。与 `56207479` 同为 latest-two。公开 notebook `ahmedberatozer/kaggriculture-v40` 于 2026-09-14 pull `403 Forbidden`。首场公开败局不锁定 publicScore（同 `56114304`）。
- **操作者预测**（`captured_at` **2026-09-14T00:12:36Z**）：早期公开负局使 BT 上升变慢；操作者认为最终会靠近 `56207479`。这不是已测收敛，不能把两包写成同分，也不能用来轮换或缩短等待。
- **已知风险或反证**：catalog `replay_catalog/submissions/56207467.json` snapshot **2026-09-14T03:44:59Z** 为 `local_raw_only`：API 窗口 93 局里最近 32 局 **29W/1D/2L**。不得用 0.91 去比 v4 的 0.55。两场负：`kimuraaa` 分差 25702、`Junliang Ye` 分差 1068。
- **结论与适用边界**：`PARTIAL_REVIEW`。challenger 观察；不授权替换 git 根生产。

### ART-SALE-DEPTH-PRIORITY-E01

- **Submissions/source**：`56203590`；CLI 文件名 `submission-full.tar.gz`。原上传包未留存；`submission_artifacts.json` canonical 为 `RECONSTRUCTED`。无 `sub/` tag。
- **唯一策略变化**：Herd-Safe 2700 底盘上的残缺 Gluzdov 市场深度排序。`sale_horizon` 仍为 **3**（开源原件为 **5**）；删了 PLACE 动物弃权与 `projected_shed` 钳制。
- **本地证据**：开源原件对照筛为负；不得当晋级。
- **线上证据与观察窗口**：上传 `2026-09-13 09:04:47.443000` UTC。CLI `captured_at` **2026-09-14T00:12:36Z** publicScore **2187.5**，已离开 latest-two。
- **结论与适用边界**：`PARTIAL_REVIEW`。不授权生产或再传该残缺拷贝。

### ART-OSS-0909-ISOLATED

- **Submissions/source**：`56146840`；tag `sub/2026-09-10-oss-0909-isolated-56146840`；源 `add829c`；包 `dist/sub-oss-0909-isolated-56146840.tar.gz` / `sub.tar.gz`。
- **唯一策略变化**：隔离整包采用 `yhay81/shop-router-0909`（Apache 2.0）加上既有 ONLINE PASS 外壳。不合并 seven-turn / aurax7 / 0908，不调开局买麦，不是跨家族选择器。
- **本地证据**：`OSS-0909-ISOLATED-ADOPT-001`，seeds `4412–4603` vs 冻结买 30 King。holdout H2H `STRICTLY_BETTER` 60W/2D/2L Wilson `[0.871, 0.984]`；vs Tschinkel `INCONCLUSIVE`（`not_WORSE` 过）；vs aurax7 `STRICTLY_BETTER`；0 crash。seed 0 vs PASS 奖励 **195736.0**，`g0_pass_digest` `f86af8b5…`。`submission_guard` `allowed: true new challenger`。
- **线上证据与观察窗口**：上传 `2026-09-10 15:07:24` UTC（北京 23:07）。CLI 当时 PENDING，尚无 publicScore。满 2h 最早 `2026-09-10T17:07:24Z`（北京 09-11 01:07）。禁止按分钟轮换。单场公开败局不锁定上限（见 `56114304` 对 Kobe BRYANT 后回升）。
- **已知风险或反证**：人授权挤掉 King restore `56114315`。latest-two 现为 0909 + 买 16 / 留 0 `56120209`，没有冻结 King 安全槽。公开 BT 尚未收敛，本地 H2H 不是线上分数证明。
- **结论与适用边界**：`WAITING`。生产源码已是该包；线上评价未满窗。

### ART-KING-WHEAT-PROBE-Q32

- **Submissions/source**：`56114304`；夹具 `tests/fixtures/opponents/q32-buy32-hold5`。无 `sub/` tag。
- **唯一策略变化**：King 家族开局买 32 / 留 5（Q=32）。不是根 `main.py` 买 30。
- **本地证据**：对手台 G0 与 buy-30 King 不同 digest；seed 0 vs PASS 奖励 149105.0。未跑本卡 Wilson。
- **线上证据与观察窗口**：CLI `captured_at` **2026-09-10T03:43:09Z** publicScore **1962.5**（已挤出 latest-two，冻结）。操作者观察：该包是 King 家族线上峰值；早期输给 Kobe BRYANT 后靠后续胜局把分拉回。不得与活跃分排序。
- **已知风险或反证**：缺公开 catalog 复盘。不得把 WorkBuddy 买 6 分层写成已审计 catalog。不授权灌回生产或再传。单场公开败局不锁定 publicScore。
- **结论与适用边界**：`PARTIAL_REVIEW`。研究参考 Q=32；生产对照仍是买 30 源码。

### ART-PUBLIC-KING-V4E-RC4 restore `56114315`

- **Submissions/source**：`56114315`；与 `56079669` 同 canonical v3 `149971cf…`。
- **唯一策略变化**：无。incumbent restore。
- **本地证据**：生产根 `main.py` 买 30；seed 0 vs PASS 149105.0。
- **线上证据与观察窗口**：CLI `captured_at` **2026-09-10T15:07:28Z** publicScore **1867.0**。已被 `56146840` 挤出 latest-two（操作者授权）。
- **结论与适用边界**：`RESTORE_ONLY` / `PARTIAL_REVIEW`。不再占用安全槽。

### ART-KING-OPENING-WHEAT-BUY16-HOLD0

- **Submissions/source**：`56120209`；tag `sub/2026-09-09-king-opening-wheat-buy16-hold0-56120209`；夹具 `tests/fixtures/opponents/buy16-hold0`。
- **唯一策略变化**：King 家族开局买 16 / 留 0。不是源码买 30，也不是 Q=32。
- **本地证据**：对手台 G0 digest 与 buy-30 / Q=32 不同。未跑本卡 Wilson。
- **线上证据与观察窗口**：CLI `captured_at` **2026-09-10T15:07:28Z** publicScore **1250.5**（仍在 latest-two，与 `56146840` 配对）。
- **已知风险或反证**：缺 catalog。不得把该包当成生产对照或族外对手。
- **结论与适用边界**：`PARTIAL_REVIEW`。诊断对照；不授权复制到其他家族。

### ART-SHIP-MAIN-PRODUCTION

- **Submissions/source**：`55931105`；`exp/win/ship-main-production` @ `4010e04`；包 `dist/sub-ship-main-production.tar.gz` / `sub.tar.gz`。
- **唯一策略变化**：提交当时 `origin/main` 的 production 树本身——Kaggriculture 1.32.7、seat-1 `step` 缺失修复、`staged_cap2` + `terminal_sweep` + Hungarian、`opening_book=false`。**无** overlay / melon12 / yarn14。不是 `6ad08fe` restore。
- **字节等价性（2026-09-04 hash governance 复验）**：对 main `dfc2aa1` 的干净树重建，v1=`2e2accf6…`、v3=`75f57ccc…`；旧记录 `5199b0cd…` 无法复现，已在 registry 标为 `UNVERIFIED_LEGACY`，不再作为唯一身份依据。内容层等价由 v1/v3 支持；`PACKAGE OK` / `kaggle-selected callable: agent/2`（SUB-001 契约满足）。
- **本地证据**：`SHIP-MAIN-PRODUCTION-001`，seeds `20000–20035` vs 冻结 incumbent `6ad08fe`。smoke 4/4（Wilson [0.510, 1.000]，mean margin +4767）；validation 16/16（Wilson [0.806, 1.000]，mean +7195）；holdout 14/16（败 cluster `20025`/`20033`），Wilson [0.640, 0.965]，mean +4993，CVaR10 cand 56356.75 ≥ opp 54291.75；0 crash。release：default 543 passed / release 64 passed / boundary OK / smoke720 `[151593, 3000]`。`submission_guard` `allowed: true new challenger`。
- **线上证据与观察窗口**：上传 `2026-09-01 03:46:14` UTC（北京 11:46），最早复核点 `05:46:14` UTC。**公开窗已过**：至 `2026-09-01T15:24:59Z` 已约 11.6 小时、37 局（1 validation + 36 public）。publicScore **822.3**，且观测到活跃漂移（同日约 `07:20Z` 为 813.5，8h 内 **+8.8**）。
- **已知风险或反证**：
  - **不可与冻结分排序**。同刻快照中 `55599729` 914.2、`55475353` 931.4 等均已退出 latest-2，分数在退出时冻结（冻结假设已由 `replay_catalog/submissions/*.json` 复验，差值 0.0）。冻结分高于活跃分是"早期对手弱"的产物，不是策略优劣证据。
  - **同刻唯一可比对**是 `55772526`（830.5，仍在 latest-2 活跃期），差 8.2 分；而本包自身 8 小时就漂了 8.8 分 → 该差值**落在漂移噪声内，不可判定优劣**。
  - 不得把"本地打赢 `6ad08fe`"写成打赢 yarn14 `55611330`、tetsuya 或任何 leaderboard leader。
  - **未**在本 file-agent harness 里证明 seat-1 塌到约 3000 的崩溃（IsolatedFileAgent 下 incumbent seat-1 未塌）。在线 Kaggle 仍可能省略 seat-1 `step`，这是禁止 restore `6ad08fe` 的理由，但本门禁不是该缺陷的消融。
- **结论与适用边界**：可恢复、座位正确的 production challenger 已占住 latest-2 候选槽；本地对照为 STRICTLY_BETTER，公开分因漂移与冻结口径**无法给出排序**。若要与 `55772526` 做真实比较，必须再花提交槽位让两者在同一短窗口内被同时观测。

### ART-YARN-HERD14

- **Submissions/source**：`55611330`；`.wt_yarn_herd14` / `exp/win/yarn-herd14`；包 `dist/sub-yarn-herd14.tar.gz`。
- **唯一变化**：冻结 melon12（`55604954`：P3-port + dump_shed + melon 12）上 `yarn_branch_animals` 18→14。
- **本地证据**：seeds `18000–18035`。smoke vs dump 4/4 SB mean +7662。validation vs dump 13/16 SB mean +5207；vs melon12 5W/7D/4L INCONCLUSIVE mean +185。holdout vs dump **15/16** SB mean **+5627**；vs melon12 6W/7D/3L INCONCLUSIVE mean +1146；dump 局 CVaR10 现金 52388 ≥ dump 44215。0 crash。pytest 536 passed。package smoke OK。seed-0/220 步指纹与 melon12 相同（yarn 支线未触发）；seed 18020 全程 day≥12 指纹与 dump/melon12 均不同。
- **线上证据**：上传 `2026-08-19 00:42:37` UTC。CLI `2026-08-19T03:41:29Z` publicScore **886.2** COMPLETE。catalog `replay_catalog/submissions/55611330.json`：35 公开 **19W/16L**，我方 35 场 `max_quadrants=3`，land2 仅 day 8/9。已有公开败局，分视为上限锁定。
- **风险**：相对 melon12 本体大量平局；公开分低于 melon12 **888.4** 与 dump **914.2**。不得用分钟分轮换。`main` 未改。
- **结论**：本地对 live dump 过门，公开窗未过 melon12/dump；**不轮换、未合入 `main`**。

### ART-MELON12-PREREG

- **Submissions/source**：`55604954`；`.wt_melon12_prereg` / `exp/win/melon12-prereg`；包 `dist/sub-melon12-prereg.tar.gz`。
- **唯一变化**：冻结 overlay-forcesell 本体上 `melon_early_cap` 15→12。
- **本地证据**：专用 seed `16600–16635`；holdout vs production 16/16、incumbent 14/16、`55599729` 14/16 SB，forcesell mean +4752；0 crash。canonical `6d78b4ef…`，fingerprint `96efa724…`。
- **线上证据**：上传 `2026-08-18 16:32:14` UTC。CLI 约 23:19 UTC publicScore **903.4**；同刻 dump **906.7**、sticky **902.9**。catalog `replay_catalog/submissions/55604954.json`（`captured_at` 23:30 UTC）：37 场公开非自对弈 **19W/18L**，我方 reward mean 95466 / 对手 93185；API 窗口未宣称完整。18 场败局各对一名不同对手；margin 最差四场为 `vijaikm` −56479、`siman & bowwowforeach` −53447、`cjen07` −52013、`sky233` −40597。本窗口未抽到公开榜第一（カワシギ）。37 场我方 `max_quadrants=3`，第二象限解锁日 8（31）或 9（6），第三象限均在 day 12。本地打赢 dump 没有变成公开分领先 dump。
- **风险**：不得沿用 dump 的 8 场便利样本，也不得把 dump 三场败局的 day-8 单象限板当成 melon12 的典型公开败局。本窗口仍是混合场，不是对强手层的 Wilson 估计。
- **结论**：有限场上扰动，与当期启发式带重叠；**未合入 `main`**。

### ART-OVERLAY-FORCESELL

- **Submissions/source**：`55599729`；工作区 `.wt_overlay_window` / `exp/win/overlay-window`；包 `dist/sub-overlay-forcesell.tar.gz`。
- **唯一变化**：在冻结 P3-port 本体上，day≥8 每回合固定 `force_sell`（dump_shed），不再用 15-bucket lookup，也不把 day 8–14 的选项粘到终局以外的“表驱动”选择。
- **本地证据**：smoke seeds `14700–14703` 对 production/sticky `4/4` `STRICTLY_BETTER`。validation `14704–14719` 与 holdout `14720–14735` 各 96 局：对 production / incumbent / sticky 均为 `16/16`，0 crash/illegal；holdout mean paired margin 约 `+5732 / +10737 / +2424`。窗口化 overlay 与二次 sanitize 未过 sticky 门。
- **线上证据**：上传 `2026-08-18 11:24:56` UTC。CLI ~23:19 UTC publicScore **906.7**（16:32 UTC 快照曾 874.7）。仍在 latest-2。不得用 `CARD-EVAL-PUBLIC-WL` 的 8 场便利样本当该包胜率。
- **风险**：本地 16/16 对 sticky 仍可能是场强/种子块特异；未合入 `main`。
- **结论**：相对线上 lookup/sticky lineage 的唯一行为 challenger；公开分需 ≥2 小时与足够对局后再判断。

### ART-P3-LOOKUP

- **Submissions/source**：confirm `55575319` / `2c6ea81`；port `55594744` / `exp/win/p3-port` `3db76c2`。
- **唯一变化**：在 opening-book-off + terminal-sweep production 上启用 15-bucket `overlay_lookup`。port 把同一表接到当时 production。
- **本地证据**：confirm 三块相对 production `8W/0L`。port val/holdout 各 96 局：vs production/incumbent `STRICTLY_BETTER`，vs 冻结 P3 `INCONCLUSIVE`（mean 0）。
- **线上证据**：`55594744` CLI 2026-08-18 **940.9**（上传 06:59 UTC = 14:59 北京，`WAITING`）；restore `55594768` 同日约 17:47 北京 **883.5**；`55575319` 同日 **889.0**，已离开 latest-2。
- **风险**：本地强门没有等比例变成强手层效果。port 实现上 overlay 在 sanitize 之后，且选出的宏可能粘过 day 14。
- **结论**：lookup overlay 是真实小增益，不是夺冠级阶跃；**未合入 `main`**。后续 `ART-OVERLAY-FORCESELL` 在本地对 sticky port 为 `STRICTLY_BETTER` 后已另传 `55599729`。

### ART-TOP1-CAP2

- **Submissions/source**：`55475353` 原始 milestone；`55514254`、`55575310`、`55594768` 为同策略 lineage restore；`6ad08fe`。
- **唯一变化**：TOP1-JOINT 去掉迟到第四象限，保留 mixed herd、crew12 和三象限 cap2。
- **本地证据**：历史对 cap1 16/16 raw wins、cluster 8/8，0 crash。
- **线上证据**：原提交留存 publicScore `931.4`；两次 restore 在更晚场强下约 `889.9/894.7`。
- **结论（2026-09-13 重新指定）**：**`RETIRED_LEGACY` —— 不再是 `incumbent`，已撤销 restore 资格。**
  本 artifact 产自 Hungarian 时代，其冻结分 `931.4` 是在 2026-08 的弱对手池上取得的；
  它在当前场强下实测只有 **728.9**（`56205001`，`captured_at 2026-09-13T10:44:25.666704Z`）。
  保留此行仅作历史 lineage 与 restore 机制的事故档案。
- **为什么撤销（事故根因，2026-09-13）**：`AGENTS.md` 的规则是「latest-two 已不含冻结 incumbent 时允许 restore」。
  本行此前把 ART-TOP1-CAP2 标为 `incumbent`，于是 `56205001` 的 restore **在字面上合规**，
  却把槽内两件 2268.3 / 2219.8 的锚换成了 **728.9**。
  真实锚自 2026-09-07 起一直是隔离 OSS 拷贝（King → 0909 → Guru → Two Coins → Herd-Safe 2700），
  **「隔离拷贝才是线上锚，Hungarian artifact 不是」这条此前未落进台账**。现予更正。
- **事故后的指定记录**：`replay_catalog/submission_artifacts.json` 的
  `current_incumbent_artifact_id` 置为 `null`，冻结 restore 通道。现行指定必须读取 registry，
  不能由本历史复盘或旧 latest-two 重新命名 incumbent。

### ART-TOP1-JOINT

- **Submissions/source**：`55475042`、`55476302`；`c224927`；原始归档 SHA `b26f939d…`。
- **唯一变化**：YARN_STORE mixed herd、staged LAND_2/3/4、crew12、feed pickup batch2。
- **重复关系**：两次上传使用逐字节相同原始归档；第二次用于纠正第一次未收敛即被挤出的治理错误。
- **线上证据**：重提 38 场约 `19W/19L`，23/38 买第四象限；多约 6.8 峰值作物但未形成更高 margin。
- **结论**：第四象限具体实现不如三象限版本；不能把首次 5 场强表现当作收敛结论。

### ART-OPENING-OFF

- **Submission/source**：`55554071`；`5110519`。
- **唯一变化**：`opening_book=false`。
- **本地证据**：train `28/4`、validation `12/4`、holdout `13/3`；holdout CVaR10 低于 control。
- **线上证据**：最终约 `893.3`，与当期启发式家族处于相近 rating 带。
- **结论**：本地 Wilson 信号存在，但风险门曾失败，线上没有架构阶跃；不据此宣称固定 opening 普遍有害。

### ART-DISTILLED-V1

- **Submission/source**：`55498624`；`3382e86`。
- **唯一变化**：crop caps `wheat 40->50`、`melon 20->15`，strawberry 34 不变。
- **本地证据**：24 clusters `17W/7L`，Wilson low `0.508`；搜索和复验复用 seeds，存在选择偏差。
- **线上证据**：长期约 `926.1`，没有稳定超过 incumbent。
- **结论**：证明局部参数搜索可产生边际候选，未证明 scaling-law 蒸馏或独立泛化。

### ART-CAP1

- **Submissions/source**：`55471421` 原始；`55475147` restore；`970a8b4`。
- **唯一变化**：staged expansion OFF，最多一块付费土地。
- **线上证据**：同 lineage 两次动态分数约 `930.4` 与 `832.3`，直接展示匹配样本和时间场强噪声。
- **结论**：历史基线；不能按两次实例分数判断代码差异。

### ART-STRA-ACRE / ART-FERT-PAIR

- `ART-STRA-ACRE`：`55459330` 将一地 strawberry cap `12->18`；历史 12 clusters `10W/2L`，线上约 `826.1`。
- `ART-FERT-PAIR`：`55455634` 引入 strawberry settle-day WATER+FERTILIZE 配对并修复 hire 价格；5/5 seed 改善，线上约 `818.3`。
- **结论**：两者是早期生产管线增量，证据锚点已陈旧；保留历史意义，不作为当前晋级授权。

### ART-BROKEN-ENTRY

- **Submission/source**：`55397849`；`fbd29c3`。
- **事故**：入口绑定错误导致 720 回合空动作，三局余额均保持初始 3000。
- **结论**：作废；该分数不评价策略。事故促成真实入口 smoke 和 package audit。

### ART-AHMED-V49-ISOLATED

- **Submissions/source**：`56344682`（`sub-v49-isolated.tar.gz`，上传
  **2026-09-19T01:07:14.877000+00:00**，由操作员本人提交）。
- **身份边界**：这是隔离 Ahmed V49 整包，按当前目标口径**不算自研成果**、不得作为自研上传候选；
  它在本复盘观察窗口曾占据 latest-two，也可作为冻结考官候选；这不授予命名 incumbent 或族外独立性。上方不可变台账行不因本复盘改写。
- **线上读数**（publicScore 是随局数漂移的外部观察，不是机制证明；快照见
  `replay_catalog/references/leaderboard-view-2026-09-19T0557Z-ours-and-top.json`）：
  上传后首次读数 1187.1（完整时刻须在 `EXPERIMENT_HISTORY.md` 的 2026-09-19 归档核验，不单独引用）→ **04:03Z 2555.9** → **05:57Z 2608.5** → **07:21Z 2597.3**（`kaggle competitions submissions` JSON，`captured_at` 2026-09-19T07:21Z UTC；较上一次读数回落 11.2），榜位 rank 522 / 9491 队。2 小时观察窗已满（上传于 01:07Z），但回落本身不构成轮换理由：当时 latest-two 为 `{56344682, 56289850}`，`current_incumbent_artifact_id` 为 `null`，restore 通道冻结。
- **包内容复核（2026-09-19，`CARD-TAPE-COMPILER-LAYER-20260919` 顺带做）**：`dist/sub-v49-isolated.tar.gz` 内只有一个 `main.py`，sha256 `7d5777978465…` 与登记 `source_sha256` 一致；共 4,137 行、352 个函数、无 `actions.json`，import 含 `base64`/`zlib`（内嵌编码载荷）。**它不是仓库根 `main.py` 打出来的包**（后者是 `yhay81/shop-router-0909` 的 224/257 逐字节派生 + 我们 22 行），因此这条血统不能从 clone 重建，该限制不因分数提高而消失。
  同期 latest-two = `{56344682 V49, 56289850 V46 2360.0}`；登记表 `current_incumbent_artifact_id`
  仍为 `null` ⇒ restore 通道保持冻结。
- **与榜首的距离**：05:57Z 榜一 `Majkel1337` 3269.0、`DSM` 3146.4、`SpaTaro` 3122.0，我们落后约 660 分。
  按 `CARD-RATING-SCHEDULE-FIT-20260919` 拟合的 161.4 分/natlogit 标度约合 4.1 natlogit，
  且该档队伍与我们采样的结果图之间零重叠，所以这个分数差不可兑换成"赢多少局"的承诺。
- **收敛状态**：增量从 +1368.8／约 2.4h 衰减到 +52.6／约 1.9h。按衰减外推它会在 26xx 附近进入平台，
  但这是当时的外推，不是收敛测量，也不延用为当前状态；不能据早期冲高轮转槽位或单次读数判优。
- **仍未满足的观察条件**：公开对局数是否足够未实测（04:20Z 抓到的目录为 54 局，含 1 局自我对弈）；
  恢复观察时先现查局数与是否出现非自我对弈败局，不得四舍五入当作满足。

### ART-OSS-PEAK-FARM-20260920 / ART-OSS-COUNTERING-BIG3-20260920

- **Submissions/source**：Peak Farm `56380562`；Countering Big 3 `56380573`；两者均由本地 `dist/` 单文件隔离包上传。
- **上传原因**：操作者指出当前 8/16/24 seed 门禁低功效，可能无法检出小效应，且 V49 线上读数快速恶化；因此明确授权把 `6W/2L` 与 `5W/3L` 两个混合信号候选上传观察后效。
- **本地证据边界**：Peak Farm 对 V49 为 `6W/0D/2L` seed clusters；Countering 为 `5W/0D/3L`；均 0 crash、未过严格 Wilson 门。该事实不得改写成“本地已证明打赢 V49”。
- **上线状态**：两者上传后均为 `PENDING`，latest-two 已变为 `{56380573, 56380562}`。至少等 2 小时并取得足够公开局后再评价，不按 PENDING 或早期 publicScore 做轮换。
- **方法信号**：Peak Farm 主张 zero-idle wheat micro-cycle 与 day-11 sheep commitment；Countering 主张反 22-wheat shock、羊毛抢跑和番茄/甜瓜分散。作者自报结果未独立复现。

### ART-OSS-V50-EARLY-YARN-20260920

- **Submission/source**：V50 `56383801`；来源 `ahmedberatozer/kaggriculture-v50-early-yarn-commit`；本地 `dist/oss-v50-early-yarn-20260920.tar.gz`。
- **本地门禁**：对 V49 `56344682` 为 `8W/0D/0L` seed clusters、`16W/0D/0L` games、0 crash，Wilson lower `0.6756`；固定 probe fingerprint `57d16ec0...02c1d908`；submission guard 放行。
- **上线状态**：上传 **2026-09-20T06:46:54.087000+00:00** 后为 `PENDING`，latest-two `{56383801, 56380573}`，剩余 2。至少等 2 小时并取得足够公开局后再评价。
- **证据边界**：这是 V50 整包相对 V49 的本地闭环胜利；`v233x` day-11 yarn/sheep commit 与 `weedlag` weed-blocked replay 仍未单独消融，不能写成独立因果已证。

### ART-V7-M1-ONTO-PIPE18-20260923

- **Submission/source**：`56470272`；候选为 Pipe18 上移植
  `aurax7/kaggriculture-shop-router-reactive-v7` 的
  `advance_sales -> frontload` 市场层，包
  `dist/sub-v7m1-onto-pipe18-isolated.tar.gz`。
- **Git/identity**：远端候选提交 `f016851c5296899003d35fd563eaf6c7983a1e32`；
  `source_sha256=60b1a32efd706084e902a39f2c1d3d1cd81c08068264f454d2e3db50330e3114`；
  package SHA-256
  `2491348465b26d978f946accb0f3e8c35fe6913bc516dfcdfcafab90d6bae4fb`；
  canonical v1/v2/v3 分别为
  `d353edc0...eeff6a` / `071dff1...bdb55c` /
  `2c84e108beb2901fb51b28ffa0be80f490a79a856171063622252de2d3f60935`。
- **本地证据边界**：相对 Pipe18 的 pooled 16 seed clusters 为
  `13/0/3`、paired `0.8125`、Wilson lower `0.570`，但均值 margin
  只占父包现金约 `0.73%`，未通过 `1.0%` magnitude floor；相对 V50
  为 `14W/0D/2L`，而 Pipe18 parent 同块为 `16W/0D/0L`。这是经特别授权的
  observation challenger，不是严格晋级证据。
- **运行验收**：隔离归档仅含 `main.py`；source compile 通过；隔离 seed 0
  对 PASS 完成 720 steps、`DONE`、无异常，行为 digest
  `2a9f8dba06a47adb0dc353da511dd07e5cc755e4dcb867efba2b6826ae4d87a4`。
- **线上观察**：上传时间
  `2026-09-22T17:11:14.837000+00:00`；本次 CLI 查询
  `2026-09-22T17:20:24.7720555Z` 返回 `COMPLETE`、publicScore
  `600.0`。该观察未达到替换 incumbent 的条件，也不能由单一 publicScore
  反推出具体机制原因。
- **追溯说明**：`archive/win/v7-m1-onto-pipe18` 指向
  `4771a360`，与 `f016851` 是相同树内容的不同提交对象；规范 submission tag
  另指向 `f016851`。artifact registry 中不把它标为 restore eligible。

### 其余历史 artifacts

`ART-TERMINAL-SWEEP`、`ART-HYBRID-CROP`、`ART-INCUMBENT-LOCK`、`ART-HERD13`、`ART-LIVE-RECOVERY` 仅保留台账和 `EXPERIMENT_HISTORY.md` 中已有证据，不在缺少统一复盘口径时重写结论。`ART-DIAGNOSTIC` 标为 `LEGACY_NO_REVIEW`。

## 4. 维护规则

- 实际上传后立即增加台账行。上传身份、时间和当时观察不因后效改写；新审计或恢复证据追加带日期的更正/复盘，当前状态留在 RESEARCH。CLI `date` 是 UTC：换算北京时间须 +8，禁止把无后缀时刻当本地时间。墙钟至少等 2 小时并攒够对局，仍须看 W/L，不得按分钟分轮换；早期冲高或首场败局都不自动授权再传。
- 重提不创建虚假的新策略结论。逐字节相同写 `exact resubmit`；同策略重新打包写 `same-strategy rebuild`。
- artifact review 只引用已审计 replay、catalog、结果 JSON 和带时间范围的线上观察。缺证据写 `LEGACY_NO_REVIEW`。
- 自身 replay 必须分别记录上传时间/包哈希、观察的 latest-two、完成 public 局与 validation self-play、W/D/L、窗口与收敛状态；episode listing 数量不是已审计胜负。开源源码来源和 top-tier replay 不混入自身分布。
- 候选研究、预注册和失败过程属于 `RESEARCH.md`/`EXPERIMENT_HISTORY.md`，不进入本文件。
