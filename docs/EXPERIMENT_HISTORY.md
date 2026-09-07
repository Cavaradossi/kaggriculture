# Kaggriculture Experiment History

## 2026-09-07 portfolio: stop reproducing other public notebooks

- Upload control remains isolated Tschinkel `56073606`. Do not extract Farming Score, Smart Farm Lab, Apex, evgendvorkin, or other public kernels as extra file-agent packages.
- Yamakawanin `56073619` stays in latest-two as the sibling slot only.
- No `PLAN_READY` until a unique change on the Tschinkel `main.py` is named on a new branch.

## 2026-09-07 public window: Tschinkel becomes upload control

- CLI `2026-09-07T11:11:27Z`: `56073606=2304.8`, `56073619=1350.1`. Leaderboard `11:13:07Z`: Hoo Woo 2304.8 rank 485, leader Mengfei Li 2864.4.
- Catalog `56073606` at `11:16:21Z`: 37 public 26W/5D/6L, mean 102804, land2 day 6, SELL 228 vs 250. Catalog `56073619` at `11:19:56Z`: 32 public 19W/0D/13L, mean 89416.
- Decision: new incumbent and future upload control is the isolated Tschinkel file-agent tag `sub/2026-09-07-tschinkel-router-56073606`. Do not merge tapes into Hungarian. Do not restore `55475353`. First public losses already exist; do not rotate on drift.
- Evidence: `replay_catalog/submissions/56073606.json`, `replay_catalog/submissions/56073619.json`, `replay_catalog/references/leaderboard-2026-09-07T1113Z.json`.

## 2026-09-07 hygiene on public-agent branch

- Deleted unused `tools/_e5_debug.py` and `tools/_e5_quicktest.py` (no remaining references; keep `_e5_joint_game.py`). Dropped throwaway leaderboard parsers. `.research/` and `.hygiene_inventory.json` stay local. Hungarian `milk_inventory_hold` / `dead_stock_sell` layers remain behind flags; they are not the upload control. Seed-0 vs PASS fingerprint still **166836**.

## 2026-09-07 CARD-PUBLIC-AGENT-CLOSED-LOOP uploaded 56073606 and 56073619

- Branch `exp/win/public-agent-closed-loop` from `dead_stock_sell` production. Isolated renamed `main.py` packages; not merged into Hungarian.
- Safety vs PASS seeds 0 and 1, both seats: both agents PASS, 720 DONE, reward > 3000, 0 crash. Rename seed-0 action digest matches verbatim extract.
- Pair measure seeds `2200–2215` vs production: both 16W/0D/0L (Wilson [0.806, 1.000], not an upload veto). Tschinkel mean 117439 vs 64985; yamakawanin mean 111046 vs 73083. Land2 probe seed 2200: day 11 / 11.
- Uploaded Router `56073606` at `2026-09-07 09:09:10` UTC then yamakawanin `56073619` at `09:09:44` UTC. Incumbent `55475353` stays out of latest-two. Wait until `11:09:10Z`. First public loss locks that submission's practical ceiling.
- Evidence: `src/agent/experiments/results/public_agent_closed_loop/`. Tags `sub/2026-09-07-tschinkel-router-56073606` and `sub/2026-09-07-yamakawa-multi-route-56073619`.

## 2026-09-07 portfolio: measure public agents, hold edge repairs

- Deselected `CARD-IGNORED-ACTION-WEED-DIG` (`HELD`). Next card was `CARD-PUBLIC-AGENT-CLOSED-LOOP`; executed and uploaded the same day.
- Scoring-loss statement lives in `docs/RESEARCH.md` §1: public-window sell-volume/tail cash; demand-unresponsive caps; BT 2859 is not notebook publicScore.
- Seeds `2200–2215` consumed. `2216–2271` remain sealed. `1800–2191` remain reserved unused.

## 2026-09-07 CARD-DEAD-STOCK-SELL public window after 2h UTC

