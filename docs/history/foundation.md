# Historical records: foundation

> ARCHIVED: 原记录逐段保留。旧文中的当前状态、PLAN_READY、执行指令和榜单只属于原时点，不构成现行授权。
> 路线解释和结论更正见 [研究历史索引](../EXPERIMENT_HISTORY.md)，当前状态见 [RESEARCH](../RESEARCH.md)。
> 原文中的仓库路径以仓库根目录为基准；缺少 captured_at/source/kind 的外部观察不可引用。

## 本卷目录

- [Kaggriculture Experiment History](#eh-000)
- [2026-09-18 - Stable top-50 high-quality replay census accepted as data](#eh-002)
- [2026-09-17 - Expansion reconnect contract accepted as foundation](#eh-004)
- [2026-09-17 - V46 deep tail refresh confirms coarse-only reject](#eh-005)
- [2026-09-17 - Pipe7 opening microstructure rejected at instrumentation](#eh-006)
- [2026-09-17 - V46 loss refresh attribution confirms previous reject](#eh-007)
- [2026-09-17 - V46 public loss attribution rejected as production entry](#eh-008)
- [2026-09-17 - V46 module attribution accepted as diagnostic](#eh-012)
- [2026-09-12 CARD-0909-LOSS-MECHANISMS](#eh-034)
- [2026-09-10 CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL](#eh-037)
- [2026-08-26 Replay evaluator invalidation](#eh-039)
- [2026-08-17 P3 lookup、P5 daily beam 与 foundation oracles](#eh-043)
- [2026-08-15 P2 未预注册实验：resource-oracle-001（POSTHOC RECLASSIFIED）](#eh-050)
- [15. P0 速查清单（E0–E2 必过；动物三项移至 E3）](#eh-051)
- [16. 文档—代码漂移登记（2026-08-12 接管复核）](#eh-052)
- [17. 从边界文档迁入的历史材料](#eh-053)
- [18. 从 MODELING 迁入的日期型实验结果](#eh-054)
- [21. Maintenance fallback rejected; switch lane（2026-08-15）](#eh-057)
- [22. Re-verification of suspected-wrongly-killed candidates: no survivor（2026-08-16）](#eh-058)
- [Archived pre-King research index (baseline migration 2026-09-08)](#eh-062)
- [1. 当前状态](#eh-063)
- [2. 路线组合看板](#eh-064)
- [3. 关键路线结论](#eh-065)
- [4. 当前研究卡片](#eh-066)
- [5. 滚动目标与计划模式](#eh-067)
- [6. 维护规则](#eh-068)
- [Kaggriculture Research Portfolio](#rs-000)
- [组合判断：这张卡之后没有自动登记新卡（2026-09-19 12:25Z）](#rs-007)
- [当前研究卡状态（2026-09-19，close game decider：势均力敌的局到底输在哪）](#rs-011)
- [当前研究卡状态（2026-09-19，rating schedule fit：榜分比我们的战绩低约 320 分，但只在自己池子里可测）](#rs-016)
- [模块可移植性三步法收口（2026-09-19）](#rs-017)
- [当前研究卡状态（2026-09-19，功效审计：小效应未检出不等于无效）](#rs-018)
- [当前研究卡状态（2026-09-19，固定面板校准：把量尺本身先校准）](#rs-021)
- [当前研究卡状态（2026-09-19，chassis gap attribution：两条已命名机制都被否）](#rs-022)
- [当前研究卡状态（2026-09-18，Stable top-50 high-quality replay census）](#rs-028)
- [当前研究卡状态（2026-09-17，V46 deep tail refresh）](#rs-032)
- [当前研究卡状态（2026-09-17，Pipe7 opening microstructure）](#rs-033)
- [当前研究卡状态（2026-09-17，V46 tail loss attribution）](#rs-034)
- [当前研究卡状态（2026-09-17，V46 loss refresh attribution）](#rs-035)
- [当前组合判断（2026-09-17，no PLAN_READY）](#rs-036)
- [当前研究卡状态（2026-09-17，V46 public loss attribution）](#rs-037)
- [当前研究卡状态（2026-09-17，V46 module attribution）](#rs-041)
- [当前研究卡状态（2026-09-15，最新）](#rs-065)
- [当前研究卡状态（2026-09-15）](#rs-066)
- [User-requested observer maintenance (2026-09-13)](#rs-067)
- [1. 当前状态](#rs-068)
- [2. 路线组合看板](#rs-069)
- [3. 关键实现与证据边界](#rs-070)
- [4. 当前研究卡片](#rs-071)
- [5. 滚动目标与计划模式](#rs-072)
- [6. 维护规则](#rs-073)

<a id="eh-000"></a>
<!-- BEGIN ORIGINAL eh-000 -->
# Kaggriculture Experiment History


<!-- END ORIGINAL eh-000 -->

<a id="eh-002"></a>
<!-- BEGIN ORIGINAL eh-002 -->
## 2026-09-18 - Stable top-50 high-quality replay census accepted as data

- **Card / branch**: `CARD-STABLE-TOP50-HQ-REPLAY-CENSUS` /
  `exp/win/stable-top50-hq-replay-census`; `DIAGNOSTIC`, not submission capable.
- **Question**: whether a stable top-50 cohort can provide a dated, audited,
  non-saturated reference panel for the next self-research question.
- **Protocol**: preregistered from `a2d99d9` using the
  `2026-09-12` and `2026-09-17` leaderboard snapshots, top=50, minimum span
  two days. The resulting seven team IDs were used for a bounded current
  read-only scan; up to two losses per team, scan limit 20, loss margin at
  least 500, winner required in the current query boundary. No production,
  training, closed-loop H2H, package, or upload.
- **Result**: the frozen cohort spans 4.64 days. Six members remained in the
  current top-21 query boundary; one was not broadened. The scan retained 12
  qualifying top-seat losses from 35 audited raw replays. Phase medians were
  `CREW_8/HERD_10/LAND_2` at day 6, `CREW_10` at day 8.5,
  `CROPS_40/LAND_3` at day 9, and liquidation at day 27. Macro pairwise
  similarity was zero in the day4-to-day10 segments, which is descriptive
  variation only.
- **Decision**: `DIAGNOSTIC_ACCEPT_DATA`. The panel is suitable for one
  narrowly preregistered next question, not for mechanism attribution,
  opponent-gate claims, production, or upload. After consecutive diagnostic
  cards, the next move is portfolio synthesis before any new non-production
  `PLAN_READY`.
- **Evidence**: `replay_catalog/references/stable-top50-hq-2026-09-18.json`,
  `stable-top50-hq-selection-2026-09-18.json`,
  `stable-top50-hq-phase-profile-2026-09-18.json`,
  `stable-top50-hq-branch-profile-2026-09-18.json`, and
  `src/agent/experiments/results/stable_top50_hq_replay_census/`.


<!-- END ORIGINAL eh-002 -->

<a id="eh-004"></a>
<!-- BEGIN ORIGINAL eh-004 -->
## 2026-09-17 - Expansion reconnect contract accepted as foundation

- **Card / branch**: `CARD-EXPANSION-RECONNECT-CONTRACT` /
  `exp/win/expansion-reconnect-contract`; `FOUNDATION`, not submission capable.
- **Question**: whether the day6-to-day9 expansion gap can be expressed as a
  fail-closed reconnect interface before any option extraction or production
  candidate is attempted.
- **Protocol**: preregistered a read-only extractor over the audited V46 recent5
  selection. No production code, closed-loop games, new seeds, package, upload,
  or reward-based strategy choice. The V46 submission catalog audited as
  `REPLAY CATALOG OK: 86 episodes`.
- **Result**: `tools/expansion_reconnect_contract.py` extracted day6/day9 state
  vectors for all five selected rows, with `missing_fields=0` and
  `interface_accept=true`. The accepted future boundary is
  `start_step=144`, `candidate_end_step=216`, `reconnect_check_step=216`, with
  parent continuation from `216..719` unless a future card defines a later
  reconnect point.
- **Decision**: `DECIDED_ACCEPT_FOUNDATION_CONTRACT_ONLY`. This creates a
  measurable interface for future option extraction, but it does not implement
  an option, estimate value, authorize a production candidate, or permit upload.
- **Evidence**: `src/agent/experiments/results/expansion_reconnect_contract/`.


<!-- END ORIGINAL eh-004 -->

<a id="eh-005"></a>
<!-- BEGIN ORIGINAL eh-005 -->
## 2026-09-17 - V46 deep tail refresh confirms coarse-only reject

- **Card / branch**: `CARD-V46-DEEP-TAIL-REFRESH` /
  `exp/win/v46-deep-tail-refresh`; `DIAGNOSTIC`, not submission capable.
- **Question**: after the 2026-09-17T05:35:17.513231+00:00 episode snapshot
  added V46 public losses `109928242=-482`, `109930087=-939`, and
  `109935956=-1880`, do those fresh deeper losses overturn the prior
  no-local-family attribution decision?
- **Protocol**: preregistered the three fresh losses before raw replay analysis.
  The current V46 API window was synced and audited as
  `REPLAY CATALOG OK: 86 episodes`; previously analyzed losses were allowed only
  as context and guardrails. Two later losses downloaded during sync
  (`109935614=-1023`, `109938804=-240`) were recorded as non-decision extras.
- **Result**: fresh-only attribution produced 13 recurring coarse families and
  4 visible-price/request gate hits: WHEAT buy cash `ours_more`, WOOL sell cash
  `ours_more`, STRAWBERRY sell cash `ours_more`, and WHEAT sell cash
  `ours_more`. All are all-game aggregates, mostly "we bought/sold more but
  still lost"; all three fresh losses have no pre-final shed/inventory leftover
  delta. Two final market order lists are identical and the third has the same
  final order multiset in a different order. The deepest loss was already down
  `-1732` by step 288.
- **Decision**: `DECIDED_CONFIRM_PREVIOUS_REJECT_COARSE_ONLY`. The deeper tail
  replay window is valid fresh evidence but does not nominate a local,
  continuation-preserving production-candidate mechanism. No production,
  package, upload, or latest-two change.
- **Evidence**: `src/agent/experiments/results/v46_deep_tail_refresh/`.


<!-- END ORIGINAL eh-005 -->

<a id="eh-006"></a>
<!-- BEGIN ORIGINAL eh-006 -->
## 2026-09-17 - Pipe7 opening microstructure rejected at instrumentation

- **Card / branch**: `CARD-PIPE7-OPENING-MICROSTRUCTURE` /
  `exp/win/pipe7-opening-microstructure`.
- **Question**: whether a self-developed, Pipe7-native WHEAT opening
  microstructure could turn the V46/Pipe7 opening source diff into a
  deployable production candidate without adopting V46 as a package.
- **Protocol**: frozen Pipe7 repaired parent
  `src/agent/experiments/results/oss_late_v45_screen/pipe7_repaired_main.py`
  with parent SHA-256 `5f558cd3...8b95d0`; instrumentation seeds
  `6252-6255`, both seats, opponents Tschinkel, King, and Two Coins. Later
  Stage P, validation, Stage S, and Pipe7 promotion blocks were gated behind
  instrumentation.
- **Result**: candidate build and parent identity passed. Instrumentation was
  24/24 `DONE/DONE`, hard failures 0, `opening_errors=0`. Step 1/2 behavior
  differed in every seed cluster (`48` same-protocol action differences), but
  the preregistered hard gate required a step-0 exact opening transform and it
  occurred in `0/4` seed clusters.
- **Decision**: `DECIDED_REJECT_INSTRUMENTATION_NO_STEP0_TRANSFORM`. Stage P
  `6256-6263`, validation `6264-6271`, Stage S `6272-6279`, and Pipe7
  promotion `6280-6295` stayed unread and are closed. No production, package,
  upload, or latest-two change. The observed step1/2 difference is diagnostic
  only and cannot be used to drop the failed step0 gate post hoc.


<!-- END ORIGINAL eh-006 -->

<a id="eh-007"></a>
<!-- BEGIN ORIGINAL eh-007 -->
## 2026-09-17 - V46 loss refresh attribution confirms previous reject

- **Card / branch**: `CARD-V46-LOSS-REFRESH-ATTRIBUTION` /
  `exp/win/v46-loss-refresh-attribution`; `DIAGNOSTIC`, not submission capable.
- **Question**: after V46's audited public window added three new small losses,
  do those new losses overturn the prior no-local-family attribution decision?
- **Protocol**: replay catalog `replay_catalog/submissions/56289850.json`
  audited against raw. The first five losses were treated as already-consumed
  diagnostic data; only the new losses `109888341`, `109889419`, and
  `109890106` could change the decision.
- **Result**: new margins were `-68/-615/-482`. New-only recurring sell/buy
  deltas exist, but all three new losses have matching final market orders
  between our seat and the opponent, no pre-final shed/inventory leftover delta,
  and visible-price/request deltas that are not realized counterfactual value.
- **Decision**: `DECIDED_CONFIRM_PREVIOUS_REJECT`. No production candidate is
  nominated from V46 public loss attribution; do not keep expanding this
  diagnostic unless a qualitatively new failure appears. No production, package,
  upload, or latest-two change.
- **Evidence**: `src/agent/experiments/results/v46_loss_refresh_attribution/`.


<!-- END ORIGINAL eh-007 -->

<a id="eh-008"></a>
<!-- BEGIN ORIGINAL eh-008 -->
## 2026-09-17 - V46 public loss attribution rejected as production entry

- **Card / branch**: `CARD-V46-PUBLIC-LOSS-ATTRIBUTION` /
  `exp/win/v46-public-loss-attribution`; `DIAGNOSTIC`, not submission capable.
- **Question**: whether the five audited small-margin public losses for V46
  contain a repeated, local, self-developable mechanism family that should seed a
  future production candidate.
- **Protocol**: audited V46 catalog `replay_catalog/submissions/56289850.json`
  plus raw public loss episodes `109879815`, `109881854`, `109885085`,
  `109886164`, and `109887244`. No fresh seeds, production changes, package
  build, upload, or convergence claim.
- **Result**: all five losses were tiny margins (`-166/-57/-112/-710/-83`).
  Repeated sell/buy quantity deltas exist, but final market orders match within
  each episode, there is no pre-final shed/inventory leftover delta, and the
  visible-price cash signs are mixed rather than a local repair.
- **Decision**: `DECIDED_REJECT_NO_LOCAL_REPEATED_FAMILY`. Do not open a
  production card from these five losses; the result is replay correlation, not
  counterfactual value. No production, package, upload, or latest-two change.
- **Evidence**: `src/agent/experiments/results/v46_public_loss_attribution/`.


<!-- END ORIGINAL eh-008 -->

<a id="eh-012"></a>
<!-- BEGIN ORIGINAL eh-012 -->
## 2026-09-17 - V46 module attribution accepted as diagnostic

- **Card / branch**: `CARD-V46-MODULE-ATTRIBUTION` /
  `exp/win/v46-module-attribution`; `DIAGNOSTIC`, not submission capable.
- **Question**: after V46's unsettled public window made its local Pipe7 H2H
  insufficient as a release or control-ranking conclusion,
  which visible V46 module carries the local direct advantage and which direction
  should seed the next self-developed production card?
- **Protocol**: frozen V46 source was used to build `v46_full`, `v46_no_open`,
  `v46_no_race`, and `v46_no_advance`; Pipe7 repaired was included as diagnostic
  anchor. Fresh seeds `6152–6159`, both seats, opponents Pipe7 direct,
  Tschinkel, King, and Two Coins; no validation/holdout/upload split.
- **Result**: 320/320 cells completed with zero crash. Against Pipe7 direct:
  full V46 `7W/0D/1L`, no-open `7W/0D/1L`, no-race `1W/0D/7L`,
  no-advance `8W/0D/0L`. Heterogeneous opponents were saturated wins for all
  variants and cannot rank or promote. Aligned shifts show race-family removal
  caused 6 seed-cluster regressions versus full V46; sale-advance removal caused
  no regressions and one improvement.
- **Decision**: `DECIDED_ACCEPT_DIAGNOSTIC_RACE_FAMILY_SIGNAL`. Next production
  work should inspect Pipe7-vs-V46 race/mirror semantics and preregister a
  self-developed Pipe7-based candidate from a fresh branch. No upload, package
  promotion, V46 superiority claim, or seed reuse is authorized.
- **Evidence**: `src/agent/experiments/results/v46_module_attribution/`.


<!-- END ORIGINAL eh-012 -->

<a id="eh-034"></a>
<!-- BEGIN ORIGINAL eh-034 -->
## 2026-09-12 CARD-0909-LOSS-MECHANISMS

- 假设：0909 可恢复失败集中在少数命名公开状态机制，分层计数足以写出 ≤8 条 option 草稿。不搜盘、不占新 Wilson 种子。
- 实现：`exp/win/0909-loss-mechanisms`；`tools/loss_mechanisms.py`；IsolatedFileAgent 加载根 0909。公开层 `56146840`（TeamNames 仍为 `Hoo Woo`）。top-10 最近 3 局对照之外，另采每队最多 8 场现金败局（扫描最近 20 场公开局）。
- 结果：闭环复录 28/28 奖励吻合，墙钟 149.047 s。公开 0909 败局 82；多数命名旗标 82/82 常亮，不是败局特有。`tomato_invest` / `idle_labor` 在 0909 败局里为 0。top-10 败局 69（`captured_at` **2026-09-12T14:08:35Z**）：胜者座位 `tomato_invest` 51/69、`execution_noop` 9/69。草稿 8 条：continuation + F1/F3/F4/`cow_sheep_swap`/`execution_noop`/`feed_gap`/`labor_schedule`。番茄未进草稿。根包未改。
- 决策：`DECIDED_ACCEPT_DIAGNOSTIC`。`STOP_AND_REPORT`，没有 `PLAN_READY`。不得自动开 Stage 1。证据 `src/agent/experiments/results/0909_loss_mechanisms/`。


<!-- END ORIGINAL eh-034 -->

<a id="eh-037"></a>
<!-- BEGIN ORIGINAL eh-037 -->
## 2026-09-10 CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL

- 假设：相对生产买 30，冻结买 32 / 留 5 在 Tschinkel 与至少一个身份指纹不同的货架对手上，对每个对手都 `STRICTLY_BETTER`（配对相对对照）。
- 实现：`exp/win/buy32-hold5-out-of-family-panel`；`tools/out_of_family_panel.py`；候选夹具 `tests/fixtures/opponents/q32-buy32-hold5/main.py`；对照根 `main.py`；面板 `tschinkel-router` + `oss-shop-router-0909`。
- 结果：train seeds `4206–4269`，512 局，0 crash。Tschinkel 配对 0W/33D/31L、Wilson `[0.167, 0.377]`、`WORSE`。0909 配对 0W/60D/4L、Wilson `[0.352, 0.589]`、`INCONCLUSIVE`。validation / holdout 未读。根 `main.py` 未改。0909 的 60 平是「候选与对照都输给 0909」，不是两人对打打平：逐局现金没有一局相等；买 32 对 0909 为 0W/0D/128L（最小分差 5204）；买 30 对 0909 为 8W/0D/120L。对 Tschinkel：买 30 逐局 120W/0D/8L（seed 均值 0.938），买 32 为 58W/0D/70L（0.453）。
- 决策：`DECIDED_REJECT`。不上传，不把买 32 / 留 5 写入生产，本出族假设关闭。开局买麦局部扰动封死（Hooke–Jeeves 买/留格子选出买 16 / 留 0、买 16 线上崩、买 32 族外对 Tschinkel 从 0.938 掉到 0.453）。族外面板保留为 King 家族变体的常设上传前门。`oss-shop-router-0909` 许可证 `UNVERIFIED`，不得进包。证据 `src/agent/experiments/results/buy32_hold5_out_of_family_panel/`。


<!-- END ORIGINAL eh-037 -->

<a id="eh-039"></a>
<!-- BEGIN ORIGINAL eh-039 -->
## 2026-08-26 Replay evaluator invalidation

The frontier/oracle stage2 battery is retained as historical process evidence
but marked `INVALID_REPLAY`: the pre-repair evaluator read `steps[step]`
instead of the action row `steps[step+1]`, and used a non-deterministic seed
fallback. The repair is implemented on `main`; no old conclusion authorizes
promotion or upload. Reproduction remains blocked until the original audited
raw episodes are restored and rerun under the unchanged preregistration,
control, seed split, and thresholds. See
`src/agent/experiments/results/stage2_replay_invalidation.json`.

> **读取方式**：接管时不要顺序通读本文；先读根目录 `AGENTS.md` 与 `RESEARCH.md`，再用实验 ID、commit、submission ID 或假设关键词搜索。当前代码/config 与归档冲突时，以可执行证据复核并在 `RESEARCH.md` 登记。
>
> **导航**：§15 是早期 P0/E0–E2 清单；§16.1–16.18 是机制漂移、cap2、路由和线上复盘；§16.19 是离线搜索与蒸馏战役；§16.20 是长窗口三象限复核。§17 保存从提交台账与 replay 治理迁入的旧报告/快照；§18 保存从 MODELING 迁入的日期型实验结果。
>
> 本文永久保存从 BLUEPRINT 迁出的施工、漂移、实验和复盘记录。
> Owner：研究负责人；更新触发：已完成实验的最终证据归档；生命周期：append-only archive。
> 当前决策与下一步只看 `RESEARCH.md`；实施契约只看 `BLUEPRINT.md`；本文不得作为线上晋级授权。
> 2026-08-14 迁移时保留原 §15/§16 编号，便于旧代码注释、提交记录和 Git 历史继续定位。


<!-- END ORIGINAL eh-039 -->

<a id="eh-043"></a>
<!-- BEGIN ORIGINAL eh-043 -->
## 2026-08-17 P3 lookup、P5 daily beam 与 foundation oracles

- `CHAMP-P3-CONFIRM`：`sub/2026-08-17-p3-lookup-55575319` -> `2c6ea81`。15-bucket overlay 在 confirm/validation/holdout 三块均相对 production `8W/0L`，mean paired margin 约 `+6437/+6209/+7378`，CVaR 门通过，0 crash；上传为 `55575319`。长期 publicScore 约 `941.5`，显示有限线上改善而非本地 24W/0L 所暗示的架构阶跃。该 port 未合入 `main`。
- `CHAMP-P5`：`archive/win/p5-daily-beam` -> `7937c59`。micro 通过；4-seed probe 与 4-seed calibration 后停止，三个 terminal evaluator 对未来 margin 的 mean Spearman 约 `-0.025`；720 train 未运行，后续 splits 未读。归档 decision 的 `NO_ORACLE_GAP` 应解释为 `PROBE_REJECTED / TERMINAL_EVALUATOR_NOT_PREDICTIVE`，不关闭 beam/search 家族。
- `foundation-oracles-v1`：`archive/win/foundation-oracles-v1` -> `580fb62`。Atlas 完成 1k 状态、0 crash，但 pooled correlation 被退化 generator 抬高；市场 engine micros 通过，简化 WHEAT DP 未接生产；路径 benchmark 上 BFS=A* 10,010/10,010，Hungarian gap 来自不同 cost objective。资产由归档 tag 保存，不整体合入约 29k 行派生结果。


<!-- END ORIGINAL eh-043 -->

<a id="eh-050"></a>
<!-- BEGIN ORIGINAL eh-050 -->
## 2026-08-15 P2 未预注册实验：resource-oracle-001（POSTHOC RECLASSIFIED）

- 治理状态：commit `84646c7` 在候选实现和结果产生前没有独立 preregistration；不得事后补写伪 prereg。原始结果保留，新增 `resource_oracle_decision.json` 记录解释边界。
- 实际实现：并非时间展开 resource DP，而是120个静态整季 posture 的粗网格枚举；估值没有逐日现金、cohort、分品shed周转、crew任务容量或animal/feed联合状态。固定日期 schedule 只复用了合成 option 标签和边界检查，不能称为官方机制等价。
- 闭环结果：candidate固定 posture 对当前 production control（不是 incumbent）在seeds `0..11`双座位为 `0W/12L` clusters，candidate mean `45561.4`、0 crash，足以拒绝该实现。
- 决策：`UNREGISTERED_POSTHOC / REJECTED_IMPLEMENTATION`。禁止调同一 posture 网格重跑；时间展开resource DP、滚动规划和P2/P3架构仍保持开放，下一次必须事前预注册并显式建模逐日资源路径。


<!-- END ORIGINAL eh-050 -->

<a id="eh-051"></a>
<!-- BEGIN ORIGINAL eh-051 -->
## 15. P0 速查清单（E0–E2 必过；动物三项移至 E3）

- [x] E0：`kaggle-environments==1.32.6` + `kaggriculture.py` 哈希已 pin 并记录（upstream commit `1fa13d78`，逐字节一致）
- [x] E0：B.3 已按 pin 后 wheel 填入 11 个 P0 capability 的源码结论（`version_specific`，不冒充线上 `verified`）
- [x] E0：`t_episode` 已测（本地单局耗时基线）
- [x] E1：`CAP_ACTION_SCHEMA` verified
- [x] E1：`CAP_SELL_SOURCE` verified
- [x] E1：`CAP_HIRE_TIMING` verified
- [x] E1：`CAP_SHED_ACCESS_CONCURRENCY` verified
- [x] E1：`CAP_PLANT_ATOMICITY` verified
- [x] E1：`CAP_BUY_USE_ORDER` verified
- [x] E1：`CAP_UNIT_INVENTORY_CAP` verified
- [x] E2：`main.py` 经 `policy.agent` 暴露 `agent()`，相对导入正确，空目录解压冒烟通过
- [x] E2：L0 starter 基线跑通
- [x] E2：L1 纯作物参考策略（16 wheat + 4 carrot 脚手架，A.1）
- [ ] E2：T4 跑满/0 Error/闭环已通过；`END-001/002/003/006` 已实现，`END-004/005` 仍待独立机制测试，不能再写成全部通过
- [x] E2：`TESTING.md` 中纯作物相关 P0、属性测试和多 seed 720 回合压力集通过
- [x] E2：day 0 不买地/动物/fertilizer（A.1 约束）
- [x] E2：shed 不等式 `projected_shed + inbound + feed_reserve <= capacity − buffer` **已实现 `check_shed_inequality`（ledger/core.py:23）并经 `tests/t2_ledger/test_ledger.py:9-10` 以字面量 `(80,5,0,10)` 单测；已接线进 `market_planner.py`（:70、:157）生产路径；90 为预警阈值（INV-004，覆盖见 `tests/t3_consumption/test_consumption.py`）**
- [x] 消费门禁：`can_score` / `can_enter_param_grid` 双接口经 `tests/t3_consumption/test_consumption.py` 覆盖 `cap001`–`cap006` 通过（含 `CAP-005` 版本特定哈希匹配/不匹配、`CAP-006` schema 损坏 fail-closed）；"全部用例"成立
- [x] RunMode 打包为 ONLINE（零 assert）
- [x] `AGENTS.md` / `SUBMISSIONS.md` / `SUBMIT_CHECKLIST` 模板就位
- [x] E3 前：`CAP_ANIMAL_ECONOMY` / `CAP_FEED_COST` / `CAP_HARVEST_GRANULARITY` verified 并重建账本行（与 `CAP_ONGOING_FERT_CAP` 一并）
- [x] E3 后：单 goose 负例保留；默认升级为 `1 cow + 4 sheep` fertilizer 融资 archetype。公共高分 episode 91600096 的前 49 个可执行动作已哈希冻结，T5 使用真正 agent-vs-agent 与冻结高分开局，不再以 PASS 冒充 exact mirror。
- [x] E4 前：`CAP_TOWN_BOUNDARY` verified 并重建吸收行
- [x] E4 后（closed 2026-08-11）：`1 cow + 4 sheep` 已经 quota 重建并进入 crop 共用的逐回合 cash/task/feed/fertilizer/product 时间线；972 候选中 33 feasible，动物候选胜出。路线 geometry、weed、实际商店仍显式 uncertain，名义余额不当 live reward 预测。
- [x] E5 后（closed 2026-08-11）：cap 0/1 × 10 seeds × 玩家换位 × reactive cap-1 champion 共 40 局；cap1 平均 reward +1,029.2、margin +1,873.75，生产上限固定为 1。
- [x] replay 治理（2026-08-11）：原始数据迁移到 `replay/{submissions,reference}`，tracked catalog 记录 hash/seat/lineage/land/峰值指标；build/audit/sync 对缺失、未编目、重复、损坏和 drift fail-closed。
- [x] 动态 Top-10 治理（2026-08-12）：leaderboard `teamId` → 与榜单分数匹配的 active submission → 每队最近 3 个 public episode；10 队/30 座位/29 个累计去重 replay，tracked snapshot + hash catalog + 49/96/161/213 前缀聚类。不得用最新上传替代当前榜单版本。
- [x] 阶段化侧写（2026-08-12）：`phase_profile.py` 将 30 个 Top-10 座位按四个可解释窗口汇总 labour/空置/作物/动物/土地/市场流，并生成同日里程碑状态包的有向转移图。当前快照中 opening/expansion/production/liquidation 的整回合 PASS 率约为 14.1%/1.5%/0.3%/0.5%，unit-slot idle 率约为 30.2%/14.8%/9.6%/12.9%；二者不得混用。证据 `top-live-phase-profile.json` 仅为相关性侧写。
- [x] 研究生命周期（MODELING §2.3）：策略研究统一采用 `Observe -> Infer -> Explain -> Synthesize -> Falsify`。候选必须保存状态、时间口径、证据路径与反例；宏阶段只是可修订假设。仅有 replay 共识、相关性或顶尖时点的候选不得跳过机制解释和反事实门禁进入生产。
- [x] Hybrid 作物簇晋级（2026-08-12）：固定 cap1、渐进动物、Hungarian、E6 off，以 Top-10 STRAWBERRY 信号约束中间组合搜索；`25W/15M/12C/8T/12S` 在 GATE-ISO-001 下对 `55438265` 锁定版本 seeds 0..11 双座位 24/24 胜，Wilson 下界 0.862，进入发布候选。证据为 `crop_mix_mid_vs_champion_isolated.json`。
- [ ] E5 二次实现：在扩张田专用多回合任务、运输和分品销售完成后，重新做 cap1/2 paired reactive A/B；当前 cap1 是生产默认，不是对双扩地价值的理论否定。
- [ ] E5-OPTION-002：按最新 live 有向状态包实现阶段化 cap2 bundle，而不是再改静态 land cap。precondition 至少包含 day/cash/crew/herd/现有作物；action 同时提交 BUY_LAND、SW STRAWBERRY cohort、辖区和维护预算；termination 为 CROPS_60 或种植 deadline；fallback 必须在现金/劳动不足时回到 cap1。先做 seed 0..4 因子筛选，再按独立 seed cluster 对 `55459330` champion lock 双座位门禁。输入证据：`replay_catalog/references/live-gap-cap2-review.json`。
  - **状态（2026-08-13）**：扩地子集脚手架已实现且 cap1 字节级安全，但 `tools/winrate_gate.py --mode pool` 严格门禁判定 `WORSE`（2 象限 mean −12.7k / 3 象限 mean −28.6k vs cap1 基线）。门禁 `WORSE` 为有缺陷 bundle 产物（草莓 cap 误放大到 27 + 现金塌缩时点 + 缺失跨回合辖区），非「核心经济不足以养活额外土地」；2026-08-13 复核已推翻「扩地方向错误」，须作联合 option（扩地+草莓前置+ROUTE-ZONE-001+crew 缩放）重做；当前仍**不晋级**（组件未齐且未以修正 bundle 重验）；详见 §16.6/§16.7。生产 `strategy.json` 保持 `staged_cap2: false`。**注：仅扩地子集真正落地，草莓 cohort / 跨回合辖区 / 维护预算 / 终止条件 / crew·herd 前置条件均未实现，故未以完整 bundle 形态测试。**
- [ ] E5-OPTION-002 联合 challenger（2026-08-13）：修正土地术语后，将 `LAND_2/day6` 正确映射为第一个付费象限、`LAND_3/day10` 映射为第二个付费象限；在 `staged_cap2` OFF 时 cap1 golden 保持 `122441/122649/126695`。联合候选同时启用 herd/cash gated cadence、12-hand expansion crew、STRAWBERRY `6→12→18` cohort cap 和作物空间聚类。3-seed vs-PASS 因子/交互筛选中，`joint` mean/min=`133802.7/130005`，cap1=`123928.3/122441`，三 seed 均为正；但 `crew_spatial` mean/min=`127226.7/117789`、`cohort_spatial`=`124572.0/121237`，说明增益存在交互且实验仍是上界压力输入，不得直接晋级。证据 `replay_catalog/references/e5-option-002-joint-factor-screen.json`、`e5-option-002-joint-interaction-screen.json`；**下一门禁（2026-08-13 已跑，VERDICT=WORSE 未晋级）**：独立 seed cluster `3,4,5,6,7,8,9,10` + champion `.wt_fert_base/main.py`（`55455634`/`af14b0f`）双座位，`winrate_gate --mode file`：8 独立 cluster 全负（0/8），Wilson95%=[0,0.324]，mean/min=77574.7/39988.0，0 crash。联合 challenger 在真实冠军面前显著劣于 cap1（因子筛选只赢 `pass`，不能作晋级证据，D12 治理教训）；按 G4 晋级纪律**不晋级、不打包、不提交**，`staged_cap2` 维持 `false`（门禁期间临时翻 `true` 跑完即 `git checkout` 还原）。证据 `replay_catalog/references/joint_vs_champion_seedcluster.json`。下一步若再攻 throughput 缺口，须补齐 crew 缩放、cohort、维护预算、运行时 cap1 fallback 等未实现组件后再以同门禁复验（ROUTE-ZONE-001 已完成独立实验、未达 throughput 目标，维持 OFF，见 §16.8），不得仅凭 vs-PASS 上界压力输入晋级。
- [ ] E5-OPTION-002 cohort/selling challenger（2026-08-13）：在 `staged_cap2` 后实现逐日 STRAWBERRY cohort commitment 和对手/市场条件化销售。销售按真实商店解锁、在线逐日吸收、价格比、对手净卖出量和当日剩余回合决策；健康价格沿用原即时销售，软价格按吸收量滴卖，对手倾销时暂停，终局无条件清算。cohort 在种植截止日前根据已种植暴露、shed 库存和预计可清销量决定是否继续投入；拒绝新 cohort 不影响既有作物维护。第一版错误地把 town absorption 当作健康价格下的销售配额，PASS seeds 0/1/2 分别回退 `-1774/-8194/-14097`，已按 Falsify 反证并修正；修正后 staged 对 PASS 为 `131252/130005/140436`，相对 cap1 `122441/122649/126695` 均为正，但仅作上界检查。严格门禁复用 seeds `3..10`、champion `55455634`/`af14b0f` 双座位：games `1/0/15`、独立 cluster `0/0/8`、Wilson95% `[0,0.324]`、mean/min `77279.9/43534.0`、0 crash，`VERDICT=WORSE`。相较上一联合候选，min 从 `39988` 改善至 `43534`，但 mean 从 `77574.7` 降至 `77279.9`，胜负面仍为 0/8；这反证“仅靠逐日草莓暴露控制和销售节流即可把 cap2 产能转为竞争优势”。按 G4 **不晋级、不打包、不提交**，生产 `staged_cap2=false`；证据 `replay_catalog/references/cohort-selling-vs-champion-seedcluster.json`。后续不得继续只调 absorption/price/dump 阈值，应先从 replay 按产品拆解双方 `produced/sold/ending inventory/realized price` 与新增土地的边际现金流，再决定 cohort 品种、数量和时点。
- [ ] E5-OPTION-002 产品级 replay 分解与 cohort 再推断（2026-08-13）：在 cohort/selling `WORSE` 之后，按用户指令**按产品拆解 replay**（新增 `tools/cohort_decompose.py`，逐 seat/product 汇总 `gross_production/sold_qty/sold_cash/price_ratio/peak_inventory` + 土地事件 + 第二块地边际现金流）。证据 `replay_catalog/references/cohort-decompose-{seed6,seed8,seed8-cap1}.json`。结论：(a) challenger 是 champion 的**行为孪生**——基于价格/吸收的护栏在镜像对手面前几乎不触发，故不改变生产计划、转化不出相对优势；(b) **价值泄漏签名**：MELON `0.29–0.32×`、WOOL `0.20–0.35×`、FERTILIZER `0.56–0.58×` 系统性过剩，而 STRAWBERRY `1.79–2.24×`、WHEAT `1.67–1.80×`、MILK `1.32–1.56×`、TOMATO `1.20–1.25×`、CARROT `1.13–1.17×` 高边际且供给不足；(c) **第二块地（SW）实战价值中性偏负**：3 象限（86–92k）反而低于 2 象限 cap1 控制组（98–99k），因扩张后 NE MELON 3→6、全局 MELON 过剩加深（0.60→0.32）摊薄单价；(d) 疑似 cap1 回归：cap1 控制组 seed8 当前 main.py(staged OFF) 仅 2 象限、98405 vs champion 99463（−1058），已起 `cap1_vs_champion_baseline.json` 多种子门禁确认。再推断：**砍 MELON 过剩份额、转向高边际作物**，落点为 `planner_day.py` 的 `buy_land_target>1` 分支 `plant_priority`（当前 MELON 仍居首 `["MELON","STRAWBERRY","CARROT","TOMATO","WHEAT"]`）改为高边际优先、MELON 垫底并对 `plant_caps["MELON"]` 收敛上限；仅 gated 于 staged_cap2 且 `buy_land_target>1`，**不触碰 cap1 默认**（superset 纪律）。详见 §16.15 / §16.17（cohort 分解结论已并入本节）。下一门禁须用同样的「独立 seed cluster + champion 双座位」复验，VERDICT=`STRICTLY_BETTER` 才晋级/打包/提交。
- [ ] E5-OPTION-002 MELON 削减 + cap1 基线门禁（2026-08-13）：在分解再推断（上一条）之后，(1) 先跑 **cap1 基线门禁**（staged OFF vs champion `55455634`/`af14b0f`，seeds `3..10` 双座位，`winrate_gate --mode file`）：VERDICT=**STRICTLY_BETTER**，games `12/0/4`、cluster **8/8 全胜**、Wilson95%=[0.676,1.000]、mean/min=82787.7/48640.0、0 crash——**澄清上一条“疑似 cap1 回归”为虚惊**：当前生产态 cap1 已是相对 champion 锁的严格更优版本，可直接打包提交。(2) 再实现并门禁 **MELON 削减 challenger**（gated 于 staged_cap2，新增 `MELON_CUT_CAP=8` 收敛 MELON tile 上限、种植序保持 cap1 等价序；早期一次 STRAWBERRY/WHEAT 前置重排因 WHEAT 廉价填满全板、269 产仅 68 售而严重回归，已纠正）：VERDICT=**INCONCLUSIVE**，games `5/0/11`、cluster `2/8` 胜、Wilson95%=[0.071,0.591]、mean/min=82459.1/47630.0、0 crash。即对称砍 MELON 使簇胜率从 cap1 的 8/8 跌到 2/8——**绝对价值泄漏 ≠ 相对优势**，镜像对手面前削减对称、净负。处置：MELON 削减 **不晋级、不打包、不提交**，代码已 `git checkout` 回退至纯 cap1（`staged_cap2=false` 字节级等价）；后续不再走“对称砍过剩作物”思路。证据 `replay_catalog/references/cap1_vs_champion_baseline.json`、`meloncut_vs_champion_gate.json`。**当前可提交版本 = 生产态 cap1（HEAD `970a8b4`），已 `tools/package.py` 构建验证 `sub.tar.gz`（87.4 KiB，Kaggle 选定 `agent/2`，PACKAGE OK）。** 沙箱禁止自动上传，提交命令交用户手动执行。
- [x] ROUTE-ZONE-001：给单位建立跨回合的象限辖区与 shed 入口亲和性，比较 production `work_share/move_share`、deadline miss、weed、harvest 和 reward；不得以 Manhattan 距离下降单独晋级。**状态（2026-08-13 实测，未晋级）**：象限辖区机制已实现（`routing.py` `zone_assignment` + `unit_home_quadrant`，`strategy.routing_mode="zone"` 默认 OFF；仅 NW 的 1-land 状态与 `hungarian` 字节级一致，当前生产 cap1 是 2 象限，不能套用该表述）。干净 A/B（每局独立子进程，排除 `_WINNER_CACHE`/`_CACHE` 跨局泄漏）显示它**未达成 §16.6 假设的 33%/51%→47%/46% shift**：`zone`(pen6) 在 cap2 板 move_share 仅 −1.2pp、work_share +0.9pp、reward +705（seed0 −2565/seed1 −650/seed2 +5332，即 2/3 seed 回退）；`pen>=10` 明显更差（cap2 −3454，move_share 反升）。同一精英池的严格门禁为 `0/24` 胜、cluster `0/12`，Wilson `[0,0.243]`，因此未获晋级；这不是“相对 Hungarian 绝对收益更差”的证据，当前重跑的 Hungarian 基线 mean `70346.5`，zone mean `77193.2`，但两者都未战胜精英对手。结论：单位索引→象限辖区的 zoning 不足以修复 work/move 缺口，须改从未实现的「种植簇空间布局」或 E5 联合 option 的其它组件切入；zone 维持 OFF，不得晋级。证据 `replay_catalog/references/route-zone-{cap1,cap2,pool-zone}.json` 与 `route-zone-pool-hungarian.json`。详见 §16.8。
- [ ] Hybrid option extraction：从动态 replay 检测扩地、扩群、种植 cohort、销售与清算变点，输出带 `precondition/target/reserve/task bundle/termination/fallback/provenance` 的候选；“七阶段”仅为假设，不作为固定 schema。
- [ ] Offline OR plan compiler：先对第二块新地建立日级 CP-SAT/DP + 回合级容量可行性 oracle，编译少量 archetype；ONLINE 仅阶段识别、查表、Hungarian 与局部 fallback。产物未通过 strict paired gate 前不改生产 cap。
- [x] phase-aware sell cadence / liquidation pacing（2026-08-15）：新增默认关闭的 `phase_policy` 层，仅按 day phase 调整 SELL slot 与单品卖出上限，phase boundaries 取 `opening(0..4) / expansion(5..11) / production(12..26) / liquidation(27..29)`。train seeds `0..7` 双座位 paired gate 为 `1/8` clusters、Wilson95% `[0.022,0.471]`、mean/min `75495.4/39435.0`、0 crash，`VERDICT=WORSE`；不读 validation/holdout，不改生产默认，holdout 封印。证据 `src/agent/experiments/prereg/phase_policy.json`、`src/agent/experiments/results/phase_policy.json`、`replay_catalog/references/phase-policy-001-train.json`。
- [x] phase-aware expanded-board macro crop mix（2026-08-15）：新增默认关闭的 `macro_mix` 层，在 staged expanded-board 上把优先级切为 `STRAWBERRY→CARROT→TOMATO→WHEAT→MELON`，并将 expansion/production MELON cap 分别收敛到 `12/8`。train seeds `0..7` 双座位 paired gate 为 `4/8` clusters、Wilson95% `[0.215,0.785]`、mean/min `81180.2/37763.0`、0 crash，`VERDICT=INCONCLUSIVE`；不读 validation/holdout，不改生产默认，holdout 封印。证据 `src/agent/experiments/prereg/macro_mix.json`、`src/agent/experiments/results/macro_mix.json`、`replay_catalog/references/macro-mix-001-train.json`。
- [x] relaxed macro mix（2026-08-15）：第二个且最后一个 macro_mix 局部候选，仅把 MELON caps 放松为 expansion/production `15/12`，其它宏优先级不变。train seeds `0..7` 复现首版 `4/8` clusters、Wilson95% `[0.215,0.785]`、mean/min `81180.2/37763.0`、0 crash，`VERDICT=INCONCLUSIVE`；validation/holdout 不读，生产保持 `macro_mix=false`。按本轮纪律，两个 macro_mix 局部候选均未过门禁后停止该 lane，下一步必须换新架构 family。证据 `src/agent/experiments/prereg/macro_mix_relaxed.json`、`src/agent/experiments/results/macro_mix_relaxed.json`、`replay_catalog/references/macro-mix-relaxed-001-train.json`。
- [x] deadline-aware scheduler（2026-08-15）：新增默认关闭的 `deadline_sched` 层，使站在 free tile 的单位在已有作物/动物存在紧急维护时放弃就地扩张，回到 normal routed maintenance。train seeds `0..7` 双座位 paired gate 为 `1/8` clusters、Wilson95% `[0.022,0.471]`、mean/min `79458.1/41490.0`、0 crash，`VERDICT=WORSE`；不读 validation/holdout，不改生产默认，holdout 封印。证据 `src/agent/experiments/prereg/deadline_sched.json`、`src/agent/experiments/results/deadline_sched.json`、`replay_catalog/references/deadline-sched-001-train.json`。
- [x] value-aware market SELL priority（2026-08-15）：新增默认关闭的 `market_priority` 层，只在已有 SELL 数量/价格/储备护栏不变的前提下按“当前报价 × 本回合可卖数量”重排 SELL 槽。train seeds `0..7` 双座位 paired gate 为 `7/8` clusters、Wilson95% `[0.529,0.978]`、candidate/control mean `75988.1/75811.8`、min `39389/39037`、0 crash，`VERDICT=STRICTLY_BETTER`；按预注册读取一次 validation seeds `8..15`，结果 `4/8` clusters、Wilson95% `[0.215,0.785]`、candidate/control mean `84011.8/84120.4`、min `70833/70852`、0 crash，`VERDICT=INCONCLUSIVE`。validation 未过，holdout 不读，不改生产默认。证据 `src/agent/experiments/prereg/market_priority.json`、`src/agent/experiments/results/market_priority.json`、`replay_catalog/references/market-priority-001-train.json`、`replay_catalog/references/market-priority-001-validation.json`。
- [x] third-land day-level option（2026-08-15）：不改热路径，仅通过 temporary override 将 production `staged_cap2.max_paid_land=2` 改为 `3`，让现有 `_staged_land_target` 的 day/herd/crop/YARN/cash 前置条件可以购买第三块付费土地。train seeds `48..55` 双座位 paired gate 为 `0/8` wins、`3/8` draws、`5/8` losses，Wilson95% `[0.045,0.533]`、mean/min `83265.6/57766.0`、0 crash，`VERDICT=INCONCLUSIVE`；validation/holdout 不读，生产保持 `max_paid_land=2`，不上传。证据 `src/agent/experiments/prereg/third_land_option.json`、`src/agent/experiments/results/third_land_option.json`、`replay_catalog/references/third-land-option-001-train.json`。
- [x] market commitment guard（2026-08-15）：新增默认关闭的 `market_commitment_guard` 层，以当前共享市场价格比作为浅作物承诺风险信号；MELON/STRAWBERRY 价格比低于 `0.65` 时，把对应 `plant_caps` 冻结到当前已种数量，只阻断新承诺，不改变维护、SELL、土地、动物或终局逻辑。train seeds `72..79` 双座位 paired gate 为 `0/8` wins、`8/8` draws、`0/8` losses，Wilson95% `[0.215,0.785]`、mean/min `82332.7/42497.0`、0 crash，`VERDICT=INCONCLUSIVE`；validation/holdout 不读，生产保持 `market_commitment_guard=false`，不上传。证据 `src/agent/experiments/prereg/market_commitment_guard.json`、`src/agent/experiments/results/market_commitment_guard.json`、`replay_catalog/references/market-commitment-guard-001-train.json`。
- [x] backlog-driven crew target（2026-08-15）：新增默认关闭的 `backlog_crew` 层，只在 day 5..24 可见维护 backlog 超过当前 actors 吞吐时提高当天 `hire_count` setpoint，不改 crop/land/animal/market/terminal 目标。train seeds `120..127` 双座位 paired gate 为 `2/8` wins、`0/8` draws、`6/8` losses，Wilson95% `[0.071,0.591]`、mean/min `78831.9/47865.0`、0 crash，`VERDICT=INCONCLUSIVE`；validation/holdout 不读，生产保持 `backlog_crew=false`，不上传。证据 `src/agent/experiments/prereg/backlog_crew.json`、`src/agent/experiments/results/backlog_crew.json`、`replay_catalog/references/backlog-crew-001-train.json`。
- [x] top-tier replay diagnostic suite（2026-08-15）：按用户要求暂停局部开关实验，转为 P1/P2 基座。新增 offline-only `tools/top_tier_diagnostics.py`，从 tracked `top-live.json` 与本地 raw replay 提取 day0-15 的 turn-level forecast labels：未来 6/12/24 回合 self/opponent SELL volume、cash delta、land delta、当前市场状态、作物/动物计数和成熟作物可达性。当前 artifact 覆盖 10 个 top-tier seat、3840 条 labels，生产行为未改、不授权上传。下一步是 scripted opponent matrix（melon front-run、fertilizer/wheat dump、early land2 capital、top-tier 10 cow / 4 sheep profile bot），再进入组合型 `SUPPLY-AWARE-MACRO-001`。证据 `src/agent/experiments/prereg/top_tier_diagnostics.json`、`src/agent/experiments/results/top_tier_diagnostics.json`、`replay_catalog/references/top-tier-diagnostics-001.json`。
- [x] scripted opponent matrix（2026-08-15）：新增 offline-only `tools/scripted_opponents.py` 与 `tools/scripted_opponent_matrix.py`，提供 4 个 deterministic production-derived archetype：melon front-run、fertilizer/wheat dump、early land2 capital、top-tier 10 cow / 4 sheep profile。首版 promotion-gate smoke 使用 seeds `0,1` 双座位共 16 局，candidate 总体 `6W/0D/2L` clusters、0 crash；`melon_front_run` 对当前 production 为 `2W/0D/0L`（opponent 胜），说明该压力形态可用于下一轮 `SUPPLY-AWARE-MACRO-001` 预注册门禁。生产行为未改、不授权上传。证据 `src/agent/experiments/prereg/scripted_opponent_matrix.json`、`src/agent/experiments/results/scripted_opponent_matrix.json`。
- [x] supply-aware macro（2026-08-15）：新增默认关闭的 `supply_aware_macro` 层，在 day9-11 可见对手 MELON 供给压力下冻结新 MELON 承诺并提高/提前我方 MELON SELL；同时扩展 scripted opponent matrix runner 支持 strategy override 和 candidate-vs-control delta gate。预注册 train seeds `2..5` × 4 scripted opponents × 双座位；candidate 裸矩阵为 `12W/0D/4L` clusters、0 crash，但相对 production control 为 `0W/16D/0L`、Wilson95 `[0.280,0.720]`、mean/min delta `0.0/0.0`，即候选未产生闭环行为差异。`REJECTED_TRAIN_GATE`；validation/holdout 不读，生产保持 `supply_aware_macro=false`，不上传。证据 `src/agent/experiments/prereg/supply_aware_macro.json`、`src/agent/experiments/specs/supply_aware_macro.json`、`src/agent/experiments/results/supply_aware_macro.json`、`src/agent/experiments/results/supply_aware_macro_train.json`。
- [x] top-tier pressure coverage audit（2026-08-15）：新增 offline-only `tools/top_tier_pressure_coverage.py`，把 `top-tier-diagnostics-001` 与本地 raw replay private shed join，审计 day9-11 / 24-turn MELON visible-pressure 是否同时具备未来卖出标签和我方可执行覆盖。结果：720 scoped rows；visible-pressure 181；future-sell label-positive 315；visible true-positive 165；false-visible 16；missed label-positive 150；precision `0.912`、recall `0.524`；visible rows day9/day10/day11 为 `111/70/0`，actionable-over-visible `1.0`。结论：self 可执行 MELON 覆盖不是缺口，visible signal 高精度但低召回；下一 P1 候选必须用 self shed/reachable + opponent reachable + price + day/hour 的状态表示，并确保 scripted matrix 暴露 pressure state，禁止只调上一候选阈值。生产行为未改、不授权上传。证据 `src/agent/experiments/prereg/top_tier_pressure_coverage.json`、`src/agent/experiments/results/top_tier_pressure_coverage.json`、`replay_catalog/references/top-tier-pressure-coverage-001.json`。
- [x] pressure exec macro（2026-08-15）：新增默认关闭的 `pressure_exec_macro` 层，使用 Q40 richer state（opponent reachable MELON、self shed/reachable MELON、价格、day/hour），触发后冻结新 MELON、给 MELON harvest task 负 bias，并前置 capped MELON shed SELL；scripted matrix 新增 `melon_pressure_probe`。train seeds `14..17` × 5 opponents × 双座位；candidate 裸矩阵 `15W/0D/5L`、Wilson95 lower `0.531`、0 crash，但相对 production control 为 `0W/20D/0L`、Wilson95 `[0.299,0.701]`、mean/min delta `0.0/0.0`。`REJECTED_TRAIN_GATE`；validation/holdout 不读，生产保持 `pressure_exec_macro=false`，不上传。结论：第二个 MELON pressure consumer 仍未形成闭环行为差异；下一步不要调阈值，应先加 per-turn trigger telemetry 或切换 P2 plan compiler。证据 `src/agent/experiments/prereg/pressure_exec_macro.json`、`src/agent/experiments/specs/pressure_exec_macro.json`、`src/agent/experiments/results/pressure_exec_macro.json`、`src/agent/experiments/results/pressure_exec_macro_train.json`。
- [x] E6 前：`CAP_OPP_FLOW_IDENTIFIABILITY` 实验已登记（`src/agent/experiments/prereg/e6_opp.json`：coverage_lower_bound=0.8、width_narrowing_factor=0.5、p99_update_budget_ms=1.0）
- [x] E6 后（ablation closed 2026-08-11）：日界窗口消费链已修复并完成 84 局开关/阈值/切换量消融。`12/*` 与 off 无可观测差异，`6/5` 对压力 replay 有 seed-dependent 正负结果，未过晋级门禁；tracker 保留，消费者默认关闭。


<!-- END ORIGINAL eh-051 -->

<a id="eh-052"></a>
<!-- BEGIN ORIGINAL eh-052 -->
## 16. 文档—代码漂移登记（2026-08-12 接管复核）

> 本节是 2026-08-12 接管时**逐文件核对 `planner_day` / `market_planner` / `scheduler_turn` / `constants` / `strategy.json` 与三份基座文档**后登记的真实偏差。规则：文档不是真理；发现偏移即在此忠实登记，并注明代码真相与证据 `file:line`。后续若改动代码使文档重新对齐，须同步更新本节的 `状态`。

> **土地术语约定（2026-08-13）**：`buy_land_target` 和 `ANIMAL_MAX_EXTRA_LAND` 表示新增的付费象限数；生产 `cap1` / `1-land` = 1 个付费象限（通常 NW+NE，共 2 个已解锁象限），`cap0` = 仅 NW，`cap2` = 2 个付费象限（通常 3 个已解锁象限）。只有在明确讨论“仅 NW”时才使用 `NW-only`，不得把 `cap1` 写成一象限。

### 16.1 作物配比常量（MODELING §3.4.1 vs 代码）
- **D1 MELON 上限**：§3.4.1 写「MELON 钉死 26 tile，不随 land 扩张」；代码 `constants.ONE_LAND_MELON_CAP = 15`（`planner_day.py:101`），且 `plant_caps["MELON"]` 固定为 15，不随 land 变化。§8.5 的 `25W/15M/12C/8T/12S` 与代码一致（15M）。**结论：§3.4.1 的 26 已过期，代码真相=15。**
- **D2 WHEAT 每象限增量**：§3.4.1 写「WHEAT +25/象限」；代码 `ONE_LAND_WHEAT_BONUS = 9`（`planner_day.py:100`），即 `WHEAT = 16 + buy_land_target*9`（1-land=25、2-land=34）。**代码真相=+9/象限。**
- **D3 STRAWBERRY 一地上限**：§3.4.1 写「STRAWBERRY 3」；hybrid 发布时代码为 12，FERT-PAIR 改变收益函数后，STRA-ACRE-001 已将 `ONE_LAND_STRAWBERRY_CAP` 晋升为 **18**，即 `STRAWBERRY = 18 + extra*9`。证据为 `replay_catalog/references/strawberry-acreage-sweep.json`；当前代码真相=18（1-land）。
- **D4 CARROT 一地上限**：§3.4.1 写「CARROT 4·land → 1-land=4」；代码 `CARROT = L1_CROP_CAPS["CARROT"](=4) + buy_land_target*4`（1-land=8、2-land=12）。`SUBMISSIONS.md` 中 `55450941` 行写「25W/15M/**12C**/8T/12S」是把 2-land 的 CARROT=12 与 1-land 的其它值混写，1-land 稳态实际为 **8C**。**代码真相：1-land=8、2-land=12。**

### 16.2 计划字段被 scheduler 忽略（MODELING §3.4.1 vs 代码）
- **D5 `plant_priority` 死字段**：`planner_day.decide()` 按 land 数生成 `plan["plant_priority"]`（2+ land → `MELON→STRAWBERRY→CARROT→TOMATO→WHEAT`，`planner_day.py:220-228`），且 §3.4.1 明确「plant_priority 随 land 数切换」。但 `scheduler_turn._crop_to_plant`（`scheduler_turn.py:126`）**永远**用硬编码常量 `_CROP_PLANT_PRIORITY = ["MELON","WHEAT","CARROT","TOMATO","STRAWBERRY"]`（`constants.py:110`），从不读 `plan["plant_priority"]`。`seed_priority` 则被 `market_planner._allocate_seeds` 实际消费（`market_planner.py:373`）。**结论：land-aware 的种植优先级从未接线，只有采购优先级生效——属文档—代码断层，须要么接线要么在文档中降级声明。**
- **D5 影响复核**：3-seed 因子筛选中 naive cap2 mean/min=115,810/109,457；只把 scheduler 顺序改为草莓前置即回升到 122,075/114,280，证明该死字段是 cap2 回归的重要组成部分。但下界仍低于 cap1 的 122,441，故不能单独接线上线；须纳入 E5-OPTION-002 的阶段化 bundle 后重验。

### 16.3 目录镜像漂移（本 §4 自身规则）
- **D6 缺失模块**：`src/agent/` 实际存在 `e6_consumer.py` / `market_impact.py` / `meta_controller.py` / `strategy.py`（D-track 接管新增的 L2/L3/L4 战略层），但 §4 磁盘镜像树此前未列出。本次已将其补入 §4。**结论：登记已对齐；这些模块的引入未经 §4 同步，属历史漂移。**
- **D7 双开关源**：历史上 `strategy.json` 与 `planner_day.E6_ENABLED` / `scheduler_turn.ROUTING_MODE` 并存。现已删除两个模块级生产开关，E6 与 routing 统一由 `params/strategy.json` 读取；离线消融使用 `strategy.temporary_overrides()` 显式覆盖。生产值保持 E6 off、Hungarian。**状态：已对齐。**
- **D8 routing 注释过期**：Hungarian 已是生产默认；现由 `strategy.json:routing_mode` 表达并由契约测试锁定。**状态：已对齐。**
- **D9 ongoing crop interval**：FERT-PAIR-001 发现 `CROPS` 缺少 ongoing 生产间隔，现已补入并由 `constants.is_production_day` 统一消费。**状态：已对齐。**
- **D10 胜率门禁独立性**：旧 `winrate_gate.py` 把同一 seed 的双座位镜像当独立 Bernoulli 样本；现已按 seed 聚合 margin，pool 按 `(episode, source seat)` 聚合，并强制 strict file gate 保存 JSON。STRA-ACRE-001 已按新口径重验为 12 seeds `10/0/2`、Wilson low 0.552、`STRICTLY_BETTER`，证据 `strawberry_acreage_vs_fert_base_clustered.json`。**状态：已修复并重验。**
- **D11 土地常量双真源**：`constants.py` 与 `ledger/core.py` 曾重复定义 `LAND_ORDER/LAND_PRICES`；ledger 现直接导入 constants 真源。**状态：已对齐。**

### 16.4 其它已确认事实（非偏差，记录备查）
- **worktree 实物**：仓库根当前存在 `.wt_champion/`、`.wt_champion_lock/`、`.wt_crop_mid/`、`.wt_fert_base/` 四个 dev-only worktree。严格 file gate 依赖其目标 `main.py`，但 worktree 本身不进提交包。
- **champion lineage**：`replay_catalog/champion-lineage.json` 是当前机器可读真源，锁定线上冠军 `55455634`、commit `af14b0f`、tag `sub/2026-08-12-c` 与 `.wt_fert_base/main.py`。`.wt_champion_lock` 只是旧 `0443629` 历史 worktree，不再作为门禁默认。

### 16.5 接管须立即处理项
1. 决定 D5 的处置：接线 `plan["plant_priority"]` 到 `scheduler_turn._crop_to_plant`，或在文档中明确「land-aware 种植优先级不生效，仅 seed_priority 生效」并相应收敛 §3.4.1。
2. ~~统一 D7 双开关~~：已完成；后续生产策略只改 `strategy.json`。
3. ~~固化 `af14b0f`/`55455634` champion lineage~~：已完成；后续 challenger 均按 D10 新口径落盘 JSON。

### 16.6 E5-OPTION-002 阶段化 cap2 bundle 实测结论（2026-08-13 本轮接管）

**背景**：commit `bac1fd4` 诊断「开局路线基本正确，中期建模路线走错」，并指认
在线提交 `55459330` 卡在 2 象限（峰值作物 38–39、day11 仍持 13–14k 现金不扩张）、
缺在线对手响应。证据 `replay_catalog/references/live-gap-cap2-review.json` 主张
复刻 live Top-10 主路径（CREW_4+HERD_5 → CROPS_20+LAND_2 → HERD_10 → …+LAND_3 →
CROPS_60 → LIQUIDATE，LAND_2 中位 day6、LAND_3 中位 day10）应实施阶段化 cap2 bundle。

**本轮已实施（全部 gated 在 `staged_cap2` flag 后，flag OFF 时 cap1 字节级不变）**：
- `planner_day._staged_land_target(state)`：day/cash + 已拥有数可负担性 的阶段化土地目标。**更正（2026-08-13）**：初稿写「day/cash/crew precondition」系误述——代码仅真正落地 day≥6 gate + cash reserve + owned 可负担性；**crew/herd 前置条件未实现**（函数内仅一句「为次晨 hire crew 预留」注释，无实际 gate）。详见下方组件落地表。
- `scheduler_turn._crop_to_plant`：D5 接线 `plan["plant_priority"]`（仅当 `staged_cap2`
  且 `buy_land_target>1` 时），**构成 true superset**——1 象限时与 cap1 完全一致
  （沿用 `_CROP_PLANT_PRIORITY` 的已验证 1-land 顺序），修复了「开 flag 即悄悄重排 1-land
  种植顺序导致 seed0 回退 ~20%」的陷阱。
- `market_planner.build_market_orders`：移除 `land_buys < 1` 单早上限，允许 2/3 象限采购。
- `planner_day.decide`：`ANIMAL_MAX_EXTRA_LAND=1` 钳制改为 `if bootstrap_animals and
  not staged`（cap1 仍钳制=1，staged 时放开）。

**组件落地状态（忠实对照 `bac1fd4` 指认的 bundle 清单——仅扩地子集落地，非完整 bundle）**：
| 组件 | 状态 | 说明 |
|---|---|---|
| day/cash 前置条件 | ✅ 已实现 | `_staged_land_target` 的 `day>=6` gate + cash reserve |
| crew/herd 前置条件 | ❌ 未实现 | 仅注释，无实际 gate |
| ~day10 第二次扩地（SW） | ⚠️ 部分 | 目标 `day>=6` 买 SW，封顶 2 付费象限（NE+SW）；LAND_3(SE, day10) 实测回退已移除 |
| SW 草莓 cohort（分批种植） | ❌ 未实现 | 仅 D5 `plant_priority` 重排（草莓前置），非 cohort 语义 |
| 跨回合象限辖区 | ❌ 未实现 | 即 ROUTE-ZONE-001，仍 pending |
| 维护预算 | ❌ 未实现 | 仅 land 购买的 working-capital reserve，无通用维护预算 |
| 终止条件（CROPS_60/种植 deadline） | ❌ 未实现 | 无 |
| cap1 fallback | ⚠️ 部分 | flag OFF = cap1（字节级一致）；无运行时现金/劳动自适应回退 |

**「是否作为整体测试」**：已落地的扩地子集（land target + D5 重排 + 钳制放开）**作为整体**经
`winrate_gate.py --mode pool` 严格门禁判定 `WORSE`（2 象限 mean −12.7k / 3 象限 mean −28.6k vs cap1），
故**未晋级**，flag 保持 `false`。**完整 bundle（含 cohort/辖区/维护预算/终止条件/crew·herd 前置）从未以整体形态测试**，因为那些组件从未实现。⚠️ **该 `WORSE` 判定已于 2026-08-13 接管后复核推翻**：门禁当时跑的是**有缺陷的 bundle**——`STRAWBERRY` 上限被错误放大到 `18+extra*9=27`（恰等于因子筛选里回退的 `cap26` 变体），叠加现金塌缩式时点与缺失跨回合辖区。证据因子筛选 `cap2_strawberry_first`（草莓**顺序**前置、cap 维持 18）已恢复到 mean **122,075**（vs cap1 123,928，仅 −1.8k）。故 `WORSE` 是**实现缺陷的产物，不是「扩地无用」的证据**；须以修正后 bundle 重验（见下方结论与下一步）。

**关键根因（"卡 2 象限" 真因）**：`decide()` 中 `if bootstrap_animals:
buy_land_target = min(buy_land_target, ANIMAL_MAX_EXTRA_LAND)`（=1）在 `animals.enable=true`
（budget.json 用 `cow_4sheep_fertilizer_bootstrap` 原型）时，把任何 >1 的土地目标钳回 1。
这才是线上「只买 NE、不扩 SW/SE」的根本原因，而非单纯的 land cap 或 crew。该钳制本有
实证依据（本地配对筛选 seeds 0..2：cap-1 17.9k..25.3k vs cap-2 13.1k..18.3k），属正确守门。

**实测结果（严格配对门禁 `tools/winrate_gate.py --mode pool`，冻结 replay 池 6 局×2座位×2镜像=24 局）**：

| 候选 | mean_reward | min_reward | vs cap1 baseline 判定 |
|---|---|---|---|
| cap1 基线（flag OFF） | 70346.5 | 57782.0 | —（baseline） |
| staged 3 象限（desired=3，day≥10） | 41744.1 | 27202.0 | **WORSE** mean −28602 / min −30580 |
| staged 2 象限（desired 封顶 2） | 57674.0 | 37480.0 | **WORSE** mean −12672 / min −20302 |

vs-`pass` 自对（草莓 cap=27 缺陷 bundle）：cap1 122k，staged 2 象限 98–112k（−14k~−24k）。
**修正 cap=18 后重测（2026-08-13）：113–114k（−9k~−13k）**，改善显著，见下方结论。
> 注：上方 pool 门禁表（mean −12.7k/−28.6k）为**草莓 cap=27 缺陷 bundle**下测得，已被
> 草莓-cap 修正推翻，不得再作为「扩地无用」的依据。
> **cap=18 修正后重测 pool（2026-08-13）**：mean 70346.5 == cap1 baseline（delta +0.0），即草莓-cap
> 修正已**全额回收** −12.7k 的伪回归；staged 在 pool 上现已与 cap1 持平（仍 0/24 负，因对手为精英）。
> 说明**扩地本身（即使正确编排）对 elite 池中性**，须补齐 ROUTE-ZONE-001 + crew 缩放 + cadence 才能转盈；
> vs-`pass` 另测为 −9k~−13k，与因子筛选赢家（−1.8k）的剩余差即上述缺失组件。

**结论（2026-08-13 接管后复核 — 推翻早前「扩地方向错误 / 卡 2 象限是经济纪律正确」判断）**：
第三象限（SW）是**结构性容量杠杆**，不是可选扩地。`MODELING.md` §3.x 已明确：两象限 50 格
扣除约 13 个动物结构与 shed 通路后，37–39 作物格是当前 archetype 的**物理上限**——我方
`peak_plants=39` 正是这个几何天花板，并非「中局主动停产」。`bac1fd4` 的 day20→29 塌陷，根因
是**被 2 象限 tile 上限锁死、无法进入 60 作物状态**，而非现金管理。早前门禁 `WORSE` 是**有缺陷
bundle 的产物**（草莓 cap 误放大到 27、现金塌缩式时点、缺跨回合辖区），证据因子筛选
`cap2_strawberry_first`（mean 122,075）证明**「土地 + 正确作物编排」可恢复**。故 E5-OPTION-002
必须作为**联合 option**（扩地 + 草莓顺序前置 + 跨回合象限辖区 ROUTE-ZONE-001 + crew 随 day 缩放）
重做，而非否定扩地方向。

**下一步（已重启，2026-08-13）**：E5-OPTION-002 作为**联合 option** 重做，方向正确：
1. ✅ 已修：草莓 cap 误放大（27→18，与因子筛选赢家配置 `cap2_strawberry_first` 一致）；D5 `plant_priority` 顺序前置已接线；vs-`pass` 由 −14k~−24k 改善至 −9k~−13k。
2. 重验：以修正后 bundle 跑 `winrate_gate.py --mode pool`（及公开 LB，见 D12），目标越过 cap1 下界。
3. 补缺失组件：跨回合象限辖区 **ROUTE-ZONE-001**（修 work/move 33%/51%→47%/46% 的**次要**效率缺口）、crew 随 day 缩放（CREW_8/10/12）、SW 草莓 cohort 分批、维护预算、运行时 cap1 fallback。
4. 生产 `strategy.json` 暂保持 `staged_cap2: false`；晋级前不得开启。本轮所有改动对 cap1 字节级无影响（quicktest 三 seed cap1 reward 与改动前完全一致：122441/122649/126695）。

### 16.7 中局生产塌陷根因（修正）：`55459330` 逐局回报实测（2026-08-13 本轮接管）

承接 `bac1fd4` 诊断：开局路线正确，败局集中在 production 后半段（day20 仍领先
+2,884，day22 转 −2,722，day29 −14,517），且胜败轨迹近同 = 缺乏在线响应。

本轮回看 `replay_catalog/submissions/55459330.json` 的 29 局逐座 `rewards`，**复核并推翻早前
「卡 2 象限是经济纪律正确、扩地方向错误」的判断**（该判断与 `MODELING.md` §3.x 及证据因子
筛选冲突），给出**修正根因**：

- 我方（Hoo Woo）逐局形态高度恒定：`max_quadrants=2`、`peak_plants=39`、
  `peak_animals=13`、`peak_structures=13`，仅 day8 买 1 块 NE；reward 集中在
  **46k–118k（多数 70–82k）**，与胜负无关——这是"无在线响应"的直接证据。
- 对手强度差异巨大：弱队 29–50k（我方稳赢），强队 72–106k（我方输或险胜）。
- **关于「扩 3–4 象限却低分」的反例**：Ondrew Zudin 4 象限仅 29,129、rkd 4 象限 72,332、
  Samantha 3 象限 92,382，看似「土地数量不是杠杆」。但这是**朴素/错误编排下的 cap2**（与
  因子筛选 `naive cap2`/`cap26` 回退一致），并不能否定**正确编排的 cap2**——因子筛选
  `cap2_strawberry_first` 已恢复到 122,075。真正高分选手（Top-10）**统一开 2 块新地**（3 象限），
  证明扩地是**结构性必要**，只是必须配草莓顺序前置与跨回合辖区。
- 真正的差距在**后程生产强度**：强队 late-game `peak_plants` 达 50–90（rkd 90、
  Samantha 51、Straw_hats 41、LitvinKA 58、ayuma 57），而我方**冻结在 39**且 reward
  不再增长。agent 在中局达到稳态后停止扩大生产吞吐，对手则持续种植/收获循环拉高终局
  余额。这与 `bac1fd4` 的"day20→29 塌陷"完全吻合：不是开局，是**后程生产没有二次
  增长**。

**修正结论（2026-08-13 复核 — 推翻「扩地方向错误」）**：第三象限（SW）是**结构性容量杠杆**，
`peak_plants=39` 是 2 象限的**几何天花板**（约 37–39 作物格），并非「中局主动停产」；
`bac1fd4` 的 day20→29 塌陷源于被 tile 上限锁死、无法进入 60 作物状态。**E5-OPTION-002
（扩地作为联合 option）方向正确**，须配合草莓顺序前置 + 跨回合辖区（ROUTE-ZONE-001）修复
work/move 33%/51%→47%/46% 的**次要**效率缺口。下一步 A/B 围绕「扩地时点（day6 LAND_2 /
day10 LAND_3）+ 草莓 cohort + 辖区 + crew 缩放」展开，用 `winrate_gate.py --mode pool` 且
**必须同步看公开 LB**（见 D12）。

**D12（gate≠LB 的治理漂移）**：`55459330`（STRA-ACRE-001）在 `winrate_gate.py
--mode pool` 上以 clustered gate `10/12`、Wilson low `0.552` 判 `STRICTLY_BETTER`
晋级，但公开 LB 实测 **785.5 < 812.0**（`55455634` FERT-PAIR-001）——即**自对弈/
冻结池门禁与公开 LB 背离**。frozen-pool 仅为开放环压力，不能当 reactive 胜率 oracle
（REPLAY_GOVERNANCE 已声明）；今后晋级判定**必须同时看公开 LB**，门禁通过 ≠ 可提交。
属流程级文档—现实漂移，须记入治理。

**D13（EXPERIMENT_HISTORY §16.6/§16.7 临时与 MODELING.md 自相矛盾 — 已推翻）**：2026-08-13 接管当轮，
§16.6 写过「E5-OPTION-002 当前形态不晋级 / 土地扩张显著回退 / 卡 2 象限是经济纪律正确的症状」
、§16.7 写过「E5 扩地方向错误；正确杠杆是后程生产强度；peak_plants=39 是后程生产停滞」——
这与 `MODELING.md` §3.x（2 象限 37–39 作物格为**几何上限**、2026-08-12 已推翻「SW 距 shed 过远」
归因）及证据 `live-gap-cap2-review.json` 因子筛选（`cap2_strawberry_first`=122,075、`next_experiment
=E5-OPTION-002`）**直接冲突**。根因：当轮门禁跑的是**有缺陷 bundle**（`STRAWBERRY` 上限误放大到
27=回退的 `cap26` 变体 + 现金塌缩时点 + 缺跨回合辖区），其 `WORSE` 被误读为「扩地无用」。
2026-08-13 复核：修正草莓 cap 27→18 后 vs-`pass` 由 −14k~−24k 改善至 −9k~−13k，与因子筛选一致；
故推翻 §16.6/§16.7 旧结论，重写：第三象限（SW）是**结构性容量杠杆**，`peak_plants=39` 为几何
天花板，E5-OPTION-002 须作**联合 option**（扩地+草莓前置+ROUTE-ZONE-001+crew 缩放）重做。
**治理教训**：BLUEPRINT 结论须与 `MODELING.md`/证据 JSON 交叉校验，门禁 `WORSE` 须先排除
实现缺陷再下方向性结论。

### 16.8 ROUTE-ZONE-001 实测（2026-08-13）：辖区机制实现，但未达 throughput 目标，门禁 WORSE

**做了什么**：按 §16.6 的 ROUTE-ZONE-001 规格实现了「跨回合象限辖区 + shed 入口亲和性」：
- `src/agent/routing.py`：新增 `unit_home_quadrant`（按**稳定单位索引** round-robin 映射到家象限，
  不随每帧位置抖动 → 单位跨回合停留辖区）、`zone_task_cost`（辖区外任务 +`zone_penalty`、
  shed 取货任务给同象限单位 −`shed_penalty`）、`zone_assignment`，并让 `hungarian_assignment`
  接受可选 `cost_fn`、`assign` 接受 `mode="zone"`。
- `src/agent/strategy.py`：`ROUTING_MODES` 加入 `"zone"`，新增 `route_zone_params`
  （`zone_penalty=6`/`shed_penalty=4`，默认 OFF）；`src/agent/params/strategy.json` 仅加 `route_zone`
  参数块，**`routing_mode` 保持 `hungarian`**。
- `src/agent/scheduler_turn.build_turn_actions`：`mode=="zone"` 时按 `unlocked_quadrants` 计算
  `home_quadrants` 并传入 `assign`。**NW-only（cap0）时所有单位家象限同为 NW，zone penalty 永不触发；生产 cap1 已有 NE，不能套用这一结论**（已用 `assign(...,"hungarian")==
  assign(...,"zone",...)` 单测验证）。

**测量（关键：先发现并修掉了 in-process 跨局缓存泄漏）**：首版 A/B 在单进程内循环跑多局，
`planner_day._WINNER_CACHE` 与 `strategy._CACHE` 在局间泄漏，导致 cap2 配置数字失真（zone_p6+cap2
一度与 cap1 完全相同）。改为 `tools/_route_zone_game.py` **每局独立子进程** + `tools/route_zone_ab.py`
聚合，数字才可信。证据 `replay_catalog/references/route-zone-cap1.json`（默认 2 象限）、
`route-zone-cap2.json`（staged_cap2 3 象限）、`route-zone-pool-zone.json`（精英池）。

| 配置 | reward Δ vs hungarian | work_share | move_share | idle | 备注 |
|---|---|---|---|---|---|
| 默认板 zone(pen6) | +2161（seed0 −682） | −0.6pp | −0.9pp | +1.5pp | 中性偏正、seed0 回退 |
| 默认板 zone_p10 | −3115 | +0.3pp | **+1.0pp** | −1.4pp | 明显更差 |
| cap2 板 zone(pen6) | +705（seed0 −2565/seed1 −650/seed2 +5332） | +0.9pp | −1.2pp | +0.3pp | 中性、2/3 seed 回退 |
| cap2 板 zone_p10 | −3454 | +0.9pp | −0.6pp | −0.3pp | 明显更差 |

**精英池严格门禁（`winrate_gate --mode pool`，临时翻 `routing_mode=zone` 跑完即还原）**：
`games=24 wins=0 losses=24`，clustered `0/12`，Wilson `[0.000,0.243]`，mean 77193 / min 60074，
门禁 verdict 为 **WORSE**（胜率置信上界低于 0.5）。同一当前代码、同一精英池的 Hungarian 基线也是
`0/24`、cluster `0/12`，mean 70346 / min 57782（证据 `route-zone-pool-hungarian.json`）；因此这里的
WORSE 是“未达晋级门禁”的结果，不宣称 zone 相对 Hungarian 的绝对余额更差。`pass` 对手下的中性结果
也不能替代真实对手门禁。

**结论（推翻 §16.6 的隐含假设）**：§16.6/§16.7 把 `work/move 33%/51%→47%/46%` 的「**次要**效率缺口」
归因于「跨回合象限辖区」，实测**不支持**该归因——单位索引→象限辖区的 zoning 在 cap2 板上仅把
 move_share 降 ~1pp、work_share 几乎不动，且没有在精英池门禁中取得胜率优势。根因：匈牙利每回合已按当前位置做
最优指派，加入辖区约束只能**覆盖**最优指派、抬高总行走（pen≥10 时 move_share 反升），跨回合持续性
能榨出的 travel 节省本就极小（~1pp 即天花板）。真正 33%/51%→47%/46% 的缺口极可能来自**种植簇的
空间布局**（把同批作物种在相邻格、让单位在少数相邻格内连浇），而非路由辖区；或本就是 E5 联合 option
里「land+crew 缩放+时点」的副产物，而非独立杠杆。

**处置**：ROUTE-ZONE-001 机制保留为 OFF 实验（`routing_mode="zone"` 可经 `temporary_overrides` 复测），
**不晋级**生产；`strategy.json` 维持 `routing_mode="hungarian"`、`staged_cap2=false`。下一步若再攻
throughput 缺口，应从「种植簇空间布局」或补齐 E5 联合 option 的 crew 缩放/SW 草莓 cohort 入手，而非
强化路由辖区。

**D14（ROUTE-ZONE-001 文档—证据漂移）**：§16.6 写「须配合…跨回合辖区（ROUTE-ZONE-001）修复
work/move 33%/51%→47%/46% 的次要效率缺口」——实测 zoning 未达成该 shift（见上表），属文档对机制杠杆的
过度归因。治理教训同 D13：方向性结论须以干净 A/B + 严格门禁为据，不得仅凭因子筛选的标签式归因。

### 16.9 最新提交 live 回归 + latest-2 位移（D15，2026-08-13 接管复核）

`55471421`（cap1 baseline，git `970a8b4`，`staged_cap2` OFF，HEAD `22f5a02` 代码与之
字节级等价）线上 publicScore 为 **711.8**，显著低于 FERT-PAIR-001 `55455634`（808.3）
与 STRA-ACRE-001 `55459330`（800.5）。但本地 `winrate_gate --mode file` 对 champion 锁
`af14b0f` 判 **STRICTLY_BETTER（8/8 独立簇，Wilson[0.676,1.0]）**——与 LB 再次背离，是
D12（gate≠LB）的再次复现：本地配对门禁相对固定 af14b0f 的确定性自博弈优势，不能预测动态
field 上的配对胜率。

更关键的硬事实：**latest-2 由 {55459330, 55455634} 变为 {55471421, 55459330}**，即
FERT-PAIR-001（808.3，当前线上最高分）已被挤出最终评测跟踪槽。BT 终评只看 latest-2，
故当前跟踪对严格劣于此前。根因是「cap1 baseline」被当作一次常规 challenger 提交，未遵守
§C.2「连续提交 challenger 必须穿插重提 champion」的轮换纪律，把两个 active 槽变成了
[challenger(711.8), 上一 challenger(800.5)]，而最高分 champion 被挤出。

**处置**：立即重提 FERT-PAIR-001 champion（`dist/sub-FERT-PAIR-001-af14b0f.tar.gz`，
SHA-256 `9d69ec80…` 已复核，与 champion-lineage.json 一致）恢复 latest-2；将「最强版」
认知修正为**当前线上最高分 `55455634`/`af14b0f`**，而非任何「本地门禁判赢」的新提交。
治理教训：晋级判定必须同时看公开 LB（D12），且每日轮换必须保证 latest-2 恒含 ≥1 个已知
最高分安全版。

### 16.10 D15 复核修正（2026-08-13 接管，live 数据已更新）

接管当日（2026-08-13 10:03 GMT+8）重新拉取 Kaggle live API：`55471421` 的
publicScore 实为 **853.3**（非本节 §16.9 记录的 711.8），且已占据 latest-2 槽位，
为我方历史最高分。因此 §16.9 的「冠军被挤出、须立即重提 808.3 冠军」处置**已不成立**：
853.3 > 808.3，`55455634`（808.3）虽被挤出 latest-2，但已被 `55471421` 绝对压制，
重提它只会把第 2 槽从 800.5 抬到 808.3、徒耗一次提交并触发下方 D16 完整性风险。

当前 latest-2 = {`55471421` 853.3, `55459330` 800.5}，已满足「latest-2 恒含 ≥1 个已知
最高分安全版」的纪律，**无需紧急提交**。残余风险：公开 LB（853.3）≠ 终评 BT 结果（D12
gate≠LB）；`55471421` 的 cluster gate 为 8/8 STRICTLY_BETTER vs 旧冠军，是最强可用信号，
但终评私有不可见；除非出现干净晋级，否则保留 `55471421` 为锚。

### 16.11 D16（新，artifact 完整性 — 接管复核）

- `shasum dist/sub-FERT-PAIR-001-af14b0f.tar.gz` = **`d8d44444…`**，与
  `replay_catalog/champion-lineage.json` 记录的 `artifact_sha256` = **`9d69ec80…`**
  **不一致**。
- `git cat-file -t af14b0f0` ⇒ commit 存在，但**不在当前分支**
  （`codex/strategy-cluster-research`，HEAD `9e7ce51`），位于 `.wt_fert_base` worktree。
- 推论：`dist/` 由当前分支构建，而非冠军 commit `af14b0f0` + `.wt_fert_base/main.py`；
  磁盘 tarball **不是**已记录 808.3 冠军的已校验副本。
- 处置：在以 `dist/` 重新提交前，须从 `af14b0f0` + `.wt_fert_base/main.py` 重建并复核
  SHA == `9d69ec80…`，或重门禁当前分支构建并更新 lineage 的真实 SHA。在 reconciliation
  完成前，勿将 `dist/sub-FERT-PAIR-001-af14b0f.tar.gz` 当作 808.3 冠军。
- 接管 code review 要点已并入本节 §16.9–§16.12。

### 16.12 D15/D16 再复核（2026-08-13，当前接管）

- Kaggle CLI 在 2026-08-13 10:35 CST 本次最终复核时返回 `55471421=930.4`、`55459330=800.5`、
  `55455634=808.3`；当日额度 `numToday=1`、`numAllowedNow=4`。因此 §16.9 的
  711.8 是提交早期未收敛快照，§16.10 的 853.3 也只是后续时间点；当前结论仍是
  latest-2=`{55471421, 55459330}`，保留 `55471421` 为锚，不因动态分数波动紧急重提。
- D16 已证伪：`shasum -a 256 dist/sub-FERT-PAIR-001-af14b0f.tar.gz` 实得完整 SHA-256
  `9d69ec80efd5d8eff5c0a0a666859c4b196562aae9b4fd4d77278249645e2898`，与
  `replay_catalog/champion-lineage.json` 完全一致。磁盘归档可识别为已记录的
  FERT-PAIR-001 artifact；此前 `d8d44444…` 不是该文件当前内容的 SHA-256，不能作为完整性证据。
- 治理规则：动态 publicScore 只写带时间点的快照；artifact 完整性必须记录算法、完整 digest
  与路径，禁止用来源不明的短摘要下结论。

### 16.13 多模型建议 N1-N4 核验与研究优先级（2026-08-13）

用户提供 hy3 / DeepSeek 九视角与优化建议后，逐项对实际实现复核：

- **N1 confirmed / fixed**：旧 BUILD_ID 未独立覆盖 `params/strategy.json`。现新增
  `STRATEGY_SHA8`，线上与离线打印工具口径一致；测试直接翻转单一 layer flag，要求 ID 改变。
- **N2 confirmed / fixed without behavior change**：cap1 scheduler 有意使用已晋级
  `_CROP_PLANT_PRIORITY=[MELON,WHEAT,CARROT,TOMATO,STRAWBERRY]`，但 planner 发布另一份
  不生效顺序。现 cap1 plan 直接复制真实顺序，并以测试锁定；没有把历史上回退约 20% 的
  strawberry-before-wheat 顺序接入生产。
- **N3 falsified**：`len(opening_book._DAY0)==49`，冻结 SHA-256 仍为
  `398956f2...f9baa`；所谓 62 是源码结束行号，不是条目数。新增显式长度断言。
- **N4 intentional fail-safe**：`budget.py` defaults 比生产 `budget.json` 更紧，只有 ONLINE
  配置缺失/损坏时启用；其目标是更早剥离可选层而非维持正常吞吐。本轮不放宽。

综合路线：P0 扩充代表真实对手分布的独立评测证据并守住 latest-2；P1 依次研究 cap1 空间聚类
与终局清算；P2 才研究完整 SW option（扩地时点、crew、cohort、维护预算、运行时回退）。
ROUTE-ZONE-001 已证伪，不作为 P2 组件复活；空间聚类指作物布局，不是单位辖区。

### 16.14 P1 独立消融：空间聚类与终局临时雇工（2026-08-13）

- **CAP1-SPATIAL-001 rejected**：将 staged cap2 中已有的种植位置偏置拆成独立、默认 OFF 的
  `spatial_cluster` layer。PASS seeds 0..4 的 cap1 基线 mean/min=`125334.6/122441`，聚类版
  `120911.0/110728`，mean `-4423.6`，3/5 seeds 回退；move_share 约改善 1pp，但 idle_share
  约恶化 0.9pp，未转化为余额。结论是“按该偏置聚类”不能作为 cap1 加性优化，不进入冠军门禁。
  证据：`replay_catalog/references/cap1-spatial-screen.json`。
- **TERMINAL-CREW-001 screened positive, promotion rejected**：终局审计发现 day29 强制
  `hire_count=0`，而 seeds 0..4 最终仍有 `[2,0,2,8,13]` 个成熟作物单位留在田间；shed 与
  backpack 均为 0。新增默认 OFF 的 `terminal_crew` layer，仅在 day29 雇佣临时 hands。
  PASS 5-seed 剂量筛选中，2/4/6 hands 相对 cap1 mean 分别 `+761.4/+1075.8/+1181.6`，
  min 也均改善；但 seed1 分别 `-9/-14/-27`，人数增加同时推高 idle_share，故选 4 hands 作
  稳健门禁剂量。seed0 诊断确认成熟残留 `2→0`、余额 `+563`，收益确来自完成清算链。
- 对真实线上锚点 `55471421`（commit `970a8b4`）的独立 seeds 3..10、双座位 file gate：
  16 局 `8W/0D/8L`，按 seed 聚合 `3W/0D/5L`，Wilson95%=`[0.137,0.694]`，mean/min=
  `83652.4/47759`，0 crash，VERDICT=`INCONCLUSIVE`。因此 layer 保留 OFF，**不打包、不提交**；
  不能用 PASS 绝对余额增益替代相对锚点胜率。证据：`terminal-crew-screen.json`、
  `terminal4-vs-55471421-seedcluster.json`。
- **治理修复**：严格门禁 JSON 现在同时落盘 `verdict`、candidate 和 opponent 身份；此前虽有
  配对数据但缺这三项，审计时需依赖命令/文档反推。线上 12:16 CST 动态快照为
  `55471421=864.5`、`55459330=813.8`、`55455634=808.3`；latest-2 不变，额度
  `numToday=1,numAllowedNow=4`，本轮不消耗提交。

### 16.15 P2 榜首条件分支重构与严格晋级（2026-08-13）

- 新抓取榜首 submission `55425101` 的 3 局 replay。共同主干为 day6 `LAND_2`、day7/8/9
  crew `8/10/12`、day11 `LAND_3`；其中 2/3 在 `YARN_STORE` 条件下于约 day12 进入
  `LAND_4`，并转为 sheep-heavy herd。无 `YARN_STORE` 的一局保持 cow-heavy、3 象限。
- 据此将 `staged_cap2` 重构为一个条件联合 option：day6/day11/day12 土地里程碑、
  `YARN_STORE` 驱动的 COW/SHEEP 目标、12-hand expansion crew、约 60-70 crop 容量和
  cash/herd/crop runtime gates。已两次证伪的 `spatial_cluster` 与 `cohort_control` 保持 OFF。
- 诊断纠错：replay 中 `SELL` 条数和请求数量不是实际成交量。榜首会发出大于 shed 的卖单，
  环境卖空即停；此前以 `SELL=482 vs 150` 推断我方销售执行不足不成立。实验输出现在同时记录
  `sell_requested`、按 pre-action shed 截断的 `sold`，以及分品 `PICKUP` 次数/数量。
- 实验治理修复：`e5_joint_ab.py` 的子进程现固定 `PYTHONHASHSEED=0`。路由候选含 set，旧工具
  每个子进程随机 hash seed，使同一 game seed 的分数漂移并污染因子归因。后续所有该工具证据
  以固定 hash 的重跑为准。
- 固定 hash、PASS seeds 0..4 下，feed pickup batch 2 优于 3：mean/min
  `133723.6/121173` vs `130419.6/118055`；cap1 为 `125334.6/122441`。batch 2 减少
  小麦补给碎片且保留更好的下界，作为 staged 参数；证据
  `top1-feed-batch-deterministic-screen.json`。
- **严格晋级**：对真实线上锚点 `55471421`（`.wt_live_anchor/main.py`），独立 seeds 3..10、
  双座位 file gate 共 16 局为 `12W/1D/3L`；seed cluster `7W/0D/1L`，Wilson95%=
  `[0.529,0.978]`，candidate mean/min=`89338.8/47774`，0 crash，VERDICT=
  **`STRICTLY_BETTER`**。证据 `top1-joint-vs-55471421-seedcluster.json`。
- 因此 `staged_cap2=true` 晋级为线上 challenger 候选。它仍不是最终 champion：第一块付费土地
  在 PASS 诊断中常被现金闸门推迟到 day8（榜首为 day6），seed8 cluster 也回退。上线后必须
  保留 `55471421` 在 latest-2，等待动态 BT 反馈再决定 champion/challenger 身份。

### 16.16 D17：TOP1-JOINT-001 线上回归与锚点恢复（2026-08-13）

- `55475042` 从初始 `600.0` 升至 **`752.4`** 的早期快照，随后曾降至 `666.9`，又反弹到
  **`874.0`**，略高于锚点 `55471421=873.6`。因此“752.4 已收敛、线上回归”是过早判断，
  不能作为最终拒绝证据；它反而再次证明动态 field BT 的单点读数不可与固定锚点 file gate
  直接对照。处置修正：TOP1-JOINT-001 暂不晋升 champion，也不据早期低分继续线上微调；保留
  replay 与后续长窗口分数作为证据。
- 当时按 latest-2 纪律重提 cap1 锚点 lineage：从 commit `970a8b4` 的临时 worktree使用该
  commit 自己的 `tools/package.py` 重建，包内复核 `staged_cap2=false`，87.4 KiB，PACKAGE OK，
  SHA-256 `9e21ce155d29009ee835f477272beccc4dfef58d2dde2781b2501445a9ac3364`；
  新 submission `55475147`，上传后状态 `PENDING`。latest-2 将恢复为锚点重提 + 回归 challenger，
  至少一个槽保持已知安全行为。
- Artifact 治理新增教训：第一次重建命令虽在旧 worktree 执行，却错误调用了主工作区的绝对路径
  `tools/package.py`，因此仍打出了 staged ON 包；包内开关复核及时拦截，未上传。重建历史版本时
  必须调用目标 worktree 内的打包脚本，并在上传前检查归档内 strategy 真源。
- “首块土地 day5”参数消融与基线 5 seeds 的 reward、quadrant day、动作统计逐项完全一致；
  首块土地仍在 day8，说明约束是现金 reserve 而非 calendar gate。该无行为差异变体不保留、
  不门禁、不提交。下一轮若研究早扩地，必须改变前五日资本配置，而不是继续提前日期参数。

### 16.17 TOP1-CAP2-001：移除迟到第四象限（2026-08-13）

- `55475042` 的 3 局线上 replay 已同步，其中 1 局 validation 自博弈、2 局 public；公开局
  `1W/1L`，我方余额 `115396/72968`，所有状态 DONE。候选并非运行崩溃，而是绝对生产提升
  未稳定转化为 field 胜率。锚点 `55471421` catalog 有 38 局，mean balance `80355`、win rate
  `56.8%`；联合版当前 mean `94182`、win rate `50%`，样本对手强度不同，均值不可直接比较。
- replay 的可行动偏差：我方首块土地固定 day8，第二块 day11，第四象限迟至 day15/day18；
  validation 自博弈甚至只完成 3 象限。第四象限投入发生太晚，资本和维护成本缺少回收窗口。
- 单变量消融将 `max_paid_land 3 -> 2`，保留 mixed herd、crew12、作物 caps、feed batch2 和所有
  runtime gates。固定 hash、PASS seeds 0..4：4 象限版 mean/min=`133723.6/121173`，3 象限版
  `142005.8/131569`，分别改善 `+8282.2/+10396`；平均 quadrants `3.6 -> 3.0`。
- 对线上锚点 `55471421`，seeds 3..10 双座位严格 file gate：16 局 **`16W/0D/0L`**，
  8 个独立 cluster 全胜，Wilson95%=`[0.676,1.000]`，mean/min=`93581.2/61749`，0 crash，
  VERDICT=`STRICTLY_BETTER`。相较 TOP1-JOINT-001 的 `7/8`，信号和下界都改善。
- 处置：`max_paid_land=2` 晋级为 TOP1-CAP2-001 challenger；先完成测试/打包/Git，再使用倒数
  第二个当日额度。latest-2 必须保留 `55475147` 锚点恢复版，最后一个额度只用于线上回归恢复。

### 16.18 过程文档合并说明（2026-08-13 清理）

> 本节约等于“过程文档墓碑 + 唯一未落盘内容”。2026-08-13 文档治理清理中，以下 8 个临时过程
> 文档的结论已并入本节 §16.1–§16.17，正文删除：`CODE_REVIEW_TAKEOVER` / `QUADRANT_STRATEGY_ANALYSIS`
> / `HERD_SIZE_LEVER` / `OPTIMIZATION_ROADMAP` / `COHORT_DECOMPOSE_FINDINGS` / `PERSPECTIVES_ANALYSIS`
> / `TAKEOVER_REVIEW` / 根目录 `overview_d_e_track.md`。**今后纪律：已验证结论直接写入本节或
> `MODELING.md`，不再新建临时 .md（遵循 Occam's razor）。** 被删文档均仍在 git 历史中可追溯。

#### 16.18.1 动物群规模杠杆（MEASURED，2026-08-13 Windows）
- **差距**：生产态运行 `yarn_branch_animals=18` → 终局占用约 17–19 只动物；榜首约 13–14 只。约 5 只冗余动物
  占用约 5 块作物 tile，曾被假设为 day20→29 相对塌陷的近端成因。
- **控制点**：`planner_day._staged_animal_targets`（`planner_day.py:278-299`）。`YARN_STORE` 已解锁时走
  yarn 分支（`yarn_branch_animals` 默认 18）；仅当 YARN_STORE 未解锁才走 cow 分支（`cow_branch_animals`
  默认 14）。**生产跑的是 yarn 分支**，故真正杠杆是 `yarn_branch_animals` 而非 `cow_branch_animals`。
- **验证（RETIRED 扫描器，2026-08-13）**：原 `tools/herd_sweep.py`（bg `TljjLi`）/`tools/param_search.py`（`V4tl0T`）
  已销毁（§16.19.5）：TljjLi 读错 observation 字段致 herd 恒为 0。**不得重建那些工具**。
- **正确度量重测（2026-08-13）**：新工具 `tools/herd_lever.py`，`GameState.animal_structures()` 数 COOP/PASTURE，
  同时记 `tile["animal"]` 占用数。Screen seeds 0–11，**held-out 12–23**，vs PASS，10 workers。
  证据 `replay_catalog/references/herd_lever.json`。
  Screen：`YARN_STORE` 9/12 解锁。Held-out：6/12 解锁。未解锁时四档余额/占用**逐字节相同**（cow=14 分支）。

| split | yarn | mean | min | dmean vs18 | occ | st | 全 seed ≥0.98×18 |
|---|---|---|---|---|---|---|---|
| screen 0–11 | 12 | 132625 | 112461 | **+1761** | 13.00 | 14.08 | 9/12 FAIL {1,2,9} |
| screen 0–11 | 14 | 130772 | 112785 | −92 | 14.00 | 14.08 | 9/12 FAIL {1,2,9} |
| screen 0–11 | 16 | 130428 | 106488 | −436 | 15.50 | 15.58 | 9/12 FAIL {1,2,9} |
| screen 0–11 | 18 | 130864 | 103061 | 0 | 17.17 | 17.50 | 12/12 |
| held-out 12–23 | 12 | 127603 | 105024 | **+2349** | 13.50 | 14.08 | 10/12 FAIL {17,18} |
| held-out 12–23 | 14 | 125762 | 105024 | +508 | 13.92 | 14.08 | 10/12 FAIL {17,18} |
| held-out 12–23 | 16 | 126462 | 94099 | +1208 | 15.00 | 15.00 | 12/12 PASS* |
| held-out 12–23 | 18 | 125254 | 94249 | 0 | 16.00 | 16.42 | 12/12 |

\*yarn=16 held-out 过 per-seed 0.98，但 min 94099 < 18 的 94249（G2 的 min 不退化也会挡），且 screen 失败。**两段交集只有生产 18**。
- **G1 终局对照（同 seed yarn=12 vs 18；occ=占用 / st=animal_structures / Y=YARN_STORE）**：
  旋钮只在 yarn 店解锁时动（screen 9/12、held-out 6/12）。未解锁则 occ/st/bal 与 18 相同。

| split | seed | Y | occ12 | occ18 | st12 | st18 | bal12 | bal18 |
|---|---|---|---|---|---|---|---|---|
| screen | 0 | Y | 13 | 18 | 14 | 19 | 141687 | 131569 |
| screen | 1 | Y | 13 | 18 | 14 | 18 | 160233 | 164051 |
| screen | 2 | Y | 13 | 18 | 14 | 19 | 137526 | 143857 |
| screen | 3 | N | 14 | 14 | 14 | 14 | 132352 | 132352 |
| screen | 4 | N | 14 | 14 | 15 | 15 | 138200 | 138200 |
| screen | 5 | Y | 12 | 18 | 14 | 18 | 119319 | 117859 |
| screen | 6 | Y | 13 | 18 | 14 | 19 | 138717 | 134128 |
| screen | 7 | N | 14 | 14 | 14 | 14 | 124421 | 124421 |
| screen | 8 | Y | 14 | 18 | 14 | 18 | 131771 | 126274 |
| screen | 9 | Y | 12 | 19 | 14 | 19 | 112461 | 120585 |
| screen | 10 | Y | 12 | 19 | 14 | 19 | 115535 | 103061 |
| screen | 11 | Y | 12 | 18 | 14 | 18 | 139282 | 134011 |
| held-out | 12 | N | 14 | 14 | 14 | 14 | 130861 | 130861 |
| held-out | 13 | N | 14 | 14 | 14 | 14 | 105024 | 105024 |
| held-out | 14 | N | 14 | 14 | 14 | 14 | 118991 | 118991 |
| held-out | 15 | Y | 13 | 18 | 14 | 19 | 154508 | 150896 |
| held-out | 16 | Y | 13 | 18 | 14 | 19 | 109386 | 94249 |
| held-out | 17 | Y | 13 | 18 | 14 | 19 | 139221 | 143754 |
| held-out | 18 | Y | 13 | 18 | 14 | 19 | 143129 | 146481 |
| held-out | 19 | N | 14 | 14 | 14 | 14 | 122040 | 122040 |
| held-out | 20 | N | 14 | 14 | 14 | 14 | 110138 | 110138 |
| held-out | 21 | N | 14 | 14 | 14 | 14 | 122241 | 122241 |
| held-out | 22 | Y | 13 | 18 | 15 | 19 | 141164 | 141729 |
| held-out | 23 | Y | 13 | 18 | 14 | 18 | 134528 | 116644 |
- **G2 held-out H2H**（yarn=12 vs 生产 `main.py` IsolatedFileAgent，seeds 12–23 双座位）：
  4W/7D/1L，paired=0.625，Wilson95% **ci_low=0.354**（≤0.5），mean **93879** vs 基线 88477，
  min **48636** vs 46268，0 crash，verdict=**INCONCLUSIVE**。公开 LB **未测**（未提交）。
  证据 `replay_catalog/references/herd_g2_heldout.json`。
- **绑定细节**：`yarn=12` 并不能把终局占用钉在 12——day 11 仍 target 14 且目标只增不减，yarn seed 占用 12–13，
  cow seed 占用 14。`animal_structures()` 始终 ≥14（含空棚），**占用数才对应“榜首 13–14 只”**。
- **结论**：更小 herd **不是无条件正杠杆**。vs-PASS mean/min 在 screen 与 held-out 都升，但脆弱 seed
  在两段都存在（{1,2,9} / {17,18}），G2 Wilson 达不到 `ci_low>0.5`，不得晋级。
- **晋级门槛**：仅当 `STRICTLY_BETTER`（Wilson `ci_low>0.5` 且 mean/min 不回退）**且** 公开 LB 不回退
  （D12：门禁≠LB）才晋级 / 打包 / 提交；经 `tools/stage2_verify.py`（`--mode live` 或 `--mode pool`）复核。

#### 16.18.2 门禁与提交纪律（摘要，原 TAKEOVER_REVIEW G4/G6/G7）
- 每次行为改动 → `winrate_gate --mode file --opponent <champion-lock>` 须 `STRICTLY_BETTER`
  （`ci_low>0.5` 且 mean/min/崩溃率不回退）；否则仅作 challenger，不替换 champion、不污染 latest-2。
- 严禁仅凭 vs-PASS 上界压力输入晋级（D12：`gate ≠ LB`）；公开 score 不要求逐次单调，但 champion 锁版本分数非减。
- latest-2 须恒含 ≥1 个已知最优（3 象限，`max_paid_land=2`）；两个 active 槽不得同时是未验证实验。
- 沙箱禁止自动上传 → 输出完整手动命令 `.venv/bin/kaggle competitions submit kaggriculture -f sub.tar.gz -m "..."`；
  每次提交回填 `SUBMISSIONS.md`（id/score/BUILD_ID/包 SHA-256）。

### 16.19 选定架构：离线大规模搜索 → 蒸馏 → 1s 在线推理（2026-08-13 确立）

> **用户于 2026-08-13 明确认可的核心 insight，作为后续所有搜索/优化工作的总纲，context
> 压缩时不得丢失。** 原"力大砖飞"=对高层旋钮做参数网格扫描（`param_search.py`/`herd_sweep.py`）
> 已被证伪并退休（见 §16.18.1 RETIRED + Task #18 销毁）；本节约等于新方向的"单一事实来源"。

#### 16.19.1 总架构（elegant 力大砖飞）
- **离线**：用真实 `kaggle_environments` 做海量 rollout / self-play / 有界视野搜索（多进程并行，
  `param_search.py` 已验证可行），吞掉大量机器算力。
- **蒸馏**：把离线搜出的强策略**压缩成紧凑策略**——要么是一组精炼参数，要么是一个小模型/回归器。
  **线上不查表、不做深搜，只做 1s/回合的轻量推理。**
- **在线**：`actTimeout=1s` + `remainingOverageTime=60s` 的硬约束决定：任何"完整对策表"必须离线
  预计算并蒸馏，线上只做 cheap inference。这是把"力大砖飞"从不可计算的 720 层整树求解，转译为
  **可计算的离线算力投入**。

#### 16.19.2 Scaling-law 框架（可度量，非玄学）
- 度量 = 相对基线的胜率/余额提升；门禁用既有 `min≥0.98×基线` 双门禁（即用户说的"加随机种子提
  稳健"的形式化——跨 seed ensemble 要求 min 而非只 mean）。
- **实测 scaling 曲线**：横轴=搜索深度/rollout 数（对数），纵轴=胜率。先按幂律陡升，到一个
  **knee** 后边际算力失效，最终撞**天花板**（种子噪声 + 1s 在线约束 + simulator fidelity）。
- 价值：找到 knee 即知"再砸机器还值不值"，避免无底洞式吃机器配置。

#### 16.19.3 整树求解为何不可算（边界，先当刹车）
- 分支因子^720（每回合合法动作组合量级 10³ → 10²¹⁶⁰ 状态），远超可计算上限。
- simultaneous-move + 不完美信息 → 纳什均衡求解（一般博弈 EXP/PPAD-hard），非 minimax。
- 故必须**有界**：开局（opening book 已固化）+ 收官（最后 ~5–10 天，资源锁定、决策少，可后向归纳/
  MCTS 精确解）+ 中段（战略决策粒度搜索，非原始 (x,y,action) 粒度）。

#### 16.19.4 有序路线图（用户 2026-08-13 拍板）
1. **`endgame-solve` 原型**（DONE，2026-08-13）：后向诱导/局部搜求解最后 N 天，验证 last-2 翻盘是否真可行、
   杠杆多大。这是蓝图里最可算、性价比最高的"完整对策"核。结果见 §16.19.4.1。
2. **并行吞吐测试**：测多进程模拟器吞吐（games/sec vs worker 数），定 scaling 曲线起点（算力预算）。

#### 16.19.4.1 endgame-solve 原型结果（2026-08-13）：收官杠杆过小，非 last-2 翻盘杠杆
- 方法：`tools/endgame_solve.py` monkeypatch `LIQUIDATE_FROM_DAY`（默认 28，market_planner.py:15），
  扫 `24/26/27/28/29/31`，vs PASS 跑满 30 天，5 seeds，测终局余额灵敏度。这是**单 agent 上界**
  （真实对局双方都优化，边际更小）。
- 结果（mean 余额，dmean vs 基线 28）：
  `24=140734(-1272)` / `26=142458(+453)` / `27=142371(+365)` / `28=142006(基准)` / `29=141735(-271)` /
  `31=141525(-480)`。
- 解读：清算日灵敏度仅 **~1.2% 余额（最佳 vs 最差 ~1700 coins）**，且落在种子噪声内；默认 28 已近最优。
  **收官清算几乎无遗漏价值**（agent 内置 day-28 全量抛售已覆盖）。
- 结论：完美收官求解（即便吃满这 ~1% 上界、真实对局远小于此）**不足以翻接近的 last-2 局**。last-2 由
  Bradley-Terry 对 last-2 提交的整体强度决定，边缘在**中段**（作物配比 / 牲畜 / 扩地时机 / crew），不在收官。
- 行动：**不把"力大砖飞"算力砸进收官 MCTS**；重定向到路线图 step 3 中段战略搜索 + 蒸馏。收官仅保留现有
  day-28 清算即可。并行吞吐测试（step 2）仍做，为重定向后的中段搜索定算力预算。

#### 16.19.4.2 并行吞吐 / scaling 起点（2026-08-13）：机器层 knee
- 方法：`tools/throughput_test.py`，20 局/点，workers 1→5（w≥6 触发 OOM SIGKILL，已证）。
- 结果（games/sec）：`w=1→0.44` / `w=2→0.31` / `w=3→0.40` / `w=4→0.52` / `w=5→0.63`。
- 解读：**吞吐随 worker 非单调、亚线性**；峰值 ~0.63 g/s @ w=5；w≥6 OOM。本机"力大砖飞"算力
  hard knee ≈ **4–5 workers / ~0.6 games/sec**。kaggle_environments 模拟为 CPU+内存密集型，fork 多进程
  不带来线性加速（w=2 反而更慢，争用/热降频）。
- scaling 含义：筛 N 局耗时 ≈ N/0.6 s。1e4 局 ≈ 4.6h，1e5 局 ≈ 46h（单机真实上限）。
  这正印证用户"吃机器配置"的担忧——knee 在**机器层（核/RAM）**，不在算法层。
- 行动：中段战略搜索必须在此预算内设计（粗粒度参数 + 少量 seed 交叉验证 + 早停/双门禁防过拟合），
  **不可无脑铺满网格**；优先用 `min≥0.98×基线` 门禁筛幸存者，而非堆量。后续若需更大算力，须换多机/分布式，
  超出本沙箱范围。Mac 数字仅作历史对照；**当前搜索预算以 §16.19.4.3 Windows 重测为准**。

#### 16.19.4.3 Windows / 7945HX 吞吐重测（2026-08-13）：搜索预算
- 机器：AMD Ryzen 9 7945HX 16C/32T、16GB DDR5，Windows 10，Python 3.13.15，`kaggle-environments==1.32.6`
  （`kaggriculture.py` SHA-256 `fb9215c5…ba2bcf` 匹配）。venv **`--no-deps` 安装引擎**：完整 PyPI 依赖会拉
  jax/transformers，把 16GB 搜参内存吃光；评分只需要引擎本体 + 已 pin 的 numpy/jsonschema/requests。
- 方法：`tools/throughput_test.py --seeds 20 --max-workers 12`。Windows 无 `fork`，探针改为 `spawn`（失败即停）。
  证据 `replay_catalog/references/throughput.json`。
- 结果（games/sec）：`w=1→0.34` / `2→0.59` / `3→0.81` / `4→1.06` / `5→1.49` / `6→1.51` /
  `7→1.90` / `8→1.89` / `9→1.89` / `10→2.56` / `11→2.56` / `12→2.51`。12 workers **未 OOM**。
- 解读：相对 Mac（峰值 0.63 g/s @ w=5，w≥6 OOM），本机峰值 **2.56 g/s @ w=10–11**（约 4.1×），
  w=12 微降。曲线呈台阶（5–6 / 7–9 / 10–11），不是 Mac 那种 RAM SIGKILL knee。20 局/点含 spawn
  启动开销，真实长搜（池常驻）不会更差。§16.19.6 迁移前预测 ~1.3–1.5 g/s @ 10–11w **低估了**——
  主要因为 slim venv 把每 worker 内存从 ~1.2GB 量级打下来。
- **搜索预算（本机）**：默认 **10 workers / ~2.5 g/s**。1e4 局 ≈ 1.1h，1e5 局 ≈ 11h。中段网格仍须
  粗粒度 + 全 seed `min≥0.98×基线` 早停，不可铺满。
3. **中段战略搜索 harness**（DONE，2026-08-13）：见 §16.19.7。本邻域无 `STRICTLY_BETTER` 幸存者；
   蒸馏方向改为条件策略，而不是再铺静态网格。

#### 16.19.5 保留 / 退休清单
- **退休（Task #18 销毁并提交）**：`tools/param_search.py` / `tools/herd_sweep.py` / `run_search_herd.sh`
  / `replay_catalog/references/grid_herd_fix.json` / `param_search.json` / `herd_sweep.json`。
  证伪证据：V4tl0T = 96 组合仅 4 survivor 且全部 `dmean=+0`（null）；TljjLi = `_final_herd` 读错
  observation 字段致 herd 恒为 0（度量坏，结论不可信）。
- **保留并复用**：`tools/stage2_verify.py`（winrate-gate 评估器；Windows 无 `run_stage2.sh`，直接调
  `stage2_verify.py --mode pool`）；`tools/policy_graph.py`；本轮新增 `tools/herd_lever.py` /
  `tools/midgame_search.py`（正确 herd 度量 + 战略粒度搜索，**不是**已销毁的 param_search/herd_sweep）。
- **临时过程文档纪律**：§16.18 已立——结论直写本节/`MODELING.md`，不新建临时 .md。

#### 16.19.6 迁移到 Windows / AMD 机（GitHub 私有仓 + 连接器，2026-08-13）

- **动机**：Mac = 4 物理核 / 8GB，吞吐 knee 在 5 workers（见 §16.19.4.2）。目标机 = AMD Ryzen 9 7945HX（16C/32T）/ 16GB DDR5-5600。
- **实测（2026-08-13，§16.19.4.3）**：峰值 **2.56 g/s @ 10–11 workers**（约 4.1× Mac），12w 未 OOM。
  迁移前预测 ~1.3–1.5 g/s 低估了；前提是 `kaggle-environments==1.32.6` 用 `--no-deps` 安装，避免 jax/transformers。
  当前搜索默认 10 workers。若升 32GB 再测 w>12，不在本轮预算内。
- **合规红线**：Kaggle 赛期内公开解法代码通常违规 → **只用 PRIVATE 仓库**，禁止 PUBLIC（取消资格风险）。
- **主机（已上线，2026-08-13 18:22 CST）**：GitHub **PRIVATE** 仓 `git@github.com:Cavaradossi/kaggriculture.git`（owner=**Cavaradossi**，`cavarad0ssi@outlook.com`；备身份 `Woo Hoo <w00oiiaioiiiai@gmail.com>`）。已验证远端含 4 分支 + 8 标签，123 commits / 238 跟踪文件（replay/.venv/.wt_*/dist 全被 gitignore 排除，未上传）。
- **鉴权（实际路径 = SSH 部署密钥）**：连接器 `create_repository` 返回 `403`（集成令牌无建仓权限），沙箱亦无 git 传输凭据（`GITHUB_TOKEN`/`gh`/keychain 皆空）。改用 SSH：在 Mac 生成 ed25519 部署密钥（`/tmp/kaggriculture_deploy`，**不进仓库/不提交**），用户将公钥贴入 GitHub → 我用 `GIT_SSH_COMMAND="ssh -i /tmp/kaggriculture_deploy"` 完整推送历史/分支/标签。22 端口经测试已通。
- **本地已备**：仓库级 git 身份已设为 **`Cavaradossi <cavarad0ssi@outlook.com>`**（全局 `Ethan Yu` 未动，可回退）。
- **推送命令（连接器就绪后执行）**：
  ```
  git remote add origin <github-private-url>
  git push -u origin --all        # 推送 4 分支：master / codex/strategy-cluster-research / codex/crop-mix-mid / codex/live-recovery-terminal-logistics
  git push origin --tags         # 推送 8 个提交标签 baseline/v0.1 + sub/2026-08-10..12-*
  ```
  不推送：`replay/`(7.7G, gitignored) / `.venv/`(213M, 平台绑定) / `.wt_*/`(本地 fixture) / `dist/` / `sub.tar.gz`。
- **1.32.6 锚点**：PyPI 确认 `kaggle-environments==1.32.6` 已发布未撤回 → Windows 直接 `pip install kaggle-environments==1.32.6`，**无需搬运 60MB wheel**（fallback 在 Mac `/tmp/kagg_w6/*.whl`）。
- **Windows 端重建**：`git clone` → `python -m venv .venv`（Py3.13）→ `pip install kaggle==2.2.4 numpy==2.5.1 pytest==9.1.1 jsonschema==4.26.0 requests==2.34.2` → **`pip install --no-deps kaggle-environments==1.32.6`**（完整依赖会拉 jax/transformers，16GB 搜参不可用；引擎哈希仍须 `fb9215c5…ba2bcf`）→ 按需 `git worktree add .wt_champion <tag>` → `pytest -q` 应全绿。Windows 默认 locale=GBK，源码扫描须 `open(..., encoding="utf-8")`。
- **Cursor 交接**：沿用 §16.19 总纲（离线搜索→蒸馏）；endgame-solve 已证死路（§16.19.4.1）；Mac knee 见 §16.19.4.2，**当前搜索预算见 §16.19.4.3（10w / ~2.5 g/s）**；中段静态网格见 §16.19.7（无 STRICTLY_BETTER）；forbid 重建已销毁的参数扫描工具。

#### 16.19.7 中段战略搜索第一轮（2026-08-13 Windows）

- **方法**：`tools/midgame_search.py`。战略粒度网格（非原始 (x,y,action)）：
  `yarn_branch_animals∈{12,18}` × `first_land_day∈{6,8}` × `second_land_day∈{10,11}` ×
  `expansion_hands∈{8,12}` × `strawberry_cap∈{28,34}` = 32 combo，`max_paid_land=2` 固定。
  seeds 0–11 vs PASS，10 workers（384 局，2.88 g/s）。门禁 1：每个 seed ≥0.98×同 seed 生产基线
  **且** mean 不回退 **且** min≥0.98×基线 min。门禁 2：幸存者进 `stage2_verify.py --mode pool`。
  证据 `replay_catalog/references/midgame_search.json` / `midgame_stage2.json`。
- **门禁 1**：31 个非生产 combo 仅 1 个过筛，且是 **null alias**：`first_land_day=8` 与生产 `=6`
  的 12-seed 余额向量逐项相同（现金闸门仍把首块地推到 day8，日历参数不绑定；与 §16.16 消融一致）。
  唯一 mean 正方向是 `yarn=12` 保持其余生产参数：mean/min `132625/112461`（+1761/+9400），占用 herd 13.0，
  但 seeds **1/2/9** 破 0.98。`hands=8`、`second_land_day=10`、`strawberry_cap=28` 全部 mean 为负。
- **门禁 2**：该 alias vs 冻结 replay pool 与生产基线逐项相同：`0W/0D/12L`，paired=0.000，
  Wilson95% `[0.000, 0.243]`，mean/min `78406/38805`，verdict=`WORSE`。**STRICTLY_BETTER = 0**。
  （open-loop 顶尖 replay 压力下生产自己也是 0 胜；此池不能当"已赢过场"，只能当相对基线的配对门禁。）
- **公开 LB**：本轮不提交，D12 的 LB 门未测。
- **Held-out（seeds 12–23，同网格 vs PASS）**：同样只有 `first_land_day=8` null alias 过筛（mean/min
  与生产 `125254/94249` 逐项相同）。`yarn=12` 仍是最大 mean 正方向（`127603/105024`，+2349）但
  seeds **17/18** 破 0.98。没有 combo 同时通过 screen 与 held-out。证据
  `replay_catalog/references/midgame_search_heldout.json`。
- **对蒸馏的含义**：这一邻域的静态 combo **没有可晋级幸存者**。yarn=12 的均值增益是过拟合到部分 seed
  的上界，不能蒸馏成无条件参数。下一步若蒸馏，应做 **条件策略**（yarn 店 × 脆弱 seed 形态），
  而不是再扫 `first_land_day` / 把 32 格加密。hands<12、提前 LAND_3、砍草莓 cap 在本网格里是负杠杆。

#### 16.19.8 本轮验收自报（G1/G2/G3，2026-08-13）

环境：`kaggle-environments==1.32.6`，`kaggriculture.py` SHA-256 `fb9215c5…ba2bcf`。未新建临时 .md。
未复活 `param_search.py`/`herd_sweep.py`。Herd 度量 = `GameState.animal_structures()` + 占用数。

| 实验 | G1 旋钮动了 | G2 STRICTLY_BETTER（必报 min） | G3 问题有答案 |
|---|---|---|---|
| (a) 吞吐 knee | N/A（测机器不是旋钮） | N/A | PASS：10–11w / 2.56 g/s |
| (b) yarn herd | **PASS**：yarn 解锁时 occ 18→12–13；未解锁则与 18 逐字节相同。对照表在 §16.18.1 / `g1_table` | **FAIL 晋级**：held-out H2H 4W/7D/1L，ci_low=**0.354**，mean **93879**/min **48636** vs 基线 88477/46268（mean/min 不退化），verdict=INCONCLUSIVE。公开 LB 未测 → 不能称 STRICTLY_BETTER | **PASS**：更小 herd 不是无条件正杠杆；脆弱 seed screen{1,2,9} held-out{17,18} |
| (c) 中段网格 | **PASS**：yarn 同上；`first_land_day` 6↔8 为 null（现金闸，根因已写）；hands/land3/草莓 cap 均改变 mean（负向） | **FAIL 晋级**：screen+held-out 唯一幸存者是 null alias。pool 0W/12L ci_low=0.000 mean **78406**/min **38805** WORSE。yarn=12 G2 见上 INCONCLUSIVE。公开 LB 未测。STRICTLY_BETTER=0 | **PASS**：无顶 survivor；null 根因=日历参数不绑定；蒸馏应走条件策略 |

红线自检：度量字段正确；未复活销毁工具；mean **和** min 都报了；held-out 已跑；null 有根因；引擎 1.32.6；无临时 .md。
本轮 **不晋级、不提交**。G2 第三款 public-LB 只能在提交后测，当前按硬规则未提交，故 G2 整体不得标 PASS。

#### 16.19.7 行为轴旋钮重构（P0，2026-08-13 确立，待 Cursor P1 搜索）

- **动机**：§16.19.4 路线 3 中段战略搜索，必须搜**行为轴**而非生产参数。图挖掘
 （`replay_catalog/references/policy_graph_self.json` 的 `divergences`）给出 6 个真分歧，
  聚成 3 个行为轴（均 vs 冠军共识，样本充足）：
  ① **开局 CARE**（day0–1）：对方 `CARE`，我方 `PASS`；② **早期 WHEAT 采购**（day0–3）：
  对方 `BUY_PRODUCT/PLANT WHEAT`，我方 `COLLECT_FERTILIZER/PASS`；③ **大群中段再平衡**
  （herd≈12–14+，day3–9）：对方 `HARVEST/BUY_SEED WHEAT/WATER`，我方
  `SELL FERTILIZER/PLANT STRAWBERRY/PLANT MELON`。
- **根因**：`strategy.temporary_overrides`（`src/agent/strategy.py:236`）只能切
  `routing_mode/layers/params`，**切不了硬编码行为**；Cursor 早期 `midgame_search.py` 扫的 5 个
  轴全是生产参数（yarn_branch_animals / first/second_land_day / expansion_hands /
  strawberry_cap），碰不到上述行为轴（G3 失败）。
- **P0 交付**：新增 `behavioral_search` 策略层（`src/agent/strategy.py` +
  `params/strategy.json`），含 3 个旋钮，全部默认 `false`（零回归）：
  - `open_care` / `open_care_day`：开局把动物 CARE 任务优先级抬到 bootstrap 种植之前。
  - `early_wheat_procure` / `early_wheat_day`：早期把 `COLLECT_FERTILIZER` 换成
    `BUY_PRODUCT WHEAT`（shed 有容量时）。
  - `large_herd_rebalance` / `large_herd_threshold`：herd≥阈值时，把 STRAWBERRY/MELON
    扩种让位给 HARVEST/WATER（仅当确有收获/灌溉活可重定向，避免饿死作物经济）。
  - 改动全部落在 `scheduler_turn.py` 的 **guard 分支**（`if behavior[...]`），默认层 OFF
    → 路径与重构前逐字节一致。
- **零回归证据**：`tests/t6_stress/test_behavioral_search.py`（5 项全绿）；层 OFF 时
  seed0-vs-PASS 严格等于 `HEALTHY_SEED0_REWARD = 131569.0`（与 `test_degrade.py` 锚点一致）。
- **可搜索性证据**：启用全部轴 → seed0 奖励 ≠ 基线（轴非 no-op）；`large_herd_rebalance`
  seed0 单开 = 125274（Δ−6295，温和信号；早期粗暴"全禁扩种"会暴跌至 74958，已改为温和版）。
  `open_care`/`early_wheat_procure` 在 seed0 上 Δ=0（分歧态分布在多 seed 池，非 seed0 独有，
  P1 跨 seed 搜索才会显信号——若某轴全 seed 无信号则 Gate B 判其证伪，依规不晋级）。
- **P1 搜索（2026-08-13 Windows，Gate B FAIL）**：`tools/behavioral_search.py`，只搜这 3 个行为轴
  （非生产参数，非已销毁的 param_search/herd_sweep）。单轴 + 阈值，不铺满阶乘；train 0–11 /
  held-out 12–23 vs PASS，10 workers，216+24 局，2.64 g/s。证据
  `replay_catalog/references/behavioral_search.json`。

| 轴 | G1 旋钮动了 | train per_seed_ge_0.98 | held-out 同 | H2H ci_low | n_strictly_better |
|---|---|---|---|---|---|
| open_care day∈{1,2} | **null**：24/24 seed 与基线逐字节相同 | True（别名） | True（别名） | 未跑（别名） | 0 |
| early_wheat day∈{2,3,4} | **null**：24/24 相同 | True（别名） | True（别名） | 未跑（别名） | 0 |
| large_herd thresh∈{10,12,14} | **PASS**：12/12+12/12 seed 余额全变 | **False** | **False** | 未跑（屏失败） | 0 |
  最佳 herd 档 thresh=12：train mean/min **129139/105121**（dmean **−1725**，min +2060）fail {0,1,2,5,9}；
  held-out **124322/87354**（dmean **−932**，dmin **−6895**）fail {16,18,19,22}。thresh 10/14 均值更差。
- **null 根因**：`open_care` 只在 Hungarian 任务里把已喂未 CARE 的 rank 2→0；day 0–1 开局仍在
  PLACE/FEED/种植，CARE 任务根本不入队，抬 rank 无绑定。`early_wheat_procure` 只在动物格 feed+care
  之后拦截 `COLLECT_FERTILIZER` 并要求 shed 已有 WHEAT；开局走不到这条 in-place 路径，图挖掘的
  `BUY_PRODUCT WHEAT` 分歧未接到。
- **G1 终局对照（large_herd thresh=12 vs 生产，train vs PASS）**：

| seed | bal 生产 | bal t12 | Δ |
|---|---:|---:|---:|
| 0 | 131569 | 125274 | −6295 |
| 1 | 164051 | 136039 | −28012 |
| 2 | 143857 | 128494 | −15363 |
| 3 | 132352 | 141169 | +8817 |
| 4 | 138200 | 138716 | +516 |
| 5 | 117859 | 109154 | −8705 |
| 6 | 134128 | 144111 | +9983 |
| 7 | 124421 | 138112 | +13691 |
| 8 | 126274 | 141427 | +15153 |
| 9 | 120585 | 108867 | −11718 |
| 10 | 103061 | 105121 | +2060 |
| 11 | 134011 | 133188 | −823 |
- **判定**：三轴均未过 Gate B。open_care / early_wheat **证伪（无信号）**；large_herd **有信号但不稳健
  且 mean 回退**。默认层保持 OFF。不晋级、不改 `strategy.json`、不提交。P3 yarn 次级杠杆未做（P1 未过 Gate B）。
- **Gate A**：Windows `kaggle-environments==1.32.6`，引擎 SHA-256 `fb9215c5…ba2bcf`，seed0 余额
  **131569.0**，两跑动作 720/720 一致，层 ON 但三开关全 false 仍为 131569.0。证据
  `replay_catalog/references/gate_a_fidelity.json`。

### 16.19.9 P1 验收自报（Gate A/B/C，2026-08-13）

环境：`kaggle-environments==1.32.6`，引擎 `fb9215c5…ba2bcf`。未新建临时 .md。未复活销毁工具。
默认 `behavioral_search=false`，seed0 锚点未改。

| 关 | 结果 | 证据 |
|---|---|---|
| Gate A | **PASS**：seed0=131569.0，两跑动作 720/720，引擎哈希匹配。仓库无 macOS 动作 dump，跨平台 oracle=奖励锚点+引擎哈希；Windows 自洽 100%。 | `gate_a_fidelity.json` |
| Gate B | **FAIL**：0 个行为组合过两阶段。open_care/early_wheat 为 null 别名（根因已写）；large_herd `per_seed_ge_0.98=False`，train min **105121** / held-out min **87354**，mean 回退。H2H ci_low=null（屏失败/别名不进 pool）。n_strictly_better=0。 | `behavioral_search.json` |
| Gate C | **N/A**：无默认翻 ON。不打包、不提交。 | 层仍 false |

红线自检：只搜 3 行为轴；fork/spawn 守卫沿用；mean **和** min 都报了；held-out 已跑；null 有根因；引擎 1.32.6。

#### 16.19.10 P4 state-controlled re-mine：divergence 是真实行为差，非 confound（2026-08-13）

- **动机**：§16.19.7 的 3 个 turn-scheduler 旋钮经 Cursor P1（Gate B）验证 2 个 no-op、1 个有害；
  初判根因可能是 self-trace divergence 的 **confound**（粗粒度 state 不受控：我们 day_bucket0
  根本没动物 → CARE 物理不可能 → 误判为行为差）。P4 用 **state control** 收口：取 winner replay
  在分歧粗粒度 state 的**精确 obs**，喂给我们的 agent，看它是否产生冠军共识 intent。
- **方法**：`tools/p4_state_controlled_remine.py`，流式读 61 个 top-live winner episode（避免一次
  载入 10G OOM），对每个匹配 obs 调 `main.agent(obs, {})`（per-probe `reset_sessions` 隔离），
  用 `primary_intent` 取主意图，与 `top_consensus` 比。collapse=匹配、persist=仍分歧。
- **结果（826 个匹配 obs，6 个分歧态全覆盖）**：**6/6 PERSIST，collapse≈0%**。
  - d0/h1 CARE：collapse 3/150（median animals=5，动物在场却仍 PASS/买）→ PERSIST
  - d3/h1 BUY_PRODUCT WHEAT：collapse 0/150（animals=5）→ PERSIST
  - d0/h0 PLANT WHEAT：collapse 9/150（animals=3）→ PERSIST
  - d15/h3 HARVEST：collapse 0/42（animals=14）→ PERSIST（我方 SELL FERTILIZER）
  - d9/h3 BUY_SEED WHEAT：collapse 0/26（animals=14）→ PERSIST（我方 PLANT STRAWBERRY）
  - d6/h2 WATER：collapse 1/25（animals=10）→ PERSIST（我方 PLANT MELON）
  - 证据：`replay_catalog/references/p4_state_controlled_remine.json`
- **结论（纠正初判）**：divergence **是真实行为差，不是 confound**。初判"无动物→confound"被证伪——
  winner obs 里动物确在场（median 3–14），我们的 agent 仍不 CARE/不 WATER/不 HARVEST，而是继续
  **买/扩/卖肥**。
- **精炼根因（关键重定向）**：3 个轴的**目标是对的**，但 P0 旋钮坐在**错误的层**——
  `scheduler_turn.py` 只重排"已生成任务的 rank"，而 gap 来自 **`planner_day.py` 的 day 级资源分配**：
  我们的 planner 把早期回合过度分配给"买动物/扩种/雇人/卖肥"，**欠分配"养护"（CARE/FEED/WATER/
  HARVEST/小麦补种）**。winner 在同样 state 把养护排在前。所以 open_care 旋钮是 no-op（开局根本
  没生成 CARE 任务，因为 planner 在 buy-mode）；herd_rebalance 有害（粗暴禁草莓，而非转向养护）。
- **策略含义**：graph-mining 信号**有价值、未死**。下一步（P5）应在 **planner 层**重实现 3 个校正：
  ① 早期把部分 hand/回合从"买/扩"拨向"养护现有动物"；② 调 day 级小麦采购量/结构；③ 大群时把中段
  劳力从"扩现金作物+卖肥"转向"HARVEST/WATER/BUY_SEED WHEAT"（winner 真实行为），而非禁草莓。
  P5 自身仍须过 §16.19 两阶段门禁（vs-PASS 屏 + 留存 STRICTLY_BETTER）才晋级；不能假设"多养护必更好"。
- **护栏**：本轮**不晋级、不提交**。P0 旋钮 3 个仍默认 false（零回归）；P5 改动须经 Gate B 验证。

#### 16.19.11 P5 planner 层重实现（2026-08-13 committed 4584236）

- **交付**：新增 `planner_behavior` 策略层（`src/agent/strategy.py` + `params/strategy.json`），含 3 个 **planner-authored、scheduler 消费** 的旋钮，全部默认 `false`（零回归），commit `4584236`：
  - `route_animal_care` / `route_animal_care_day`：开局把闲置 hand/回合从"买/扩"拨向 **CARE 现有动物**（最高优先级）。
  - `early_wheat_priority` / `early_wheat_day`：早期把 WHEAT 提到 `plant_priority`/`seed_priority` 首位，并允许饥饿 in-place 动物经 `BUY_PRODUCT WHEAT` 补 shed。
  - `large_herd_redirect` / `large_herd_threshold` / `large_herd_crop_factor`：herd≥阈值时，按 `crop_factor` 缩放 STRAWBERRY/MELON 扩种 cap、并从 `sell_products` 移除 FERTILIZER，使中段劳力转向 HARVEST/WATER/小麦补种（winner 真实行为），**而非粗暴禁草莓**。
  - 改动落在 `planner_day.decide()` 末尾的 **guard 块**（`if _strategy.is_enabled(L_PLANNER_BEHAVIOR):`），写入 `plan["route_animal_care"]`/`plan["early_wheat_topup"]`/`plan["plant_caps"]`/`plan["sell_products"]`；`scheduler_turn.py` 在 `care_rank` 与 `_animal_in_place` 读取 `plan.get(...)`，**默认层 OFF 路径与重构前逐字节一致**。
- **关键耦合（P5 根因修正 §16.19.7 误判）**：`scheduler_turn.py` 分支序为 **fed→care**——未喂养动物只可能生成 FEED 任务，而 FEED 仅在 unit/shed 有 WHEAT 时触发；无小麦采购则动物永远不喂、永不生成 CARE 任务。这正是 P0 `open_care` 在 seed0 Δ=0 的真因（§16.19.7 称"分歧态分布在多 seed，非 seed0 独有"——**部分错误**：偏好本身跨 seed 存在，但 P0 坐错层使 CARE 物理不可生成）。P5 让 `route_animal_care` **同时强制 `early_wheat_topup=True`**，打通 wheat→feed→care 管线，故 `route_animal_care` 单开即在 seed0 显著改变行为（见下）。
- **零回归证据**：`tests/t6_stress/test_planner_behavior.py`（6 项全绿）。层 OFF → seed0-vs-PASS = `HEALTHY_SEED0_REWARD = 131569.0`（与 `test_degrade.py` 锚点一致）；层 ON 但三开关全 false → 仍 `131569.0`（guard 死代码，生产逐字节一致）。
- **可搜索性证据（seed0 单轴）**：
  - `route_animal_care=True`（day≤3）→ **133302.0（Δ+1733，正向信号）** ← P5 关键轴，证明 wheat→feed→care 管线确实触发。
  - `early_wheat_priority=True` 单开 → 131569.0（Δ=0，no-op：它只重排优先级，需 `route_animal_care` 携 `early_wheat_topup` 才生效——二者是管线而非独立轴）。
  - `large_herd_redirect=True`（threshold=12）→ **125630.0（Δ−5939，seed0 有害）**：seed0 中段 herd 或未达到/或缩放伤害现金作物经济；阈值与 crop_factor 须跨 seed 搜。
  - 三轴全开 → 125223.0（Δ−6346，被 Axis-3 主导）。**验收口径：单轴/组合信号方向未知，须 Gate B 两阶段过滤，不得假设"多养护必更好"。**
- **下一步（Cursor P6）**：在 `planner_behavior` 层搜 3 轴 on/off + 阈值组合，沿用 §16.19 两阶段门禁（vs-PASS 屏 `min≥0.98×基线` + 留存 `STRICTLY_BETTER` Wilson `ci_low>0.5`，mean/min 均不退化）。搜索空间见 §16.19.12。严禁重建已销毁的参数扫描工具。
- **护栏**：本轮**不晋级、不提交**。P5 三旋钮仍默认 false（零回归）；任何旋钮默认翻 ON 须经 Gate B 通过。

#### 16.19.12 P6 Cursor 交接：planner_behavior Gate-B 两阶段搜索空间

- **目标**：在 `planner_behavior` 层（commit `4584236`）搜 3 轴 on/off + 阈值，找通过 §16.19 双门禁的组合。只读 `strategy.temporary_overrides(layers={"planner_behavior": True}, params_by_layer={"planner_behavior": {...}})` 做离线注入，绝不改 `params/strategy.json` 默认。
- **搜索空间（4 自由变量）**：
  - `route_animal_care_day` ∈ {1, 2, 3}（`route_animal_care=True` 固定）
  - `early_wheat_day` ∈ {2, 3, 4}（`early_wheat_priority=True` 固定；仅当 `route_animal_care` 也 ON 时经其耦合的 `early_wheat_topup` 才真正生效，见 §16.19.11）
  - `large_herd_threshold` ∈ {10, 12, 14}（`large_herd_redirect=True` 固定）
  - `large_herd_crop_factor` ∈ {0.3, 0.5, 0.7}
  - 组合基数 ≈ 3×3×3×3 = 81（含 `route_animal_care` 可独立开关，实际约 2×81）。建议先铺 `route_animal_care` 必 ON 的 81 格，再补 `route_animal_care` OFF 仅 Axis2/3 的 27 格对照。
- **两阶段过滤（沿用 Cursor P1 口径，Gate A 已 PASS）**：
  - **Stage 1（vs-PASS 屏）**：train seed 0–11；每格 `min≥0.98×基线`（基线=默认层 OFF 的 per-seed reward）。未过屏直接淘汰。
  - **Stage 2（held-out STRICTLY_BETTER）**：seed 12–23；候选须 `mean`/`min` **均不退化** 且 Wilson `ci_low>0.5`（即"严格更好"置信下界过半）。
  - **Gate C（仅当 Stage 2 有幸存者）**：winrate_gate `STRICTLY_BETTER` + 公开 LB 不退化；但公开 LB 只能在提交后测，未提交前 Gate C 不得标 PASS。
- **度量与红线**：每格报 `mean` **和** `min`（不得只报 mean）；held-out 必跑；引擎锁定 `kaggle-environments==1.32.6`（`fb9215c5…ba2bcf`）；跨平台代码（Windows/macOS 同跑）；**严禁复活已销毁的 `param_search.py`/`herd_sweep.py`**；不新建临时 .md。
- **产出**：`replay_catalog/references/planner_behavior_search.json`（每格 per-seed reward、stage1/2 判定、幸存组合）。结论见 **§16.19.13**。过 Gate B 的幸存组合方可提"默认翻 ON"（仍须人工 + Gate C）。

#### 16.19.13 P6 planner_behavior Gate-B 搜索（2026-08-13 Windows）

- **方法**：`tools/planner_behavior_search.py`（planner 层，**不是** P0 `behavioral_search` / 已销毁 param_search）。
  81 格三轴全开 + 27 格 `route_animal_care=False` 对照；train 0–11 / held-out 12–23 vs PASS；
  10 workers，2592+24 局，2.73 g/s。注入仅 `temporary_overrides(layers={"planner_behavior": True})`，
  **未改** `params/strategy.json`。Gate A 复测 PASS（seed0=131569.0，720/720，引擎 1.32.6 / `fb9215c5…ba2bcf`）。
- **门禁**：Stage1 = train 每 seed `reward/baseline ≥ 0.98`。Stage2 = held-out mean/min 不退化 **且**
  Wilson95% `ci_low` of P(combo>baseline) over seeds 12–23 `> 0.5`。mean **和** min 都报。
- **结果**：**survivors = 0 / 108**。Stage1 **0/108**，故 Stage2 全灭。108 格塌成 18 条互异余额向量
  （`early_wheat_day` 在本网格内多为 null 别名；行为由 `large_herd_threshold × crop_factor` 主导）。

| 代表格（wheat_day 合并） | stage1 | stage2 | wilson_ci_low | held dmean | held dmin | train min ratio | 破 0.98 的 train seed |
|---|---|---|---:|---:|---:|---:|---|
| care ON, h=12, f=0.5 | FAIL | FAIL | 0.254 | **+1146** | **+17160** | 0.8477 | {0,1,2,3,4,9} |
| care ON, h=10, f=0.5 | FAIL | FAIL | 0.254 | +782 | +12794 | 0.8477 | {0,1,2,3,4,9} |
| care ON, h=12, f=0.7 | FAIL | FAIL | 0.320 | −243 | +1889 | 0.8164 | {1,2,9} |
| care ON, h=14, f=0.5 | FAIL | FAIL | 0.047 | −4892 | −4589 | 0.8461 | {0,1,2,3,4,6,7,8,9} |
| care ON, h=12, f=0.3 | FAIL | FAIL | 0.015 | −13297 | −24278 | 0.7420 | 多数 |
| control care OFF, 同 h/f | FAIL | FAIL | 同左簇 | 同左簇 | 同左簇 | 同左簇 | 对照未把 Stage1 救活 |

- **G1**：旋钮动了（每条互异向量 24/24 seed 余额 ≠ 基线）。seed0 在 h=12/f=0.5 上 131569→125630（与 P5 单轴测量一致）。
- **判定 / 下一轴建议**：强制 `large_herd_redirect=True` 的 81+27 格 **过不了 train 0.98**（脆弱 seed 与 yarn=12 的 {1,2,9} 重叠）。
  held-out 上 h=12/f=0.5 虽 mean/min 上升，但 6/12 胜、`ci_low=0.254≤0.5`，且 Stage1 已死。
  **推荐下一轴**：去掉强制 Axis-3，只搜 `route_animal_care_day × early_wheat_day`（P5 显示 Axis-1 单开 seed0 **+1733**），
  必要时再把 herd 做成条件规则而非无条件 cap 缩放。默认层保持 OFF。不晋级、不提交。
- 证据：`replay_catalog/references/planner_behavior_search.json`。

#### 16.19.14 P7 收窄搜索：仅 route_animal_care_day × early_wheat_day（2026-08-13 Windows）

- **基线**：远端 HEAD `039ef0c`（P7 条件 herd 重构；已含 P6 `c4bdb01`）。用户写的 `237c02b` 在本仓不存在，内容即 `039ef0c`。
  `large_herd_redirect` **保持 False，本轮不搜**。Gate A 复测 PASS（seed0=131569.0）。
- **方法**：`tools/planner_behavior_search.py --grid p7`。9 格
  `care_day∈{1,2,3} × wheat_day∈{2,3,4}`，两轴 True，herd OFF。train 0–11 / held-out 12–23 vs PASS，
  10 workers，216+24 局，2.75 g/s。未改 `strategy.json`。
- **塌缩**：9 格 → **2 条**余额向量。`early_wheat_day` 确认 null。`care_day∈{1,2}` 与生产 **逐字节相同**（chg=0）。
  唯一非空轴是 `route_animal_care_day=3`（wheat 仍 null）。
- **结果**：**survivors = 0 / 9**。

| collapsed_to | stage1 | stage2 | wilson_ci_low | held dmean | held dmin | train min ratio |
|---|---|---|---:|---:|---:|---:|
| care_day∈{1,2} = 生产别名 | PASS（null） | FAIL | 0.000 | 0 | 0 | 1.0000 |
| care_day=3（wheat null） | FAIL {1,4,5} | FAIL | 0.138 | **+690** | **−5261** | 0.6560 |

- **G1**：day≤2 旋钮未动。day=3 动了 23/24 seed；seed0 131569→**133302**（Δ+1733，与 P5 单开一致）。
  脆弱 seed：1 164051→138814、4 138200→126974、5 117859→**77312**。
- **判定**：无幸存者。day=3 是唯一绑定档，但 train 0.98 与 held min 都失败（4/12 胜）。
  **建议下一轴**：把 `route_animal_care` 当 ON/OFF 二元（day 钉 3）仍过不了 Gate B，故优先扫 **已条件化的 `large_herd_redirect`**，
  或给 day=3 CARE 加脆弱-seed 护栏。默认层保持 OFF。不晋级、不提交。
- 证据：`replay_catalog/references/planner_behavior_p7_search.json`。

#### 16.19.15 P8 条件策略设计 + Cursor 交接（2026-08-13 定稿，Mac 侧实现 + 搜索 spec）

- **本阶段定位（蒸馏总纲回扣）**：P4–P7 全部是"离线大规模搜索"的静态网格，5 轮都在同一失败模式上打转——脆弱 seed
  {0,1,2,3,4,9} 破 `per_seed≥0.98×基线`，导致 `survivors=0`。§16.19.7:943 与 §16.19.4.3:889 早在 5 轮前就裁定：
  "无顶 survivor；下一步若蒸馏，应做**条件策略**（yarn 店 × 脆弱 seed 形态），而不是再扫静态网格"。P8 就是把这条
  被反复忽略的指示落地——把行为轴从"固定日窗 ON/OFF"改成"**可观测状态谓词**触发的紧凑条件策略"，这正是蒸馏产物
  （线上只做 1s 轻量 IF 推理，不查表不深搜）。
- **根因（P6/P7 证据链）**：失败的是**固定日窗**，不是 care 动作本身。P6 最佳档 `care ON, h12, f0.5`：held-out
  mean **+1146 / min +17160**（真实上界），但 train 脆弱 seed 跌到 0.8477× 基线。P7 收窄到 `care_day×wheat_day`
  9 格：day≤2 与基线逐字节相同（null 别名），唯一非空档 `care_day=3` 在 seed {1,4,5} 暴跌
  （5: 117859→**77312**）。结论：**固定日窗把 care 强加给所有 seed（含本不该care的脆弱态）** → 破 0.98 地板。
- **设计（已在本 commit 实现于 `planner_day.py` + `strategy.py`）**：Axis-1 `route_animal_care` 新增
  `route_animal_care_mode` 门控，默认 `"day"`（= 旧日窗，**零回归**）。条件变体：
  - `"uncared"`：仅在 `day ≤ route_animal_care_day`（安全上限）**且** `uncared_animals(state) > 0`（真实待养护积压）时触发
    care 路由 + 耦合的 `early_wheat_topup`。
  - `"uncared_herd"`：再叠加 `herd ≥ route_animal_care_herd_min`（默认 8）。
  - 这与 P7 已上线的 Axis-3 条件规则（`large_herd_redirect` 按 `uncared` 比例缩放）同构，是 BLUEPRINT 要的"脆弱 seed 护栏"。
  - 语义：脆弱 seed 在无积压时该门为 no-op → 与生产逐字节一致 → 不再伤它；有真实积压时触发 → 吃到 held-out +1146/+17160 上界。
- **零回归证据（待 Windows 跑）**：`tests/t6_stress/test_planner_behavior.py` 新增
  `test_route_animal_care_uncared_mode_is_searchable`（seed1 有积压→触发≠锚点）与
  `test_route_animal_care_uncared_herd_mode_noop_above_herd_min`（herd_min=999→永不开火==锚点）。
  既有 `test_default_seed0_unchanged` / `test_layer_on_but_knobs_off_still_unchanged` 在 `mode` 默认 `"day"` 下仍成立。
- **P8 搜索空间（有界，22 格，已内嵌 `tools/planner_behavior_search.py::build_grid_p8`）**：只读
  `temporary_overrides(layers={"planner_behavior":True}, params_by_layer={...})`，**绝不改 `params/strategy.json` 默认**。
  关键隔离：`early_wheat_priority` 在全部组合里**固定为 False（=生产默认）**，使唯一被扫的变量就是 care 门控本身
  （care 触发时仍会强制耦合的 `early_wheat_topup`， wheat 供应不受影响）。
  - `route_animal_care=True` 固定；`route_animal_care_mode ∈ {uncared, uncared_herd}`（不搜旧 `"day"` 作为主变量，
    但它作为 1 个参照格保留，见下）。
  - `route_animal_care_day ∈ {3, 9}`（安全上限；条件谓词做真门控，宽上限测脆弱 seed 是否仅因日窗太窄而破）。
  - `route_animal_care_herd_min = 8`（仅 `uncared_herd` 用；先定值，不过搜）。
  - `large_herd_redirect ∈ {False, True}`（代码内 Axis-3 **已条件化**：仅当 `uncared>0` 才按比例缩放，
    故 `True` 即"条件策略"，无需字符串标记）；`True` 时 `large_herd_threshold ∈ {10, 12}`、
    `large_herd_crop_factor ∈ {0.3, 0.5}`（14/0.7 在 P6 明显最差，先排除）。
  - 参照格（1）：`mode="day", day=3, herd=False` —— 复刻 P7 绑定档，与条件门控做同口径对比。
  - 对照基线（1）：两轴全 OFF（生产别名）。预算：22 格 × 24 seed × 2 阶段 ≈ 1056 局 ≈ 8 min @ 10w。
- **两阶段门禁（沿用，Gate A 已 PASS）**：Stage1 = train 0–11 每 seed `reward/baseline ≥ 0.98`（任一破即淘汰）；
  Stage2 = held-out 12–23 `mean`/`min` **均不退化** 且 Wilson `ci_low > 0.5`。每格报 `mean` **和** `min`。
- **退出准则（关键，避免再空转）**：
  - 若 **≥1 幸存者** → 即条件策略通过 Gate B。它就是蒸馏产物：一组紧凑 IF 规则
    （`uncared>0 → 路由 care`；`herd≥T 且 uncared>0 → 按 F 缩放作物 cap`）。下一步 **P9 = 蒸馏**：把该规则写进
    `planner_behavior` 默认参数（少量标量，1s 推理），过 Gate C（winrate + 公开 LB 不退化）后翻 ON。
  - 若 **0 幸存者**（条件谓词仍救不回脆弱 seed）→ **不晋级、不改 `strategy.json`、不提交**。结论写本节：当前 3 个行为轴
    在"固定/条件"两种形态下均无稳健幸存者，蒸馏应转向**别的杠杆**（如 `staged_cap2` 的 cohort/land 时机，或收官清算已证死路
    故排除），而非继续加厚行为层。红线：不得为"过 Gate B"而放宽 0.98 地板或 `ci_low>0.5`。
- **Cursor 交接（自包含 handoff 见本会话 Mac 回复）**：Windows 端 `git pull`（远端 `codex/strategy-cluster-research`
  已含本 P8 条件门控代码 **+ 内嵌 `build_grid_p8`**）→ 跑 `pytest -q tests/t6_stress/test_planner_behavior.py` 全绿 →
  跑 `tools/planner_behavior_search.py --grid p8`（22 格网格已内嵌，无需手填）→ 写
  `replay_catalog/references/planner_behavior_p8_search.json` → 结论直写 **§16.19.16** →
  `git add` JSON+BLUEPRINT → `git commit` → `git push origin` → 回报 commit hash。严禁复活 `param_search.py`/`herd_sweep.py`；
  不新建临时 .md；引擎锁 `kaggle-environments==1.32.6`（`fb9215c5…ba2bcf`）。
- 证据：本 commit 的 `src/agent/planner_day.py` / `src/agent/strategy.py` / `tests/t6_stress/test_planner_behavior.py`；
  P6 `planner_behavior_search.json`、P7 `planner_behavior_p7_search.json`。

#### 16.19.16 P8 条件策略 Gate-B 搜索（2026-08-13 Windows）

- **前置**：HEAD `22dc9fc`（内嵌 `build_grid_p8`）。引擎 `kaggle-environments==1.32.6` /
  `fb9215c5…ba2bcf`。`pytest -q tests/t6_stress/test_planner_behavior.py` **10 passed**
  （含 `uncared` / `uncared_herd` 门控）。Gate A 复测 PASS（seed0=**131569.0**）。
  未改 `params/strategy.json`。
- **方法**：`tools/planner_behavior_search.py --grid p8 --workers 10`。22 格 =
  20 条件（`uncared`/`uncared_herd` × day{3,9} × herd{False,(10,.3),(10,.5),(12,.3),(12,.5)}）
  + 1 `mode=day` day=3 参照 + 1 全 OFF 对照。`early_wheat_priority` 全部固定 False。
  train 0–11 / held-out 12–23 vs PASS；528+24 局，2.78 g/s，216.25s。
  门禁未放宽：Stage1 每 train seed `reward/baseline ≥ 0.98`；Stage2 held mean/**min** 均不退化
  且 Wilson `ci_low > 0.5`。
- **塌缩**：22 格 → **20** 条互异余额向量。两对字节相同：
  - `uncared_herd` day=3 herd OFF **= 全 OFF 对照**（chg=0，生产别名：day≤3 内 herd 从未 ≥8）。
  - `uncared` day=3 herd OFF **= `mode=day` 参照**（chg=23；与 P7 `care_day=3` 同向量）。
- **结果**：**survivors = 0 / 22**。Stage1 仅 2/22 PASS，且都是 null 别名，Stage2 因
  `ci_low=0` 淘汰。其余 20 格 Stage1 全灭。

| combo | stage1 | stage2 | wilson_ci_low | held dmean | held dmin | train min ratio |
|---|---|---|---:|---:|---:|---:|
| `uncared_herd` d=3 herd OFF = 生产别名 | PASS（null） | FAIL | 0.000 | 0 | 0 | 1.0000 |
| 全 OFF 对照 | PASS（null） | FAIL | 0.000 | 0 | 0 | 1.0000 |
| `uncared` d=3 herd OFF = P7/day 参照 | FAIL {1,4,5} | FAIL | 0.138 | +690 | **−5261** | 0.6560 |
| `uncared_herd` d=9 herd OFF（held 上界） | FAIL {0,1,2,5,8,9} | FAIL | **0.468** | **+6939** | **+22170** | 0.8282 |
| `uncared_herd` d=9 h12/0.5 | FAIL | FAIL | 0.391 | +3542 | −3027 | 0.7324 |
| `uncared_herd` d=9 h12/0.3 | FAIL | FAIL | 0.320 | +2847 | +8510 | 0.7912 |
| `uncared` d=9 herd OFF | FAIL | FAIL | 0.138 | −5248 | +4004 | 0.7956 |

- **G1**：`uncared` 在 day=3 未把脆弱 seed 滤掉——它们在窗内已有积压，门仍开，seed5
  117859→**77312**（与 P7 固定日窗逐字节相同）。`uncared_herd` day=3 过滤成 no-op。
  放宽日上限到 9 才让 `uncared_herd` 开火，held mean/min 大涨（9/12 胜），但 train 0.98
  仍破，且 `ci_low=0.468≤0.5`。seed0 该格 131569→127364。
- **判定**：条件策略 **未过 Gate B**。固定日窗（P6/P7）与积压谓词（P8）两种形态下，
  当前 3 个行为轴均无稳健幸存者。**不晋级、不改 `strategy.json`、不提交**。
  **不得**为过 Gate 放宽 0.98 或 `ci_low>0.5`。
- **蒸馏转向**：P9 **不是**把这些 IF 规则写进默认参数。行为层加厚已穷尽；下一步应换杠杆
  （如 `staged_cap2` 的 cohort/land 时机）。收官清算已证死路，排除。
- 证据：`replay_catalog/references/planner_behavior_p8_search.json`。

#### 16.19.17 P9 联合战略 option 搜索（2026-08-14 定稿，Mac 侧实现 + 搜索 spec）

- **本阶段定位（蒸馏总纲回扣）**：P4–P8 全部卡在 `planner_behavior` **微观行为层**（care 路由 / wheat 优先级 / herd 重定向）的静态+条件搜索，5 轮 0 幸存。章程要的是**战略决策粒度**（作物配比 / 牲畜目标 / 扩地时机 / crew）。P9 第一次真正换层：搜 `staged_cap2`（扩地时机+crew 缩放+牲畜目标，本就 ON）**联合激活 ROUTE-ZONE-001** 的紧凑策略。
- **关键现实校正（读 `params/strategy.json` 发现）**：`staged_cap2` 在生产里**已是 `true`**（第 7 行），in-code `PARAM_DEFAULTS`（`strategy.py:56` 写 `False`）与文件末尾陈旧 `_note: "All layers default OFF"` 都**已过时**。"启用 staged_cap2" 对 P9 是 **no-op**；真正的新杠杆是 **route_zone 的激活**——生产 `routing_mode="hungarian"`（`strategy.json:2`），所以 route_zone 目前**完全 dormant**。§16.6 的结论（"扩地本身对 elite 池中性，须联合 route_zone + crew 缩放才转盈"）正对应：扩地(staged)已在生产，缺的正好是 route_zone 激活 + crew 缩放。
- **激活机制已核验（不是 no-op，区别于 `early_wheat_day`）**：
  - `temporary_overrides(routing="zone")` → `strategy.py:315` 改写 `routing_mode`；`scheduler_turn.py:785` `mode = routing_mode or plan.get("routing_mode") or strategy_routing_mode()`；`policy.py:188` 调 `build_turn_actions(state, plan)` **不传** `routing_mode`，且 planner 不在 `plan` 里设 `routing_mode` → `mode` 必然落到 `strategy_routing_mode()`（读 override）。故 `routing="zone"` 一定生效。
  - route_zone 参数被真实消费：`scheduler_turn.py:789` 读 `route_zone_params()`，`routing.py:70/74` 把 `zone_penalty`/`shed_penalty` 计入路由成本。开启即对任务分配生效。
  - **风险**：§16.6 因 move_share 回归风险把 route_zone 默认 OFF；`routing="zone"` 是架构级改动，可能大幅改变行为甚至崩溃。这正是 Gate B + 本回合复核要抓的。
- **设计（已实现 `tools/staged_cap2_search.py`，新 harness，沿用 P8 Gate-B 结构）**：基线 = 生产（`routing="hungarian"`、staged ON、rz dormant）。每个 combo 用 `temporary_overrides(routing="zone", layers={"staged_cap2":True,"route_zone":True}, params_by_layer={...})` 激活 route_zone 并调 **单一** 子杠杆，便于定位哪块把脆弱 seed 抬过 0.98。**有界 12 格**：
  - `p9_rz_on`（1）：纯激活 route_zone（默认 6/4）。
  - `p9_rz_pen`（4）：`zone_penalty∈{4,8} × shed_penalty∈{2,6}`。
  - `p9_crew`（3）：`expansion_hands∈{8,10,14}`（§16.6 第二必需件）。
  - `p9_land`（2）：`second_land_day∈{9,10}`。
  - `p9_cohort`（1）：`cohort_control=True`（作物 cohort 纪律参考）。
  - `p9_joint`（1）：§16.6 全件最佳猜测（`zp=4,sp=4,expansion_hands=12,second_land_day=10`）。
  - 对照 = 生产（不覆盖，combo=None）。
- **两阶段门禁（沿用，Gate A 已 PASS，seed0=131569.0）**：Stage1 = train 0–11 每 seed `reward/baseline ≥ 0.98`（任一破即淘汰）；Stage2 = held-out 12–23 `mean`/`min` **均不退化** 且 Wilson `ci_low > 0.5`。每格报 `mean` **和** `min`。
- **退出准则（防再空转）**：
  - 若 **≥1 幸存者** → 联合战略 option 通过 Gate B，即蒸馏产物：一组紧凑标量（route_zone 惩罚 + staged 时序/crew 参数）。下一步 **P10 = 蒸馏**：写进 `staged_cap2` 默认参数（少量标量，1s 推理），过 Gate C（winrate + 公开 LB 不退化）后翻 ON。
  - 若 **0 幸存者** → **不晋级、不改 `strategy.json`、不提交**。结论写本节：联合 option 仍救不回脆弱 seed（route_zone 或架构级改动本身有回归/崩溃）→ 蒸馏该战略轴也穷尽，转向**别的战略杠杆**（如作物配比 cohort 的更细粒度，或承认本批行为/战略微调均无法过 Gate B、需回到建模层找上界）。红线：不得为过 Gate 放宽 0.98 或 `ci_low>0.5`。
- **Cursor 交接（自包含 handoff 见本会话 Mac 回复）**：Windows 端 `git pull`（远端含本 P9 harness）→ 跑 `pytest -q`（确认无回归；P9 复用既有 planner 测试，不新增）→ 跑
  `tools/staged_cap2_search.py --workers 10`（12 格网格已内嵌）→ 写
  `replay_catalog/references/staged_cap2_p9_search.json` → 结论直写 **§16.19.18** →
  `git add` JSON+BLUEPRINT → `git commit` → `git push origin` → 回报 commit hash。严禁复活 `param_search.py`/`herd_sweep.py`；
  不新建临时 .md；引擎锁 `kaggle-environments==1.32.6`（`fb9215c5…ba2bcf`）；route_zone 若引发崩溃/超时须在结论中明示，不得静默。

#### 16.19.18 P9 联合战略 option Gate-B 搜索（2026-08-14 Windows）

- **前置**：HEAD `adbe1cd`（`tools/staged_cap2_search.py` + §16.19.17 spec）。引擎
  `kaggle-environments==1.32.6` / `fb9215c5…ba2bcf`。`pytest -q` **444 passed**（无新增测试）。
  Gate A 复测 PASS（seed0=**131569.0**）。未改 `params/strategy.json`（生产仍
  `staged_cap2=true`、`routing_mode=hungarian`）。
- **方法**：`tools/staged_cap2_search.py --workers 10`。12 格 = 纯激活(1) +
  `rz_pen{4,8}×{shed 2,6}`(4) + `crew{8,10,14}`(3) + `land{9,10}`(2) + cohort(1) + joint(1)；
  对照 = 生产（不覆盖）。train 0–11 / held-out 12–23 vs PASS；288+24 局，2.41 g/s，132.66s。
  门禁未放宽：Stage1 每 train seed `reward/baseline ≥ 0.98`；Stage2 held mean/**min** 均不退化
  且 Wilson `ci_low > 0.5`。
- **崩溃/超时（明示）**：288/288 局跑完，worker **无异常**、**无超时**、**无 0 分**
  （全网格 min reward=52226）。route_zone **没有静默崩溃**；它是架构级改动，24/24 seed 余额全变
  （chg=24），表现为**大幅回归**而非挂死。
- **塌缩**：12 格 → **11** 条互异向量。`expansion_hands∈{8,10}` 字节相同（均低于生产 12，
  该区间不绑定）。
- **结果**：**survivors = 0 / 12**。Stage1 **0/12**，故 Stage2 全灭。

| combo | stage1 | stage2 | wilson_ci_low | held dmean | held dmin | train min ratio |
|---|---|---|---:|---:|---:|---:|
| zp=8 sp=6（held 上界） | FAIL {0,1,2,5,9,11} | FAIL | **0.468** | **+2162** | **+5122** | 0.7856 |
| zp=8 sp=2 | FAIL {0,1,2,5,9,11} | FAIL | 0.468 | +1496 | +5122 | 0.7856 |
| land d=10 | FAIL {0,1,2,5,7} | FAIL | 0.254 | −175 | −4998 | 0.6672 |
| cohort_control | FAIL {0,1,2,5,7} | FAIL | 0.254 | −1306 | **−31026** | 0.7132 |
| 纯激活 zp=6/4 | FAIL {0,1,2,5,7} | FAIL | 0.254 | −1319 | −31025 | 0.7132 |
| crew 14 | FAIL {0,1,2,4,5} | FAIL | 0.254 | −3020 | −4471 | 0.7028 |
| zp=4 sp=6 | FAIL | FAIL | 0.254 | −3472 | −28755 | 0.6638 |
| land d=9 | FAIL | FAIL | 0.193 | −5539 | −42023 | 0.6789 |
| crew 8 = crew 10 | FAIL | FAIL | 0.138 | −5716 | −35101 | 0.6902 |
| joint（zp4/4 + hands12 + land10） | FAIL | FAIL | 0.089 | −4946 | −3668 | 0.7245 |
| zp=4 sp=2 | FAIL | FAIL | 0.047 | −3216 | −21120 | 0.6939 |

- **G1**：旋钮全动。默认 `zone`（6/4）把 seed0 131569→**93836**（0.713×）；held min 再砸
  **−31k**。`zp=8` 是唯一 held mean/min 双升档（9/12 胜），但 train 0.98 仍破（seed0→124137），
  且 `ci_low=0.468≤0.5`。§16.6 全件 joint 更差（3/12 胜）。
- **判定**：联合 option **未过 Gate B**。route_zone 激活 + staged 时序/crew 仍救不回脆弱 seed；
  架构级改动有回归、无崩溃。**不晋级、不改 `strategy.json`、不提交**。
  **不得**为过 Gate 放宽 0.98 或 `ci_low>0.5`。
- **蒸馏转向**：P10 **不是**把这些标量写进默认参数。`planner_behavior`（P4–P8）与本联合战略轴
  均已穷尽；下一步应换别的战略杠杆（如作物配比的更细粒度），或回到建模层找上界，而不是再扫
  route_zone / land-day / crew 网格。
- 证据：`replay_catalog/references/staged_cap2_p9_search.json`。

#### 16.19.19 P10 作物配比轴 + **胜率门禁重构**（2026-08-14 Mac 设计）

- **P9 复核（独立核验 `3ac0a9c`）**：仅改 BLUEPRINT(+43) + P9 JSON(+746)，`strategy.json` 未动 → 无晋级 ✓；门禁逻辑未被本次 commit 触碰 ✓；JSON 确认 12 组合 Stage1=0/Stage2=0/survivors=0，最佳 `zp=8/sp=6` 仍 `train_min_ratio=0.7856 / ci_low=0.468` 双门齐破 ✓。
- **六轮空转根因（元洞察，不是杠杆选错）**：P4–P9 用「绝对奖励 ≥ 0.98×基线」双门禁，但竞赛真实目标是**胜率**——
  `COMPETITION_OVERVIEW.md:13`「最终只看胜/负/平，不看两边币值差距」；唯一历史成功过的轴（作物配比 `25W/15M/12C/8T/12S`，
  EXPERIMENT_HISTORY §16.1）用的是**胜率门禁**（GATE-ISO-001，**24/24 胜 / Wilson 0.862**），**不是** 0.98 绝对奖励；
  `strategy.json` 的 `_note` 自承「真实晋级标准是配对胜率 vs 对手库，冻结池只有 6 局」；`SUBMISSIONS.md:50` 的 e6 案例证明
  「绝对奖励回归但胜率可能不降」（mean +6,393 却 8/8/8，Wilson 跨 0.5）。结论：用绝对奖励门禁在胜率竞赛里搜单轴，
  结构性地把「胜率不降、绝对奖励回归」的配置一律淘汰——这正是 6 轮 0 幸存者的元凶。
- **P10 决策（用户拍板）**：作物配比轴（更细粒度）+ **胜率门禁**。这不是「为过 Gate 放宽 0.98 阈值」——属于**门禁口径重构**：
  把 Gate B 从「绝对奖励 ≥ 0.98×基线」改为「配对胜率 vs 对手库 Wilson `ci_low > 0.5` 且 mean 不回归」。`ci_low > 0.5` 阈值本身与
  历史一致，仅移除绝对奖励 0.98 硬门槛（改为更宽松的 mean 不回归保护），符合竞赛真实评判。
- **杠杆（零代码改动）**：`staged_cap2` 层已有的 `wheat_full_cap` / `melon_early_cap` / `strawberry_pre|open|full_cap`
  已在 `planner_day.py` 被 `staged_params.get(...)` 读取，可直接经 `temporary_overrides` 覆盖；CARROT/TOMATO 为硬编码，v1 锁生产值，
  待 v1 出幸存者再升 v2。作物配比 = 宪章「战略决策粒度」四大轴之一（作物配比/牲畜目标/扩地时机/crew），P 系列首次真正触及。
- **门禁（胜率口径）**：
  - candidate = 生产策略（`main.agent`）+ crop caps 经 `temporary_overrides` 覆盖（主进程，`_CACHE` 生效）；
  - opponent = 未修改生产策略（`main.py` 独立解释器加载，override 绝不泄露到对手座）；
  - 配对胜率 over seeds **0..23**（双座 → 12 独立 cluster）；
  - `VERDICT = STRICTLY_BETTER`（= 幸存者）iff `ci_low > 0.5` **AND** mean 不回归 vs 无覆盖 control。
  - **为何不用 frozen pool**：`frozen_replay_pool.json.gz` 仅 **6 episodes** → 6 个独立 cluster，Wilson 区间过宽，`ci_low>0.5` 几乎不可达；
    故用 `--mode file` 式对局（vs champion，24 games）取统计功效。
- **网格（28 格）**：`wheat_full_cap∈{30,40,50} × melon_early_cap∈{15,20,26} × strawberry_cap∈{24,34,44}`（生产 40/20/34）
  + 全默认对照；strawberry 三阶段 cap 钉同值以保持轴一致。
- **harness**：`tools/crop_mix_search.py`（自包含：复制 `wilson_ci/classify_verdict/seed_cluster_summary/IsolatedFileAgent`，
  引擎 import 全部 lazy，故 Mac 可 `py_compile` 审计；`build_grid_p10()` 纯函数已验证 28 格、spec 结构合法）。
- **退出准则**：
  - **≥1 STRICTLY_BETTER** → 该 crop-cap 组合即蒸馏产物（紧凑配比标量）→ 进 **P11** 蒸馏成 `strategy.json` 默认参数。
  - **0 幸存者** → 作物配比轴在胜率口径下也穷尽：**不晋级、不改 `strategy.json`、不提交**；结论写本节，蒸馏转向建模层找上界
    （`meta_controller` 中长期规划 / `opponent_tracker` 校准），不再扫 crop caps 单轴。
- **Cursor 交接（自包含，可直接转发）**：
  ```
  P10 作物配比轴 Gate-B 搜索（胜率门禁重构版）

  目标：把行为/战略层单轴搜索从"绝对奖励 0.98 门禁"切换到"配对胜率 vs 对手库"门禁，
  在作物配比轴找能显著赢生产的紧凑配置。代码+网格已在本分支（HEAD 见本会话）。先 git pull。

  1) 前置校验
  - 引擎 kaggle-environments==1.32.6（fb9215c5…ba2bcf）。
  - 复用既有测试，pytest 应全绿；确认无回归。

  2) 运行（网格已内嵌，勿手填）
    .venv/Scripts/python.exe tools/crop_mix_search.py --workers 10
    - 自动写 replay_catalog/references/crop_mix_p10_search.json
    - 28 格 = 27 组合(wheat×melon×strawberry caps) + 1 默认对照
    - 对手=生产 main.py（独立解释器）；candidate=main.agent+override（主进程）
    - seeds 0..23 双座，配对胜率 Wilson ci_low>0.5 且 mean 不回归 = STRICTLY_BETTER

  3) 产出与结论
  - 结果 JSON 如上；结论直写 docs/EXPERIMENT_HISTORY.md §16.19.20，不新建临时 .md。

  4) 判定 / 退出准则
  - ≥1 STRICTLY_BETTER → 幸存组合即蒸馏产物，回报组合 + P11 蒸馏方案。
  - 0 幸存者 → 不晋级、不改 strategy.json、不提交。结论写 §16.19.20：作物配比轴在胜率口径下也穷尽，蒸馏转向建模层。
    严禁为出幸存者放宽 ci_low>0.5 或伪造胜率。

  5) 红线 + 同步
  - 严禁复活 param_search.py / herd_sweep.py；引擎锁 1.32.6；对手库不得用弱随机对手冒充强池。
  - 完成后：git add JSON + BLUEPRINT → git commit → git push origin → 回报 commit hash。
  ```
- 证据：`replay_catalog/references/crop_mix_p10_search.json`（Cursor `a8f18f1`）。

#### 16.19.20 P10 作物配比轴 · 胜率口径 Gate-B 搜索（2026-08-14 Windows）

- **前置**：HEAD `005a81e`。引擎 `kaggle-environments==1.32.6` / `fb9215c5…ba2bcf`。
  `pytest -q` **444 passed**。对手 = 仓库根 `main.py`（独立解释器，非弱随机）。未改
  `params/strategy.json`。
- **harness 修正（否则网格会空转）**：原稿 `temporary_overrides` 只包住 `make()`，
  `_CACHE` 在 `env.run()` 前还原，27 格会变成生产镜像。已把 override 扩到整局。
  `multiprocessing.Pool` 的 daemon worker 不能再 spawn `IsolatedFileAgent`，改为
  非 daemon 进程池，`--workers 10` 才真正并行。
- **方法**：`tools/crop_mix_search.py --workers 10`。28 格 = `wheat∈{30,40,50} ×
  melon∈{15,20,26} × strawberry∈{24,34,44}` + 无 override 对照。seeds 0..23 双座
  （24 cluster）。门禁硬编码 `classify_verdict`：Wilson `ci_low > 0.5` 且 mean/min
  相对对照不退化 → `STRICTLY_BETTER`。未动 `ci_low>0.5`。1344 局，1060.64s。
- **崩溃/0 分（明示）**：28/28 格 `crashes=0`、`n_zero_reward=0`。无超时、无挂死。
- **接线核验**：对照 0/24/0 全平、score=0.500、mean=81635.9 / min=23272。
  生产别名 `w40_m20_s34` 与对照逐字节相同（0/24/0）→ override 生效且 40/20/34 即生产 cap。
- **结果**：**survivors = 3 / 28**，全部钉在生产草莓 cap=34。

| combo | verdict | W/D/L | paired | wilson_ci_low | mean (Δ) | min (Δ) |
|---|---|---|---:|---:|---|---|
| **w50_m15_s34** | **STRICTLY_BETTER** | 17/0/7 | 0.708 | **0.508** | **84894 (+3258)** | **32814 (+9542)** |
| **w50_m26_s34** | **STRICTLY_BETTER** | 17/0/7 | 0.708 | 0.508 | 82942 (+1307) | 24347 (+1075) |
| **w30_m26_s34** | **STRICTLY_BETTER** | 17/0/7 | 0.708 | 0.508 | 81874 (+238) | 23840 (+568) |
| 对照 / w40_m20_s34 | INCONCLUSIVE（镜像） | 0/24/0 | 0.500 | 0.314 | 81636 | 23272 |
| w30_m15_s44（最高 mean，未过门） | INCONCLUSIVE | 15/0/9 | 0.625 | 0.427 | 86144 | 30564 |
| w50_m20_s44 | WORSE (min) | 14/0/10 | 0.583 | 0.388 | 81780 | 14709 |

- **判定**：作物配比轴在胜率口径下 **通过 Gate B**。蒸馏产物 = 上述三组紧凑 cap 标量
  （`wheat_full_cap` / `melon_early_cap` / `strawberry_*=34`）。`ci_low=0.508` 刚过 0.5，
  **不得**把阈值调低；P11 翻默认前须再跑同一门禁确认。草莓拉到 44 往往抬 mean 但砸 min
  （或 `ci_low≤0.5`），不能当 survivor。
- **P11 蒸馏方案**：
  1. 首选 **w50_m15_s34**（三幸存里 mean/min 最大）写入 `strategy.json` 的
     `staged_cap2`：`wheat_full_cap=50`、`melon_early_cap=15`、草莓三阶段保持 34。
     另两档作备选，不并行翻默认。
  2. Gate C：`winrate_gate --mode file` vs 当前 champion `main.py`（同一 0..23 双座）
     须仍为 `STRICTLY_BETTER`；通过后再打包提交，看公开 LB 不退化。
  3. 本 commit **不改** `strategy.json`、**不提交**。CARROT/TOMATO 仍硬编码，待 Gate C
     过后再考虑 v2。
- 证据：`replay_catalog/references/crop_mix_p10_search.json`。

#### 16.19.21 P11 蒸馏设计（Mac 定稿，2026-08-14）

P10 Gate B 结果见 §16.19.20（3/28 幸存、首选 `w50_m15_s34`、`ci_low=0.508` 边际通过、对照 0/24/0 全平）。P11 = 把首选幸存者蒸馏进生产默认（首次真正落地"离线搜索 → 蒸馏成紧凑参数"）。

**已晋级的首批蒸馏（w50_m15_s34，仅改两值）**：生产 `strategy.json` 的 `staged_cap2` 已落地为 `wheat_full_cap: 50`、`melon_early_cap: 15`（草莓三阶段=34 不动）；这是静态 cap，1s 推理不受影响。其余两幸存者由下方一次性指令自主校验并定档。

**P11 一次性蒸馏指令（Cursor 自主跑完，无需来回确认）**
目标：把 P10 三幸存者逐一过 Gate C，按规则自动定档生产默认，commit+push，最后一次性回报。整段由 Cursor 一次性执行，不要分步等确认。

- 候选集（P10 三幸存者，草莓恒=34）：`w50_m15_s34`(W=50,M=15)、`w50_m26_s34`(W=50,M=26)、`w30_m26_s34`(W=30,M=26)。
- 对每候选：① 编辑 `src/agent/params/strategy.json` 的 `staged_cap2` 到该候选 wheat/melon（草莓=34 不动；其余逐字节不变）；② 运行
  `.venv\Scripts\\python.exe tools\gate_c_check.py --workers 10 --wheat <W> --melon <M> --straw 34 --seeds 0,1,...,47`（默认 24 亦行，建议 48 以获得更稳的 ci_low；磁盘 caps 与命令行不符会 ABORT）；③ 输出落到 `replay_catalog/references/gate_c_w<W>_m<M>_s34.json`。
- **定档规则（自动，不询问）**：在 verdict=`STRICTLY_BETTER` 的候选中选 `mean_reward` 最高者作为最终生产默认；若无一 `STRICTLY_BETTER` 则保持已进入的 `w50_m15_s34`（50/15）。对手恒为旧 champion（40/20/34），门禁口径完全一致；**严禁为过 Gate 放宽 `ci_low>0.5`**。
- **收尾**：把 `strategy.json` 设到定档结果；若与已推送的 50/15 不同则 `git add src/agent/params/strategy.json` → `git commit` → `git push https-tmp`（必须 commit+push）；若同为 50/15 则确保磁盘=50/15 与远端一致，无需新提交。
- **一次回报（仅此一次）**：三份 JSON 的 `verdict / ci_low / paired_score / mean_reward / min_reward / mean_opp / min_opp / wins-draws-losses`、最终选定配置、commit hash（若有）、及任何 ABORT/异常。CARROT/TOMATO 不碰。
- 备注：`w50_m15_s34` 在 P10 中 mean 最高（+3258）、min 最高（+9542），按规则大概率保持；另两档若亦 `STRICTLY_BETTER` 仅作数据记录。

- **关键校正（取代 §16.19.20 的 Gate C 写法）**：§16.19.20 所写 `winrate_gate --mode file` 在蒸馏写盘后**失效**——该 harness 在 `--mode file` 下候选与对手均从磁盘读同一 `strategy.json`，蒸馏后对手会读到蒸馏配置，无法构成"蒸馏默认 vs 旧 champion"对垒。`gate_c_check.py` 用 `temporary_overrides` 把对手锁回 champion cap，故 **Gate C 以 `gate_c_check.py` 为准**。
- **已晋级候选 `w50_m15_s34` 的 Gate C 证据（历史记录）**：`VERDICT=STRICTLY_BETTER`，24 cluster 17/0/7，Wilson `[0.508, 0.851]`，paired=0.708；mean_cand=84893.6 / min=32814 vs 旧 champion mean=83824.9 / min=32218；crashes=0。证据：`replay_catalog/references/gate_c_w50_m15_s34.json`。

#### 16.19.22 P11b：P8/P9 条件候选在**胜率门禁**下复测（2026-08-14 立意）

- **立意（宪章回扣）**：§16.19.4.3:889 / §16.19.7:943 反复裁定"蒸馏应做**条件策略**（紧凑 IF 规则），不是另一组无条件标量"。P8（条件 care 路由）/P9（联合战略 option）在**绝对奖励 0.98 门禁**下判 0 幸存，但其候选 held-out 增益很大（P8 `uncared_herd d=9 herd OFF`：held **+6939 / +22170**；P9 `zp=8 sp=6`：held **+2162 / +5122**）。§16.19.19:1317 已确认前 6 轮 0 幸存是**门禁-目标错配**（竞赛看胜率，不是币值）；P10 切胜率门禁即出幸存者。但胜率门禁**只用到过作物配比轴（无条件标量）**，P8/P9 条件候选**从没在正确门禁下被复测**。P11 落地的 2-cap 是合法但最小化的蒸馏，并非宪章要的"条件 IF 规则"产物。本步把 P8/P9 条件候选放到与 P10 相同的胜率门禁下复测。
- **harness**：`tools/conditional_winrate_search.py`（复用 P10 胜率基础设施：wilson_ci/classify_verdict/IsolatedFileAgent + 对手=隔离解释器的未修改 `main.py`）。候选 = 生产策略 + `temporary_overrides(**spec)`；`spec` 为 P8/P9 条件候选的完整 override kwargs（见 `build_grid()`）。网格 = 控制格（无 override）+ 9 个条件候选（4 个 P8 care 路由 + 5 个 P9 route_zone 联合）。候选/对手共享当前 `strategy.json`（已蒸馏 w50_m15_s34），故**仅条件 override 不同**，干净隔离条件行为。门禁同 P10：`ci_low>0.5` 且 mean 不回归 vs 控制格。
- **判定**：
  - `≥1 STRICTLY_BETTER` → 该紧凑条件 IF 规则**即为宪章蒸馏产物**（"uncared>0→路由 care" 等）→ 进 **P11c**：把该规则写进 `planner_behavior`/`route_zone` 默认参数（少量标量，1s 推理），过 Gate C（winrate + 不回归）后翻 ON；严禁放宽 `ci_low>0.5`。
  - `0 幸存者` → 条件候选在胜率门禁下也失败（脆弱 seed 回归把 win-rate 压到 <0.5）→ **不晋级、不改 `strategy.json`、不提交**；蒸馏该条件轴也穷尽，转向 §16.19.23 小模型/回归器轨道。
- **护栏**：@Cursor 运行；候选/对手座隔离保证 override 不泄露；seed 0..23 双座；非 `STRICTLY_BETTER` 不晋级；绝不放宽门禁。
- **Gate-B 复测结果（2026-08-14 Windows）**：`tools/conditional_winrate_search.py --workers 10`，11 格
  （对照 + 9 条件），seeds 0..23 双座，636s。对照 0/24/0 全平、mean=81805.9 / min=39461。
  **survivors = 0 / 11**。crashes=0。未改 `strategy.json`、未提交。`ci_low>0.5` 未放宽。

| combo | verdict | W/D/L | paired | ci_low | mean | min |
|---|---|---|---:|---:|---:|---:|
| 对照 | INCONCLUSIVE | 0/24/0 | 0.500 | 0.314 | 81806 | 39461 |
| p9_zp8_sp2（最高胜率） | WORSE (min) | 21/0/3 | 0.875 | **0.690** | 83524 | **21473** |
| p9_zp8_sp6 | WORSE (min) | 19/0/5 | 0.792 | 0.595 | 83020 | 21473 |
| p9_joint（最高 mean） | WORSE (min) | 14/0/10 | 0.583 | 0.388 | **84366** | 24189 |
| p9_land10 | WORSE (mean) | 16/0/8 | 0.667 | 0.467 | 78653 | 22357 |
| p9_zp4_sp6 | WORSE (min) | 9/0/15 | 0.375 | 0.212 | 81880 | 23438 |
| p8_uncared_herd_d9_herdoff | WORSE (mean) | 8/0/16 | 0.333 | 0.180 | 80691 | 22480 |
| 其余 P8 / p9_crew14 | WORSE | ≤7/24 | ≤0.292 | ≤0.149 | ≤80653 | — |

- **判定**：条件候选在胜率口径下仍无 `STRICTLY_BETTER`。P9 `zp=8` 两档 **ci_low>0.5 且 mean 上升**，但 min 相对对照腰斩（21473 vs 39461），按硬编码 `classify_verdict` 计 min 回归淘汰。P8 四档全部 mean 回归。条件轴在胜率门禁下也穷尽；不晋级。下一步按 §16.19.22 退出准则转向 §16.19.23。
- **in-process 交叉验证（`conditional_winrate_fast.py`，2026-08-14 Windows）**：同网格 11 格、同 0..23 双座，对手改为进程内 `temporary_overrides` 包住候选回合（非 IsolatedFileAgent）。524s，**survivors=0/11**，每格 W/D/L、mean、min 与 IsolatedFileAgent 结果**逐字节相同**。Windows 下将 `fork` 改为 `spawn`、`/tmp` 改为 `tempfile`。证据：`replay_catalog/references/conditional_p8p9_winrate_fast.json`。
- 证据：`replay_catalog/references/conditional_p8p9_winrate.json`。

#### 16.19.23 并行轨道：小模型/回归器蒸馏（MODELING §3 Synthesize）

- **宪章许可**：蒸馏产物 = "一组精炼参数 **或** 一个小模型/回归器"（§16.19.1:824）。P11（2-cap 标量）+ P11b（条件 IF 规则）是**参数路径**。本轨道是**模型路径**：在 1s/回合预算内，用一个极小回归器/策略头，把可观测状态（yarn 店态、脆弱 seed 形态、库存/现金/容量）映射到紧凑策略（作物配比 cap、care 路由谓词、扩地/crew 时机），替代"离线搜出的固定标量"。
- **设计要点（待细化）**：
  1. 输入特征 = `planner_day.py` 已维护的增量状态（uncared 积压、herd 规模、现金闸、土地占用）；不引网络/大模型（AGENTS.md:20 禁令）。
  2. 输出 = 现有 knob 的紧凑条件赋值（同 P11b 的 IF 谓词空间，但由回归器在线推断而非写死阈值）。
  3. 训练 = 离线用 P10 胜率 harness 生成 (state→winning-action) 配对，fit 极小模型；线上仅前向（<<1s）。
  4. 晋级仍须满足 §8.4 paired gate + 本地/复现双验证；不得为过 Gate 放宽 `ci_low>0.5` 或 0.98 地板。
- **状态**：设计阶段（Mac 立设计 + Cursor 跑）。本轨道与 P11b 并行；任一先出 `STRICTLY_BETTER` 即作为宪章蒸馏产物晋级。

#### 16.19.24 蒸馏收尾：条件规则轴穷尽，v1（2-cap）为唯一合法蒸馏产物（2026-08-14）

- **条件规则蒸馏判定 = 被否**。P8/P9 条件候选在胜率门禁下经两套独立 harness 交叉验证均为 **0/11 STRICTLY_BETTER**：`conditional_winrate_search.py`（IsolatedFileAgent，636s）与 `conditional_winrate_fast.py`（进程内 override，524s）逐格一致。对照 0/24/0、mean=81806 / min=39461。
  - P9 `zp=8` 两档胜率过门（ci_low 0.595 / 0.690，赢 19/21 局）但 **min 腰斩至 21473**（对照 39461），按硬编码 `classify_verdict` 计 min 回归淘汰——近失项，不可晋级。
  - P8 四档全部 mean 回归（如 `uncared_herd d9 herdoff`：8/0/16、mean 80691↓、min 22480）。其 P8 阶段看似巨大的 held-out 增益（+6939 / +22170）在绝对奖励脆弱 seed 上是假象，换胜率门禁后实际输多赢少。
  - 结论：条件轴在胜率口径下同样穷尽，**不晋级、不改 `strategy.json`、不提交**。宪章"把强策略蒸馏成条件 IF 规则"的这条路径对既有候选判死刑。
- **唯一合法蒸馏产物 = v1（2-cap `w50_m15_s34`）**。生产 `staged_cap2` 默认 `wheat_full_cap=50`、`melon_early_cap=15`（草莓 34 不动），经 Gate C `STRICTLY_BETTER`（17/0/7，ci_low=0.508，mean 84893.6 / min 32814 vs 旧 champion 83824.9 / 32218，crashes=0）晋级（commit `1565e44`）。这是"离线搜出强策略 → 蒸馏成紧凑静态参数 → 线上 1s 推理"的闭环交付，符合 charter §16.19.1:824。
- **小模型/回归器轨道（§16.19.23）**：条件 IF 规则轴已死，但宪章许可的"小模型"路径仍开放，作为 v1 之外的潜在增强；当前仍在设计阶段，未出 `STRICTLY_BETTER`，不影响 v1 上线。
- **交付物**：`sub.tar.gz`（含蒸馏默认，95 KiB，PACKAGE OK）已作为 `55498624` 上传；其线上分数仍在长窗口收敛中，见 `SUBMISSIONS.md` / `RESEARCH.md`。CARROT/TOMATO 仍硬编码，留待 v2。
- 证据：`replay_catalog/references/conditional_p8p9_winrate.json`、`conditional_p8p9_winrate_fast.json`、`gate_c_w50_m15_s34.json`。

### 16.20 D18：长窗口线上复盘，三象限胜出（2026-08-13 17:51 CST）

- 按“新提交后至少等待数小时”的纪律完成一次正式复核。CLI 最终快照：`55475353=909.9`、
  `55476302=874.3`、`55475042=874.0`、`55471421=873.6`、`55475147=832.3`；今日额度
  `numToday=5/5`，本轮不提交新版本。
- **纠正误杀**：`55475042` 后续增至 5 场 public，实际为 `4W/1L`，唯一败局为微弱劣势；此前依据
  分钟级 `752.4/666.9` 动态读数判定回归是错误的。它仍是小样本，故用相同归档逐字节重提的
  `55476302` 作为 TOP1-JOINT-001 长窗口证据，而不是反向把 4/5 外推为真实胜率。
- 完整 catalog 对照：TOP1-CAP2-001 `55475353` 有 36 场 public，`20W/16L`，自身/对手/平均 margin
  为 `80151/75684/+4467`；TOP1-JOINT-001 `55476302` 有 38 场 public，`19W/19L`，对应
  `76699/74433/+2265`。两批对手池并非严格配对，因此不能把差值当精确因果效应；但比分、胜率、
  自身余额和 margin 四项同向，且 publicScore 相差 35.6，足以支持三象限为当前线上 champion。
- 机制归因：两版 LAND_2 均固定 day8，LAND_3 绝大多数 day11、少数 day12；四象限版仅 23/38 局
  触发 LAND_4，且发生在 day15–24。它把 peak plants 从 `56.4` 推到 `63.2`、PLANT/WATER/HARVEST
  都增加，却令 mean balance 下降约 `3453`、mean margin 下降约 `2202`。证据支持“迟到第四象限的
  地价、维护和物流成本无法在剩余窗口回本”，而不是扩地没有执行。
- cap1 同 lineage 的实例噪声同样显著：`55471421` 37 场 public 为 `21W/16L`、score `873.6`，
  `55475147` 18 场为 `10W/8L`、score `832.3`。因此不得用单个重提实例的 BT 分数否定相同行为，
  也不得再用短窗口轮换提交。后续开发锚定三象限 `55475353`；四象限仅在能提前融资并通过真实
  对手严格门禁时重开，不再提交纯 LAND_4 变体。
- replay 证据：`replay_catalog/submissions/{55475042,55475147,55475353,55476302}.json`。本次样本已
  足够产生可行动结论，关闭定时 heartbeat；下一阶段转入 §16.19 的中段战略搜索与蒸馏，不再定时轮询。



<!-- END ORIGINAL eh-052 -->

<a id="eh-053"></a>
<!-- BEGIN ORIGINAL eh-053 -->
## 17. 从边界文档迁入的历史材料

> 本节在文档治理中机械迁入，保留原始措辞以供追溯；其中候选授权、动态分数、未决项和快照均不代表当前状态。当前结论只看 `RESEARCH.md` 与可执行证据。

### 17.1 原 SUBMISSIONS 候选报告与复盘

### 发布候选：hybrid 作物簇（2026-08-12）

- **单一策略改动**：保持 cap1、渐进动物 target、Hungarian 路由、SELL_CAP16、E6 off；一地作物上限由约 `41W/26M/12C/8T/3S` 调整为 `25W/15M/12C/8T/12S`，并提前 STRAWBERRY 的 seed/plant priority。
- **研究链**：顶尖策略簇提供“少 MELON、多 STRAWBERRY”的 top-down 信号；共享市场吸收、现金与多样化约束提供 bottom-up 边界。极端 `13W/5M/20S` 已被正确隔离门禁否决，本候选是保留 CARROT/TOMATO 与 WHEAT 现金引擎的中间点。
- **严格门禁**：对当前线上冠军 `55438265` 的锁定 commit `0443629`，GATE-ISO-001、seeds 0..11、双座位：**24/0/0**，Wilson95 `[0.862,1.000]`，mean `72,110.7`、min `44,858`、0 crash，`STRICTLY_BETTER`。证据：`src/agent/experiments/results/crop_mix_mid_vs_champion_isolated.json`。
- **健康 anchor**：对 PASS seed0 `79,605 → 101,457`，720 回合 DONE/DONE，712 个非空动作。该变化来自作物组合，不是 degrade ladder 漂移。
- **发布验收**：409 passed；BOUNDARY/PACKAGE/PERF 全绿；clean commit `afbde95` 的 BUILD_ID `0.1+afbde95.07ad3a03.6b188456.c1660af2`，包 71.4 KiB / 41 members，SHA-256 `625d7480190263048866dcbc565114b2a857b265dffaf2a4f80f7784761b6400`；cold step0 `0.0301s`，normal p99 `0.00722s`。
- **判定**：允许形成一次新提交；不捆绑 cap2、快速扩群、E6 或新物流。线上 ID/score 在实际上传完成后回填表格并建立新 tag。

### 本轮候选（2026-08-12，待手动打包上传）

- **配置**：`analysis/replay-gap-review` @ **b8edfba**；= Hungarian 当选基线（`8dae59f`：=线上 `55422258` 等价热路径 + `SELL_CAP_PER_TURN` 8→16 + `ROUTING_MODE="hungarian"`）叠加本轮 **e6 市场时机策略晋升**。具体改动：
  - `OpponentTracker.TRACKED` 由 `["WHEAT","FERTILIZER"]` 扩至 `["WHEAT","FERTILIZER","MELON","STRAWBERRY","TOMATO","CARROT"]`（`opponent_tracker.py:57`）；`_PRIOR_WIDTH` 同步增宽（`opponent_tracker.py:64`）。conservation 数学 product-agnostic，故仅扩表即足够。
  - `e6_consumer.sell_hold_products()` 由"只 withholding WHEAT"泛化为"按 `sell_hold_products` 配置逐项对手净卖出 withholding"，新增 `net_sell()` 助手（`e6_consumer.py:128` / `:155`）；跳过 FERTILIZER（我们不卖肥）。
  - `market_planner.build_market_orders()` 加软价守卫：仅当 `state.price_ratio(item) < HOLD_SOFT_FRAC(=0.85)` 才 withholding，报价仍健康时照卖捕获（`market_planner.py:14` / `:271`）。
  - `params/strategy.json` `e6_consumer` 由 `false`→`true`，新增 `sell_hold_products=["WHEAT","MELON","STRAWBERRY","TOMATO","CARROT"]`（`strategy.json:4` / `:15`）。
- **动机**：承接用户"deeper lever = 2-land monetization + market-timing strategy"。2-land 经探针诊断**结构受阻**——第二象限 SW 确实买到且中局种上，但距单一中央 shed 过远无法收割/交付→增产约 0；对真实对手 cap2 mean 56,405 反低于 cap1 64,165（`winrate_hungarian_cap2_vs_champion.json`），故 2-land 本身留作下一轮（需扩张田专用运输/销售物流，见下「已知缺口」）。本轮实攻**市场时机**杠杆：扩 tracker 覆盖价格敏感可售作物 + 在对手砸盘且该作物报价已软时 withholding，避免与对手共砸、待价回或终局清算再卖。
- **证据**（均在 `src/agent/experiments/results/`，24 局双边镜像）：
  - `winrate_e6_timing_vs_champion.json` — **历史交付配置**（Hungarian + cap1 + SELL_CAP16 + e6 timing）：8 胜 / 8 平 / 8 负，mean **64,436.6** vs 冠军 58,043，min 48,054，0 崩溃，Wilson95=[0.28,0.72] → `INCONCLUSIVE`；按当前严格门禁不能晋级；
  - `winrate_e6_timing_pool.json` — 冻结强池（同 6 场顶级 replay）：0/24 负，mean 71,183.5（vs 旧基线 56,278.8，**+14,905.7**）；0/24 仅说明对顶尖局仍落后，不代表整体 field 胜率下降；
  - （继承 Hungarian 基线证据，仍有效）`winrate_hungarian_cap1_vs_champion.json` / `winrate_hungarian_cap1_pool.json` / `routing_hungarian_promotion.json` 构成本候选生产基线；`winrate_hungarian_cap1_sellcap24_vs_champion.json`（SELL_CAP24 已排除）、`winrate_hungarian_cap2_vs_champion.json` / `winrate_hungarian_cap2_vs_champion.json`（cap2 双路由均垮，land 钉死 1）作对照保留。
- **门禁（全绿）**：`tests/` 全量 **399 passed**（277.76s，含 e6 单测 7 例 + `test_degrade` anchor 79,605.0 不变 + `test_experiment_decisions` 断言 hungarian 默认）；PACKAGE OK（**71.6 KiB / 41 members**，root `main.py`，escaping/pycache 均 none，callable `agent/2`；仍排除 `src/agent/experiments/*`）；seed0 对 PASS anchor = **79,605.0**（vs-PASS `opp_intervals=None`→e6 为 no-op，anchor 未动，golden 无需改）；e6 单测中 2 例显式 `monkeypatch.setattr(ec,"strategy_is_enabled", lambda layer: False)` 保留"关闭即 no-op"契约（`tests/t2_ledger/test_e6_consumer.py:52` / `:66`）。
- **判定**：不劣于冠军（head-to-head 平局，mean +6.4k）→ 安全可提交，是已知最稳健增量，且**首次把 e6 opponent-aware 市场时机从"默认 off、无法宣称收益"晋升为"通过配对胜率门禁、可安全上线"**。但须明确：对**顶级 field** 仍落后（冻结池 0/24，差距约 8k–22k reward），故本轮是"安全增量"而非"突破瓶颈"——瓶颈本质是市场竞价（对 PASS ~80k、对真人对手掉到 58–64k 的 ~20k 缺口）。下一轮须专攻**扩张田变现/运输物流**（2nd-quadrant 专用收割-运输-分品销售）才能真正 monetize 第二块地。上传由用户手动执行（C-2：绝不下发 `~/.kaggle`）。BUILD_ID = **0.1+t037eaaf.07ad3a03.6b188456.c1660af2**；包 SHA-256 = **a6ceef9d778fa296afac28a0ff0d3b0aa3cb63d0ce4b85f19733c2182e23cfa5**。
- **线上状态**：待上传（COMPLETE 待定）。

### 本轮实验：2nd-quadrant 物流 / 中局交付（2026-08-12，未晋级）

> 承接用户"尝试附录 D 方法 + 产生新提交"。附录 D 对齐（commit `2ebc069`）后，下一优先项为 **② 2nd-quadrant 网络流 / 时间扩展物流**（即"把 SW 象限作物真正送达中央 shed"的落地方法，也是 `2-land monetization` 未闭合的一半）。本轮回测其最自然的在线形态：**中局显式 `DROP` 把背包作物送达中央 shed，使当天即可卖出、并回收日终自动丢弃的溢出**（引擎 `kaggriculture.py:830` 的 `_drop_inventories_to_shed` 在 shed 满时会丢弃背包溢出）。与已晋升的 e6 市场时机耦合，得到三种门控变体。结论：**在固定吸收量的共享市场上，任何交付变体对冠军均回归**，故不晋级；安全基线 `b8edfba` 仍是本轮提交物。

- **机制核验（引擎事实）**：`HARVEST` 进**无上限**背包（`kaggriculture.py:433`）；`DROP` 把背包→shed 按 `shed_capacity=100` 夹紧，**溢出丢弃**（`:330`）；日终 `_drop_inventories_to_shed` 同样溢出丢弃（`:830`/`_end_of_day:865`）；`SELL` 仅当 `price>1` 时向 `market["inventory"]` 加 1（价格崩溃，`:640-648`）。→ 日终丢弃实际上**是保护性的**：它把我们的过剩供给悄悄丢弃，避免我们砸穿双方都卖入的共享价格。中局交付把溢出回收并卖出，**只会增加供给、压垮共享盘**。
- **变体 A — 价格门控 `DROP`（背包作物 `price_ratio >= HOLD_SOFT_FRAC=0.85` 才送达）**：
  - 冠军头对头（24 局双边镜像）：8/8/8，mean **64,179** vs 冠军 58,043（**−257.8**），Wilson [0.28,0.72] → `INCONCLUSIVE`（仍回归基线 64,436.6）。
  - 对 PASS seed0 = 79,495（**跌破 golden 79,605** −110）：自身卖出把价格压到 <0.85 时，门控 withholding 了本可回收的交付，反而略亏。
- **变体 C — 对手感知 `HARVEST` 节流（对手砸盘某品时跳过收割，复用 e6 `hold_set` 经 `plan["_opp_hold"]` 透传）**：
  - 冠军 mean **58,628**（**−5,808**）：减产损失大于保值收益——对手砸盘主导价格，我们少量供给几乎不移动价格，跳过收割只丢产量。
  - 证明**生产端**节流是错的；已晋升的 e6 **卖出端** withholding 才是正确的市场时机位置。
- **变体 D — 对手感知 `DROP`（仅对手砸盘某品时不送达，自身软价照常送达）**：
  - 冠军 mean **63,902**（**−534**）；对 PASS seed0 = **80,165**（golden 安全 +560）。比变体 A 更激进地送达 → 对冠军反而更亏。
- **朴素中局 `DROP`（无门控，恒送达；前序会话已测）**：冠军 mean **55,680**（**−8,757**），对 PASS = 80,392。
- **对照汇总（均 24 局 / 8-8-8 / Wilson[0.28,0.72] / 0 崩溃）**：

  | 变体 | 对冠军 mean | Δ vs 基线 64,436.6 | 对 PASS seed0 |
  |------|-----------|-------------------|--------------|
  | 基线（无交付，b8edfba） | **64,436.6** | —（最优） | 79,605（golden） |
  | 朴素 DROP | 55,680 | −8,757 | 80,392 |
  | 价格门控 DROP（A） | 64,179 | −257 | 79,495 |
  | 对手感知 HARVEST+DROP（C） | 58,628 | −5,808 | 80,165 |
  | 对手感知 DROP（D） | 63,902 | −534 | 80,165 |

- **判定**：物流/交付杠杆在固定吸收量共享市场上**无法击败强对手**——日终丢弃的保护效应使"不交付"成为对冠军的最优策略。四种变体全部回归，最小回归 −257（变体 A）仍越界，故**全部不晋级**。附录 D ② 的实际落地仍受阻于同一根因：单中央 shed + 共享盘吸收量封顶；要真正 monetize 第二块地，需"扩张田专用运输/分品销售 + 对手供给感知的减产/错峰"，而非单纯更早送达。
- **对"新提交"的历史结论**：当时未产生优于 `b8edfba` 的物流变体；旧流程把 `INCONCLUSIVE` 视为可提交，现已废止。线上 E6 分数低于 Hungarian 后，production 已恢复 E6 off，下一轮继续研究作物组合、扩地时点与动物效率。

### 55422258 完整复盘与本轮修正（2026-08-11）

- `replay/submissions/55422258/episodes` 已补齐 29 局；catalog 以 exact team seat 识别并明确排除 1 局双座位自博弈。旧的“5/9=56%”只是未完整下载时的样本，不能继续作为胜率结论。
- 对照 `55413748` 的 25 局真实匹配，平均余额由 56,733 提高到 66,126，但完整胜率由 13/25 变为 12/28。余额提升与 Bradley-Terry 排名提升不是同一个指标。
- 三局手工高分 replay 中，70k–102k 的高分座位全部达到 3 象限，常见解锁时点约 day 6 与 day 10；`91566965` 的 102,671 座位分别在 day 6 hour 17、day 10 hour 1 解锁。
- 本轮修复 seed 采购未消费 land-specific priority 的文档—代码断层，并把多块地采购限制为每回合最多一块；cap 1/2 × 5 seeds × 双座位 × reactive cap-1 champion 的 20 局配对实验中，cap1/cap2 平均 reward 为 53,970.4/42,896.0，最低 reward 为 34,049/22,163，cap2 不晋级。cap2 仍把峰值作物由 38.4 提高到 55.9，并在 day 8/day 10–11 分阶段解锁，证明失败点是现有物流/市场变现能力，而不是土地没有买到或没有种上。
- 因此生产 `ANIMAL_MAX_EXTRA_LAND` 暂时保持 1。准确结论仅是“当前执行策略下 cap2 未通过门禁”；不能外推为“第二块新地没有价值”。下一轮应先优化扩张田任务时序、运输与分品销售，再重新 A/B。

### 事故复盘：`SUB-001` 入口绑定顺序（2026-08-10）

**现象**：55397849 三局全部 720 回合零动作，终局 reward 恰为 3000.0（初始现金），状态 `DONE`（非 `ERROR`），agent log 无任何 stderr，每回合耗时 ~10ms，每步打印一行 `BUILD_ID=`（step 0 打印两次）。

**根因**：`kaggle_environments.agent.get_last_callable` 按**位置**而非名字取 agent：

```python
return [v for v in env.values() if callable(v)][-1]   # agent.py:64
args = args[: agent.__code__.co_argcount]              # agent.py:153/172
```

当时的 `main.py` 先绑定 `agent`、后绑定 `print_build_id`，于是 Kaggle 选中了 `print_build_id`（`co_argcount=0`）→ 截参为零 → 每回合调用它、打印 BUILD_ID、返回 `None` → `None` 非合法动作 → 引擎替换为缺省 `{"farmer":["PASS"],"hands":[],"market":[]}`。全程**没有任何异常**，所以 `policy.agent` 的 ONLINE 兜底从未触发，`GameState` 的防御式解析也与此无关。step 0 的双份 BUILD_ID 正是 `get_last_callable` 先 exec 模块（缓冲后回显）、再作为 agent 调用一次所致。

**为何 266 个测试全绿**：所有既有测试与 `tools/package.py` 冒烟都按名字取函数（`from main import agent` / `main.agent(obs, cfg)`），绕过了 `get_last_callable`。冒烟仅校验动作 dict 含 `farmer/hands/market` 三键——而引擎缺省 PASS 同样满足该 schema，构成双重假绿。

**修复**：
1. `main.py` 改为 `agent` 为模块作用域**最后**绑定的 callable，实现委托给 `_agent_impl`；文件顶部写明该约束与本次事故。
2. `tools/package.py` 冒烟改为**按位置**取 agent（复刻 `get_last_callable` 语义），并新增两条断言：被选中者必须为 `agent/2`；step 0 动作不得等于引擎缺省 PASS。已用旧版 `main.py` 反向验证守卫确实 FAIL（`selected='print_build_id' argcount=0`）。
3. 新增 `tests/t0_contract/test_submission_entrypoint.py`（6 例）与真实线上观测夹具 `tests/fixtures/server_obs_step0.json`。

**修复后实测**（`env.run` 走真实文件 agent 路径，seed=250185118 自博弈）：461/720 回合产出真实动作，reward `4555.0`（此前恒为 3000.0）；`272 passed`；`BOUNDARY SCAN OK`；`PACKAGE OK`（`kaggle-selected callable : agent/2`）。

**遗留**：4555 相对同 seed 对手的 54387 仍有约 12x 差距，259/720 回合仍为 PASS。这是**策略与调度**问题，与本次入口缺陷无关，另行处理——见「已知缺口」。

### 已知缺口（提交前须知晓，不阻塞提交）

#### 本轮已关闭（2026-08-10 引擎重钉 1.32.6）
- `INV-004`：已接线进 `market_planner.py`（:70、:157）生产路径，不再"零调用"；覆盖见 `tests/t3_consumption/test_consumption.py`。
- `CAP-005` / `CAP-006`：已补测试（`tests/t3_consumption/test_consumption.py` cap005/cap006），版本特定哈希匹配与 schema 损坏 fail-closed 均覆盖。
- `INV-002`（Top-10 市场截断 `MAX_MARKET_ORDERS=10`）：已接线（`market_planner.py:170`）并覆盖（`tests/t0_contract/test_schema.py`）。
- `tools/ledger/build.py`：经证据关闭——`budget.json` 无 size-cap 键、代码中无 pack 依赖、既有 `LEDGER_SHA8` 用源码树哈希已满足版本治理，无需新建序列化（BLUEPRINT §7）。
- `E4`（2026-08-11）：`1 cow + 4 sheep` 经 quota 重建进入与作物相同的逐回合 cash/task/feed/fertilizer/product 时间线；972 候选中 33 feasible，动物候选胜出。名义 67,692 仅是 mean-field 可行性分数，不是 live reward 预测。
- `E5`（2026-08-11）：cap 0/1 × 10 seeds × 玩家换位 × reactive cap-1 champion 共 40 局；cap1 平均 reward +1,029.2、margin +1,873.75，关闭并冻结生产上限 1。
- `E6` 消融（2026-08-11）：修复上一日区间跨 day boundary 丢失后完成 84 局。`12/*` 与 off 无可观测差异，`6/5` 在 pressure replay 上 seed-dependent；消费者拒绝晋级并默认关闭，tracker 继续观测。
- 在线匹配（2026-08-11）：接入真实任务与每单位 FEED/PLACE/PICKUP 背包兼容，完成 constrained greedy/Hungarian reward A/B；二者均未过门禁，生产继续 `legacy`。
- 恢复期与终局物流（2026-08-11）：修复混合 PASTURE 主类型、shed-access 动物饲喂、同格重复动作、WHEAT 永久锁仓、种植 deadline、day-29 `HARVEST→DROP→SELL` 和无效雇工；统一 land/seed working-capital 门槛。

#### 仍开放
- **`PERF-GAP`（仍开放）**：恢复期修复后，对 PASS seeds 0..4 为约 `76.2k/75.7k/77.4k/66.4k/64.2k`；exact self-play 为约 `50.2k:48.9k / 48.3k:59.6k / 37.9k:37.9k / 66.1k:53.4k / 56.3k:57.9k`。冻结 6 场 replay 的 24 个 seat/side 组合全 DONE，己方 mean 55,039、median 55,137、min 40,708，但对开放环高分动作池仍为 0 胜；后半程路线、任务定义与市场响应仍是主缺口。
- ~~`INV-011` / `LED-001`~~：已新增针对官方解释器的 9 产品价格曲线、BUY/SELL 方向和作物生命周期差分测试。
- ~~`E2E-003` / `E2E-004`~~：已改为真正 exact self-play、少 1 melon seed 的 live 参数扰动，并加入冻结高分 opening 对手。
- `A5`：melon 以 129.1/格·日为筛选锚点首位，但 E4 `param_grid`（`_E4_CROPS`）从未搜索（仅 WHEAT/CARROT）。
- `A4`：§A.1/A.3 的 hands 10–16 雇佣分析仍未经搜索；统一 E4 只覆盖 `hands ∈ {4,6,8}`，动物 winner 为 4 hands，不能外推更大 crew。
- `η` replay 校准未执行（§4.1，状态 open）。
- `ROUTING-GAP`：真实约束与 reward A/B 已完成，但 constrained greedy/Hungarian 均未晋级；后半程 task geometry、weed 路径和 deadline-aware 小窗口流仍开放。
- `LOGISTICS/交付`（2026-08-12）：附录 D ② 在线形态（中局显式 `DROP` 送达中央 shed、回收日终丢弃溢出）已穷尽——4 种门控变体对冠军头对头 24 局全回归（朴素 −8,757 / 价格门控 −257 / 对手感知 HARVEST −5,808 / 对手感知 DROP −534），均 `INCONCLUSIVE` 但 mean 不回归，不晋级。根因：固定吸收量共享盘 + 日终溢出丢弃的保护效应使"不交付"对强对手最优。真正 monetize 第二块地需"扩张田专用运输/分品销售 + 对手供给感知错峰"，非单纯更早送达。
- ~~`E6-CONSUMER`~~：曾晋升到 challenger（2026-08-12）——`sell_hold_products` 按品对手净卖出 withholding；Hungarian+cap1 对冠军头对头 8/8/8，统计上 `INCONCLUSIVE`。最新线上分数低于 Hungarian 版本，因此当前 `strategy.json` 已恢复 off；E6 只保留实验代码，不能视为已验证 champion。

#### 实验：土地上限 A/B（2026-08-11）
- **问题**：顶级选手统一开 2 块地（3 象限 `['NW','NE','SW']`），我方被 `ANIMAL_MAX_EXTRA_LAND=1`（planner_day:94）+ 账本 `want=_land_winner_buy()=1` 双钉死在 1 块（2 象限 `['NW','NE']`）。直接放开上限能否增产？
- **方法**：进程内 monkeypatch `planner_day.ANIMAL_MAX_EXTRA_LAND=2` 且 `_land_winner_buy()=2`（同时放开两道天花板，不落仓库），vs PASS 与自博弈对照 seed 0–3。
- **结果**：第 2 象限（SW）**确实买到且中局已种上**（day20 总 tile 40→64、已种 25→41，无空田）；但收益**不升反降**——vs PASS 均值 `80384(cap1)→79016(cap2)`（−1.7%），自博弈 `101.6k→90.5k`（−11%）。
- **根因**：非「种不上/养不活」，而是**作物组合未随农场扩大而优化**——扩地后多出的 16 块田仍倒进已饱和的 MELON/WHEAT（MELON 吸收 ~150 单位即触底价），且 STRAWBERRY 仍被钉在 token 3、TOMATO 8，未做吸收感知的多样化；2000 地价 + 饱和边际产出无法回收。
- **结论**：**不能只抬上限**。土地是乘性杠杆，但必须先有「吸收感知的作物组合（含 STRAWBERRY）」才能 monetize 第 2 象限。→ 先做 P1（STRAWBERRY + 作物组合多样化），再在同一改动下重跑本 A/B；若 cap2 届时转盈，再捆绑抬 `ANIMAL_MAX_EXTRA_LAND` 与 `_land_winner_buy` 账本胜者参数。

#### P1 落地（2026-08-11）
- **改动**（`planner_day.decide` + `constants._CROP_PLANT_PRIORITY` + `scheduler_turn._crop_to_plant`）：
  - **STRAWBERRY 入组合**：1-land 维持回归安全值 3；2+ land 按 `extra = land−1` 扩为 `3 + 9·extra`（不再是 token 钉死 3）。
  - **MELON/TOMATO/CARROT 上限改为吸收感知**：MELON 钉死 26（仅 town center 吸收 ~1/天、~150 单位即触底价，多扩张只崩价）；CARROT `4·land + 4·extra`、TOMATO `8 + 2·extra`，随 land 数扩张而非倒进饱和带。
  - **per-plan 优先级**：scheduler 消费 `plant_priority`；采购端必须独立消费 `seed_priority`。旧实现只做了前者，`_allocate_seeds` 仍按固定 `_SEED_ORDER` 买种，导致文档所称的扩张田配比并未真正执行。本轮已接线并新增消费测试。
- **扩群实验未晋级**：顶尖 replay 的 day5–11 快速扩群被做成候选，但与旧渐进 target 的 5 seeds × 双座位直接对打只有 5/10 胜，平均 margin **+2,066.9**，最差 **−2,673**；按 mean/min 双门禁不进入 production。当前只保留同回合 structure commitment 修复和旧渐进 target；该修复曾把 seed0 对 PASS 的 golden 设为 **69,723**。但本轮后续**回退了该修复**（冠军头对头门禁证明保守 1/turn 上限反而拉低 mean 余额，且线上冠军含该修复的 `55422258=692.8` > 含该修复的下一轮 `55430463=680.2`），并将 `SELL_CAP_PER_TURN` 由 8 调至 16（"不节流"方向，冻结池门禁已证节流会回归），故**当前 shipped 候选** seed0 对 PASS 的 golden 为 **80,825**（见 `tests/t6_stress/test_degrade.py`）。
- **正式 cap1/2 配对重测**：5 seeds × 双座位 × reactive cap-1 champion 共 20 局；cap1/cap2 mean = **53,970.4/42,896.0**，min = **34,049/22,163**，cap2 在均值与下界均回退。cap2 峰值作物已达 55.9（cap1 为 38.4），故当前瓶颈已从“扩张田未执行”收敛为“路线、任务时序与销售未把增产变现”。
- **下一步**：保持 cap1 与渐进扩群 production 默认；将双扩地和条件化快速扩群作为 reopened 研究方向，先实现现金/市场条件、扩张田专用运输/销售与更晚的第二次融资窗口，再用相同 seed、座位和 reactive 对手重测。旧对 PASS A/B 仅保留为历史筛选，不再作为生产门禁。

### 17.2 原 REPLAY_GOVERNANCE 时点快照

### 2026-08-11 快照

截至该快照，`55422258` catalog 曾记录 29 局，其中 28 局真实匹配、1 局自博弈：
12/28 胜，平均余额 66,126；该数字是历史窗口快照，不是生命周期总数。
`55413748` 曾记录 25 局真实匹配：13/25 胜，平均余额 56,733。三局手工
高分样本中，所有 70k–102k 高分座位都达到 3 象限，第一、第二块新地通常约在
day 6/day 10 解锁。这足以要求重测 cap2，但不能直接授权修改生产上限。

### 2026-08-12 动态 Top-10 快照

真源为 `replay_catalog/references/top-live.json`，采集时间以其 `captured_at` 为准；
`top-live-branches.json` 由同一选择集再生。该快照覆盖 10 队、30 条当前顶尖座位序列，
catalog 累计 29 个去重 replay，hash audit 已通过。混合全部策略时公共逐字前缀只有
step 0，0–48 两两逐字相似率中位数 12.2%；这否定“当前 Top-10 统一使用同一 49 步”，
但前缀哈希显示多个内部稳定策略簇。30/30 座位均至少达到 3 象限，28 条为 3 象限、
2 条为 4 象限；这是双扩地的强观察证据，不是直接修改 production cap 的授权。

23:06 CST 刷新的 Top-10 selection 覆盖 10 队、30 条座位序列、累计 52 个去重 raw；
30/30 当前样本的里程碑主干为 day6 `LAND_2+CROPS_20`、day10
`LAND_3+CROPS_40+CREW_8/10/12`、day11 `CROPS_60`。同期 `55459330` 当前窗口的
28 场真实对局全部固定 2 象限。后续 phase review 必须同时报告我方胜局、我方败局、
击败我方的对手和 Top-N，不能只把所有座位平均；我方胜败轨迹近同本身就是“缺乏在线
响应”的诊断信号。



<!-- END ORIGINAL eh-053 -->

<a id="eh-054"></a>
<!-- BEGIN ORIGINAL eh-054 -->
## 18. 从 MODELING 迁入的日期型实验结果

> 本节保留旧建模文档中的实验措辞，服务于证据追溯；它不再承担长期模型或当前研究状态的职责。

### 18.1 原 MODELING §8.5–§8.8

##### 8.5 机制约束的作物簇晋级（2026-08-12）

动态 Top-10 replay 显示强手中期稳定使用 STRAWBERRY，而线上冠军的一地组合约为
`41W/26M/12C/8T/3S`，明显偏向 WHEAT/MELON；极端照抄 `13W/5M/20S` 虽提升对 PASS，
却在修正后的隔离门禁中输给冠军。由此采用 hybrid 方法：以顶尖策略簇提出方向，以
共享市场吸收和现金引擎约束搜索中间组合，保留 CARROT/TOMATO，不把相关性直接当因果。

当选的一地上限为 `25W/15M/12C/8T/12S`，并把 STRAWBERRY 提前到种植和采购优先级。
土地上限、动物节奏、Hungarian 路由和 E6 off 均保持不变。对线上冠军 `55438265` 的
锁定 commit `0443629`，修复后的 GATE-ISO-001 在 seeds 0..11、双座位共 24 局取得
**24 胜 / 0 平 / 0 负**，Wilson 95% `[0.862, 1.000]`，candidate mean `72,110.7`、
min `44,858`、0 崩溃，判定 `STRICTLY_BETTER`。对 PASS seed0 为 `101,457`（旧冠军
`79,605`）。证据：`src/agent/experiments/results/crop_mix_mid_vs_champion_isolated.json`。

该结果支持的因果解释是“降低 MELON/WHEAT 的共享盘拥堵、增加可变现多样作物”，而非
“顶尖 replay 的精确配比普遍最优”。当前只晋级这一中间点；第二块新地和动物加速仍需
独立门禁，不与本次提交捆绑。

##### 8.6 中段 yarn 群规模（2026-08-13）

生产 `yarn_branch_animals=18` 在 yarn 店解锁后把占用动物推到约 17–19 只，高于榜首约 13–14。
用 `GameState.animal_structures()`（COOP/PASTURE）+ `tile["animal"]` 占用数、vs PASS、screen 0–11
与 held-out 12–23 重测后：占用数在 yarn 店解锁时随参数变化（screen 12→13.00 / 18→17.17），
未解锁则与 18 逐字节相同。18→12 的 vs-PASS mean/min 两段都升（screen +1761/+9400，held-out +2349/+10775），
但 screen {1,2,9} 与 held-out {17,18} 破 0.98。Held-out H2H vs 生产：4W/7D/1L，Wilson ci_low=0.354，
mean/min 93879/48636 vs 88477/46268，INCONCLUSIVE，不得晋级。空棚使 structures 始终 ≥14，比较榜首头数须看占用数。
证据：`replay_catalog/references/herd_lever.json` / `herd_g2_heldout.json` / EXPERIMENT_HISTORY §16.18.1 / §16.19.8。

##### 8.7 中段静态战略网格（2026-08-13）

在 §16.19.4.3 的 10-worker 预算内，对 `yarn / 扩地日 / crew / 草莓 cap` 做 32 点联合网格
（`tools/midgame_search.py`，screen 0–11 与 held-out 12–23 vs PASS + frozen-pool stage2 + yarn=12
对生产 H2H）。两段全 seed `min≥0.98×基线` 都只放过 `first_land_day=8` 余额别名；stage2 与 H2H 均
`STRICTLY_BETTER=0`。`yarn=12` 仍是唯一 vs-PASS mean 正方向，但不稳健。结论：当前生产静态旋钮已在该邻域
的稳健门禁下局部最优；蒸馏对象不应是另一组无条件参数，而是 yarn/脆弱局上的条件规则。
证据：`replay_catalog/references/midgame_search.json` / `midgame_search_heldout.json` /
`midgame_stage2.json` / `herd_g2_heldout.json` / EXPERIMENT_HISTORY §16.19.7 / §16.19.8。

##### 8.8 图挖掘行为轴（2026-08-13 P1）

`policy_graph_self.json` 的 6 个分歧被做成 `behavioral_search` 三轴。P1 单轴+阈值、train 0–11 /
held-out 12–23 vs PASS：`open_care` 与 `early_wheat_procure` 在全部阈值上 24 seed 余额向量与生产
逐字节相同（null：CARE 任务开局不入队；WHEAT 采购只拦截罕见的 in-place COLLECT_FERTILIZER）。
`large_herd_rebalance` 12/12 seed 都动了（G1 成立）但 mean 回退且两段 `per_seed_ge_0.98=False`
（thresh=12 train mean/min 129139/105121，held-out 124322/87354）。Gate B 无幸存者，层保持 OFF。
证据：`replay_catalog/references/behavioral_search.json` / `gate_a_fidelity.json` / EXPERIMENT_HISTORY §16.19.7 / §16.19.9。

### 18.2 原 MODELING B.4

##### B.4 实验结果表（E4/E5/E6）

本表承接 §C.3「后续结果写入附录 B.3」——B.3 仅登记 capability（源码级结论），**实验级结果（预注册、关键指标、状态）归本表**，避免再堆回 BLUEPRINT §15。所有数值须可追溯到 `experiments/prereg/*.json` 与对应测试/标定输出。

| 实验 | 预注册 | 验证内容 | 关键指标 | 状态 | 来源 |
|---|---|---|---|---|---|
| E4（L2b `param_grid`） | 原 `experiments/prereg/e4_l2b.json` 保留作历史记录；统一时间线结果单列 | schema v1 时间线逐回合联立 BUY/SELL/town/cash/shed/Top-10、作物 cohort 与动物 feed/care/fertilizer/product；路线为 nominal bound | 972 候选、33 feasible；winner `1 cow + 4 sheep + 5W + 5M, 4 hands, land0`，名义余额 67,692、最低现金 143、shed 53、无名义路线超载 | closed：统一时间线可行性筛选；分数不是 live reward 预测 | `ledger/{core,timeline,animal,param_grid}.py`；`experiments/results/e4_l2b.json` |
| E5（`BUY_LAND` live 管线） | cap 0/1 × 10 seeds × 玩家换位 × reactive cap-1 champion，共 40 局 | 全部 DONE；cap 0/1 平均 reward = 15,805.05/16,834.25，平均 margin = -1,873.75/0 | cap1 相对 cap0：reward +1,029.2、margin +1,873.75；生产上限固定为 1 | closed-reactive-paired-ab | `experiments/results/e5_land.json`；`tools/evaluate_e5.py` |
| 在线任务匹配 | 真实任务提取 + 每单位私有背包 FEED/PLACE/PICKUP 兼容；相同 seed/座位/对手做 reward A/B | constrained greedy vs legacy 20 局：均值 reward +340.95，但中位数 -624.5、胜率 40%；Hungarian vs greedy 30 局：均值 reward -46.77、margin -1,411.07，max 90.18ms | 两个 challenger 均未过晋级门禁；当前 wheel 无单位背包容量上限，约束只要求执行单位实际持货 | experiment implemented；production=`legacy` | `routing.py`；`tools/evaluate_routing_live.py`；`experiments/results/routing_*_ab.json` |
| E6（对手流量追踪器） | `experiments/prereg/e6_opp.json` + 7 个 off/threshold/shift 配置 × 3 seeds × 双座位 × reactive/pressure 对手，共 84 局 | 修复日界窗口：先折叠 hour23→0，再冻结上一日区间供次日 seed 计划；reactive champion 对所有配置同轨；压力 replay 中 `6/5` 前两 seed 增益、seed2 反向，`12/*` 与 off 无可观测差异 | 经验规则未通过“每类对手有正收益、无负配对”的晋级门禁；tracker 保留观测，消费者生产默认关闭 | ablation closed；consumer off | `opponent_tracker.py`；`policy.py`；`planner_day.py`；`experiments/results/e6_consumer_ab.json` |
| 动物融资启动与恢复期 | 冻结公共高分 replay 前缀 + live recovery 回归 | `1 cow + 4 sheep -> day 1 fertilizer -> day 2 sale` 的现金桥、实际 feed/task 约束、WHEAT 余量销售、土地现金储备统一和 day-29 终局物流；当前保留渐进 animal target 与同一 observation 内 structure commitment，快速 day5–11 target 仅为待条件化实验 | seed0 对 PASS = 69,723；快速 target 与旧 target 直接对打 10 局仅 5 胜、mean margin +2,066.9、min −2,673，未通过晋级门禁；高分 replay 的扩群窗口仍是研究证据，后半程路线与销售待优化 | implemented; candidate live gate | `opening_book.py`；`planner_day.py::_animal_target`；`scheduler_turn.py`；`market_planner.py`；`test_animal_archetype.py` |

### 17.3 原 SUBMISSIONS 命名与门禁口径说明

> 以下内容从旧台账机械迁入，保留当时措辞；其中开放缺口、提交窗口与“当前状态”均已过期。

> **命名说明**：本次不打 `final/*`——截止 09-30 尚有 5 个开放缺口（INV-011/LED-001、E2E-003/004、A5、A4、η），且 Kaggle 终评取**最后 2 次**提交进 Bradley-Terry，故用蓝图既有 `sub/YYYY-MM-DD-a` 普通提交命名；`bt/1`/`bt/2`（Bradley-Terry 入围提交）留待截止日前锁定末两次时再打。详见 BLUEPRINT §11。

> **门禁证据校正（GATE-ISO-001，2026-08-12）**：修复前 `tools/winrate_gate.py
> --mode file` 在同一解释器加载两个 worktree，因共享 `sys.modules` 而可能让两边执行
> 同一套 `src.agent.*`。历史 `8/8/8`、`11/2/11` 等 file-mode 记录继续保留用于追溯，
> 但**不能授权晋升、证明无回归或支持 `STRICTLY_BETTER`**。线上 score/replay 和开放环
> replay pool 数据不受影响。此后只有通过独立进程版 `IsolatedFileAgent` 生成的结果才是
> 合格的冠军头对头证据；旧 JSON 不得作为新门禁 baseline。

| （回归基线） | — | baseline/v0.1 | 52d3abe | 1.32.6/fb9215c5 | — | pure-crop 16W+4C | 50 passed（历史，已按 1.32.6 重跑） | 无 | 历史 |

> **历史口径说明**：首行中的 E4/E5/E6 `done` 是该次提交时的结论，后续经官方解释器差分和独立消融判定为 false green；当前状态以下方“仍开放”和 `MODELING.md` B.4 为准。


<!-- END ORIGINAL eh-054 -->

<a id="eh-057"></a>
<!-- BEGIN ORIGINAL eh-057 -->
## 21. Maintenance fallback rejected; switch lane（2026-08-15）

- **问题**：在 `staged_cap2` 下增加更强的 state-dependent fallback：当维护 backlog 超过可用劳动力或现金跌破 floor 时，冻结浅品新承诺和新扩地，只保留已有维护/收获/销售。候选仍只通过 `strategy.temporary_overrides` 进入，不改 production default。
- **门禁**：train seeds `0..7`，双座位按 seed 聚类；train 不过则不读 validation/holdout。
- **结果**：train 仅 `1/8` clusters 取胜，Wilson95 `[0.022,0.471]`，mean/min `66820.3/28421.0`，0 crash。该 fallback 比 cohort-control 更保守，但仍未修复 lower-tail。
- **决策**：`REJECTED_TRAIN_GATE`。按本轮边界，两个局部候选已失败，停止这一局部修补族，下一步必须切换到全新架构 lane；生产保持 `maintenance_fallback=false`。
- **证据**：`src/agent/experiments/prereg/maintenance_fallback.json`、`src/agent/experiments/results/maintenance_fallback.json`、`src/agent/experiments/specs/maintenance_fallback.json`、`replay_catalog/references/maintenance-fallback-001-train.json`。


<!-- END ORIGINAL eh-057 -->

<a id="eh-058"></a>
<!-- BEGIN ORIGINAL eh-058 -->
## 22. Re-verification of suspected-wrongly-killed candidates: no survivor（2026-08-16）

- **问题**：依 takeover 任务，识别并复验可能“被错误门禁/低统计功效/覆盖不足/实现缺陷/control 错位误杀”的既有候选。预筛选 ≤3 个：opening_book=false（原 Q15，关掉 opening_book 层）、p9_zp8_sp2（原 §16.19 ROUTE-ZONE-001：routing_mode=zone + route_zone 层 zone_penalty=8/shed_penalty=2）、option_consumer v1（原 Q43 option-consumer-001，开启默认 OFF 的 option_consumer 层）。默认优先级按文档：opening_book=false、p9_zp8_sp2、option_consumer v1，未改。
- **门禁**：对照组 = 生产默认 `main.py`@HEAD `cc81886`（strategy `b055c8b9`，BUILD_ID `0.1+t857fbc1...b055c8b9`，其中 `t857fbc1` = `src/` 内容哈希，与 git HEAD 代码一致；routing=`hungarian`，staged_cap2/opening_book/terminal_sweep 开，option_consumer 关）。每个候选仅一次原样复验，不调参、不换指标、不读 holdout、不偷看 seed。全新互斥 seeds：champion `100–131`×双座位 = 32 cluster，scripted `200–215`×双座位 = 16 cluster/对手，5 对手共 96 cluster。主指标 = 配对 W/D/L + Wilson95 下界；风险 = CVaR10 + disaster_rate（仅归因）；单局最低分只记录、只归因、绝不单独否决。`STRICTLY_BETTER` 需同时满足 `ci_low>0.5` 且 `crashes==0` 且 `mean_paired_margin>=0` 且 `disaster_rate_cand<=disaster_rate_ctrl`。
- **结果**：
  - opening_book_false：整体 `44W/0D/52L` paired `0.458` Wilson95 [`0.362`,`0.558`] mean_margin `+1663`、cvar10 `91061/99414`、disaster `0/0`、min_cand `89552`、0 crash → INCONCLUSIVE（偏负）。逐对手仅 champion 分化 `20W/12L` ci[`0.452`,`0.771`] mean_margin `+7730`；4 scripted 全 `6W/10L` ci[`0.185`,`0.614`] mean_margin `−1371`。
  - p9_zp8_sp2：整体 `40W/0D/56L` paired `0.417` Wilson95 [`0.323`,`0.517`] mean_margin `+2609`、cvar10 `108658/99414`、disaster `0/0`、min_cand `89418`、0 crash → INCONCLUSIVE（偏负）。逐对手 champion `16W/16L` ci[`0.336`,`0.664`]；4 scripted 全 `6W/10L` mean_margin `+2906`。
  - option_consumer_v1：整体 `56W/0D/40L` paired `0.583` Wilson95 [`0.483`,`0.677`] mean_margin `−4073`、cvar10 `91306/99414`、disaster `0/0`、min_cand `76474`、0 crash → INCONCLUSIVE（点估正、ci 越界、tail 更差）。逐对手 champion `16W/16L` ci[`0.336`,`0.664`]；4 scripted 全 `10W/6L` ci[`0.386`,`0.815`] mean_margin `−5902`。
  - **对手矩阵退化（重要覆盖局限）**：控制组中 4 个 scripted archetype 的 reward 与 W/D/L 完全相等（mean `131357.1`、min `79130.0`，逐字节一致），仅 `champion` 对手给出不同分布（`131256.1`）。即 `tools/scripted_opponents.py` / `ARCHETYPES` 在当前实现下对这三类候选未产生可观测对手分化——96 cluster 的实际独立信息约等于 `champion 32 cluster + 1 个退化 scripted 块`。该退化不影响结论（见下），但削弱“分层覆盖”宣称。
- **决策**：`NO_SURVIVOR / NO_WRONGLY_KILLED_CANDIDATE`。三个候选均未达到 `STRICTLY_BETTER`；即便只看 champion 对手（各候选 `ci_low` ≤ `0.452`），也无一个过线。原“误杀”假设不成立：opening_book=false 关掉反而负（44/52，原“单局最低分否决”非误杀）；p9_zp8_sp2 历史 `21W/3L`（Wilson `0.690`）在本协议下完全未复现（实测 `40W/56L`），历史高胜率来自低功效/不同评估集，原排除正确；option_consumer_v1 点估偏正但 `ci_low 0.483` 仅差一线且 `mean_margin −4073`（赢的次数多但输得重、champion 对局 tail 更差），不构成严格更优。生产 `strategy.json` 保持原样，不打包、不上传；incumbent（生产默认）仍是最可靠 lineage。下一步建议：(1) 修复 scripted 对手退化后再做更大样本复验（option_consumer_v1 是唯一带正信号候选，值得优先）；(2) 修复属新实验/基础设施修正，不在本次“一次性原样复验”范围。
- **证据**：`src/agent/experiments/prereg/reverify_survivor.json`（固定协议：control 绑定、门禁、seed 计划、对手矩阵、执行注记、三候选证据与 suspect 理由、outcome 策略）；`src/agent/experiments/results/reverify/CONTROL_BINDING.json`（commit `cc81886`、strategy `b055c8b9`、BUILD_ID `t857fbc1`、in-memory save/restore 注记、seed 计划、对手矩阵、门禁）；`src/agent/experiments/results/reverify/{opening_book_false,p9_zp8_sp2,option_consumer_v1}/result.json`；`tools/reverify_survivor.py`（已修复：override 白名单、`spec=None` 守卫、worker 错误经 Pipe 上报、控制缓存重建、候选拆分独立后台任务）；`src/agent/experiments/specs/reverify_opening_book_false.json`、`reverify_p9_zp8_sp2.json`、`reverify_option_consumer_v1.json`。


<!-- END ORIGINAL eh-058 -->

<a id="eh-062"></a>
<!-- BEGIN ORIGINAL eh-062 -->
## Archived pre-King research index (baseline migration 2026-09-08)

The following is a preserved historical index from main 6bf8235. All current/next/production labels below describe that snapshot only. It authorizes no new run.

# Kaggriculture Research Portfolio

本文是唯一的当前、带日期研究状态索引。机制事实看 `MODELING.md`，稳定问题合同看 `PROBLEM_MAP.md`，实现契约看 `BLUEPRINT.md`，完整旧实验按 ID 在 `EXPERIMENT_HISTORY.md` 和结果目录检索。


<!-- END ORIGINAL eh-062 -->

<a id="eh-063"></a>
<!-- BEGIN ORIGINAL eh-063 -->
## 1. 当前状态

状态口径：**2026-09-06**（UTC `06:53Z` 采样）。公开榜数值均为带时间的动态快照，不能冒充当前排名或跨时间策略消融。线上 replay 已观察 `module_version=1.32.7`；`ENGINE-1.32.7-MILESTONE-001` 已通过完整 release set，作为当前 main 机制、账本、测试和环境合同的接管节点。

**阶段四已完成，阶段五已进入 `PLAN_READY`**：公开方案审计工具 `tools/audit_open_source.py` 已按 owner/slug 留存源码包与元数据哈希。2026-09-06 批量抓取中，Adaptive Farm、Apex V7、800 paired 成功；Decision Trees、Market Machine、Public State Router、Wheat 因 Kaggle API 连接重置失败，仅保留带时间和命令的失败证据，不能视为源码审计完成。下一张且唯一的 `PLAN_READY` 卡为 `MARKET-TIMING-STAGE5-001`（`PRODUCTION_CANDIDATE`），预注册文件为 `src/agent/experiments/prereg/market_timing_stage5.json`；当前只授权离线市场测量，不授权启用生产 flag 或上传。

**★ 对手池换血警报（2026-09-02 实测，引用外部对照前必读）**：`2026-08-13` 采集的 `top-live.json` 榜首（カワシギ 3244.4）20 天后只剩 **1669.2 / rank 1132**；**旧 top10 全部跌出新 top10，换血 100%**，旧 top10 平均 **−1,293 分**，榜首值 3244.4 → 2891.5。**成因未验证**（全局 BT 重估 / 这些队伍持续产生新对局 / 对手池变强，三者观测相同）——只陈述事实，不断言机制。证据：`replay_catalog/references/leaderboard-2026-09-02.json`。时效规则见 `REPLAY_GOVERNANCE.md §证据新鲜度` 与 `AGENTS.md §Time scope of external evidence`：**榜单与 top-tier 对照有效期 7 天，过期须标 `STALE:<n>d` 并说明结论中哪些部分不依赖它**。引擎事实（定价公式、商店节奏、地价）**不随快照过期**，只随 pin 失效。

压缩/接管必须保留：`main` 是唯一集成真相；实验分支只许 `exp/<os>/<topic>`；teacher-v1 `0745be0` 是归档。`.wt_value_atlas` 停在 `exp/win/market-03`，不是 VALUE-02。

**公开分口径铁律（2026-08-30 定量确认，2026-09-01 复验，禁止违反）**：分数在被挤出 latest-2 时**冻结**（exit 后快照与当前 CLI 值差 0.0）；活跃期内持续漂移且不可拟合——`55931105` 在约 8 小时内 `813.5 → 822.3`（+8.8），而历史观测跨 `-25.6 .. +4.5 分/天`且跨过 0。**不存在可外推的衰减常数**，任何跨 exit 日期的分数校正都是伪造精度。唯一可信比较是**同刻 cohort 中仍处活跃期**的提交。故"challenger 没跑赢 incumbent"这类跨冻结日期的前提**不成立**。

**实验分支记录必须回迁 main**：`exp/win/ship-main-production` 曾完成 prereg→门禁→上传 `55931105`→台账→registry，但全部滞留在未合并分支，导致 `tools/submission_guard.py` 对该 artifact 是**盲区**。已于 2026-09-01 选择性移植修复（台账行、registry 条目、复盘段、`.gitignore`）。按 AGENTS.md 用 transplant，**不要 merge 整个 exp 分支**。

**Seed registry audit（2026-09-04）**：历史 prereg 中有 15 张卡复用
`0–23`（同一 train/validation/holdout 三分段），因此这些卡的结果保留为历史
观测，但不再被视为相互独立的统计证据。`e0_seed_registry.json` 已显式登记该
方法学缺陷，并预留下一张新卡的 train `216–247`、validation `248–279`、
sealed holdout `364–395`；治理分支合入 `main` 前不得使用这些块启动新卡或读取
validation/holdout。

| 项目 | 当前事实 | 证据与边界 |
|---|---|---|
| `main` production | `staged_cap2=true`、`terminal_sweep=true`、`opening_book=false`；三象限上限，wheat 50 / melon 15 / strawberry 34；Hungarian；其余研究层 OFF | `src/agent/params/strategy.json`；`main` 尚未合入 P3 overlay |
| incumbent | `55475353` / `6ad08fe`，可恢复安全锚；`55514254`、`55575310`、`55594768` 是同策略 lineage 的 restore，不是新策略 | `SUBMISSIONS.md` |
| **2026-09-01 challenger（当前）** | `55931105` `ART-SHIP-MAIN-PRODUCTION` = main production 树本身（`staged_cap2` + `terminal_sweep` + Hungarian，无 overlay） | 上传 `2026-09-01 03:46:14Z`。CLI `2026-09-01T15:24:59Z` **822.3**（**活跃**，同日约 `07:20Z` 为 813.5，8h +8.8）。37 局。内容层 v1=`2e2accf6…`、v3=`75f57ccc…` 已复核；旧 `5199b0cd…` 无法复现，标记 `UNVERIFIED_LEGACY`，不作为唯一身份依据 |
| 与 `55931105` 同刻唯一可比 | `55772526` **830.5**（仍活跃） | 差 8.2 < `55931105` 自身 8h 漂移 8.8 → **不可判定**。要真比须再花槽位让两者同窗观测 |
| 已冻结、不可比（禁止用于排序） | `55599729` 914.2、`55475353` 931.4、`55594744` 902.9、`55514254` 899.4、`55604954` 836.6、`55611330` 820.5 | 均已退出 latest-2，分在退出时冻结。冻结分高于活跃分是**早期对手弱**的产物，不是策略优劣证据 |
| latest-2 当前 | `{55931105=822.3, 55772526=830.5}`（活跃）；额度 `numToday=1` `numAllowedNow=4` `numTotal=30` | CLI `2026-09-01T15:24:59Z`；上传前必须实时查询 |
| 生产与线上差异 | **已消除**：`55931105` 就是 main production 树（`opening_book=false`、melon 15 / yarn 18、无 overlay） | 字节等价验证见上；`src/` 内 grep 无 `force_sell`/`dump_shed`/`overlay_lookup` |
| 总体差距（2026-09-02 实测） | 我方 `Hoo Woo` **3452 / 7250 队**，Score **815.5**；榜首 **tetsuya 2891.5**、Crop Dusta 2890.2、RngRng 2863.7 | 约 **3.5 倍**量级差。截止 **2026-09-30 23:59 UTC**，余约 **28 天**。不可把 BT rating 当现金比例；任何当前排名必须实时查询 |
| **收益对照（2026-09-02 新鲜采样）** | 当前 top-tier mean **95,583** / CV **23.9%** / max 137,135（n=44 座位） | 我方 `55931105` mean **81,808**（−14.4%）/ CV **34.7%** / max **135,177**。详见 **§3.6.1**，已替代 `STALE:20d` 的カワシギ对照 |
| 榜单快照时效 | `leaderboard-2026-09-02.json` 有效至 **2026-09-09**；`top-live-2026-09-02.json` 同源 | 过期后重采样；旧快照**不覆盖**（`top-live-2026-08-13.json` 已冻结保留），以便计算换血率 |
| 榜首身份 | **数小时内会变**：2026-09-02 02:59Z 采样为 tetsuya，08:56Z 采样已变为 Crop Dusta 2905.4 | 引用"榜首"必须带采样时刻；跨小时比较无意义 |


<!-- END ORIGINAL eh-063 -->

<a id="eh-064"></a>
<!-- BEGIN ORIGINAL eh-064 -->
## 2. 路线组合看板

**2026-09-06 公开方案补充（本地登记 `07:43:01Z`）**：四份 API 失败源码已由用户提供原始 ipynb，另增加 `destbreso/x-ray-your-agent`；哈希、静态审计和许可证缺口见 `OPEN_SOURCE_COMPARISON.md` 的手动下载补充段。Decision Trees 的“97%”是分支预测准确率，Wheat 是固定轨迹开局买卖调参；都不能据标题升级为环境 oracle 或通用跨日规划。市场阈值出售、未来销售储备与现金 guard 可作为阶段五假设输入，未复现公开胜率、未改变 production。旧 manifest 覆盖缺陷已修复，但丢失日志无法追溯补造；新清单明确区分本地登记时间与未知下载时间。阶段五骨架的 `PLAN_READY` 标注仍须在启动前审计具体对手、数值门槛和计算预算，不能仅凭该状态进入 outcome-bearing runs。

| 路线 | Problem ID | 当前最好证据 | 已排除的具体实现 | 当前状态 | 下一问题 |
|---|---|---|---|---|---|
| 机制与账本 | `MECH-01` | 1.32.7 source/wheel、hinge 价格真源、capability 与差分测试已由 main 里程碑固化 | 旧 1.32.4 town 阶跃、错误 SELL/BUY 假设、跨版本复用 1.32.6 utility | `READY` | 后续机制结论绑定 1.32.7 hash；升级时重新审计差分 |
| 生产与资本 | `ECON-01` | staged 三象限、mixed herd、terminal sweep 构成当前启发式基线 | Q48 coarse posture、Windows capital beam v1/v2、P2/P2B 玩具账本 executor | `OPEN` | 需要 engine-aligned、能维持活农场且显示 oracle gap 的资本模型 |
| 市场博弈 | `MARKET-01`、`OPP-01` | opponent tracker 与引擎 market micros 可用；foundation 单品 WHEAT DP 生成 front-run/withhold 假设。TOP10 近窗同时存在「不砸肥」与「肥 1800–2900」两盆，说明共享市场仍可能有价值，但当前瓶颈是我方达不到那些产能/现金路径 | E7/E8 粗响应、E2.A、E3、Q55 错误 consumer 实现；用 TOP10 切片「关闭市场线」 | `OPEN / PORTFOLIO_FROZEN` | 教师能在引擎里达到 dump 规模库存或证明该规模无 oracle gap 之前，不新开 MARKET/OPP 卡 |
| 路径与调度 | `ROUTE-01`、`ASSIGN-01`、`SCHED-01` | Hungarian 生产可用；foundation 上 BFS=A* 10,010/10,010 | ROUTE-ZONE-001、mission stick、旧 deadline scheduler；foundation 随机 Manhattan gap 不能评价生产 cost | `OPEN` | 建立含障碍、rank、资源、deadline 的 engine-aligned 小任务图 oracle |
| 搜索与 value | `VALUE-01` | P2K 小 option 曾产生可蒸馏标签；foundation atlas runner 可断点续跑 | P2-P2J 多个饥饿/弱教师；P4 宽目录；P5 当前 terminal evaluator；把线上 1s/6.5GiB 当作教师停止条件 | `OPEN / HIGHEST` | `unbounded-offline` 计划编译器 + 引擎反事实，目标打赢公开高分层的可执行对照；高分层只做 Observe 网格 |
| 蒸馏与 ML | `DISTILL-01`、`OPP-01` | D1 teacher/ranking、observable features、table/CART、projection/fallback 与并行 runner 可复用 | replay 动作模仿、day-only/no-op student、best-plan-prefix 状态支持不足、**把高分层当教师** | `OPEN / DEFERRED` | 只有在市场时机卡完成并重新组合评审后，才考虑 production/on-policy residual 卡 |
| 评测外部有效性 | `EVAL-01` | 双座位 cluster、Wilson、CVaR、封印 holdout；`55604954` 全窗口 19W/18L 显示败局主要是对手 SELL/现金更强，我方板面几乎相同 | 8 场 dump 便利样本、只留败局、弱锚点饱和、短期 public score、用 land2 day-6 签名冒充榜首 oracle | `OPEN / CROSS-CUTTING` | 高分层是剪枝/状态网格，不是蒸馏标签；不得用混合场 19/18 当强手层 Wilson |

**2026-09-02 优先级修正（见 §3.6 / §3.7）**：`55931105` 的 34 场公开局显示 win_rate 仅 0.529、CV 34.7%，而我方单局 max 135,177 高于**当时**榜首 114,753、mean 仅差 14.1%。即**产量不是瓶颈，尾部崩溃才是**。§3.7 进一步把机制定位为**外生城镇商店抽取决定的商品日需求 + 生产零响应**，且该条件**可观测、可预测、对手适应度更低**。

> ⚠ 上段中"榜首 114,753 / mean 差 14.1%"取自 `2026-08-13` 快照，**STALE:20d**（见 §1 换血警报）。**不依赖该快照的部分**仍然成立：win_rate 0.529、CV 34.7%、10/34 局收益低于 67,210 刻度、以及 §3.7 的全部机制链条（需求→库存→价格→收入，每步已独立验证）。

**因此下一张 `PRODUCTION_CANDIDATE` 应定位为「需求条件化的生产承诺」，而非产量提升或长周期教师搜索。**

> **2026-09-02 补数据后的目标重定义（见 §3.6.1）**：新鲜 top-tier 对照显示我方
> **max 135,177 ≈ top 137,135**，而 **median 84,940 vs 97,258（−12.7%）**、**min 18,455 vs 47,160**。
> 即**目标不是"抬上限"，而是"抬中位数与下限"**——让更多局稳定落到 95k 的水平，
> 而不是让最好的局更高。这与 §3.7 的"消除尾部崩溃"同一方向，但口径更精确。

三条路径的排队判断（余约 28 天）：

| 路径 | 预估周期 | 依赖长 worker | 是否直接命中已定量瓶颈 | 排队建议 |
|---|---|---:|---|---|
| **需求条件化生产承诺**（§3.7） | 短（天级） | 否 | **是**——直接消除 0 胜 9 负的需求不利局 | **先做** |
| `VALUE-01` / `CARD-ON-POLICY-RESIDUAL-DISTILL` | **24–48 h**（历史经验） | **是** | 否——目标是产量/策略上限，而上限已被证明非瓶颈 | 与上一行并行起 worker，但不阻塞 |
| 继续推产量上限 | 中 | 视实现 | 否——我方上限已超过（当时）榜首 | 降优先 |

**`VALUE-01` 的 `HIGHEST` 标注不再自动延续**，需在下次组合评审与「需求条件化」重新比较。若同时启动长 worker，必须保证它**不占用** `PRODUCTION_CANDIDATE` 的门禁与提交槽位。


<!-- END ORIGINAL eh-064 -->

<a id="eh-065"></a>
<!-- BEGIN ORIGINAL eh-065 -->
## 3. 关键路线结论

### 3.1 生产不是统一运筹模型

当前线上策略是机制事实、手写阶段规则、replay 启发和局部实验晋级的组合。解析账本提供价格、吸收、shed、现金和期限边界，但没有一个可求解的统一优化器生成完整策略。运筹学只适用于 `ASSIGN-01`、`SCHED-01`、`ECON-01` 等局部合同；博弈、预测、value learning 和统计评测分别使用自己的模型与指标。

### 3.2 P3 lookup：真实小增益，不是架构阶跃

`CHAMP-P3-CONFIRM` 在 seeds 1070-1077、1086-1093、1094-1101 三块均相对 production `8W/0L`，mean paired margin 分别约 `+6437/+6209/+7378`。`P3-LOOKUP-PORT-001` 把同一 15-bucket 表接到当时 production：val/holdout 各 96 局对 production/incumbent `STRICTLY_BETTER`，对冻结 P3 `INCONCLUSIVE`（mean paired 0）。上传 `55594744`（2026-08-18 06:59 UTC = 14:59 北京）后 CLI publicScore 曾 **940.9**，同日 18:43 北京为 **902.9**，restore `55594768` 同日约 17:47 北京查询为 **883.5**（更早快照 891.8）。这仍是有限场上改善，不是夺冠阶跃。把 CLI `06:59` 误当北京时间会把等待窗多算约 8 小时。

证据：`2c6ea81`（confirm）、`3db76c2`（port，未合入 `main`）。`55575319` 已被挤出 latest-2。

### 3.3 P5：当前 evaluator 失败，不关闭搜索家族

P5 完成 micro、4-seed probe 和 4-seed calibration，未运行 720 train，后续 splits 未读。三个 terminal score 对未来 margin 的 mean Spearman 约 `-0.025`，因此停止扩大深度是正确的。远端 decision 使用 `NO_ORACLE_GAP` 措辞过强；准确状态是 `PROBE_REJECTED / TERMINAL_EVALUATOR_NOT_PREDICTIVE`。它否定当前状态表示和 terminal evaluator，不否定 engine rollout、beam 或树搜索家族。

证据由 `archive/win/p5-daily-beam` 固定于 `7937c59`。

### 3.4 Foundation oracles v1：基础资产，不是 teacher

- Atlas：1,000 状态、0 crash；pooled 1/2/4/8 日 Spearman `0.80/0.86/0.92/0.94`，但多数 generator 的 macro 几乎不改变终局；真正敏感的 `early_sell` 一日 top-1 仅 `0.569`。不能据此训练 student。
- Market：引擎 BUY/SELL/lockstep/order cap/cash/town/terminal micros 通过。当前 lookup 的 robust/CVaR 只在本步比较并复用 expected continuation，不是真正的全程 robust/CVaR Bellman policy。
- Scheduling：BFS 与 A* 全一致；4,025 个 Hungarian gap 比较的是 rank-scaled production cost 与纯 Manhattan exact cost，不能判 Hungarian 错。当前资产是 path/assignment benchmark，不是跨回合 scheduling oracle。

证据由 `archive/win/foundation-oracles-v1` 固定于 `580fb62`。不整体合入其约 29k 行结果；后续只选择性移植可复现工具、微测和摘要。

### 3.5 高分层是剪枝先验，不是教师

蒸馏学生的闭环上限被教师钉住：以高分层行为当标签，压缩后只会「法乎其中得其下」。高分层 replay 仍有用，但只进入 `MODELING.md` §2.3 的 Observe/Infer 网格与剪枝，不是 Synthesize 的教师。教师搜索预算为 `unbounded-offline`；`actTimeout`/overage/线上 RAM 只约束蒸馏学生。`CARD-TOP-TIER-TEACHER` 把 yarn14 上的 land-reserve/草莓序捆绑当成「榜首教师」，规格错误；smoke `19000–19003` 对冻结 yarn14 为 3W/1L、mean +4270、`INCONCLUSIVE`，land2 中位仍为 day 8。P5 否定的是 heuristic terminal，不否定引擎 rollout / CP-SAT / DP 教师家族。打赢冻结 replay 轨迹仍不是打赢 tetsuya 线上策略。

TOP10 各 8 场公开局（`2026-08-19T01:21:25Z`）分成三条**结果盆**，不是因果、不能当 `behavior_label`：

1. **tetsuya**：land2 day 7、购地现金中位 ~2127、day6 畜 8 / 作物格 13 / 现金 ~831、集中卖约 day 13；小麦+草莓为主，肥料件数 ~266。
2. **高通量肥料盆**（カワシギ、peikopon、Gekkotron、Galaxantic、Ueddy、Celiksoy）：land2 day 6、购地现金紧（~200–670）、day6 畜 6 / 作物格 19、集中卖 day 10；肥料 1800–2900，小麦也高。
3. **中小麦、不砸肥**（ReCurSiON、Tschinkel、Timbs）：land2 day 6，肥料规模接近 tetsuya，小麦介于两盆之间。

`day6 hands=0` 与 `hire≈277` 是计量缺陷（obs 未必带齐 crew；HIRE 是下单次数），不是「顶尖零雇工」。这三条盆**支持剪枝网格**，**不支持**克隆或过夜旋钮搜。Explain 已冻结：第一块付费地引擎价 1000；生产另要 1000 储备所以 land2 常拖到 day 8；tetsuya 8 畜+13 作物与砸盘盆 6+19 都超过单象限 25 格（按 2 格/畜）。肥料卖 266 件账本收入约 19551（末件 47），卖 2000 件约 26552（末件 1）。卖窗 day 10 vs 13 仍是 `empirical_hypothesis`。`MARKET-01` 仍冻结优先级。编译器候选 0 永远是 production continuation。

过夜空转的原因是卡片在前提不成立时整卡停止，而不是机器算力不够。教师 v1 已可断点排队（vs-pass seed0 已跑完）；禁止用旋钮笛卡尔积填夜。墙钟按预期约两倍留量，失败后接下一条已预注册作业。`19100–19199` 仍未读。

### 3.6 差距归因：瓶颈是波动性，不是产量（2026-09-02 定量）

数据源 `replay_catalog/submissions/55931105.json`（35 局，1 自对弈，**34 场公开**）；对照 **`replay_catalog/references/top-live-2026-08-13.json`**（`2026-08-13` 快照，当时榜首 カワシギ BT 3244.4，n=11）。这是**胜率/收益证据**，不是动态 publicScore，因此不受 §1 漂移与冻结口径的限制。

> **引用路径已改为冻结副本**：`sync_top_replays.py` 的输出默认写入 `top-live.json`，重采样会**覆盖**它。本节结论依赖 `2026-08-13` 时点的数据，故该文件已另存为 `top-live-2026-08-13.json` 并改为引用它。**重采样后 `top-live.json` 将代表新时点，不得再用于支撑本节的任何数字。**

> **⚠ 对照基准已过期（STALE:20d）**：カワシギ 在 2026-09-02 实测只剩 **1669.2 / rank 1132**，已非榜首、甚至不在 top 1000；旧 top10 **100% 换血**。右列的"カワシギ"应读作"**2026-08-13 时点的榜首水平**"，不是当前榜首。按 §1 与 `AGENTS.md` 的引用纪律，**本节的 3 条结论中，第 1、3 条只依赖我方自身分布（不依赖该快照），仍然成立；第 2 条的"差 14%"依赖该快照，量级待重采样确认**。当前榜首 tetsuya 需重新采样其公开对局后才能替代此对照。

| 指标 | 我方 `55931105` | カワシギ（**2026-08-13 时点** rank1，现 rank 1132） | 差距 |
|---|---:|---:|---|
| **win_rate** | **0.5294**（18W/16L） | — | 五五开 |
| margin mean | **+1,029（+1.3%）** | — | 几乎持平 |
| reward mean | 81,808 | 95,281 | −14.1%（**量级待重采样确认**） |
| reward median | 84,940 | 94,103 | −9.7%（同上） |
| reward **max** | **135,177** | 114,753 | **+17.8%（我方更高）** |
| reward **min** | **18,455** | 67,210 | **−72.5%**（**阈值 67,210 来自过期快照，见下方注**） |
| **CV** | **34.7%** | 16.4% | **2.1 倍** |
| 象限 | 34 场全部 3 象限 | — | 一致 |

> **关于 `CRASH_FLOOR = 67,210`**：该阈值取自カワシギ 的 `reward_min`。快照过期后，它不再代表"当前榜首的下限"，只能作为**一个固定的绝对收益刻度**使用。§3.7 的崩溃分组用它做切分，因此**"10/34 局跌破 67,210"应理解为"10/34 局收益低于 67,210 这个绝对刻度"**，而不是"10/34 局低于当前榜首下限"。§3.7 的机制结论（需求条件化）**只依赖我方自身分布与该阈值的切分，不依赖该阈值的外部含义**。

#### 3.6.1 用 2026-09-02 新鲜 top-tier 重算（替代过期カワシギ对照）

按 §1 与 `AGENTS.md` 的引用纪律，已用新鲜采样替换 `STALE:20d` 对照。
数据源 `replay_catalog/references/top-live-2026-09-02.json`（`captured_at=2026-09-02T08:56:03Z`，
`--top 3 --episodes-per-team 8`）。工具 `tools/compare_top_tier_rewards.py`，
按 `--min-episode-id 104000000` 过滤（`sync_top_replays.py` 是累计采集，
不过滤会把 8 月的旧 episode 混进来，把 §3.8 的对手漂移偷渡进对照）。

| 指标 | **当前 top-tier**（n=44 座位，9 队） | 我方 `55931105`（34 局） | 我方 `55772526`（同期 19 局） |
|---|---:|---:|---:|
| reward mean | **95,583** | 81,808（**−14.4%**） | 74,297（−22.3%） |
| reward median | 97,258 | 84,940 | 85,273 |
| reward min | 47,160 | **18,455** | 17,385 |
| reward **max** | 137,135 | **135,177** | 107,424 |
| **CV** | **23.9%** | **34.7%** | 36.0% |
| win_rate | — | 0.529 | **0.263** |

**三条修正 + 一条强化（这是本节最重要的部分）**：

1. **修正**：CV 差距是 **1.45 倍**（34.7% / 23.9%），不是旧快照算出的 2.1 倍。
   min 差 **61%**，不是 72.5%。**结论方向不变，幅度下修。**
2. **强化**：我方 **max 135,177 ≈ top-tier max 137,135**。「上限不是瓶颈」
   从"我方超过当年榜首"升级为"**我方上限与当前 top-tier 持平**"。
3. **交叉验证**：mean 差 **−14.4%**，与过期快照算出的 −14.1% **几乎一致**。
   新鲜 top-tier mean **95,583** vs 20 天前榜首カワシギ **95,281**——**只差 0.3%**。
4. **由此得到的新判断**：**收益的"天花板水平"在 20 天里是稳定的，变的是谁能达到它。**
   这 refine 了 §3.8——不是"所有人都变强"，而是 **top 水平稳定、中间层在追赶**：
   我们的对手是随机匹配的中层而非 top-tier，中层变强直接压低我们的 win_rate
   （§3.8 中 `55772526` 从 0.600 → 0.333），而 top-tier 的绝对收益基本不动。

**对目标的量化含义**：我们**不需要超越 95k，只需要稳定达到 95k**。
我方 max 已具备（135k ≈ top 137k），缺的是**中位数**（84,940 vs 97,258，−12.7%）
和**下限**（18,455 vs 47,160）。这与 §3.7「消除尾部崩溃」的路径一致，
**但把目标从"抬上限"重新定义为"抬中位数与下限"**。

**三条结论**：

1. **上限不是瓶颈**：我方 max 135,177 **高于**榜首 114,753。
2. **平均产量不是主要瓶颈**：mean 仅差 14.1%。
3. **尾部崩溃才是瓶颈**：min 差 72.5%，CV 是对方 2.1 倍，**29.4%（10/34）的局跌破 67,210**。

**为什么绝对收益只差 14% 而 BT 分差 3.5 倍**：BT 评分累积的是**击败对手的一致性**，不是赚钱多少。胜率从 0.53 走向 0.65+ 对 BT 分的影响是超线性的。

**反事实量化**：把 10 个低于 67,210 的局抬到 67,210 → mean 81,808 → 87,543（+7.0%），**W/L 18/16 → 22/12，win_rate 0.529 → 0.647（+11.8pp）**。**这不需要提高产量上限，只需要消除尾部崩溃。**

**崩溃局画像**（10/34，其中 8 局为败局）：最差三局为 18,455（seat1，seed 2034371507）、23,106（seat1，1718368123）、28,408（seat0，960506491）。

**关键反直觉发现**：**崩溃率 seat0 为 7/19 = 36.8%，高于 seat1 的 3/15 = 20.0%**。这与"生产一直担心 seat-1 `step` 缺失"的假设**相反**——seat-1 修复是必要的安全改动，但**不是当前崩溃的主因**。seed 无聚集模式，崩溃表现为**状态/对手依赖**而非特定随机种子。

**对路线组合的直接含义**：§2 看板与 §3.5 长期把主攻方向放在**产量**（土地日、herd 规模、crop cap、卖窗、肥料 1800–2900 件）。本归因表明**产量不是瓶颈**（我方单局上限已超过榜首）。**下一张 `PRODUCTION_CANDIDATE` 应定位为「尾部崩溃消除」，而不是「产量提升」**；先诊断那 10 个崩溃局的具体机制（资本链断裂 / 扩张过早 / 市场价格冲击 / 雇工-饲料链断裂 / 终局未清算），再设计**条件化保守回退**把收益下限抬起来。目标口径：CV 34.7% → 约 20%，win_rate 0.529 → 0.65。

**边界**：本归因基于 `55931105` 的 34 场公开局与 `2026-08-13` 的 top-tier 快照，两者**不同窗**。カワシギ n=11 是近窗采样，不能当 BT 真值；top-tier 快照已 20 天，需在下一张卡重新采样。机制诊断见 §3.7。

### 3.7 崩溃机制：外生城镇商店抽取 + 生产零响应（2026-09-02 定量）

数据源同上（34 场公开局）。工具：`tools/diagnose_crash_cohort.py`（逐日双边快照）→ `tools/compare_crash_cohorts.py`（组间对比）→ `tools/diagnose_price_paths.py`（价格/在途库存路径）→ `tools/attribute_price_collapse.py`（供给侧归属）→ `tools/attribute_shop_draw.py`（商店抽取假说）→ `tools/attribute_shop_leverage.py`（可利用性）→ `tools/attribute_shop_forecastability.py`（决策时可见性）。

**第一步：崩溃组与健康组的我方行为逐日相同。** 把 10 个崩溃局（reward < 67,210）与最好的 10 局对比：

| 指标 | 崩溃组 | 健康组 | 比率 |
|---|---:|---:|---:|
| 第二块地解锁日 | day 8 | day 8 | 1.00 |
| 第三块地解锁日 | day 12 | day 12 | 1.00 |
| 峰值作物数 | 55.0 | 56.5 | 0.97 |
| 峰值畜群 | 18 | 18 | 1.00 |
| 峰值雇工 | 12 | 12 | 1.00 |
| 最低现金 | 194 | 190 | 1.02 |
| 终局作物残留 | 27.5 | 28.0 | 0.98 |
| 终局 shed 残留 | 0 | 0 | — |
| **终局银行余额** | **55,741** | **116,359** | **0.48** |

**草莓 day10=0 → day12=23 → day14=34（封顶）、奶牛 day10=8 → day14=10 的逐日中位数在两组完全一致。** 排除全部五个候选假设中的四个：**不是资本链断裂**（最低现金、最坏回撤两组相同）、**不是扩张过早**（扩张日逐日相同）、**不是雇工-饲料链断裂**（雇工数逐日相同）、**不是终局未清算**（终局 shed 残留均为 0）。剩下的只有**市场价格实现**。

**第二步：价格路径解释全部差异，且价格完全由城镇库存决定。** 引擎定价模型（`kaggriculture.py` `market_price`）：

```
price(inv) = base ± amp * f(|inv − I0|)，I0 = 10000，amp = target * base / f(T)
```

独立复算与观测中位价**逐点吻合**（MILK 10067.5→18 / 9930→233；STRAWBERRY 10058.5→8 / 9868.5→216；WOOL 10054.5→28 / 10048→66），无隐藏状态。

| 商品 | base | T（市场深度） | 打到地板所需过剩量 | 崩溃/健康终局价 |
|---|---:|---:|---:|---:|
| MILK | 160 | **122** | **68 单位** | 18 / 232 |
| WOOL | 200 | **105** | 51 单位 | 28 / 64 |
| STRAWBERRY | 120 | **100** | 75 单位 | 8 / 216 |
| MELON | 250 | 300 | 264 单位 | 19 / 70 |
| WHEAT | 25 | 400 | 极深 | 50 / 52（无差异） |

**市场深度与两个农场的总产量同量级**：只需 68 单位牛奶过剩就能把价格打到 −89%。崩溃组与健康组的牛奶城镇库存相差仅 137.5 单位（1.01 倍），价格却差 12.9 倍。

**第三步：崩溃不是生产过剩，是城镇需求缺失。** `BUY_PRODUCT` 只允许 WHEAT/FERTILIZER，牛奶羊毛草莓**只能卖不能买**。唯一的库存出口是 `_town_consume`：

* 每 3 天（day 3/6/9/12/15/18/21/24）用环境 RNG 抽 1 个商店，8 选 1 可重复，共 8 个（`MAX_SHOP_INSTANCES`）
* 每个商店每 4 步（6 次/天）消耗其商品清单，单商品商店消耗 2 单位
* 城镇中心每天消耗 1 单位（除 FERTILIZER）

草莓出现在 4/8 商店类型（BRUNCH_SPOT / ICE_CREAM_SHOP / SMOOTHIE_SHOP / FARMERS_MARKET），牛奶 3/8，羊毛仅 1/8（YARN_STORE）。**实现的日需求因此高度依赖种子**：MILK 1–37、STRAWBERRY 1–43、WOOL 1–37 单位/天。

**第四步：需求与收益强相关，且不对称（可利用）。**

| 商品需求 | r(我方收益) | r(对手收益) | r(paired margin) |
|---|---:|---:|---:|
| STRAWBERRY | **0.686** | 0.359 | **0.412** |
| MILK | 0.479 | 0.324 | 0.199 |
| MILK+WOOL+STRW | **0.705** | 0.587 | 0.162 |

**对手也受益但敏感度明显更低（0.359 vs 0.686）**——这个不对称是全部可利用性的来源。按草莓需求分带：

| 草莓日需求 | n | 我方均值 | 对手均值 | margin | 胜率 |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 56,373 | 67,614 | −11,241 | 0.00 |
| 13 | 4 | 41,586 | 58,717 | −17,131 | **0.00** |
| 19 | 8 | 69,701 | 75,557 | −5,856 | 0.38 |
| 25 | 7 | 82,105 | 79,488 | +2,616 | 0.57 |
| 31 | 8 | 98,149 | 91,434 | +6,715 | **0.75** |
| 37 | 4 | 100,308 | 88,947 | +11,360 | **0.75** |
| 43 | 2 | 119,991 | 97,928 | +22,063 | **1.00** |

**第五步：信息在决策时点已可得（这是可操作性的关键，必须验证否则结论作废）。** 用**决策当时可见的**商店名单重算（非终局名单）：

| 观测日 | 已揭晓商店 | r(收益, 草莓需求) | r(收益, M+W+S) |
|---:|---:|---:|---:|
| day 3 | 1 | 0.516 | 0.594 |
| day 6 | 2 | 0.584 | 0.742 |
| **day 9** | **3** | **0.568** | **0.798** |
| day 12 | 4 | 0.621 | 0.765 |
| day 24（终局） | 8 | 0.686 | 0.705 |

**day 9 的预测力（0.798）高于终局（0.705）**——早期抽中的商店作用时间更长。**不需要等终局**。按 day 12 可见的草莓商店数分带：

| day12 草莓商店数 | n | 我方均值 | 对手均值 | margin | W-L | 胜率 | Wilson 95% |
|---:|---:|---:|---:|---:|:---:|---:|---|
| 0 | 3 | 56,588 | 73,354 | −16,766 | 0-3 | 0.00 | [0.00, 0.56] |
| 1 | 6 | 45,261 | 62,635 | −17,374 | 0-6 | 0.00 | [0.00, 0.39] |
| 2 | 14 | 89,677 | 85,922 | +3,755 | 10-4 | 0.71 | [0.45, 0.88] |
| 3 | 8 | 95,269 | 85,407 | +9,862 | 5-3 | 0.62 | [0.31, 0.86] |
| 4 | 3 | 107,502 | 88,144 | +19,357 | 3-0 | 1.00 | [0.44, 1.00] |

**day 12 草莓商店 ≤1 的 9 局：0 胜 9 负，margin ≈ −17,000**（合并 Wilson [0.00, 0.32]）；**≥2 的 25 局：18 胜 7 负，胜率 0.72**（Wilson [0.53, 0.86]）。两区间**不重叠**。

**第六步：为什么生产代码没有响应（代码层根因）。** 模型是**对的**：`src/agent/ledger/absorption.py` 正确实现了日吸收量，`state_parser.py:331` 暴露 `unlocked_shops()`。但两个吸收感知的消费者都被 `cohort_control` 层把守，而该层在生产是 **`false`**（`strategy.json:74`）：

* `market_planner.py:98` 卖节奏——层 OFF 时直接 early-return
* `planner_day.py:1520` `_cohort_commitment_allowed()` 作物承诺刹车——层 OFF 时死代码

畜群规模 `_animal_target(day) = min(13, 5 + day // 2)`（第 415 行）是**纯天数函数，零需求条件化**。离线网格 `param_grid.py:65` 用的是 `_EXPECTED_SHOPS_AT_CAP`（静态期望）而非实现的抽取。**生产路径对已实现的城镇需求响应为零**，与"两组物理轨迹比率 1.00"完全吻合。

**可操作窗口存在**：草莓承诺发生在 day 10→14（0 → 23 → 34 封顶），而 day 9/12 的商店抽取正好在其之前。**决策点与信息点重合。**

**对路线的含义**：§3.6 说"尾部崩溃是瓶颈、需条件化保守回退"。§3.7 把"条件"具体化为**城镇商店抽取决定的商品日需求**，并证明该条件**可观测、可预测、且对手适应度更低**。下一张 `PRODUCTION_CANDIDATE` 应定位为**需求条件化的生产承诺**（低需求商品减配、高需求商品加配），而非产量提升，也非无条件的保守回退。

**自批判与边界（必读，不得跳过）**：

1. **这是观察性归因，不是干预实验。** 商店抽取是外生的，机制链条（需求→库存→价格→收入）每一步都已独立验证，但"减产草莓"的**收益上界未知**。
2. **r² = 0.50 是"被该变量线性解释的方差比例"，不是"消除它就能减少 50% 方差"。** 后者需要干预实验。
3. **分带样本量小**：day 12 草莓商店 ≤1 仅 n=9，≥2 为 n=25。虽然 Wilson 区间不重叠，但 n=9 仍是小样本。
4. **在同一批 34 局上既发现又评估，无留出集。** 验证必须是 preregistered 干预实验。
5. **不对称性可能不稳定**：`r(对手) = 0.359` 来自当前对手池快照。赛事后期对手更强，可能本身就更适应抽取，我们的不对称优势可能消失。
6. **替代品可能更差**：低草莓需求局，MELON 需求恒为 1（无商店消耗）、WOOL 需求不稳定。**减配草莓未必改善**——这是最需要实验否证的假设。
7. **种子混淆未完全排除**：商店抽取来自环境 RNG，同一 seed 也决定其他外生事件。定价公式的逐点复算排除了价格侧的隐藏状态，但不能排除其他 seed 相关因素对残差的贡献。
8. **在机制诊断之外未改动任何生产参数。** 本轮新增文件全部位于 `tools/` 与 `replay_catalog/references/`。

#### 3.7.1 按需求分带与新鲜 top-tier 对位（2026-09-02，任务边界的精确锁定）

把 §3.7 的草莓需求分带，与 §3.6.1 新鲜 top-tier mean **95,583** 对位：

| 草莓日需求 | n | 我方 mean | **vs top-tier** | 对手 mean | margin | 胜率 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 56,373 | **−41.0%** | 67,614 | −11,241 | 0.00 |
| 13 | 4 | 41,586 | **−56.5%** | 58,717 | −17,131 | **0.00** |
| 19 | 8 | 69,701 | −27.1% | 75,557 | −5,856 | 0.38 |
| 25 | 7 | 82,105 | −14.1% | 79,488 | +2,616 | 0.57 |
| 31 | 8 | 98,149 | **+2.7%** | 91,434 | +6,715 | 0.75 |
| 37 | 4 | 100,308 | **+4.9%** | 88,947 | +11,360 | 0.75 |
| 43 | 2 | 119,991 | **+25.5%** | 97,928 | +22,063 | 1.00 |

**汇总**：
- **高需求（≥31，n=14）：我方 mean 101,886 —— 超过 top-tier 6.6%**
- **低需求（≤13，n=5）：我方 mean 44,543 —— 落后 top-tier 53.4%**

**这是本轮任务边界的精确锁定**：**在需求有利的局，我方产出已达到并超过当前 top-tier
水平；全部差距集中在需求不利的局。** 它与 §3.6.1「目标 = 抬中位数与下限，不抬上限」
完全吻合，并把 §3.7 从"一个有希望的假设"提升为"**唯一直接命中缺口的路径**"。

**反事实上界**（把低于阈值的局抬到该阈值；**假设抬升无代价，故为上界**）：

| floor | 抬升局数 | mean | vs top-tier | W-L | win_rate |
|---:|---:|---:|---:|:---:|---:|
| 当前 | — | 81,808 | **−14.4%** | 18-16 | 0.529 |
| 67,210 | 10 | 87,543 | −8.4% | 22-12 | 0.647 |
| 75,000 | 13 | 90,314 | −5.5% | 26-8 | 0.765 |
| 97,258（top 中位数） | 25 | 102,198 | +6.9% | 30-4 | 0.882 |

越高越不现实（floor=97,258 需抬 25 局，等于要求策略整体升级）。
**合理目标区间是 floor 67,210–75,000**（抬 10–13 局）。

**边界**：
- 反事实是**横截面上界**，**不含** §3.8 的对手池持续侵蚀——实际达成会低于表中数值。
- 低需求带 n=5、高需求带 n=14，均为小样本；显著性来自**单调趋势**而非单点。
- **抬升不是免费的**：§6 边界 6（替代品 MELON/WOOL 可能更差）未否证前，
  不能假定抬升可行。这些数字定义的是**机会规模**，不是**承诺**。

### 3.8 第二个机制：静态策略会被对手池持续侵蚀（2026-09-02 定量）

数据源：`replay_catalog/submissions/55772526.json`（我方 `55772526`，122 场公开）与
`55931105.json`（34 场公开）。工具：`tools/compare_same_window_cohorts.py`。

`episode_id` 全局递增，可作时序代理。把 `55772526` 的 122 局按 id 等分为 8 段：

| episode id 段 | n | W-L | win_rate | 我方 mean | margin |
|---|---:|:---:|---:|---:|---:|
| 99318006..99350152 | 15 | 9-6 | **0.600** | 91,819 | **+11,409** |
| 99352430..99516628 | 15 | 8-7 | 0.533 | 94,518 | +5,983 |
| 99532569..100052537 | 15 | 8-7 | 0.533 | 89,477 | −1,100 |
| 100095897..101026464 | 15 | 6-9 | 0.400 | 83,238 | −4,535 |
| 101165556..102165458 | 15 | 7-8 | 0.467 | 85,552 | +734 |
| 102226072..103102815 | 15 | 5-10 | 0.333 | 91,420 | −7,338 |
| 103105106..104147516 | 15 | 7-8 | 0.467 | 83,700 | −3,236 |
| 104236808..104705094 | 15 | 5-10 | **0.333** | 78,510 | **−13,458** |

**同一份代码、同一个 agent，win_rate 从 0.600 单调衰减到 0.333，margin 从
+11,409 衰减到 −13,458。** 我方 mean 同步下降（91,819 → 78,510）。

**这不是评分口径问题，是行为退化**：胜负与绝对收益双双下降，说明**对手的收益在上升**。
它定量证实了贯穿本项目的前提——「历史提交最高分不代表模型最优，提交作品会随着对手
实力增强而比分下降」——而且首次把这句话从**分数**层面落到**胜率/收益**层面。

**三条直接推论（都会改变路线判断，必读）**：

1. **"win_rate 0.529 → 0.65"是移动的靶子。** 即使我们一行代码不改，对手池变强也会
   持续压低胜率。任何绝对胜率目标都必须绑定观测时点，否则会被时间效应吞掉。
2. **§3.6 的"波动性瓶颈"需要加时间维度。** 注意 `55772526` 的 **CV 29.9% 低于**
   `55931105` 的 34.7%，但它的 **win_rate 0.451 反而更低**——因为它的对手更强。
   即：**波动小不等于赢得多；对手水平才是 margin 的主项。** §3.7 的机制（商店需求）
   是**同窗横截面**归因，不受此影响，仍然成立；但"消除尾部就能把胜率抬到 0.65"
   这个**跨时**推断不成立。
3. **同窗对照目前不可得。** `55772526` 落在 `55931105` 的 id 窗口
   （104491953..104565024）内只有 **2 局**，同窗比较 n=2，Wilson [0.09, 0.91]，
   **不可判定**。要真做同窗对照必须再花提交槽位让两者在同一窗口被观测。

**与 §3.7 的关系**：两个机制**独立且叠加**。§3.7 是同窗横截面（同一时点上，因外生
需求不同导致部分局崩溃）；§3.8 是纵向时间趋势（同一策略，因对手变强而整体下滑）。
**§3.7 可以被干预实验改变，§3.8 不能**——后者只能通过"比对手适应得更快"来相对缓解。

**边界**：
- 8 个分带每段仅 n=15，单段置信区间很宽；显著性来自**单调趋势**而非单点比较。
- `episode_id` 是时序代理，不是精确时间戳（catalog 无 `created_at`）。若引擎对局
  有并行分配，代理可能失真——但 122 局的单调趋势很难用分配噪声解释。
- 未验证对手池变强的**成因**（新队伍涌入 / 存量队伍改进 / 匹配机制变化）。


<!-- END ORIGINAL eh-065 -->

<a id="eh-066"></a>
<!-- BEGIN ORIGINAL eh-066 -->
## 4. 当前研究卡片

卡片状态遵循 `PROBLEM_MAP.md`：`DRAFT -> PLAN_READY -> RUNNING -> DECIDED -> ARCHIVED`，也可为 `BLOCKED`。任何目标模式结束后必须重新比较路线瓶颈，只留下一个最高优先级 `PLAN_READY` 卡片；不得因上一轮做过某路线便自动延续。

每张卡片必须包含以下组合治理字段：

- **class**：`FOUNDATION` 只建立可复用机制/工具；`DIAGNOSTIC` 只判别假设、数据或评测；`PRODUCTION_CANDIDATE` 必须包含从实现、闭环消融到 release gate 的明确路径。
- **submission_capable**：只有 `PRODUCTION_CANDIDATE` 可为 `yes`；`yes` 仍不替代严格配对、安全、性能、打包和 latest-two 门禁。
- **distance_to_upload**：列出上传前仍需完成的具名阶段数量和名称；若依赖尚未成立，写 `BLOCKED: <dependency>`，不得用主观百分比。

一条 `exp/<os>/<topic>` 分支只能执行一张卡片。卡片内部可以有预注册的分阶段停止门，但卡片一旦 `DECIDED`，当前分支和目标执行必须停止；下一张卡只能经重新比较组合后在新分支启动。连续两张已决卡若均为 `FOUNDATION`/`DIAGNOSTIC`，不得自动把第三张非生产卡设为 `PLAN_READY`；下一步只能是 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT`，或明确请求组合/合成审批。非生产卡不得因某项离线门通过而自动接生产、进入 release gate 或上传。

**`CARD-YARN-HERD14` 公开窗已审：886.2，19W/16L，未过 melon12/dump，不轮换。`CARD-TOP-TIER-TEACHER` 为 `DECIDED_REJECT`。`CARD-ORACLE-ABOVE-FRONTIER` 为 `BLOCKED_EVALUATOR_REPAIR`。**

**蒸馏仍未授权**：`CARD-ON-POLICY-RESIDUAL-DISTILL` 未过 state-support gate，任何教师标签不得进 production。

**`CARD-SHIP-MAIN-PRODUCTION` 为 `DECIDED_ACCEPT`，已于 2026-09-01 上传 `55931105`，占住 latest-2 候选槽（详见下方卡片）。** 该卡的性质是「把 main production 树本身送上线并验证可恢复」，**不是**新策略增量、**不是**蒸馏产物、**不是**对 incumbent 的线上超越证明。

Replay 存取：submission catalog / raw 必须保留 API 窗口内全部公开局（含胜局与自对弈标记）。禁止只存败局。解剖可以先看败局和高分层，但必须用胜局当对照。开环 replay 不是反事实价值。高分层统计只允许进入搜索剪枝/网格，不允许当作教师或 student 标签。

### CARD-SHIP-MAIN-PRODUCTION Ship main production tree as recoverable challenger

- **状态**：`DECIDED_ACCEPT`（2026-09-01）。分支 `exp/win/ship-main-production`，base `origin/main@dfc2aa1`；prereg `29c12c2`、experiment `4010e04`、record `e5f041d`；tag `sub/2026-09-01-ship-main-55931105`。结构化决定见该分支的 `src/agent/experiments/results/ship_main_production/decision.json`。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：已完成（0）。
- **动机**：`55772526` 是 artifact 不可恢复的 repaired-yarn14，`55611330` 已被挤出 latest-2。latest-2 需要一个**从 main 可重建、座位正确、通过完整 release 门禁**的槽位，避免终评时 latest-2 里只有不可恢复或已冻结的包。
- **唯一行为变化**：提交当时 `origin/main` 的 production 树本身（1.32.7 + seat-1 `step` 修复 + `staged_cap2` + `terminal_sweep` + Hungarian + `opening_book=false`）。**无** overlay / melon12 / yarn14。**不是** `6ad08fe` restore。
- **本地证据**：`SHIP-MAIN-PRODUCTION-001`，seeds `20000–20035` vs 冻结 incumbent `6ad08fe`。smoke 4/4（Wilson [0.510, 1.000]，mean +4767）；validation 16/16（Wilson [0.806, 1.000]，mean +7195）；holdout 14/16（败 cluster `20025`/`20033`）Wilson [0.640, 0.965]，mean +4993，CVaR10 cand 56356.75 ≥ opp 54291.75；0 crash。release：default 543 / release 64 / boundary OK / smoke720 `[151593, 3000]`。`submission_guard` `allowed: true new challenger`。
- **字节等价（2026-09-04 hash governance 复验，重要）**：对 main `dfc2aa1` 的干净树重建，v1=`2e2accf6…`、v3=`75f57ccc…`；旧记录 `5199b0cd…` 在干净树与工作树均无法复现，已在 registry 标记 `UNVERIFIED_LEGACY`。→ **main 工作树与线上 `55931105` 的内容层等价得到 v1/v3 支持；旧 hash 不再作为唯一判据。**
- **线上证据**：上传 `2026-09-01 03:46:14Z`；CLI `2026-09-01T15:24:59Z` publicScore **822.3**（活跃，8h 内 +8.8）；37 局。公开窗已过。
- **`forbidden_claims`（禁止写成别的结论）**：① 没打赢 yarn14 `55611330`；② 没打赢 tetsuya 或任何 leaderboard leader；③ **没**在本 file-agent harness 里证明 seat-1 塌到约 3000 的崩溃。
- **结论与边界**：目标是**可恢复性 + 门禁合规**，不是线上分数超越。公开分因活跃漂移与冻结口径**无法与任何历史包排序**；同刻唯一可比 `55772526` 差 8.2 分 < 自身 8h 漂移 8.8 → 不可判定。要真比须再花槽位让两者同窗观测。

### CARD-DEMAND-CONDITIONED-STRAWBERRY Condition the strawberry target on the day 9 town draw

- **状态**：`DECIDED_REJECT_TRAIN_GATE`（2026-09-03 运行完成；train gate 未过，已关闭）。`exp/win/demand-conditioned-strawberry` 分支已执行，不得重跑、不得调阈值、不得读 validation/holdout。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：train gate → validation → sealed holdout → EVAL-01 → release/package/guard。
- **动机（§3.7.1）**：按草莓日需求分带与新鲜 top-tier mean 95,583 对位后，**高需求局（≥31，n=14）我方 101,886 已超过 top 6.6%；低需求局（≤13，n=5）只有 44,543，落后 53.4%**。**全部差距集中在需求不利的局**，与 §3.6.1「抬中位数与下限，不抬上限」完全吻合。
- **唯一行为变化**：把 staged 路径的草莓目标从常数 34 改为 **day 9 可见草莓商店数的函数**。**不**改其他作物 cap、土地/畜群逻辑、市场卖节奏、路由或调度。低信号分支释放的 tiles **留空不补种**（保持单一变量；"转给 WHEAT"属第二变量，需独立 prereg）。
- **prereg**：`src/agent/experiments/prereg/demand_conditioned_strawberry.json`（commit `2368850`，**先于任何实现**）。参数：`decision_day=9`、`low_signal_max=1`、arm `control 34 / A 17 / B 8`、高信号一律 34；门禁 train seeds 0–7 → validation 8–15 → holdout 16–23。
- **干预窗口已验证（开卡前提）**：草莓株数 day 6–10 全为 **0**，day 11=8、day 12=23、day 13=34。→ **day 9 决策可干预 100% 的草莓投入**，且 day 9 是预测力最强的点（r=0.798 > 终局 0.705）。**决策点与信息点重合。**
- **信号来源**：`observation.town.unlocked_shops`，已由 `state_parser.py:331` 的 `unlocked_shops()` 暴露；吸收模型 `src/agent/ledger/absorption.py` 经独立复算验证正确。**当前生产对它的响应为零**——两个吸收感知消费者都被 `cohort_control` 把守，而该层为 `false`（`strategy.json:74`）。
- **门禁**：`cluster_unit` = 一个 seed 合并双座位；`STRICTLY_BETTER` 仅当 Wilson 95% 下界 > 0.5、candidate 的 mean 与 min 均不低于匹配对照、且零 crash/非法动作。validation 只在 train 通过后读一次，holdout 只在 validation 通过后读一次，否则保持封印。此卡已在 train 处关闭。
- **结果报告要求**：**必须按 day 9 实际草莓商店数分层报告，只报 pooled 不可接受**——假设本身是条件化的，pooled 结果会掩盖信号。
- **`forbidden_claims`（失败时禁止改写为别的结论）**：① 不得把"低信号子组改善"说成"整体策略变强"；② 不得把 pooled mean 下降重新解释为"部分成功"——那是 §3.7 边界 6「替代品更差」被证实，须报 `WORSE` 并关闭；③ 不得与任何**不同时期**观测的胜率比较（§3.8 对手池侵蚀，胜率是移动靶子）；④ 不得把本卡结果当成"商店抽取机制已被因果证明"——仅当预注册干预成功才构成干预证据。
- **结论与边界**：train gate 失败，低信号分支未形成可晋级改进。`RESEARCH.md` 不再保留该卡的 `PLAN_READY` 状态；后续若要复启，必须重新组合评审并另起新卡。

### CARD-ENGINE-1.32.7-MILESTONE Repository engine authority migration

- **状态**：`DECIDED_ACCEPT_FOUNDATION`。分支 `exp/win/engine-1.32.7-milestone`，base `origin/main@88f6c84`。prereg `86b3855`，implementation `d604e93`；结构化决定见 `src/agent/experiments/results/engine_1_32_7_milestone/decision.json`。这是引擎升级 FOUNDATION，不是策略实验。
- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`not applicable`。
- **Problem**：`MECH-01`、`ECON-01`、`VALUE-01`、`DISTILL-01`。协议见 `src/agent/experiments/prereg/engine_1_32_7_milestone.json`。
- **假设**：将价格真源、差分测试、解析经济模型、环境 bootstrap 和证据版本边界统一绑定到线上已观察并审计的 1.32.7，可消除跨版本假绿，同时保留 1.32.6 作为历史复现环境。
- **影响边界**：源码逐字节差分只发现 CARROT/TOMATO/EGG 稀缺侧新增 hinge 及 `_shape(..., T)` 接线；其余引擎行为和所有过剩销售侧曲线不变。动态价格/采购/teacher utility 需重算；base-price 筛选锚点和未变机制不整体推倒。
- **交付与通过线**：engine contract、1.32.7 price oracle、官方差分/版本 hash/hinge anchors、`.venv` 当前默认与历史环境约定、文档重算边界、完整 release set；全部通过后才允许快进 `origin/main` 并创建 `baseline/kaggriculture-1.32.7`。
- **验收**：focused `76 passed`；默认 `562 passed`；release `39 passed`；boundary、smoke720、seed 26000 双座位、package 全绿。degrade 改为同候选 normal-vs-bypass 差分，production reward fingerprint 独立为 release-only canary。
- **禁止**：本卡不改 production strategy flags，不授权 student/teacher 晋级，不读取 holdout，不上传 Kaggle，不删除历史证据。

### CARD-HIGH-CAPACITY-STATE-DISTILL-V2 Best-plan-prefix student feasibility

- **状态**：`ARCHIVED / DECIDED_REJECT_DEVELOPMENT_FEASIBILITY`。证据由 `archive/win/high-capacity-state-distill-v2` 固定；正式 teacher、train、validation、holdout、EVAL-01、package、upload 均未运行/读取。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`no`；**distance_to_upload**：`BLOCKED: tested implementation rejected`。
- **结论**：1.32.6 partial rows 上 table 近记忆但闭环 fallback 约 0.992、action-change 约 0.00035；CART 在 1.32.7 development seeds 对 production mean margin `-24205.875`，四个 cluster 全负。根因是 teacher-best trajectory 与 production/student-reachable state distribution 不匹配。确定不运行同 pipeline 的约 30 小时 teacher；不拒绝蒸馏、tree/table 或可复用工具。

### CARD-ON-POLICY-RESIDUAL-DISTILL Production-supported residual student

- **状态**：`HELD`（**不再是唯一下一卡** —— 2026-09-03 组合评审改由 `CARD-DEMAND-CONDITIONED-STRAWBERRY` 承接）。按 `AGENTS.md` 第 119 行，下一张卡必须解决**当前**瓶颈且不得因连续性继承上一条 lane；§3.6/§3.7/§3.7.1 已把瓶颈定量为「外生城镇需求 + 生产零响应」，本卡（teacher 蒸馏提策略质量）不直接命中。恢复本卡需重新走组合评审。若日后重启，仍必须从最新 fetched `origin/main` 新建分支，不能续做已决 CARD-002。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：development state-support gate -> teacher/train -> validation -> sealed holdout -> EVAL-01 -> release/package/guard。
- **唯一设计变化**：label state generator 从 teacher-best-only 改为 production roll-in + bounded on-policy/intervention mixture；feature、official-engine utility/rank/regret、projection/fallback、checkpoint v2 与 runner 冻结复用。
- **解锁条件**：1.32.7 main milestone 已完成。先用未封存 development seeds 证明 state-support overlap、非 no-op action-change、fallback 和正向闭环信号，才允许请求长 teacher 的 workers。
- **⚠ 2026-09-02 状态复核（三处冲突，起长 worker 前必读）**：
  1. **"唯一下一卡"的标注已过期。** 该标注产生于 §3.6/§3.7 之前。按 `AGENTS.md` 第 119 行「下一张卡必须解决**当前**瓶颈，不得因连续性继承上一条 lane」，而 §3.6/§3.7 已把当前瓶颈定量为**外生城镇商店需求 + 生产零响应**——本卡（teacher 蒸馏提策略质量）**不直接命中**该瓶颈。**须在下次组合评审重新裁定，不得自动继承 `PLAN_READY`。**
  2. **解锁条件本身尚未满足。** 卡片明文要求"**先**用未封存 development seeds 证明 state-support overlap / 非 no-op action-change / fallback / 正向闭环信号，**才**允许请求长 teacher 的 workers"。该 development-seed 可行性门禁**尚未执行**。未通过就起 24–48 h 长 worker 属违反本卡 prereg。
  3. **成本与收益不匹配已确认部分。** 24–48 h 长 worker 在 28 天预算中占 2–7%，绝对成本可接受；但 §3.6 已证明**产量不是瓶颈**（我方单局 max 超过当时榜首），而 teacher 蒸馏优化的主要是产量/策略上限。
- **建议顺序**（待组合评审确认）：① 先跑**小时级**的 development-seed 可行性门禁（卡片自己的前置要求，也是判断是否值得投 24–48 h 的唯一依据）；② 优先推 §3.7 的「需求条件化生产承诺」（天级，直接命中已定量瓶颈，不需长 worker）；③ ①② 有结果后再裁定是否为蒸馏卡投长 worker。**长 worker 不得占用门禁与提交槽位。**

### CARD-ORACLE-ABOVE-FRONTIER Unbounded-offline teacher vs public frontier

- **状态**：`BLOCKED_EVALUATOR_REPAIR`。旧 frontier/top-live Falsify 电池使用了错误 replay row 与非确定 seed fallback，统一标为 `INVALID_REPLAY`，不得授权晋级；详见 `src/agent/experiments/results/stage2_replay_invalidation.json`。原电池 8 个 raw episode 当前不在本地，禁止用当前 top-live 池替代原 prereg，因此重跑在恢复原始审计数据前阻塞。Explain 与 vs-pass 过程记录保留；19100 未读。禁止蒸馏/打包。
- **证据（Observe 2026-08-19T01:21:25Z）**：CLI TOP10 各 8 场最近公开局。三条结果盆见 §3.5。tetsuya 该窗 8/8、カワシギ 0/8 是近窗采样，不是 BT。yarn14 对 tetsuya 开环 8 局 **2W/6L mean −17438**。strategy.json 网格（land_day7/min_herd4/max_paid3）未超过 yarn14。禁止把开环 2/8 写成击败 leaderboard leader。产物：`.wt_oracle_frontier/src/agent/experiments/results/oracle_above_frontier/`（`observe_multislice.json`、`infer_grid.json`）。
- **class**：`PRODUCTION_CANDIDATE`（教师未过 Falsify 前禁止蒸馏与上传）
- **submission_capable**：`yes`（当前视为 `no`，直到 Falsify 过门）
- **distance_to_upload**：`BLOCKED` 直到 Observe → Infer → Explain → Synthesize → Falsify 全过；其后仍须 DISTILL 学生过 `online-budget` 与 `EVAL-01`。本阶段不上传。
- **Problem**：`VALUE-01`、`DISTILL-01`、`EVAL-01`。协议真源 `MODELING.md` §2.3、§5.1、§8.4、§8.5、附录 D.1。
- **首问**：在不施加 `actTimeout`、overage 或线上 RAM 的前提下，如何让离线教师打赢当前公开高分层的可执行对照。模型内收益、900 带旋钮、imitation fidelity、蒸馏时限一律后置。
- **假设**：`unbounded-offline` 计划编译器（CP-SAT/MILP/日界 DP/时间扩展网络 + 官方引擎反事实，production continuation 永在候选集）能产生独立 oracle gap；高分层全窗口事件只生成 option 网格与剪枝先验（Observe/Infer），不得作为 `behavior_label`。
- **分阶段（禁止跨级）**：
  1. **Observe**：同步当前 CLI **TOP 10** 的公开 replay（每队含胜局与败局，禁止只留败局或只看第一名）。用 `tools/phase_profile.py` 提取 land/herd/crew/SELL/作物事件。现 `replay_catalog/references/top-live.json` 仍以 2026-08-13 カワシギ 为主、缺 tetsuya，必须先补。开环相关只生成候选，不是教师。
  2. **Infer**：由变点提出有限 option 网格（土地日、herd、crop cap、hand、卖窗），含独立 exploration 格（少动物高作物、不同扩地日、四象限）。七段阶段名只是假设。
  3. **Explain**：每条网格边用引擎/账本解释，否则标 `empirical_hypothesis`，不得进 Synthesize。
  4. **Synthesize**：在冻结网格上跑 `unbounded-offline` 教师。打分必须是引擎 rollout 或引擎差分，禁止 P5 terminal、禁止 BC。必须可断点。RSS/时限不是停止条件。新分支 `exp/win/oracle-above-frontier` 从当时最新 `origin/main` 起；禁止在 `exp/win/top-tier-teacher` 续做。
  5. **Falsify**：双座位 paired。0 crash/illegal。主压力：冻结高分层 replay-agent 电池（必要负例：打不赢轨迹则教师弱；打赢轨迹仍不得写成击败其线上策略）。次对照：冻结 yarn14，只证明离开 900 带近亲。晋级「frontier oracle gap」需要教师对 replay-top 电池 **非 WORSE** 且 mean margin `>0`，并在独立 seed 上对 yarn14 非 WORSE；仍须写明「非 live tetsuya 策略」。胜率提升与绝对余额分开报。
- **输入/输出**：Observe 输出事件目录；Infer/Explain 输出带 provenance 的 option 网格；Synthesize 输出离线 `agent()` 教师；Falsify 输出 paired JSON。
- **代码范围**：`tools/` 离线编译器与评测；教师 dist 不得改 `main` production 默认。
- **数据边界**：Observe 用 catalog/API，不消耗闭环 seed。Synthesize/Falsify 未读 `19100–19199`。禁止复用 `13000/14700/16600/17000/18000/19000–19003`。`19004–19099` 仍封印。
- **正确性 oracle**：引擎 pin 与仓库现行 hash 一致；教师相对 production 的 unique 是搜索出的计划，不是手拧 cap；网格文件哈希进入结果。
- **主指标**：paired W/D/L 与 mean game-margin vs replay-top 电池与 vs yarn14。Wilson 不单独晋级。
- **通过线**：Observe 未交付则不得 Infer。Explain 未冻结则不得 Synthesize。Falsify 未过则不得蒸馏。蒸馏前再开学生门：学生必须 `online-budget` 且 holdout 相对 yarn14 `STRICTLY_BETTER`，且不得把高分层当标签。
- **上传门**：学生 Falsify 通过之前永不 package。yarn14 2h 窗与公开分不构成本卡上传理由。
- **预算**：Observe/Infer/Explain 为目录与账本。Explain 已冻结。Synthesize/Falsify 为 `unbounded-offline`；第一版教师 `tools/engine_plan_teacher.py` 必须含 production continuation。vs-pass seed 0 是编译器冒烟，不消耗 `19100–19199`。有断点后墙钟按预期约两倍留量并预注册失败后继作业。
- **停止条件**：跨级、把高分层当教师、用 P5 terminal 打分、用线上时限裁剪教师、crash、或把打赢 replay 轨迹写成击败 live leader。
- **交付**：本卡一个 campaign；Observe 产物必须先入库再授权下一阶段。
- **禁止**：CART/GBDT 先于教师；opening_book 当教师；再拧 melon/yarn 后上传。

### CARD-TOP-TIER-TEACHER Closed-loop top-skeleton teacher vs live 900-band

- **状态**：`DECIDED_REJECT`（规格错误：把高分层骨架当教师；smoke 亦未过板面门）。分支 `exp/win/top-tier-teacher`，工作区 `.wt_top_tier_teacher`。不得续做、不得 validation/holdout、不得蒸馏、不得打包。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: rejected`
- **证据**：`.wt_top_tier_teacher/src/agent/experiments/results/top_tier_teacher/summary_smoke.json`。seeds `19000–19003` vs 冻结 yarn14：3W/1L，mean paired margin **+4270**，`INCONCLUSIVE`（非 WORSE）；land2 四 cluster 均为 day **8**，`n_le6=0`。`sell_mean=0` 视为计量缺陷，不作结论。
- **Problem**：`ECON-01`、`VALUE-01`、`DISTILL-01`、`EVAL-01`。
- **拒绝原因**：即使后来把 land2 调到 day 6，教师仍至多是高分层的有损仿制品，压缩后低于 frontier。smoke 还表明「只改 reserve+草莓序」并不能把 yarn14 体推到教师 day-6 节奏；day 8 仍被 `first_land_min_herd` 与现金路径钉住。`19004–19099` 未读，保持封印（`19000–19003` 已污染，下卡不得复用）。
- **对照**：冻结 yarn14。
- **禁止**：在本分支改搜索教师；把 3/4 vs yarn14 写成榜首 oracle gap。

### CARD-YARN-HERD14 Cap yarn-branch herd 18→14 vs live dump

- **状态**：`DECIDED_ACCEPT`（已上传 `55611330`；公开审未过 melon12/dump；未合入 `main`）。分支 `exp/win/yarn-herd14`，工作区 `.wt_yarn_herd14`。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`0`；已上传。公开窗已过：CLI **886.2**，catalog 35 公开 **19W/16L**，land2 仍 day 8/9。不构成下一 challenger。
- **证据**：`.wt_yarn_herd14/src/agent/experiments/results/yarn_herd14/summary_{smoke,validation,holdout}.json`。holdout vs dump **15/16** SB mean **+5627**；CVaR10 52388≥44215。canonical `32e9224c…`，fingerprint `9944b577…`。`main` 的 `yarn_branch_animals` 仍为 18。公开 catalog `replay_catalog/submissions/55611330.json`。
- **Problem**：`ECON-01`、`EVAL-01`。
- **假设**：混合场 19/18 不能用 dump 三场 day-8 单象限板解释。`55604954` 全窗口我方 37 场均 `max_quadrants=3`、land2 仅 day 8/9；我方 SELL mean 胜 110.4 / 负 106.2，峰值畜 16.8 / 17.2。败局对手终局现金 mean 108489、SELL 375.7、峰值畜 13.7；胜局对手 78686 / 221.3 / 13.8。`replay_catalog/references/top-live.json` 中カワシギ样本 land2 day 6、峰值畜 14、SELL 441。生产缺口是中后盘 yarn 支线把畜推到 18、挤占周转，而不是再叠 opening_book / 2c2s / staged-bind 捆绑。
- **唯一变化**：在冻结 melon12 包（P3-port + always dump_shed + `melon_early_cap=12`，即 `55604954` 本体）上，仅将 `staged_cap2.yarn_branch_animals` 18→14。不改 `first_land_day`、现金 reserve、`plant_priority` 接线、`opening_book`、herd freeze-until-land。
- **对照**：主对照冻结 `55599729`（当前 live dump）。次对照冻结 `55604954` 本体（证明 14 相对 18 有配对增益）。禁止只打 `main` production（无 overlay、melon 15）。
- **输入/输出**：日界 `YARN_STORE` 支线畜目标 14；输出可执行 `animal_target` 与 schema-valid 动作。
- **代码范围**：`src/agent/params/strategy.json` 的 `yarn_branch_animals`（及实验覆盖）；新分支 `exp/win/yarn-herd14` 从最新 `origin/main` 起，再移植 melon12 冻结本体。不得在已决的 `exp/win/melon12-prereg` / `overlay-window` / `ledger-herd` 上续做。
- **数据边界**：未读 seed `18000–18035`；smoke 4、val 16、holdout 16；双座位 cluster。禁止复用 `14700`、`16600`、`17000`、`13000` 块。
- **正确性 oracle**：0 crash/illegal；无 `YARN_STORE` 的 cow 支线保持 `cow_branch_animals=14`；候选相对 melon12 冻结包的 unique 仅为该整数。
- **主指标**：双座位 paired W/D/L 与 mean game-margin vs `55599729`；兼报 vs `55604954`。Wilson 不得单独晋级。
- **通过线**：smoke vs dump 4 cluster 非 `WORSE` 且 0 crash 才读 validation。validation vs dump `>=13/16` 且 mean margin `>0` 才读 holdout。holdout 同门且 CVaR10 终局现金不低于 dump 对照。任一对 `55604954` 本体为 `WORSE` 则 `INCONCLUSIVE`，不上传。不得用公开 19/18 或 8 场 dump 样本当本卡门。
- **预算**：每 split 最多按 prereg 固定矩阵（16 seed × 2 seat × 对照数）；p99 与 overage 不超过现行 production 门；RSS 75% 停扩。
- **停止条件**：smoke `WORSE`、validation 不足 13/16、holdout 回退、非法动作、或发现实现不是唯一变化。
- **交付**：一个 `experiment(...)` 含 prereg+实现+结果+decision；更新本卡与 `EXPERIMENT_HISTORY.md`。通过才考虑 release/package；不自动上传。
- **禁止**：CART/GBDT；只下载/只分析败局当门；把 LEDGER-HERD（开局冻 1c4s）或 STAGED-BIND 捆绑当作本卡；在本分支再改 land cash / plant_priority。
- **与三把锁的关系**：dump 便利样本的「day-8 单象限」已被 melon12 全窗口证伪。仍可能相关的是畜群占格（本卡）以及 `buy_land_target>1` 才消费草莓 `plant_priority`（本卡不做，失败后再单独立项）。现金 reserve 导致 land2 晚于教师 day 6 是第三条候选，同样必须单独卡、未读 seed。

### CARD-LIVE-TEACHER-DISTILL Engine teacher vs live dump

- **状态**：`DECIDED_REJECT`。分支 `exp/win/live-teacher-distill`，`.wt_live_teacher`。Smoke `17000–17003` vs `55599729`：8 局 4 cluster **0W/4L**，mean cluster margin **−3368**，0 crash。标签 56 次：`force_sell` 30 / `prod` 26。Train/val/holdout 未读。
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: no oracle gap vs live dump; student forbidden`
- **Problem**：`VALUE-01`、`DISTILL-01`、`EVAL-01`。
- **禁止**：用这批标签拟合表/CART/GBDT；在同 seed 上调宏重跑。

### CARD-MELON12-PREREG Dedicated melon_early_cap=12 vs 55599729

- **状态**：`DECIDED_ACCEPT`（已上传，未合入 `main`）。隔离分支 `exp/win/melon12-prereg`，工作区 `.wt_melon12_prereg`。把 dump-gate 的 POSTHOC 瓜 12 重新预注册到未读 seed `16600–16635`。候选冻结包 P3-port + overlay + cap 12。未叠 staged-bind、未冻 5 头、未开 `opening_book`。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`0`；已上传 `55604954`。CLI ~23:19 UTC publicScore **903.4**；catalog 37 public **19W/18L**。
- **Problem**：`ECON-01`、`EVAL-01`。
- **唯一变化**：`melon_early_cap` 15→12。
- **证据**：`.wt_melon12_prereg/src/agent/experiments/results/melon12_prereg/summary_{smoke,validation,holdout}.json`；decision `decision.json`。holdout vs `55599729` 14/16 mean +4752。
- **禁止**：把分钟级 publicScore 当轮换理由；在本分支再叠 bind/herd/2c2s。

### CARD-EVAL-PUBLIC-WL Public episode W/L vs local self-family gates

- **状态**：`DECIDED`。隔离分支 `exp/win/eval-public`，工作区 `.wt_eval_public`。Listing：`55599729` 14 public + 1 validation（自对弈，座位无法消歧）。Replay 样本 8 场公开：5W/3L，mean margin +17902，但败局对 `MinerUNLEASHED` (−8160)、`nattapon nakakong` (−8322)、`hxaxd` (−538）。弱手 blowout（如 `Lady and tech` +70361）抬高均值。假设得到支持：本地自家族门看不到这些对手。不晋级、不上传。
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: diagnostic has no upload path`
- **Problem**：`EVAL-01`。
- **证据**：`src/agent/experiments/results/eval_public/{episode_listings.json,replay_sample_wl.json,decision.json}`。
- **禁止**：用该 8 场样本给 melon12 晋级或估计公开胜率；原始 replay 进 Git。后续公开诊断必须用 API 全窗口再按高分层，不得再抽便利 8 场。

### CARD-DUMP-GATE Delay dump vs 55599729

- **状态**：`DECIDED_REJECT_PROMOTION`（预注册 DELAY12/FLOOR 失败或无效；POSTHOC melon12 不得作为本卡上传授权）。Melon12 已由 `CARD-MELON12-PREREG` 独立完成。`DUMP-STRAW-FIRST-001` validation 14/16 但 holdout 未读，不得在本卡续跑。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`BLOCKED: card decided; straw-first would need a new branch and unused seeds`
- **Problem**：`MARKET-01`、`EVAL-01`。
- **证据**：`.wt_dump_gate/src/agent/experiments/results/dump_gate/{probe_ledger.json,decision.json}`。
- **禁止**：2h 窗未到不上传；把 POSTHOC holdout 当预注册晋级；把 `55599729` 早期低分当锁定上限。

### CARD-OVERLAY-FORCESELL Always dump_shed from day 8

- **状态**：`DECIDED_ACCEPT`（已上传，未合入 `main`）。分支 `exp/win/overlay-window`，工作区 `.wt_overlay_window`。窗口化 overlay 与二次 sanitize 相对 sticky 为 `WORSE` 或行为恒等。Always `force_sell` 通过 smoke/validation/holdout。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`0`；已上传 `55599729`。CLI ~23:19 UTC **906.7**（16:32 UTC 快照 874.7）。仍在 latest-2。
- **Problem**：`MARKET-01`、`DISTILL-01`、`EVAL-01`。
- **唯一变化**：P3-port 本体上，day≥8 每回合 dump_shed，替代 15-bucket lookup + sticky 锁定。
- **证据**：`exp/win/overlay-window` @ `9d58eee`；`src/agent/experiments/results/overlay_window/summary_{smoke,validation,holdout}_forcesell.json`。
- **禁止结论**：本地 16/16 不能当作公开榜阶跃；`main` 生产默认未改。

### CARD-VALUE-02 Production-State Value Atlas

- **状态**：`DECIDED_REJECT`。隔离分支 `exp/win/value-atlas-prod` @ `031dfc2`。Smoke 8 状态已证明可观测 shed-MTM evaluator 无排序力（分层 Spearman 约 0，mid/liquidation 为负）；cash-only 与 game-margin ~0.97 只说明固定对手时 margin≈own cash，不是 teacher。按停止条件不扩到 2,000 状态、不读 holdout、不蒸馏。fork 与 shared-state 观测事实保留给后续 VALUE 卡。
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: observable evaluator must first show a preregistered oracle gap; a later production card must still synthesize and close-loop gate a consumer`
- **Problem**：`VALUE-01`、`EVAL-01`；服务 `DISTILL-01`，本轮不训练 student。
- **唯一假设**：从真实 production continuation 采样、按 day/phase/liquidation posture 分层的状态，能使至少一种可观测 terminal evaluator 对 option 终局 game-margin 排序产生稳定、非退化的预测力；foundation scripted atlas 的 pooled 高相关不能回答此问题。
- **输入**：从 `main` production 和冻结 P3 artifact 的真实引擎闭环状态；production continuation 必须是每个状态的候选；仅使用线上可观测特征训练/评分，完整环境只用于离线反事实标签。
- **输出**：版本化 state manifest、候选 option、1/2/4/8 日与 terminal margin、分层 rank/regret、资源消耗和 evaluator decision。
- **代码范围**：新建离线 `tools/` runner、prereg 和 `results/` 摘要；不得修改 `strategy.json`、`policy.py`、production scheduler/market planner，不上传。
- **数据边界**：预留互斥 seed blocks：generator-development `13000-13031`、evaluator-train `13032-13095`、validation `13096-13127`、sealed holdout `13128-13159`；正式 prereg 必须先登记到 seed registry。按 episode 切分，同一 episode 的不同 day 不得跨 split。必须覆盖 day `3/5/8/11/14/18/22/25` 与 production/P3 两种状态来源。
- **正确性 oracle**：状态 fork 后 production continuation 的动作序列与未分叉原轨迹一致；相同 root/option/seed 可复现；候选合法且 0 crash；标签使用终局 game margin，不使用 own cash 替代。
- **主指标**：各 phase/generator 的 Spearman、NDCG、top-1 regret；同时报告 ties/no-effect rate。pooled 指标不能单独晋级。
- **通过线**：进入 validation 前，每个 `{source, early/mid/late/liquidation}` 关键层至少 30 个非 tie 状态且至少 3 个 action-hash distinct option；validation macro-averaged Spearman `>=0.35` 且比 cash-only 高 `>=0.15`，NDCG@3 `>=0.75`，median top-1 regret 不高于 cash-only 的 `50%`，任何关键层 Spearman 不得 `<0`。不满足即 `DECIDED_REJECT`，不读 holdout。holdout 门在 prereg 中固定为同指标不回退；不得从 train 结果改阈值。
- **预算**：先做 <=100 状态 smoke；通过 distinctness、fork equivalence、分层覆盖后最多生成 2,000 个 labeled states 或运行 12 小时，以先到者为准。每个 checkpoint 持久化；初始最多 2 workers，RSS 达物理内存 75% 即停止扩并发，单任务失败可恢复但不得重复计样本。
- **停止条件**：fork 不等价、关键层候选无行为差异、validation 不优于 cash-only、资源超过 prereg 上限，任一即停；不以“机器空闲”为扩样理由。
- **交付**：一个 `prereg(...)`、一个 `experiment(...)`、一个 `record(...)` 以内的逻辑 campaign；结果更新本卡与 `EXPERIMENT_HISTORY`，并重新评估下一卡。
- **禁止结论**：smoke/pooled correlation 不得称 teacher 成功；没有 oracle gap 不得蒸馏；本轮不得读 holdout、改生产或上传。

### CARD-MARKET-02 Robust Bellman Repair

- **状态**：`DRAFT`
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: opponent transition and production consumer are unspecified`
- **Problem**：`MARKET-01`。
- **目的**：把 expected/robust/CVaR continuation 分开递推，并用小状态穷举验证 Bellman consistency。
- **阻塞**：尚未确定 opponent transition 是否采用固定 adversary、set-valued transition 或 belief distribution，也未登记多产品耦合边界。补齐前不得直接执行。

### CARD-SCHED-02 Engine-Aligned Task Graph

- **状态**：`DRAFT`
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: task schema, exact objective, and production consumer are unspecified`
- **Problem**：`ROUTE-01`、`ASSIGN-01`、`SCHED-01`。
- **目的**：从真实 production `task_cost` 和任务依赖构造小型 exact benchmark。
- **阻塞**：尚未冻结任务图 schema、资源携带语义和 exact objective；不得把 foundation 随机 Manhattan benchmark直接扩到更多实例。


<!-- END ORIGINAL eh-066 -->

<a id="eh-067"></a>
<!-- BEGIN ORIGINAL eh-067 -->
## 5. 滚动目标与计划模式

计划模式收到卡片 ID 后先做 completeness audit，再将步骤逐项映射到该卡的 oracle、指标、预算、停止条件和交付物。若卡片不是 `PLAN_READY`，只补规格或报告阻塞，不实现。

目标模式每轮结束必须：

1. 将本轮卡片标为 `DECIDED`、`BLOCKED` 或保持 `RUNNING`，附 evidence commit/path。
2. 重新比较路线看板，不默认继承当前 lane。
3. 检查连续非生产卡计数；达到两张时执行 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT` 或请求组合/合成审批，不得自动续开第三张非生产卡。
4. 留下恰好一个合规的 `PLAN_READY` 下一卡，或者明确记录“当前无可执行卡片”及缺失条件。
5. 若上传 challenger，立即切换为收敛等待（至少 2 小时 UTC 墙钟 + 足够对局；CLI `date` 先按 UTC 换算）。不在等待窗口继续开发或轮询。首场公开败局视为该分实际上限已锁定。


<!-- END ORIGINAL eh-067 -->

<a id="eh-068"></a>
<!-- BEGIN ORIGINAL eh-068 -->
## 6. 维护规则

- 当前路线状态和卡片只写本文；完成细节归档到 `EXPERIMENT_HISTORY.md`。
- `PERSPECTIVES_ANALYSIS.md` 只能生成 DRAFT 假设，不能直接创建 PLAN_READY 或授权实现。
- `SUBMISSIONS.md` 只记录实际上传与 artifact 复盘；没有可靠旧证据时标 `LEGACY_NO_REVIEW`，禁止补写故事。
- 远端实验结果必须带 branch、commit 和 evidence path。只有选择性审计合入后，才可称为 `main` 资产。
- 在线动作前重新查询 submission、latest-2 和额度；本文不缓存操作授权。


<!-- END ORIGINAL eh-068 -->

<a id="rs-000"></a>
<!-- BEGIN ORIGINAL rs-000 -->
# Kaggriculture Research Portfolio


<!-- END ORIGINAL rs-000 -->

<a id="rs-007"></a>
<!-- BEGIN ORIGINAL rs-007 -->
## 组合判断：这张卡之后没有自动登记新卡（2026-09-19 12:25Z）

四条通道现在都因同一个原因关闭：补丁级旋钮（前 11 项，见负知识账）、磁带内选项重排
（完美选择只值 3,701 ± 1,944 现金）、整本磁带移植（−19,731，0/78）、逐回合动作模仿编译成查表
（+3.7 点，本卡）。它们的共同点是**都试图从别人已经产出的动作序列里拿增量**。本卡多给出了一层机制：
能拿到的只有"干活类"决策（约一半正确率，且比粗基线只高 1.5 点），拿不到的是"计划"——走路与队列
才是差距的来源。

按这个证据，唯一还没被试过、且方向相反的路是**自己生成那份队列**：一个在线计算的分配层，决定每个工人
下一步去完成哪件事，替换磁带里逐回合照抄的部分，保留已验证的安全外壳（除草顶替、粮仓投影、卖单推进、
订单上限、终局清算）。它不是旋钮，是一个新政策层，需要多日实施，因此这里**不自动登记**，理由是两件
前置证据不在我手里：

1. 我们没有一条"从零自研"的完整政策能与继承磁带做配对比较，先要有能跑的同格式基线，这是工作量的主体；
2. 任何候选的 promotion control 取决于父包选择——Git 里这条 224/257 行继承自 `yhay81/shop-router-0909`
   的入口，还是线上那条只存在于 gitignored `dist/`、许可审查未定的 V49。这是操作员的决定。

需要操作员点头的就这一件事：**要不要投入多日工时建队列/分配层**；若点头，下一张卡按
`PRODUCTION_CANDIDATE` 预注册，父包默认取 Git 入口（唯一可复现可重建的一条），线上槽位不动。


<!-- END ORIGINAL rs-007 -->

<a id="rs-011"></a>
<!-- BEGIN ORIGINAL rs-011 -->
## 当前研究卡状态（2026-09-19，close game decider：势均力敌的局到底输在哪）

`CARD-CLOSE-GAME-DECIDER-20260919`，分支 `exp/win/close-game-decider`，判
`DECIDED_NO_CLOSE_GAME_LEVER`。机器可读证据见
`src/agent/experiments/results/close_game_decider_20260919/{close_games,secondary_read,decision}.json`，
仪器为 `tools/close_game_curve.py`（自带 13 项 fixture 自检，全绿）与
`tools/close_game_secondary_read.py`（分项报告与跨卡复现校验）。

问题只换一个：以前所有卡都在比较两副底盘的平均现金，这张卡比较同一局里两个座位彼此，
种子、天气、共享价格路径、对手都被同一局消掉。语料是手上三个已保留目录共 177 局，
其中 65 局终局分差不超过胜方现金的 3%，来自 55 支不同队伍；覆盖门（≥25 局、≥12 队）通过。

预注册的两个故事都没成立。读法 A（早强晚缩：day 20 已经领先 1% 以上）实测 21/65 = 32.3%，
读法 B（末段反超：败方最后五天日均增速高出胜方 20% 以上）实测 4/65 = 6.2%。真实图形是第三种：
胜方大部分时间只是名义上在前面，中位分差 day 15 为 0.06%、day 20 为 0.30%、day 25 为 0.32%，
直到 day 29 才跳到 1.31%，终局中位 1.63%。也就是说，接近局最后那点亮眼的分差，
有大约三分之二是最后一天才挣到的，而且不是靠败方加速挣来的。

我们自己的三场可归为接近的败局单独报（样本量写在行上）：三局终局双方持有完全相同的州、
工人、空仓和剩余种子，其中两局连已种作物都一模一样，第三局我们比对手多留一块小麦田；
三局最后五天唯一不同的市场行为是卖单笔数（我们 104/113/116，对手 186/195/104），
并且其中两局我们最后五天的日均现金增速反而高于对手却仍然落后。所以亏掉的不是产能，
也不是没卖掉的存货。但这笔现金差到底来自卖价还是买价，记录数据分不开：同一格里既买又卖
的现金只能落进一个混合桶，这正是上一张卡撞到的同一道边界。

三条纪律记录：① 读法 A 的门槛是 day 20 领先 1%，若放宽成"任何领先"则有 76.9% 的局成立，
但这属于看过结果之后改判据，本卡拒绝这样读，只承认两条预注册故事不是穷尽的；
② 主要判据失败之后仍按 25 个量做了探索性对照，最强的"胜方最后五天 PASS 更少"
（方向一致 30/43 = 69.8%，连 70% 的门本身都没过；11 位胜方；符号检验 p=0.014）
在 25 次检验下是随机可得的量级，
且 PASS 是工人没有任务可派时的剩余量，不是任何一方做的决定，只作描述；
③ 我们自己的局被并进了总表，因此按卡里自己的报告规则又在不含我们的 34 局上重算一遍，结论不变。

仪器交叉校验（卡的外部参照要求）：本卡用独立实现对同一批 54 局 V49 回放重算整局市场单量，
与 `CARD-TOP-TIER-CASH-PROVENANCE-20260919` 已落盘的 1,829 项数值逐一比对，零差异。
两处可疑读数查过原始回放后确认是真实数据，不是座位读混。

对组合的意义：连续三张卡从不同方向给出同一句话——我们追平了对方的物理终态，输的是同一批
实物换回的一点现金，而这笔现金在现有记录里分不清买卖两侧。本卡不提名任何可控杠杆，
不能开启候选、保护集或上传；下一步动作是按纪律做正式组合评审，
同时槽内在槽包的观察窗已经到期，需要现查而不是沿用旧读数。


<!-- END ORIGINAL rs-011 -->

<a id="rs-016"></a>
<!-- BEGIN ORIGINAL rs-016 -->
## 当前研究卡状态（2026-09-19，rating schedule fit：榜分比我们的战绩低约 320 分，但只在自己池子里可测）

`CARD-RATING-SCHEDULE-FIT-20260919`（class `FOUNDATION`、`submission_capable=false`）判为
`DECIDED_LAG_SIDE_SUPPORTED_WITHIN_OWN_POOL_CROSS_TIER_STILL_UNIDENTIFIED`。预注册 `9df3775`
先于工具与任何一次解析；本卡不跑对局、不读门禁 seed、不上传。

它要检验上一张卡留下的假设：697 分差距到底是「榜单滞后」还是「实力不足」。做法是把已保留的公开局
（top-15 的 48 局 + 我们 V49 的 54 局，去掉自对弈后 101 条可解析边、79 支队）连成结果图，
用榜单快照 2026-09-19T04:03Z 的分数做锚，先极大似然估出榜单自己的 logit 尺度，再拟合 Bradley-Terry。
工具 `tools/rating_schedule_fit.py`（14 项合成断言全过）与结果见
`src/agent/experiments/results/rating_schedule_fit_20260919/{fit,decision}.json`。

- **榜单尺度：161.4 分 / 自然 logit**（约 372 分/十倍）。按这个尺度，榜分 2555.9 对 3015/3110/3253
  的预测胜率只有 5.5%/3.1%/1.3%。
- **预注册写的那个检验没能按原样评估**：结果图分成两块，我们这块里 top-15 的数量是 **0**，
  跨块的相对位置在数学上是任意的，所以「与 top-15 差多少」依旧不可识别（识别门如实记为未通过）。
- **在我们自己池子里，有一个可识别且不小的结果**：对手的榜分预测我们该赢 38.9 局，我们实际赢 49 局；
  把战绩反推成榜分是 **2875.8**（episode 自助 p10-p90：2773.0-3014.2），比当前显示分高约 **320**。
  方向支持「榜还没跟上战绩」，但对手榜分本身可能被高估，这一点写在仪器缺陷里而不是修掉。
- **越到满分越陡**：在 49/53 的位置上，多赢 1 局约值 +58 分，再多 1 局约 +78 分，再多 1 局约 +124 分；
  53 局全胜在该模型里没有有限反推值（到 52/53 为止）。也就是说，我们那 4 场分差 15–4,479 的败局，
  是当前位置上不需要碰 top 池就能拿的最大的分。
- **本卡不给候选、不开门禁**：它只把「一场险胜值多少分」标出来。下一步是一个新的问题、新的分支：
  那 4 场险败里现金曲线在哪里分开——是终局没转化，还是更早的产出落后。在此之前不得登记机制候选。

组合状态：`STOP_AND_REPORT`；没有 `PLAN_READY` 卡。V49 `56344682` 仍在槽内且榜分随局数继续漂移
（2026-09-19T04:03Z 读数 2555.9，rank 658）。


<!-- END ORIGINAL rs-016 -->

<a id="rs-017"></a>
<!-- BEGIN ORIGINAL rs-017 -->
## 模块可移植性三步法收口（2026-09-19）

`CARD-MODULE-PORTABILITY-TRIAGE-20260919` 已完成“兼容矩阵 → 单模块迁移 → 组合消融”
闸门收口。机器可读证据见
`src/agent/experiments/results/module_portability_20260919/{compatibility_matrix,closeout}.json`，
审计工具为 `tools/module_portability.py` 与 `tools/module_portability_closeout.py`。

结论为 `DECIDED_STOP_NO_CROSS_CHASSIS_SURVIVOR`：Pipe7 与 V46 都已经含有同一类
`START=712..FINAL=718` 终局规划器、`dominates()`、`plan_terminal()` 和
`terminal_action()`，这只能证明共同存在/血缘重叠，不能证明独立迁移后无退化。
没有候选通过两次独立的 parent-continuation migration pass，因此第三步组合消融按
预注册规则记为 `NOT_AUTHORIZED`，实际组合数为 0。生产、incumbent 与上传状态未变。


<!-- END ORIGINAL rs-017 -->

<a id="rs-018"></a>
<!-- BEGIN ORIGINAL rs-018 -->
## 当前研究卡状态（2026-09-19，功效审计：小效应未检出不等于无效）

本次审计修正自研路线的判读口径。历史 `n=8/16/24` 的闭环门主要能识别
支配级效应；按单动作变异的实测配对标准差约 18,837、终局现金约 180,000
估算，80% 功效下检出 2%/1%/0.2% 现金效应约需 74/296/7,400 个独立
seed cluster。故旧预算下的 `INCONCLUSIVE` 只能表示分辨率不足，不能改写成
“机制无效”；但明确负方向、硬失败、机制未触发或在足够功效下失败仍然是有效
的关闭证据。

分类规则：

| 类别 | 含义 | 后续动作 |
|---|---|---|
| `NEGATIVE_CONFIRMED` | 同底座、同协议下明确负方向，或 crash/illegal/尾部硬退化 | 关闭已测机制范围 |
| `INCONCLUSIVE_LOW_POWER` | 点估计未定、样本不足或 Wilson 未过，但没有明确退化 | 保留为候选信号，不授权上传；仅在有价值且可买到功效时复测 |
| `DESIGN_INVALID` | 对照错位、hash/order/进程泄漏、触发率为零或指标与假设不匹配 | 修复设计后重测，不把原结果当效应 |
| `UNMEASURED` | 没有真正测到声明的机制或没有可解释的结果 | 不作正负结论 |

`hire_d6_n1` 说明为什么不能把所有历史拒绝都归入低功效：4-cluster
异构考官的绝对点估计曾为 +349.25，但在同一父包、32-cluster 的配对位移中为
0W/0D/32L、−23.875。这里既有现金噪声，也有对照错位；后者的严格配对结果
是负证据，不是“再多跑一点就可能为正”。相反，`macro_mix`、`market_priority`、
`third_land_option`、`yarn` 等历史记录中存在 `INCONCLUSIVE` 或点估计未退化但
功效不足的情况，不能统一写成无效。

今后每张自研卡必须先声明预期效应量、样本独立单位和可检出差异；同时产生
“发现报告”和“晋级报告”。发现报告可使用 paired cash delta、触发状态条件
效应、action-change rate、teacher advantage 或库存/现金前缀等低方差指标；
晋级报告仍必须满足完整闭环 W/D/L、现金量级、尾部、硬失败和发布门。不得为了
挽救一个小正信号而事后扩大样本、改换对照或把不同指标混为一谈。


<!-- END ORIGINAL rs-018 -->

<a id="rs-021"></a>
<!-- BEGIN ORIGINAL rs-021 -->
## 当前研究卡状态（2026-09-19，固定面板校准：把量尺本身先校准）

`CARD-FIXED-PANEL-CALIBRATION-20260919`（FOUNDATION）判为
`DECIDED_PANEL_CALIBRATED_HEAD_TO_HEAD_DEFICIT_CONFIRMED_PREDICTION_MISSED_NARROWLY`。
预注册 `7b20ae6` 与 runner `a87c464` 都先于本轮任何一次对局；312 局、0 失败、0 非 DONE、607 秒
（4 并发，实测每局每 worker 约 3.9 秒）。不产候选、不上传、不改生产。seed 簇 6736–6783、镜像检查
6800–6811 已消费并登记；6816–6879 **一字未读**，留给下一张候选的门禁。

按操作者指示（"先加宽面板再决定"），这张卡不研究任何策略机制，只回答两件事：量尺有多宽，以及
我方在槽包到底比开源参照差多少、差在哪一侧。

**座位镜像结案**：12 个 seed 的两端座位跑出**逐字节相同**的双方现金。⇒ 同一 seed 的对岸座位是重复
观测，不是第二个样本；单元只能是 seed 簇。凡此前按"双座位 cell"算出的标准误都乐观约 1.41 倍；例如
已关闭的 front-loaded 卡报的 −0.345%、se 179 现金，按 seed 去重后是 se ≈254。该卡结论（远低于 2%
可测地板）不因此改变，但读数口径要改。

**直接对打（48 簇，seat 0）**：

| 对局 | 平均终局现金 | 相对差 | 逐簇胜负 |
|---|---|---|---|
| production vs pipe7 repaired | 93,404 vs 102,059 | pipe7 +10.11%（se 1.18） | pipe7 48 胜 0 平 0 负 |
| production vs v46 isolated | 93,303 vs 101,761 | v46 +9.90%（se 1.18） | v46 48 胜 0 平 0 负 |
| pipe7 vs v46 | 98,790 vs 99,449 | v46 +0.76%（se 0.16） | v46 46 胜 0 平 2 负 |

`CARD-CHASSIS-GAP-ATTRIBUTION-20260919` 在 4 簇上读到的"约 7.5%"因此**上修**为约 10%，
且不存在任何一簇我方赢过。两个开源参照只差 0.76%，属同一强度档 ⇒ 我方低一整档。

**同一批底盘对第三方考官（tschinkel router，48 簇）的分数面板**：production 97,488、v46 101,931、
pipe7 102,141；三者对该考官都是 48W/0L，所以它只能当下限与公共标尺，永远不能当 promotion control。
把两两现金按 seed 配对后（这才是配对统计，而不是两个均值的比）：pipe7 比 production 多 **5.57%**
（se 1.30）、v46 多 **5.35%**（se 1.31）、pipe7 比 v46 多 0.21%（se 0.04）。

**因此 10.1% 的直接对打差距可以拆成两段**：约 5.6% 是"同一块地产能换成现金"的自身效率差，约 4.5%
是"与对手共用一个市场"时被抢掉的份额。第二段是两种面板之差，不是独立配对测得的量，只能当上界来
论证，不能当门禁来通过。

**可证伪预测的结果**：预注册写的是"48 簇上直接对打的配对标准误 ≤1.0%"。实测 **1.18%**，按不
四舍五入的纪律记为**未达成**。加宽是买得起的：直接对打的簇间标准差 8.15%，要把标准误压到 0.71%
（从而能分辨 2% 的效应）需要约 132 簇，按上面的速度每对底盘约多花 5 分钟。宽度不是瓶颈。

**交给下一张候选的门禁面板（冻结定义）**：①候选 vs 冻结 repaired Pipe7 直接对打；②候选 vs isolated
V46 直接对打；③候选 vs tschinkel 分数面板；④未改动的 production 在同样三个配对、同样 seed 上作配对
对照。单元=seed 簇、只用 seat 0（双座位可另跑作崩溃覆盖，绝不重复计入均值/标准误/Wilson 区间）。
期望效应≈2% 时至少 132 簇，≥3.3% 时 48 簇。任何百分比必须写明是"直接对打"还是"分数面板"，同一
底盘两个口径差两倍以上。可用 seed：6816–6879。

**据此选定的下一个问题**：剩余瓶颈是我方那约 5.6% 的自身换现效率（直接对打里的另一段要靠对手共用
市场才显现，公开榜上是多方混合，不能只按磁带对打优化）。下一张卡应是 PRODUCTION_CANDIDATE，针对
"同一地块、同一承诺、换现更少"这一机制，并按上面冻结的面板和簇数判定。


<!-- END ORIGINAL rs-021 -->

<a id="rs-022"></a>
<!-- BEGIN ORIGINAL rs-022 -->
## 当前研究卡状态（2026-09-19，chassis gap attribution：两条已命名机制都被否）

`CARD-CHASSIS-GAP-ATTRIBUTION-20260919`（FOUNDATION）判为
`DECIDED_H3_NEITHER_NAMED_MECHANISM_ACCOUNTS_FOR_HALF_THE_GAP`。预注册 `56f759c` 先于仪表；64 局
（4 seed × 双座位 × 三对底盘互打 + 对 tschinkel）、0 失败、0 非 DONE。不产候选、不上传、不改生产。

配对只在**同一局**内比较（同 seed、两台底盘坐在对面座位），且现金绝不算进「画像」。三组直接对打：

| 对局 | 平均终局现金 | 相对差 |
|---|---|---|
| production vs v46 | 89,936 vs 96,724 | v46 +7.55% |
| production vs pipe7 | 90,214 vs 96,976 | pipe7 +7.50% |
| pipe7 vs v46 | 95,810 vs 96,483 | +0.70%（本样本量下视为平） |

即：两个开源同族底盘彼此打平，我方在槽包对二者都落后约 7.5%。

**H1 世界覆盖：否。** fallback 世界占 75% 配对局、占总差 71.3%（对 v46）/72.9%（对 pipe7），
份额等于episode权重，不构成集中；唯一被路由器命名的那个世界反而是差距最小的一档（+5.59%）。

**H2 承诺轨迹：作为「原因」被否。** 三个底盘日界画像到第 15 天完全相同（地块 1,2,2,3,3；雇工
5,7,8.25,9,10.25；作物格 19,30,37,57,58；畜 5,8,13,17,17）。第 18 天起只有 1 个 seed 簇里参照族扩到
4 地块/14 工/68 格，我方停在 3/12/58。关键反证：

| seed | 世界 | 日 18 资源画像是否与参照相同 | 我方落后 |
|---|---|---|---|
| 6640 | named | 否（参照扩张） | +5.59% / +5.95% |
| 6641 | fallback | 相同 | +2.71% / +2.29% |
| 6642 | fallback | 相同 | +12.85% / +13.09% |
| 6643 | fallback | 相同 | +13.00% / +12.94% |

画像相同的三簇均值 +9.5%/+9.4%，反而大于唯一扩张簇的 +5.6%/+6.0%。承诺相同而亏损更大 ⇒
扩张不是缺口的来源；剩下的是**同样一块地在共享市场里换现的效率**，且它在画像相同的 fallback 世界
里从 2.3% 摆到 13.1%，说明还剩一个未命名的因子（4 簇只能提示方向，不能定案）。

**仪表自纠两次**：① 日界采样读雇工数永远为 0（引擎每天解散雇工），改为「当日内最大值」，卡内
`amendment_1_sampling_clock` 记录；② 第一版配对表跨对局取行、并把 money 当画像字段，得出「8 对里
若干画像相同」的错判，已由 `matched_pairs_day18.json` 取代，decision.json 的 `correction_note`
写明被推翻的是什么。

**面板不稳定性必须被引用**：同一批底盘，对第三方考官时 v46 比 production/pipe7 高 14–16%、且
pipe7≈production；直接对打时 v46 与 pipe7 打平、二者都比 production 高 7.5%。⇒ 本家族任何百分比
都要注明面板；4 个 seed 簇分不清「对手机制」与「自身效率」。这现在是选候选的真正瓶颈。

**下一步交给操作者的组合判断**：剩下的未解释亏损在共享市场换现层。要把它变成可上传的候选，需要先
定一条固定面板并把 seed 簇加宽（同时留出直接对打 Pipe7 硬门禁的样本），这与剩余 11 天里「继续攻
自研」还是「保住线上槽位」是同一个资源抉择，属于操作者决定，不再由单卡自行猜机制。

证据：`src/agent/experiments/results/chassis_gap_attribution_20260919/{attribution.json,matched_pairs_day18.json,decision.json}`。


<!-- END ORIGINAL rs-022 -->

<a id="rs-028"></a>
<!-- BEGIN ORIGINAL rs-028 -->
## 当前研究卡状态（2026-09-18，Stable top-50 high-quality replay census）

`CARD-STABLE-TOP50-HQ-REPLAY-CENSUS` 已决定为 `DIAGNOSTIC_ACCEPT_DATA`，class=`DIAGNOSTIC`，
`submission_capable=false`。观察：`Majkel1337` 已在榜首停留多日，且不像短时藏分包；
这启发我们不要只看某个榜首名字，而应重点关注 **top-50 且持续在榜至少 2 天** 的稳定高位队列。
这些队伍长期暴露在 public pool 中，回放更丰富、对局分布更接近真实强者生态，比一次性高分截图或
刚公开的 clone 包更适合作 reference cohort。假设：稳定高位队列的优势不是单一开局旋钮，而是
经济骨架、市场时序、尾部风险控制和对复制人 field 的适应；其弱点更可能出现在 top cohort 互打、
大分差败局或重复尾部状态，而不是随机小分差、同族镜像或坏种子。

本卡只做数据与诊断，不改 production、不上传、不训练模型。目标是建立两份高质量 replay 样本：
1. 稳定 top-50 cohort：用至少两个相隔 ≥2 天的 `leaderboard-*.json` 快照，经
   `tools/stable_leaderboard_cohort.py --top 50 --min-days 2` 生成候选队列；Majkel1337
   只是该 cohort 的一个高优先级成员。
2. cohort 聚焦样本：扫描稳定队伍当前 leaderboard-active submission 的最近 public episodes，
   保留多场败局，优先大分差；若败局稀少，记录 wins/draws/losses-in-scan 和未满足原因。
3. cohort 互打/高质量败局样本：稳定 cohort 或当前 top-10 中 top 席位大分差落败，且赢家也属于
   stable/top cohort 时优先保留；如果 cohort-vs-cohort 败局不足，降级为“top seat 大分差败局”，
   但必须在 catalog 里标明降级。

完整 preregistration 见 `src/agent/experiments/prereg/stable_top50_hq_replay_census.json`。
采样规则必须带 `captured_at/source/kind`，并使用
`tools/sync_top_replays.py --losses-per-team ... --min-loss-margin ... --require-winner-top`
或同等命令。新增工具过滤条件已支持 `loss_margin`、winner-in-top、repeatable
`--team-id` 与 repeatable `--team-name-contains`；旧 `--focus-team` 仅作后向兼容别名，
新命令不得依赖它。
所有 replay raw 必须通过 `tools/replay_catalog.py audit` 或等价 manifest/hash 检查后才能分析。

验收指标：至少输出一个冻结 reference manifest、一个 phase/action profile、一个 weakness/opportunity
摘要；摘要只能写 observation 和 falsifiable prediction，不能写成“打赢 Majkel”或上传授权。
若扫描预算内 stable cohort 大分差败局或 cohort/top-10 互打败局不足，卡仍可
`DIAGNOSTIC_ACCEPT_DATA_GAP`：这本身说明需要扩大 scan_limit、放宽 winner-in-cohort 过滤，
或改用稳定高位队伍的胜局/近败局做优势画像，而不是编造弱点。

### 诊断执行结果（2026-09-18）

两份冻结榜单生成 7 个 stable top-50 队伍，时间跨度 4.64 天；当前只读查询中 6 个仍在
top-21，`THIRD FARM CLUB` 已离开该边界，按预注册没有扩大扫描。6 队共扫描 37 场 public
episode，保留 12 场分差至少 500 且赢家也在当前查询边界内的 top-seat 败局，分差范围
`1580..14372`。原始 35 局已生成 reference catalog，并通过
`REPLAY CATALOG OK: 35 episodes`。

profile 的描述性结果是：12 条败局座位均在 day 6 到达 `CREW_8/HERD_10/LAND_2`，
`CREW_10` 中位 day 8.5，`CROPS_40/LAND_3` 中位 day 9，清算中位 day 27；
day4→day10 的宏动作两两中位相似度为 0。它只证明样本有可分析的阶段/动作差异，
不证明任何分支的因果价值，也不是活对手闭环。

证据：`replay_catalog/references/stable-top50-hq-2026-09-18.json`、
`stable-top50-hq-selection-2026-09-18.json`、两个 profile 和
`src/agent/experiments/results/stable_top50_hq_replay_census/`。

卡级决定为 `DIAGNOSTIC_ACCEPT_DATA`。这张卡建立了可审计 reference panel，但连续诊断卡
之后不自动登记下一张非生产 `PLAN_READY`；下一步必须先做 portfolio synthesis，唯一候选问题是：
能否在 day6→day9 或 day27 liquidation 的可观测分歧中定义一个单一 option family，
保留父包 continuation，并用新鲜活对手 H2H 证明非劣/增益。当前不授权 production、上传或 restore。


<!-- END ORIGINAL rs-028 -->

<a id="rs-032"></a>
<!-- BEGIN ORIGINAL rs-032 -->
## 当前研究卡状态（2026-09-17，V46 deep tail refresh）

`CARD-V46-DEEP-TAIL-REFRESH` 已决定为
`DECIDED_CONFIRM_PREVIOUS_REJECT_COARSE_ONLY`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。触发证据是 episode listing 快照
`replay_catalog/references/v46-pipe7-episode-snapshot-2026-09-17T0535Z.json`
（captured_at **2026-09-17T05:35:17.513231+00:00**）相对 05:03 快照新增三场
V46 public loss：`109928242=-482`、`109930087=-939`、`109935956=-1880`。
其中 `-1880` 比此前已分析的 `109915729=-1208` 更深，足以打开一次预注册复核；
这仍只是 replay-window 证据，不是 publicScore 收敛、V46 强弱或路线成败结论。

本卡唯一问题：这三场 fresh loss 是否共享同方向、局部、现金尺度足够且可接回 V46
父包 continuation 的机制家族，从而推翻旧的无局部重复家族结论。完整合同见
`src/agent/experiments/prereg/v46_deep_tail_refresh.json`。同步当前 API 窗口后，
`replay_catalog/submissions/56289850.json` audit 通过：`REPLAY CATALOG OK: 86 episodes`。
分析工具见 `tools/v46_deep_tail_refresh.py`，summary/decision 分别见
`src/agent/experiments/results/v46_deep_tail_refresh/summary.json` 与
`src/agent/experiments/results/v46_deep_tail_refresh/decision.json`。

结果：fresh-only 有 13 个重复粗信号，其中 4 个可见价格/request 粗门命中：
WHEAT buy cash `ours_more`、WOOL sell cash `ours_more`、STRAWBERRY sell cash
`ours_more`、WHEAT sell cash `ours_more`。但它们都是整局聚合相关，不是局部
continuation-preserving intervention；主要方向是“我方买/卖得更多但仍输”，三场均无
pre-final shed/inventory leftover delta，两个 final market order list 完全相同，第三个
只是同一批 final orders 顺序不同。最大败局 `109935956=-1880` 在 step 288 已经落后
`-1732`，更像非局部轨迹分歧而不是终局市场小补丁。结论：深尾部窗口确认旧的
no-local-family reject，不登记生产候选、不改 production、不上传。

同步过程中 API 又出现两个额外 loss：`109935614=-1023`、`109938804=-240`；它们在
预注册之后才进入当前 catalog，已在 decision 中标为 `non_decision_extra_loss_episodes`，
不得用于追认本卡阈值。由于它们没有超过本卡的 `-1880` 深尾部，也未形成已知同状态族重复，
当前仍为 `STOP_AND_REPORT_NO_PLAN_READY`。继续等待更多公开局或新的定性失败；
不得因 V46 publicScore 波动提前宣称收敛、最终强弱或自研成果。

等待复核：`replay_catalog/references/v46-pipe7-episode-snapshot-2026-09-17T0556Z.json`
（captured_at **2026-09-17T05:56:29.667035+00:00**）相对 05:35 快照只新增
V46 `109935614=-1023`、`109938194=+1031`、`109938804=-240`；两场新增 loss
均未超过 `109935956=-1880`，且正是上一段已标记的 post-prereg non-decision extras。
Pipe7 同窗新增 `109937024=-535`、`109940268=-504`。本次复核不满足开新 V46
loss-attribution 卡或上传条件，状态保持 `STOP_AND_REPORT_NO_PLAN_READY`。

Top-live 刷新：`replay_catalog/references/top-live-refresh-2026-09-17T0600Z.json`
（captured_at **2026-09-17T05:59:40.672116+00:00**）同步 top 5、每队最近 1 条
public replay，catalog audit 通过：`REPLAY CATALOG OK: 160 episodes`。阶段侧写见
`replay_catalog/references/top-live-phase-profile-2026-09-17T0600Z.json`，派生 synthesis
见 `src/agent/experiments/results/top_live_20260917_refresh_synthesis/summary.json`。
相对 05:17 小样本，稳定信号仍是 top-live seat 全部在 median day 6 达到
`CREW_8`/`LAND_2`/`HERD_10`，并在 day 8-9 左右达到 `LAND_3`/`CREW_10`/`CROPS_40`；
06:00 样本中 `CROPS_20` 与部分 `CROPS_60` 更早，但这仍是描述性小样本。结论：
该线索是早扩张 trajectory bundle，不是单一 continuation-preserving 变量；下一步若要推进，
必须先隔离一个具体 trigger/action/reconnect 合同（资金、库存、位置、雇工、任务、后续市场订单），
否则不登记 `PLAN_READY`，不上传。

同口径 V46 对照已正式化，替代早先本地 scratch：selection 见
`replay_catalog/references/v46-recent5-phase-selection-2026-09-17T0608Z.json`，profile 见
`replay_catalog/references/v46-recent5-phase-profile-2026-09-17T0608Z.json`，synthesis 见
`src/agent/experiments/results/top_live_v46_reconnect_synthesis_20260917/summary.json`。
这份对照显示：V46 recent-5 和 top-live 都在 day 6 达到 `LAND_2`/`HERD_10`，因此缺口不是
“更早第二块地/初始畜群”单点；稳定差异集中在 day 6 到 day 9 的
`CREW_8`/`LAND_3`/`CROPS_40` 转换，V46 recent-5 median 为 `CREW_8` day 8、
`LAND_3`/`CROPS_40` day 11，而 top-live refresh 为 `CREW_8` day 6、
`LAND_3`/`CROPS_40` day 8-9。该转换同时改变 hire、种植密度、第三块地时机、
路径、现金 reserve 与后续市场订单，仍未隔离成单一可回接变量。当前最窄的未来问题只能是
“day6→day9 expansion reconnect checker / option extraction”诊断设计；尚无合格
`PLAN_READY`，更无上传权限。

源码静态复核见
`src/agent/experiments/results/top_live_v46_reconnect_synthesis_20260917/source_static_probe.json`：
V46/Pipe7 isolated package 都以 `_ROUTES` 磁带为扩张行为主体，`_router` 只在
day6/day27 边界选择 route；显式 wrapper 覆盖 budget、opening、race、sale advance、
terminal、grain/feed/planting 和局部 route repair，但没有命名的
`CREW_8`/`LAND_3`/`CROPS_40` 或 day6→day9 expansion policy hook。因此不能把当前差异
简化成改一个阈值或常量；若继续，必须先做 reconnect checker/option extraction 的基础诊断，
而不是直接实现生产候选。


<!-- END ORIGINAL rs-032 -->

<a id="rs-033"></a>
<!-- BEGIN ORIGINAL rs-033 -->
## 当前研究卡状态（2026-09-17，Pipe7 opening microstructure）

`CARD-PIPE7-OPENING-MICROSTRUCTURE` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_STEP0_TRANSFORM`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。正式 portfolio synthesis：最近 V46 loss
refresh / tail refresh 连续确认“无局部重复可部署机制家族”，继续扩大该诊断 lane 只会消费已看过
公开败局；Pipe7 race mirror 与 race-lost 两张自研生产候选均在 instrumentation 面板无行为差异；
sale advance 在 V46 module attribution 中不是下一条强信号。当前最有价值的问题转为 V46/Pipe7
opening wrapper 的最小可审计差异：能否在冻结 Pipe7 repaired 父包上，用自研、fail-closed 的
三步 WHEAT opening microstructure 取得可部署增量。

本卡唯一变化：标准配置下，若父包 step 0 正好输出
`BUY WHEAT 5 / BUY WHEAT 10 / SELL WHEAT 60`，候选改为 `BUY WHEAT 7 / SELL WHEAT 2`；
step 1 仅在父包 market 前缀正好为 `SELL WHEAT 13 / BUY WHEAT 5` 时删除此前缀，并在
现金 `>=2860` 时 prepend `BUY WHEAT 30`；step 2 仅在本 wrapper 自己于 step 1 安排 pressure buy
后 prepend `SELL WHEAT 30`。除此之外不改 race、sale advance、route、terminal planner、
product scope、horizon、parent fallback 或后续 market rule。完整合同见
`src/agent/experiments/prereg/pipe7_opening_microstructure.json`。

预注册 splits：instrumentation `6252–6255`，Stage P train `6256–6263`，Stage P validation
`6264–6271`，Stage S holdout `6272–6279`，Pipe7 promotion `6280–6295`，双座位。Stage P
判据为显式非劣；Stage S 和 Pipe7 promotion 才要求严格增益。任何门失败即
`STOP_AND_REPORT`，不上传；全部门和 release checklist 通过后才允许自主上传。

结果：候选构建通过，父包 SHA-256 匹配 `5f558cd3...8b95d0`；instrumentation
`6252–6255` 对 Tschinkel、King、Two Coins 双座位共 24 局全部 `DONE/DONE`，hard failures
0，`opening_errors=0`。候选在 step 1/2 有行为差异（4/4 seed clusters，48 个同协议动作差异），
但预注册硬门要求的 step 0 exact opening transform 为 0/4 seed clusters；说明当前 Pipe7 父包到达
本 wrapper 时已经是 post-transform action shape，本卡没有实现声明的单一三步 opening microstructure。
因此停止在 instrumentation，Stage P/validation/Stage S/Pipe7 promotion 全部未读并关闭；不改 production，
不打包，不上传。证据见
`src/agent/experiments/results/pipe7_opening_microstructure/decision.json`。
当前 `STOP_AND_REPORT`，没有新的 `PLAN_READY`。


<!-- END ORIGINAL rs-033 -->

<a id="rs-034"></a>
<!-- BEGIN ORIGINAL rs-034 -->
## 当前研究卡状态（2026-09-17，V46 tail loss attribution）

`CARD-V46-TAIL-LOSS-ATTRIBUTION` 已决定为 `DECIDED_CONFIRM_PREVIOUS_REJECT`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。Portfolio 判断：V46 public 窗口新增两个定性更强的尾部败局
（`109915262=-178`、`109915729=-1208`），其中 `-1208` 已超过此前最差 `-710`；
这是真正新证据，足以打开一次有界复核，但仍不能用 publicScore 当收敛或强弱证明。可复用资产是
审计通过的 `replay_catalog/submissions/56289850.json`、旧两张 V46 loss attribution 负结论、
raw replay、现有 replay action 归因工具，以及 Problem Map 的 `MARKET-01` / `SCHED-01` /
`VALUE-01` / `EVAL-01` 合同。

本卡不改 production、不上传、不消耗新 seed。唯一问题：新增两个尾部败局是否共享同方向、局部、
现金尺度足够且可接回父包 continuation 的机制家族，并因此推翻旧的
`DECIDED_REJECT_NO_LOCAL_REPEATED_FAMILY` / `DECIDED_CONFIRM_PREVIOUS_REJECT`。若没有，记录
`CONFIRM_PREVIOUS_REJECT`，`STOP_AND_REPORT`，不登记新的 `PLAN_READY`。完整合同见
`src/agent/experiments/prereg/v46_tail_loss_attribution.json`。

结果：catalog audit 通过；工具见 `tools/v46_tail_loss_attribution.py`，summary 见
`src/agent/experiments/results/v46_tail_loss_attribution/summary.json`，decision 见
`src/agent/experiments/results/v46_tail_loss_attribution/decision.json`。tail-only 有 3 个重复信号；
唯一粗门命中是 WHEAT visible sell cash `ours_less`，在 `109915262` 为 `-859`、在
`109915729` 为 `-257`。该信号能覆盖 `-178`，但不能覆盖真正打开本卡的 `-1208` 尾部 margin；
两场 final market order list 均与对手完全相同，且没有 pre-final shed/inventory leftover delta。
结论：新增尾部败局没有推翻旧的无局部重复机制家族结论，当前 `STOP_AND_REPORT`，
没有新的 `PLAN_READY`。


<!-- END ORIGINAL rs-034 -->

<a id="rs-035"></a>
<!-- BEGIN ORIGINAL rs-035 -->
## 当前研究卡状态（2026-09-17，V46 loss refresh attribution）

`CARD-V46-LOSS-REFRESH-ATTRIBUTION` 已决定为
`DECIDED_CONFIRM_PREVIOUS_REJECT`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。Portfolio 判断：V46 public 窗口新增 7 场公开局，其中 3 场新小负
（`109888341=-68`、`109889419=-615`、`109890106=-482`）。这是真正新增证据，但旧五场
败局已经被 `CARD-V46-PUBLIC-LOSS-ATTRIBUTION` 消费，不能重命名为 fresh。可复用资产是审计通过的
45 局 V46 catalog、旧归因工具/结论和当前 raw replay。备选方向是继续等待或采样 top/live；
由于新增败局已经存在，优先做一次严格的 refresh attribution 来判断旧的“无局部重复家族”
结论是否被推翻。

本卡不改 production、不上传、不消耗新 seed。唯一问题：新增三场败局里是否至少两场共享同方向、
局部、现金尺度足够的机制家族，并在合并旧五场后形成比旧结论更干净的 production-candidate
入口。若没有，记录 `CONFIRM_PREVIOUS_REJECT`，`STOP_AND_REPORT`，不登记新的 `PLAN_READY`。
完整合同见 `src/agent/experiments/prereg/v46_loss_refresh_attribution.json`。

结果：catalog audit 通过；工具见 `tools/v46_loss_refresh_attribution.py`，summary 见
`src/agent/experiments/results/v46_loss_refresh_attribution/summary.json`。新增三场败局确实产生
若干重复 sell/buy request 与可见价格 delta，但不满足 refresh gate：三场均无终局前
shed/inventory leftover delta，且每场本方 final market order list 与对手相同。尤其
`109888341` 显示大量正向 sell delta 却最终仍输 `68`，说明该工具层指标是 replay 相关、
不是可实现现金机会。结论：旧卡 `DECIDED_REJECT_NO_LOCAL_REPEATED_FAMILY` 被新增样本确认，
当前 `STOP_AND_REPORT`，没有新的 `PLAN_READY`；除非后续出现定性不同的败局，不再扩大
V46 loss-attribution 诊断。


<!-- END ORIGINAL rs-035 -->

<a id="rs-036"></a>
<!-- BEGIN ORIGINAL rs-036 -->
## 当前组合判断（2026-09-17，no PLAN_READY）

当前 `STOP_AND_REPORT`，没有合格 `PLAN_READY`。最新线上只读观察：
Kaggle CLI 于 **2026-09-17T05:03:18.897539+00:00** 显示 latest-two 仍为
V46 `56289850` 与 Pipe7 `56280528`，publicScore 分别为 `2809.8` / `2675.5`，
今日剩余 4 次提交；证据见
`replay_catalog/references/submissions-2026-09-17T0503Z.json`。这是动态观察，不是收敛、
失败或 promotion gate；早期 V46 低分属于未收敛、对局不足的 publicScore 观察，不得提前
用作 V46 弱于 Pipe7 或路线失败的结论。V46 replay catalog 已增量同步并审计通过，当前覆盖
80 局（79 public + 1 validation self-play），公开窗口为 `62W/2D/15L`，win rate
`0.7975`。本轮新增 API 窗口缺失 raw 9 局并已下载，新增 public 败局为
`109918367=-123`、`109920675=-588`；它们没有超过已分析的 `109915729=-1208`
尾部败局，也没有单独构成比旧 tail refresh 更强的新证据。继续等待更多公开局或新的定性失败；
不得因当前 V46 publicScore 高于 Pipe7 就宣称收敛、最终强弱或自研成果。

新鲜外部参照：完整 leaderboard 快照 **2026-09-17T05:16:44.236388+00:00**
显示榜首 Majkel1337 `3180.9`，OnlyFarms rank `167`、score `2800.7`；证据见
`replay_catalog/references/leaderboard-2026-09-17.json`。随后同步当前 top 5 每队最近 1 场
public replay，`top-live` 捕获 **2026-09-17T05:17:41.541433+00:00**，当前选择集为
Majkel1337/DSM/SpaTaro/Unknown Mother-Goose/Sida Zuo，证据见
`replay_catalog/references/top-live-2026-09-17.json`；catalog audit 通过，累计 raw catalog
156 局，当前 phase profile sequences=5，见
`replay_catalog/references/top-live-phase-profile-2026-09-17.json`。该 top-live 小样本只生成
机制假设和异构参照，不是胜率 oracle、不是 leaderboard leader 闭环，也不授权上传。
派生 synthesis 见
`src/agent/experiments/results/top_live_20260917_portfolio_synthesis/summary.json`：
top-live 5 条在 `CREW_8` 上均为 day 6、`LAND_3` median day 9；V46 recent-5 对照为
`CREW_8` median day 8、`LAND_3` median day 11。这是有价值的早扩地/早雇工假设，但它是
整段 expansion tape schedule 差异，尚未隔离成单一、可回接、可闭环测试的行为增量。

Portfolio synthesis：最大瓶颈仍是没有可部署的自研单变量入口。已审计线索中，race mirror
与 race lost-window 两个 PRODUCTION_CANDIDATE 在 instrumentation 零触发；tape F1-F4 census
没有可部署分叉；V46 五场公开小负局归因没有重复、局部、现金尺度足够的机制家族；R95/R97
bounded carry 过 Stage P 非劣但 Stage S Wilson 失败；V46/V46-family 整包或公开包导入不属于
本目标自研成果。可复用资产是当前 latest-two 包身份、V46 public catalog、Pipe7 repaired
控制、Tschinkel/King/Two Coins 异构面板、tape/replay/file-agent 工具和已关闭的负结果。

最有价值的下一问题必须来自新的证据来源，而不是继续微调已关闭 lane：V46 公开窗新增
`-123/-588` 两场小负，但旧卡已用更强的 `-1208` 败局确认“无局部重复家族”。因此当前
不登记新的 loss-attribution 诊断卡；除非后续出现更差尾部、同一对手/同一状态族重复、
或新公开源码给出可隔离机制，不再扩展 V46 loss lane。下一步优先从
`top-live-2026-09-17` 的可解释差异里做有界 portfolio synthesis：只在能提出单一、可回接、
可闭环测试的自研行为增量时，才从最新 `origin/main` 新建一张 PRODUCTION_CANDIDATE；
否则继续等待。当前 synthesis 结论为 `STOP_AND_REPORT_NO_PLAN_READY`：早扩地/早雇工不能
直接登记为 PLAN_READY，因为强行提前 `BUY_LAND`/`HIRE` 会同时改变资金、库存、位置、雇工、
任务队列和后续市场订单，未满足父包 continuation 接回合同。当前不上传，不因 V46
publicScore 波动轮换。


<!-- END ORIGINAL rs-036 -->

<a id="rs-037"></a>
<!-- BEGIN ORIGINAL rs-037 -->
## 当前研究卡状态（2026-09-17，V46 public loss attribution）

`CARD-V46-PUBLIC-LOSS-ATTRIBUTION` 已决定为
`DECIDED_REJECT_NO_LOCAL_REPEATED_FAMILY`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。正式 portfolio synthesis：最大瓶颈已从“V46 是否低分失败”
转为“V46/Pipe7 级别近镜像小分差能否被自研单变量拿回”。可复用资产是审计通过的
`replay_catalog/submissions/56289850.json`、V46 五场公开小负局 raw、V46/Pipe7 包身份、
此前 race/tape 负结果和 Problem Map 的 `MARKET-01` / `SCHED-01` / `VALUE-01` / `EVAL-01`。
备选方向中，继续 race trigger 已在两个 production-candidate instrumentation 面板零触发；
tape F1-F4 census 没有可部署分叉；直接上传或复制 V46 不属于自研成果。因此优先做这张有界
public-loss attribution：只问五场小分差败局里是否存在重复、局部、可实现为未来自研
PRODUCTION_CANDIDATE 的机制家族。

本卡不改 production、不上传、不读取新的随机 seed。输入固定为 V46 `56289850` 当前已审计
public loss episodes `109879815/109881854/109885085/109886164/109887244`。可证伪预测是：
若至少两场败局共享同方向的局部差异，且估计现金尺度能覆盖对应小负 margin，则登记一个未来
PRODUCTION_CANDIDATE 问题；若只得到 one-off replay 相关或非局部整包差异，则
`STOP_AND_REPORT` 且不留 `PLAN_READY`。完整合同见
`src/agent/experiments/prereg/v46_public_loss_attribution.json`。

结果：catalog audit 通过；工具见 `tools/v46_public_loss_attribution.py`，summary 见
`src/agent/experiments/results/v46_public_loss_attribution/summary.json`。五场 public loss
均为小分差（`-166/-57/-112/-710/-83`），但没有满足 gate 的局部重复机制家族：
每场本方与对手的 final market order list 相同，终局前 shed/inventory 无 leftover delta；
MILK/STRAWBERRY/WHEAT/WOOL 的 sell/buy 数量差异虽有重复，但方向和按可见价格估算的现金含义
混杂，且多场出现“我方估算卖得更多但仍输”的情形。结论是这些差异只支持 replay 相关诊断，
不支持反事实价值或未来 production candidate。当前 `STOP_AND_REPORT`，没有新的 `PLAN_READY`。


<!-- END ORIGINAL rs-037 -->

<a id="rs-041"></a>
<!-- BEGIN ORIGINAL rs-041 -->
## 当前研究卡状态（2026-09-17，V46 module attribution）

`CARD-V46-MODULE-ATTRIBUTION` 已决定为 `DECIDED_ACCEPT_DIAGNOSTIC_RACE_FAMILY_SIGNAL`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。Portfolio 判断：最大瓶颈是 V46 的证据边界——本地 direct H2H
对 Pipe7 为 `16W/0D/0L`，但 2026-09-17T01:12:16Z 的公开观察仍是未收敛动态窗口，
不能据当时 V46 `1675.5`、Pipe7 `2690.1` 提前判断 V46 线上弱于 Pipe7。
这也不能把整包 H2H 直接升级为下一张自研 production card 的机制授权；后续仍需单变量、
可复现、直接过当前发布硬门的自研候选。可复用资产是冻结 V46 source `735c3703...acedb6`、Pipe7 repaired 控制、
V46/Pipe7 public completion 观察和现有 file-agent paired 工具。

本卡只做模块归因，不上传、不改 production。冻结 V46 后构造四个同源 variant：`v46_full`、
`v46_no_open`（`_ADV_PARENT=agent -> _ADV_PARENT=_OPEN_PARENT`，绕过 opening wrapper）、
`v46_no_race`（`_OPEN_PARENT=agent -> _OPEN_PARENT=_RACE_PARENT`，绕过 race wrapper）、
`v46_no_advance`（`_ADV_FROM=9999` 且 `_ADV_FRONT=False`，关闭 sale advance/frontload），
并加入 Pipe7 repaired 作为诊断锚。Fresh diagnostic seeds 为 `6152–6159`，对手为
Pipe7 direct、Tschinkel、King、Two Coins，双座位。完整合同见
`src/agent/experiments/prereg/v46_module_attribution.json`；执行工具见
`tools/v46_module_attribution.py`。

结果：320/320 diagnostic cells 完成，零 crash。对 Pipe7 direct，`v46_full` 为 `7W/0D/1L`，
`v46_no_open` 仍为 `7W/0D/1L` 但 mean margin 下降约 2.9k，`v46_no_race` 降为
`1W/0D/7L`，`v46_no_advance` 为 `8W/0D/0L`。对 Tschinkel、King、Two Coins，本小面板
均为饱和胜场，不能排名。aligned shift 相对 full V46：`no_race` 有 6 个 seed-cluster
regression；`no_advance` 没有 regression 且有 1 个 improvement；`no_open` WDL 不变但 margin
显著下降。诊断结论：承载 V46-vs-Pipe7 direct advantage 的主要是 race 家族，而不是 sale advance；
opening 对 margin 有贡献但不是当前 WDL 分辨力来源。完整证据见
`src/agent/experiments/results/v46_module_attribution/decision.json`。

解释边界：`no_race` 关闭的是整段 race layer，不是只关闭 V46 的 mirror gate，因此本卡不能授权
复制 V46 race 或上传。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`：下一步若继续，应从最新
`origin/main` 开 `PRODUCTION_CANDIDATE`，先精确 diff Pipe7/V46 race/mirror 语义，再写一个
self-developed Pipe7-based 单变量候选，用 fresh seeds、直接 Pipe7 gate 和当前 release 规则重新预注册。


<!-- END ORIGINAL rs-041 -->

<a id="rs-065"></a>
<!-- BEGIN ORIGINAL rs-065 -->
## 当前研究卡状态（2026-09-15，最新）

`CARD-OSS-LATE-REFRESH` 已完成三锚定位，状态为
`DECIDED_NO_UPLOAD` / `STOP_AND_REPORT`，class 为
`PRODUCTION_CANDIDATE`，submission_capable 为 `true`。本卡承接最新
`--search kaggriculture` 入库，但三锚定位未达到确认门，因此没有读取后续
验证段、没有修改 production、没有上传。

**Observation**：2026-09-15 的公开代码刷新出现 14 个新来源。静态提取后
只有 5 个可运行 agent；其中 `market-smart-recovery` 与 `sunil v6` 的
`g0_pass_digest` 相同，且与已登记 V43 行为指纹同组；`pipe-5-terminal-boost`
在已提取源码第 696 行语法损坏。剩余两个非重复候选为
`market-momentum-farming` 与 `fields-of-fortune`。

**Assumption**：至少一个非重复候选在当前公开候选集合中位于 V42 高锚之上，
或能提供值得进入闭环确认的不同强度区间。

**Falsifiable prediction**：在同一批新种子和双座位下，候选若高于 V42，
应在高锚配对中出现可复核的胜负差；若只高于中锚或弱锚，则只进入相应的
定位区间；三锚全部无负局时标为 `SATURATED_NO_RESOLUTION`，不输出排序。

**Solution / controlled result**：先对两个候选分别与
`ahmed_v42`（high）、`lynn_v4`（middle）、`shop0913`（weak）做三锚定位，
使用 seeds `5356–5363`、双座位、每候选 48 局。源码必须与本次捕获的
SHA-256 完全一致；候选重复、探针失败或状态非 `DONE` 的来源不进入对局。

**Continue gate**：零 crash、所有局 `DONE`，且至少一个候选在高锚配对中
不低于预注册的确认门；否则本卡 `STOP_AND_REPORT`。三锚只决定是否值得
进入确认或完整天梯，不直接授权上传。

**Controlled result**：两个候选的 96 局均为 `DONE`、0 crash。
`market_momentum` 对 high `ahmed_v42` 为 `0W/16L`，对 middle `lynn_v4`
为 `0W/16L`，对 weak `shop0913` 为 `2W/14L`；其三锚定位为
`BELOW_WEAK_ANCHOR`。`fields_of_fortune` 对 high、middle、weak 均为
`0W/16L`，定位同为 `BELOW_WEAK_ANCHOR`。面板有负局，属于
`RESOLVED`，不是饱和误判。

**Conclusion**：本批新来源没有显示能打败 V42，也没有候选值得进入确认。
`market_momentum` 的两个弱锚胜局不足以抵消对高锚和中锚的全败；不能因其
源码非克隆就进入缝合或上传。后续若有更新版本，应重新捕获并核对源码哈希，
不得沿用本卡结果。

**Confirmation / upload gate**：只有定位通过后，才另取未使用种子建立
闭环确认；必须同时满足 V42 高锚与至少两个独立族外考官的配对门、运行时和
打包门，之后才允许进入上传流程。不得以 seed-0 reward、作者自述或公开分
替代该门。

**Source evidence**：

- `replay_catalog/references/oss-captures-2026-09-15-late.json`
- `nathanjacob/kaggriculture-pipe-5-terminal-boost`：可提取但 `PROBE_ERROR`
  （源码语法错误）
- `alperen5252525/market-momentum-farming-kaggriculture`：
  `main.py` SHA-256 `931a5e47bb3c43ac8c1f738368a804e52c0b7d1d2317a7f779b439bf44a02b00`
- `ayeshasummaiyya/fields-of-fortune-strategic-farming-agent`：
  `main.py` SHA-256 `fe5412ed2ae1030c13579d8a602d548716d557755355ed1d2551a867e4fd4aa7`

**Forbidden**：修改根 `main.py`、`actions.json` 或 `LICENSE.txt`；读取验证或
holdout；使用作者 notebook 输出作为强度证据；在确认门前上传。


<!-- END ORIGINAL rs-065 -->

<a id="rs-066"></a>
<!-- BEGIN ORIGINAL rs-066 -->
## 当前研究卡状态（2026-09-15）

此前的 `CARD-V43-LATE-ECONOMY-CANDIDATE` 已完成 train screen，状态为
`DECIDED_INCONCLUSIVE_TRAIN_GATE` / `STOP_AND_REPORT`，当前没有
新的 `PLAN_READY` 卡。预注册、完整 train 结果和决定记录分别见
`src/agent/experiments/prereg/v43_late_economy_candidate.json` 与
`src/agent/experiments/results/v43_late_economy_candidate/`。

本卡的 240 局 train screen 全部 `DONE`、0 crash，但目标闸门要求至少一个
消融在 day 18+ 改变动作路径；R51 没有观察到差异，R95 的差异只在
steps 252/254/256/343，R97 只在 steps 343/362，均早于 step 432。
因此没有读取 validation 或 holdout，也没有上传授权。R97 关闭在 V42
对照上退化为 2W/6D/8L，而 source-locked V43 为 4W/12D/0L（16 局）；
这只能说明该关闭方向有害，不能反推原 R97 的全局机制价值。

同时，`v43_without_r95_replenishment` 在同一批 V42 cells 上是明确正向的
候选发现信号：相对 source-locked V43，它把 6 格 `D->W`、0 格退化、
10 格不变；但独立统计单位是 seed 聚类（改善 3、不变 5、退化 0，
双侧 sign test `p=0.25`），不是 6 个座位格。该信号来自同族近亲
V42 对照，不构成上传或晋级授权；若后续重开生产候选卡，必须用族外考官
和新 seed 复核。`v43_without_r95_r97` 与
`v43_without_r95_replenishment` 的 train 汇总完全相同，说明本 slice
中 R95 缺席时未观察到 R97 的额外效应。

`train_summary.json` 中 R51、R95 及 R95+R97 组合等面板含有无负局的
`SATURATED_NO_RESOLUTION`，不据此按 margin 排序；但 summary 已保留
`paired_shifts_vs_first_candidate`，用于报告同格离散位移。下一步须重新进行
portfolio review，不能在本分支继续相邻 guard 消融。


<!-- END ORIGINAL rs-066 -->

<a id="rs-067"></a>
<!-- BEGIN ORIGINAL rs-067 -->
## User-requested observer maintenance (2026-09-13)

Observer maintenance is integrated into main. The implementation originated at
`52f63e0` and adds a bounded observation cache and optional native scheduler; no
strategy research, new evaluation seeds, upload, production change, automatic
DAG inference or convergence decision. Current strategy card authorizations are
not changed. Contracts and commands: BLUEPRINT / REPLAY_GOVERNANCE observer sections.
Validation: 14 focused tests passed, PowerShell parser passed, diff check passed.
Online smoke run started 2026-09-13T02:00:46Z and completed 02:01:38Z; collected
3 complete replays plus 1 notebook with no errors after the CSV-footer fix.
Exact command history and hashes are in the local observer latest.json/state.json.
This smoke test does not measure strategy quality or create a replay research pool.


<!-- END ORIGINAL rs-067 -->

<a id="rs-068"></a>
<!-- BEGIN ORIGINAL rs-068 -->
## 1. 当前状态

> **战略指针（2026-09-16 起）**：双线（开源线 / 自研线）战略全文见 **`docs/STRATEGY.md`**
> （owner 与边界见 `docs/BLUEPRINT.md §18`）。任何新卡开工前先看它的两条硬约束：
> ① **上传槽是稀缺资源**，最后一笔"来得及读分"的上传约在 **09-25**，研究可延续到截止但发布窗口在 09-25 前后关闭；
> ② **自研采用"先复现，再超越"**：**Stage P（能力复现/POC）判据是「非劣」**，
> **Stage S（增量超越）才要求「更优」**，两级不得混用。
> 首阶段自研的具体形态：**只复现一个开源机制**，并把**该机制消融得到的效应量 Δ 当标尺**
> （Δ 由消融免费给出，因此不必预设 MDE）；另须预注册**触发率普查**与**接回成功率**。

2026-09-15：`CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE` 已收为
`DECIDED_ACCEPT_FOUNDATION`，`STOP_AND_REPORT`，没有 `PLAN_READY`。新增结构化机制账本
`replay_catalog/references/oss-mechanism-inventory.json`，owner 见
`OPEN_SOURCE_COMPARISON.md` / `BLUEPRINT.md`：账本把 OSS 血缘节点与机制行分开，
保留 `DERIVED_FROM` / `FORK_OF` / `CLONE_OF` / `BORROWS_MECHANISM` 边型、作者层名、
可证伪测试、`composable`、`ablatable` 和 `measured` 状态；未测作者说法保持
`UNVERIFIED_CLAIM` 或 `STATIC_CONFIRMED`，不当作缝合证据。

同卡按规定用 `--search kaggriculture` 刷新当前公开代码（列表 `captured_at`
**2026-09-15T03:37:03.623175+00:00**；pull/probe 索引 **2026-09-15T03:38:24.185067+00:00**）。
V43 初次提取器漏识别 `SOURCE_BYTES`，随后已修复并由独立捕获重新登记：
`replay_catalog/references/oss-captures-2026-09-15-v43.json`，notebook SHA-256
`8bd567ed…becd90`，解码 `main.py` SHA-256 `919fc1d6…a08ed`，seed-0 PASS
探针 `DONE` / `204781.0`。三锚旧结果仍只作历史诊断，不能回填为 V43 的强弱结论。
V43/V42 新卡 `CARD-OSS-V43-REPRODUCTION` 使用 seeds `5212–5275`、双座位、128 局：
`73W/54D/1L`，seed clusters `36W/28D/0L`，0 crash，paired score `0.78125`，
Wilson 下界 `0.6657`。该结果满足本卡直接发布门，但 seed-cluster 面板无负簇，
按契约标为 `SATURATED_NO_RESOLUTION`，不输出总榜排序或因果归因。
隔离包已于 **2026-09-15T05:21:59.153000+00:00** 上传为 challenger
`56246289`，状态 `PENDING`；未改 root `main.py`，未命名 incumbent，未执行 restore。
发布记录、包哈希和 latest-two 观察见 `docs/SUBMISSIONS.md`、
`replay_catalog/submission_artifacts.json` 和
`src/agent/experiments/results/oss_v43_reproduction/decision.json`。
该卡当前状态为 `UPLOADED_WAITING_PUBLIC`；至少 **2026-09-15T07:21:59.153000+00:00**
后再读线上状态，不按早期分数轮换。机制账本新增 `ahmed_v43` 与
`_R51_WAREHOUSE_CLOSE`，但只记录为包级 H2H 伴随证据，尚未完成机制消融。

2026-09-15：`CARD-OSS-ANCHOR-TRIAGE` 已收为 `DECIDED_ACCEPT_FOUNDATION`
（不可上传）。本卡把新开源代码入库后的便宜定位流程落成工具：
检索命令必须带 `--search kaggriculture`，先按源码哈希和身份探针去重，再用
高 / 中 / 弱三锚双座位小样本定位。该卡承认非传递性：三锚定位只判断候选是否值得
进入完整天梯或闭环生产候选门，不给最终线上排序、不授权上传。若候选对三锚均无负局
或同族面板饱和，标 `SATURATED_NO_RESOLUTION`，保留原始摘要但不输出 accept/promotion。
证据见 `src/agent/experiments/results/oss_anchor_triage/decision.json`；
`tools/oss_anchor_triage.py` 与 T0 契约测试已交付。当前不改变根 `main.py`、`actions.json`
或线上 latest-two；不消耗 Wilson seed；没有 `PLAN_READY`，下一次 outcome-bearing
开源代码定位必须另起新卡并写明候选、三锚和未用 seed。

2026-09-15 公开刷新卡（`CARD-PUBLIC-REFRESH-VICTORY`）在
`exp/win/public-refresh-victory` 收为 `DECIDED_NO_UPLOAD` / `STOP_AND_REPORT`。
本卡没有修改根 `main.py`、`actions.json` 或上传。CLI 快照显示 V43 `56246289`
在本卡期间 publicScore 仍上升，不能按当前分数判定收敛弱；episode listing
快照（`captured_at` **2026-09-15T07:11:20.766972+00:00**）显示 V43
公开局 **29W/0D/2L**，中位 margin **+19900**。两场败局 raw replay
已选择性下载并做派生诊断：均为近镜像/疑似同源小分差局（动作 JSON 差异分别为
7 step 与 34 step），只支持 mirror fragility 观察，不支持“V43 已弱收敛”结论。
后续 follow-up 快照（`captured_at` **2026-09-15T07:28:25.659098+00:00**）
显示 V43 公开局 **32W/1D/5L**，mean margin **+20833.5**、median margin
**+12935**；CLI submission list 近同窗口观测 publicScore **2567.8**，仍不得视作
收敛。5 场败局派生诊断分为 **3** 场近镜像小分差、**1** 场发散小分差、
**1** 场发散后段经济缺口；`c0nrad` 局是当前最有用的非镜像线索，表现为 V43
早中期领先后在后段资产/经济结构上被反超。

同拍用 `--search kaggriculture` 拉取 9 个最新公开 notebook，2 个可提取并通过 seed-0
PASS 探针：`lynnsakurai/farming-score-v5-timing-optimized` 与
`kenanzhang9/notebook6cc8bf1c92`。三锚定位 seeds `5276–5279`、48 局、0 crash：
`lynn_v5` 位于 high `ahmed_v42` 与 middle `lynn_v4` 之间；
`kenan_2026_v1` 位于 middle 与 weak `shop0913` 之间。确认段 `5280–5295`
未读，上传门未达成，下一次上传仍需先证明能超过当前高锚 V42。机制账本新增
`lynn_v5_timing` / `kenan_2026_v1`，其中 `_R37_HORIZON_5_STREAK` 仅为
静态+探针级线索，未消融，不进缝合队列。证据：
`replay_catalog/references/oss-captures-2026-09-15-public-refresh-victory.json`、
`src/agent/experiments/results/public_refresh_victory/anchor_triage_summary.json`、
`src/agent/experiments/results/public_refresh_victory/v43_loss_replay_diagnosis.json`、
`src/agent/experiments/results/public_refresh_victory/v43_loss_replay_diagnosis_followup.json`。

2026-09-15 Thomas Tschinkel 当前公开回放诊断（分支
`exp/win/tschinkel-live-lineage-probe`）：榜单页 `captured_at`
**2026-09-15T08:00:33.745356+00:00** 观测到 `Thomas Tschinkel`
teamId `16719123` 在 page rank 45、score **2895.8**；这是动态外部观察，
不是收敛或机制证明。随后记录其当前两条提交与 6 局公开 raw replay
（catalog `captured_at` **2026-09-15T08:02:55.801193+00:00**，
episodes `109205566/109208220/109211714/109212761/109213819/109214376`）。
对我方 frozen `56079695` fixture 以及 Thomas 公开 74.5 / 93.8 / 95.5
三版源码，在这些 recorded states 下逐步调用并比较 action：四组均为
6/6 行 `match_rate=0.0`，step `226/360/433` 三个旧路由切换观察点匹配数
均为 0。结论只到这里：当前 Thomas 私有包不再是这些旧公开包的同一动作轨迹；
不能据此否定共享思想或重建其源码。

同一批 6 局画像（5W/0D/1L，margin mean **+3849.3**，min **-6219**，
max **+9363**）显示一个可测但未消融的机制线索：6/6 在 step 2 前完成
早期 WHEAT 买卖融资、5 次雇工、`2 COW + 2 SHEEP` 开局，6/6 于 step
151 和 266 解锁第 2/3 象限，1/6 于 step 434 解锁第 4 象限；峰值组合覆盖
WHEAT/CARROT/STRAWBERRY/MELON 与 COW/SHEEP/GOOSE。机制登记为
`UNVERIFIED_REPLAY_OBSERVATION` 或 `SPECULATIVE`，不是上传授权。证据见
`src/agent/experiments/results/tschinkel_live_lineage_probe/{decision.json,current_tschinkel_replay_profile.json,current_*_probe.json}`；
新增工具 `tools/tschinkel_lineage_probe.py` 与 `tools/reference_replay_profile.py`。

2026-09-15 `CARD-EARLY-ANIMAL-OPENING-PROBE`（分支
`exp/win/early-animal-opening-probe`）：基于已推送的 Thomas 当前回放诊断
`origin/exp/win/tschinkel-live-lineage-probe` `22e6d5f`，只比较 V42/V43
file agent 对 PASS 的 8 个固定 seed 开局画像（`captured_at`
**2026-09-15T08:20:02.265592+00:00**），不改源码、不上传、不读
validation/holdout。V42 与 V43 在所有采样行共享同一开局：step 1
`BUY_PRODUCT WHEAT 5 + 10`、`SELL WHEAT 60`；step 2 `SELL WHEAT 13`、
`BUY_PRODUCT WHEAT 5`、5 次 `HIRE`、`BUY_ANIMAL COW 2`、
`BUY_ANIMAL SHEEP 2`；并同样接上 step 151 / 266 扩地曲线。结论：Thomas
当前回放里的早动物融资开局是对 Ahmed 系已有机制的旁证，不是 V43 缺失模块；
本方向停止，不实施缝合。下一步更有信息的是 V43 `c0nrad` 败局的 day 18
以后后段经济结构差距。证据见
`src/agent/experiments/results/early_animal_opening_probe/{opening_profile.json,decision.json}`。

2026-09-15 `CARD-V43-LATE-ECONOMY-PROBE` 已收为
`DECIDED_INCONCLUSIVE_OPEN_LOOP_NOT_REPRODUCIBLE` / `STOP_AND_REPORT`。
它从 V43 线上动态窗口的非镜像败局出发，而不是从未收敛 publicScore 出发：
`109205382` 对 `c0nrad` 显示 V43 早中期曾领先，后段被资产/经济结构反超。
开环 raw replay probe 对三个新增败局均 `DONE/DONE`，但原始 margin
`-3433/-729/-6344` 被复跑为 `+72315/+96699/+136659`；说明 recorded opponent
actions 脱离原局状态后不能复现该压力，不适合作为 V43 调参 oracle。本卡没有读取
train seeds `5300–5315` 或 validation seeds `5316–5331`，没有改根 `main.py` /
`actions.json`，没有上传。后续应改走真实闭环 H2H 与源码 diff 机制，而不是开环败局复跑。

2026-09-14 v5 静态复扫（`captured_at` **2026-09-14T11:42:50.008657+00:00** pull，
索引 **2026-09-14T11:42:56.822083+00:00**）：Aurax v5 已重新捕获并登记为
`tape-shoprouter-first2shops144-plan648-13` 家族的 `repair` 后继，notebook SHA-256
`95766a...2ece1`，提取 `main.py` SHA-256 `7c821b...1e3ea`，engine pin
`kaggle-environments==1.32.7`，seed-0 PASS 探针 `DONE` / `204781.0`。相对 v4
的静态差异包括资金化开局、care horizon、wheat reserve、输入保护和动物存活保护；
这些是代码血缘事实，不是强度排序或晋级证据。Ahmed 当前列表没有 v42+；最新仍为
v41（列表观测时间 **2026-09-14**，命令输出受 Windows 编码修复后确认）。v5
尚未进入实验卡、production 或线上提交。

2026-09-14 评估仪器修复：`tools/public_candidate_screen.py` 现对“对每个考官均无负局”的
候选标记 `SATURATED_NO_RESOLUTION`，并在该面板存在饱和候选时清空 `ranking`；原始逐局、
逐考官摘要仍保留。该变更只修复可分辨性契约，不改变 production、latest-two、策略代码或
任何线上提交。契约测试 `tests/t0_contract/test_public_candidate_screen.py` 5 项通过；
当前仍没有 `PLAN_READY` 卡，也未因此启动新实验。

2026-09-14 收口审计更正：当前 **STOP_AND_REPORT，没有 PLAN_READY**。
V41 整包筛查与 V39 模块移植是两个历史阶段/卡号，不将它们改名合并或补造预注册。
`closeout_audit.json` 已逐项重算 240 局，唯一键、源码清单哈希及汇总均吻合。
但是原 B 组缺少声称装入的 `_r124`；开局替换范围过宽，B/E 重复插入了父包
已有 wrapper（顶层 agent 定义 A=22、B=44、E=47）。因此 B/E 的
`18W/0D/30L` 只说明错误装配物退化，**不能否定正确的 funded opening**。
C/D 与 A 的 48 局终局奖励和胜负相同，未采动作轨迹、触发率和被吞合同错误，
不能声称行为等价、未触发或机制无效；DONE/0 crash 不等于 0 illegal。

原 `DECIDED_REJECT_TRAIN_SCREEN` 只保留在 `status_history`；当前登记状态改为
`INVALIDATED_INVALID_ASSEMBLY_AND_INCOMPLETE_MEASUREMENT`，机制结论为
`INCONCLUSIVE_INVALID_ASSEMBLY_AND_INCOMPLETE_MEASUREMENT`。
144 局 V41 整包筛查中 V39/V41/aurax_v5 均扫过三个考官，但完整面板缺少原注册
的 production control，不能宣称通过其严格改善门；现金排序只是描述性筛选。
V39 模块卡仅找到可变 Markdown 规格，没有独立、可核验时序的 prereg JSON，
登记 `UNREGISTERED_POSTHOC` 的证据边界，不补写伪预注册。
详见 `src/agent/experiments/results/oss_v41_composition/closeout_audit.json`；
历史细节见 `EXPERIMENT_HISTORY.md` 对应收口条目。

装配器已修正边界和 B 缺层，并拒绝覆盖已有产物；本次仅做合成/静态工程验证，
没有生成新对局结果。原 240 局、原生成物/清单保留，已见 train
`5000–5007`、`5100–5107` 禁止作为新验证样本，validation/holdout 保持未读。
新 OSS ingest 刷新使用独立捕获目录，失败或未提取时不得执行旧缓存 agent。
7 份晚批 capture 的已列文件全部通过哈希审计。arsgorynich 仅在 seed-0 PASS
探针中未被区分，继续暂缓实验；不据单探针建立全行为等价 DAG 边或永久排除。

CLI `captured_at` **2026-09-14T11:08:53.897647+00:00**（北京 19:08:53）：
V41 `56227059` **2681.3**、`56207479` **2494.7**，均 COMPLETE，仍为 latest-two。
此前 **2026-09-14T10:10:23Z** 的 2187.8 / 2487.8 是较早观测，已被新快照覆盖；
分数变化不能单独归因为 Bradley–Terry，也不构成收敛或晋级结论。
上传台账、包哈希及两槽索引已补记，见 `SUBMISSIONS.md` 和
`replay_catalog/references/onlyfarms-submission-closeout-2026-09-14.json`。
本次没有上传/轮换/生产修改，没有指定命名 incumbent。

2026-09-14 开源复扫（`captured_at` **2026-09-14T03:16:36Z** list / **03:20:47Z** pull）：生产 git 根仍是 shop-router-0909。CLI submissions `--csv`（`captured_at` **2026-09-14T03:19:52Z**）latest-two 为隔离包 `56207479` aurax7 reactive-v4 **2534.1** 与 `56207467` Ahmed v40 **1814.8**（均 COMPLETE；满 2h 已过；相对 00:12Z 的 2559.5 / 1770.0 仍在动，不轮换）。v40 公开 notebook 本拍 `403 Forbidden`，不在 `kernels list --user ahmedberatozer`；线上隔离包是仅存副本。公开新核里**最强可执行层**是 `ahmedberatozer/kaggriculture-v41-review-candidate`：13 盘 0909 家族 + v39 修补 + 资金化原子开局模块（`_r124/_r127/_r128`，改编自 Rayk）。同拍 IsolatedFileAgent seed 0 vs PASS：V41 **204781**、v39 **204784**、aurax7 v4 **204431**、生产 0909 **195736**、`yhay81/shop-router-0913` **162963**。seed 0 双座位草图 V41 两座位胜过 v4 与 0913；这是 `UNREGISTERED_POSTHOC`，不是 STRICTLY_BETTER，也不是作者自称的 128/128。0913 是新家族（29 盘 / 64 世界，与 0909 的 13 盘零哈希重叠），但是薄查表、无修补，本草图弱于 V41。Guru v53 与 Renji best-agent 的 `main.py` 与 v39 逐字节相同，不是新家族。热度榜第一的 `kaggriculture_utils_v1` 是评测本，不是对手。license 仍 UNVERIFIED；不改根包、不上传、不自动 restore。没有 `PLAN_READY` 卡。

操作者诊断（累积失败，不是新搜盘卡）：① 全量 `STRICTLY_BETTER` 适合选最终包，不适合增量施工；公开作者用「针对情境改善 + 不破坏其它」叠层（Ahmed v25→v41）。我们约 20 张卡全量拒绝、从对照重开，零累积层。② 对已收敛 13 盘做边缘扰动的期望收益≈0；公开进展是加状态函数式模块（市场模型 / 终局规划 / 探针 / 开局资金），不是旋钮。③ 考官只有饱和的 Tschinkel 或同族 2700，好想法和坏想法看起来一样。禁止序列拼接仍然成立；模块级添加（读状态、返回调整）才是公开生态的组合方式，header 互相 attribution。本诊断不自动开下一张 `FOUNDATION`/`DIAGNOSTIC`。

公开局复盘（catalog `submission_snapshot.captured_at` **2026-09-14T03:40:34Z**）：aurax7 v4 `56207479` 本地 135 局（含 1 场 VALIDATION 自对弈），公开 **74W/7D/53L**，胜率 0.552；己方现金均值 99876、中位 96362、最小 45555；扩地 3 象限 101 / 4 象限 33。败局对手分散（无单一克星），最大分差 `feel the agi` 10259。v40 `56207467` 只编了 API 窗口 93 局里最近 32 局（`local_raw_only`，snapshot **2026-09-14T03:44:59Z**），**29W/1D/2L**，不能拿 0.91 去比 v4 的 0.55，也不能当成 BT 已收敛；两场负是 `kimuraaa`（分差 25702）和 `Junliang Ye`（1068）。Hungarian 时代 raw 已从 `replay/submissions/` 删除，catalog 仍在。Herd-Safe 2700 的 102 局已 gzip。不轮换、不上传 V41。

2026-09-14 早：生产 git 根仍是 shop-router-0909。CLI submissions `--csv`（`captured_at` **2026-09-14T00:12:36Z**）latest-two 为隔离包 `56207479` aurax7 reactive-v4 **2559.5** 与 `56207467` Ahmed v40 **1770.0**（均 COMPLETE；满 2h 已过；分数仍可动，不轮换）。同拍 `numTotal=47` `numAllowedNow=5`。两包 license UNVERIFIED，不是 git 根生产。操作者预测 v40 最终会靠近 aurax7，**不是**已测收敛。没有 `PLAN_READY` 卡。不搜盘、不改根包、不自动 restore。

2026-09-13 阶段收口（`CARD-PORTFOLIO-STAGE-RESET`，`STOP_AND_REPORT`）：近期 root-0909 的 route remap、孤立 feed、terminal fertilizer、sales-first、wheat top-up 等小修补没有形成可晋级的跨考官闭环改善；它们不再构成可继续搜索的旋钮族。**当前线上安全锚是 latest-two，不是根 0909**：Herd-Safe 2700 `56178485` 与 Two Coins `56176853`。上一次有界观察 `.research/competition-observer/latest.json` 的 `captured_at` **2026-09-13T02:01:38.899647Z** 只各抽到一局（2700 为 1L、Two Coins 为 1W），两者均 `WAITING_FOR_OBSERVATIONS`，不得据此轮换、宣称优劣或写成收敛。Herd-Safe 相对根 0909 的旧 file-mode 探针虽为 6/6（`src/agent/experiments/results/herdsafe_vs_root_probe.json`），但该反向结果只说明完整包值得作为参考，不证明任何组成部分，也不授权复制。Two Coins 的外部许可证结论仍为 UNVERIFIED，不能作为生产来源；但其已上传包的完整夹具现由 `main.py`、`actions.json` 哈希和 seed-0 行为指纹冻结，可作为 latest-two 的审计考官。

本阶段不再开 `PLAN_READY`。下一张生产卡的准入前提是：在 latest-two 的同一机制层找出一个可审计、可观察、能接回原日程的分歧，并给出跨至少两个独立考官的预注册闭环设计。每张卡结束先回答最大不确定性是否下降；连续两张未改善 latest-two-control 的闭环胜率后，必须再次 `STOP_AND_REPORT`，不得自动继续相邻旋钮。上传后的 challenger 至少满足 2 小时、完整对局量、约 8 场败局或预注册样本条件、无错误及 latest-two 安全检查前，一律 `WAITING_FOR_CONVERGENCE`。

latest-two 夹具审计随后确认：Two Coins 与 Herd-Safe 2700 的 `main.py`、`policy.py`、`router.py` 逐规范化字节相同，`actions.json` 解析值相同；唯一行为配置差为 `settings.json` 的 `sale_horizon: 2` 对 `3`。因此不得把 Herd-Safe 的差异归因于番茄、饲料、肥料、牲畜或订单重排——这些层已同时存在于两个包。此结论由 `tests/t0_contract/test_latest_two_fixture_integrity.py` 固定；它是代码血缘/行为身份事实，不是 horizon 3 相对 2 的新闭环价值证据。

已归档的 `CARD-OSS-SALE-WINDOW-H2H` 则给出该唯一差异的**同族诊断**价值证据：`captured_at` **2026-09-12T03:45:19Z / 03:48:40Z / 03:51:56Z**，隔离双座位 H2H 的 train、validation、holdout 三个互斥 8-seed 块中，Herd-Safe 2700（horizon 3）均相对 Two Coins（horizon 2）为 `8W/0D/0L`，Wilson 下界各为 `0.676`，零 crash；原始 JSONL 与预注册现存于 `src/agent/experiments/{prereg,results}/oss_sale_window_h2h/`。该卡 class 为 `DIAGNOSTIC`、明确禁止上传，故只解释为何 2700 已在 latest-two，**不**证明相对外部考官或线上场的提升，也不授权重跑 horizon 邻域。

2026-09-12：生产 git 根仍是 shop-router-0909。`CARD-OSS-LINEAGE-ARENA` 已在分支 `exp/win/oss-lineage-arena` 收为 `DECIDED_ACCEPT_DIAGNOSTIC`（包装循环赛 `captured_at` **2026-09-11T16:14:51Z**：`two_coins_repair` 1.0，`guru_economic` / `soil_livestock` 并列 0.786；交叉板 **2026-09-11T16:19:42Z**：0911 Simple 对 0909 与 Tschinkel 8–0，对 `two_coins_repair` 3–5）。该分支当时未合入 `origin/main`；本次收口已将其中可审计的 OSS DAG 与契约测试选择性并入当前 `main`，arena 结果和临时工作文件仍不作为主线策略授权。Codex 收口时工厂卡仍标 `DRAFT`，线上 CLI **2026-09-12T06:38:58Z** 为 Two Coins `56176853` **2364.4**、Herd-Safe 2700 `56178485` **2484.8**（均 COMPLETE；2700 的 2h 最早 06:29:45Z，分数仍可动，不轮换）。其后本仓从 `origin/main` `52f63e0` 开 `exp/win/0909-loss-mechanisms`：选择性移植工厂为 `DECIDED_ACCEPT_FOUNDATION`，`CARD-0909-LOSS-MECHANISMS` 为 `DECIDED_ACCEPT_DIAGNOSTIC` 并 **STOP_AND_REPORT**。没有 `PLAN_READY` 卡。不搜盘、不改根包、不上传。Kaggle 稳定身份见 `replay_catalog/references/operator-identity.json`（`captured_at` **2026-09-12T05:42:14Z**）：username `hoowoo`，TeamId `16658365`；展示名 `CavaradØssi`，队名 `OnlyFarms`；旧 `TeamNames` `Hoo Woo` 是同一队，不是另一支。榜单/top-tier/普查有效窗现为 **2 天**（截止前 14 天 1 天）。`top-tape-census-2026-09-08.json`（`captured_at` **2026-09-08T23:14:26Z**）为 `STALE:4d`。新鲜榜单 `leaderboard-2026-09-12.json`（`captured_at` **2026-09-12T13:57:40Z**）：榜首 Majkel1337 **3234.6**。本卡 CLI submissions `--csv`（`captured_at` **2026-09-12T13:03:33Z**）：Herd-Safe 2700 `56178485` **2411.2**，Two Coins `56176853` **2355.3**；0909 `56146840` **2064.8** 已出槽，仍作 warm 族谱。分数相对 Codex 那一拍已变，只说明 BT 在动，不轮换。

2026-09-12 早些时候：生产源码仍是根 `main.py` 的 shop-router-0909（侧车 `actions.json` + Apache `LICENSE.txt`）。当时执行 `CARD-0909-LOSS-MECHANISMS`。

2026-09-10：生产源码是根 `main.py` 的 shop-router-0909（侧车 `actions.json` + Apache `LICENSE.txt`）。被替换的买 30 King 冻结在 `tests/fixtures/opponents/king-buy30-sell25/main.py`。`CARD-OSS-0909-ISOLATED-ADOPT` 为 `DECIDED_ACCEPT`，挑战包已上传为 `56146840`。研究下一主方向是自研离线动作表（`CARD-OFFLINE-TAPE-FACTORY`，`DRAFT`），不是再调 King 外壳或开局买麦。2026-09-11 源码核验修正了公开包分类（同 13 盘库不是同策略），未改生产、未开工生成器、未上传。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`，
`captured_at` **2026-09-10T15:07:28Z**）：`56146840` shop-router-0909 PENDING；
`56120209` 买 16/留 0 **1250.5**。King restore `56114315` 已被挤出（操作者授权）。
上传时刻 `2026-09-10 15:07:24` UTC；满 2h 最早 **17:07:24Z**（北京 09-11 01:07）。
禁止按分钟轮换。单场公开败局不锁定该分上限：操作者观察（2026-09-10）`56114304` 早期输给 Kobe BRYANT 后靠后续胜局把分拉回。

种子 `3982–4205`、`4206–4397`、`4400–4411`、`4412–4603` 不重用。`origin/main` 登记的下一未用曾是 `4604`。工厂卡 Stage 0 锁定 `4964–4971`，并跳过 `4604–4963`（操作者本机未合入的 OSS/lineage 工作已跑过该段；写入 `do_not_reuse` 前须另做 seed scan，败局机制卡不重用）。Wilson `4612–4803` 仍未读，本卡不占用。

`CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` 仍为 `DECIDED_REJECT`：开局买麦邻域关闭。
`CARD-KING-SHELF-ARENA` 仍为 `DECIDED_ACCEPT_DIAGNOSTIC`。


<!-- END ORIGINAL rs-068 -->

<a id="rs-069"></a>
<!-- BEGIN ORIGINAL rs-069 -->
## 2. 路线组合看板

| 卡 | class | 状态 |
|---|---|---|
| `CARD-OPPONENT-SHELF` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-EVAL-GATE-PROD-CONTRACT` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` | `PRODUCTION_CANDIDATE` | `DECIDED_REJECT` |
| `CARD-KING-SHELF-ARENA` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OSS-0909-ISOLATED-ADOPT` | `PRODUCTION_CANDIDATE` | `DECIDED_ACCEPT` |
| `CARD-OSS-LINEAGE-ARENA` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC`（证据在 `exp/win/oss-lineage-arena`，未合入本分支基线） |
| `CARD-OFFLINE-TAPE-FACTORY` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-0909-LOSS-MECHANISMS` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OSS-ANCHOR-TRIAGE` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |

`STOP_AND_REPORT`（行为线）：买 32 / 留 5 相对买 30 未能在 Tschinkel + shop-router-0909 上过门。
对照仍为源码买 30。不得把买 32 / 留 5 写入生产。开局买麦邻域关闭。

竞技场完成了生产 King 的货架筛查。商店动作表路线在本样本上明显压过 King，Tschinkel
原版及同指纹行被 King 小幅击败；自己的买 32、买 16 夹具也能击败 King，因此不能把
“打赢 King”当族外晋级门。完整结果与身份补充见 `src/agent/experiments/results/king_shelf_arena/`。
`UNVERIFIED` 行仍只作对手；结果里的许可证审查名单不是采用许可，本卡不开展许可证审查。

`CARD-OSS-0909-ISOLATED-ADOPT` 已过闭环门、替换根包，并以上传 `56146840` 进入公开窗。`CARD-OSS-LINEAGE-ARENA` 已决：包装层第一不是全维冠军；Two Coins 与 Herd-Safe 2700 是两个独立样本，不合成一条策略。Codex 写进 `exp/win/oss-lineage-arena` 的耐久机制（保留可执行骨架、只修销售/库存/订单槽/现金义务/牲畜安全的联动断点）尚未合入本分支的 `MODELING.md` §8.5。研究下一主方向仍是自研离线动作表。`CARD-OFFLINE-TAPE-FACTORY` 已 `DECIDED_ACCEPT_FOUNDATION`（覆盖 Codex 收口时的 `DRAFT`）。`CARD-0909-LOSS-MECHANISMS` 已 `DECIDED_ACCEPT_DIAGNOSTIC` 并停止。开源 `actions.json` 不是训练集。不得在 `exp/win/offline-tape-factory` 或 `exp/win/oss-lineage-arena` 上续做。不得自动再开诊断或 Stage 1。

开源核血缘在 `replay_catalog/references/oss-families.json`，不是研究卡。2026-09-10 已追加 13 盘家族 `tape-shoprouter-first2shops144-plan648-13`，与 4 盘 shopforge 分行。2026-09-14 再追加 Ahmed v39/v41 与 aurax7 reactive-v4 为该 13 盘家族的 `repair` 成员，以及新家族 `tape-shoprouter-0913-first2shops144-plan648-29`。现榜走路普查见
`top-tape-census-*.json`，引用须带 `captured_at`，禁止把名次写进本节当当前状态。
固定 seeds 0–7 是整理回归探针，不是未见样本，不用于 Wilson 推断或策略选择。


<!-- END ORIGINAL rs-069 -->

<a id="rs-070"></a>
<!-- BEGIN ORIGINAL rs-070 -->
## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态特征选择市场订单。它不是统一最优规划器。
公开 notebook 的作者胜率不是公开 BT，也不是本卡指标。可加载 `main.py` 的身份探针是
seed 0 对 PASS 的动作指纹（字段 `g0_pass_digest`）。配对门禁为逐局现金 W/D/L（`>` / `=` / `<`，
无 margin 阈值），再按 seed 取均值。族外面板再把候选与对照的 seed 得分做成 1/0.5/0 配对：
配对平局表示「该 seed 上两边对对手的得分相同」，不是两局现金打平。
历史 `STRICTLY_BETTER` 仍按当时口径阅读。全量配对 `STRICTLY_BETTER` 用来**选最终包**；增量施工的门是「在针对的情境里改善，且不破坏其它已过的情境」。对已收敛磁带做边缘扰动不是加模块。开放环拼接动作序列（任意切点接上下游磁带）不是状态函数式模块组合。饱和考官（Tschinkel 12/12、同族 2700）没有分辨率，不能单独迭代。


<!-- END ORIGINAL rs-070 -->

<a id="rs-071"></a>
<!-- BEGIN ORIGINAL rs-071 -->
## 4. 当前研究卡片

### CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；
  **状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`、`POLICY-01`。
- **Observation**：天梯只给横向强弱；缝合需要知道版本链新增了哪些状态函数机制，
  以及哪些只是 clone、动作序列或作者自述。
- **Assumption**：把 OSS 方案拆成 lineage DAG 节点和机制行，并为每个 inferred
  assumption 绑定可证伪测试，可以把“看起来合理”的故事压成可验证候选队列。
- **Solution**：新增 `oss-mechanism-inventory.json` 与 `tools/oss_mechanism_inventory.py`；
  `mechanism_diff(ahmed_v39, ahmed_v41)` 可列出 `_R124/_R127/_R128` 等新增机制；
  `stitch_queue` 只允许 `state_function`、`ablatable`、有测试且达到最低证据层的行。
- **Refresh / triage**：`oss-kernel-list-2026-09-15-search.json` 与
  `oss-captures-2026-09-15-search.json` 记录了当前 `--search kaggriculture` 刷新。
  v43 未提取 agent；`guru_dynamic` 三锚定位在 high/middle 之间；两个 alperen
  候选不进入下一层。
- **Conclusion boundary**：本卡不上传、不改 `main.py` / `actions.json` / latest-two。
  `guru_dynamic` 只获得“值得另开更大天梯或机制分类卡”的资格；v43 只获得“需要 extractor/static review”
  的待办，不得据标题或作者声称评强弱。
- **证据**：`src/agent/experiments/results/oss_mechanism_inventory_and_anchor_triage/decision.json`。
- **下一步**：`STOP_AND_REPORT`，没有 `PLAN_READY`。后续若要提分，应另起新卡：
  要么对高先验 `state_function` 做探针/消融，要么对 `guru_dynamic` 做更大天梯与机制分类。

### CARD-OSS-ANCHOR-TRIAGE

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；
  **状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`。
- **Observation**：标准考官面板已在 v4 / v5 / V41 层饱和；只打一个强锚又会被非传递性
  和同族局部优势误导。
- **Assumption**：高 / 中 / 弱三锚比单对手更能定位新开源代码所处区间，同时仍足够便宜，
  可作为完整天梯或闭环生产候选门之前的 intake filter。
- **Solution**：`tools/oss_anchor_triage.py` 强制 `kaggle kernels list --competition kaggriculture
  --search kaggriculture` 检索口径、候选源码 SHA-256 guard、重复源码拒绝、恰好三锚角色、
  双座位 seed-cluster 摘要、`SATURATED_NO_RESOLUTION` 标记和 Bradley-Terry-ready 记录。
- **Conclusion boundary**：该卡只修仪器与流程，未跑新开源 outcome-bearing 实验，未分配
  Wilson seed，不上传，不改 production。未来某个候选若通过定位，只能进入完整天梯或
  另起 `PRODUCTION_CANDIDATE`；三锚定位本身不是最终裁判。
- **预算**：未来运行时 `workers` 表示 candidate-anchor pair 并发，上限为 pair 数；
  Windows 默认 1，内存观察稳定后再到 2。每个未来 outcome-bearing run 必须另行预注册
  未用 seed。
- **证据 / 交付**：`src/agent/experiments/prereg/oss_anchor_triage.json`、
  `src/agent/experiments/results/oss_anchor_triage/decision.json`、
  `tools/oss_anchor_triage.py`、`tests/t0_contract/test_oss_anchor_triage.py`。
- **下一步**：`STOP_AND_REPORT`，没有 `PLAN_READY`。下一次实际入库/定位需从最新
  `origin/main` 新开卡，使用当前 Kaggle `--search kaggriculture` 结果、完整 provenance、
  去重后的候选和预注册未用 seed。

### CARD-OSS-V39-MODULE-COMPOSITION

- **class**：原登记 `PRODUCTION_CANDIDATE`；**submission_capable**：当前 `no`；
  **distance_to_upload**：`none`；**状态**：已停止，`STOP_AND_REPORT`。
- **Problem**：`POLICY-01`、`EVAL-01`。历史原结论 `DECIDED_REJECT_TRAIN_SCREEN`
  仅保留在 `status_history`；当前状态为
  `INVALIDATED_INVALID_ASSEMBLY_AND_INCOMPLETE_MEASUREMENT`，不能据此关闭原版模块机制。
- **身份**：前阶段 `CARD-OSS-V41-COMPOSITION` 是完整来源筛查；本阶段是 V39
  上的模块移植。两卡曾在同一分支执行，作为历史执行偏移记录，不再沿此分支开卡。
  找不到本阶段独立且事前可核验的注册文件，标为 `UNREGISTERED_POSTHOC`；不补写。
- **实际候选**：A 为 V39；B 是开局改动 + 重复父层且漏掉 `_r124`；C 是 `_r127`；
  D 是 `_r127+_r128`（依赖组合，非纯 `_r128`）；E 含三层但混入重复父层。
- **证据**：`src/agent/experiments/results/oss_v41_composition/`
  下 `module_composition_decision.json`、`v39_module_train_summary.json`、
  `v39_module_train_screen.jsonl`、`module_manifest.json`、`closeout_audit.json`。
- **边界**：240 局数值有效，B/E 的模块归因无效；C/D 仅终局结果相同。
  validation `5108–5115`、holdout `5116–5123` 均未读，无上传授权。
- **下一优先级**：先在合成状态和 seed-0 工程探针上核验装入层、动作差异和合同错误
  计数，再决定是否另从最新 origin/main 注册一次有界复测。当前只完成静态修复，
  不立即重跑 240 局，不扩组合空间，不因饱和考官宣称最强底盘。

### CARD-OPPONENT-SHELF

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`（可扫描可执行对照）、`OPP-01`（公开买麦标签 ≠ 可执行对手）。
- **假设**：hash 钉死的 IsolatedFileAgent catalog 足以让后续生产卡 `scan` 到 King / Tschinkel / 买 32 / 留 5 / 公开 canonical 家族并真的 spawn。**成立。**
- **唯一变化**：`replay_catalog/opponent_shelf.json`、`tools/isolated_file_agent.py`、`tools/opponent_shelf.py`、git 跟踪 `tests/fixtures/opponents/{q32-buy32-hold5,buy16-hold0}`（引用已有 king/tschinkel 路径，不复制第二份字节）。UNVERIFIED 提取物只在 gitignored `.research/open_source/extracted_agents/`。
- **划分**：seed 0 vs PASS 身份探针；无 Wilson 块。
- **指标**：`python tools/opponent_shelf.py audit` 与 `--include-untracked` 均为 `ok 21 rows`；git 四条 seed 0 vs PASS 指纹互异；默认 `pytest -q` **632 passed, 92 deselected**；根 `main.py` 未改。
- **预算**：离线 720 步身份局；无在线搜索。
- **停止 / 决策**：解不出独立 `main.py` 的记 `not_loadable`，未假装登记。不上传。
- **证据**：`replay_catalog/opponent_shelf.json`；指纹 `src/agent/experiments/results/opponent_shelf/fingerprint.json`；结项 `src/agent/experiments/results/opponent_shelf/decision.json`。seed 0 vs PASS 上 `oss-king-v4e-rc4-public` 与 `king-buy30` digest 相同；`oss-farming-score` / `oss-y3uanm-v4-impact` / `oss-tetsutani-shape-the-shop` 与 `tschinkel-router` 相同；`oss-ahmed-v25` 与 `oss-aurax7-reactive-router` 相同。解不出：`oss-prvsiyan-soil-remembers`、`oss-gluzdov-cow-placement`。
- **下一卡**：无。不得在本分支开消费者。

### CARD-EVAL-GATE-PROD-CONTRACT

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`（配对门禁口径）、生产验收对象（根 King）。
- **假设**：把 `seed_cluster_summary` 改成逐局胜负再按 seed 聚类、把生产指纹/打包扫描对准根 `main.py`、并给 King 最外层 ONLINE PASS，能使验收对象与门禁口径和实际提交包一致。**成立。**
- **唯一变化**：`tools/winrate_gate.py` 聚类规则与懒加载；`tests/t6_stress/test_production_fingerprint.py` 锚点 149105；打包扫描默认包 `main.py`；根 `agent()` 外层 try/except PASS。不改开局买 30 / 卖 25，不上传，不重算历史实验。
- **划分**：无 Wilson 块；seed 0 vs PASS 仅指纹。
- **指标**：默认 `pytest -q` **638 passed, 92 deselected**；指纹/打包/King baseline/winrate_gate 单测；`boundary_scan` / `smoke720` / `package`；King vs PASS seed 0 仍为 **149105.0**。
- **停止 / 决策**：契约修复成立；不授权挑战者。
- **证据**：`src/agent/experiments/prereg/eval_gate_prod_contract.json`；`src/agent/experiments/results/eval_gate_prod_contract/decision.json`。
- **下一卡**：无。

### CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`（train 未过，未进入打包/上传）。
- **状态**：`DECIDED_REJECT`。
- **Problem**：`EVAL-01`。
- **假设**：相对生产买 30，买 32 / 留 5 在锁定的族外面板上对每个对手都 `STRICTLY_BETTER`。**不成立。**
- **唯一变化**：候选开局买 32 / 留 5（夹具 `tests/fixtures/opponents/q32-buy32-hold5/main.py`，提交 `56114304`）；对照为根 `main.py` 买 30 / 卖 25，两侧 IsolatedFileAgent。
- **划分**：train `4206–4269`（64 seed，双座位）。validation `4270–4333` 未读。holdout `4334–4397` 封印未读。
- **面板**：`tschinkel-router` + `oss-shop-router-0909`。seed 0 对 PASS 指纹互异。
- **指标（train）**：Tschinkel 配对 0W/33D/31L，得分 0.258，Wilson `[0.167, 0.377]`，`WORSE`。shop-router-0909 配对 0W/60D/4L，得分 0.469，Wilson `[0.352, 0.589]`，`INCONCLUSIVE`。0 crash。诊断项（不进门）：候选对 Tschinkel 绝对得分 0.453，对照 0.938；候选对 0909 绝对得分 0.000，对照 0.063。
- **W/D/L 口径核对（2026-09-10，train JSONL 重算）**：无 margin 阈值；平局当且仅当现金相等。0909 与 Tschinkel 上 **0 局现金打平**。0909 逐局：买 32 为 0W/0D/128L（最小分差 5204）；买 30 为 8W/0D/120L（seeds `4233, 4248, 4256, 4264` 双座位全胜）。配对 60 平 = 60 个 seed 上两边都输给 0909；配对 4 负 = 上述 4 个 seed 上买 30 赢、买 32 输。Tschinkel 逐局：买 32 为 58W/0D/70L；买 30 为 120W/0D/8L。配对 33 平 = 27 双赢 + 2 双输 + 4 相同中间 seed 均值。口径无误；0909 的 60 平不是评分假象。
- **常设做法**：King 家族变体上传前必须过族外 IsolatedFileAgent 面板；族内镜像 H2H 不能授权上传。开局买麦冻结为买 30 / 卖 25。
- **许可证**：`oss-shop-router-0909` 为 `UNVERIFIED`。诊断显示它对买 30 与买 32 都几乎全胜，但这不授权进包、不授权上传、不授权整包采用。
- **预算**：512 局，约 2915 s。无在线搜索。
- **停止 / 决策**：面板未全过 → `DECIDED_REJECT`。生产保持买 30。不拷贝、不打包、不上传。本出族假设关闭。开局买麦局部扰动关闭。
- **证据**：`src/agent/experiments/prereg/buy32_hold5_out_of_family_panel.json`；`src/agent/experiments/results/buy32_hold5_out_of_family_panel/`。
- **下一卡**：`CARD-KING-SHELF-ARENA`。不得在本分支执行。

### CARD-KING-SHELF-ARENA

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`EVAL-01`（生产 King 对可执行货架行的绝对 W/D/L 摸底）。
- **假设**：根 `main.py` 买 30 对 `replay_catalog/opponent_shelf.json` 每一家可加载 IsolatedFileAgent 行，用未见种子双座位打绝对 seed 聚类 W/D/L，足以排出谁压过生产 King，并标出与 King / Tschinkel 指纹碰撞的同族行。不假设任何一行可进包。
- **唯一变化**：离线竞技场 harness（生产 King 文件代理 vs 货架行）。不改根 `main.py`，不改开局买麦，不上传。
- **输入 / 输出**：货架 catalog + 可加载 `main.py` 路径 → 每行 seed 聚类 W/D/L、Wilson、mean / median margin、`|gap|<100` 占比、指纹家族标签、许可证状态。缺文件记 `not_loadable`，不假装对局。
- **划分**：survey `4400–4411`（12 seed，双座位）。seed 0 vs PASS 只做身份，不是 Wilson 分配。不读 `3982–4205` 与 `4206–4397`。无 holdout；本卡不是晋级门。
- **指标**：逐局现金 `>`/`=`/`<` → 1/0.5/0，再按 seed 取均值；Wilson n = seed 数。主表按绝对 seed 得分排序，**不用**候选相对另一 King 的 `paired_cluster_value`。指纹与 King 或 Tschinkel 相同的行标 `same-fingerprint`，不得算成额外族外胜。median margin 与 `|gap|<100` 只防误读，不宣布领先。
- **门**：0 crash。缺路径跳过。`UNVERIFIED` 可当对手打，**不得**拷进 `src/agent`、根 `main.py` 或 `tests/fixtures/opponents/`。压过 King 的行只进许可证审查名单。CI 缺 gitignored 提取物不得红灯。
- **预算**：约 12 seed × 2 座位 × 可加载行数；断点 JSONL；无在线搜索、无 MCTS。
- **结果**：432 局 = 18 行 × 12 seed × 双座位，全部 DONE；汇总与逐局 JSONL 重算一致。两份缺失源码如实跳过；跳过 King 自身。公开 King 的 seed 聚类 0W/12D/0L 对应逐局 1W/22D/1L，seed 4411 两座位分差 +457 / -457，并非逐局全平。现成聚焦测试 28 passed。货架默认 audit 通过；包含本地提取物的 audit 仅报计划内两份缺失文件，已参赛文件无哈希漂移。完整结果、跳过项、验证范围见 `decision.json`。
- **身份边界**：0909 / seven-turn / tetsutani-market-smart 的整局动作指纹不同，在该 survey 中使 King 获得相同现金，不等于程序相同。另有 30 局 seed 0 互打作为 `UNREGISTERED_POSTHOC` 身份补充，原预注册只列 seed 0 对 PASS；不纳入 432 局筛查、Wilson 排名或晋级证据，不补写预注册。身份原文件没有运行时间字段，结项只记录审计时间，不伪造采集时刻。
- **停止 / 决策**：筛查及候选名单已交付，`DECIDED_ACCEPT_DIAGNOSTIC`。不是实力定级，不授权整包采用、上传或开局买麦调整；本卡不启动许可证审查。
- **环境与判定依据**：引擎 pin `kaggle-environments==1.32.7` 下 IsolatedFileAgent 满 720 局现金。
- **依赖**：`replay_catalog/opponent_shelf.json`、`tools/isolated_file_agent.py`、`tools/winrate_gate.py` 的 `run_game` / `seed_cluster_summary`。
- **未授权**：upload、package、submission_guard、拷贝 UNVERIFIED、开局买麦搜索、把竞技场胜者直接写入生产。
- **证据**：`src/agent/experiments/results/king_shelf_arena/decision.json`、`survey.json`、`survey_games.jsonl`、`cluster_identity.json`；完成细节归档到 `docs/EXPERIMENT_HISTORY.md` 的本卡条目。
- **下一步**：已点名自研离线动作表为下一研究主方向；本卡仍不启动工厂或互打。

### CARD-OSS-0909-ISOLATED-ADOPT

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`（已上传 `56146840`）。
- **状态**：`DECIDED_ACCEPT`。
- **Problem**：`EVAL-01`、`POLICY-01`（跨家族选择器明确不做进本卡）。
- **假设**：隔离的 shop-router-0909 相对当时生产买 30 King，直接 H2H 为 `STRICTLY_BETTER`；双方打 Tschinkel 不是 `WORSE`；双方打 aurax7 为 `STRICTLY_BETTER`。**成立。**
- **唯一变化**：0909 底盘（`main.py` + `actions.json`）加上既有 ONLINE PASS 外壳。不合并 seven-turn / aurax7 / 0908，不调开局买麦。
- **许可证**：`src/agent/experiments/results/oss_0909_isolated_adopt/license_review.json`。页面字段 Apache 2.0（`https://www.kaggle.com/code/yhay81/shop-router-0909`，检查 `2026-09-10T11:42:00Z`）。不覆盖其他 slug。
- **划分**：train `4412–4475`；validation `4476–4539`；holdout `4540–4603`。三门全过，0 crash。
- **对照**：面板锁定时的根买 30 King，现冻结为 `tests/fixtures/opponents/king-buy30-sell25/main.py`。
- **生产**：根 `main.py` + `actions.json` + `LICENSE.txt`。seed 0 vs PASS 奖励 **195736.0**。
- **证据**：`src/agent/experiments/results/oss_0909_isolated_adopt/decision.json`。holdout H2H `STRICTLY_BETTER` 60W/2D/2L，Wilson `[0.871, 0.984]`；vs Tschinkel `INCONCLUSIVE`（`not_WORSE` 过）；vs aurax7 `STRICTLY_BETTER`。
- **下一卡**：`CARD-OFFLINE-TAPE-FACTORY` 已决。禁止按分钟轮换。不在 adopt 分支续做。

### CARD-OFFLINE-TAPE-FACTORY

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`TAPE-01`（录回放与命名分叉搜索合同）、`POLICY-01`（过门后的查表播放器，本卡不改生产）、`EVAL-01`（后续采用卡的考官是 Tschinkel 与商店磁带；本卡不跑闭环门）。
- **假设（Stage 0，可证伪）**：可以把生产 0909 在冻结 seed/seat/对手上的 **submitted** 动作（修补之后）录成 719 步磁带，再用无状态播放器回放，逐步 action JSON 与终局现金都相等。过门只证明工厂管道存在，不证明自研盘强于 0909，不授权上传。**成立。**
- **长期方向（本卡不检验）**：从明确的失败机制出发，离线生成我们自己的经济计划和可执行日程（资金、库存、单位位置、雇工、未完成任务都要接得上），再按经济条件切路线，用独立对手检验新增胜利。生产 `SHOP_PLANS` 给 **15** 个含纱店有序对起了名，其余 **49** 个无纱组合共用默认 plan 0；默认不是缺失。新增路线应回答「哪类公开条件下现有安排反复造成可挽回的失败」，不是把表堆到 64。现金、空闲劳动、损耗用于诊断和搜索辅助；是否采用仍由逐局现金 W/D/L 及其跨对手稳定性决定。同一种子不保证同商店：日终杂草与商店抽取共用随机流，空地数量变了后续商店可能变，分析必须记录实际 `town.unlocked_shops`。公开 notebook 共用 13 盘库，但同盘库不是同策略，也没有公开的整季盘库搜索流程；局部规划、搜索代码和动态执行器已经公开，不能统称为「只有查表」。「复制恢复约 88% 评级」和「榜首玩家的盘最差」都不能关闭本方向。
- **生成器名称**：`connected_schedule_factory`。
- **目标函数（分两层，不得混用）**：
  - **搜索（Stage 1，本卡禁止跑）**：最大化录制对手下的己方终局现金（引擎 `reward`）。
  - **诊断**：空闲劳动、损耗、shed 峰值、`tape_ood` execution no-op。不进采用判定。
  - **采用（更后的卡）**：逐局现金 W/D/L、seed 均值、Wilson n = seed 数。本卡 **不发明** Wilson 阈值，也不对 0909 宣称 `STRICTLY_BETTER`。
- **分叉事件集**：
  - **始终记录**：F1 步 144 前两家商店有序对；F2 该对是否含纱（点名 15 vs plan 0）；F3 步 648 终局切盘；F4 第三家及以后每次商店解锁（记录，Stage 0 不搜索）。
  - **禁止当分叉旋钮**：seed 号、`first_land_day`、`elbow_day`、把 49 个 plan 0 世界补满、假定磁带骨架从不买第四块地、SKU/开局买麦邻域。
- **搜索算法（Stage 1 规格，本卡禁止执行）**：`engine_rollout_beam_at_named_fork`。冻结生产前缀到一个已记录的 F1–F4 事件；展开**预注册**离散 option 集（有限列表，禁止笛卡尔积填夜）；每条 option 用官方引擎打完 719 步；保留 production continuation；按己方终局现金选。衔接失败（现金穿仓、单位动作被静默 no-op 且无法 DIG 修补、雇工/任务接不上）淘汰该 option，不降级乱播。
- **第一张门（Stage 0，本卡唯一授权实现）**：「能录并能回放」，不是「自研盘对 0909 过闭环门」。
- **代码范围（Stage 0）**：新增离线 `tools/tape_factory.py`（record / replay / identity）；T0 `tests/t0_contract/test_tape_factory_record_replay.py`；结果写入 `src/agent/experiments/results/offline_tape_factory/`。加载用 `IsolatedFileAgent`，不 import 根 `main.py` 进工具进程。不改根 `main.py`、`actions.json`、生产修补。
- **OOD 合同**：`tools/tape_ood.py` 已落地。录制产物必须带实际 `unlocked_shops`、plan_id、route_kind；plan 0 不得标 unknown；vs-PASS 标 `builtin_not_eval01`。
- **已锁定的边界**：
  - 线上 1 秒不搜。离线录整局。修补是磁带与观测的胶水。Market-Smart 步 712 最多 256 次候选模拟不是已证明的 1s 预算，不授权抄进生产。
  - 开源 `actions.json`（含 UNVERIFIED，也不把生产 0909 磁带当模仿训练集）不得当训练集；0909 只作生产对照/录制源。
  - 后续采用卡的考官：Tschinkel + 商店磁带族。打赢 King 或族内镜像不够。Stage 0 对手只有 builtin PASS。
  - 本卡不做 C++ 迁移，不做夜间互打排座次，不调开局买麦，不上传，不跑 Stage 1 beam。
- **划分**：
  - 身份：seed 0 vs PASS（不写入 `do_not_reuse`）。锚点奖励 **195736.0**，行为指纹 `f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9`。
  - Stage 0 录回放：`4964–4971`（8 seed × 双座位 × PASS × record+replay）。无 validation/holdout。不重用 `3982–4603`。不占用未读 Wilson `4612–4803`。`4604–4963` 本卡跳过，不重用。
- **指标**：逐步 submitted action JSON 相等；终局现金差 `=0`；`DONE/DONE`；0 crash / 0 illegal；seed 0 vs PASS 指纹与奖励匹配。不报配对胜率。
- **墙钟 / 进程 / 断点**：`CARD-OSS-0909-ISOLATED-ADOPT` 三门约 1920 局 / 约 3 小时 → 约 **5.6 秒/局**。Stage 0：8×2×1×2 = **32** 局；单进程约 32×5.6s ≈ 3.0 min，按两倍留量 **≤10 min**。1 个 worker 起步；Windows `spawn`；JSONL 按局追加；心跳写进程、当前局、开始时刻。RSS 达物理内存 75% 则停止扩并发。禁止用搜索 option 积填满剩余墙钟。
- **结果（Stage 0）**：`python tools/tape_factory.py stage0`，`captured_at` **2026-09-12T11:47:35Z**。身份 seed 0 vs PASS：digest `f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9`，奖励 **195736.0**，719 步，`named_yarn` plan 8。录回放 `4964–4971` 双座位 vs PASS：**16/16** 逐步 action 与终局现金相等，0 crash / 0 illegal，全部 `DONE/DONE`。墙钟 **91.841 s**（限额 10 min）。这 16 局路线均为 in-support `default_plan_0`；含纱路径由身份探针覆盖，不把 Stage 0 块写成「未见纱店」。seed 4970 两座位现金不同（199809 vs 202148），座位不是冗余。根 `main.py` 未改；Stage 1 未跑。
- **停止 / 决策**：Stage 0 过门 → `DECIDED_ACCEPT_FOUNDATION`。**本分支停止。** 不是对 0909 的策略胜利，不授权上传。
- **交付**：预注册 `src/agent/experiments/prereg/offline_tape_factory.json`；录回放 JSONL + 16 盘磁带 + `decision.json`；T0。不交付新 `actions.json`、不交付 beam 日志。
- **未授权**：Stage 1 搜索、拷贝公开磁带当训练、C++、夜间互打、改根包、上传、把 Stage 0 绿灯当成对 0909 的策略胜利。
- **证据**：`src/agent/experiments/results/offline_tape_factory/{decision.json,identity.json,games.jsonl,heartbeat.json,tapes/}`。
- **下一卡**：`CARD-0909-LOSS-MECHANISMS` 已决。不得在 `exp/win/offline-tape-factory` 续做。

### CARD-0909-LOSS-MECHANISMS

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`TAPE-01`（为后续搜索准备有限 option 草稿）、`EVAL-01`（败局须来自考官或公开对局，不是 PASS）。
- **假设**：0909 的可恢复失败集中在少数命名公开状态机制，而不是 seed 身份。分层计数足以写出 ≤8 条 option 草稿。**部分成立**：公开败局足够写出草稿，但多数命名旗标在全部 82 局 0909 败局里都亮，不是败局特有；真正分得开的是番茄（我方败局 0）和 execution no-op（我方败局 82/82）。
- **唯一变化**：离线诊断工具 `tools/loss_mechanisms.py`。用 IsolatedFileAgent 加载根 0909。不改根包。
- **划分**：不占新 Wilson 种子。闭环层只复录已消耗 `4412–4603` 上 JSONL 已有的绝对败局（Tschinkel 2、King 26，28/28 奖励吻合，墙钟 149.047 s）。
- **证据层**：公开 0909 `56146840` 败局 82 局为主层（开放环；TeamNames 仍为旧名 `Hoo Woo`）。latest-two `56178485` / `56176853` 另 87 局只加注。top-10 最近 3 局作现玩对照（`top-live-2026-09-12.json`，`captured_at` **2026-09-12T13:57:40Z**）。另采 top-10 现金败局 69 局（每队最多 8，扫描最近 20 场公开局；榜首 Majkel1337 20 场里只有 1 负）。King 闭环只加注。Stage 0 vs-PASS 不是主层。
- **指标 / 草稿**：准入规则未改。8 条草稿：`production_continuation`，然后 F1 / F3 / F4 / `cow_sheep_swap` / `execution_noop` / `feed_gap` / `labor_schedule`（各 82 公开败局）。`tomato_invest` 与 `idle_labor` 在 0909 公开败局里为 0，**不得进草稿**。top-10 败局的**胜者**座位 `tomato_invest` 51/69、`execution_noop` 仅 9/69：这是「别人怎么赢现榜」的开放环对照，不是模仿训练集，也不是 EVAL-01。
- **身份**：匹配队名 `OnlyFarms` / 旧名 `Hoo Woo`；禁止把展示名 `CavaradØssi` 当 `TeamNames`。
- **停止 / 决策**：`DECIDED_ACCEPT_DIAGNOSTIC`。**STOP_AND_REPORT**。根包未改。Stage 1 未跑。不得自动开下一张 `FOUNDATION`。
- **未授权**：beam、改根包、上传、把开放环写成配对门、拷贝开源盘或 top-10 磁带。
- **证据**：`src/agent/experiments/results/0909_loss_mechanisms/{decision.json,option_draft.json,public_losses.json,top_tier_losses.json,closed_loop_rerecord.json}`；`replay_catalog/references/{top-live-2026-09-12.json,leaderboard-2026-09-12.json,top-live-losses-2026-09-12.json,operator-identity.json}`。


<!-- END ORIGINAL rs-071 -->

<a id="rs-072"></a>
<!-- BEGIN ORIGINAL rs-072 -->
## 5. 滚动目标与计划模式

公开可执行父底盘上的本轮**模块级组合**已在 train screen 失败收口；
V43 late-economy 候选也因未发生注册的 day 18+ 动作变化而收口为
`DECIDED_INCONCLUSIVE_TRAIN_GATE`；当前没有 `PLAN_READY` 卡。下一步须重新进行 portfolio review，不能自动
继续 opening、grain 或 service 邻域。V39/V41 均不因此进入 production 或上传。
工厂 FOUNDATION + 败局 DIAGNOSTIC 的结果仍只作输入，不在旧分支续做。买 32 /
留 5 与开局买麦邻域关闭。
两文件互打必须用 IsolatedFileAgent。seed 0 对 PASS 指纹等于 Tschinkel 或 King 的开源行
不得拿来凑族外对照。


<!-- END ORIGINAL rs-072 -->

<a id="rs-073"></a>
<!-- BEGIN ORIGINAL rs-073 -->
## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。


<!-- END ORIGINAL rs-073 -->

