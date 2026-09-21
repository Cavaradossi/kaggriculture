# Historical records: market

> ARCHIVED: 原记录逐段保留。旧文中的当前状态、PLAN_READY、执行指令和榜单只属于原时点，不构成现行授权。
> 路线解释和结论更正见 [研究历史索引](../EXPERIMENT_HISTORY.md)，当前状态见 [RESEARCH](../RESEARCH.md)。
> 原文中的仓库路径以仓库根目录为基准；缺少 captured_at/source/kind 的外部观察不可引用。

## 本卷目录

- [2026-09-17 - Pipe7 race lost planned-window rejected at instrumentation](#eh-010)
- [2026-09-17 - Pipe7 race mirror rejected at instrumentation](#eh-011)
- [2026-09-17 — Pipe7 R95→R97 event link accepted as diagnostic](#eh-013)
- [2026-09-17 — Pipe7 R95 replenishment cycle rejected at instrumentation](#eh-014)
- [2026-09-17 — Pipe7 R95-neutral round-trip rejected at strict Stage S](#eh-015)
- [2026-09-17 — Pipe7 R95 ablation rejected at strict Stage S](#eh-016)
- [2026-09-17 — Pipe7 overflow quote order rejected at instrumentation](#eh-017)
- [2026-09-17 — Pipe7 product-scoped sale race rejected at instrumentation](#eh-018)
- [2026-09-17 — Pipe7 step-1 WHEAT netting](#eh-022)
- [2026-09-16 CARD-V45-ROBUST-OPENING-TRANSACTION](#eh-025)
- [2026-09-16 CARD-V45-COMMITMENT-FINANCE-MACRO](#eh-026)
- [2026-09-16 CARD-V45-SHORT-WINDOW-TEACHER-SEARCH](#eh-027)
- [2026-09-16 CARD-H5-SALE-RACE-RELEASE-CONFIRMATION](#eh-028)
- [2026-09-16 CARD-LEDGER-PRUNED-SALE-RACE-CONTINUATION](#eh-029)
- [20. Cohort-control standalone risk gate rejected（2026-08-15）](#eh-056)
- [2026-09-16 CARD-LATE-PRODUCTION-CASHFLOW-DIAGNOSTIC and CARD-V44-PRODUCTION-CASHFLOW-HEAD](#eh-072)
- [当前研究卡状态（2026-09-19，purchase feasibility census：没有任何采购被现金挡下）](#rs-012)
- [当前研究卡状态（2026-09-19，wheat book profitability：缺口不在市场倒手，在实物产出）](#rs-013)
- [当前研究卡状态（2026-09-19，top tier cash provenance：榜首那一档并没有比我们多做什么）](#rs-015)
- [当前研究卡状态（2026-09-19，cash conversion attribution：缺口是「做多大仓」而不是「怎么排单」）](#rs-019)
- [当前研究卡状态（2026-09-19，front-loaded sale release Stage 0）](#rs-024)
- [当前研究卡状态（2026-09-17，Pipe7 race lost planned-window）](#rs-039)
- [当前研究卡状态（2026-09-17，Pipe7 race mirror）](#rs-040)
- [当前研究卡状态（2026-09-17，Pipe7 R95→R97 bounded carry）](#rs-043)
- [当前研究卡状态（2026-09-17，Pipe7 R95→R97 event attribution）](#rs-044)
- [当前研究卡状态（2026-09-17，Pipe7 R95 replenishment cycle）](#rs-045)
- [当前研究卡状态（2026-09-17，Pipe7 R95-neutral round-trip）](#rs-046)
- [当前研究卡状态（2026-09-17，Pipe7 R95 ablation）](#rs-047)
- [当前研究卡状态（2026-09-17，Pipe7 overflow quote order）](#rs-048)
- [当前研究卡状态（2026-09-17，Pipe7 product-scoped sale race）](#rs-049)
- [当前研究卡状态（2026-09-16，Pipe7 step-1 wheat netting）](#rs-053)
- [当前研究卡状态（2026-09-16，V45 robust opening transaction）](#rs-057)
- [当前研究卡状态（2026-09-16，V45 commitment-finance macro）](#rs-058)
- [当前研究卡状态（2026-09-16，V45 short-window teacher search）](#rs-059)
- [当前研究卡状态（2026-09-16，自研 h5 release confirmation）](#rs-060)
- [当前研究卡状态（2026-09-16，自研 ledger-pruned continuation）](#rs-061)
- [当前研究卡状态（2026-09-16，自研 cashflow）](#rs-062)
- [登记建造卡第十六张：收入前置、承诺后置的资金桥整季计划（2026-09-20 10:58Z，`CARD-SEASON-PLAN-FUNDING-BRIDGE-20260920`）](#rs-077)
- [第十八卡：卖出价格路径标定（2026-09-20 13:00Z，`DECIDED_INCOME_LINE_IS_DRAIN_AND_SHED_TIMING_NOT_THE_PRICE_CURVE`，DIAGNOSTIC）](#rs-080)

<a id="eh-010"></a>
<!-- BEGIN ORIGINAL eh-010 -->
## 2026-09-17 - Pipe7 race lost planned-window rejected at instrumentation

- **Card / branch**: `CARD-PIPE7-RACE-LOST-PLAN` /
  `exp/win/pipe7-race-lost-plan`; `PRODUCTION_CANDIDATE`, submission capable only
  if all gates passed.
- **Question**: whether replacing Pipe7's broad lost-race trigger with a
  planned-window preemption trigger could avoid false horizon escalation while
  preserving true sale-race response.
- **Protocol**: fresh instrumentation seeds `6204–6207`, both seats, opponents
  Tschinkel, King, and Two Coins. Rewards were not used for selection; later
  Stage P, validation, Stage S, and Pipe7 promotion blocks were unread pending
  instrumentation.
- **Result**: 24/24 games completed DONE/DONE with zero hard failure and zero
  `rlp_errors`, but no broad lost-race evidence, no strict planned-window event,
  and zero same-protocol action differences.
- **Decision**: `DECIDED_REJECT_INSTRUMENTATION_NO_LOST_RACE_OR_BEHAVIOR`. Stop
  before Stage P; seeds `6208–6247` remain unread and closed. No production,
  package, upload, or latest-two change.
- **Evidence**: `src/agent/experiments/results/pipe7_race_lost_plan/instrumentation.json`.


<!-- END ORIGINAL eh-010 -->

<a id="eh-011"></a>
<!-- BEGIN ORIGINAL eh-011 -->
## 2026-09-17 - Pipe7 race mirror rejected at instrumentation

- **Card / branch**: `CARD-PIPE7-RACE-MIRROR` /
  `exp/win/pipe7-race-mirror`; `PRODUCTION_CANDIDATE`, submission capable only
  if all gates passed.
- **Question**: whether a self-developed Pipe7-native step-1 equal-money mirror
  gate could latch the existing race horizon to 24 without changing opening,
  routes, `_race_lost`, product scope, or reserve logic.
- **Protocol**: fresh instrumentation seeds `6160–6163`, both seats, opponents
  Tschinkel, King, and Two Coins. Rewards were not used for selection; later
  Stage P, validation, Stage S, and Pipe7 promotion blocks were unread pending
  instrumentation.
- **Result**: 24/24 games completed DONE/DONE with zero hard failure and zero
  `mirror_errors`, but `mirror_positive_seed_clusters=0` and
  `same_protocol_action_differences=0`.
- **Decision**: `DECIDED_REJECT_INSTRUMENTATION_NO_MIRROR_OR_BEHAVIOR`. Stop
  before Stage P; seeds `6164–6203` remain unread and closed. No production,
  package, upload, or latest-two change.
- **Evidence**: `src/agent/experiments/results/pipe7_race_mirror/instrumentation.json`.


<!-- END ORIGINAL eh-011 -->

<a id="eh-013"></a>
<!-- BEGIN ORIGINAL eh-013 -->
## 2026-09-17 — Pipe7 R95→R97 event link accepted as diagnostic

- **Card / branch**: `CARD-PIPE7-R95-R97-EVENT-ATTRIBUTION` /
  `exp/win/pipe7-r95-r97-event-attribution`; `DIAGNOSTIC`, not submission capable.
- **Question**: are WHEAT units removed by day-10/11 R95 temporally associated
  with later R97 emergency buys, rather than only an aggregate telemetry correlation?
- **Protocol**: behavior-neutral wrappers replayed the already-consumed R95-ablation
  identities `5888–5915`; each wrapper was checked step-by-step against its frozen
  lineage. Rewards were neither read nor stored, and the data are not independent.
- **Result**: 336/336 lineage games DONE, zero identity difference/error, 168/168
  pairs complete. Parent R95 removed 1,638 units; parent/ablation R97 additions were
  183/25. Block deltas were `+12/+46/+70/+30`; opponent deltas were `+50/+54/+54`.
  All 118 positive-delta pairs had an earlier actual parent trim.
- **Decision**: `DECIDED_ACCEPT_DIAGNOSTIC_EVENT_LINK`. The evidence supports one
  fresh production candidate around the first later R97 physical demand, but does
  not authorize a threshold, full R95 removal, promotion, or upload.
- **Evidence**: `src/agent/experiments/results/pipe7_r95_r97_event_attribution/`.


<!-- END ORIGINAL eh-013 -->

<a id="eh-014"></a>
<!-- BEGIN ORIGINAL eh-014 -->
## 2026-09-17 — Pipe7 R95 replenishment cycle rejected at instrumentation

- **Card / branch**: `CARD-PIPE7-R95-REPLENISHMENT-CYCLE` /
  `exp/win/pipe7-r95-replenishment-cycle`; `PRODUCTION_CANDIDATE`.
- **Question**: can R95 reserve exact frozen-route WHEAT demand through the next
  planned positive WHEAT buy, reducing later R97 emergency purchases without a
  numeric horizon search?
- **Attempt 1**: 24/24 DONE, but a fixed terminal bound exceeded Pipe7's
  719-action route in 18 calls. The fail-closed result had zero extensions and is
  preserved as `instrumentation_attempt1.json`.
- **Corrected instrumentation**: 24/24 DONE, zero hard/runtime/attribution error;
  18 reserve extensions across 3/4 seed clusters, but zero same-observation action
  differences. Candidate and shadow Pipe7 R97 supply buys were both 84 units.
- **Decision**: `DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE`. The
  semantic reserve changed, but the parent BUY ceiling made it behaviorally inert
  on the registered panel. No reward was read.
- **Data boundary**: Stage P `5980–5995`, Stage S `5996–6003`, and direct Pipe7
  promotion `6004–6019` stayed unread and are closed. Production, package, online
  submissions, and latest-two were unchanged.
- **Evidence**: `src/agent/experiments/results/pipe7_r95_replenishment_cycle/`.


<!-- END ORIGINAL eh-014 -->

<a id="eh-015"></a>
<!-- BEGIN ORIGINAL eh-015 -->
## 2026-09-17 — Pipe7 R95-neutral round-trip rejected at strict Stage S

- **Card / branch**: `CARD-PIPE7-R95-NEUTRAL-ROUNDTRIP` /
  `exp/win/pipe7-r95-neutral-roundtrip`; `PRODUCTION_CANDIDATE`.
- **Question**: can the benefit of full R95 removal be isolated to its temporary
  shared-market quote path while retaining Pipe7's own physical continuation?
- **Implementation**: when R95 reduced BUY WHEAT `Q` to `q`, a pinned no-opponent
  simulator required exact cash/shed/market equality before restoring BUY `Q`
  and appending SELL `Q-q`. Unknown or unequal states returned exact Pipe7.
- **Instrumentation**: two failed measurement attempts are preserved: attempt 1
  was a missing-name runtime fail-closed; attempt 2 misclassified expected
  certificate rejection as error. The frozen repair produced 24/24 DONE, 24
  accepted events / 120 units across 4/4 clusters, 24/24 next-step shed parity,
  and zero hard/certificate/parity/runtime error.
- **Stage P**: train was 4W/4D/0L, mean `+0.708`, CVaR10 `0`; validation was
  3W/5D/0L, all three opponent scores `0.6875`, mean `+1.083`, CVaR10 `0`.
- **Stage S / decision**: 3W/5D/0L, score `0.6042`, mean `+0.625`, CVaR10
  `0`, zero hard failure, but Wilson95 low `0.2898`: `DECIDED_REJECT_STAGE_S_WILSON`.
  Tschinkel was saturated at 0W/8D.
- **Interpretation**: the certified market-only effect is consistently nonnegative
  but tiny. It does not explain most of the full R95-ablation gain, which more
  likely comes from the physical continuation of extra WHEAT.
- **Data boundary**: direct Pipe7 promotion `5960–5975` stayed unread and is
  closed. Production, package and upload were unchanged.
- **Evidence**: `src/agent/experiments/results/pipe7_r95_neutral_roundtrip/`.


<!-- END ORIGINAL eh-015 -->

<a id="eh-016"></a>
<!-- BEGIN ORIGINAL eh-016 -->
## 2026-09-17 — Pipe7 R95 ablation rejected at strict Stage S

- **Card / branch**: `CARD-PIPE7-R95-ABLATION` / `exp/win/pipe7-r95-ablation`;
  `PRODUCTION_CANDIDATE`.
- **Question**: does preserving the complete pre-R95 parent action outperform
  Pipe7's day-10/11 WHEAT replenishment trim without adding another parameter?
- **Implementation**: one reversible source transform disabled exactly the R95
  wrapper. Every preceding and following Pipe7 layer remained frozen.
- **Instrumentation**: `5888–5891`; 24/24 `DONE/DONE`, zero hard/candidate/
  attribution failure, 72 action differences in 2/4 seed clusters. Every first
  difference only preserved a larger parent WHEAT BUY.
- **Stage P**: train `5892–5899` was 8W/0D/0L, mean `+16.25`, CVaR10 `+1.0`;
  validation `5900–5907` was 5W/3D/0L, mean `+12.92`, CVaR10 `-6.4`. All
  opponent scores were at least 0.5 and both non-inferiority gates passed.
- **Stage S / decision**: `5908–5915` was 6W/2D/0L, score `0.7917`, mean
  `+14.92`, CVaR10 `-5.2`, zero hard failure. Overall Wilson95 lower bound was
  only `0.4471`, failing the preregistered strict `>0.5` gate:
  `DECIDED_REJECT_STAGE_S_WILSON`.
- **Data boundary**: direct Pipe7 promotion `5916–5931` stayed unread and is
  closed. Production, package and upload were unchanged.
- **Evidence**: `src/agent/experiments/results/pipe7_r95_ablation/`.


<!-- END ORIGINAL eh-016 -->

<a id="eh-017"></a>
<!-- BEGIN ORIGINAL eh-017 -->
## 2026-09-17 — Pipe7 overflow quote order rejected at instrumentation

- **Card / branch**: `CARD-PIPE7-OVERFLOW-QUOTE-ORDER` /
  `exp/win/pipe7-overflow-quote-order`; `PRODUCTION_CANDIDATE`.
- **Question**: after R148 certifies fixed overflow-release quantities, can only
  its appended multi-product SELL block be ordered by pinned immediate unit-path
  revenue while preserving the original prefix and complete parent continuation?
- **Implementation**: a suffix wrapper retained field commands, original market
  prefix, products and quantities. Candidate and shadow Pipe7 consumed the same
  observation; only candidate actions entered the game.
- **Instrumentation**: seeds `5844–5847`, both seats, Tschinkel / King / Two
  Coins. All 24 games were `DONE/DONE`, with zero hard, candidate, parity or
  warehouse-contract error.
- **Decision**: R148 produced no multi-product release in this panel, hence zero
  eligible reorder and zero same-observation action difference. The preregistered
  reachability gate failed: `DECIDED_REJECT_INSTRUMENTATION_NO_MULTI_PRODUCT_TRIGGER`.
- **Data boundary**: `5848–5887` stayed unread and is closed. Production,
  package and upload were unchanged.
- **Evidence**:
  `src/agent/experiments/results/pipe7_overflow_quote_order/instrumentation.json`.


<!-- END ORIGINAL eh-017 -->

<a id="eh-018"></a>
<!-- BEGIN ORIGINAL eh-018 -->
## 2026-09-17 — Pipe7 product-scoped sale race rejected at instrumentation

- **Card / branch**: `CARD-PIPE7-PRODUCT-RACE-SCOPE` /
  `exp/win/pipe7-product-race-scope`; `PRODUCTION_CANDIDATE`.
- **Question**: can EXP283's global post-race horizon latch be restricted to the
  actually evidenced product while preserving inherited 8/24 values and the
  parent continuation?
- **Implementation**: the public inventory, town-consumption and own-drop/no-own-sale
  evidence became a product set. Only evidenced products received horizon 24;
  other race products retained horizon 8. Candidate and shadow Pipe7 consumed
  the exact same observation each step; only candidate actions entered the game.
- **Instrumentation**: seeds `5800–5803`, both seats, Tschinkel / King / Two
  Coins. All 24 games were `DONE/DONE`, with zero hard failure and zero scope
  error. Product-local detection recorded 65 evidence events across 4/4 seed
  clusters; two events occurred under the clone-gated scope.
- **Decision**: candidate and same-observation shadow Pipe7 produced zero action
  differences across all games and steps. The deployable behavior-difference
  gate failed: `DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE`.
- **Data boundary**: `5804–5843` stayed unread and is closed. Production,
  package and upload were unchanged.
- **Evidence**:
  `src/agent/experiments/results/pipe7_product_race_scope/instrumentation.json`.


<!-- END ORIGINAL eh-018 -->

<a id="eh-022"></a>
<!-- BEGIN ORIGINAL eh-022 -->
## 2026-09-17 — Pipe7 step-1 WHEAT netting

- **Card / branch**: `CARD-PIPE7-STEP1-WHEAT-NETTING` /
  `exp/win/pipe7-step1-wheat-netting`.
- **Question**: can Pipe7's exact step-1 `SELL WHEAT 13` then
  `BUY_PRODUCT WHEAT 5` prefix be replaced by algebraic `SELL WHEAT 8` while
  proving the full parent continuation reconnects from online-observable state?
- **Preregistered change**: one candidate, no quantity grid; transform only when
  a pinned-engine completion bound proves both parent orders complete for the
  declared opponent-order envelope. Otherwise execute Pipe7 unchanged.
- **Instrumentation**: seeds `5688–5691`, both seats, Tschinkel / King / Two
  Coins; 24 games, all `DONE/DONE`, zero hard failures. All 24 live parent
  actions matched the eligible prefix, but the proof returned `unknown` in
  24/24, yielding zero transforms and zero behavior-different seed clusters.
  Rewards were neither stored nor used for selection.
- **Decision**: `DECIDED_REJECT_INSTRUMENTATION_NO_PROVABLE_TRANSFORM`.
  Requested quantities are not assumed to be completed quantities. Stage P and
  every later block stayed unread and were closed. No production, package or
  upload change.
- **Evidence**:
  `src/agent/experiments/results/pipe7_step1_wheat_netting/instrumentation.json`.



<!-- END ORIGINAL eh-022 -->

<a id="eh-025"></a>
<!-- BEGIN ORIGINAL eh-025 -->
## 2026-09-16 CARD-V45-ROBUST-OPENING-TRANSACTION

- **分支 / 父包**：`exp/win/v45-robust-opening-transaction`，source-locked V45
  `2536d41e…f210d94`；机制对照和预注册时 promotion control 均为 V45。
- **预注册**：`a4a2c93`，执行语义澄清 `10539af`，均先于实现和 outcome run。唯一变化限定为
  step-0 结构事务；数量只从 40 个已见、hash-verified replay teacher 前缀导出。
- **工具身份修复**：父包/replay 动作门发现旧 `obs_codec` 在 player 1 初始 observation 遗失
  `step`，会使手动读取初始 state 的隔离代理安全 PASS。修复后要求两个座位的 V45 前两步精确
  复现 replay；h5 vs V45 用相同 16 个 cell 重跑后双方现金和 outcome `16/16` 逐行一致，故其
  `0W/0D/16L` 否决不受影响。其它旧证据不从这一次审计泛化。
- **teacher**：40/40 raw hash 通过，17 个对手首回合 market 家族，17 个冻结数量，63 个候选。
  single/split neutral 在首个反事实 cash delta 为 `0`；carry-feed 为 `+145` 但 physical state
  不等价；legacy obligation 未完全执行订单。0 个候选通过联合硬门。
- **决定**：`DECIDED_REJECT_TEACHER_GATE`。本卡未读闭环 seed；并行 Pipe7 卡后来消费
  `5554–5569`，使本卡预留的 `5560–5569` 外部污染；`5570–5599` 仍未读但关闭。不上传、
  不改 production、不在本分支放宽门槛。证据：
  `src/agent/experiments/results/v45_robust_opening_transaction/teacher.json`。


<!-- END ORIGINAL eh-025 -->

<a id="eh-026"></a>
<!-- BEGIN ORIGINAL eh-026 -->
## 2026-09-16 CARD-V45-COMMITMENT-FINANCE-MACRO

- **分支 / 父包**：`exp/win/commitment-finance-macro`，source-locked V45
  `2536d41e…f210d94`。唯一变化是为下一回合已验证 PLANT 缺种，联合提前父包 24 回合内
  已计划销售并购买精确种子缺口；parent continuation 永远保留。
- **预注册**：`a9cfaff` 先于实现和 outcome run。五个冻结 option；instrumentation、train、
  validation、holdout、V45 promotion H2H 依次封存。
- **instrumentation**：`5510–5513`，24 局；2/4 seed clusters 有潜在缺种，1/4 需融资，
  0 failure，允许进入 Stage P。
- **Stage P train**：`5514–5521`；parent 与每个非父 option 各 48 局。四个非父 option 全部
  `changed_seed_clusters=0/8`，paired score `0.5` 全由 ties 产生，hard errors 0。
- **决定**：`DECIDED_REJECT_STAGE_P_NO_TRIGGER`。并行 Pipe7 卡后来误读 `5522–5532`，污染原
  validation/holdout 前缀；`5533–5553` 仍未读但关闭。不上传，不放宽 trigger，不在本分支开下一卡。
  证据：`src/agent/experiments/results/v45_commitment_finance_macro/decision.json`。


<!-- END ORIGINAL eh-026 -->

<a id="eh-027"></a>
<!-- BEGIN ORIGINAL eh-027 -->
## 2026-09-16 CARD-V45-SHORT-WINDOW-TEACHER-SEARCH

- **Class/status**: `DIAGNOSTIC`;
  `DECIDED_REJECT_TEACHER_GATE_WITH_IMPLEMENTATION_LIMIT`.
- **Question**: can one of seven frozen day-23-to-day-27 market macros produce
  a positive fixed-opponent V45 teacher oracle gap while retaining the source
  continuation? Five already-seen, high-action-similarity loss episodes were
  explicitly teacher-train inputs; no validation, holdout, or win-rate claim.
- **Result**: 35 games, 0 failures, no passing option. Reordering existing
  sells by current value was effectively neutral (`mean=-1.2`, `max=+3`);
  feed reserve, one-day sell advance/delay, and discretionary-buy deferral all
  regressed every window, with mean deltas from `-4699.6` to `-26239.2`.
- **Implementation limit**: `coupled_advance_and_defer` omitted its defer-buy
  component and therefore cannot support a conclusion about that intended
  coupled macro. It was not repaired and rerun post hoc because every correctly
  implemented option already failed the preregistered teacher gate.
- **Decision**: reject the tested market-window transforms and stop. This does
  not close broader coupled production/routing/inventory planning. No package,
  production change, closed-loop claim, or upload.
- **Evidence**:
  `src/agent/experiments/results/v45_short_window_teacher_search/`.


<!-- END ORIGINAL eh-027 -->

<a id="eh-028"></a>
<!-- BEGIN ORIGINAL eh-028 -->
## 2026-09-16 CARD-H5-SALE-RACE-RELEASE-CONFIRMATION

- **Class/status**: `PRODUCTION_CANDIDATE`; `UPLOADED_WAITING_PUBLIC`.
- **Frozen candidate**: self-developed h5 source SHA-256
  `bb352cc94f6ea1966b5efd00b506d775dc937b875ae8f767042fd718d71585b3`;
  no behavior or threshold changed after preregistration.
- **Fresh confirmation**: seeds `5472–5479`, both seats, three heterogeneous
  examiners; `13W/10D/1L` opponent×seed clusters, paired score `0.75`, Wilson95
  lower `0.551002`, opponent scores `1.0/0.5625/0.6875`, mean margin
  `+237.583`, CVaR10 `-2`, 0 failures and 0 non-trigger action mismatches.
- **Release**: default `777 passed`; release `67 passed`; boundary and isolated
  package smoke passed. Canonical package v3
  `8873d224ed6510435799b2cd63ae7cd3ec691ebee7bf40016823272f09357152`;
  behavior fingerprint
  `656d078f6d6e92f568c461daa9dd6d8d78747d57daa948cfbe4cdb93941f54e3`;
  submission guard allowed a novel challenger.
- **Upload**: submission `56277621` at
  `2026-09-16T11:37:48.727000+00:00`; initial CLI observation
  `2026-09-16T11:38:22.4534953Z` was `PENDING` with no score, latest-two
  `{56277621, 56266203}`. Earliest 2h review is
  `2026-09-16T13:37:48.727000+00:00`; no early rotation is authorized.
- **Evidence**:
  `src/agent/experiments/results/h5_sale_race_release_confirmation/`.
- **Post-upload correction**: the release card used V44/heterogeneous examiners
  for mechanism confirmation but omitted the strongest in-slot V45 promotion
  control. A separately recorded `UNREGISTERED_POSTHOC` direct H2H on seeds
  `5500–5507`, both seats, was `0W/0D/16L`, 8/8 seed clusters lost, mean margin
  `-2497.2`, 0 crashes. Current status is
  `UPLOADED_FAILED_PROMOTION_CONTROL`; the original upload remains historical,
  but h5 is not eligible to retain or regain a latest-two slot. Evidence:
  `src/agent/experiments/results/h5_vs_v45_promotion_control/`.


<!-- END ORIGINAL eh-028 -->

<a id="eh-029"></a>
<!-- BEGIN ORIGINAL eh-029 -->
## 2026-09-16 CARD-LEDGER-PRUNED-SALE-RACE-CONTINUATION

- **Class/status**: `PRODUCTION_CANDIDATE`;
  `DECIDED_ACCEPT_INTERNAL_NO_UPLOAD_AUTHORIZATION`.
- **Unique change**: source-locked V43 plus a public-observation clone gate that
  raises the native sale-reservation horizon from 4 to one frozen value. The
  offline LEDGER-FEAS filter is three-state/fail-open, never ranks plans, and
  production imports no ledger code.
- **Ledger calibration**: 20 pinned-engine micro scenarios / 140 options;
  80 exact-equivalent options pruned (57.1429%), 0 false-prunes, engine-best
  retention 1.0. Measured filtered pipeline `0.889750s` versus unfiltered
  rollouts `2.039713s` on this micro-grid only.
- **Stage P**: train seeds `5448–5455` selected horizon 5 from `{4,5,6,7,8}`;
  paired score `0.770833`. Frozen validation seeds `5456–5463` scored
  `0.604167`, with every opponent at least `0.5625`; 0 failures.
- **Stage S**: holdout seeds `5464–5471`, both seats and three heterogeneous
  examiners: `14W/7D/3L` seed clusters, paired score `0.729167`, Wilson95 lower
  `0.529473`, opponent scores Lynn `0.875`, Tschinkel `0.5`, Two Coins
  `0.8125`, mean paired margin `+144.792`, 0 failures. Tschinkel is exactly on
  the protection threshold, so the result is accepted but not broad dominance.
- **Identity/release**: selected source SHA-256
  `bb352cc94f6ea1966b5efd00b506d775dc937b875ae8f767042fd718d71585b3`;
  48-probe behavior fingerprint
  `656d078f6d6e92f568c461daa9dd6d8d78747d57daa948cfbe4cdb93941f54e3`
  differs from h4 parent and V44. Canonical package v3
  `8873d224ed6510435799b2cd63ae7cd3ec691ebee7bf40016823272f09357152`;
  empty-directory smoke passed; release tests `67 passed`.
- **Boundary/decision**: this card explicitly set `upload: not authorized`.
  No upload and no root production change occurred. A fresh card from current
  `origin/main` must independently authorize any release confirmation.
- **Evidence**: `src/agent/experiments/results/ledger_pruned_sale_race_continuation/`.


<!-- END ORIGINAL eh-029 -->

<a id="eh-056"></a>
<!-- BEGIN ORIGINAL eh-056 -->
## 20. Cohort-control standalone risk gate rejected（2026-08-15）

- **问题**：把已存在但默认关闭的 `staged_cap2.cohort_control` 作为单独承诺风险层测试，检验它能否在弱价格或对手倾销信号下拒绝新增 STRAWBERRY cohort，从而改善 paired lower-tail。候选仅通过 `strategy.temporary_overrides` 启用，不改 `strategy.json`。
- **门禁**：当前 worktree production defaults 作为对手；train seeds `0..7`，双座位按 seed 聚类；train 不过则不读 validation `8..15` 与 holdout `16..23`。
- **结果**：train 为 `2W/0D/6L` clusters，paired score `0.25`，Wilson95 `[0.071,0.591]`，candidate mean/min `75410.6/39380.0`，0 crash。按两座位合并后只有 seeds 4 和 7 为正，方向不支持晋级。
- **决策**：`REJECTED_TRAIN_GATE`。生产保持 `cohort_control=false`；不打包、不上传。若继续做承诺风险，应换更强的 state-dependent fallback，而不是单独打开这个草莓 exposure guard。
- **证据**：`src/agent/experiments/prereg/cohort_control_standalone.json`、`src/agent/experiments/results/cohort_control_standalone.json`、`src/agent/experiments/specs/cohort_control_standalone.json`、`replay_catalog/references/cohort-control-standalone-001-train.json`。


<!-- END ORIGINAL eh-056 -->

<a id="eh-072"></a>
<!-- BEGIN ORIGINAL eh-072 -->
## 2026-09-16 CARD-LATE-PRODUCTION-CASHFLOW-DIAGNOSTIC and CARD-V44-PRODUCTION-CASHFLOW-HEAD

- **状态**：diagnostic 为 `DECIDED_ACCEPT_DIAGNOSTIC`；follow-up production
  candidate 为 `DECIDED_REJECT_TRAIN_SCREEN`。未修改 root `main.py`、
  `actions.json`、`LICENSE.txt`，未读取 validation/holdout，未打包或上传。
- **诊断观察**：本诊断启动时 V45 公开 replay 样本太少，不足以分析败局；
  V44 `56258575` catalog 有 107 局，适合作为当前强 OSS 底盘诊断父包。
  后续 catalog 同步后，V44 为 140 局（139 public + 1 validation self-play），
  V45 为 107 局（106 public + 1 validation self-play），并已用跳过 self-play
  的 `replay_phase_compare.py` 重算 phase compare。V44 胜负局的 terminal
  liquidation SELL 量接近，差异更可能在 day 12-27 生产期现金流、销售节奏和
  产品周转。top-tier loss sample 中赢家也显示更高生产期 SELL 活动和更广产品组合，
  但该样本每队最多 1 场近期败局，可能混入同族磁带对打、坏种子或小分差偶然性。
  它只能生成假设；要刻画 top 弱点，应重采多场败局，并优先选择大比分、非镜像、
  非同源、跨 seed 重复出现的失分形态。
- **预注册假设**：在 source-locked V44 上追加一个生产期 cashflow head，
  使用当前可观测库存、市场价格、市场槽和基本 reserve，将未用市场槽转成额外 SELL，
  可能改善生产期现金转化且不破坏继承计划。
- **训练结果**：在 seeds `5420-5423`、三对手、双座位的首个 train chunk 中，
  `v44_cashflow_tomato_priority` 与 `v44_cashflow_value4` 均 0 crash、
  100% 触发，但均为 `3W/0D/9L` seed/opponent clusters。对应 mean_delta
  分别为 `-934.08` 与 `-1185.58`。seed 5420 的正向 smoke 信号未跨 seed
  稳定复现。
- **结论**：拒绝 naive sell-more production head。该结果只否定“填充未用市场槽
  额外卖当前 shed 库存”的具体解法，不否定 continuation-aware 的有限规划头、
  离线生成后烧录，或能显式保留未来销售/库存约束的自研路线。
- **证据**：`src/agent/experiments/results/late_economy_replay_planner/decision.json`；
  `src/agent/experiments/prereg/v44_production_cashflow_head.json`；
  `src/agent/experiments/results/v44_production_cashflow_head/decision.json`；
  `src/agent/experiments/results/v44_production_cashflow_head/train_summary.json`；
  `src/agent/experiments/results/v44_production_cashflow_head_chunk_5420_5423/`。


<!-- END ORIGINAL eh-072 -->

<a id="rs-012"></a>
<!-- BEGIN ORIGINAL rs-012 -->
## 当前研究卡状态（2026-09-19，purchase feasibility census：没有任何采购被现金挡下）

`CARD-PURCHASE-FEASIBILITY-CENSUS-20260919`（PRODUCTION_CANDIDATE）判为
`DECIDED_STOP_AT_STAGE_D_NO_CASH_BLOCKED_PURCHASE_EXISTS_ON_THIS_PANEL`。预注册 `bbd7908` 先于工具与任何一局；
设计时普查 32 局、0 失败、0 非 DONE、228 秒，**每一局现金恒等式残差仍为 0**（沿用上一张卡的穷尽式仪表）。
没有实现候选、没有读门禁 seed（6816–6879、6912–7043 仍未读）、没有上传。

这张卡承接穷尽式归因的结论：父包每局多买约 242 件投入、多多卖约 358 件产出，收入优势的 85% 是数量。
引擎在一回合内按槽位逐单位结算，因此「排在卖出之前的买入」可能只是当下钱不够而被静默拒绝；如果这是差额来源，
那么把同一回合里已计划好的卖出挪到买入之前就能解锁它。门禁写的是：父包被现金挡下的采购额 ≥ 自身现金 1.0%。

实测（8 簇 × 4 底盘，seat 0，同一考官）：

| 底盘 | 平均终局现金 | 被现金挡下的采购 | 挡下额占自身现金 | 有挡下的簇 |
|---|---|---|---|---|
| production | 89,156 | **0 件 / 0** | 0.000% | 0/8 |
| pipe7 repaired（父包） | 93,270 | **0 件 / 0** | 0.000% | 0/8 |
| v46 isolated | 93,090 | 0 件 / 0 | 0.000% | 0/8 |
| v49 isolated（当前最强公开谱系） | 92,542 | 0 件 / 0 | 0.000% | 0/8 |

只有开源三台各 0.25 件/局的 `WHEAT` 采购因仓满被拒。⇒ 门禁不过，卡停在这里。

**这条空结果能说什么、不能说什么（必须照原样引用）**：它排除了「静默的现金拒绝让我们丢掉采购」这条损失通道。
但它**看不见**一个先做可负担性筛子的规则——那样一个 agent 从来不会发出买不起的订单，于是拒绝计数天然为 0。
因此本结果不得被引为「V49 的 funded-sale 机制没有价值」；要测那条机制，只能在新鲜面板上对 V49 自身做消融，
那是另一个 unique change、另一张卡。

**顺带被数出来的新东西**：对着空仓发 `SELL` 的无效尝试每局 production 150.2、pipe7 195.1、v46 201.2、
**v49 56.1**。也就是说 V49 把这类空转降到了 V46 的约四分之一。注意这与
`CARD-TAPE-ORDER-REPAIR-20260919` 的既有边界并不矛盾：那条说的是「单位动作静默无效计数」（三方 29–41 次）
不能用来给底盘排强弱；而这里的计数是另一个口径（卖出对空仓），而且这次它的排序与已知强弱同向。
同向不等于因果，要当机制用必须再做一次消融；本卡只登记观察，不据此晋级任何东西。

**发现一处身份口径不一致**：V49 抓取记录登记的是原始字节哈希 `7d577797...7058b960`，而本仓库的身份钉法先做
换行归一化（该文件有 4,103 处 CRLF），归一化后是 `c5a4f28c...2f63b59a`。两者指同一份字节；普查按归一化值钉，
并把差异写在 decision 里，没有去改操作者的抓取记录。

**下一步**：现金可负担性这条可见损失已关闭。剩下的具名成分仍然是「父包的小麦仓该开多大」与「肥料买入价」。
由于 V49 现在是线上最强谱系且已进 latest-two，下一张卡优先做 V49/父包自身的仓位与 funded-sale 消融，
先把参照系测准，再谈我们自己要写哪条规则。


<!-- END ORIGINAL rs-012 -->

<a id="rs-013"></a>
<!-- BEGIN ORIGINAL rs-013 -->
## 当前研究卡状态（2026-09-19，wheat book profitability：缺口不在市场倒手，在实物产出）

`CARD-WHEAT-BOOK-PROFITABILITY-20260919`（PRODUCTION_CANDIDATE）判为
`DECIDED_STOP_AT_STAGE_A_THE_CHURN_CHANNEL_IS_ALREADY_EQUAL_IN_CASH`，没有写任何候选代码，没有上传。

上一张归因卡把净差定位到「小麦做多大仓」：参照底盘每局多卖约 358 单位、多买约 242 单位。本卡只问一个前置
问题：那笔更大的仓，按引擎真实成交价逐笔配对之后，到底赚不赚钱；如果赚钱，我们能不能用只读在线状态的
一条规则补上。42 局、14 个新簇（7046-7059）、每个参照底盘坐 0 号位与 production 坐 1 号位同局对打，
现金恒等式 84/84 残差恰好为 0，用时 100.5 秒。

按字面预注册读数是通过的：把每笔卖出与其进货逐笔 FIFO 配对，pipe7 每单位已实现毛利 +3.31、v46/v49
+2.73，簇 bootstrap 区间都不含 0，71% 的回合确实留着空订单槽和闲钱。但通过门禁不等于假设成立，因为
现金是按局算的：

| 每局 | 倒手单位数 | 倒手净现金 | 自产卖出单位数 |
|---|---|---|---|
| pipe7 / v46 / v49 | 382 / 408 / 408 | +502 / +504 / +505 | 277.5 / 277.6 / 278.0 |
| production | 154 | +480 / +476 / +475 | 150.0 |

参照底盘把小麦仓倒手倒得多了 2.5 倍，换到的钱和我们几乎一样。也就是说「市场倒手」这条通道我们并不欠缺，
照抄他们的量只值约 22 现金（一局 0.02%）。真正差的是约 128 单位**自己种出来并卖掉**的小麦，约值 5,000
现金——这才是归因卡看到的差额。所以 Stage B 原本要写的「用空槽闲钱追加小麦买卖单」规则被这张卡否掉，
卡片停在 Stage A。

顺带钉住两条口径教训（已同步进 `MODELING.md`）：

- 同一批数据里，「每单位毛利的平均」是 +3.31，而「毛利合计 ÷ 单位合计」是 +1.32。现金问题要看后者；
  两个数都已留在 artifact 里，别再拿平均的比值当收益。
- 可复用资源上的「宽松上界」是空的：允许每局每回合都花掉全部现金、卖出还不压价的上界给两边都算出
  33% 现金，等于没有信息。任何 ceiling 都必须受跨期预算约束，否则不能立项。

下一个问题因此是生产侧而不是市场侧：同样到 day 18 的地、工、作物、畜群画像下（chassis gap 卡已量过），
参照底盘多出的那 128 单位小麦是从哪来的——同一块地的作物配比、肥料、收获用工的分配，还是 day 18 之后
才解锁的地块。

证据：`src/agent/experiments/results/wheat_book_profitability_20260919/stage_a.json`、
`src/agent/experiments/prereg/wheat_book_profitability_20260919.json`（含 smoke test 记录与被它消耗的
7044-7045 两簇）。


<!-- END ORIGINAL rs-013 -->

<a id="rs-015"></a>
<!-- BEGIN ORIGINAL rs-015 -->
## 当前研究卡状态（2026-09-19，top tier cash provenance：榜首那一档并没有比我们多做什么）

`CARD-TOP-TIER-CASH-PROVENANCE-20260919`（class `FOUNDATION`、`submission_capable=false`）判为
`DECIDED_STOP_AND_REPORT_NO_MECHANISM_DIFFERENCE_AND_NO_LADDER_OVERLAP`。预注册 `26acf7f`
（`preregistered_at_utc` 2026-09-19T04:05Z）先于任何工具与任何一次解析；本卡不实现候选、不读门禁
seed、不上传。

立项理由是把参照类换掉：前四张卡（cash conversion attribution、purchase feasibility census、
wheat book profitability、wheat output source）全部量在同一支开源家族内部（Pipe7/V46/V49 血缘重叠，
V46 与 Pipe7 给出的小麦差额四位小数相同，等于一次测量不是三次）。而 2026-09-19T04:03Z 榜单快照
（`replay_catalog/references/leaderboard-2026-09-19.json`，9484 行）显示 OnlyFarms 排名 658、
score **2555.9**，榜首 Majkel1337 **3252.7**，第 13 名 3015.1——要追的是约 **697** 分，
比此前任何一张卡量到的差额大一到两个数量级。

测量口径：现役 top-15 全部队伍各自最近公开局（48 局）加我们 V49 `56344682` 自己的 53 局公开局，
排除 1 局自对弈，共 202 个座位-局；工具 `tools/replay_seat_provenance.py` 与
`tools/top_tier_census_report.py` 只读 `steps` 里记录下来的观测与动作。结果：

- **同一档位**：末局象数 3–4、当日雇工 9–15、施肥动作 61–210、播种 137–315、浇水 752–1470、
  收割 276–530、HIRE 订单 259–320、BUY_LAND 订单 2–10。我们 V49 的均值落在中段
  （象数 3.28、雇工 12.57、施肥 106.2、HIRE 279.4）。
- **没有缺类别**：top-15 里出现的每一个动作动词、作物、采购类别和市场订单类型，我们的 trace 里都有。
- **没有规模领先**：末局现金合并均值 98,981（中位 98,651），我们 101,770；被采样的 top-15 均值区间
  93,030–109,205。预注册里「缺口主要来自资源规模」那一半**被否证**。
- **阶梯看不见**：我们这 53 局里对上现役 top-15 的次数是 **0**。他们的代码不公开，本地也没法配对。
  因此本卡既不能给 top tier 的反事实估值，也不能说我们比他们弱多少——只能说当前窗口内没有证据。

仪器自身的缺陷按原样记录，不做追认：预注册写的「六处花钱恒等式闭合」门在回放侧**无法作为门禁**，
因为每一步的交易桶就是由那一步自己的现金差定义的，残差恒为 0、不可能失败——该门记为
`DESIGN_INVALID`，排序只使用直接记录的量（现金、订单、动作、末局状态）。另外，象数增长通常
不与同一步的 BUY_LAND 订单同时出现（每局 2 次增长中仅 0–1 次同步），手口增长约半数不同步，
且动作流里出现 `INVALID` 动词，所以雇工/买地/卖出/采购的分桶只能作参考，且单局最多 290 步现金
变动无法与订单对齐。

一次不对称交叉表记下来但不要误读：6 局里一方 3 象限、另一方 4 象限，3 象限一方赢 5 局、平均
+10,114；而 V49 自己 4 场败局中恰有一场对手是 4 象限并以 4,479 取胜。方向不一致且 n=6，
**不足以**立项「第四象限」候选，只能作为待观察信号。

由此本卡的下一问不是再找机制，而是：剩下 697 分是否只能在被排进 top 池之后才有可测量的证据。
仓库内可观测的搜索到此结束；此后依赖公开配对，那是观察不是实验。完整数字见
`src/agent/experiments/results/top_tier_cash_provenance_20260919/{top_tier_census,v49_census,report,decision}.json`。
当前没有 `PLAN_READY` 卡；自研路线状态为 `STOP_AND_REPORT`。


<!-- END ORIGINAL rs-015 -->

<a id="rs-019"></a>
<!-- BEGIN ORIGINAL rs-019 -->
## 当前研究卡状态（2026-09-19，cash conversion attribution：缺口是「做多大仓」而不是「怎么排单」）

`CARD-CASH-CONVERSION-ATTRIBUTION-20260919`（PRODUCTION_CANDIDATE）判为
`DECIDED_STOP_AT_STAGE_D_THE_GAP_IS_THROUGHPUT_SCALE_AND_NOT_INSIDE_ANY_FROZEN_CANDIDATE_FAMILY`。
预注册 `0ea4663` 先于任何工具与任何一局；设计时属性表 72 局、0 失败、0 非 DONE、637 秒，
**每一局的现金恒等式残差都是 0**。没有实现候选，没有读任何门禁 seed（6816-6879、6912-7043 仍未读），
没有上传。

这张卡的前提是：pin 住的引擎只在**六处**改钱，所以一局终局现金可以被**穷尽**拆开，而不是再猜一个机制——

`终局现金 = 开局 + 市场卖出 − 采购(货/种/畜) − 雇工 − 买地`

24 个 seed 簇、同一考官、seat 0 的每局均值：production 102,504、Pipe7 106,270、V46 106,206
（本簇块给出 +3.67%/+3.61%，与校准卡 48 簇的 5.57%±1.30 相容）。四类分解：

| 类别 | 现金差（Pipe7 − production） | 占我方现金 | 占净缺口 |
|---|---|---|---|
| 市场卖出 | **+18,028** | +17.6% | +479% |
| 采购 | −12,098 | −11.8% | −321% |
| 雇工 | −1,498 | −1.5% | −40% |
| 买地 | −667 | −0.7% | −18% |
| 合计 = 净差 | **+3,766** | +3.67% | 100% |

**必须写清的三点：**

1. **这张表把卡自己的门禁读法打死了。** 收入 +18,028 是净差的 4.8 倍，采购 −12,098 抵消它。预注册写的是
   「某一类别占净缺口 ≥50% 且 ≥1% 现金」——照字面读收入项轻松通过，照意图读没有哪一项「拥有」缺口。
   一个正反都能满足的门不是门，所以本卡在此停下并把表公布，不挑对自己方便的那种读法。
2. **差额是数量，不是价格。** 收入差里数量项 15,362、价格项 2,666（占 15%）；采购差同样以数量为主。
   品目级：小麦卖 +358 件（我方 40.0 元 vs 它 41.8）、买 +242 件（我方买入均价 21.9，它 32.4，
   即**它买得更贵**）；肥料它多买 45 件且均价 29.8 对我们 40.1；我们完全不卖的番茄/胡萝卜/蛋共约 +4,197；
   草莓我方在相同件数上反而贵 2,599。
3. **它集中在少数世界里。** Pipe7 在 21/24 簇现金更高、22/24 簇卖得更多，但只有 12/24 簇采购更多：
   均值被 4 个簇拉起（6891、6882、6897、6881 的买卖流水 churn 达 4.3 万–15.5 万），其中 3 个也正是它买
   第四块地（4,000）的簇。反向证据同样存在：seed 6887 我方领先 25,566。所以差额是**仓位大小的方差**，
   不是每个世界上的系统性优势。

**本卡关掉的**：① 不是「运营更省」——雇工和买地它都花得比我们多；② 不是「同样的货卖更好的价」——
价格项只占 15%，且草莓同件数我们价更高；③ 不是「漏卖了某个品目」——那些小量品目本身也挂在这同一个
小麦为中心的仓位上。

**为什么不实现候选**：卡里冻结的四类改动（按名品目的卖出步、固定总量下的买入步、固定上限下的雇工步、
固定块数下的买地步）**全是总量不变的时间改动**，而实测差额是数量。换数量就是换 unique change，
属于越出本卡预注册，所以停。

**下一个问题（需要新卡）**：剩下唯一没被关掉的机制是「到底扛多大小麦仓」。它必须先做**父包自身仓位消融**
（把 Pipe7 的额外买/卖小麦仓撤掉，看净差是否塌陷、以及在 4 个大仓簇与 20 个普通簇上分别怎么变），
因为在知道父包的仓位大小是否已接近局部最优之前，写一个「把仓做对」的规则没有依据。注意这张表也修正了
`CARD-CHASSIS-GAP-ATTRIBUTION` 的一条读法：day 18 资源画像相同**不等于**小麦仓位相同。

**portfolio 位置**：连上本卡，共 9 条轴已被测量关闭，其中全部「排单/时序/卫生/漏卖」类轴的量级都 <0.5% 现金，
而缺口量级是 3.7–5.6%。距最终官方榜第一的目标仍有实质差距，剩余时间约 9 天。是否把剩下的力气投给
「仓位/承诺」这一条尚未被我们自研实现过的轴，属于需要操作者确认的取舍，见当日交接记录。

<!-- END ORIGINAL rs-019 -->

<a id="rs-024"></a>
<!-- BEGIN ORIGINAL rs-024 -->
## 当前研究卡状态（2026-09-19，front-loaded sale release Stage 0）

`CARD-FRONT-LOADED-SALE-RELEASE-20260919`（PRODUCTION_CANDIDATE，父包 Pipe7 repaired
`ART-OSS-PIPE7-REPAIRED-ISOLATED`）在 Stage 0 判为
`DECIDED_REJECT_STAGE0_NO_MEASURABLE_GAIN`，本轮没有上传。

预注册预测是「把在售库存提前到报价仍处本季高位时释放，平均己方现金 ≥ +2.0%」。实测 24 格
（seeds 6500-6503、双座位、三个活考官）为 **−0.345%**，三个考官全为负（tschinkel −0.197、
v46 −0.799、king −0.038）；己方现金差均值 −417.7、sd 878.7、标准误 179.4，即本轴的分辨力足以
检出 ≥0.35% 的均值效应，失败不是测不出，而是没有可拿的钱。硬失败 0、非 DONE 0、终局泄漏 0、
动物损失不增加、商店世界 0 改变。配对保证金变化 −53.1（sd 157.8），同样无信息。

**仪表发现（这条轴的关闭理由）**：规则每局只触发 3–13 步（窗口有 432 步）、平均只提前释放
34.8 件，且 24 格里累计 108 次因十条订单槽上限而放弃。冻结父包在自己卖出的那些步里已经基本
清空仓内现货，所以「报价还在高位却没有卖出的库存」只剩几十件量级。这与前面三个 null 同因：
整窗单调重排 112 个可执行计划零增益、延迟释放规则 −0.096%、本卡提前释放 −0.345%。
⇒ **在本底盘上，卖出时间轴两个方向都关闭**；引用时必须带底座（Pipe7 repaired）、范围（市场单
仅改 SELL 数量/步）、样本（24 格）与效应量（−0.345%，se 0.176%）。

**设计时观测更正**：卡片初稿写「价格近似单调下滑」。探针在本分支重跑并入库
（`src/agent/experiments/results/front_loaded_sale_release_20260919/design_time_price_path_parent.txt`），
实测只有 WOOL（212→1）、MILK（175→1）、FERTILIZER（97→7）如此；TOMATO 60→63、CARROT 35→31、
WHEAT 30→38 平稳或上行，MELON 第 3 天 262 之后回到 76–118。规则、常量、合格品列表、窗口、门禁
与 seed 段均未改（见卡内 `amendment_1_design_time_correction_before_any_gate_seed`）：在看过探针后
删减品类等于用观察结果调参，因此保留原列表。

**组合判断（本卡收口时重估）**：市场卖出侧的三条可编辑通道（终局重排、窗内重排、提前/延迟释放）
已由测量关闭，继续在 MARKET-01 上做局部扰动不会再产出可部署收益。剩余能承载 ≥1% 效应的只有
产出与执行本身：SCHED-01 的空闲劳力与吞吐（每步是否在做有效工作、仓容 100 与拾取/掉落是否阻塞）、
ECON-01 的产能承诺（土地、畜、作物 cohort 与最晚承诺日）。下一张卡先做**设计时上界普查**：
量化父包每局浪费的劳力步与被阻塞的拾取/产出，并按父包己方实现均价折算成现金上界；上界不足 1%
的类别直接关闭，不再投入实现。理由与纪律相同：先量钱有多大，再决定要不要花钱做规则。

证据：`src/agent/experiments/results/front_loaded_sale_release_20260919/stage0.json` 与
`decision.json`。seeds 6508-6547 保持未读并已登记为 closed，不视为已消费。


<!-- END ORIGINAL rs-024 -->

<a id="rs-039"></a>
<!-- BEGIN ORIGINAL rs-039 -->
## 当前研究卡状态（2026-09-17，Pipe7 race lost planned-window）

`CARD-PIPE7-RACE-LOST-PLAN` 已决定为 `DECIDED_REJECT_INSTRUMENTATION_NO_LOST_RACE_OR_BEHAVIOR`，class 为 `PRODUCTION_CANDIDATE`、
`submission_capable=true`。Portfolio 判断：最大瓶颈是 V46 race-family 诊断只定位到整段 race layer，
而 `CARD-PIPE7-RACE-MIRROR` 的 step-1 mirror 单变量候选在 instrumentation 完全不触发；剩余最小可审计变量
是 Pipe7 与 V46 的 `_race_lost` 语义差异。可复用资产是 Pipe7 repaired 冻结父包、
V46/Pipe7 race diff、race-mirror 负结果、同观察 file-agent paired 工具和异构 Tschinkel/King/Two Coins 面板。

本卡只问一个问题：把 Pipe7 broad lost-race trigger 换成 planned-window preemption trigger，是否能避免
误触发 horizon 24，同时保留真正被对手抢在计划销售前的 sale race 反应。唯一变化是覆盖 `_race_lost`：
候选仍先计算 Pipe7 原有 public-state broad evidence，但只有当 same/near-window `step-1..step+4`
没有计划销售、且 `step+5..step+23` 有计划销售时才返回 true。不改变 mirror、opening、sale advance、
clone predicate、horizon 值、race state、reserve 实现、route、terminal planner、product set 或 parent fallback。

预注册使用 fresh seeds `6204–6247`：instrumentation `6204–6207`、Stage P train
`6208–6215`、validation `6216–6223`、Stage S `6224–6231`、Pipe7 promotion `6232–6247`，
双座位；validation/holdout/promotion 在前序门通过前保持未读。Instrumentation 必须看到 lost-race evidence
和同协议行为差异；Stage P 是显式非劣，Stage S 和 Pipe7 promotion 是严格 Wilson 门。完整合同见
`src/agent/experiments/prereg/pipe7_race_lost_plan.json`。

结果：instrumentation `6204–6207` 对 Tschinkel/King/Two Coins 双座位共 24 局全部 DONE/DONE，
hard failures 0、`rlp_errors=0`，但 `broad_evidence_seed_clusters=0`、
`strict_planned_seed_clusters=0`、同协议行为差异 0。门禁失败，未读取 Stage P、validation、
Stage S 或 Pipe7 promotion seeds；production、package、上传均未改变。证据见
`src/agent/experiments/results/pipe7_race_lost_plan/instrumentation.json`。当前 `STOP_AND_REPORT`，
没有新的 `PLAN_READY`；race-family 的两个最小可见变量在异构 instrumentation 面板均不触发，下一步应重新做
portfolio synthesis，而不是继续在相同面板上微调 race 触发。


<!-- END ORIGINAL rs-039 -->

<a id="rs-040"></a>
<!-- BEGIN ORIGINAL rs-040 -->
## 当前研究卡状态（2026-09-17，Pipe7 race mirror）

`CARD-PIPE7-RACE-MIRROR` 已决定为 `DECIDED_REJECT_INSTRUMENTATION_NO_MIRROR_OR_BEHAVIOR`，
class 为 `PRODUCTION_CANDIDATE`、`submission_capable=true`。Portfolio 判断：最大瓶颈是 Pipe7 仍为当前发布硬门，而 V46 尚未产生已收敛的公开窗结论：
本地 direct H2H 强，但 2026-09-17T01:12:16.1088270Z 公开分只是未收敛动态快照，不能据此判定 V46 弱于 Pipe7，
也不能替代 Pipe7 发布硬门或把 V46 整包当候选。可复用资产是 Pipe7 repaired 冻结父包、`CARD-V46-MODULE-ATTRIBUTION` 的 race-family 诊断、
同观察 file-agent paired 工具和异构 Tschinkel/King/Two Coins 面板。

本卡只问一个问题：在 Pipe7 repaired 上加入自研、fail-closed 的 step-1 money-mirror gate，是否能在
clone-race 场景中把既有 horizon 从 8 提前 latch 到 24，并形成可部署收益。唯一变化是：
standard config 下 `step==1` 且 `abs(own_money-rival_money)<0.5` 时，把该 player 的
`_RACE_STATE['level']` 提到既有 `_RACE_HORIZON_ESCALATED`；不改变 opening、route、sale advance、
`_race_lost`、product scope、clone predicate、reserve 实现或 horizon 数值。精确 diff 显示 V46 还改变
了 `_race_lost`，但这是另一变量，本卡不触碰。

预注册使用 fresh seeds `6160–6203`：instrumentation `6160–6163`、Stage P train
`6164–6171`、validation `6172–6179`、Stage S `6180–6187`、Pipe7 promotion
`6188–6203`，双座位；validation/holdout/promotion 在前序门通过前保持未读。Instrumentation 必须
看到至少一个 mirror-positive seed cluster 和至少一个同协议行为差异；Stage P 是显式非劣，Stage S 和
Pipe7 promotion 是严格 Wilson 门。完整合同见
`src/agent/experiments/prereg/pipe7_race_mirror.json`。

结果：instrumentation `6160–6163` 对 Tschinkel/King/Two Coins 双座位共 24 局全部 DONE/DONE，
hard failures 0、`mirror_errors=0`，但 `mirror_positive_seed_clusters=0`、同协议行为差异 0。
门禁失败，未读取 Stage P、validation、Stage S 或 Pipe7 promotion seeds；production、package、上传均未改变。
证据见 `src/agent/experiments/results/pipe7_race_mirror/instrumentation.json`。当前 `STOP_AND_REPORT`，
没有新的 `PLAN_READY`；下一步若继续 race-family，应优先把 V46/Pipe7 `_race_lost` 语义差异作为单独卡，
或先找能触发 step-1 mirror 的已审计 opponent/source panel，而不能用本卡追认。


<!-- END ORIGINAL rs-040 -->

<a id="rs-043"></a>
<!-- BEGIN ORIGINAL rs-043 -->
## 当前研究卡状态（2026-09-17，Pipe7 R95→R97 bounded carry）

`CARD-PIPE7-R95-R97-CARRY` 已决定为 `DECIDED_REJECT_STAGE_S_WILSON`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；
下一张卡必须从最新 `origin/main` 重新做 portfolio synthesis，不得追加同类样本追认本候选。
上一张行为中性诊断在已消费数据上确认：118 个 parent-minus-ablation R97
正差 paired games 全部先有实际 R95 trim，四块差为 `+12/+46/+70/+30`，但 full ablation 为避免
158 个后续 R97 units 共恢复了 1,638 units，范围过宽。

本卡不加固定 buffer、天数或 `+1`。只有 Pipe7 R95 已实际 trim 后，才从原 48h 窗口末端开始，
fail-closed 模拟冻结路线中仍可精确证明的己方单位位置。主 farmer 可依据 pinned engine 的移动和每日
固定 shed spawn 跨日精确延续；hand 只有在同日、身份和位置均未变成 unknown 时才计入。首个至少
含一名 certified actor、满足 R97 access 语义的 WHEAT pickup 形成一次性 commitment；未来计划 BUY
不证明会执行或存续，因此不作为截断或加减项。candidate 在后续 R95 calls 中累计恢复的单位不得
超过 certified demand，也不得超过原 parent BUY；R97 及所有后续 Pipe7 层冻结。账本只证明
own-position/pickup demand，不模拟 shared price 或完整未来库存。

全新 instrumentation `6020–6023` 必须先证明 certificate、行为差异、R95-only attribution、
`restored<=commitment`，且 candidate R97 BUY 不高于 shadow Pipe7；Stage P train `6024–6031`、
validation `6032–6039` 要求非劣，Stage S `6040–6047` 要求严格增益，Pipe7 direct promotion
`6048–6063` 必须严格通过。完整合同见
`src/agent/experiments/prereg/pipe7_r95_r97_carry.json`。

Stage P train `6024–6031` 与 validation `6032–6039` 均满足非劣门：分别为 `6W/2D/0L`
和 `6W/2D/0L` seed clusters，validation paired score `0.875`、Wilson 下界 `0.5291`、
mean margin delta `+5.875`、CVaR10 `0`、零 hard failure。Stage S holdout `6040–6047`
完成且零 hard failure，但结果为 `5W/2D/1L`，paired score `0.75`、Wilson95 下界
`0.4093`、mean margin delta `+4.0`、CVaR10 `-3.0`。由于本卡要求 Wilson95 lower `>0.5`
且每个异构考官均通过严格保护门，Stage S 决定为
`DECIDED_REJECT_STAGE_S_WILSON`。Pipe7 promotion seeds `6048–6063` 保持未读，候选不具备
上传资格；production、incumbent 与 latest-two 不变。结果证据为
`src/agent/experiments/results/pipe7_r95_r97_carry/stage_p_train.json`、
`stage_p_validation.json` 与 `stage_s_holdout.json`。


<!-- END ORIGINAL rs-043 -->

<a id="rs-044"></a>
<!-- BEGIN ORIGINAL rs-044 -->
## 当前研究卡状态（2026-09-17，Pipe7 R95→R97 event attribution）

`CARD-PIPE7-R95-R97-EVENT-ATTRIBUTION` 已决定为
`DECIDED_ACCEPT_DIAGNOSTIC_EVENT_LINK`，class 为 `DIAGNOSTIC`、`submission_capable=false`。连续三张
R95 生产候选已经把不确定性收窄：完整 R95 消融的正向效应
远大于 market-only round-trip，但 replenishment-cycle 在新 instrumentation 上虽扩大 reserve 却没有
动作差异。现有 train/validation/Stage-S artifact 又只有每局累计 telemetry：R95 消融让 R97
`supply_buy_units` 分别减少 46、70、30，却无法证明更早被删的粮就是更晚补买的粮。

本卡重放 `CARD-PIPE7-R95-ABLATION` 已消费的 `5888–5915`，不把它们重命名为新鲜数据，也不保存
reward。Pipe7 与完整 R95-ablation 两条冻结 lineage 都加行为中性的事件 wrapper，并分别在同观察上
与未插桩源逐动作核对；只记录 R95 trim、R97 supply、时间顺序和单位差。只有 train、validation、
Stage S 三块都出现 parent-minus-ablation R97 正差、正差局都有更早 parent R95 trim、且覆盖至少两个
考官家族，才记为 `SUPPORTS_EVENT_LINK`；这也只允许设计一张使用新 seed 的生产候选，不授权采用或
上传。

运行结果为 336/336 lineage games DONE、0 crash/error、0 instrumented-vs-frozen action difference、
168/168 pair 完整。Pipe7 parent 实际 R95 共删 1,638 units，之后 R97 增购 183；ablation R97 只增购
25。四块 parent-minus-ablation R97 差为 `+12/+46/+70/+30`，三个考官为 `+50/+54/+54`，20 个
seed clusters 支持；118 个正差 paired games 全部有更早的实际 parent R95 trim，且早期删量均覆盖
后续差额。112 局的最后 trim→首次额外 R97 BUY 为 step `256→343`、差额 1；另 6 局为
`256→314`，随后还有 step 318 需求，差额 7/8。结论是 R95→R97 物理补购链成立于这批已见轨迹，
但数据不独立、没有 reward，不能给阈值或晋级结论。

Portfolio 选择下一问题为：能否只为冻结路线中首个超出 R95 48h 窗口、且会触发 R97 的物理
WHEAT pickup 保留最小可执行 carry，而不是恢复完整 BUY 或扫描 horizon。该问题必须在最新
`origin/main` 的新分支注册为 `PRODUCTION_CANDIDATE`，使用全新 seeds 并最终直接过 Pipe7；本诊断
分支到此停止，当前暂不留下跨分支 `PLAN_READY`。完整合同与证据见
`src/agent/experiments/prereg/pipe7_r95_r97_event_attribution.json` 和
`src/agent/experiments/results/pipe7_r95_r97_event_attribution/event_attribution.json`。


<!-- END ORIGINAL rs-044 -->

<a id="rs-045"></a>
<!-- BEGIN ORIGINAL rs-045 -->
## 当前研究卡状态（2026-09-17，Pipe7 R95 replenishment cycle）

`CARD-PIPE7-R95-REPLENISHMENT-CYCLE` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE`。本卡以 Pipe7 为机制与晋级对照，尝试把
R95 的固定 48 小时 reserve 延伸到冻结路线的下一次正数 WHEAT BUY；账本仅计 own-state 冻结路线
需求，不预测 shared price，也不择优。

Instrumentation `5976–5979` 的 attempt 1 暴露 route 只有 719 个动作而工具固定扫描到 720 的实现
错误：24/24 DONE，但 18 次 fail-closed error、0 extension。修复为实际 route 长度后原样重跑同一
seeds/opponents，得到 24/24 DONE、0 hard/error，18 次 reserve extension、覆盖 3/4 seed clusters，
但同观察动作差异仍为 0，R97 `supply_buy_units` 与 shadow Pipe7 完全相同（84 vs 84）。累计
`rc_extended_units=335388` 还说明没有后续计划 BUY 时扫到 route 末端会形成极松的 reserve；虽受
原 parent BUY `Q` 封顶，却没有提供窄而有效的触发。

因此 instrumentation gate 未通过；Stage P `5980–5995`、Stage S `5996–6003` 和 Pipe7 direct
promotion `6004–6019` 全部保持未读并关闭。production、submission 与 latest-two 未改变。当前
`STOP_AND_REPORT`，没有 `PLAN_READY`：下一张卡必须从最新 `origin/main` 重新做 portfolio
synthesis，并先用事件级证据连接 R95 被删单位与后续 R97 紧急采购，不能继续扩大 horizon 或换
seed 追认本候选。完整合同与证据见
`src/agent/experiments/prereg/pipe7_r95_replenishment_cycle.json` 和
`src/agent/experiments/results/pipe7_r95_replenishment_cycle/`。


<!-- END ORIGINAL rs-045 -->

<a id="rs-046"></a>
<!-- BEGIN ORIGINAL rs-046 -->
## 当前研究卡状态（2026-09-17，Pipe7 R95-neutral round-trip）

`CARD-PIPE7-R95-NEUTRAL-ROUNDTRIP` 已决定为 `DECIDED_REJECT_STAGE_S_WILSON`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一张完整 R95 消融在 train、validation、
Stage S 均有正向 point estimate，但 Stage S Wilson 门失败，不能补样本追认。新的瓶颈是区分收益
来自额外 WHEAT 物理持有，还是 R95 删除的共享 market quote path。

本卡只在 R95 把 parent WHEAT BUY 从 `Q` 削到 `q` 时，恢复 `BUY Q` 并追加
`SELL WHEAT (Q−q)`。pinned engine 明确按逐件 post-buy inventory 报价，因此无 opponent interleave
时同库存 BUY/SELL round-trip 净现金为零。候选必须先由完整订单队列 own-state simulator 证明：
相对 Pipe7 的无对手最终 cash、完整 shed vector 和 market inventory 全相等，且真实对局下个
observation 再做完整 shed parity；否则返回 Pipe7。真实 cash 会受 opponent interleave 影响，只作
诊断，不与无对手证书强行比较。该证书明确不模拟 opponent shared prices，账本不参与价值排序。

先过不读 seed 的 engine microcertificate，再用 instrumentation `5932–5935` 证明触发、行为差异和
next-step parity；Stage P train `5936–5943`、validation `5944–5951` 要求非劣；Stage S
`5952–5959` 要求严格增益；Pipe7 direct promotion `5960–5975` 必须严格通过。完整合同见
`src/agent/experiments/prereg/pipe7_r95_neutral_roundtrip.json`。

第一次 instrumentation 因 suffix 误用未导入的 `deepcopy` 而 72 次 fail-closed；第二次已产生正确
行为，但把 48 次正常证书拒绝误标为 errors。两次原始产物均保留。冻结修复版最终为 24/24
`DONE/DONE`，72 次 eligible、24 次 accepted、120 round-trip units，4/4 seed clusters 行为不同，
24/24 next-step complete-shed parity，0 hard/certificate/parity/runtime error；48 次不适用状态正常
返回 Pipe7。

Stage P train `5936–5943` 为 4W/4D/0L、mean `+0.708`、CVaR10 `0`；validation
`5944–5951` 为 3W/5D/0L，三个考官均 score `0.6875`，mean `+1.083`、CVaR10 `0`。
独立 Stage S `5952–5959` 为 3W/5D/0L、score `0.6042`、mean `+0.625`、CVaR10 `0`、
0 hard failure，但 Wilson95 lower bound 仅 `0.2898`，严格 `>0.5` 门失败；Tschinkel 为
0W/8D。Pipe7 promotion `5960–5975` 未读并关闭。

可迁移结论是：经 own-state 等价证书隔离出的共享 quote-path effect 在三层均非负，但量级只有
约 `+0.6` 至 `+1.1` mean margin，证据不足以晋级；完整 R95 消融的 `+12.9` 至 `+16.3`
量级主要不能由该 market-only effect 解释，更可能来自额外 WHEAT 的后续物理 continuation。
不得扩大 round-trip 数量或补样本追认。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；production、
package 与上传均未改变。


<!-- END ORIGINAL rs-046 -->

<a id="rs-047"></a>
<!-- BEGIN ORIGINAL rs-047 -->
## 当前研究卡状态（2026-09-17，Pipe7 R95 ablation）

`CARD-PIPE7-R95-ABLATION` 已决定为 `DECIDED_REJECT_STAGE_S_WILSON`，class 为 `PRODUCTION_CANDIDATE`、
`submission_capable=true`。正式 portfolio synthesis 没有沿上一卡的 R148/overflow 邻域继续：
overflow quote order 在 24 局中虽有 32 次 R148 recovery，却没有 multi-product release，消费者
不可达。相比之下，R95 replenishment 在最近三组异构 instrumentation 中每组 24 局都改动 36
turns，并削去约 154–156 WHEAT units；历史 V43 aligned-cell 消融曾有 6 个 draw→win、0 regression，
但当时因预注册的 day-18-plus 条件不成立而停止，且没有族外独立闭环或 Pipe7 direct gate。

本卡冻结 Pipe7，只把 R95 wrapper 改为 identity pass-through：完整 pre-R95 parent action 与之后所有
Pipe7 wrappers 不变，不添加 buffer、阈值、数量、产品、日期或 opponent gate。账本只诊断被削去的
BUY 数量与 own-state reserve context，不用于择优、不作 live reward，也不声称模拟 shared prices。

Instrumentation `5888–5891` 先用 same-observation shadow Pipe7 证明身份、可达行为差异与 R95-only
归因；Stage P train `5892–5899`、validation `5900–5907` 要求显式非劣；Stage S
`5908–5915` 要求独立严格增益；Pipe7 direct promotion `5916–5931` 必须严格通过。完整合同见
`src/agent/experiments/prereg/pipe7_r95_ablation.json`。

Instrumentation `5888–5891` 为 24/24 `DONE/DONE`、0 hard/candidate/attribution failure；2/4
seed clusters 有行为差异，共 72 个 same-observation action differences，首次差异全部只保留被 R95
削去的 WHEAT BUY。Stage P train 为 8W/0D/0L，三个考官分别 7W/0D/1L、8W/0D/0L、
8W/0D/0L，mean delta `+16.25`、CVaR10 `+1.0`；validation 为 5W/3D/0L，三个考官
score 分别 `0.8125 / 0.5625 / 0.8125`，mean `+12.92`、CVaR10 `−6.4`。两层非劣门均通过。

独立 Stage S `5908–5915` 为 6W/2D/0L、score `0.7917`、mean `+14.92`、CVaR10
`−5.2`、0 hard failure，但 overall Wilson95 lower bound 只有 `0.4471`，低于预注册的严格
`>0.5`。正向点估计不能替代置信门，因此 Pipe7 promotion `5916–5931` 未读并关闭；不得靠补样本、
改 Wilson 口径或按 King 事后门控追认。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；production、
package 与上传均未改变。证据见 `src/agent/experiments/results/pipe7_r95_ablation/`。


<!-- END ORIGINAL rs-047 -->

<a id="rs-048"></a>
<!-- BEGIN ORIGINAL rs-048 -->
## 当前研究卡状态（2026-09-17，Pipe7 overflow quote order）

`CARD-PIPE7-OVERFLOW-QUOTE-ORDER` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_MULTI_PRODUCT_TRIGGER`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。近期三组 Pipe7 instrumentation 显示
R148 dawn-overflow recovery 每 24 局触发 3–33 次，回收 11–89 units，当前价 quote exposure
约 489–3695。R148 已用 pinned own-state 证明：新增 SELL 只能释放否则会被 dawn cargo 覆盖销毁
的库存，且次日完整 warehouse vector 与原 funded parent 精确相同。

结构缺口在订单顺序：多产品 release 的 appended SELL 顺序来自 worker inventory discarded-suffix
插入顺序，且 R148 位于继承的 quote reorder 之后，所以新订单不会再排序。本卡只在 R148 已证明
释放至少两个产品时，按当前 public inventory 下 pinned engine 的逐件即时收入降序排列新增订单；
原 market prefix 不跨越，产品与数量、field commands、warehouse certificate、债务和完整 parent
continuation 全不变。不预测 opponent hidden orders，不声称模拟 shared prices，也不扫产品子集、
权重或阈值。

Instrumentation `5844–5847` 用 same-observation shadow Pipe7 验证触发、行为差异、order multiset/
quantity/original-prefix/warehouse parity；Stage P train `5848–5855`、validation `5856–5863`
要求显式非劣；Stage S `5864–5871` 要求独立严格增益；Pipe7 direct promotion `5872–5887`
必须严格通过。

Instrumentation `5844–5847` 对三个考官双座位共 24 局，24/24 `DONE/DONE`，0 hard failure、
0 candidate error、0 parity failure、0 warehouse-contract error。R148 在这组状态中没有一次释放
至少两个产品，因此 multi-product trigger、reorder 和 same-observation action difference 均为 0。
这否定的是当前窄排序消费者在该分布上的可达性，不否定 R148 的单产品 overflow recovery；扩大
eligibility、改数量或跨越原 prefix 都是另一机制，不能在本卡追认。

Stage P train `5848–5855`、validation `5856–5863`、Stage S `5864–5871`、Pipe7 promotion
`5872–5887` 均未读并关闭。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`。完整合同与证据见
`src/agent/experiments/prereg/pipe7_overflow_quote_order.json`、
`src/agent/experiments/results/pipe7_overflow_quote_order/instrumentation.json`。


<!-- END ORIGINAL rs-048 -->

<a id="rs-049"></a>
<!-- BEGIN ORIGINAL rs-049 -->
## 当前研究卡状态（2026-09-17，Pipe7 product-scoped sale race）

`CARD-PIPE7-PRODUCT-RACE-SCOPE` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一张 bounded terminal swap 已解决
表示与 runtime 问题，却在 114 次 exact simulation 中得到 0 dominance，因而不继续扩大终局
候选。Portfolio 转向 Pipe7 已有、且历史包级证据显示高杠杆的 EXP283 sale-race 机制。

静态实现显示：EXP283 用公开 market inventory、town consumption、own shed 与 own previous
orders 检测某一个产品的 lost race，但一旦命中，就把单一全局 horizon 从 8 永久 latch 到 24；
随后 `_r36_reserve` 对 CARROT/TOMATO/STRAWBERRY/MELON/EGG/MILK/WOOL 全部使用 24。
本卡唯一变化是把已有证据按产品归属：命中产品 P 仍继承 horizon 24，其他产品保持 clone
horizon 8。clone gate、lost-race 条件、8/24 数值、债务抑制、block boundary、order slots、
opening、route 与 terminal planner 全部不变；这不是 horizon 搜索。

Instrumentation `5800–5803` 同协议运行 candidate 与 Pipe7，必须看到 parent lost-race、行为差异，
且所有差异只能出现在无证据产品，证据产品订单必须与 parent 相同。Stage P train `5804–5811`、
validation `5812–5819` 要求显式非劣；Stage S `5820–5827` 要求独立严格增益；Pipe7 direct
promotion `5828–5843` 必须严格通过。若晋级时 latest-two 存在更强或行为不同的可恢复包，再
预注册 fresh block。

Instrumentation `5800–5803` 同协议运行 candidate 与 same-observation shadow Pipe7；三个考官
双座位共 24 局全部 `DONE/DONE`，0 hard failure、0 candidate error。产品级 detector 共记录
65 次 evidence，4/4 seed clusters 有信号；进入 clone-gated product scope 的事件只有 2 次。
关键结果是 candidate 与 shadow Pipe7 在全部局、全部步骤上 **0 action differences**，证据产品
parity 虽无失败，但没有任何可部署行为增量。内部状态表示更细不等于策略变强，instrumentation
的“必须行为不同”硬门失败。

Stage P train `5804–5811`、validation `5812–5819`、Stage S `5820–5827`、Pipe7 promotion
`5828–5843` 均未读并关闭；不得在本卡扩大 clone gate、改 evidence 条件或调整 horizon 来制造
差异。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`。完整合同与证据见
`src/agent/experiments/prereg/pipe7_product_race_scope.json`、
`src/agent/experiments/results/pipe7_product_race_scope/instrumentation.json`。


<!-- END ORIGINAL rs-049 -->

<a id="rs-053"></a>
<!-- BEGIN ORIGINAL rs-053 -->
## 当前研究卡状态（2026-09-16，Pipe7 step-1 wheat netting）

`CARD-PIPE7-STEP1-WHEAT-NETTING` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_PROVABLE_TRANSFORM`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一张 joint-terminal 卡失败在候选表示
爆炸；portfolio 因而退出终局邻域，比较了继续压缩终局任务、固定开局 Q、宽泛 market learner
和一个高触发的结构事务。固定 Q 已关闭；宽泛 learner 尚无 teacher gap；终局压缩会沿失败惯性。
当前优先问题来自 Pipe7 每局执行的 step-1 父动作：`SELL WHEAT 13` 后再
`BUY_PRODUCT WHEAT 5`，净库存效果是卖 8，却把第二笔反向单暴露给对手第二个 lockstep order。

本卡只有一个代数推导候选：在标准 step 1、父动作精确匹配、己方可观察库存满足且 pinned-engine
完成性上界证明两笔父单都会完成时，把该前缀规范化为单笔 `SELL WHEAT 8`，保留后续 `HIRE`
及全部 Pipe7 continuation。任何 unknown、异常、身份漂移或不能证明完成都返回 live Pipe7。
它不扫描数量，不改变 step-0 `_OPEN_UNITS=5`，不预测 shared prices，也不以账本收益择优；
shared intraturn 报价变化是待闭环验证的因果通道，而非证书结论。

冻结父包、机制对照和硬晋级考官均为 Pipe7 repaired source SHA-256
`5f558cd3...8b95d0`；若晋级时存在更强或不同的可恢复在槽包，还必须追加直接 H2H。互斥 seeds：
instrumentation `5688–5691`、Stage P train `5692–5699`、validation `5700–5707`、
Stage S holdout `5708–5715`、Pipe7 promotion `5716–5731`，均双座位；后块在前门通过前
保持未读。Instrumentation 只看触发、行为差异、官方引擎 own-state parity 和运行时，不看奖励
择优。结果为 24/24 `DONE/DONE`、0 hard failure；24/24 父动作形状 eligible，但 fail-closed
parent-completion proof 全部返回 `unknown`，因此 0 transform、0 behavior-different seed cluster。
请求的 `SELL 13` 不能在没有完成性证明时当作实际成交 13，再与 `BUY 5` 代数相消；放宽证明或
直接净成 8 都会破坏本卡的唯一安全前提。Instrumentation 硬门失败，Stage P train
`5692–5699`、validation `5700–5707`、Stage S `5708–5715` 和 Pipe7 promotion
`5716–5731` 全部保持未读并关闭；没有 production、package 或上传变化。完整合同和证据见
`src/agent/experiments/prereg/pipe7_step1_wheat_netting.json` 与
`src/agent/experiments/results/pipe7_step1_wheat_netting/instrumentation.json`。当前重新进入
`STOP_AND_REPORT`，没有 `PLAN_READY`；不得在本分支改成数量搜索或按已见 opponent action
补齐证明。


<!-- END ORIGINAL rs-053 -->

<a id="rs-057"></a>
<!-- BEGIN ORIGINAL rs-057 -->
## 当前研究卡状态（2026-09-16，V45 robust opening transaction）

`CARD-V45-ROBUST-OPENING-TRANSACTION` 已决定为
`DECIDED_REJECT_TEACHER_GATE`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一张 commitment-finance 卡在 train
无触发后，portfolio 没有扩大那个 trigger，而是比较了宽泛 planner、继续 late-market 旋钮、
整局 RL 与开局事务四条路线。开局事务优先，因为 V45 的 `EXP284` 每局必触发、尚未因果拆分，
且父包前两回合之后可完整接回；它允许用精确引擎处理共享报价与资金义务，不依赖不完整 P&L。

本卡不手调 WHEAT `Q`。它冻结 V45 catalog SHA-256 `c3038ac0…81632` 中前 40 个已见、
非自对弈、raw hash 可核的 episode 作为 teacher-train 情景；portfolio 检查已看到 17 种对手
首回合市场家族。数量字母表只从这些动作与 V45 自身义务推导，枚举 single-neutral、
split-neutral、carry-feed 和 legacy-obligation 四种结构语法；精确官方引擎两回合后，候选必须在
每个情景上与 V45 own physical state 完全相同且 worst own-cash delta `>0`，最多编译 4 个。
Replay 只生成 stress teacher，不作胜率或晋级证据。

teacher 对 40/40 hash-verified raw、17 个对手首回合家族和由其导出的 17 个数量枚举了
63 个结构候选。所有 single/split neutral 候选在第一个情景均为 physical/reconnect 等价且
逐单位成功，但 cash delta 恰为 `0`；全部 carry-feed 候选 cash delta `+145`，却破坏 physical
equivalence；legacy obligation 又存在订单未完全执行。因此没有候选满足 worst-scenario cash
delta `>0` 与完整接回的联合硬门，卡在 teacher gate 停止。本卡没有读取任何闭环 seed；但并行
Pipe7 卡随后消费了 `5554–5569`，与原预留 Stage P/validation 的 `5560–5569` 重叠，因此该段
对本卡标为外部消费/污染，不能再称 sealed unread。`5570–5599` 仍未读但对本卡关闭；没有上传或
production 变化。证据见
`src/agent/experiments/results/v45_robust_opening_transaction/teacher.json`。

执行前的父包/replay 身份检查另发现 `tools/obs_codec.py` 的 player-1 初始 observation 会因
`Struct.toDict()` 漏 `step` 而退化为 PASS；修复为从 `day/hour/turnsPerDay` 恢复缺失 step，
并用两座位 replay 精确身份门和固定引擎回归覆盖。h5 vs V45 随后用相同源码哈希、seeds
`5500–5507` 和双座位重跑影响审计，16/16 行的双方现金与 W/D/L 均与旧结果一致，故原
`0W/0D/16L` 否决不受影响；证据见
`src/agent/experiments/results/h5_vs_v45_promotion_control/codec_impact_audit.json`。其它依赖旧
codec 且会手动读取 player-1 初始 state 的证据仍需按用途审计，不能泛化本次无影响结论。
晋级对照在预注册时为 V45
`56266203`；上传前必须重新现查并直接击败当时在槽最强可恢复包。现查证据
`replay_catalog/references/own-submission-state-2026-09-16T1400Z.json` 同时记录额度 3 和
latest-two `{h5,V45}`；h5 仍是 `UPLOADED_FAILED_PROMOTION_CONTROL`。完整合同见
`src/agent/experiments/prereg/v45_robust_opening_transaction.json`。

本卡已经决定且没有后继 `PLAN_READY`；不得在本分支放宽 `>0` 门或继续搜索开局数量。仓库当前
优先状态由上方 Pipe7 上传观察窗管理；自研线恢复时须从 codec 影响审计和当前负证据重新做
portfolio synthesis。


<!-- END ORIGINAL rs-057 -->

<a id="rs-058"></a>
<!-- BEGIN ORIGINAL rs-058 -->
## 当前研究卡状态（2026-09-16，V45 commitment-finance macro）

`CARD-V45-COMMITMENT-FINANCE-MACRO` 已决定为
`DECIDED_REJECT_STAGE_P_NO_TRIGGER`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。正式 portfolio synthesis 比较了继续
day 23-27 SELL/HIRE 旋钮、端到端整局 RL、宽泛 coupled planner 与承诺驱动事务四条路线：
前三者分别被已决负证据、本机约 9 单核日/`1e8` steps 的预算、以及缺少单一可证伪变化所阻断；
本卡优先，因为 V45 已有可观测的下一回合 PLANT 缺种事件、精确父包 continuation 和有限交易面，
能直接回答“联合处理生产承诺、库存、feed、融资和 market timing 是否超过 V45”。

冻结父包、机制对照和预注册时晋级对照均为 source-locked V45，源码 SHA-256
`2536d41ed5a00c75204b6350f1c76c54259c774cb065ba2a3a0072eedf210d94`；晋级时仍须重新现查
latest-two，若在槽最强可恢复包发生变化，还必须补测新对照。唯一行为变化是：仅当当前状态可证明
下一回合父包 PLANT 因种子不足而失败时，才允许提前父包未来 24 回合本来就会执行的销售，融资
精确的 BUY_SEED 缺口；未来 5 回合 wheat/PICKUP/FEED、当前购买、订单槽、shed 和所有单位命令
均受保护，任何 unknown 返回未改 V45。账本只可 fail-open 检查可行性，不得择优。

候选在预注册时固定为 parent、cash-only prefund 和三种 financed-prefund 排序，共最多 5 个。
instrumentation `5510-5513` 只看触发；train `5514-5521` 只能冻结一个策略；validation
`5522-5529`、Stage S holdout `5530-5537`、V45 直接 H2H `5538-5553` 依次封存。
Stage P 必须证明非劣与接回安全；Stage S 必须在异构活对手上取得独立严格增益；上传前还必须
在 16 个新 seed、双座位的直接 H2H 中以 Wilson95 下界 `>0.5` 击败当时 promotion control，
然后通过完整 release 与 submission guard。任一门失败即 `STOP_AND_REPORT`，不上传。
完整合同见 `src/agent/experiments/prereg/v45_commitment_finance_macro.json`。

instrumentation `5510–5513` 通过最低支持门：24 局中累计 24 个潜在缺种事件、6 个需融资事件，
覆盖 2/4 trigger seed clusters 与 1/4 financing seed clusters，0 failure。随后 Stage P train
`5514–5521` 给 parent 与四个非父 option 各跑 48 局；四个 option 均为
`changed_seed_clusters=0/8`、paired score `0.5`、hard errors `0`。这些 0.5 全由逐局完全相同
产生，不是活动候选的非劣证据，且违反预注册的“至少改变两个 seed cluster”门，因此本卡在
Stage P 立即停止。后来并行 Pipe7 卡误读 `5522–5532`，故 commitment-finance 的 validation
及 holdout 前缀已污染；`5533–5553` 仍未读但对本卡关闭。不得事后放宽触发器或复用任何原封存块。证据见
`src/agent/experiments/results/v45_commitment_finance_macro/`。没有上传、production 改动或
晋级结论；当前 `STOP_AND_REPORT`，没有 `PLAN_READY`。


<!-- END ORIGINAL rs-058 -->

<a id="rs-059"></a>
<!-- BEGIN ORIGINAL rs-059 -->
## 当前研究卡状态（2026-09-16，V45 short-window teacher search）

`CARD-V45-SHORT-WINDOW-TEACHER-SEARCH` 已决定为
`DECIDED_REJECT_TEACHER_GATE_WITH_IMPLEMENTATION_LIMIT`，class 为
`DIAGNOSTIC`、`submission_capable=false`、`distance_to_upload` 至少还隔一张独立
`PRODUCTION_CANDIDATE`。观察是：V45 已见败局上的简单 extra-sell 与 late-buy deletion
固定对手反事实均回退，说明销售、采购、feed reserve 与 parent continuation 耦合；下一步
不是再调单旋钮，而是先证伪一个七选项、day 23-27 的联合 market macro teacher 是否存在
正 oracle gap。

五个 episode `109517592/109516485/109541973/109526467/109516779` 及其负控结果均已看过，
明确作为 teacher-train inputs；本卡没有 validation/holdout，也不作胜率结论。source V45
永远保留，LEDGER-FEAS 只允许 fail-open 剪除不可行或破坏 feed reserve 的 option，不参与
择优。预注册接受门为同一 option 在 5 个窗口 mean delta `>=500`、至少 `4/5` 为正、
minimum delta `>=-2500`、至少 3 个窗口真实改动作、0 failure 且窗口后成功接回 V45。
固定 replay opponent 只给 teacher counterfactual label；即使通过，本卡也必须
`STOP_AND_REPORT`，后续另开生产候选卡完成可观测编译、活对手闭环和在槽最强包直接晋级门。
完整合同见 `src/agent/experiments/prereg/v45_short_window_teacher_search.json`。

预注册后执行 5 个已见窗口 × 7 options = 35 局，0 failure。没有 option 过
teacher gate：`high_value_first` 最接近 parent，但 mean delta `-1.2`、仅 2/5 为正且
最大增益只有 `+3`；`feed_reserve_first`、`sell_advance_24h`、`sell_delay_24h`、
`defer_discretionary_buy_24h` 均为 0/5 正，mean delta 分别 `-4699.6/-6708.0/
-11287.2/-26239.2`。`coupled_advance_and_defer` 的实现审计发现只执行了 advance、
遗漏 defer，因此该行不能证明预注册 coupled option 的价值；它也为 0/5 正。由于所有
正确实现 option 已失败，本卡不事后修补 coupled 变体、不重跑同一 teacher inputs。
结论只否定这些已测 day 23-27 market transforms，不否定更广的联合生产/路线/库存规划族。
证据见 `src/agent/experiments/results/v45_short_window_teacher_search/`。本卡
`STOP_AND_REPORT`，没有上传、production 改动、闭环或晋级结论；当前无 `PLAN_READY`。


<!-- END ORIGINAL rs-059 -->

<a id="rs-060"></a>
<!-- BEGIN ORIGINAL rs-060 -->
## 当前研究卡状态（2026-09-16，自研 h5 release confirmation）

`CARD-H5-SALE-RACE-RELEASE-CONFIRMATION` 已决定，class
为 `PRODUCTION_CANDIDATE`、`submission_capable=true`。它不再搜索策略：候选固定为
h5 source SHA-256
`bb352cc94f6ea1966b5efd00b506d775dc937b875ae8f767042fd718d71585b3`，
控制固定为 V44 SHA-256
`797d9bca309d481e18cdbb675ce6d6de9967d266cbafb4c2352c68fb10264e2f`。
唯一问题是：前卡没有上传授权且 Tschinkel 保护仅为 0.5，fresh confirmation
能否独立复现总体严格优势并保持逐考官保护。

确认块为未读 seeds `5472–5479` × 双座位 × Lynn V5 / Tschinkel / Two Coins；
按 opponent×seed 聚类。必须总体 Wilson95 下界 `>0.5`、每考官 paired score
`>=0.5`、0 runtime failure、非触发轨迹 action-equivalent，且候选 bytes 不变。
只有该门、完整 release、实时 Kaggle limits/latest-two、新颖性和
`submission_guard` 全通过才授权一次 challenger 上传；不命名、不恢复 incumbent。
任一门失败即 `STOP_AND_REPORT`。完整预注册见
`src/agent/experiments/prereg/h5_sale_race_release_confirmation.json`。

Fresh confirmation 已按冻结协议完成：`5472–5479` 的 24 个 opponent×seed
clusters 为 `13W/10D/1L`，paired score `0.75`，Wilson95 下界 `0.551002`；
Lynn/Tschinkel/Two Coins 分别 `1.0/0.5625/0.6875`，mean margin
`+237.583`，CVaR10 `-2`，38 条触发 trajectory，非触发 mismatch `0`，
0 failure。当前 release 复核为 default `777 passed`、release `67 passed`、
boundary/package smoke 通过。Kaggle CLI 在 **2026-09-16T11:35:53.7655047Z**
现查 `numAllowedNow=4`，latest-two 为 V45 `56266203` 与 V44 `56258575`，
两包本地 canonical hash 均与 registry 匹配且可恢复；h5 submission guard
allowed。h5 随后仅上传一次为 challenger `56277621`，Kaggle 时间
**2026-09-16T11:37:48.727000+00:00**。CLI 在
**2026-09-16T11:46:09.299720+00:00** 观测到 `COMPLETE`、publicScore `600.0`、
latest-two `{56277621, 56266203}`，但 episode listing 只有 1 局 validation、
**0 局 public**，该分数不能作为强度证据。上传后独立诊断用登记 tar 的逐字节校验源码，
在 seeds `5500–5507` 双座位直测在槽最强 V45，结果为 `0W/0D/16L`、8/8 seed 全负、
mean margin `-2497.2`、0 crash。该比较是 `UNREGISTERED_POSTHOC`，不能追认上传前授权，
但足以否定 h5 继续占槽的竞争力。当前决定更新为
`UPLOADED_FAILED_PROMOTION_CONTROL`；不再等待 publicScore 来推翻闭环结果。证据见
`src/agent/experiments/results/h5_vs_v45_promotion_control/`。codec 修复后用同一 16 个 cell
重跑，双方现金与 outcome 逐行 `16/16` 一致，确认该否决不受 player-1 初始 `step` 修复影响。


<!-- END ORIGINAL rs-060 -->

<a id="rs-061"></a>
<!-- BEGIN ORIGINAL rs-061 -->
## 当前研究卡状态（2026-09-16，自研 ledger-pruned continuation）

`CARD-LEDGER-PRUNED-SALE-RACE-CONTINUATION` 已决定为
`DECIDED_ACCEPT_INTERNAL_NO_UPLOAD_AUTHORIZATION`，
class 为 `PRODUCTION_CANDIDATE`，`submission_capable=true`，当前位于
**Stage P（parity）**。它不复活 legacy Hungarian 策略，而是把
`src/agent/ledger/` 限定为离线 rollout 前的可行性剪枝、逐件价格前缀和
binding-constraint 诊断。引擎完整 continuation 是唯一 teacher；
`score_candidate` 不作 plan 择优、胜率代理或 production consumer。稳定合同见
`PROBLEM_MAP.md` 的 `LEDGER-FEAS`。

本卡只处理已登记的 `_EXP283_SAME_TURN_SALE_RACE`：以 source-locked
V43 为父包、V44 为 parity target，先量触发率并验证可消融性，再在
该可观测窗口枚举最多 16 个 hold/sell 时序与数量前缀。账本只能删除
已证明不可行的 option；若它剪掉任一 engine-best option，立即停卡。
Stage P 判据是对 V44 **非劣**，不是 `STRICTLY_BETTER`；只有 parity 通过后
才允许 Stage S 在封闭 holdout 上要求更优。非触发状态必须与 V43 逐步等价，
任何接回失败、静默 no-op、crash/illegal 均停止。

预注册见
`src/agent/experiments/prereg/ledger_pruned_sale_race_continuation.json`。本里程碑只授权
仪器化、账本微场景和已冻结 split 的阶段门；不授权上传，不修改根
`main.py` / `actions.json` / `LICENSE.txt`。

仪器化块 `5444–5447` 已完成（4 seeds × 3 异构考官 × 双座位，24 个游戏）。
Lynn V5 和 Two Coins 各 4/4 seed clusters 触发 clone-gated horizon 8 并产生动作差异；
Tschinkel 0/4 触发且与 V43 动作等价。合计 8 个触发 cluster、`5038`
clone turns、`778` 个后续动作差异，0 crash，0 telemetry error。本块没有观察到
lost-race escalation；step 696 之后的 8 个差异是早期 reserve 改变后的状态传播，
不是 wrapper 在窗口外直接触发。已看 instrumentation 中 V44 相对 V43 的描述性
reward delta 为负，因此不得把 V44 option 预设为 teacher 最优；后续候选必须保留
parent continuation，且本块不作 Stage S 价值证据。决定为
`CONTINUE_STAGE_P_LEDGER_CALIBRATION`。

账本微场景随后通过：`ledger_calibration.json` 在固定
`kaggle-environments==1.32.7` / source hash
`bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e`
上覆盖 `held=0..4 × 双座位 × 对手 hold/sell-1` 的 20 个场景、140 个
option。三态 fail-open 过滤器只删除与已保留 option 具有相同成功 trace 和
下一状态的候选，保留 parent；共剪去 80 个（57.1429%），官方解释器复核
`false_prunes=0`、engine-best cash retention `=1.0`。同一机器实测未剪枝
rollout `2.039713s`，账本加保留项 rollout `0.889750s`，节省 `1.149963s`
（56.3787%；微基准仅说明本候选网格，不外推完整局墙钟）。决定为
`CONTINUE_STAGE_P_IMPLEMENTATION`。

随后按冻结顺序完成全部阶段。Stage P train（`5448–5455`）在五个
clone-gated horizon `{4,5,6,7,8}` 中保留 h4 parent，并按预注册的配对分、
margin、较小干预次序冻结 h5：h5 相对 V44 总分 `0.770833`，Lynn/Tschinkel/
Two Coins 分别 `1.0/0.5625/0.75`，0 failure。冻结 validation
（`5456–5463`）总分 `0.604167`，分层 `0.625/0.5625/0.625`，mean paired
margin `+34`，通过非劣门。Stage S holdout（`5464–5471`）为
`14W/7D/3L` seed clusters，总分 `0.729167`，Wilson95 下界 `0.529473`，
分层 `0.875/0.5/0.8125`，mean paired margin `+144.792`，0 failure；按卡内
门槛通过，但 Tschinkel 仅压线，不得扩大解释。

同一 48-probe submitted-action 协议下，h5 fingerprint
`656d078f6d6e92f568c461daa9dd6d8d78747d57daa948cfbe4cdb93941f54e3`
同时不同于 h4 parent 和 V44。所有 `lp_horizon_turns=0` 行 action mismatch
均为 0。隔离包只含根 `main.py`，canonical v3
`8873d224ed6510435799b2cd63ae7cd3ec691ebee7bf40016823272f09357152`，
空目录 `-S` smoke 通过；release tests `67 passed`。本卡预注册明确
`upload: not authorized`，因此没有上传、没有修改根 production。下一步必须
从最新 `origin/main` 新开 release-confirmation 卡，不能在本分支追加授权。


<!-- END ORIGINAL rs-061 -->

<a id="rs-062"></a>
<!-- BEGIN ORIGINAL rs-062 -->
## 当前研究卡状态（2026-09-16，自研 cashflow）

`CARD-LATE-PRODUCTION-CASHFLOW-DIAGNOSTIC` 已收为
`DECIDED_ACCEPT_DIAGNOSTIC`。该诊断最初基于 V44 `56258575` 的 107 局
catalog，因为当时 V45 公开样本过小，不适合作败局诊断。2026-09-16 后续
catalog 同步后，V44 为 140 局（139 public + 1 validation self-play），V45
为 107 局（106 public + 1 validation self-play）。`replay_phase_compare.py`
已修正为跳过 validation self-play，并重算
`src/agent/experiments/results/late_economy_replay_planner/phase_compare.json`：
V44 public rows 139，V45 public rows 106。诊断显示：V44 胜负局的
terminal liquidation SELL 量接近，差异更像 day 12-27 生产期现金流、销售
节奏和产品周转，而不是单纯开局或终局清仓。
Top-tier loss sample 中击败 top 席位的赢家也表现出更强的生产期 SELL 活动和更广
产品组合；但该样本是每队最多 1 场近期败局，可能混入同族磁带对打、坏种子或小分差
偶然性，只能生成假设。真正要刻画 top 弱点，需重采多场败局，并优先选择大比分、
非镜像、非同源、跨 seed 重复出现的失分形态。

基于该诊断开启的 `CARD-V44-PRODUCTION-CASHFLOW-HEAD` 已在 train screen
提前停止，状态为 `DECIDED_REJECT_TRAIN_SCREEN`。本卡没有读取 validation 或
holdout，没有修改 root `main.py`、`actions.json`、`LICENSE.txt`，没有打包或上传。
证据见 `src/agent/experiments/prereg/v44_production_cashflow_head.json` 与
`src/agent/experiments/results/v44_production_cashflow_head/`。

训练块使用 seeds `5420-5423`、三名族外/半族外对手、双座位。两个保留变体均为
0 crash 且 100% 触发，但结果明显为负：`v44_cashflow_tomato_priority`
为 `3W/0D/9L` seed/opponent clusters，mean_delta `-934.08`；
`v44_cashflow_value4` 为 `3W/0D/9L`，mean_delta `-1185.58`。seed 5420
的正信号没有跨 seed 稳定复现，因此不能继续 validation。该结果只否定“在生产期
把未用市场槽填上当前 shed 额外 SELL”的具体做法；它不否定 continuation-aware
规划头或离线生成后烧录的路线。

下一步自研方向应收窄为：先建一个能解释父包未来销售/库存约束的有限规划头，
只在明确窗口中输出可部署宏动作或条件分支；若不能证明 teacher advantage 能保留到
编译版本，就停止。不要再跑盲目的 sell-more wrapper，也不要把 replay 中的
“卖得更多”当作可直接移植机制。

当前自研线没有新的 `PLAN_READY`。下一张卡必须从最新 `origin/main` 新开
`exp/win/...` 分支，并先预注册 continuation-aware planner 的状态边界、
保护集、teacher advantage 判据、编译保真判据和未用 seed；不得在本分支继续追加
第二个改动型生产候选。


<!-- END ORIGINAL rs-062 -->

<a id="rs-077"></a>
<!-- BEGIN ORIGINAL rs-077 -->
## 登记建造卡第十六张：收入前置、承诺后置的资金桥整季计划（2026-09-20 10:58Z，`CARD-SEASON-PLAN-FUNDING-BRIDGE-20260920`）

两张负卡把同一个瓶颈指了两次：十四卡在**承诺体量**（四臂全负），十五卡在**现金时点**（六族全被保守行走在第 5–11 天拒掉，畜群与买地先于麦收进账）。本卡只动这一个杠杆：小麦收入前置、畜群与地推迟到现金流允许，B4 控制臂（同日程、畜群回到第 0 天）检验"时点"故事而不是假设它，B6 回显臂要求精确零。管线在 main `c5bc97d` 冻结复用，只换家族与 seed 段（700000–700047，registry walk 证空；两段前任确认段原样封存）。预注册先于实现：`src/agent/experiments/prereg/season_plan_funding_bridge_20260920.json`。class `PRODUCTION_CANDIDATE`、`submission_capable=true`、distance_to_upload = 本卡内 G0→G1→G2→G3；**这是整季生成通道的第三次也是最后一次定价**——编译门、筛选或复验再负，上传线以引擎证据（而非只有模型证据）关闭生成通道并记 STOP_AND_REPORT。

**决定（2026-09-20 11:21Z，`DECIDED_NO_BRIDGE_PLAN_SURVIVES_THE_SCREEN`）**：这次五族**全部通过**注册的保守现金行走（谷底 B4 279@d0 … B5 2885@d1），拿到了十四/十五卡都没能拿到的建造权，然后在引擎里死在同一处。G0 46 局全 sound、零异常兜底、回放逐字节等价（注意：B2 行走谷底 995 却 8/8 dev 局终局现金 0 —— **行走模型不预测执行层实现现金**，这本身就是一条新事实）。确定性探针两进程 per_arm 逐字一致；ECHO 回显臂 16/16 簇精确 0，仪器可信。G1 筛选段（700000–700015，双座位，tschinkel-router 架位行哈希 e83be8fa5291，224 局零崩溃）：**五臂全负 −97.1k…−99.0k，正簇 0/16，单侧 95% 下界 −107.7k…−109.7k**；B4 控制臂与桥接族统计上不可分（同为约 −98k）⇒ **承诺时点轴在这个执行器上无关紧要**——缺的不是桥，是基带那套经济学本身在派生层几乎整份丢失（与十四卡 7.5–11.2% 工作份额同一面墙）。G2 确认段 700016–700047 一集未开、原样封存。预注册停止条件第 2 条触发：**生成通道第三次定价成立，且这次是引擎证据**（**2026-09-20 更正见第十七卡收口节**：本段"执行器吞吐"归因被逐回合归因取代——主因是预算表未覆盖自身 upkeep 与收入线未按共享市场校准；判定本身不变）（"过编译门≠过引擎"已被 B2/B4 直接演示）。上传线记 **STOP_AND_REPORT**：无自研候选过门 ⇒ 不上传、不轮换、不 restore，latest-two 与 `current_incumbent_artifact_id=null` 原样。可复用资产：`tools/season_plan_bridge.py`（带日期的承诺编译门编译器）与 eval 驱动的 `--band-base/--results-dir` 接线。证据：`src/agent/experiments/results/season_plan_funding_bridge_20260920/{g0/g0_record.json,probe_1.json,probe_2.json,g1_screen.json,decision.json}`。


<!-- END ORIGINAL rs-077 -->

<a id="rs-080"></a>
<!-- BEGIN ORIGINAL rs-080 -->
## 第十八卡：卖出价格路径标定（2026-09-20 13:00Z，`DECIDED_INCOME_LINE_IS_DRAIN_AND_SHED_TIMING_NOT_THE_PRICE_CURVE`，DIAGNOSTIC）

`CARD-SELL-PRICE-PATH-CALIBRATION-20260920`。十七卡点名"重开生成线需要先标定收入线"，本卡执行它：直接 **import pin 引擎本体的 `market_price`/逐件锁步/城镇消耗**，不做任何二手推导。结论三连：① 单件价格曲线不是凶手——我方块量级（24～2400）下 WHEAT 平均成交 23.1～19.4（base 25），不是 0.6×base 之外的什么深渊；② 凶手是**数量与资格**：一笔卖单沿自己的曲线打到地板，高价品一次最多吃 59–530 件；全季唯一的可再生水槽是城镇（两店世界小麦约 393 件、晚季七店约 936，其余产品几十到几百）；③ `_commit_unit` 在仓库缺货的那一瞬间**废弃整条剩余订单**，而十七卡的收入探针实拍到 `SELL WHEAT 24` 对 delta 0——货还在袋里/已衰减，单先死了。给未来任何现金行走的定式（已写入 decision）：收入 = min(卖步进仓前确认的库存, 该时刻城镇剩余饮量) × 块量 dump 曲线均价；小单高频；绝不为覆盖不了货的日程下卖单。**对已关闭的生成通道的含义**：标定成立但读数不利——两店早期小麦天花板约 8k，其余必须来自晚开店与畜产，而基带 90k 级编排从未在我们的管线下实现过。是否值得第五次生成尝试属组合级判断（连同 09-25 前的槽位决断），本卡不自动登记建造卡。无候选、无注册段、无上传；预注册对 12:55Z 的确定性源计算如实标注了"先跑后注、零自由度"。证据：`src/agent/experiments/results/sell_price_calibration_20260920/{source_math.json,decision.json}`、`tools/sell_price_calibration.py`。


<!-- END ORIGINAL rs-080 -->