- Submission `56069010`; CLI `2026-09-07T06:46Z` publicScore 762.4 vs sibling `56027559=754.2`.
- Catalog `replay_catalog/submissions/56069010.json` captured `2026-09-07T07:02:07Z`: 31 episodes, 1 self-play, public 16W/14L, our mean 90050, min 39478, max 136394. All 30 public games three quadrants, land2 day 7 hour 7.
- Leaderboard `replay_catalog/references/leaderboard-2026-09-07.json` captured `2026-09-07T06:54:24Z`: n=7970, leader ymg_aq 2859.2, Hoo Woo 762.4 rank 4041.
- Decision: keep in latest-2; do not rotate. Next unique-change card is `CARD-IGNORED-ACTION-WEED-DIG` on a new branch from this dead-stock control. Do not splice public-notebook tapes.

## 2026-09-07 CARD-DEAD-STOCK-SELL holdout STRICTLY_BETTER

- Branch: `exp/win/dead-stock-sell`; control `cfb9537` hire-then-land; unique change `dead_stock_sell`.
- Train `1600–1663`: 57W/0D/7L, Wilson low 0.791, mean 88590 vs 84608, CVaR10 56458 vs 52625.
- Validation `1664–1727`: 58W/0D/6L, Wilson low 0.810, mean 89881 vs 83732, CVaR10 54357 vs 48134.
- Holdout `1728–1791`: 57W/0D/7L, Wilson low 0.791, mean 87991 vs 82288, CVaR10 53746 vs 49620. 0 crash.
- Decision: `STRICTLY_BETTER` on all three splits. Uploaded `56069010` at 2026-09-07 04:44:44 UTC. Seed-0 vs PASS fingerprint 166836.
- Evidence: `src/agent/experiments/results/dead_stock_sell/`; tag `sub/2026-09-07-dead-stock-sell-56069010`.

## 2026-09-07 CARD-MILK-INVENTORY-HOLD train rejected

- Branch: `exp/win/milk-inventory-hold`; control commit `cfb9537`; unique change `milk_inventory_hold` (glut_margin 67 frozen).
- Train seeds `1400–1463`: 5W/45D/14L, Wilson low 0.316, candidate mean 86837 vs control 88181, CVaR10 45254 vs 52707, 0 crash. Validation and holdout unread.
- Decision: `DECIDED_REJECT`. Production flag stays false. Do not retune. Next experiment is `dead_stock_sell` on a new branch with seeds `1600–1791`.
- Evidence: `src/agent/experiments/results/milk_inventory_hold/`.

## 2026-09-06 Hygiene inventory then MARKET-TIMING-STAGE5-001 rejected

- **不改动作的清洁工作（非研究卡）**，本地 `main` `c3419fb`–`67dbaf4`：`OPEN_SOURCE_COMPARISON.md` 与 BLUEPRINT 清洁边界；开源三层留存（`577f5ea`）；`CODE_HYGIENE_INVENTORY.md`；只读 `tools/code_hygiene_audit.py` 与 165 私有定义快照；`policy.py` / planner / scheduler 命名澄清；删除 `_e5_debug.py`、`_e5_quicktest.py`。行为指纹与对照相同，不改动作，不消耗种子。
- **研究卡**：`a0902f3` 注册 `MARKET-TIMING-STAGE5-001`；`5f58066` 冻结销售意图预筛与成对门；`38fd770` 关闭。
- Branch: `exp/win/market-timing-stage5`; 预筛种子 `260906000–007` failed. Validation and sealed holdout unread.
- Decision: `DECIDED_REJECT`. Production flags unchanged. Do not retune, do not copy its sales rules into production, do not start the next experiment from hypotheses this card did not test.
- Seeds `260906000–260906095` are consumed in `e0_seed_registry.json`.

## 2026-09-05 LAND2-TIMING-CVAR10-CONFIRM

