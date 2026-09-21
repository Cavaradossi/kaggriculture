# Historical records: planning

> ARCHIVED: 原记录逐段保留。旧文中的当前状态、PLAN_READY、执行指令和榜单只属于原时点，不构成现行授权。
> 路线解释和结论更正见 [研究历史索引](../EXPERIMENT_HISTORY.md)，当前状态见 [RESEARCH](../RESEARCH.md)。
> 原文中的仓库路径以仓库根目录为基准；缺少 captured_at/source/kind 的外部观察不可引用。

## 本卷目录

- [2026-09-20 - Special action: method families on the base tape closed as all-negative](#eh-001)
- [2026-09-17 - Expansion option extraction rejected as local prefix](#eh-003)
- [2026-09-17 - Tape fork trigger census accepted without Stage 1 entry](#eh-009)
- [2026-09-17 — Pipe7 critical-bundle swap rejected at instrumentation](#eh-019)
- [2026-09-16 CARD-PIPE7-JOINT-TERMINAL-ASSIGNMENT rejected](#eh-023)
- [2026-09-16 CARD-PIPE7-CRITICAL-PATH-RESCUE rejected](#eh-024)
- [2026-09-12 CARD-OFFLINE-TAPE-FACTORY](#eh-035)
- [2026-08-19 YARN-HERD14-001 uploaded 55611330](#eh-040)
- [2026-08-19 YARN-HERD14-001 validation pass holdout sealed](#eh-041)
- [2026-08-18 MELON12-PREREG-001 uploaded 55604954](#eh-042)
- [2026-08-15 P2 基座：day-option-compiler-001](#eh-044)
- [2026-08-15 P2/P3 候选：option-consumer-001](#eh-045)
- [2026-08-15 P2 归因：option-consumer-001-attribution](#eh-046)
- [2026-08-15 P2 轨迹归因：option-consumer-001-trajectory](#eh-047)
- [2026-08-15 P2/P3 候选：herd-feed-oracle-001](#eh-048)
- [2026-08-15 P2 repair lane：option-consumer-v2-001（ARCHIVED + COOLDOWN）](#eh-049)
- [19. Imported blackbox crop lanes: no survivor（2026-08-15）](#eh-055)
- [23. option_consumer v1 翻倍种子复验（Q51）：显著正信号但仍 PROMISING / INVALID_COMPARISON / UNREGISTERED_POSTHOC / NOT_UPLOADABLE（2026-08-16）](#eh-059)
- [24. option_consumer v1 权威复验（Q52）：冻结 incumbent 头对头 = INCONCLUSIVE，仍 PROMISING / NOT_UPLOADABLE（2026-08-16）](#eh-060)
- [登记搜索卡二：用整局 rollout 搜"这盘磁带买多买少"（2026-09-19 14:55Z，`CARD-TAPE-VARIANT-ROLLOUT-SEARCH-20260919`）](#rs-001)
- [登记搜索卡（方法族轮第一张）：同一批活，换个顺序做，走路能省多少（2026-09-19 14:40Z，`CARD-JOB-ORDER-RESEQUENCING-20260919`）](#rs-002)
- [登记建造卡：保留录音的活序，只把"去哪块地"交给活状态（2026-09-19 14:10Z，`CARD-TAPE-SEQUENCE-EXECUTOR-20260919`）](#rs-003)
- [组合评审：六条生成通道由量测定价，下一张卡是方法族轮的搜索卡（2026-09-19 14:35Z 改写）](#rs-004)
- [登记建造卡：把磁带翻成任务清单，线上逐回合决定每个工人下一件事（2026-09-19 13:05Z，`CARD-WORKER-TASK-QUEUE-20260919`）](#rs-005)
- [磁带编译层卡与一处结构性更正（2026-09-19 08:40Z，`CARD-TAPE-COMPILER-LAYER-20260919`）](#rs-008)
- [组合评审的修订（2026-09-19，登记 `CARD-CONDITIONAL-FERTILISER-TRIGGER-20260919`）](#rs-009)
- [正式组合评审与下一张卡（2026-09-19，施肥产量预算：把我们已经在浪费的工时换成小麦）](#rs-010)
- [当前研究卡状态（2026-09-19，wheat output source：整段产量差是「每株产量」，而他们用肥料我们从来不用）](#rs-014)
- [当前研究卡状态（2026-09-19，tape order repair stopped at Stage D）](#rs-023)
- [自研搜索重启：累积式群体搜索（2026-09-17 夜，脚手架 + gen1）](#rs-030)
- [当前研究卡状态（2026-09-17，Expansion option extraction DIAGNOSTIC）](#rs-031)
- [当前研究卡状态（2026-09-17，Tape fork trigger census）](#rs-038)
- [当前研究卡状态（2026-09-17，Pipe7 critical-bundle swap）](#rs-050)
- [当前研究卡状态（2026-09-16，Pipe7 joint terminal assignment）](#rs-054)
- [当前研究卡状态（2026-09-16，Pipe7 critical-path rescue）](#rs-055)
- [组合判断与登记建造卡：整季计划生成（2026-09-20 09:35Z，`CARD-SEASON-PLAN-GENERATION-20260920`）](#rs-075)
- [登记建造卡第十五张：把地块、队列、劳力按基带量级联合排程（2026-09-20 10:47Z，`CARD-SEASON-PLAN-JOINT-SCALE-20260920`）](#rs-076)
- [登记建造卡第十七张：把日程编译成工人级任务链（2026-09-20 11:35Z，`CARD-MISSION-CHAIN-EXECUTOR-20260920`）](#rs-078)
- [第十七卡收口（2026-09-20 12:12Z，`DECIDED_DISPATCH_DELIVERS_WORK_THE_PLANS_INCOME_LINE_DOES_NOT_SURVIVE_THE_MARKET`）](#rs-079)
- [第十九卡收口（2026-09-20 13:22Z，`DECIDED_ANIMAL_CENTRE_PLAN_ALSO_LOSES_TO_BASE_REALISATION_ABSTRACTION_IS_DEAD`）](#rs-081)

<a id="eh-001"></a>
<!-- BEGIN ORIGINAL eh-001 -->
## 2026-09-20 - Special action: method families on the base tape closed as all-negative

- **Scope / branch**: operator-authorized special action (outside the card
  mechanism) / `special/win/method-suite`; results reported here, no research
  card registered. Operator bar was "any improvement versus the base tape
  counts"; none was obtained, which is the finding.
- **Operations-research beam** (first real run of the MODELING 7.1 second
  factory stage): 22 named macro arms over the day6-9 window, 24 dev seeds,
  two live examiners, same-cell paired shifts, 37 live cells; zero arms
  positive. Largest causal effect measured in the repository: delaying or
  deleting the step-150 NE land purchase costs 50k-70k cash per season.
  Machine-learning lane (numpy CART on paired shifts) collapses to the shipped
  route and is certified byte-equal on 128 holdout cells; reinforcement-learning
  lane (full-feedback batch policy gradient, behaviour-cloned warm start)
  regresses on the two contexts it dared to move (-718 / -1,198, se ~730);
  the hindsight per-bucket oracle also regresses (-1,378 / -1,799). Round two
  widened training to 111 cells and coarsened contexts; every bucket-arm pair
  stayed negative (best: wheat round-trip cut -58 to -68, se ~2).
- **Random-neighbourhood probes**: 40 legal micro-moves per window. In
  day6-9 none survives (30/40 are absorbed into behavioural no-ops by the
  entry overlays and silent rejections). In day10-27 three arms replicate on
  16 fresh confirm seeds (+2.3 / +6.9 / +12.0 pooled, 27 cells same sign),
  overturning the stronger "locally optimal everywhere" claim into "expansion
  window has zero residual; late scattered sell orders leave an economically
  negligible +0.01% residual".
- **Instrument lessons recorded**: an all-zero paired batch is a broken gauge
  before it is a finding (first jitter batch shipped un-edited packages because
  the generator lambda returned the editor instead of applying it); any state
  bucketing must be proven non-empty under the shipped routing first (the
  yarn bucket is structurally empty).
- **Seeds consumed**: dev 35000-35103, holdouts 7301-7332 and 7401-7432.
  Reserved bands untouched. Evidence: `src/agent/experiments/results/
  method_suite_20260919/` (manifest, manifest_round2, packages, screen_summary,
  beam_verdict, learning_models, learning_verdicts, round2_verdict,
  jitter_verdict, jitter2_verdict, jitter2_confirm, decision).
- **Reusable assets merged**: `tools/method_suite_arms.py` (fail-closed tape
  window validator with named and windowed modes), `tools/method_suite_learn.py`
  (selector compiler that keeps shipped routing outside named contexts),
  `tools/method_suite_run.py` (paired batch driver with resume, heartbeat and
  budget guard), `tools/method_suite_jitter.py`, `tools/method_suite_round2.py`,
  and `tests/t0_contract/test_method_suite_tape_tooling.py`.


<!-- END ORIGINAL eh-001 -->

<a id="eh-003"></a>
<!-- BEGIN ORIGINAL eh-003 -->
## 2026-09-17 - Expansion option extraction rejected as local prefix

- **Card / branch**: `CARD-EXPANSION-OPTION-EXTRACTION` /
  `exp/win/expansion-option-extraction`; `DIAGNOSTIC`, not submission capable.
- **Question**: whether a verbatim top-live day6-to-day9 (`144..216`) action
  prefix can be transplanted onto one of the five audited V46 day6 start states
  while preserving the accepted reconnect contract and improving the preregistered
  lower-bound value proxy by at least 1000 coins over the same V46 row.
- **Protocol**: preregistered a read-only 5 x 5 enumeration over audited raw
  replays. The V46 submission catalog audited as
  `REPLAY CATALOG OK: 86 episodes`; the top-live reference catalog audited as
  `REPLAY CATALOG OK: 160 episodes`. No production code, closed-loop games,
  fresh seeds, package, upload, or terminal-reward selection.
- **Result**: extraction succeeded for all 5 V46 day6 starts and all 5 top-live
  prefixes, but all 25 candidates failed before any delta gate could pass:
  20 rejected on conservative negative-money checks and 5 on short SELL
  inventory checks.
- **Decision**: `DIAGNOSTIC_REJECT`. A whole-window verbatim top-live expansion
  prefix is not a reconnect-preserving local option on these V46 starts. Do not
  register a `144..216` whole-window rewrite as the next production candidate;
  portfolio should shift to another phase-gap family before any new card.
- **Evidence**: `src/agent/experiments/results/expansion_option_extraction/`.


<!-- END ORIGINAL eh-003 -->

<a id="eh-009"></a>
<!-- BEGIN ORIGINAL eh-009 -->
## 2026-09-17 - Tape fork trigger census accepted without Stage 1 entry

- **Card / branch**: `CARD-TAPE-FORK-TRIGGER-CENSUS` /
  `exp/win/tape-fork-trigger-census`; `DIAGNOSTIC`, not submission capable.
- **Question**: after two race-family production candidates failed to trigger,
  which named tape fork family, if any, has enough coverage and margin dispersion
  to justify a later Stage 1 production-candidate search?
- **Protocol**: root production `main.py` was recorded through `IsolatedFileAgent`
  on fresh seeds `6248–6251`, both seats, opponents Tschinkel, King, and Two
  Coins; 24 games total. The card recorded F1 first-two shops, F2 yarn flag, F3
  final-plan presence, F4 later unlock count, route labels, rewards, and margins.
- **Result**: 24/24 games completed DONE/DONE with zero hard failure and zero
  unknown plan-0 labels. Exact F1 shop-pair families each covered only one seed
  cluster. F2/F3/F4 covered all four seed clusters but were constants in this
  block: `yarn=False`, `final=True`, `F4 count=6`.
- **Decision**: `DECIDED_ACCEPT_DIAGNOSTIC_NO_STAGE1_ENTRY`. The census is valid,
  but it does not identify a deployable fork choice, so no Stage 1 search or
  production card is opened from this panel. No production, package, upload, or
  latest-two change.
- **Evidence**: `src/agent/experiments/results/tape_fork_trigger_census/survey.json`.


<!-- END ORIGINAL eh-009 -->

<a id="eh-019"></a>
<!-- BEGIN ORIGINAL eh-019 -->
## 2026-09-17 — Pipe7 critical-bundle swap rejected at instrumentation

- **Card / branch**: `CARD-PIPE7-CRITICAL-BUNDLE-SWAP` /
  `exp/win/pipe7-critical-bundle-swap`; `PRODUCTION_CANDIDATE`.
- **Question**: can one state-defined critical mature bundle per worker expose a
  useful pairwise assignment inversion without the prior bundle cross-product?
- **Implementation**: complete Pipe7 step-712 schedule remained candidate zero.
  Each worker selected one minimum-slack/high-value reachable bundle; each
  unordered worker pair proposed at most one cross-assignment. Exact own-state
  simulation retained the prior full-parent sold-unit dominance certificate.
- **Instrumentation**: seeds `5756–5759`, both seats, Tschinkel / King / Two
  Coins. All 24 games were `DONE/DONE` with zero hard failures. Fourteen parent
  planner calls all captured accepted complete Pipe7 plans. The generator built
  114 schedules, at most 9 per call, with zero `C(n,2)` violations; all 114
  reached exact simulation, zero timed out, and max planning was `63.84 ms`.
- **Result / decision**: zero exact simulation produced a sold-unit dominance
  certificate, so acceptance was zero and the instrumentation gate failed:
  `DECIDED_REJECT_INSTRUMENTATION_NO_DOMINANCE`. This resolves the prior
  representation/runtime defect but rejects this single-critical-bundle swap.
  It does not authorize a second bundle, alternate ranking, or weaker
  certificate post hoc.
- **Data boundary**: Stage P `5760–5775`, Stage S `5776–5783`, and Pipe7
  promotion `5784–5799` stayed unread and are closed. Production, package, and
  upload were unchanged.
- **Evidence**:
  `src/agent/experiments/results/pipe7_critical_bundle_swap/instrumentation.json`.


<!-- END ORIGINAL eh-019 -->

<a id="eh-023"></a>
<!-- BEGIN ORIGINAL eh-023 -->
## 2026-09-16 CARD-PIPE7-JOINT-TERMINAL-ASSIGNMENT rejected

- **Branch / prereg**: `exp/win/pipe7-joint-terminal-assignment`; prereg commit `c2735ae`;
  `PRODUCTION_CANDIDATE`, frozen repaired Pipe7 parent SHA-256 `5f558cd3...8b95d0`.
- **Question**: can a two-worker joint task reassignment strictly dominate the complete
  wrapper-composed Pipe7 step-712 plan, which optimizes workers sequentially?
- **Instrumentation**: seeds `5644–5647`, both seats, Tschinkel/King/Two Coins. All 24 games were
  `DONE/DONE`, with zero hard failures, 22 complete accepted parent plans, and eligible schedules in
  4/4 seed clusters.
- **Result**: the naive two-worker/two-target cross-product produced 86,420 schedules. Candidate
  construction and sorting crossed the preregistered 80 ms cap before the first exact simulation in
  every call: zero certificates, zero accepts, maximum planning about 665.0 ms.
- **Decision**: `DECIDED_REJECT_INSTRUMENTATION_NO_CERTIFICATE_AND_RUNTIME`. Seeds `5648–5687`
  remain unread and closed. This rejects the tested candidate representation, not all joint assignment;
  pruning or task compression requires a fresh card and portfolio selection.
- **Evidence**: `src/agent/experiments/results/pipe7_joint_terminal_assignment/{instrumentation,decision}.json`.
  No production, package, upload, validation, holdout, or promotion change occurred.


<!-- END ORIGINAL eh-023 -->

<a id="eh-024"></a>
<!-- BEGIN ORIGINAL eh-024 -->
## 2026-09-16 CARD-PIPE7-CRITICAL-PATH-RESCUE rejected

- **Branch / prereg**: `exp/win/pipe7-critical-path-rescue`; prereg commit `d8a79cb`;
  `PRODUCTION_CANDIDATE`, frozen repaired Pipe7 parent SHA-256 `5f558cd3...8b95d0`.
- **Question**: can an observable zero-slack final-day resource route, accepted only by an exact
  own-state dominance certificate, improve Pipe7 without searching an opening quantity or fixed horizon?
- **Instrumentation**: seeds `5600–5603`, both seats, Tschinkel/King/Two Coins, 24 games. All
  `DONE/DONE`, 0 reported model/certificate errors, 4/4 seed clusters accepted a route at step
  701/702/711. The first runtime attempt is retained separately; it failed because the wrapper referenced
  `perf_counter` outside its namespace and consumed no later block.
- **Stage P train**: seeds `5604–5611`; 48 candidate + 48 parent games. Correct paired game-margin
  comparison was `2W/0D/6L`, score `0.2083`, Wilson95 `[0.0530,0.5529]`, mean `−756.7`, CVaR10
  `−4808.6`, 0 hard failure. Opponent scores were King `0.125`, Tschinkel `0.25`, Two Coins `0.25`.
- **Diagnosis**: the new certificate compared against the route chassis shadow, not the fully composed
  Pipe7 parent that runs its own stronger terminal planner at step 712. Pre-712 commitment could therefore
  dominate the chassis baseline while displacing a better parent plan. This is a baseline-identity failure,
  not evidence against exact certificates in general.
- **Decision**: `DECIDED_REJECT_INVALID_PARENT_SHADOW_AND_STAGE_P_WORSE`. Validation `5612–5619`,
  holdout `5620–5627` and promotion `5628–5643` remain unread and closed. No package, upload or production
  change. Evidence: `src/agent/experiments/results/pipe7_critical_path_rescue/decision.json`.


<!-- END ORIGINAL eh-024 -->

<a id="eh-035"></a>
<!-- BEGIN ORIGINAL eh-035 -->
## 2026-09-12 CARD-OFFLINE-TAPE-FACTORY

- 假设：生产 0909 的 submitted 动作可录成 719 步磁带，无状态回放后逐步 action 与终局现金相等。过门只证明工厂管道。
- 实现：`exp/win/offline-tape-factory`；`tools/tape_factory.py` 经 `IsolatedFileAgent` 加载根 0909，不 import `main`；T0 `tests/t0_contract/test_tape_factory_record_replay.py`。
- 结果：身份 seed 0 vs PASS digest `f86af8b5…`、奖励 195736.0。Stage 0 `4964–4971` 双座位 vs PASS 16/16 相等，墙钟 91.841 s。16 局均为 in-support plan 0；含纱路径由身份探针覆盖。根包未改。
- 决策：`DECIDED_ACCEPT_FOUNDATION`。`STOP_AND_REPORT`，没有 `PLAN_READY`。不搜盘、不改根包、不上传。证据 `src/agent/experiments/results/offline_tape_factory/`。


<!-- END ORIGINAL eh-035 -->

<a id="eh-040"></a>
<!-- BEGIN ORIGINAL eh-040 -->
## 2026-08-19 YARN-HERD14-001 uploaded 55611330

- 假设：冻结 melon12 上 `yarn_branch_animals` 18→14 相对 live dump 过 smoke/val/holdout。
- 结果：smoke 4/4 SB；val dump 13/16 SB mean +5207；holdout dump **15/16** SB mean +5627，CVaR10 52388≥44215；vs melon12 INCONCLUSIVE 非 WORSE。0 crash。canonical `32e9224c…`。
- 决策：`DECIDED_ACCEPT`；上传 `55611330` 于 `2026-08-19 00:42:37` UTC。`main` 未改。公开窗 CLI **886.2**，35 公开 19W/16L，低于 melon12/dump；不轮换。


<!-- END ORIGINAL eh-040 -->

<a id="eh-041"></a>
<!-- BEGIN ORIGINAL eh-041 -->
## 2026-08-19 YARN-HERD14-001 validation pass holdout sealed

- 假设：冻结 melon12 本体上 `yarn_branch_animals` 18→14，相对 live dump `55599729` 在未读 seed 上非 WORSE，且 validation ≥13/16 且 mean margin>0；相对 melon12 本体不得 WORSE。
- 实现：`exp/win/yarn-herd14` / `.wt_yarn_herd14`；候选 dist `yarn-herd14-on` 仅改该整数；不改 `main`。
- 结果：smoke `18000–18003` vs dump 4/4 SB mean +7662。validation `18004–18019` vs dump 13/16 SB mean +5207；vs melon12 5W/7D/4L INCONCLUSIVE mean +185。0 crash。holdout 未读。
- 决策：本轮停在 validation；holdout/打包/上传须另授权。本条不授权合入 `main`。


<!-- END ORIGINAL eh-041 -->

<a id="eh-042"></a>
<!-- BEGIN ORIGINAL eh-042 -->
## 2026-08-18 MELON12-PREREG-001 uploaded 55604954

- 假设：在冻结 `55599729`（P3-port + day≥8 dump_shed）上把 `melon_early_cap` 15→12，能在未读 seed 上对 production、incumbent 与 live control 达到 `STRICTLY_BETTER`。
- 实现：专用分支 `exp/win/melon12-prereg`；候选即冻结 `.wt_dump_gate/dist/dump-melon12`；不叠 staged-bind、herd freeze、`opening_book`。
- 结果：smoke `16600–16603` vs forcesell `INCONCLUSIVE` 2/4 mean +505（非 WORSE）。validation `16604–16619`：production 16/16、incumbent 13/16、forcesell 12/16 均为 `STRICTLY_BETTER`。holdout `16620–16635`：16/16、14/16、14/16，forcesell mean +4752。0 crash。canonical `6d78b4ef…`，fingerprint `96efa724…`（对照 forcesell `6b2e1810…`）。
- 决策：`DECIDED_ACCEPT`；上传 `55604954` 于 `2026-08-18 16:32:14` UTC。`main` 生产默认未改。墙钟等到 `18:32` UTC 后再看公开场。本条不授权再叠开局 knobs。


<!-- END ORIGINAL eh-042 -->

<a id="eh-044"></a>
<!-- BEGIN ORIGINAL eh-044 -->
## 2026-08-15 P2 基座：day-option-compiler-001

- 假设：在接入线上策略前，先用一个离线 day-boundary option compiler 表达土地、生产、现金 reserve 与终局清算的 coupled option，并用显式 transition 检查引擎约束。
- 实现：新增 `tools/day_option_compiler.py`、预注册 `src/agent/experiments/prereg/day_option_compiler.json`、8 个 synthetic boundary scenarios 与默认快速契约测试。
- 结果：`src/agent/experiments/results/day_option_compiler_001.json` 为 `FOUNDATION_PASS`；默认 pytest `493 passed, 66 deselected`，`tools/boundary_scan.py` 通过。
- 决策：仅作为 P2 基座完成；不授权 production hook、策略晋级、打包或上传。下一步若做 consumer，必须另行预注册 closed-loop train/validation/holdout 和 scripted opponent matrix。


<!-- END ORIGINAL eh-044 -->

<a id="eh-045"></a>
<!-- BEGIN ORIGINAL eh-045 -->
## 2026-08-15 P2/P3 候选：option-consumer-001

- 假设：把 `day-option-compiler-001` 的状态形状接成默认 OFF 的 coupled macro consumer，联合切换第二 paid land、crew envelope、WHEAT/STRAWBERRY production push 与 MELON cap，能比单独 land/crew/cap 开关更稳。
- 实现：新增 `option_consumer` 策略层与 telemetry，生产 `strategy.json` 显式保持 `false`；预注册 train `30,31`、validation `32,33`、holdout `34,35`，对 5 个 scripted archetype 双座位并与 production control 做 delta。
- 结果：train matrix `9W/0D/1L`、Wilson95 `[0.596,0.982]`、mean delta `+1189.1`、0 crash，但 `min_reward_delta=-14355.0`，违反预注册 lower-tail gate。
- 决策：`REJECTED_TRAIN_GATE`；validation/holdout 未读，不打包、不上传，生产默认不变。后续不得调阈值重跑同一候选，应先做 option telemetry/attribution 或换更强 oracle。


<!-- END ORIGINAL eh-045 -->

<a id="eh-046"></a>
<!-- BEGIN ORIGINAL eh-046 -->
## 2026-08-15 P2 归因：option-consumer-001-attribution

- 范围：只聚合 `src/agent/experiments/results/option_consumer_train.json`，不运行新 episode，不读取 validation/holdout。
- 结果：20 行 paired delta 中 mean reward delta `+1189.1`、min reward delta `-14355.0`；唯一负 margin cluster 为 `top_tier_cow_sheep_profile-s30`（margin sum `-56`），worst reward row 是 cow/sheep seed31 candidate_first，candidate/control reward `118120/132475`。
- 归因：按对手聚合，`early_land2_capital` 与 cow/sheep profile 都有负 mean reward delta，说明 coupled option 可能用更高风险换 margin，tail 风险不是单一阈值可解释。
- 决策：不授权策略修改或上传；下一步若继续 P2，应先做 per-day activation/resource trajectory telemetry，或改用更强 offline oracle。


<!-- END ORIGINAL eh-046 -->

<a id="eh-047"></a>
<!-- BEGIN ORIGINAL eh-047 -->
## 2026-08-15 P2 轨迹归因：option-consumer-001-trajectory

- 范围：train-only 重跑 cow/sheep seeds `30,31` 与 early-land2 seed `30`，双座位 candidate/control 共 12 局；不读取 validation/holdout，不作晋级判据。
- 结果：最差行 cow/sheep seed31 candidate_first 在 day11-18 全部触发 option。candidate day15 起 STRAWBERRY `40` vs control `34`，WHEAT `0` vs control `6`；day19 后 COW 数开始低于 control，day27-29 为 `7COW/11SHEEP` vs `10COW/8SHEEP`，终局现金差扩大到约 `-16080`。
- 归因：lower-tail 不是 option 未触发，而是 crop push 与 feed/herd retention 未被同一 oracle 约束，导致 cow/sheep profile 下绝对 reward tail 回退。
- 决策：不授权阈值调参；后续必须先做 feed reserve + herd retention + crop cap 联合 oracle，或切到另一个架构 lane。


<!-- END ORIGINAL eh-047 -->

<a id="eh-048"></a>
<!-- BEGIN ORIGINAL eh-048 -->
## 2026-08-15 P2/P3 候选：herd-feed-oracle-001

- 假设：在 high-herd 且 WHEAT runway 不足时，用 joint feed reserve + herd retention + crop cap invariant 提前保护 WHEAT，可以修复 `option-consumer-001` 的 lower-tail。
- 实现：新增默认 OFF 的 `herd_feed_oracle` 层；触发时提高 WHEAT cap/priority，并冻结 STRAWBERRY/MELON/CARROT/TOMATO 到当前 exposure。生产 `strategy.json` 保持 `false`。
- 结果：train seeds `40,41` × 5 scripted opponents × 双座位，相对 production control 为 `8W/0D/2L`、Wilson95 `[0.490,0.943]`、mean delta `+5659.8`、0 crash，但 `min_reward_delta=-12838.0`，负簇为 `early_land2_capital-s41` 与 `melon_pressure_probe-s40`。
- 决策：`REJECTED_TRAIN_GATE`；validation/holdout 未读，不打包、不上传。两个 P2/P3 shallow consumer/oracle 均有均值胜面但 tail 回退，该 lane 进入 cooldown；后续不得调 `feed_days/min_wheat_cap/freeze_crops` 重跑，应转向离线 resource oracle/DP 或新架构。


<!-- END ORIGINAL eh-048 -->

<a id="eh-049"></a>
<!-- BEGIN ORIGINAL eh-049 -->
## 2026-08-15 P2 repair lane：option-consumer-v2-001（ARCHIVED + COOLDOWN）

- 假设：在 `option-consumer-001` 的 coupled push 之外加一个机制性 joint-risk 回退（maintain），当 macro option 无法同时保证维护、现金储备、shed 容量与终局可清算性时回到 maintain，从而修复 lower-tail 同时保留 train 均值胜面（用户规则：最多一次 repair，未过则归档 cooldown）。
- 实现：新增默认 OFF 的 `option_consumer_v2` 策略层（`strategy.py` 注册 `L_OPTION_CONSUMER_V2`；`planner_day.py` 新增 `_option_consumer_v2_state` / `_apply_option_consumer_v2`；`strategy.json` 加 `option_consumer_v2` 开关与 fallback 阈值）。与 v1 相同 push（WHEAT 50→56、STRAWBERRY 34→40、CARROT 4→8、MELON cap 10），但 joint-risk 谓词（维护 + 现金储备 + shed 余量 + 终局可清算 + COW 线资本预留 + crop 上限）全满足才施加；否则 null transform（与 v1-OFF 逐字节一致）。生产 `strategy.json` 保持 `false`。
- 结果：train seeds `30,31` × 5 scripted opponents × 双座位，相对 production control 为 `0W/10D/0L`、Wilson95 `[0.237,0.763]`、mean delta `0.0`、min delta `0.0`、0 crash（合并 artifact：`src/agent/experiments/results/option_consumer_v2_train_gate.json`）。telemetry 探针确认 v2 每局触发 400+ 次，但 joint-risk 谓词在绝大多数触发日失败（主因 `shed_headroom`：push 增量 ~76 shed 单位超过中期可用余量；次因 `cow_capital`/`cash_reserve`），仅间歇 push，且间歇 push 不复制 v1 的 marginal win。
- 决策：`REJECTED_TRAIN_GATE` + 归档 cooldown；validation `32,33` / holdout `34,35` 不读，不打包、不上传，生产保持 `option_consumer=false` 与 `option_consumer_v2=false`。结论：v2 通过"几乎不 push"消除 tail，同时也消去 v1 的均值增益 → 与 control 无差异；seat/matchup 不稳定性（seed30/seed31 触发日状态相同却在 day19+ 分叉，Q44/Q45）非 plan-time 状态守卫可修。下一步必须换离线 resource oracle/DP 或新架构 lane，不得调 v2 阈值重跑同一候选。


<!-- END ORIGINAL eh-049 -->

<a id="eh-055"></a>
<!-- BEGIN ORIGINAL eh-055 -->
## 19. Imported blackbox crop lanes: no survivor（2026-08-15）

- **问题**：从独立 `Kaggriculture_blackbox` workspace 导入行为上不同的 crop architecture，检验它们是否能绕开当前 champion 的局部参数瓶颈。导入候选只作为外部 file agent 进入 paired gate；不合并生产 hook、不改 `strategy.json`、不授权上传。
- **门禁**：冻结 champion `55475353` / commit `6ad08fe`；train seeds `0..7`，双座位按 seed 聚类；只有 Wilson95 下界 `>0.5`、candidate mean/min 不回退、0 crash/illegal/status failure 才能进入 validation。validation/holdout 因 train 失败保持未读。
- **结果**：
  - `bb-tokenized-single-farmer-crop-v20260815-0848`：`0/8` clusters，Wilson95 `[0.000,0.324]`，mean/min `11995.0/11554.0`，0 crash。
  - `bb-multiworker-crop-grid-v20260815-0918`：`0/8` clusters，Wilson95 `[0.000,0.324]`，mean/min `16396.9/15851.0`，0 crash。
  - `bb-landrush-crop-factory-v20260815-0942`：`0/8` clusters，Wilson95 `[0.000,0.324]`，mean/min `22950.6/21452.0`，0 crash。
- **决策**：`NO_SURVIVOR_FOR_IMPORTED_BLACKBOX_CROP_LANES`。该 imported crop family 停止；后续若继续架构搜索，必须换真正不同的 family，而不是继续 crop-grid / landrush crop tweak。生产默认保持不变，不打包、不上传。
- **证据**：`src/agent/experiments/prereg/bb_multiworker_crop_grid.json`、`src/agent/experiments/results/bb_imported_crop_lanes.json`、`replay_catalog/references/bb-tokenized-single-farmer-001-train-vs-champion.json`、`replay_catalog/references/bb-multiworker-crop-grid-001-train-vs-champion.json`、`replay_catalog/references/bb-landrush-crop-factory-001-train-vs-champion.json`。


<!-- END ORIGINAL eh-055 -->

<a id="eh-059"></a>
<!-- BEGIN ORIGINAL eh-059 -->
## 23. option_consumer v1 翻倍种子复验（Q51）：显著正信号但仍 PROMISING / INVALID_COMPARISON / UNREGISTERED_POSTHOC / NOT_UPLOADABLE（2026-08-16）

> **状态修正（用户复核后）**：原结论 `NO_SURVIVOR` 与"champion-only `STRICTLY_BETTER`"均**不成立**。正确状态为 `PROMISING / INVALID_COMPARISON / UNREGISTERED_POSTHOC / NOT_UPLOADABLE`。commit `545677f` 保留为日志，但**不授权打包/上传/holdout**。详见下方"决策"四缺陷与 Q52 权威复验路径。

- **问题**：Q49 中 `option_consumer_v1` 是唯一带正信号的候选（paired `0.583`、ci_low `0.483` 仅差一线 `STRICTLY_BETTER`）。依用户批准的两步计划：(1) 先修 `tools/scripted_opponents.py` 的对手退化（压力命令被截断导致 4 个 archetype 动作塌缩为同一 production 玩法）；(2) 用翻倍 champion seeds（32→64）+ 修复后（动作分化）的 scripted 对手，对 `option_consumer_v1` 做一次原样更大样本复验，看是否达到 `STRICTLY_BETTER`。即检验 Q49 的“仅差一线”是否真实可越线。
- **门禁**：对照组 = 生产默认 `main.py`@HEAD `f6479fa`（in-process per-call `strategy._CACHE` save/restore；strategy `b055c8b9`，BUILD_ID `0.1+f6479fa-dirty.07ad3a03.8b39324d.c1660af2.a6679dae`，`dirty` 仅来自未提交的 `tools/scripted_opponents.py` 与 `tools/reverify_survivor.py` 改动；`src/` 与 git HEAD 一致；routing=`hungarian`，staged_cap2/opening_book/terminal_sweep 开，option_consumer 关）。`option_consumer_v1` 仅一次原样复验，不调参、不换指标、不读 holdout、不偷看 seed。全新 seeds：champion `100–163`×双座位 = 64 cluster，scripted `200–215`×双座位 = 16 cluster/对手，5 对手共 128 cluster。主指标 = 配对 W/D/L + Wilson95 下界；风险 = CVaR10 + disaster_rate（仅归因）；单局最低分只记录、只归因、绝不单独否决。`STRICTLY_BETTER` 需同时满足 `ci_low>0.5` 且 `crashes==0` 且 `mean_paired_margin>=0` 且 `disaster_rate_cand<=disaster_rate_ctrl`。harness 运行于用户自有终端（无沙箱时长上限），worker 数自适应 `min(cpu_count,8)=8`。
- **结果**：
  - 整体：`83W/0D/45L` paired `0.6484` Wilson95 [`0.5625`,`0.7257`] mean_margin `−1669.4`、cvar10 `92433.6/97987.5`、disaster `0/0`、min_cand `76474.0`、0 crash → **`ci_low 0.5625>0.5`（win-rate 提升显著）但 `mean_paired_margin −1669.4<0`**，整体判定 `WORSE`（未过 `STRICTLY_BETTER`）。
  - 逐对手 champion（64 cluster，唯一非退化、唯一有意义锦标赛代理）：`43W/21L` paired `0.6719` ci[`0.550`,`0.774`] mean_margin `+2562.7`、mean_cand `130696.3`、mean_ctrl `129414.9`、min_cand `76474.0`、cvar10 `95723.8/99034.2`、disaster `0/0`、0 crash → **champion-only `STRICTLY_BETTER`**（四条件全过：ci_low `0.550`>0.5、crashes 0、margin `+2562.7`≥0、disaster 0≤0）。
  - 逐对手 4 scripted（各 16 cluster）：全 `10W/6L` paired `0.625` ci[`0.386`,`0.815`] mean_margin `−5901.6`、mean_cand `128406.3`、mean_ctrl `131357.1`、min_cand `88769.0`、cvar10 `93284.0/103540.0`、disaster `0/0`、0 crash。四个 archetype 的 `mean_cand` 与 `mean_ctrl` **逐字节相同**（128406.3 / 131357.1），且 win/loss 完全相同 → 修复后动作已分化，但**奖励层面仍退化**，未提供独立覆盖。
  - **对手矩阵退化（与 Q49 同，仍成立且经奖励层确认）**：4 个 scripted archetype 在本复验中 reward 与 W/D/L 完全相等（mean `131357.1`、min `79130.0`，逐字节一致），仅 `champion` 给出不同分布。即压力前置修复使动作分化，但我们的生产/候选 agent 的 realized coin 对对手市场压力不敏感，`tools/scripted_opponents.py` 的 4 个 archetype 在奖励上等价为 1 个；128 cluster 的实际独立信息约等于 `champion 64 cluster + 1 个退化 scripted 块`（64 cluster，但相关）。整体负 margin（`−1669.4`）完全由该退化 scripted 块贡献（其 `−5901.6`；champion 块为 `+2562.7`），而候选在 scripted 块上仍赢 `10W/6L`（62.5%）——赢多但输得重，使 mean margin 转负。
- **决策**：`PROMISING / INVALID_COMPARISON / UNREGISTERED_POSTHOC / NOT_UPLOADABLE`（用户复核后修正，原 `NO_SURVIVOR` 撤回）。`option_consumer_v1` 仍是当前最有希望被误杀的路线（`+2563` own-balance 增量、`43/21` 正信号，明显正、不应判死）；但 `545677f` 的 `ci_low=0.550` 是对**错误二项事件**（我方余额比较 `cand_own − ctrl_own`）计算的 Wilson 下界，且"冠军"对手是**活 production self-play** 而非冻结 incumbent，故不能称为有效晋级。`545677f` 不构成 promote 证据。四个方法学缺陷（使结论 INVALID_COMPARISON）：(1) **配对指标算错**——harness 只存我方 reward，聚合算 `cand_own − ctrl_own` 而非实际比赛 margin（`own − opp` 同局）；`43W/21L` 非真实比赛 W/D/L，也非 game-margin improvement（候选提自己余额时对手可能提更多）。(2) **champion 非冻结 incumbent**——构造用当前 `main.agent`（production self-play），非权威 Bradley-Terry 头对头。(3) **Q51 prereg 为 ex-post**（`UNREGISTERED_POSTHOC`，含本轮结果），不能授权 promotion/holdout。(4) **seed 非全新鲜**——`100–131` 重跑 Q49 且部分与更早实验重叠，增加样本可作诊断不能宣称独立确认。修正动作（已在 harness 落地，未运行）：`tools/reverify_survivor.py` 同时存 `own`+`opp_reward`、算实际比赛 margin 与配对 game-margin delta、权威判定=**冻结 incumbent 头对头**（唯一非退化 Bradley-Terry 代理，pooled 含退化 scripted 仅作诊断）；加载冻结 artifact `dist/sub-FERT-PAIR-001-af14b0f.tar.gz`（独立解释器）删除含混 `champion` 命名；修复 `global INCUMBENT_ARTIFACT` 声明顺序与 `cl_mwc` 列表比较两处运行时 bug；全新种子 `300–363`/`400–415`；Q51 prereg `kind`/`preregistered_at` 改标 `UNREGISTERED_POSTHOC`。**权威复验路径（Q52）**：`src/agent/experiments/prereg/reverify_option_consumer_v1_fixed.json`（全新事前注册、fresh seeds、冻结 incumbent、原样不改参数、权威=incumbent 头对头）待用户在自有终端运行；若有效配对复验仍显著为正（`frozen_artifact_block.ci_low>0.5` 且 `mean_paired_game_delta>=0` 且 `0 crash` 且 disaster 不恶化），再走 validation/风险检查/完整 release gate。当前**不扩大**到其他候选或组合实验。
- **证据**：`src/agent/experiments/prereg/reverify_option_consumer_v1_q51.json`（固定协议：control 绑定 f6479fa、dirty BUILD_ID、门禁、seed 计划 100–163/200–215、对手矩阵含 scripted 退化注记、执行注记、outcome 策略）；`src/agent/experiments/prereg/CONTROL_BINDING_option_consumer_v1_q51.json`（commit `f6479fa`、BUILD_ID `0.1+f6479fa-dirty...`、strategy `b055c8b9`、env、note）；`src/agent/experiments/results/reverify/option_consumer_v1/result.json`（128 cluster）；`src/agent/experiments/results/reverify/_control/*.jsonl`（重建于修复后 scripted 对手，champion 128 行、4 scripted 各 32 行）；`tools/reverify_survivor.py`（修复：progress-based watchdog、workers 自适应 `min(cpu_count,8)`、`--opponents` 子集、按 (seed,seat) 齐全的续跑守卫）；`tools/scripted_opponents.py`（修复：pressure 前置 `(pressure+market)[:10]`，使 4 archetype 动作分化）；`src/agent/experiments/specs/reverify_option_consumer_v1.json`。


<!-- END ORIGINAL eh-059 -->

<a id="eh-060"></a>
<!-- BEGIN ORIGINAL eh-060 -->
## 24. option_consumer v1 权威复验（Q52）：冻结 incumbent 头对头 = INCONCLUSIVE，仍 PROMISING / NOT_UPLOADABLE（2026-08-16）

- **问题**：Q51 的 `STRICTLY_BETTER` 建立在错误二项事件（我方余额比较 `cand_own − ctrl_own`）上，且"champion"实为 live production self-play。依用户 prescribed 步骤，Q52 用修复后 harness（存 `own`+`opp_reward`、算实际比赛 margin `own−opp` 与配对 game-margin delta `(cand_own−cand_opp)−(ctrl_own−ctrl_opp)`）、加载**冻结 incumbent artifact** `dist/sub-FERT-PAIR-001-af14b0f.tar.gz`（独立解释器 `IsolatedFileAgent`，commit `5f6efd2` 修复路径 bug 后不再 fallback 到 production self-play）、全新不交叠种子（incumbent `300–363`、scripted `400–415`）、事前 prereg（`reverify_option_consumer_v1_fixed.json`，commit `c747d16`），原样复验 `option_consumer_v1`（不调参）。权威判定 = frozen-incumbent 头对头，pooled 含退化 scripted 块仅作诊断。
- **门禁**：control = 生产默认 `main.py`@HEAD（见 Q51 绑定）。harness 运行于用户自有终端，用 `--workers 2` 降低并发内存峰值（此前 `--workers 8` 曾因并发 incumbent 子进程内存峰值被 OOM 杀，exit 137；commit `f55a111` 已加固 worker 收尾 `opp.close()` 与回传 `conn.send` 抗 `BrokenPipe`，并暴露真实 `WORKER EXCEPTION` + incumbent 子进程 `exitcode`）。主指标 = `frozen_artifact_block` 配对 W/D/L + Wilson95 下界 + 配对 game-margin delta；`STRICTLY_BETTER` 需 `ci_low>0.5` 且 `crashes==0` 且 `mean_paired_game_delta>=0` 且 `disaster_rate_cand<=disaster_rate_ctrl`。
- **结果（权威 `frozen_artifact_block`，64 cluster，seeds 300–363 双座位）**：
  - `38W/0D/26L` paired `0.5938` Wilson95 [`0.4714`,`0.7054`]`mean_paired_game_delta −120.9`、cvar10 `70526.4/67887.5`、disaster `0/0`、min_cand `59003.0`、0 crash → **`ci_low 0.4714<0.5` 且 `mean_paired_game_delta −120.9<0`** → **INCONCLUSIVE（未过 STRICTLY_BETTER）**。
  - 逐对手 incumbent（权威块本身）：`mean_match_margin_cand 40211.5`、`mean_match_margin_ctrl 40332.4`（候选 margin 比 control 低 `−120.9`）；`mean_paired_score_delta +1799.9`（候选己方余额比 control 高 `+1800`）；`match_wins 126/128`、`match_losses 2/128`（候选在"己方余额 > 对手余额"的原始对局中赢 126/128）。**这正是 Q51 批评 #1 的现象，现已正确度量**：候选确实提高自身余额（`+1800`），但同时让对手提高更多，净比赛 margin 略低于 control（`−120.9`）。
- **诊断块（pooled `overall` 128 cluster，含退化 scripted，**非权威**）**：`94W/0D/34L` paired `0.7344` Wilson95 [`0.6518`,`0.8032`]`mean_paired_game_delta +4101.7`、0 crash → 标 `STRICTLY_BETTER`，但**此判定不可用于晋级**（由退化 scripted 块主导，见下）。
- **对手矩阵退化（仍成立，经 Q52 确认）**：4 个 scripted archetype（melon_front_run / fertilizer_wheat_dump / early_land2_capital / top_tier_cow_sheep_profile）在 reward 与 W/D/L 上**逐字节相同**（各 `14W/2L`、paired `0.875`、mean_paired_game_delta `+8324.2`、match_wins `32/32`），仅等价于 1 个退化块。其与 Q51 符号相反（`+8324` vs `−5902`）仅反映 scripted 对手在 pressure 前置修复后行为变化，不提供独立覆盖；因此权威判定必须且仅能取 frozen-incumbent 头对头。
- **决策**：`PROMISING / STALE_ANCHOR_SATURATED / NOT_UPLOADABLE`。候选仍有**真实且无害**的正信号（己方余额 `+1800`、126/128 原始对局胜、0 crash、0 disaster、min_cand `59003` 远高于灾难线），**不应判死**；但在正确方法学指标（配对比赛 margin delta vs 冻结 incumbent）上**未达显著**（`ci_low 0.4714<0.5`），且点估**略负**（`−120.9`，相对 ~40000 量级可视为统计平手）。因此**不构成 promote 证据**，`545677f` 与本次 Q52 均**不授权打包/上传/holdout**。依用户 prescribed 步骤 #6，"有效复验显著为正"条件**未满足**（frozen-artifact 头对头未越线，且该锚点是饱和区旧 artifact），故**不进入 validation / 风险检查 / 完整 release gate**；当前**不扩大**到其他候选或组合实验。冻结 incumbent 加载在本次已通过（`IsolatedFileAgent(dest/main.py)`，commit `5f6efd2`），运行日志不再出现 `[incumbent] falling back to in-process production self-play`。
- **状态修正（用户复核，2026-08-16 续）：撤回"权威 incumbent 头对头"措辞**。`dist/sub-FERT-PAIR-001-af14b0f.tar.gz` 经 `docs/SUBMIT_CHECKLIST.md:14` 与 `EXPERIMENT_HISTORY.md:145` 核对 = 旧 `55455634`/`af14b0f`（FERT-PAIR-001），已被挤出 latest-2（`EXPERIMENT_HISTORY.md:337`）；**当前真正 incumbent = `55475353`/`6ad08fe`（+restore `55514254`，见 `RESEARCH.md:13` 与 `EXPERIMENT_HISTORY.md:1512`）**。production control 对该旧 artifact = `127W/1L` → 评测处于**饱和区**；prereg 声称"production 应约五五开"为假（锚点 provenance 未核对当前 incumbent 即称"authority"，属同一类错误：批评 #2 说 champion 非冻结 incumbent，本次加载了冻结 artifact 但未验证其为当前 incumbent）。Q52 的配对 delta `−120.9` 仍是**正确度量**（own+opp 已存、指标正确），但只作诊断、非晋级依据。
- **真实诊断（用户复核）**：candidate 对旧 artifact `126W/2L`、production control 对其 `127W/1L`；production 均 margin `+20166`、candidate `+20106`；candidate 相对 control **己方余额 `+900/局`、对手收益 `+960/局`** → 净比赛 margin `−60/局`（双座位 cluster `−120.9`）。`38W/26L` 指 38 个 seed 的 margin 高于 control，非实际比赛胜率。`option_consumer_v1` 是**产量/余额改进，不是胜率改进**：新增产出经共享市场让对手获益更多。
- **下一步（四步 + 组件归因）**：(1) 从 `6ad08fe` 精确重建并审计当前 incumbent artifact（`55475353`/`55514254`），替换 stale 锚点；(2) 修正评测主指标：先比较 candidate/control 各自实际 W/D/L，而非只比胜局 margin；(3) 在不会饱和的多样闭环对手上验证增量（scripted 4 archetype 仍退化，不可用）；(4) 真实配对门禁通过才进 validation/风险/release gate/打包。中间最有价值的实验 = **Q53 描述性轨迹归因（DESCRIPTIVE_DIAGNOSTIC / POST-OUTCOME SEED STRATIFICATION）**：对 Q52 的 `38` 正向 / `26` 负向 seed（post-outcome 探索性切片，非独立验证集）做事件级 trace，描述 option 触发日、土地购买、各品新增产量、双方销售、市场库存、对手余额增量的共现，描述性定位 `own +900 / opponent +960` 位移来源；**不声称组件级因果、不评估当前 incumbent、不授权线上结论**（因果需另起组件消融 prereg）。目标方向 = 保留生产增量、切断共享市场向对手的转移。`option_consumer_v1` 非可直接提交候选，是已定位缺陷的半成品。
- **证据**：`src/agent/experiments/prereg/reverify_option_consumer_v1_fixed.json`（Q52 权威事前 prereg，commit `c747d16`）；`src/agent/experiments/results/reverify_q52/option_consumer_v1/result.json`（128 cluster，权威 `frozen_artifact_block.verdict=INCONCLUSIVE`）；`src/agent/experiments/results/reverify_q52/_control/*.jsonl`；`tools/reverify_survivor.py`（harness 修复链：`783f5f4` 指标/incumbent+文档、`5f6efd2` incumbent 路径、`f55a111` worker 收尾/回传抗 BrokenPipe+真因诊断）；`dist/sub-FERT-PAIR-001-af14b0f.tar.gz`（冻结 incumbent artifact）。

### 17.4 Q53 干净复验（对 incumbent 55475353）与 Q54 组件消融（2026-08-16）

**Q53 干净复验（rebuild）**
- **问题**：解决 Q52 "control 错位"导致的符号冲突。Q52 用错绑 control 得 `−120.9`；Q53 干净 baseline（对弱旧锚点 af14b0f）得 `+1514`。两者同为 `own−opp` 配对差但符号相反，疑为 Q52 control 不干净。从 `6ad08fe` 精确重建真实 champion 工件（`git archive 6ad08fe -- main.py src` → `dist/sub-TOP1-CAP2-55475353-6ad08fe.tar.gz`，sha `bf6d2608`，blob 与 `6ad08fe` 一致），对真实 champion 用干净 ctrl（option_consumer OFF）重测。
- **门禁**：cand=option_consumer ON vs ctrl=OFF，64 cluster（seed 300–363 × 2 座位），对手 = 真实 champion 55475353。prereg `option_consumer_v1_clean_reverify_q52rebuild.json`（APPROVED）。不 promote/不上传。
- **结果（all_seeds 配对差均值）**：own_final_cash `−884.17`、opp_final_cash `−2583.84`、own_final_margin **`+1699.67`**；own_sell_revenue `+3641.38`、opp_sell_revenue `−2299.36`；own_harvest_units `−95.30`、market_inventory_mean_total `−12.43`。
- **符号冲突解决**：Q52 `−120.9` 是 control 错位假象；干净 baseline 下 Q53（弱对手 `+1514`）与 Q53-rebuild（真实 champion `+1700`）**均正**，方向一致。`option_consumer` ON 在两种对手下都给我方净正 margin。
- **机制随对手强度反转（印证 Q53 六点 review #1 "泄漏与对手强度无关"不成立）**：对弱旧锚点 af14b0f，ON 使对手现金 **+637**（泄漏惠及弱对手）；对强真实 champion，ON 使对手现金 **−2584**（同一生产 push 反而压制强对手）。两种情形我方净 margin 均 ~+1500/+1700。

**Q54 组件消融**
- **问题**：Q53 描述性不能识别组件；依 Q53 decision_rule 另起组件消融 prereg，arm-vs-control 因果识别哪个子通道在漏。与 Q38/26 分层严格隔离（禁阈值重选回报）。
- **门禁**：5 arm = control / v1_full / no_new_crop_capacity（作物 caps 回退基线）/ no_new_land（max_paid_land=0）/ swap_sales_strategy（target_hands=0 + 全市场宏层 OFF）。对手 = 弱旧锚点 af14b0f（与 Q53 同源）。prereg `option_consumer_v1_component_ablation_q54.json`（APPROVED）。causal_claim=true 但 scope 限固定对手（不跨对手强度泛化）；不 promote/不上传。
- **结果（paired_delta_vs_control）**：v1_full own_cash `+1075.76` / opp_cash `+318.58` / own_margin `+757.18`；no_new_crop_capacity own_cash `−7.54` / opp_cash `+3.11` / own_margin `−10.65` ≈ 0（回退 baseline，确认作物通道是驱动源）；no_new_land 与 v1_full **逐字节相同（差 0）**；swap_sales_strategy 与 v1_full **逐字节相同（差 0）**。paired_delta_vs_v1_full：no_new_crop_capacity 移除全部 v1 效应（own −1083 / opp −315 / margin −768），no_new_land 与 swap_sales_strategy = 0。
- **归因（固定对手内因果）**：在 Q54 测试的实现、engine、seeds 与旧固定对手内，`option_consumer` v1 唯一有行为效应的已测子通道是**作物产能 push**（target_wheat/strawberry/melon caps）；移除它近似移除 v1 相对 control 的全部 margin 与对手现金差。**土地购买通道与执行/市场宏层在该上下文中惰性**，这不表示它们对其他对手或其他设计永远无效。预注册的 incumbent secondary 未运行，Q54 不含跨对手稳健性结论。
- **决策**：Q53-rebuild `PROMISING / CLEAN_BASELINE_POSITIVE / NOT_UPLOADABLE`（干净 baseline 下正，但仅描述性+固定对手内，不构成晋级）；Q54 `ATTRIBUTED_WITHIN_FIXED_CONTEXT / NOT_UPLOADABLE`。`option_consumer_v1` 仍非可直接提交候选。下一步可研究保留作物产能增量并管理其共享市场外部性，但“限产高价/错峰/库存管理”只是待预注册假设，不是 Q54 已证明的修复。
- **harness 清洁性修正（本次）**：`tools/option_consumer_attribution_q53.py` 的 `aggregate()` 原硬编码 `DEFAULT_INCUMBENT_ARTIFACT` 为对手，致 `--aggregate-only` 未传 `--incumbent_path` 时把真实 champion 误标为旧锚点 af14b0f；改为从 trace 头读真实对手并对照 `champion-lineage.json` 判定 `is_current_incumbent`。已重聚合，JSON 现正确标 `55475353`/`is_current_incumbent=true`。
- **证据**：`src/agent/experiments/results/attribution_q53_rebuild/descriptive_decomposition.json`（64 cluster，对手=55475353）；`src/agent/experiments/results/attribution_q54/ablation_decomposition.json`（5 arm × 64 cluster）；`tools/option_consumer_attribution_q53.py`（对手 metadata 修复）、`tools/option_consumer_attribution_q54.py`（多 arm harness）；`dist/sub-TOP1-CAP2-55475353-6ad08fe.tar.gz`（重建工件，sha `bf6d2608`，dist/ 已 gitignore）；`replay_catalog/champion-lineage.json`（已修正为 55475353）。大型 trace 产物（`*/traces/`）与 smoke 报告不纳入提交（可再生）。


<!-- END ORIGINAL eh-060 -->

<a id="rs-001"></a>
<!-- BEGIN ORIGINAL rs-001 -->
## 登记搜索卡二：用整局 rollout 搜"这盘磁带买多买少"（2026-09-19 14:55Z，`CARD-TAPE-VARIANT-ROLLOUT-SEARCH-20260919`）

**方法族轮第二张（运筹/搜索）**。十一、十二两张卡把"怎么走"结清了（路线不浪费、顺序也不浪费），本卡动唯一
还没被碰过的那一维——**磁带买什么、买多少**：plan 0 前 200 步里有 47 个 HIRE、41 个 BUY_SEED、25 个
BUY_PRODUCT、1 个 BUY_LAND，而 `CARD-CASH-CONVERSION-ATTRIBUTION` 早说过缺口是吞吐量级、不是排单。

**为什么这不是把老旋钮路再走一遍**：负知识账对旋钮的原话是"**旧预算下通常不可检出**"，并禁止把"未检出"当
"无效"。而这里功效几乎免费：同 seed + 同配置 + 启动时钉住 `PYTHONHASHSEED=0` 之后引擎是**确定性**的，
base 与变体的现金差全部归因那一处编辑；一局约 2.5 秒。所以注册时就写死两道前置门：

1. **确定性门（stage 0a）**：同一 seed、同一考官的 base 在两个独立 worker 进程里必须给出逐字相同的终局现金；
   不等就当场停卡——后面所有配对解释都建立在这一点上。
2. **功效门（stage 0b）**：先在 16 簇上量配对差的簇间 sd，算出"要在单侧 95% 下界分辨 1,000 现金需要多少簇"，
   **这个数字写进结果之后才允许去筛**；若所需簇数超出本卡预算，本卡结论就是 `INSUFFICIENT_POWER`（带数字）。

**搜索空间在注册时定死（跑之前把 ≤64 个变体连同 diff 落盘）**：E1 每日雇工（每天少雇一个/多雇一个/多雇两个/
第 6 天后不再雇）、E2 第 1–4 天单一作物的 BUY_SEED 减半或翻倍（一次一种）、E3 那块 BUY_LAND 提前 3 天/推后
3 天/不买、E4 第 1 天动物单撤掉或翻倍、E5 不再每天卖 FERTILIZER（留着用）。每个变体仍须是 13 条 × 719 步、
过入口自己的形状门禁；**base 磁带在所有比较里永远是候选之一**。

**选择乐观被本卡自己承认**：stage 1 在 16 簇筛（要求簇级单侧下界 >0、零非法零崩溃），最多取 3 个进
stage 2 = **32 个从未开过的簇 + 第二个异源考官**复验；**只认复验数字**，筛选数字与它并排报出来。扫 64 个再挑
最大必然高估，"过了筛选没复验上"本身就是这条通道的一条正式结论。再往后才是发布：同一性探针、包审计、
额度与 latest-two，全过才谈上传；**上传门禁不因本轮"有改进即成功"的措辞而放宽**。

**写死的四条风险**：① 对着固定考官搜，可能搜出**吃它市场行为**的编辑（第二考官就是防这个）；② 改采购会让
劳力与所买东西脱钩，代价表现为 void 工与丢钱而不是崩，所以每个变体都附 census 的干活/走路/空等份额；
③ 入口固定 13 条磁带，赢家是**替换**一个条目而不是新增，这点先说定；④ 继承的 224/257 行仍欠 Apache 归属与
变更说明，磁带一改差异更大，上传前必须先补。

预注册 `src/agent/experiments/prereg/tape_variant_rollout_search_20260919.json`（14:55Z，先于任何 rollout）；
父包与 promotion control 是 Git 入口（13:03Z 裁定）；本卡不动槽位、不 restore。

### 决定：18 个真实编辑全为负，筛选即终局（2026-09-19 15:20Z，`DECIDED_NO_VARIANT_SURVIVES_THE_SCREEN`）

**跑完了 400 局、16 簇、零崩溃**（每局约 5 秒，4 workers 约 9.5 分钟）。18 个不同的真实编辑**均值全部为负**，
没有一个进 stage 2（按停止条件第 4 条：筛选无人通过就停，不复验、不打包、不上传）：

| 编辑（对 plan 0） | 16 簇配对均值 | 单侧 95% 下界 | 为正的簇 |
|---|---|---|---|
| 第 1–4 天小麦种子买量翻倍（最好的一档） | **−259** | −505 | 0/16 |
| 西瓜种子减半 / 翻倍 | −12,830 / −13,207 | −23,490 / −20,819 | 7/16、4/16 |
| 每天多雇 1 人 | −14,042 | −19,822 | 1/16 |
| 第 1 天动物单翻倍 | −15,465 | −28,303 | 6/16 |
| 买地提前 / 推后 3 天 | −37,098 / −39,029 | −45,808 / −47,488 | 0/16 |
| 每天少雇 1 人 / 少雇 2 人 | −55,567 / −91,365 | −70,014 / −99,290 | 1/16、0/16 |
| 每天多雇 2 人 | −57,942 | −63,739 | 0/16 |
| 小麦种子减半 | −68,523 | −75,765 | 0/16 |
| 第 1 天不买动物 | −65,786 | −72,876 | 0/16 |
| 第 12/9/6/3 天后停止雇工 | −76,616 / −91,928 / −95,557 / −102,666 | — | 0–2/16 |
| 不再每天卖 FERTILIZER | −96,637 | −106,431 | 0/16 |

**这张卡与旧旋钮实验的区别只有功效，而且功效是被证明的、不是被假设的**：
6 个**零编辑恒等对照**在 16 簇上给出**逐个精确 0**；同一批差值在主进程单跑与 4-worker spawn 池里**逐字相同**
（stage 0a 过）；最紧的一档配对簇 sd 只有 597 ⇒ 16 簇可在单侧 95% 分辨**约 246 现金**。
负知识账原来对局部扰动的判词是"旧预算下通常不可检出"；现在这条通道是在比"看不见的最小效应"还细四倍的分辨率下
被判负的——**关闭它的不是没有希望，是配对后的确定性重放**。

**机制读法**：base 磁带在这组单因子编辑下是**尖锐局部最优**——扩容量、缩容量、改时点、改投入品，**两个方向都亏**。
这正是一份被调过的计划在单因子扰动下的样子；所以本轮下一张卡必须**一次动多个因子**（把一季当作整体生成与搜索），
而不是再改一笔采购。用的评估器就是本卡的 rollout 底座（5 秒一局、确定性配对）。

**恒等对照当场抓住的两个仪器缺陷**（都写在预注册更正块里，没有偷偷改）：
① 打包器顺手删了市场块里的空单占位 `[]`，导致"什么都没改"的变体现金差几块——身份对照立刻暴露，已改为原样复制；
② "每天少雇 2 人"的循环删掉一个就 break，与"少雇 1 人"产出同一盘磁带（数字完全相同才被发现），
已修正为按天删满 2 个、重跑为 −91,365。两处修正都发生在本卡任何数字被用于结论之前。


<!-- END ORIGINAL rs-001 -->

<a id="rs-002"></a>
<!-- BEGIN ORIGINAL rs-002 -->
## 登记搜索卡（方法族轮第一张）：同一批活，换个顺序做，走路能省多少（2026-09-19 14:40Z，`CARD-JOB-ORDER-RESEQUENCING-20260919`）

**操作员 14:20Z 裁决本轮试四类方法（运筹/搜索、博弈论、机器学习、强化学习），先跑能"生成新选项"的搜索卡，
成功判据是"比基带有改进"**。本卡是该轮第一张，属运筹/搜索族；预注册
`src/agent/experiments/prereg/job_order_resequencing_20260919.json` 先于任何量测与实现。

**只回答一个问题**：工人当天那批活原封不动（同样的地块、同样的动词、同样的雇工与采购），只允许换执行顺序，
能省多少走路；省下来的时间能不能变成钱。

**为什么是这一刀**：上一张卡的 census 量到 43.7% 的工人回合在走路，而其中 97% 确实在缩短距离
⇒ **路线已无浪费**。剩下没测过的只有**顺序**：录音是按它自己的顺序做的，那个顺序的目标函数我们并不知道。
十一卡测的是"顺序固定、地块重选"（结论：没有可回收的地块浪费），本卡正好测反面"地块固定、顺序重排"，
两卡合起来才把"顺序 vs 几何"这一问彻底问完。

**P0 先在离线把上限算死（几分钟，不建任何东西）**：对每条计划每个工人每天，取出当天活的地块序列，
按录音顺序走一遍得到距离，再对**同一批地块**求最优走法（当天活数 ≤12 时用 Held-Karp 精确解，更多时用
最近邻 + 2-opt），**故意不看时间窗、不看别的工人**——所以它是任何可行重排都超不过的上限。
资助线预注册定死：**日内干活走路合并省 ≥25%，且路由器最常选的两条计划各自 ≥20%**（一步就是一回合，
25% × 43.7% ≈ 全省下 11% 的回合）。不过线 ⇒ `DECIDED_NOT_FUNDED`，本卡的 OR 重排子通道按量测关闭。

**过线才建造**：P1 = 同 seed 同对手下必须完成当天活集 ≥95%、零非法、现金在控制 ±5%、且"每完成一件活的
回合数"真的下降（这条专门用来抓"靠少干活来省路"——正是前两张卡把它变贵的失败模式）；
P2 = 两条注册档各 12 簇对 Git 入口配对非劣（−1,000）；P3 = **配对现金单侧 95% 下界 >0**（至少一档）
且走路份额至少降 P0 预测的一半。P1/P2 过而 P3 不过 = 换个顺序复刻一遍，不算增量，不上传。

**唯一行为变化**：一个工人当天活的执行顺序。活集、地块、采购、雇工、市场单、路由、五个修补、终局清算
全部与父包逐字节一致——这是刻意避开第十张卡那个"做不完活却照付容量"的耦合。

**已知风险（写死，不许事后改口）**：① 最可能的失败原因是录音的顺序其实是**日程**而不是路线——浇水窗、
喂养日、生长时点、粮仓每日单件行为都依赖"什么时候做"，走路省了但窗口错过；② P0 无时间窗，偏松，
所以它过线不代表可行，只代表值得花那两天；③ 到达时刻变化会让原地块不再满足前置条件，
执行器必须把它记成**漏活**而不是省路，测试专门盯着这条；④ `tools/tape_compile.py` 晚一步的缺陷未修，
只用已验证按决策索引的 shipped `actions.json`；⑤ 继承的 224/257 行仍欠 Apache 归属与变更说明，
这条与本卡结果无关但卡上传。

**纪律自检（对应操作员第 2 条）**：本卡 P0 是距离节省（它自己就是效应量，单位是回合），不是"有没有非零空间"
的存在性检查；十一卡的 census 在本卡只当输入用，不再充当门禁。

**父包与槽位**：Git 入口是唯一父包与 promotion control（13:03Z 裁定）；本卡不动槽、不 restore、不上传，
除非全部门禁过。

### 决定：P0 不过线，不建造（2026-09-19 14:45Z，`DECIDED_NOT_FUNDED_AT_P0`）

**跑之前先修了一个仪器缺陷，这条比结论更该被记住**。第一版 `tools/tape_resequencing_ceiling.py` 报出合并
16.13%，看着像"接近但不够"。它不对：引擎在 `_end_of_day` 里把 `farm["farmer"]` 复位到出生点、`hands` 清空、
`hires_today` 归零、并且把 `private["inventories"]` 直接重置为 `[{}]`，**所以每天第一步的观测带着前一天的位置、
而那一步的雇工动作打在已经不存在的队伍上**。把这些帧的活当成地块取出来，等于凭空造出没走过的路：
plan 0 的"日内干活距离"算出 3,509，而该局总共只有 2,781 个走路回合——**距离大于回合数**这条内部矛盾就是它露馅的地方。
修法是要求一帧的动作槽数、动作前观测单位数、动作后观测单位数三者相等才计入；修完 2,508 ≤ 2,781，
且活数 3,151 与十一卡 census 的 3,252 对得上。**25% 的资助线是跑之前定的，两次跑都没动它**，
第一次那版数字原样留在 `p0_invalid_first_run_stale_positions.json`。

**更正后的上限**：十三条计划、3,966 个合格工人-日（每条活数 ≤12，全部用 Held-Karp 精确解，非启发），
同一批地块、同一起点的最短开路比录音顺序省的走路：

| 指标 | 数值 |
|---|---|
| 合并省 | **10.89%**（门 25%） |
| 各计划区间 | 10.19% – 11.96% |
| 最常选的两条（plan 0 / plan 5） | 11.96% / 10.69%（门 20%） |
| 折成工人回合 | 每局约 280 回合 / 约 6,400 ⇒ **≈4.4% 的劳力，且这是不看时间窗的天花板** |

按停止条件第 0 条：不写 jobs 编译器、不写重排器、不出候选、不开注册档。

**两张卡合起来把"走路"这件事结清了**：十一卡量到 97% 的走路在缩短距离 ⇒ 给定顺序路线已最优；
本卡量到给定路线顺序最多再省 11% ⇒ 给定路线顺序也接近最优。
**继承磁带在"怎么走"上没有余量**。假设在方向上成立（录音顺序确实不是最优），在量级上被否（差十分之一而不是四分之一）。

**顺带一条引擎事实（值得进 MODELING）**：每天结束队伍解散、全员回仓、**各人随身携带的库存被清空重置**
（`_drop_inventories_to_shed` 先把能放的入仓，然后 `inventories = [{}]`）。任何跨天的"半成品搬运"设计
都不可能成立；磁带在每天第一步还会发出约 11 个打在空队伍上的手位动作，它们是静默 no-op，不是可回收劳力
（雇来当回合不能同时行动）。

**本轮方法族轮的下一步**：搜索族里两条"同一批活走得更聪明"的通道（重排顺序、重选地块）都已被定价关闭；
两条都没碰的是**活集本身**——census 说钱在那 48.7% 的干活回合里。下一张卡应当生成**不同的活集**
（不同结构、不同采购、不同作物与动物构成），而不是在同一批活上把路走短。


<!-- END ORIGINAL rs-002 -->

<a id="rs-003"></a>
<!-- BEGIN ORIGINAL rs-003 -->
## 登记建造卡：保留录音的活序，只把"去哪块地"交给活状态（2026-09-19 14:10Z，`CARD-TAPE-SEQUENCE-EXECUTOR-20260919`）

**这张卡只回答一个问题**：如果一个工人拿到的仍是录音里那份"先干哪件、后干哪件"的顺序，而"这一步去哪块地、
什么时候走到"由活状态决定，这一季能不能复现？以及——录音里到底有多少走路是白走的？

**为什么要建而不是再量**：第九、十两张卡从两侧撞上同一面墙。查表卡在每回合可见状态上拟合出 33.85%、
增益 +3.72 ± 0.39 点，机制结论是"状态里没有任务队列与意图"（走路 42% 的回合只猜对 12.4%）；分派卡把计划
压成"每天每动词多少个 + 贪心最近目标"，只复现出两成工作量，终局现金 1,347 且两个不同 seed 完全相同。
两边合起来读：**计划住在顺序里**。所以这张卡不再从总量或快照里重建计划，而是直接沿用录音的顺序。
顺带解决第十张卡那个致命的耦合：它之所以破产，是因为总量版做不出那么多活，却照付录音为那份活买的种子、
饲料和每日 11 人雇工；本卡把"工作量由录音决定"改成"工作量由顺序保证"，于是**唯一行为变化仍然只有一处**
（工人每回合的动词与朝向从哪来），市场单、雇工、买地、五个修补、终局清算全部原样不动。

**P0 是一道一小时的造价探针，先于任何建造**：离线把 13 条磁带逐条用父包对 builtin PASS 重放一遍拿每步坐标，
对每一个"走路"回合判它是否让"该工人下一件活落地的那块格"的距离严格变小；不变小的记为 slack。
资助线预注册定死在 **slack ≥ 全部工人回合的 8.0%，且路由器最常选的那两条计划各自也 ≥ 8.0%**。
不过线就判 `DECIDED_NOT_FUNDED`：不写执行器、不出候选、把每计划的 slack 数当结论交回来。
这条同时是给"顺序派"的上限定价——增益只可能来自把白走的工换成干活的工，走路占 42% 的回合，
所以 8% 是个真会动摇结论的量级，不是拿来过关的小数。

**过线之后**：P1 就是第十张卡死掉的那道门（同 seed 同对手下，按动词类复现 ≥90% 工作量、零非法、
现金在控制 ±5%、p95 ≤0.25 秒），差别只在于这次顺序来自录音而不是从总量重建；P2 两条已注册档各 12 簇
对 Git 入口做配对非劣（−1,000 现金，簇级单侧 95% 下界）；P3 要求增益方向与 P0 一致（slack 走路至少减半，
且至少一档配对现金差单侧下界 >0）——**P1/P2 过而 P3 不过 = 换个写法复刻了一遍，不算自研增量，停止不上传**。
两个候选臂分别是"只要顺序"和"顺序 + 录音原始坐标、坐标失效才回退最近活格"，用来把"顺序够不够"和
"几何还加不加东西"拆开；选臂在注册档内做并且写进结果。

**已登记的三处风险**（写在这里，不许事后改口）：① 录音可能是手工调过的，走路本就直达，P0 直接关门；
② slack 走路只是现金上限的粗略代理，大数不等于支配级现金，P3 就是防这一条的；
③ `tools/tape_compile.py` 那个晚一步的索引缺陷未修，本卡只准用已验证按决策索引的 shipped `actions.json`
（HIRE 落在每天第一步、该步 hands 为空）。另记一条与结果无关的发布阻塞：继承的 224/257 行还欠
Apache 归属与变更说明，任何这条线上的上传都得先补。

**父包与槽位**：操作员 2026-09-19 13:03Z 裁定 Git 入口是唯一父包与唯一 promotion control，线上 V49 既不作
父包也不作控制；本卡不动槽位。分支 `exp/win/tape-sequence-executor`，预注册
`src/agent/experiments/prereg/tape_sequence_executor_20260919.json` 先于任何重放与实现。

### 决定：P0 不过线，不建造（2026-09-19 14:20Z，`DECIDED_NOT_FUNDED_AT_P0`）

**P0 一次跑完 52 秒**：13 条磁带各重放一局（父包对 builtin PASS，seed 34000，复用自
`CARD-TAPE-COMPILER-LAYER-20260919` 的簇号，故不算独立样本），另 8 局不强制计划看路由器实际选谁。
共分类 **86,808 个工人回合**，全部落在 `tools/tape_walking_census.py` 与
`src/agent/experiments/results/tape_sequence_executor_20260919/p0_walking_census.json`。

| 一个工人回合在干什么 | 占比 |
|---|---|
| 干活 | 48.7% |
| 走路，且这一步确实让它离下一件活更近 | 43.7% |
| 原地等待（后面还有活） | 5.8% |
| **走路但离下一件活更远** | **1.3%** |
| 干等（后面已无活） | 0.5% |
| 被挡住一步没动 / 目标不可达 | 0.0%（13 局里共 2 次） |

**预注册线是 8.0%，实测合并 1.26%，十三条计划每一条都在 1.12%–1.96% 之间**；把直线距离换成"能站的格子"
上的真实步数（绕过未开地块），12 条计划升到 3.6%–4.1%，plan 9 因绕地块升到 16.3%，合并仍在门下。
按停止条件第 0 条：不写编译器、不写执行器、不出候选、不开注册档，把每条计划的 slack 数当作结论交回。

**这张卡的问题因此有了半个答案**：后半问（走路有多少是白走的）被量死了——**几乎没有**。录音把 43.7% 的
工人回合花在走路上，其中 97% 在缩短距离。一个"保留顺序、只重选地块"的层，能回收的是八十分之一回合，
远小于前十张卡量到的现金噪声（终局现金 sd ≈ 均值的 30%）。前半个问（顺序是不是承重的那一部分）本卡
没有回答，因为它需要先建造，而停止条件不允许为一个 1.3% 的上限去建造。

**为什么这不是量测失败**：门槛在跑之前定在 8.0%，理由是 slack 走路是"重选地块"这类层唯一能换成工作的
量；8% 等于十二个回合里多做一个动作，而 1.3% 连一个回合里的一百分之一都不到。这个量是**录音本身的属性**，
多测几条计划、多几个 seed 都不会把它放大。

**过程上值得留的一条**：这是这条通道第一张**在建造之前**停住的卡。同样的结论在
`CARD-WORKER-TASK-QUEUE-20260919` 那里花掉一整个分派模块、三次修复和一轮冒烟；这里花了 52 秒和一个
离线工具。**先给"最便宜的证伪器"定价，再决定建不建**——这条已经写进本卡的 decision 与 memory。

**留下的常驻资产**：`tools/tape_walking_census.py` 能把任何 agent 的工人回合分成
干活/有用走路/白走/空等四类（这是最近三张卡都缺的那个量，也是给任何劳力类想法定价最便宜的办法），
以及"强制播放某一条磁带 + 在路由步读取实际计划"的重放骨架。
跑测中更正两处：路由样本起初从终局状态读计划，因而每次都是 plan 2（入口在第 648 步会改写计划），
已改为在路由步读取；初稿把"最后一件活之后空等"标成"第一件活之前"，与模仿卡栽过的反向扫描同源，已用夹具钉住。


<!-- END ORIGINAL rs-003 -->

<a id="rs-004"></a>
<!-- BEGIN ORIGINAL rs-004 -->
## 组合评审：六条生成通道由量测定价，下一张卡是方法族轮的搜索卡（2026-09-19 14:35Z 改写）

把"从我们自己生成更强行为"这条方向下所有试过的构造排成一列，每条都有了自己的价格：

| 构造 | 价格（终局现金或动作准确率） | 卡 |
|---|---|---|
| 补丁级旋钮（前 11 项） | 多数低于当前分辨率 | 负知识账 |
| 磁带内选项重排 | 后见之明上限 +3,701 ± 1,944（均值的 4%） | 磁带编译层 |
| 整本移植别人录的磁带 | −19,731，0/78 胜 | 磁带编译层 |
| 每回合状态→动作查表 | 精确 33.85%，比粗基线高 +3.72 ± 0.39 点，门未过 | 先验查表 |
| 把计划压成每天动词总量 + 贪心最近目标 | 复现两成工作量，终局 1,347 且两个 seed 相同 | 任务队列 |
| 保留任务顺序、只重选地块 | 可回收 1.26% 的工人回合 | 本卡 |

机制读法收敛成一句话：**这份录音已经是一份很紧的计划**——活占 48.7% 的回合，走路几乎都在缩短距离，
另外空等占 5.8%（本卡没有细分它的成因，只记数量）。所以劳力侧可回收的量就是那 1.3%。这与 `CARD-CASH-CONVERSION-ATTRIBUTION` "缺口是吞吐量级不是排单"、
`CARD-TOP-TIER-CASH-PROVENANCE` "榜首那档没比我们多做什么"是同一件事的三个侧面。

**还剩下的唯一方向，和它缺的证据**：不是重排这份磁带，而是**新增选项**——自己的种植结构、自己的采购与
雇工、自己生成的日程。它不违反任何已登记的负知识（负知识否掉的是"从别人序列里拿增量"与"每回合快照里没有
计划"，不否掉"自己造计划"）。

**本节的结论已被操作员裁决改写（2026-09-19 14:20Z，另一会话记录，本卡跑完时到达）**：操作员判定下一轮
**在基座磁带（Git 入口 + 13 盘 0909 库）上依次试四类方法——运筹/搜索、博弈论、机器学习、强化学习**，
并明确"只要比基带有改进就算成功"；顺序上**先跑能生成新选项的搜索卡**，学习类卡要用它产出的反事实标签。
因此本卡**不写 STOP_AND_REPORT**，改为登记该轮第一张卡：

- **下一张卡（运筹/搜索族，方向已定、预注册待写）**：在具名分叉事件上，把一小批**手工点名的结构变体**
  （不同的作物与动物构成、不同的买地与雇工日、不同的首周巡回）各自用引擎跑到终局，保留 production
  continuation 作为其中一路，按预注册的配对口径逐变体报"比基带有无改进"。任何一路真赢，就直接成为磁带库
  里的新选项（这才是 MODELING §8.5 说的"抬上限必须新增选项"）；全都不赢，本轮四类方法族的第一族才算被
  同一把尺子量过。**门禁不得放宽**："比基带有改进"是研究成功判据，上传仍需 AGENTS.md 的严格配对门、
  零非法、包审计与 latest-two 可恢复性。
- **登记前必须先定的三件事**（否则这张卡会退化成又一把手动旋钮）：分叉事件的定义、离散变体清单与来源、
  以及"改进"的统计口径（配对位移、簇数、先量本设计自己的分辨率）。

**观察与恢复条件仍然有效**（等待是一等机制，不是空转）：① 若下一轮四类方法族的搜索卡也判无改进，
则回到本节记录的停止结论；② 线上槽位是另一条独立的触发线——现查若出现被挤出、latest-two 变化或
非自我对弈的败局堆积，须先处理槽位再谈研究；③ 任何一张卡在建造前都应先用本卡的 `tools/tape_walking_census.py`
这类小时级量尺给自己的通道定价，但**该量尺不得替代效应量门禁**（操作员纪律第 2 条：停止条件必须是情境内的
效应量，不是"可以为零"的存在性检查）。

**观察位读数（现查 2026-09-19 14:25Z，CLI 只读）**：latest-two 仍是 {V49 `sub-v49-isolated.tar.gz`（上传
01:07Z）**2,571.2**，V46 `sub-v46-isolated.tar.gz` **2,278.8**}，`current_incumbent_artifact_id` 仍为
`null`。榜首 Majkel1337（`teamId 16718819`，提交 09-18 14:06Z）**3,281.5** ⇒ 差 **710** 分。CLI 首页只回 200 行，
我们不在其内（与 05:57Z 量到的 rank 522 一致），所以本轮**没有**新的名次读数，不得把它读成掉名次。V49 的读数轨迹 2,608.5(05:57Z) → 2,597.3(07:21Z) →
2,582.4(12:33Z) → 2,571.2(14:25Z)：**八半小时单调下滑 37 分**，V46 同窗从 2,354.9 到 2,278.8（−76）。
这与 V47 曾出现过的"入槽数小时后公开局堆积、掉出榜"是同形状的观察，但**机制未证**（更强池、局数积累、
榜整体抬升都会给出同样的曲线），因此本条只作为观察与恢复条件③的触发监控量，不作任何轮转或 restore 的理由。
下一次现查在 24 小时内做出，并把两个读数一并写回本节。


<!-- END ORIGINAL rs-004 -->

<a id="rs-005"></a>
<!-- BEGIN ORIGINAL rs-005 -->
## 登记建造卡：把磁带翻成任务清单，线上逐回合决定每个工人下一件事（2026-09-19 13:05Z，`CARD-WORKER-TASK-QUEUE-20260919`）

操作员在第九张卡收口后给了两条指令：**登记并开工队列/分配层**，以及**Git 入口是唯一父包**
（线上 V49 既不作父包也不作 control，槽位不动）。据此从 `origin/main e59e2ed` 新建
`exp/win/worker-task-queue-assignment`，预注册
`src/agent/experiments/prereg/worker_task_queue_20260919.json` **先于任何实现与测量**。

卡只回答一个问题：**从可见状态每回合重算"这个工人下一件事"，能不能既复现继承磁带里的计划、
又少浪费劳力、并且现金不输给它替换的那条入口？** 假设写得很具体：磁带的价值是计划（哪块地什么时候
浇水/收割/背走），磁带的弱点是它把计划表达成"按 step 索引的固定序列"，于是源世界与我们世界的每一处
分歧都变成一次空转或被挡的动作。

四条判据按顺序开：`P1` 复现正确性（同 seed/座位/对手下，工作动词一致率 ≥95%、零非法动作、终局现金
差 ≤2%）——这一条不过就是**造错了**而不是假设错，修不上去就停止，后面一律不测；`P2` 对 promotion
control 的配对非劣（两条各 12 seed 簇，单侧 95% 聚类下界 > −1,000 现金，零非法零崩溃；标准误大到
分辨不出 1,000 判 `INSUFFICIENT_POWER`，不算过）；`P3` 空转劳力 ≤ control 的一半（control 在本 pin
实测约 638.7 次/局空浇，来自施肥产量预算卡，本卡同一仪器两侧重测）——**P2 过而 P3 不过 ⇒ 等价不是
自研增量，停止不上传**；`P4` 才谈发布清单与线上头对头。唯一变化锁在工人决策点：市场下单、雇工、买地、
路线选择与五个安全外壳全部保持不动，所以任何现金差只能来自劳力分派。

预算与红线：纯 stdlib、每工人每回合对活任务一遍扫描、每回合 ≤400 次比较、p95 ≤0.25 秒；96 局配对约
25 分钟（4 并发，`ProcessPoolExecutor(spawn)`，`IsolatedFileAgent` 不能建在 `multiprocessing.Pool` 里）。
已知风险也写在预注册里：磁带的时间交织可能本身就是有用的（贪心丢任务会输钱，那正是 P2 要抓的）、
录像配对口径若搞反会编出一堆"目标已完成"的任务、首版市场不变所以即使赢也赢不了整个池子。

**建造状态（2026-09-19 13:29Z，卡未决定，不合并）**：`dispatch.py` 与 `candidate_entry.py` 已写成，
自测 11/11 过，每回合约 4 毫秒（预算 0.25 秒），跑满 720 回合零崩溃。但**首跑就撞上 P1**：同一份
录音自己干 3,400 次工作动作，这一层只干 700/842 次，终局现金 2,687 与 3,865 对控制 171,898 与
157,587。原因在动作谱里是看得见的，不用猜：**(a) 整条畜牧链没有生成**——候选流里 FEED/CARE/
COLLECT_FERTILIZER 全为 0，而控制各 367/417/367 次，因为 `live_needs` 只在"已有动物的棚栏"上挂这些
需求，而这一层从不 BUILD_PASTURE/BUILD_COOP、也不把市场已经买来的动物 PLACE 上去，于是让那些需求
存在的状态从未出现；**(b) DIG 没有预算**，1,369 次占掉全部工人回合的 20%（控制几乎不挖），规则本意是
"挖掉挡在目标前面的杂草"，但十一人的队伍在同一块长满杂草的图上走来走去时它一直触发；**(c) 1,703 次
PASS 是残差**——当天计数内的工作做完后队伍就闲着，而同样人数的控制仍在干活，说明录音的工作量是它的
编排换来的，贪心最短路塞不进同样的回合。建造过程中还修掉两个真缺陷：当日预算在"认领时检查、到达时
扣减"下会被最多十一个工人同时认领同一份计划（计数跑到 −17，而负数是 truthy，于是彻底不再设限），
现改为认领即预留、目标消失即退还、判定一律 `> 0`；以及"背带去喂牛的小麦被当成待入库的存货"，
站在没喂的牛上却先走去粮仓卸货。数字与判据全部记在
`src/agent/experiments/results/worker_task_queue_20260919/p1_probe.json`。
下一轮按具名清单修：补齐筑栏与放畜动作、把 DIG 纳入预算且只挖自己要站的格子、然后先重测工作份额，
再谈是否要改雇工（那会突破本卡"唯一变化"的约束，属于下一版）。

**决定（2026-09-19 13:55Z）：三次修复用尽，停在 P1。不合并、不上传、不跑 P2/P3。**
三次各修一个真缺陷并各留判别测试：① 预算预留与退还，以及"负数也是 truthy 于是彻底不限"；② 畜牧链
（筑栏必须发生在**空地**上，放畜必须允许"动物还在粮仓"因而先 PICKUP，驮着的牲畜与饲料不算待入库
存货）；③ 放畜任务与浇水同优先级，把工人从当天作物上带走，降到种植同级。工作动词 700 →（DIG 风暴
消失后）1,232 →（补上链反而更差）340 →（降优先级）661，对同一条录音的 3,435 始终差五倍；终局现金
1,347，而**两个不同 seed 完全相同**——这条读数最值钱：收入≈0，流出全是磁带自带的下单，与对手无关。

由此得到的不是"再调一次"，而是这条通道的设计边界：**为了守住"唯一变化"而原样继承录音的市场单，
本身不成立**。录音的市场买的是它自己那套编排用得上的种子、饲料与每日 11 人雇工；分派做得更少却照付
这些钱，于是先破产而不是先变差。下一版要么把市场缩到这层真用得上的劳力（那就不是"唯一变化"，需另
登记一张卡），要么把 control 也按同一比例缩小。而把录音压成"每天每种动词多少个"再贪心最近目标，只能
复现约两成工作量——**计划住在顺序里，不住在总量里**，这与第九张卡"每回合可见状态里没有意图"是同一
面墙的两端。可复用资产：一个有测试、确定性、每回合约 4 毫秒的活状态任务队列，以及"按动词类比对已
发出工作量"这台仪器（三个缺陷全是它抓出来的）。数字与判据在
`src/agent/experiments/results/worker_task_queue_20260919/decision.json`。
（本节由第十一张卡从 `exp/win/worker-task-queue-assignment` 的 `7e979b4` 原文移植：该分支按决定不合并进 main，停在门上的候选代码留在分支上，main 只收预注册与结果证据。）


<!-- END ORIGINAL rs-005 -->

<a id="rs-008"></a>
<!-- BEGIN ORIGINAL rs-008 -->
## 磁带编译层卡与一处结构性更正（2026-09-19 08:40Z，`CARD-TAPE-COMPILER-LAYER-20260919`）

操作员批准两件事之后登记本卡：**允许从公开 replay 挖现成轨迹**、**允许自研方法线上查表**。
卡只有一个问题：**入口那个编译查找，是自研层能加值的地方吗，还是它已经饱和？** 三个阶段 + 一次
发布工程，全部按预注册判据收口（分支 `exp/win/tape-compiler-layer`，`prereg 3c11a36` →
`experiment ad38fbb` → `record 43bfb4a`）。

**先记一处必须更正的结构性事实，它同时否定本文件上面一节的一条归因**：

- 根 `main.py`（257 行）**只有 22 行是我们写的**（`_online_pass_fallback` 加 3 行 try 包装），
  其余 **224 行与 `yhay81/shop-router-0909` 逐字节相同**（Apache-2.0，作者 Yusuke Hayashi）；
  `actions.json` 是 2026-09-10 从外部采纳的 blob（`ccd1dbf`→`add829c`，sha256 `978925b8f2e1…`），
  **仓库里没有生成它的工具**，其目标函数与来源对局至今未还原。
- 它**不加载 `src/agent/`**（只 import 标准库），打包 sidecar 只有 `actions.json`/`LICENSE.txt`
  ⇒ 归档里没有 `src/agent`。所以"上面一节说 production 每局施肥 60.9 次是因为
  `src/agent/constants.py:158` 限定了作物集"**这句归因是错的**：60.9 是磁带里录好的动作，
  `constants.py` 根本不参与线上行为。数字有效，机制解释无效。
- 而且**线上最高分不是这个入口**：V49（`56344682`）是另一个 4,137 行单文件、内嵌编码载荷、
  不带磁带，只存在于 gitignored `dist/`，`license_review=UNVERIFIED`、`source_tag=null`。
  两条血统的自研率分别约 8.6% 与 0.5%。

**阶段名对照（原先用了 S0/S1/S2/S3/Stage R 这类代号，现按内容改名，代号只留在提交号与文件名里）**：
换带可行性 = 原 S0；挑带子 = 原 S1；换料 = 原 S2；卖量 = 原 S3；发布前检查 = 原 Stage R。

**测量结论（数字都来自 `src/agent/experiments/results/tape_compiler_layer_20260919/`）**：

- **换带可行性**：磁带隐含一条雇工轨迹，而**换磁带在这上面很贵**——与所走磁带不同的其它磁带，
  只有约 **51.5%** 的步骤其假定雇工与实测雇工相符。本节初稿曾报"所有磁带雇工一致、切换免费"，
  那是我自己统计口径的错（取 per-tape 最大值，被一条与所走磁带雇工剖面完全相同的孪生磁带翻盘），
  已连同更正一起存进 `s0_validity.json`。噪声带同时量出：终局现金均值 90,176、sd 26,622。
- **挑带子：停在仪器阶段，不交付选择器。** 在这 13 条磁带里用后见之明挑最好一条，
  相对默认路线只多 **3,701 现金（se 1,944，8 seed）**，而默认路线在 8 个种子里有 5 个本身就是最优。
  也就是说：磁带确实是策略本身（走错一条损失约五分之一的季度现金，17,469 对门槛 3,012），
  但**在这一套磁带内部已无选择空间**。按预注册停止条件（不足 1,500 就不花验证带），两条带未动用。
- **换料：整局移植不可用，但这是对已知边界的复核，不是新结论。** 从 140 局公开对局挖出 **248 条不同磁带**，取现金最高
  13 条盲播：最好一条比继承磁带的最好一条**差 19,731 现金**，对同一考官 **0/78 胜**，
  而继承磁带是 10/104 胜。这是 MODELING 里"磁带拼接破坏下游假设"那条边界第一次被**量出来**而不是断言。
**样本池取错已更正**：这一档最初只读到 140 个文件，且因文件名排序全部来自同一个池子，并非当前最top那 48 局；用整个公开语料（603 局，来源对局终局 151,209 至 179,406 现金，我们入口平均 90,176）重测的 78 局已主动停止——**因为移植整局动作序列本来就不是"用复盘"，测出来也只是复核 `MODELING` 里早就写下的拼接边界**。这条不作为成果计入。真正没做过的是复盘的第二步：从录像里提取规律当先验，训练一个策略，再把训好的东西编译成线上查表（或线上跑一个很小的策略）；编译器仍留作工具。
- **卖量：机制在，但方向不可用。** 把我们肥料卖单减半，我们自己的报价抬升 **+8.04%**
  ⇒ 价格对我们流量非外生（同一窗口内控制组肥料价在 8 个种子上完全相同，本身就是这个机制的证据）。
  但四个档位全部亏钱：削 1/10 卖量 −6,135、削 1/5 −7,181、削 1/4 −7,617、削 1/2 −19,317，
  且每次都是同一个种子获益。**结论：不加冲击感知 overlay**；剩下的方向是"场内卖得更值"，
  而那与先前两次卖前移失败一起把这条通道两面都夹住了。
- **发布前检查：`tools/tape_panel.py`，本卡唯一新增的常驻层。** 入口在磁带数不符时 raise，
  而 `agent()` 把任何异常吞成 PASS fallback ⇒ **一个违反自身形状契约的包会平稳跑完 719 回合、什么都不做**，
  现有的崩溃与非法动作检查看不见它。对照实验证实：12 磁带包被判 FAIL（并录到 100% PASS、终局 3,000），
  13 磁带正常包判 PASS，两者行为指纹不同。动作词表从引擎 dispatcher 解析而非说明文本
  （文本漏了 `DROP`，否则正常包被误判）。

**因此下一张卡的方向被测量限定死了**：`CARD-OFFLINE-TAPE-FACTORY` 早已把生成器
`connected_schedule_factory` 与 Stage 1（在具名分叉事件上做引擎 rollout 束搜索、保留 production
continuation、接不上就淘汰）写进合同，并明令本卡不得执行；**那个 Stage 1 至今一次没跑**。本卡的
挑带子/换料两步恰好说明下一步不该再在既有录像上打转：选择空间不在既有磁带里，而移植整局
只是复核旧边界。未检验的是**从公开对局提取状态到动作的先验、训练一个策略、再把训好的策略
编译成线上查表**。这是下一张 `PRODUCTION_CANDIDATE` 的候选，需新分支新预注册。

**门禁语义的既有记录（不是本卡结论，是本卡引用）**：`docs/SUBMISSIONS.md` 有 18 行同时记着本地
门禁结果与线上观测，其中 `ART-MELON12-PREREG`（holdout 16/16、另两对照 14/16 `STRICTLY_BETTER`）
→ 公开 37 局 19W/18L；`ART-P3-LOOKUP`（96 局 `STRICTLY_BETTER`）→ 940.9 后回落 902.9；
`ART-DISTILLED-V1`（17W/7L、Wilson 下界 0.508）→ 未稳定超过 incumbent。故本仓本地配对门禁按
**反回退过滤器 + 情境效应量**使用，不得当作候选排序器。

<!-- END ORIGINAL rs-008 -->

<a id="rs-009"></a>
<!-- BEGIN ORIGINAL rs-009 -->
## 组合评审的修订（2026-09-19，登记 `CARD-CONDITIONAL-FERTILISER-TRIGGER-20260919`）

上一节把组合状态写成 `STOP_AND_REPORT`，同时点名了唯一未测的变体。本节日**修订该结论**：
既然 `src/agent/constants.py` 已把重开条件写死成"知道粮仓与劳力来源的触发器"，那它就不是"没有合格方向"，
而是一个**可先量后建**的问题，应按纪律登记成卡，而不是停在这里。

登记的是 `CARD-CONDITIONAL-FERTILISER-TRIGGER-20260919`（class PRODUCTION_CANDIDATE，
branch `exp/win/conditional-fertiliser-trigger`，`prereg` 先于任何测量），只回答一个问题：
**同时满足三项零成本的麦田覆盖有多少格？** 判据写成可证伪计数：
按 constants 已推得的每格 +2 单位 × 已实现价 46.2 = 92.4 现金，
要补上 72 局配对实测的 3,766 现金差额需要 **≥41 格/局**；两条互不相交的 seed 带都要过，
任一条不过就判 `DECIDED_BELOW_BREAK_EVEN_FREE_COVER`、不写候选。
三项零成本分别是：不顶掉有效浇水（只取本来就要浪费的那次动作）、不牺牲肥料卖出
（我们自己就是移动该报价的唯一卖方，边际单位远低于 71.7 均价）、不制造粮仓争用（当日总仓未满 100）。

这仍然是**天花板计数而不是胜局**：格数不等于走得完的腿数，Stage A 会按"每工人每格"分别报三条各自淘汰掉多少，
真正的价值判断留在 Stage C 对现役在槽控制的预注册配对门。若 Stage A 就不过，上传线回到观察，
且这条被点名的路就此关闭。

**本卡决定（2026-09-19 07:29Z 测量，12:35Z 连同修正一起整合进 main）**：判
`DECIDED_BELOW_BREAK_EVEN_FREE_COVER`，**无候选代码、无 Stage B、无上传**。可证伪预测是"每局 ≥41 格
免费覆肥小麦"，两条互不相交的 16 簇实测 **8.25 / 7.81**，32 簇里最差 2 格、最好 9 格。硬上界来自可重花
劳力池本身：引擎会把连续两个日刻未浇水的植株变成 WEED，所以每局那 638 次"窗口外 void 浇水"是保命工
而不是余量，真正可重花的只有约 9.6 次/局。

必须记下自己在这里犯的一次仪器错，以及它是如何被发现的：第一版 `tools/conditional_fertiliser_cover.py`
从 `steps[i-1]` 取动作，而环境在 step `i` 记录的是"针对 `i-1` 视野发出的动作"＋"该动作落地之后的观测"，
于是**每一次成功的浇水**都被读成"在已浇水的格子上重复浇水"，我才报出过 162 这个假阳性。修正后同一把
尺给出 8.25/7.81，且与两把独立仪器对上同一局（浇水 1111 对均值 1107.25、加一 467 对 467.562）。同一条
配对口径后来在 `CARD-PRIOR-COMPILED-POLICY-20260919` 的提取器上又错了一次，那边的后果更严重（把动作的
结果当成动作的特征），修法与门禁见本文顶部一节。旧的决定文件与被否的 Stage A 计数没有删改，改名保留为
`decision_superseded_stage_a_cleared.json` 与 `stage_a_corrected.json` / `stage_a_pairing_fixed.json`。


<!-- END ORIGINAL rs-009 -->

<a id="rs-010"></a>
<!-- BEGIN ORIGINAL rs-010 -->
## 正式组合评审与下一张卡（2026-09-19，施肥产量预算：把我们已经在浪费的工时换成小麦）

连续四张非生产卡收口后做的正式评审。结论：**登记 `CARD-FERTILISER-YIELD-BUDGET-20260919`
（class PRODUCTION_CANDIDATE，分支 `exp/win/fertiliser-yield-budget`）为唯一 PLAN_READY 卡**，
预注册先于任何测量与实现。评审过程与判据写在预注册文件的
`portfolio_synthesis_that_selected_this` 里，本节只记结论。

**评审必须先解决的一处自相矛盾**：`CARD-TOP-TIER-CASH-PROVENANCE` 说"施肥大家同档"，
`CARD-WHEAT-OUTPUT-SOURCE` 说"他们用肥料我们从来不用"。两句都对，但量的不是同一个范围：
前者的画像对象是当前占住榜位的开源 V49 整包（每局施肥 106.6 次），后者按作物过滤，只对小麦成立。
本卡 Stage A 把自己那条前提**证伪了**：我们自研的 production 每局施肥 60.9 次、另买 39.6 单位，
只是 `src/agent/constants.py:158` 把 `FERTILIZE_CROPS` 限定成 `{STRAWBERRY}`，从不给小麦上覆盖。
**（2026-09-19 08:40Z 再更正：数字 60.9 成立，这句归因不成立。那 60.9 次来自 `actions.json` 里
录好的动作，`constants.py` 不在打包归档里、根本不参与线上行为。见本节第一篇的结构性更正。）**
评审最初写的"我们自研底盘从来不施肥"是错的（我当时只查了 257 行入口 `main.py`，没查它加载的管线），
这条更正记在 `decision.json` 的 `correction_to_this_cards_own_premise`，预注册原文不改。

**为什么这张卡停在 Stage A**：登记要测的机制，仓库里已经实现、接线、配对消融并否决过了。
`src/agent/constants.py:67-158` 记着整条链：引擎对一次作物是"浇水动作本身按天付 1 或 2 单位"
（`kaggriculture.py:442`），小麦每株可 +2 单位、按已实现价 46.2 算合 +92，小麦占 125 格里的 93 格；
`tools/fertilizer_ablation.py` 的 CONTROL={STRAWBERRY} 对 CANDIDATE={STRAWBERRY,WHEAT} 五seed
给 -938 / +5242 / +7428 / -10601 / -12520，2/5 改善、均值 -2278 ⇒ REJECT，
原因是三项系统成本：那 72 次施肥从浇水劳力里扣、肥料本身占营收 13.8%、粮仓 100 格上限且日末溢出丢弃。

**Stage A 量到的两件事，其一没用、其二有用**：
① 预写的"浪费浇水"门禁数值上过了（每局 638.7 次浇水不产出，门槛 100.2），
但对手同样浪费 645.8 次 —— 一天一格的规则加上顺路就浇的巡回，使两边都过这条线，
**一个比较双方都过不了的门禁不是关于我们的证据**（这正是功效那条备忘讲的"不能失败的指标不算门禁"）。
② 真正干净的不对称只有一个：对手每局有 79.9 次浇水拿到 2 单位，我们 0 次，
因为覆盖都花在草莓上。这恰好就是上面那个已被否决的实验。

**唯一还开着的口子（记录，不追）**：constants 注释本身写明，小麦被否的是"按每株算术就改作物集合"，
要重试需要一个"知道粮仓是否吃紧、知道劳力从哪来"的触发器，并说那是一笔带自己门禁的改动。
本卡不实现它：那已经不是作物开关，而是调度器改动，值得独立预注册，且要直面 -12520 的最坏配对结果。

**同时纠正一处时间口径（重要）**：`docs/COMPETITION_OVERVIEW.md` §3.3 写明最终截止后不再允许新提交，
但**已有提交会继续跑约两周**，之后官方统一做一次 Bradley–Terry 终评，且 Kaggle Staff 明确说这是
为了压低短期 hot streak 的影响；同时只有最近两次提交进入终评 ⇒ 真正卡死的是 09-30 截止日本身，
不是"要留出 5 天读公开分"。此前卡片里写的"候选必须在约 09-21 前过门"只适用于想用公开分做判据的
场合，不适用于本目标。代价要说清楚：越晚上传，能攒的公开对局越少，晚传是拿读数换时间，不是免费选项。

**组合结论（第五张连续收口的卡）**：`STOP_AND_REPORT`（上传线）。截至 05:57Z 我们与榜首差约 660 分且
与那批队零对局；自研增量最近一次在槽控制上是 16 局 0 胜；此后每条被探的机制轴要么与顶级同档、
要么已在仓库里被测过并否掉。不能达标就宣布达标是禁止的，因此研究线转为观察，
重开需要上面那个调度器触发器，或我们的提交真的被排给上部池并对上产生可测对局。
在槽状态未变：latest-two = {56344682 V49 2608.5, 56289850 V46 2360.0}，
`current_incumbent_artifact_id` 仍 `null` ⇒ restore 冻结、槽位不轮转、读数不判优。
目标（官方最终榜第一）未达成。


<!-- END ORIGINAL rs-010 -->

<a id="rs-014"></a>
<!-- BEGIN ORIGINAL rs-014 -->
## 当前研究卡状态（2026-09-19，wheat output source：整段产量差是「每株产量」，而他们用肥料我们从来不用）

`CARD-WHEAT-OUTPUT-SOURCE-20260919`（PRODUCTION_CANDIDATE）判为
`DECIDED_STOP_AT_STAGE_A_WHOLE_GAP_IS_YIELD_PER_PLANTING_AND_THEY_RUN_MORE_CREW`，没有写候选代码，没有上传。
预注册 `8128d2b` 先于仪器与任何一局。

上一张卡（wheat book profitability）否掉了「照抄订单量」：参照底盘把小麦倒手多 2.5 倍，换到的钱却和我们一样。
它把差额指到「自产小麦」，本卡就问这 128 单位究竟怎么来。48 局、16 个新簇（7060-7075）、参照坐 0 号位与我方
production 坐 1 号位同局对打，96 个座位-局现金恒等式残差全为 0，104.3 秒。仪器不改引擎、不插引擎函数，
只读 `env.steps` 里前后两帧的地块字典（PLANT/HARVEST/WATER/FERTILIZE 归因到工人脚下那块地）。

| 每局（我方 → 参照） | 种植 | 收获 | 割下单位 | 每株单位 | 浇水 | 施肥料 | 卖出单位 | 没卖出的流量 |
|---|---|---|---|---|---|---|---|---|
| production | 160.4 | 160.4 | 511.4 | 3.19 | 500.0 | **0.0** | 303.3 | 361.1 |
| pipe7 / v46 / v49 | 160.3 | 160.3 | 593.1 | 3.70 | 494.4 | **41.2** | 315–373 | 317–346 |

拆解按预注册两项闭合（代数恒等，残差 0.000）：种植项 −0.2 单位，产量项 81.9 单位，占 81.6 单位差的 100%。
也就是说**我们种的、收的、浇的和他们一样多**，差的全在每株多约 0.5 单位；而引擎规则正好给出机制解释：
成熟期内一次浇水给 +1 单位，若该株当日被肥料覆盖则 +2 ——参照每局施肥 41.2 次，我方 16 个簇全为 0。

预注册的可行性界卡住了本卡：参照最大达到 15 个劳力、4 块地，我方 13 个劳力、3 块地（差 +2 劳力 > 容许 1）。
按卡面规则「若他们的产出靠更多资源，则本卡停止」，停在 Stage A。肥料动作要花劳力，而我们正是劳力少的一方，
这不是借口而是先写下的停止条件生效。

顺带记录但**不在本卡追用**的一条：每局「割下+买进−卖出」我方 361 单位，参照 317–346，16 簇全部如此，
方向稳定。它混了参照的转卖（上一卡已证现金中性）与日末粮仓溢出丢弃（本仪器分不开），所以只能当下一个问题的入口。

下一问（需新卡、新 seed、新唯一改动）：施肥所需的劳力能否从我们磁带**已经花在别处**的工时里省出来——
量清楚一次 FERTILIZE 会顶掉哪个工人原本的一次 WATER 或 PASS，以及 +1 单位/株在顶掉之后还剩多少。

证据：`src/agent/experiments/results/wheat_output_source_20260919/stage_a.json`、
`tools/wheat_output_source.py`（28 条合成不变量全过）、本卡预注册文件。


<!-- END ORIGINAL rs-014 -->

<a id="rs-023"></a>
<!-- BEGIN ORIGINAL rs-023 -->
## 当前研究卡状态（2026-09-19，tape order repair stopped at Stage D）

`CARD-TAPE-ORDER-REPAIR-20260919`（PRODUCTION_CANDIDATE）在预注册的 Stage D 设计时普查后判为
`DECIDED_STOP_AT_STAGE_D_PREMISE_FALSIFIED`。没有写候选，没有读任何门禁 seed，没有上传；
预注册 `113a336` 先于普查工具，决定作为下一个里程碑提交。

普查在 4 个 seed、双座位、两个活考官上跑三个底盘，共 48 局、0 失败、108.7 秒
（`tools/tape_order_noop_census.py`，结果
`src/agent/experiments/results/tape_order_repair_20260919/stage_D_census.json`）。卡片假设
「有一类被引擎静默丢弃的单位订单，在我方底盘里的频率至少是开源参照的 5 倍且可薄修复」。实测相反：

| 底盘 | 平均终局现金 | 每局静默无效订单 | 占其订单比 |
|---|---|---|---|
| production（我方在槽磁带） | 108,332 | 29.0 | 0.66% |
| v46 isolated capture | 125,768 | 34.6 | 0.75% |
| pipe7 repaired（硬门禁父包） | 109,076 | 40.5 | 0.87% |

我方底盘是三者里**最好**的，冻结选择规则返回空集 ⇒ 按停止条件收卡。第二个通道（旧仪表故意跳过的
仓库侧）同向：48 局内日内 `DROP` 从未撞上满仓（0 次）；日末自动入仓的截断损失，我方每局 7.25 件，
V46 为 72.75 件、Pipe7 为 83.62 件。

**必须同时修正一条已登记结论的读法**：`CARD-0909-LOSS-MECHANISMS` 记录过「execution_noop 标志
在我方 82/82 败局出现、顶级获胜席位只有 9/69」。本普查显示同族三个磁带底盘每局都有 29–41 次无效订单，
即 `unit_noops_ge_10` 这个阈值对它们全部成立，所以**不得**再把该标志读成「我方比头部更浪费劳力」。
旧卡决定按原样保留；被改的只是这一个标志的解释边界。

**仪表纪律**：破坏量的第一版算法用「随身背包减少量 − 仓库增加量」推断，得到每局 410–481 件、
按当步报价折算 4.0–5.9 万现金，等于所有底盘都把三分之一的终局现金白白烧掉——算术自查不通。
原因是 `FEED` 本来就会从背包合法扣除小麦，日末转换同样扣。改为只依赖步前状态的精确截断式后，
日内钳位为 0。已知近似：日末损失按品目分摊用了整除，品目明细低于件数总量，件数与步数是精确的。
9 条伪造状态不变量全过（含精确钳位算术、未雇单位的订单、日界排除、逐单位因由码）。

**据此选定的下一个问题**：同一面板、同样 4 seed 双座位下，V46 比我们多赚 16.1%，却在上面两项执行卫生
指标上都更差、日末损失是我们的十倍 ⇒ 差距不在微观卫生，而在**两边把产能承诺到了什么上**。
下一张卡先做承诺普查：从公开状态逐日比对双方解锁地块、雇工数、作物格数与畜群，命名出可观测的差异，
再决定改哪一个承诺；不得跳过普查直接实现候选。


<!-- END ORIGINAL rs-023 -->

<a id="rs-030"></a>
<!-- BEGIN ORIGINAL rs-030 -->
## 自研搜索重启：累积式群体搜索（2026-09-17 夜，脚手架 + gen1）

**正确性修复（跨所有 H2H 评测，已固化进 `tools/pop_search.py`）**：实测 V46 是
**非确定**的——逻辑用 set/dict 迭代序、字符串 hash 每进程随机，同 seed 自对弈跨进程
结果翻转（seed 6299 三种结果）。修复＝评估前 `os.environ['PYTHONHASHSEED']='0'`
（子进程启动前）+ `IsolatedFileAgent(reload_on_reset=True)`（V46 无 `reset_sessions`，
复用解释器会跨局泄漏 `_RACE_STATE` 等）。历史 H2H 都没钉 hash ⇒ 支配级结论稳健、
**边际结论（~0.2% 效应）存疑**。

**方向（对治"变量空间错 / 信号稀疏 / 不累积"三条病灶）**：以 V46 为源锁定底盘，
变异器在 day6-9 扩张窗口改宏决策，对冻结考官取逐局 reward delta，保留最优载体迭代。
正确性已验证：no-op≡base（delta 0.0）、负控 drop_market −168501、多进程 4 workers 跑通。

**gen1 首代（对 V45，4 seeds，未确认）**：`hire_d6_n1`（day6 多雇 1 人）= **+349.25
（4W/0D/0L）**、`hire_d7_n1`=+223.5；`hire_d6_n2`=−417.5、`hire_d8_n1`=−1757.75。
land 维度全崩（买地"现金一够就买"，无免费空间；`land_shift` 变异语义待改成"按原
step 平移"）。⇒ 当时记为候选方向，但**已被 32-seed 确认否决**（见下）。

**gen1 确认（对 V45，32 seeds，含 noop 基线 + 配对位移）——+349 是假信号**：
`noop`（base V46）vs V45 = +670.47；`hire_d6_n1` vs V45 = +646.59；**配对位移
hire_d6_n1 − base = −23.875（0W/0D/32L，32/32 seed 全负）**。`hire_d6_n2`=−747、
`hire_d7_n1`=−29.125。⇒ **V46 的 day6 雇工日程已是最优，单参数雇工/买地扰动 0/N
（符合历史 0/N 模式）**。教训：任何"vs 异构考官"的绝对 delta 都不能当增益，必须与
base 同 seed 配对取位移。harness 本身正确（配对位移揪出了假信号）。

**Next**：单参数 hire/land 方向关闭。要累积搜索出增益必须往**联合扰动 / 新动作类别 /
新维度（作物配比、动物配比）**走；或回到吸收 OSS。本方向尚未正式预注册，无合格
`PLAN_READY`。


<!-- END ORIGINAL rs-030 -->

<a id="rs-031"></a>
<!-- BEGIN ORIGINAL rs-031 -->
## 当前研究卡状态（2026-09-17，Expansion option extraction DIAGNOSTIC）

`CARD-EXPANSION-OPTION-EXTRACTION` 已决定为 `DIAGNOSTIC_REJECT`，class=`DIAGNOSTIC`，`submission_capable=false`。
预注册时 `status=PLAN_READY`，distance_to_upload：至少两张卡，本卡只设计 option 空间，下一张卡若接受则
需先过 Stage P 非劣才考虑上传。

承接 `CARD-EXPANSION-RECONNECT-CONTRACT`（class=`FOUNDATION`，
`DECIDED_ACCEPT_FOUNDATION_CONTRACT_ONLY`，fail-closed 接口 `start_step=144` day6、
`candidate_end_step=216` day9、`reconnect_check_step=216`，父包 continuation 默认
`216..719`）。当前合成已确认：V46 recent-5 / top-live refresh 在 day 6 都到达
`LAND_2`/`HERD_10`，缺口只在 day6→day9 的 `CREW_8`/`LAND_3`/`CROPS_40` 转换。
`base_main_commit=4c73e097`，在独立 worktree `D:/project/Kaggriculture.opt-ext` 的
`exp/win/expansion-option-extraction` 分支执行，不抢占共享 main 目录。

本卡唯一问题：是否存在至少一个 day6 start_state（从已审计 V46 recent-5 5 条，id
[109930087, 109935614, 109935956, 109938194, 109938804] 提取）映射到一个
top-live-compatible 144..216 前缀（从已审计 top-live refresh 5 条提取，共 5×5=25 组合），
使得该 prefix 替换后在 day9 216 步同时通过：
(a) reconnect_gate_per_candidate（missing_fields=0，required_fields_present，
parent_continuation_compatible：无负 shed/seed、无未知位置工人、作物 planted_day 不超过 step、
畜群喂食断档不超过 1 day、市场订单前缀不破坏 V46 原生 step216 连续性）；
(b) delta_proxy_gate_per_candidate：在 ENGINE-1.32.7 冻结 BASE 价格表（WHEAT 25、CARROT 35、
TOMATO 60、STRAWBERRY 120、MELON 250、EGG 50、MILK 160、WOOL 200、FERTILIZER 100）
下的 lower-bound proxy（projected_delta - v46_control_delta >= +1000 coins）。
proxy = money + shed*BASE + carried*BASE + seeds*BASE；刻意不含市价、作物肥效、畜群喂养红利、
后续镇店解锁等动态，不构成胜率或公开榜收益。

卡级决策规则：input_audit_gate AND extraction_gate AND candidate_count_both_gates_pass>=1
才接受为 `DIAGNOSTIC ACCEPT`，否则 `DIAGNOSTIC REJECT`。
接受=下一步可以预注册 PRODUCTION_CANDIDATE（冻结该具体 prefix 为唯一变化，过新鲜 seeds 的
Stage P→Stage S，promotion_control 至少为 ART-OSS-PIPE7-REPAIRED-ISOLATED=56280528 加当时槽内最强）。
拒绝=早扩张相位差证明不能局部化，必须改 portfolio 去其他相位差（终清算、镇店解锁、
羊/毛持有时序、肥一次性投入），不能把 144..216 整段 rewrite 直接登记为 PRODUCTION_CANDIDATE。

**硬禁：** 不准上传；不准改 production/main.py/actions.json/strategy 参数；
不准跑闭环新对局/消耗 fresh seeds；不准用终局 final_money 选候选项；
不准把 delta_proxy_gate_pass 声称成胜率/公开榜收益；不准断言相位差被"解释"或"填平"。

完整预注册见 `src/agent/experiments/prereg/expansion_option_extraction.json`。
实验目录 worktree：`D:/project/Kaggriculture.opt-ext`（分支 `exp/win/expansion-option-extraction`）。
预算：0 新 episodes、25 组合诊断枚举、单进程、≤30 分钟、≤4 GiB。
交付：`tools/expansion_option_extraction.py` +
`src/agent/experiments/results/expansion_option_extraction/summary.json` + `decision.json`。

---

### 诊断执行结果（2026-09-17）

`tools/expansion_option_extraction.py` 执行完毕。输入审计：
`input_audit_gate_pass=True`（完整 replay catalog 审计通过：V46 `REPLAY CATALOG OK: 86 episodes`，
top-live `REPLAY CATALOG OK: 160 episodes`；raw root 见 summary.json）；
抽取门 `extraction_gate_pass=True`（V46 day6 start 5/5，top-live 前缀 5/5 抽取成功，
episode 列表见 summary.json）。候选枚举 `25=5×5` 组合。

候选门统计：
reconnect_accept_n=0,
delta_gate_pass_n=0,
both_gates_pass_n=0.
Fail-closed 主要拒因：negative_money=20, SELL=5。

**卡级决策：`DIAGNOSTIC_REJECT`。**
DIAGNOSTIC_REJECT = `input_audit_extraction_gates` 与 `both_gates_pass>=1` 的合取不成立：top-live 144..216 verbatim 前缀套到 V46 day6 start state
在 fail-closed 规则下全部违反：
- 20/25 `negative_money`：top-live 前缀现金成本画像显著高于 V46 day6 start reserve，保守核算（BUY 上限价/SELL 基价地板）中途现金 < 0。
- 5/25 `SELL short`：top-live 前缀假设的 shed 商品在 V46 start shed+carried 总量中不足以覆盖卖出量。

这明确证明：**不存在一条整段 verbatim top-live 144..216 action-window 能以 fail-closed 方式替换到 V46 最近 5 条 day6 start state 上同时满足 reconnect 合同和 ≥+1000 coins 的 lower-bound 代理增益。**

硬禁继续有效：不准上传；不准改 production/strategy；不准跑闭环新对局/消耗 fresh seeds；不准声称早扩张相位差已被“解释”。

**Next：`STOP_AND_REPORT_PORTFOLIO_SHIFT_NO_LOCAL_EXPANSION_OPTION`。**
早扩张相位差不可局部化为“整段 top-live 前缀 verbatim 替换”。下一张 PRODUCTION_CANDIDATE 不能登记为 144..216 整段 rewrite。
Portfolio 必须转去其他相位差候选方向：
1. 终局清算 liquidation（endgame shed/未熟作物/肥 one-shot delta）
2. 镇店 unlock 调度（3 号/4 号 town 解锁与高价值商品价差时间窗）
3. 羊/毛持有时序（WOOL/MUTTON 路径 vs 早购畜群与饲料压力）
4. 化肥一次性投入 delta（FERTILIZER 集中投入 vs 分段投入的净收益代理）
先做 portfolio synthesis，不急于登记下一张 PLAN_READY。

随后把 `src/agent/experiments/results/expansion_option_extraction/` 全部内容、
`tools/expansion_option_extraction.py`、本 RESEARCH.md 更新、
`src/agent/experiments/prereg/expansion_option_extraction.json` 一并
提交为 `experiment(...)` 提交；不推送到 main，不改动共享主目录。


<!-- END ORIGINAL rs-031 -->

<a id="rs-038"></a>
<!-- BEGIN ORIGINAL rs-038 -->
## 当前研究卡状态（2026-09-17，Tape fork trigger census）

`CARD-TAPE-FORK-TRIGGER-CENSUS` 已决定为 `DECIDED_ACCEPT_DIAGNOSTIC_NO_STAGE1_ENTRY`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。Portfolio 判断：最大瓶颈已经从 race-family 单点机制转为自研分叉选择本身。
两个 race 生产候选均在异构 instrumentation 面板零触发，继续调同类 trigger 不会降低不确定性；`STRATEGY.md`
要求 Stage 1 tape 搜索前先测 F1–F4 的触发率与价值代理。可复用资产是
`CARD-OFFLINE-TAPE-FACTORY` 录回放、`tools/tape_factory.py`、`tape_ood.py`、IsolatedFileAgent
和 Tschinkel/King/Two Coins 异构面板。

本卡不实现候选、不跑 Stage 1 beam、不改 production、不上传。唯一工作是用 root `main.py` 生产行为，
fresh seeds `6248–6251`、三异构对手、双座位共 24 局，记录 submitted-action tape 的 F1 首两店、
F2 yarn flag、F3 终局 plan、F4 后续 shop unlock 次数、route/OOD 标签、reward 和 margin dispersion。
若某个 fork family 覆盖至少 4 个 seed cluster 且 margin dispersion 非零，则只登记为下一张
PRODUCTION_CANDIDATE 的优先入口；否则 `STOP_AND_REPORT`。完整合同见
`src/agent/experiments/prereg/tape_fork_trigger_census.json`。

结果：survey `6248–6251` 对 Tschinkel/King/Two Coins 双座位共 24 局全部 DONE/DONE，
hard failures 0、`unknown_plan0=0`。Exact F1 shop-pair family 每个只覆盖 1 个 seed cluster；
F2/F3/F4 聚合虽然覆盖 4 个 seed cluster 且 margin dispersion 非零，但本批分别是常量
`yarn=False`、`final=True`、`F4 count=6`，不能作为可部署分叉选择。诊断接受为有效普查，
但不打开 Stage 1，不登记新的 `PLAN_READY`。证据见
`src/agent/experiments/results/tape_fork_trigger_census/survey.json`。


<!-- END ORIGINAL rs-038 -->

<a id="rs-050"></a>
<!-- BEGIN ORIGINAL rs-050 -->
## 当前研究卡状态（2026-09-17，Pipe7 critical-bundle swap）

`CARD-PIPE7-CRITICAL-BUNDLE-SWAP` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_DOMINANCE`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。正式 portfolio synthesis 比较了三条路：
step-1 signal 已因 train/validation 全部 `SELL` 而没有分类分支；继续扫 opening Q 或 terminal
horizon 是已关闭旋钮；重新做宽泛 planner 又会重复候选爆炸。当前最高价值缺口来自已测的
Pipe7 joint-terminal 失败：4/4 instrumentation seed clusters 都有合法联合候选，但实现先物化
86,420 个 worker-pair × bundle-pair schedules，再截成 96，导致 80 ms 内 0 次 exact simulation。
这否定无界表示，不否定完整 parent 上的联合交换。

本卡只改 step 712：Pipe7 先生成完整 wrapper-composed terminal schedule，作为 candidate zero。
每名 worker 从可观察 mature bundle 中只取一个由“最小未用 action slack、较高当前价诊断价值、
坐标、操作”唯一确定的 critical bundle；每对 worker 只尝试互换这两个 bundle，且两条 cross-route
都必须在 7 步内回 shed。候选数在构造前即界为 `C(n,2)`，不再生成 bundle cross-product；不扫
K、不调 horizon、不提高 80 ms cap、不改变 market orders 或 712 前动作。只有完整候选对完整
Pipe7 parent 的 pinned-engine own-state simulation 证明逐产品 sold units 不降且至少一项增加、
overflow 不增、非参与者 acquisition 不变时才接管；明确 **No claim to simulate shared prices**。

新鲜互斥 blocks：instrumentation `5756–5759`、Stage P train `5760–5767`、validation
`5768–5775`、Stage S holdout `5776–5783`、Pipe7 direct promotion `5784–5799`，均双座位。
Stage P 要求显式非劣，Stage S 要求独立严格增益，promotion 必须直接严格击败 submission
`56280528` 对应的冻结 Pipe7；若晋级时 latest-two 另有更强或行为不同的可恢复包，再预注册新块
追加同等直接门。

Instrumentation `5756–5759` 对三个异构考官双座位共 24 局，全部 `DONE/DONE`，0 hard
failure。14 次 step-712 parent-plan 调用均接受完整 Pipe7 plan；bounded generator 共构造
114 个 swap，单次最多 9，0 次越过 `C(n,2)`，114/114 均进入 exact simulation，0 timeout，
最大规划 `63.84 ms`。但 114 次模拟均未得到逐产品 sold-unit dominance certificate，0
acceptance。由此可分离两层结论：候选爆炸和 runtime 瓶颈已解决，但“每 worker 唯一 critical
bundle 的互换”没有支配完整 Pipe7 continuation。Instrumentation 硬门失败，Stage P train
`5760–5767`、validation `5768–5775`、Stage S `5776–5783`、Pipe7 promotion
`5784–5799` 均未读并关闭；不得在本卡放宽证书、加入第二个 bundle 或改 slack/value 排序。

当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；下一张卡必须重新 portfolio synthesis，不能沿
terminal pair-swap 惯性扩大候选。完整合同与证据见
`src/agent/experiments/prereg/pipe7_critical_bundle_swap.json`、
`src/agent/experiments/results/pipe7_critical_bundle_swap/instrumentation.json`。


<!-- END ORIGINAL rs-050 -->

<a id="rs-054"></a>
<!-- BEGIN ORIGINAL rs-054 -->
## 当前研究卡状态（2026-09-16，Pipe7 joint terminal assignment）

`CARD-PIPE7-JOINT-TERMINAL-ASSIGNMENT` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_CERTIFICATE_AND_RUNTIME`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一卡已经证明：相对 chassis shadow
的支配证书不能替代完整 Pipe7 continuation。本次 portfolio 因而不修早触发、不筛资源类型，
也不搜索 `_OPEN_UNITS`、固定 horizon 或相邻阈值；它选择 Pipe7 terminal planner 内一个结构
缺口：现有规划逐 worker 改进，并保护其他 worker 已取得的资源，因此无法评估两名 worker 的
联合任务交换。

候选只在 step 712、且 Pipe7 已先生成完整 wrapper-composed 终局计划后运行。完整 Pipe7
schedule 是 candidate zero；新算法只联合重分配两名 worker 的可观察成熟资源/随身货物任务，
保留非参与 worker 和 712..717 market orders。只有 pinned-engine exact own-state 模拟证明
逐产品售出量全不降、至少一项严格增加、无额外 overflow 且非参与 worker acquisition 不变时
才接管；任何 unknown、超时或偏差均回到 live Pipe7/recovery。共享价格不在证书内，最终价值
仍由活对手闭环判断。

冻结父包与机制对照均为 Pipe7 repaired source SHA-256 `5f558cd3...8b95d0`；上传硬门仍须
直接击败 Pipe7，若届时另有更强或不同的可恢复在槽包则追加直接 H2H。互斥 seeds 为
instrumentation `5644–5647`、Stage P train `5648–5655`、validation `5656–5663`、
Stage S holdout `5664–5671`、Pipe7 promotion `5672–5687`，均双座位；后块在前门通过前
保持未读。完整预注册见
`src/agent/experiments/prereg/pipe7_joint_terminal_assignment.json`。

Instrumentation `5644–5647` 对三个考官双座位共 24 局，24/24 `DONE/DONE`、0 hard
failure；22 次 step-712 调用都捕获到 Pipe7 已接受的完整 parent plan，4/4 seed clusters
存在联合候选。但朴素二 worker × 二 target 交叉积生成 86,420 个 legal schedules，构造与排序
已越过预注册 80 ms cap，22/22 调用均在首次 exact simulation 前 timeout；因此 0 simulation、
0 certificate、0 acceptance，最大 planning 约 665.0 ms。Instrumentation 硬门未过，卡在
train 前停止；`5648–5687` 全部保持未读并关闭。这只否定本卡的无界交叉积候选表示，不证明
联合终局指派没有价值；但剪枝、任务压缩或调高 cap 都是新算法，禁止在本分支 post-hoc 修补。
完整证据见 `src/agent/experiments/results/pipe7_joint_terminal_assignment/decision.json`。当前
`STOP_AND_REPORT`，没有新的 `PLAN_READY`；下一步须从最新 `origin/main` 重新 portfolio
synthesis，不沿 terminal planner 惯性继续。


<!-- END ORIGINAL rs-054 -->

<a id="rs-055"></a>
<!-- BEGIN ORIGINAL rs-055 -->
## 当前研究卡状态（2026-09-16，Pipe7 critical-path rescue）

`CARD-PIPE7-CRITICAL-PATH-RESCUE` 已决定为
`DECIDED_REJECT_INVALID_PARENT_SHADOW_AND_STAGE_P_WORSE`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。Portfolio synthesis 排除了两个近邻：
Pipe7 对 V45 的现有强证据只隔离 `_OPEN_UNITS: 70 → 5`，继续扫开局数量仍是旋钮；把固定
终局 horizon 从 7 改为相邻整数则重复 h5 的失败形态，且没有状态含义。

本卡改问结构问题：Pipe7 的固定 step-712 planner 之前，是否存在“再等一步就无法完成”的
可观察自有资源交付。候选只在最终日 `696..711` 首次出现零松弛路径、精确父影子确认 Pipe7
不会交付同一资源、且 pinned-engine 支配证书通过时，替换一次 unit schedule；否则完整返回
Pipe7。共享价格和对手隐藏订单不在证书范围内，仍由活对手闭环判断价值。机制对照和冻结父包
都是 Pipe7 repaired source SHA-256 `5f558cd3...8b95d0`；上传硬门必须直接击败 Pipe7，若届时
另有更强或不同的可恢复在槽包还要追加新鲜直接 H2H。

预注册位于
`src/agent/experiments/prereg/pipe7_critical_path_rescue.json`。数据依次为 instrumentation
`5600–5603`、Stage P train `5604–5611`、validation `5612–5619`、Stage S holdout
`5620–5627`、Pipe7 promotion H2H `5628–5643`，均双座位；后块在前门通过前保持未读。
instrumentation `5600–5603` 共 24 局，0 failure，4/4 seed clusters 有证书接受，触发在
step 701/702/711；但这个“shadow valid”后来被 Stage P 反证为不满足卡的完整父包语义：实现
只预测了 chassis continuation，没有包含 Pipe7 自身会在 step 712 运行的更强 terminal planner。

Stage P train `5604–5611` 对三个考官分别运行 candidate 和 Pipe7，各 48 局。按正确的
paired game-margin delta 聚类后为 `2W/0D/6L`、paired score `0.2083`、Wilson95
`[0.0530,0.5529]`；King/Tschinkel/Two Coins 分层 score 为 `0.125/0.25/0.25`，mean
game-margin delta `−756.7`、CVaR10 `−4808.6`，0 hard failure。主要损失来自己方现金回退，
不是对手现金单独上升；step-701 CARROT rescue 最差达到 `−5377`。证书支配了较弱 chassis
baseline，却覆盖并替代了原 Pipe7 在 712 才会生成的更好计划，因此“证书正确”仍不能推出
“相对完整父包不退化”。

本卡在 train 硬停；validation `5612–5619`、holdout `5620–5627`、Pipe7 promotion
`5628–5643` 均保持未读并关闭。不得在本分支修 shadow、删资源类型、调触发步或重跑邻域；
没有 production、package 或上传变化。完整证据见
`src/agent/experiments/results/pipe7_critical_path_rescue/decision.json`。当前
`STOP_AND_REPORT`，没有新的 `PLAN_READY`；下一张卡必须重新 portfolio synthesis，并把
“完整 wrapper-composed parent continuation”作为任何支配证书的基线，而不是底层 chassis。


<!-- END ORIGINAL rs-055 -->

<a id="rs-075"></a>
<!-- BEGIN ORIGINAL rs-075 -->
## 组合判断与登记建造卡：整季计划生成（2026-09-20 09:35Z，`CARD-SEASON-PLAN-GENERATION-20260920`）

**Portfolio（操作员目标 2026-09-20：只走自研线）**。最大瓶颈不是想法也不是评测，是**还没有一条能把自
己的一季计划跑成可部署磁带的管线**：六条"在别人录音里拿增量"的生成通道已全部由量测定价为负或低于
资助线（补丁旋钮、带内重排、整本移植、逐回合查表、动词总量压缩、单因子采购编辑 18/18 负），方法族轮
又把窗口编辑、beam、学习 lane 在同一基带上判负；三张收口卡指向同一方向——**新增选项，自己造整季计划**。
备选都不优先：模块装配线缝的是 OSS 机制，按目标定义不算本线成果；close-game 的买卖侧现金分解撞上已登记
的记录边界，需要引擎反事实而不是新回放解析；槽位无需动作（见下观察）。可复用资产全部在本卡消费：
确定性配对 rollout 底座（含 stage-0 双进程确定性门与恒等对照）、tape_factory 录回放与形状门禁、
worker-task-queue 分支上有测试的派发层与其三处已录修复、census 量尺、seed 登记遍历。

**线位观察（CLI 只读，2026-09-20T09:14Z）**：latest-two = {`56383801` V50 2384.3，`56380573` Countering
2344.1}，均 COMPLETE、公开局收敛未确认（V50 距上传 2h28m）；Peak Farm `56380562` 2498.9 与 V49
`56344682` 2465.4 在槽外；`numToday=3 numAllowedNow=2 numTotal=59`；`current_incumbent_artifact_id`
仍为 null ⇒ restore 冻结，安全锚 = 在槽两包。不作轮换依据。冷启动审计登记的缺口（今日四笔上传无
`sub/` tag；`56289850`/`56266203` catalog 的 raw 已轮出、audit 报 missing raw）记录在此，不阻塞本卡：
它们影响的是旧包的可重建性与引用口径，本卡全部对照走 Git 入口与 git 跟踪夹具。

**卡只回答一个问题**：由我们自己的生成器枚举、由我们自己的截止期优先执行器录成整季磁带的计划（至多
八条，四个模板族 × 首日活动单保留/撤除），有没有任何一条在同 seed 确定性配对 rollout 里，簇级单侧
95% 下界高于基带 plan 0 的终局现金，并且幸存者能在未开过的 32 簇、第二个异源考官上复验？预注册
`src/agent/experiments/prereg/season_plan_generation_20260920.json`（09:35Z，先于任何录制与评测）；
父包与 promotion control 是 Git 入口（13:03Z 裁定沿用）；线上进槽的 OSS 包不作考官不作父包。
class `PRODUCTION_CANDIDATE`、`submission_capable=true`、distance_to_upload = 本卡内分阶段门
（G0 执行可行性 → G1 16 新簇筛选 500000–500015 → G2 32 新簇异源复验 500016–500047 → G3 发布验证），
任一门前失败即停卡并按数字定价。预算：G0 ≤90 分钟、G1 ≤40、G2 ≤90 分钟墙钟（并发 4，约 5.6–6 秒/局）。

**写死的风险**：① 执行器可能重演任务队列卡的塌法（自有收入≈0），G0 的 census 让它便宜地暴露，那是对
执行能力的发现，不是对计划内容的；② 对着固定考官优化可能搜出吃考官市场行为的带，异源考官复验是防这个；
③ 自录磁带会在没录过的世界里回放，与 shipped 带同一性质、消费同一组修补壳，tape_ood 分层照记；
④ 八选一的筛选乐观按惯例处理：筛选与复验并排报，只认复验；⑤ 继承行的 Apache 归属欠账不变，仍卡上传。

### 决定：四条生成臂全为约 −9.3 万的大负位移，筛选即终局（2026-09-20 10:34Z，`DECIDED_NO_GENERATED_PLAN_SURVIVES_THE_SCREEN`）

**跑完了注册协议**：8 个模板编译计划 → 现金行走 fail-closed 拒 1（T2 首日畜群档）、磁带哈希去重后 4 条独立载荷；G0 全绿（每臂 ≥8 个 default_plan0 支持世界、录制=回放逐字节、零异常、DONE/DONE）；确定性探针两进程逐字一致；G1 16 新簇（500000–500015，registry walk 证空）双座位配对、考官 tschinkel-router（sha `e83be8fa52…`）、**零崩溃**。

| 臂（对基带 plan 0 的配对位移） | 16 簇均值 | 单侧 95% 下界 | 正簇 |
|---|---|---|---|
| T1 服务作物早开 | −92,364 | −101,597 | 0/16 |
| T4 均衡中场 | −93,506 | −102,593 | 0/16 |
| T3 重肥小麦 | −93,782 | −102,270 | 0/16 |
| T2 大牧群混养（无首日畜） | −95,076 | −103,771 | 0/16 |

**按停止条件第 3 条收口**：无人过筛 ⇒ 不复验（32 簇确认段 500016–500047 **一集未开，保留**）、不打包、不上传、不动槽。效应量约 9.3 万现金，是第十三卡证明过的 246 现金分辨率的 ~380 倍——这条通道不是"没看见"，是被同一把确定性尺子量负。

**机制读法（这张卡真正的产出）**：失败集中在**执行层**而非计划内容可证——四条臂的工人回合 69–84% 空等、干活仅 7.5–11.2%（基带 48.7%），整季种植格数只有基带零头。这是"计划住在顺序里"（第十、十一卡）的第三次独立复现：**从压缩/再生成的编排出发，工作量塌缩**。本卡**没有**定价的对象：能在扩张、地块、队列与劳力上给出基带同等联合排程量的规划器——注册的四个家族是刻意小规模承诺。可复用资产按 decision.json 清单入账（生成器/执行器壳/自录等价门/交换座位配对驱动 + 未开的确认段）。

**组合规则触发**：生成通道连续两张否定（任务队列停 P1、本卡停 G1）⇒ 下一动作必须是 PRODUCTION_CANDIDATE、`STOP_AND_REPORT`、或操作者对组合评审的明确批准，三选一记录在案；不得自动登记第三张测量卡。


<!-- END ORIGINAL rs-075 -->

<a id="rs-076"></a>
<!-- BEGIN ORIGINAL rs-076 -->
## 登记建造卡第十五张：把地块、队列、劳力按基带量级联合排程（2026-09-20 10:47Z，`CARD-SEASON-PLAN-JOINT-SCALE-20260920`）

第十四卡把"小规模模板 + 现有执行器"判负（四臂全 −9.3 万，停止条件 3，确认段保留未开），它的决定段点名了**未定价空间**：把地块/作物队列/劳力推到基带同等联合排程量的规划器。本卡就是那个空间，管线（编译、执行器、自录等价、双座位配对）**在 main `1381acb` 冻结复用，一次只动模板集与 seed 段**。

基带承诺量已实测入账（manifest 经济摘要）：种子 259（麦 163/萝 31/草 33/瓜 12）、种植动作 239、施肥 61、买地日 6 与 11、雇工日 0 起 5→11、首日牛 2 羊 2、卖单 396。注册六个家族：J1 基带镜像轻档、J2 =J1 全麦施肥、J3 服务作物重档、J4 甜瓜晚扩、J5 重畜群+饲麦 120、J6 =J1 劳力减半（在同一联合计划内给劳力敏感性定价）。恒等回显臂（基带原样作候选）必须给出**精确 0**。

预注册 `src/agent/experiments/prereg/season_plan_joint_scale_20260920.json`（10:47Z，先于任何实现与评测）；新段 600000–600015 筛选、600016–600047 确认，结构化遍历证空；考官沿用两行 shelf 冻结哈希。门 G0→G1→G2→G3 与停止条件原文在预注册。**本卡是全组合规则的三选一中的 PRODUCTION_CANDIDATE 分支；若它也负，上传线写 STOP_AND_REPORT，不再自动登记生成卡。**

### 决定：六个联合量级家族全部被注册的保守现金行走在编译门拒绝（2026-09-20 10:53Z，`DECIDED_NO_FEASIBLE_JOINT_PLAN_AT_THE_COMPILE_GATE`）

见 `src/agent/experiments/results/season_plan_joint_scale_20260920/decision.json`：谷底全部落在第 5–11 天（畜群购置 + 首次买地超过彼时麦收返还），零引擎局、两个 seed 段原样保留。机制读法：基带跨过同一段谷靠的是**第 0 天就进行的买 13 麦/卖 13 麦市场周转**，注册的务农家族没有一个复制这座桥；自研整季计划的钱首先要在前十天挣到，这与"顺序/编排"无关（上一卡已定价）。**组合规则触发**：生成通道连续两负 ⇒ 上传线记 `STOP_AND_REPORT`；未经操作者批准 synthesis 不再自动登记第三张生成卡。本卡没有声称的事：不是"任何自研整季计划都不可行"，判负的恰是这六个家族在这一条保守行走下。


<!-- END ORIGINAL rs-076 -->

<a id="rs-078"></a>
<!-- BEGIN ORIGINAL rs-078 -->
## 登记建造卡第十七张：把日程编译成工人级任务链（2026-09-20 11:35Z，`CARD-MISSION-CHAIN-EXECUTOR-20260920`）

第十六卡的控制臂 B4 把因果变量隔离干净了：**基带时点的承诺经我们的执行器跑，与所有桥接族一样丢约 −9.8 万**——计划"说什么"不再是主要矛盾，工人时间"怎么被实现"才是。三卡读数拼出机制：十一卡证明继承磁带自身 slack 只有 1.26%（48.7% 干活份额即该活集的近物理上限），十四卡记录我们的配额派发只实现 7.5–11.2%，十卡结论"计划住在顺序里"。本卡动的是**顺序载体**这一层：编译器离线为每个工人预生成带日期的任务链（verb+格位序列，相邻步用 pin 引擎的 BFS 校核可达与步数，浇水/施肥/收割期限落在合法刻，日雇工容量与 fib 成本照旧），派发器只弹链首、朝目标走。宏内容**冻结为 B4 的基带时点日程**（来自已关档的十六卡 manifest），计划内容不得共变——唯一变化在实现层。P1 可证伪预测：dev 录制世界里干活动词份额 ≥35%、零非法、零异常兜底、4 个配对 dev seed 双座位均值现金 ≥45,000（噪声带均值 90,176 的一半）；两次注册修复迭代后用尽即 `DECIDED_CHAIN_EXECUTOR_DOES_NOT_RECOVER`，执行层随之成为本组合能出资的最后一条自研建造线的终价。class `PRODUCTION_CANDIDATE`、`submission_capable=true`、distance_to_upload = P1→G0→G1→G2→G3；**上传线仍停在十六卡记录的 STOP_AND_REPORT**，本卡若过全门才解除。注册段 **800000–800015 屏 / 800016–800047 认**（结构化 registry walk 证空；顺手修了 walk 工具首版把六位数数据值当 seed 的假阳性）。预注册：`src/agent/experiments/prereg/mission_chain_executor_20260920.json`。


<!-- END ORIGINAL rs-078 -->

<a id="rs-079"></a>
<!-- BEGIN ORIGINAL rs-079 -->
## 第十七卡收口（2026-09-20 12:12Z，`DECIDED_DISPATCH_DELIVERS_WORK_THE_PLANS_INCOME_LINE_DOES_NOT_SURVIVE_THE_MARKET`）

`CARD-MISSION-CHAIN-EXECUTOR-20260920`（分支 `exp/win/mission-chain-executor`，prereg `0ba1209` + 三次首跑前修订 `207dd7e`/`c7c6638`/`57d42ff` → 实现与决定本提交）。三次修订全部先于任何候选局：空转归因把墙从"顺序载体"（领取失败仅 3.1%）移到预算表；规模对照显示家族计划只装了基带一成的工作量；绝对现金门换成模型相对门。**修复迭代 1（链式强制入库）过两门、败一门**：干活动词份额 12.3%→**46.1%**（基带上限 48.7%），随身滞留 10–18/日→0–2、仓内早期 14–16——"日终解散销毁袋中货"这个缺陷被实证修好；但 B4/B1/B5 三族 dev 引擎终款全部 **0**，收入事件每次只有 43–76 现金、约模型收入行的**二十分之一**。**机制结论（仪器修复后改读，见下段更正）**：派发层能交付出计划的工与货，交付出不了计划记的钱——walk 的"基础价×0.6"收入行在共享市场里根本不成立（MODELING 早有"No claim to simulate shared prices"的声明，本卡量出了它的代价）。**对十六卡机制句的公开更正**：其"约束在执行器实现吞吐"一句被替换——逐层归因后，70.9% 的回合是计划没给自己的 upkeep 下预算，剩余缺口是市场价格线；决定本身（无家族过筛）不变。注册段 800000–800047 一集未开原样封存。生成计划的三个失败类至此全部点名：预算失配（已修）、袋中货死（已修）、收入线未校准（开放，属 MARKET-01/ECON-01 价格路径标定，须独立预注册，**不**是第四张生成卡）。上传线维持 STOP_AND_REPORT；本分支无可上传物。可复用资产：`chain_dispatch.py`/`chain_entry.py`（强制入库执行层）、`mission_chain_trace.py`（逐回合空转归因+日终随身快照）、`mission_chain_income_probe.py`、结构化 seed walk。证据：`src/agent/experiments/results/mission_chain_executor_20260920/{idle_trace_dev.json,p1_chains_iter1.json,income_probe_b4.txt,income_probe_b1.txt,decision.json}`。

**十七卡决定段的两处自我更正（2026-09-20 12:27Z，随 `p1_chains_iter1_remeasured.json`/`p1_chains_iter2.json` 入档）**：一、上节"46% 干活份额、终款 0"是**本卡自建仪器的方括号缺陷**（移动动词以裸字符串返回，引擎静默吃动作、归因器把 `'E'` 计成工作）——给资产补写的 t0 契约测试把它抓了出来；修复后四 dev seed 重测：**1761/3397/1829/3313，均值 2575**，对冻结派发（约 230）是**十一倍实现改善**，干活+走路 36%、budget-exhausted 类从 70.9% 降到 16.5%。二、迭代 2（补货强选 WHEAT）为**空效改动**（冻结 picker 本来就优先小麦），写后同轮撤回、额度记为已用。改读后的机制结论：执行层"墙"的说法死亡——墙由（已修的）预算表与袋中货规则、以及**计划内容授权不到工作量**（29% 空转是"没活了"）与**共享市场只付模型收入行约十分之一**组成。P1(c) 门 3166 不过（41%<50%），两次修复用尽，按停止条件收口：注册段 800000–800047 依旧一集未开；重开生成线需要带独立预注册的价格路径标定（MARKET-01），不是再写一个派发器。原决定文件未删，更正条款在其内。


<!-- END ORIGINAL rs-079 -->

<a id="rs-081"></a>
<!-- BEGIN ORIGINAL rs-081 -->
## 第十九卡收口（2026-09-20 13:22Z，`DECIDED_ANIMAL_CENTRE_PLAN_ALSO_LOSES_TO_BASE_REALISATION_ABSTRACTION_IS_DEAD`）

`CARD-DRAIN-ORIENTED-LIVESTOCK-PLAN-20260920`（分支 `exp/win/drain-oriented-plan`，prereg `d4fdf19` → 本收口）。基于十七、十八卡的组合算术：饮量界证明需求侧不封路，畜产是唯一未跑活的高值水槽。D2 蛋前置族过编译门（谷底 214，模型 8,595），**dev 录制里畜链动词史上第一次执行**（PLACE 14/FEED 26/CARE 36/DROP 15；但 BUILD_PASTURE 恒零——牛绵羊的牧场从未被活状态领取，畜群被挤成鹅舍规模）；实现现金仍只有模型的 7–9%。G1（950000–950015，双座位，ECHO 精确 0，零崩溃）：**−97,334、0/16 正簇**。连同十四～十八卡：**六种内容理论 + 修好的派发 + 标定过的收入线，在约 96 个全新 seed 簇上合计零个正簇**——死因不是任何单个组件，而是"离线日程→磁带"这个抽象本身：编译出的计划在引擎的逐回合微发散（建筑领取、按实价成交、动物放置）下撑不到基带规模。停止条件第 3 条触发，**计划编译类通道就此永久关闭**，确认上传线 STOP_AND_REPORT（此次带完整归因链）。确认段 950016–950047 一集未开。可复用：饮量封顶编译器（首个收入线经过标定的行走）、录制器 `--entry chain`、畜链实现普查。下一步只剩组合级：09-25 前槽位决断与挂账（sub/ tag、license），归操作者。


<!-- END ORIGINAL rs-081 -->