- **范围**：从 `origin/main` 新建 `exp/win/land2-timing-cvar10-confirm`，只移植共同活体动物计数修复与 `intraday_buy_land` 候选开关；旧 factorial 760–823 只作为 pilot 诊断，不再当作正式证据。`train` / `validation` / `holdout` 分别为 `1200–1263`、`1264–1327`、`1328–1391`。
- **结果**：train `46/0/18`（Wilson low `0.5987`，candidate mean `94087.0` vs control `88790.4`，CVaR10 `62081.5` vs `60502.8`，min `52037` vs `50801`）；validation `49/0/15`（Wilson low `0.6487`，mean `91104.6` vs `85254.8`，CVaR10 `55774.8` vs `53363.8`）；holdout `51/0/13`（Wilson low `0.6829`，mean `82979.2` vs `78436.4`，CVaR10 `42828.7` vs `40726.3`）。三段均 `STRICTLY_BETTER`，0 crash / 0 illegal / 0 non-DONE，hour0 WOOL SELL = 0，land2 中位数从 day 9 前移到 day 7。
- **门禁与包**：focused tests、default pytest、release pytest、boundary_scan、smoke720、package 全绿；候选包 `sub_land2_timing_cvar10_confirm.tar.gz` 通过 `tools/submission_guard.py`，当前 latest-two 为 `{55931105, 55772526}`，额度 `numAllowedNow=5`。行为指纹使用 seed 0 的固定探针动作轨迹 SHA-256 `15000572bb9a35b2b80ba97ad7996a829a961b3437ef971cb09a0233fcd53d43`。
- **决策**：`DECIDED_ACCEPT`；已上传 `56027559`（2026-09-05）。2026-09-07 起生产默认 `intraday_buy_land=true`，使 `main` 对齐该 lineage。行为等价包不再上传。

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

## 2026-08-19 YARN-HERD14-001 uploaded 55611330

- 假设：冻结 melon12 上 `yarn_branch_animals` 18→14 相对 live dump 过 smoke/val/holdout。
- 结果：smoke 4/4 SB；val dump 13/16 SB mean +5207；holdout dump **15/16** SB mean +5627，CVaR10 52388≥44215；vs melon12 INCONCLUSIVE 非 WORSE。0 crash。canonical `32e9224c…`。
- 决策：`DECIDED_ACCEPT`；上传 `55611330` 于 `2026-08-19 00:42:37` UTC。`main` 未改。公开窗 CLI **886.2**，35 公开 19W/16L，低于 melon12/dump；不轮换。

## 2026-08-19 YARN-HERD14-001 validation pass holdout sealed

- 假设：冻结 melon12 本体上 `yarn_branch_animals` 18→14，相对 live dump `55599729` 在未读 seed 上非 WORSE，且 validation ≥13/16 且 mean margin>0；相对 melon12 本体不得 WORSE。
- 实现：`exp/win/yarn-herd14` / `.wt_yarn_herd14`；候选 dist `yarn-herd14-on` 仅改该整数；不改 `main`。
- 结果：smoke `18000–18003` vs dump 4/4 SB mean +7662。validation `18004–18019` vs dump 13/16 SB mean +5207；vs melon12 5W/7D/4L INCONCLUSIVE mean +185。0 crash。holdout 未读。
- 决策：本轮停在 validation；holdout/打包/上传须另授权。本条不授权合入 `main`。

## 2026-08-18 MELON12-PREREG-001 uploaded 55604954

- 假设：在冻结 `55599729`（P3-port + day≥8 dump_shed）上把 `melon_early_cap` 15→12，能在未读 seed 上对 production、incumbent 与 live control 达到 `STRICTLY_BETTER`。
- 实现：专用分支 `exp/win/melon12-prereg`；候选即冻结 `.wt_dump_gate/dist/dump-melon12`；不叠 staged-bind、herd freeze、`opening_book`。
- 结果：smoke `16600–16603` vs forcesell `INCONCLUSIVE` 2/4 mean +505（非 WORSE）。validation `16604–16619`：production 16/16、incumbent 13/16、forcesell 12/16 均为 `STRICTLY_BETTER`。holdout `16620–16635`：16/16、14/16、14/16，forcesell mean +4752。0 crash。canonical `6d78b4ef…`，fingerprint `96efa724…`（对照 forcesell `6b2e1810…`）。
- 决策：`DECIDED_ACCEPT`；上传 `55604954` 于 `2026-08-18 16:32:14` UTC。`main` 生产默认未改。墙钟等到 `18:32` UTC 后再看公开场。本条不授权再叠开局 knobs。

## 2026-08-17 P3 lookup、P5 daily beam 与 foundation oracles

- `CHAMP-P3-CONFIRM`：`sub/2026-08-17-p3-lookup-55575319` -> `2c6ea81`。15-bucket overlay 在 confirm/validation/holdout 三块均相对 production `8W/0L`，mean paired margin 约 `+6437/+6209/+7378`，CVaR 门通过，0 crash；上传为 `55575319`。长期 publicScore 约 `941.5`，显示有限线上改善而非本地 24W/0L 所暗示的架构阶跃。该 port 未合入 `main`。
- `CHAMP-P5`：`archive/win/p5-daily-beam` -> `7937c59`。micro 通过；4-seed probe 与 4-seed calibration 后停止，三个 terminal evaluator 对未来 margin 的 mean Spearman 约 `-0.025`；720 train 未运行，后续 splits 未读。归档 decision 的 `NO_ORACLE_GAP` 应解释为 `PROBE_REJECTED / TERMINAL_EVALUATOR_NOT_PREDICTIVE`，不关闭 beam/search 家族。
- `foundation-oracles-v1`：`archive/win/foundation-oracles-v1` -> `580fb62`。Atlas 完成 1k 状态、0 crash，但 pooled correlation 被退化 generator 抬高；市场 engine micros 通过，简化 WHEAT DP 未接生产；路径 benchmark 上 BFS=A* 10,010/10,010，Hungarian gap 来自不同 cost objective。资产由归档 tag 保存，不整体合入约 29k 行派生结果。

## 2026-08-15 P2 基座：day-option-compiler-001

- 假设：在接入线上策略前，先用一个离线 day-boundary option compiler 表达土地、生产、现金 reserve 与终局清算的 coupled option，并用显式 transition 检查引擎约束。
- 实现：新增 `tools/day_option_compiler.py`、预注册 `src/agent/experiments/prereg/day_option_compiler.json`、8 个 synthetic boundary scenarios 与默认快速契约测试。
- 结果：`src/agent/experiments/results/day_option_compiler_001.json` 为 `FOUNDATION_PASS`；默认 pytest `493 passed, 66 deselected`，`tools/boundary_scan.py` 通过。
- 决策：仅作为 P2 基座完成；不授权 production hook、策略晋级、打包或上传。下一步若做 consumer，必须另行预注册 closed-loop train/validation/holdout 和 scripted opponent matrix。

## 2026-08-15 P2/P3 候选：option-consumer-001

- 假设：把 `day-option-compiler-001` 的状态形状接成默认 OFF 的 coupled macro consumer，联合切换第二 paid land、crew envelope、WHEAT/STRAWBERRY production push 与 MELON cap，能比单独 land/crew/cap 开关更稳。
- 实现：新增 `option_consumer` 策略层与 telemetry，生产 `strategy.json` 显式保持 `false`；预注册 train `30,31`、validation `32,33`、holdout `34,35`，对 5 个 scripted archetype 双座位并与 production control 做 delta。
- 结果：train matrix `9W/0D/1L`、Wilson95 `[0.596,0.982]`、mean delta `+1189.1`、0 crash，但 `min_reward_delta=-14355.0`，违反预注册 lower-tail gate。
- 决策：`REJECTED_TRAIN_GATE`；validation/holdout 未读，不打包、不上传，生产默认不变。后续不得调阈值重跑同一候选，应先做 option telemetry/attribution 或换更强 oracle。

## 2026-08-15 P2 归因：option-consumer-001-attribution

- 范围：只聚合 `src/agent/experiments/results/option_consumer_train.json`，不运行新 episode，不读取 validation/holdout。
- 结果：20 行 paired delta 中 mean reward delta `+1189.1`、min reward delta `-14355.0`；唯一负 margin cluster 为 `top_tier_cow_sheep_profile-s30`（margin sum `-56`），worst reward row 是 cow/sheep seed31 candidate_first，candidate/control reward `118120/132475`。
- 归因：按对手聚合，`early_land2_capital` 与 cow/sheep profile 都有负 mean reward delta，说明 coupled option 可能用更高风险换 margin，tail 风险不是单一阈值可解释。
- 决策：不授权策略修改或上传；下一步若继续 P2，应先做 per-day activation/resource trajectory telemetry，或改用更强 offline oracle。

## 2026-08-15 P2 轨迹归因：option-consumer-001-trajectory

- 范围：train-only 重跑 cow/sheep seeds `30,31` 与 early-land2 seed `30`，双座位 candidate/control 共 12 局；不读取 validation/holdout，不作晋级判据。
- 结果：最差行 cow/sheep seed31 candidate_first 在 day11-18 全部触发 option。candidate day15 起 STRAWBERRY `40` vs control `34`，WHEAT `0` vs control `6`；day19 后 COW 数开始低于 control，day27-29 为 `7COW/11SHEEP` vs `10COW/8SHEEP`，终局现金差扩大到约 `-16080`。
- 归因：lower-tail 不是 option 未触发，而是 crop push 与 feed/herd retention 未被同一 oracle 约束，导致 cow/sheep profile 下绝对 reward tail 回退。
- 决策：不授权阈值调参；后续必须先做 feed reserve + herd retention + crop cap 联合 oracle，或切到另一个架构 lane。

## 2026-08-15 P2/P3 候选：herd-feed-oracle-001

- 假设：在 high-herd 且 WHEAT runway 不足时，用 joint feed reserve + herd retention + crop cap invariant 提前保护 WHEAT，可以修复 `option-consumer-001` 的 lower-tail。
- 实现：新增默认 OFF 的 `herd_feed_oracle` 层；触发时提高 WHEAT cap/priority，并冻结 STRAWBERRY/MELON/CARROT/TOMATO 到当前 exposure。生产 `strategy.json` 保持 `false`。
- 结果：train seeds `40,41` × 5 scripted opponents × 双座位，相对 production control 为 `8W/0D/2L`、Wilson95 `[0.490,0.943]`、mean delta `+5659.8`、0 crash，但 `min_reward_delta=-12838.0`，负簇为 `early_land2_capital-s41` 与 `melon_pressure_probe-s40`。
- 决策：`REJECTED_TRAIN_GATE`；validation/holdout 未读，不打包、不上传。两个 P2/P3 shallow consumer/oracle 均有均值胜面但 tail 回退，该 lane 进入 cooldown；后续不得调 `feed_days/min_wheat_cap/freeze_crops` 重跑，应转向离线 resource oracle/DP 或新架构。

## 2026-08-15 P2 repair lane：option-consumer-v2-001（ARCHIVED + COOLDOWN）

- 假设：在 `option-consumer-001` 的 coupled push 之外加一个机制性 joint-risk 回退（maintain），当 macro option 无法同时保证维护、现金储备、shed 容量与终局可清算性时回到 maintain，从而修复 lower-tail 同时保留 train 均值胜面（用户规则：最多一次 repair，未过则归档 cooldown）。
- 实现：新增默认 OFF 的 `option_consumer_v2` 策略层（`strategy.py` 注册 `L_OPTION_CONSUMER_V2`；`planner_day.py` 新增 `_option_consumer_v2_state` / `_apply_option_consumer_v2`；`strategy.json` 加 `option_consumer_v2` 开关与 fallback 阈值）。与 v1 相同 push（WHEAT 50→56、STRAWBERRY 34→40、CARROT 4→8、MELON cap 10），但 joint-risk 谓词（维护 + 现金储备 + shed 余量 + 终局可清算 + COW 线资本预留 + crop 上限）全满足才施加；否则 null transform（与 v1-OFF 逐字节一致）。生产 `strategy.json` 保持 `false`。
- 结果：train seeds `30,31` × 5 scripted opponents × 双座位，相对 production control 为 `0W/10D/0L`、Wilson95 `[0.237,0.763]`、mean delta `0.0`、min delta `0.0`、0 crash（合并 artifact：`src/agent/experiments/results/option_consumer_v2_train_gate.json`）。telemetry 探针确认 v2 每局触发 400+ 次，但 joint-risk 谓词在绝大多数触发日失败（主因 `shed_headroom`：push 增量 ~76 shed 单位超过中期可用余量；次因 `cow_capital`/`cash_reserve`），仅间歇 push，且间歇 push 不复制 v1 的 marginal win。
- 决策：`REJECTED_TRAIN_GATE` + 归档 cooldown；validation `32,33` / holdout `34,35` 不读，不打包、不上传，生产保持 `option_consumer=false` 与 `option_consumer_v2=false`。结论：v2 通过"几乎不 push"消除 tail，同时也消去 v1 的均值增益 → 与 control 无差异；seat/matchup 不稳定性（seed30/seed31 触发日状态相同却在 day19+ 分叉，Q44/Q45）非 plan-time 状态守卫可修。下一步必须换离线 resource oracle/DP 或新架构 lane，不得调 v2 阈值重跑同一候选。

## 2026-08-15 P2 未预注册实验：resource-oracle-001（POSTHOC RECLASSIFIED）

- 治理状态：commit `84646c7` 在候选实现和结果产生前没有独立 preregistration；不得事后补写伪 prereg。原始结果保留，新增 `resource_oracle_decision.json` 记录解释边界。
- 实际实现：并非时间展开 resource DP，而是120个静态整季 posture 的粗网格枚举；估值没有逐日现金、cohort、分品shed周转、crew任务容量或animal/feed联合状态。固定日期 schedule 只复用了合成 option 标签和边界检查，不能称为官方机制等价。
- 闭环结果：candidate固定 posture 对当前 production control（不是 incumbent）在seeds `0..11`双座位为 `0W/12L` clusters，candidate mean `45561.4`、0 crash，足以拒绝该实现。
- 决策：`UNREGISTERED_POSTHOC / REJECTED_IMPLEMENTATION`。禁止调同一 posture 网格重跑；时间展开resource DP、滚动规划和P2/P3架构仍保持开放，下一次必须事前预注册并显式建模逐日资源路径。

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

## 19. Imported blackbox crop lanes: no survivor（2026-08-15）

- **问题**：从独立 `Kaggriculture_blackbox` workspace 导入行为上不同的 crop architecture，检验它们是否能绕开当前 champion 的局部参数瓶颈。导入候选只作为外部 file agent 进入 paired gate；不合并生产 hook、不改 `strategy.json`、不授权上传。
- **门禁**：冻结 champion `55475353` / commit `6ad08fe`；train seeds `0..7`，双座位按 seed 聚类；只有 Wilson95 下界 `>0.5`、candidate mean/min 不回退、0 crash/illegal/status failure 才能进入 validation。validation/holdout 因 train 失败保持未读。
- **结果**：
  - `bb-tokenized-single-farmer-crop-v20260815-0848`：`0/8` clusters，Wilson95 `[0.000,0.324]`，mean/min `11995.0/11554.0`，0 crash。
  - `bb-multiworker-crop-grid-v20260815-0918`：`0/8` clusters，Wilson95 `[0.000,0.324]`，mean/min `16396.9/15851.0`，0 crash。
  - `bb-landrush-crop-factory-v20260815-0942`：`0/8` clusters，Wilson95 `[0.000,0.324]`，mean/min `22950.6/21452.0`，0 crash。
- **决策**：`NO_SURVIVOR_FOR_IMPORTED_BLACKBOX_CROP_LANES`。该 imported crop family 停止；后续若继续架构搜索，必须换真正不同的 family，而不是继续 crop-grid / landrush crop tweak。生产默认保持不变，不打包、不上传。
- **证据**：`src/agent/experiments/prereg/bb_multiworker_crop_grid.json`、`src/agent/experiments/results/bb_imported_crop_lanes.json`、`replay_catalog/references/bb-tokenized-single-farmer-001-train-vs-champion.json`、`replay_catalog/references/bb-multiworker-crop-grid-001-train-vs-champion.json`、`replay_catalog/references/bb-landrush-crop-factory-001-train-vs-champion.json`。

## 20. Cohort-control standalone risk gate rejected（2026-08-15）

- **问题**：把已存在但默认关闭的 `staged_cap2.cohort_control` 作为单独承诺风险层测试，检验它能否在弱价格或对手倾销信号下拒绝新增 STRAWBERRY cohort，从而改善 paired lower-tail。候选仅通过 `strategy.temporary_overrides` 启用，不改 `strategy.json`。
- **门禁**：当前 worktree production defaults 作为对手；train seeds `0..7`，双座位按 seed 聚类；train 不过则不读 validation `8..15` 与 holdout `16..23`。
- **结果**：train 为 `2W/0D/6L` clusters，paired score `0.25`，Wilson95 `[0.071,0.591]`，candidate mean/min `75410.6/39380.0`，0 crash。按两座位合并后只有 seeds 4 和 7 为正，方向不支持晋级。
- **决策**：`REJECTED_TRAIN_GATE`。生产保持 `cohort_control=false`；不打包、不上传。若继续做承诺风险，应换更强的 state-dependent fallback，而不是单独打开这个草莓 exposure guard。
- **证据**：`src/agent/experiments/prereg/cohort_control_standalone.json`、`src/agent/experiments/results/cohort_control_standalone.json`、`src/agent/experiments/specs/cohort_control_standalone.json`、`replay_catalog/references/cohort-control-standalone-001-train.json`。

## 21. Maintenance fallback rejected; switch lane（2026-08-15）

- **问题**：在 `staged_cap2` 下增加更强的 state-dependent fallback：当维护 backlog 超过可用劳动力或现金跌破 floor 时，冻结浅品新承诺和新扩地，只保留已有维护/收获/销售。候选仍只通过 `strategy.temporary_overrides` 进入，不改 production default。
- **门禁**：train seeds `0..7`，双座位按 seed 聚类；train 不过则不读 validation/holdout。
- **结果**：train 仅 `1/8` clusters 取胜，Wilson95 `[0.022,0.471]`，mean/min `66820.3/28421.0`，0 crash。该 fallback 比 cohort-control 更保守，但仍未修复 lower-tail。
- **决策**：`REJECTED_TRAIN_GATE`。按本轮边界，两个局部候选已失败，停止这一局部修补族，下一步必须切换到全新架构 lane；生产保持 `maintenance_fallback=false`。
- **证据**：`src/agent/experiments/prereg/maintenance_fallback.json`、`src/agent/experiments/results/maintenance_fallback.json`、`src/agent/experiments/specs/maintenance_fallback.json`、`replay_catalog/references/maintenance-fallback-001-train.json`。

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

## 25. 引擎 1.32.7 里程碑与高容量 student 接管（2026-08-27）

- **版本审计**：线上 replay 观察 `module_version=1.32.7`。审计 wheel/source SHA-256 为 `2a1bb862...c4c8f` / `bc8a5487...e653e`；历史 1.32.6 source 为 `fb9215c5...2bcf`。逐字节 diff 只改变 CARROT/TOMATO/EGG 稀缺侧 hinge 参数、`HINGE_GAIN=8` 与 `_shape(...,T)` 接线；所有高库存销售侧锚点相同。
- **CARD-001**：旧 1.32.6 high-capacity teacher 在 32/64 jobs 后中断，另有 16 个 layer-14 checkpoint。因 release base、engine、checkpoint identity 与不可达 day-30 合同失效，决定 `SUPERSEDED_BY_RELEASE_BASE_AND_ENGINE_CHANGE`。原数据只作诊断/耗时核算，禁止续跑或授权 promotion。
- **checkpoint takeover**：`74529aa` 将 payload 升级为 schema v2，绑定 run/card/seed/seat/source/prereg/engine/opponent/code/initial-state；legacy 或交换 seed/seat fail closed。由 `archive/win/high-capacity-state-distill-takeover` 固定。
- **CARD-002**：在 1.32.7 development smoke 中 table 近 no-op（action-change ~0.00035、fallback ~0.992），CART 对 production mean margin `-24205.875` 且四 cluster 全负；健康项全过。决定 `DECIDED_REJECT_DEVELOPMENT_FEASIBILITY`，根因是 best-plan-prefix label states 不覆盖 production/student-reachable states；不运行同 pipeline 的长 teacher，不关闭蒸馏或模型家族。由 `archive/win/high-capacity-state-distill-v2` 固定。
- **main 里程碑**：`ENGINE-1.32.7-MILESTONE-001` 从 `origin/main@88f6c84` 事前注册并决定 `DECIDED_ACCEPT_FOUNDATION`。价格真源升级 hinge；当前/历史环境可分别 hash 验证；capability 语义与源码区间重绑 1.32.7；`.venv` 约定为当前默认，历史环境显式版本命名。默认 `562 passed`、release `39 passed`，boundary/smoke720/双座位/package 全绿。该 FOUNDATION 不改 production strategy flags、不授权上传；下一卡唯一为 on-policy residual distillation。
