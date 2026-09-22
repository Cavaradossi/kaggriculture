# Historical records: oss

> ARCHIVED: 原记录逐段保留。旧文中的当前状态、PLAN_READY、执行指令和榜单只属于原时点，不构成现行授权。
> 路线解释和结论更正见 [研究历史索引](../EXPERIMENT_HISTORY.md)，当前状态见 [RESEARCH](../RESEARCH.md)。
> 原文中的仓库路径以仓库根目录为基准；缺少 captured_at/source/kind 的外部观察不可引用。

## 本卷目录

- [2026-09-16 CARD-OSS-V45-REPRODUCTION](#eh-030)
- [2026-09-15 CARD-OSS-V44-REPRODUCTION](#eh-031)
- [2026-09-15 CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE](#eh-032)
- [2026-09-15 CARD-OSS-ANCHOR-TRIAGE](#eh-033)
- [2026-09-10 CARD-OSS-0909-ISOLATED-ADOPT](#eh-036)
- [2026-09-10 CARD-OPPONENT-SHELF IsolatedFileAgent catalog](#eh-038)
- [2026-09-10 CARD-KING-SHELF-ARENA](#eh-069)
- [2026-09-14 OSS source screen and V39 module closeout](#eh-070)
- [2026-09-15 CARD-OSS-LATE-REFRESH](#eh-071)
- [2026-09-20 CARD-OSS-20260920-V49-SCREEN](#eh-073)
- [当前研究卡状态（2026-09-19，OSS V49 refresh and method harvest）](#rs-020)
- [当前研究卡状态（2026-09-18，OSS method-preserving rescan）](#rs-025)
- [当前研究卡状态（2026-09-18，OSS dependency false-negative audit）](#rs-026)
- [当前研究卡状态（2026-09-18，latest OSS refresh vs V46）](#rs-027)
- [当前研究卡状态（2026-09-18，OSS V46 successor screen）](#rs-029)
- [当前研究卡状态（2026-09-17，Ahmed V46 isolated OSS challenger）](#rs-042)
- [当前研究卡状态（2026-09-16，OSS Pipe7 repaired challenger）](#rs-056)
- [当前研究卡状态（2026-09-16，V45）](#rs-063)
- [当前研究卡状态（2026-09-15，V44）](#rs-064)
- [当前研究卡状态（2026-09-20，OSS refresh vs V49）](#rs-074)

<a id="eh-030"></a>
<!-- BEGIN ORIGINAL eh-030 -->
## 2026-09-16 CARD-OSS-V45-REPRODUCTION

- **Class/status**: `PRODUCTION_CANDIDATE`; completed as `UPLOADED_WAITING_PUBLIC`.
- **Source**: `ahmedberatozer/kaggriculture-v45-first-turn-wheat-round-trip`;
  capture `replay_catalog/references/oss-captures-2026-09-16-v45.json`;
  decoded source SHA-256 `2536d41ed5a00c75204b6350f1c76c54259c774cb065ba2a3a0072eedf210d94`.
- **Controlled result**: source-locked V45 versus source-locked V44, both seats,
  train seeds `5404–5411` and confirmation seeds `5412–5419`; train
  `8W/0D/0L` seed clusters; confirmation `8W/0D/0L` seed clusters and
  `16W/0D/0L` games, Wilson lower `0.676`, zero crashes.
- **Release**: `753 passed, 93 deselected`; `boundary_scan`, `smoke720`,
  `run_episode`, isolated package smoke and `submission_guard` passed.
  Package canonical v3 is
  `c6cd3dd6fcd4736847caa3792e648ae04414c72ffb3ada4a201dfa0d56a7c1a1`;
  behavior fingerprint is
  `73f9d929a786a414daa962c2f5d95cbc35f751ccbcf38c3799913b2d6bf47770`.
- **Upload**: `56266203` at `2026-09-16T01:27:43.820000+00:00`;
  tag `sub/2026-09-16-ahmed-v45-isolated-56266203`; latest-two immediately
  after upload were `{56266203, 56258575}`. CLI observation at
  `2026-09-16T01:46:58.6976309Z` showed `COMPLETE`, publicScore `873.8`.
  This early online observation was less than 20 minutes after upload; it is not
  a convergence result, not a final-strength claim, and not evidence that V45 is
  weaker than V44. Later CLI observation at **2026-09-16T08:36:33+00:00**
  showed publicScore **2720.5** with latest-two `{56266203, 56258575}`.
  Catalog `replay_catalog/submissions/56266203.json` contains 107 episodes:
  106 public plus 1 validation self-play.
- **Boundary**: V45 package-level H2H supports a challenger upload. The
  author-marked `EXP284` first-turn WHEAT round trip is recorded in the
  mechanism ledger, but has not been causally isolated by ablation.


<!-- END ORIGINAL eh-030 -->

<a id="eh-031"></a>
<!-- BEGIN ORIGINAL eh-031 -->
## 2026-09-15 CARD-OSS-V44-REPRODUCTION

- **Class/status**: `PRODUCTION_CANDIDATE`; completed as `UPLOADED_WAITING_PUBLIC`.
- **Source**: `ahmedberatozer/kaggriculture-v44-winning-the-same-turn-sale-race`; captured in `replay_catalog/references/oss-captures-2026-09-15-v44.json`; source SHA-256 `797d9bca309d481e18cdbb675ce6d6de9967d266cbafb4c2352c68fb10264e2f`.
- **Result**: three-anchor triage was `SATURATED_NO_RESOLUTION` for ranking but above all anchors. Direct confirmation on seeds `5372-5387` gave V44 vs V43 `16W/0D/0L` seed clusters and V44 vs V42 `16W/0D/0L`, zero crashes, Wilson lower `0.806`.
- **Upload**: `56258575` at `2026-09-15T16:07:13.717000+00:00`; package `dist/sub-v44-isolated.tar.gz`, canonical v3 `b46d83d7b93d293bc9d3272956cc4eceff9c356f374d723fc698f71c7a32454e`.
- **Online/catalog observation**: CLI observation at **2026-09-16T08:36:33+00:00**
  showed `COMPLETE`, publicScore **2680.7**, latest-two `{56266203, 56258575}`.
  Catalog `replay_catalog/submissions/56258575.json` contains 140 episodes:
  139 public plus 1 validation self-play.
- **Boundary**: package-level H2H supports V44 as a challenger; it does not prove `_EXP283_SAME_TURN_SALE_RACE` causal value because no V44 ablation was run. The preregistration timestamp is after the decision/upload timestamp, and the recorded confirmation used V43+V42 rather than the written V42+two independent references contract; treat those as evidence caveats.


<!-- END ORIGINAL eh-031 -->

<a id="eh-032"></a>
<!-- BEGIN ORIGINAL eh-032 -->
## 2026-09-15 CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE

- 假设：把开源方案拆成 lineage DAG 节点和机制行，比单一强弱表更适合管理后续缝合；当前公开代码刷新可用三锚 intake 低成本定位。
- 实现：`exp/win/oss-mechanism-inventory`；选择性带入 `tools/oss_anchor_triage.py`；新增 `replay_catalog/references/oss-mechanism-inventory.json`、`tools/oss_mechanism_inventory.py`、T0 契约测试、`OPEN_SOURCE_COMPARISON.md` / `BLUEPRINT.md` owner 说明。机制账本要求 provenance、边型、作者层名、可证伪测试、`composable`、`ablatable`、`measured`。
- 结果：Kaggle list 使用 `--search kaggriculture`，`captured_at` **2026-09-15T03:37:03.623175+00:00**；8 个来源 pull/probe 索引 **2026-09-15T03:38:24.185067+00:00**。v43 未提取 `main.py`，未进三锚。三锚 seeds `5208–5211`、72 局、0 crash：`guru_dynamic` 在 high `ahmed_v42` 与 middle `lynn_farming_v4` 之间；`alperen_adaptive` 约等于 weak `shop0913`；`alperen_harvestforge` 低于 weak。
- 决策：`DECIDED_ACCEPT_FOUNDATION`。不上传、不轮换、不改 production。`guru_dynamic` 只可作为后续更大天梯/机制分类候选；v43 需另做 extractor/static review。证据 `src/agent/experiments/results/oss_mechanism_inventory_and_anchor_triage/decision.json`。


<!-- END ORIGINAL eh-032 -->

<a id="eh-033"></a>
<!-- BEGIN ORIGINAL eh-033 -->
## 2026-09-15 CARD-OSS-ANCHOR-TRIAGE

- 假设：新开源代码入库时，三锚（高 / 中 / 弱）定位比单对手 H2H 更抗非传递性，又比完整循环赛便宜；但它只能筛出值得继续测的候选，不能授权上传或最终排序。
- 实现：`exp/win/oss-anchor-triage`；`tools/oss_anchor_triage.py` 强制 Kaggle 检索带 `--search kaggriculture`，候选源码 SHA-256 guard，重复源码拒绝，恰好三锚角色，双座位 seed-cluster 摘要，`SATURATED_NO_RESOLUTION` 标记和 Bradley-Terry-ready 输出。
- 结果：本卡只交付基础设施，未拉取新开源代码、未跑 outcome-bearing 对局、未占 Wilson seed、未改根 `main.py` / `actions.json` / latest-two。聚焦契约测试 `18 passed`，JSON 解析和 `git diff --check` 通过。
- 决策：`DECIDED_ACCEPT_FOUNDATION`。`STOP_AND_REPORT`，没有 `PLAN_READY`。下一次实际入库/定位必须从最新 `origin/main` 新开卡，写明候选、三锚、未用 seed 和停止门。证据 `src/agent/experiments/results/oss_anchor_triage/decision.json`。


<!-- END ORIGINAL eh-033 -->

<a id="eh-036"></a>
<!-- BEGIN ORIGINAL eh-036 -->
## 2026-09-10 CARD-OSS-0909-ISOLATED-ADOPT

- 假设：隔离整包 `yhay81/shop-router-0909` 相对当时生产买 30 King，直接 H2H `STRICTLY_BETTER`；双方打 Tschinkel 非 `WORSE`；双方打 aurax7 `STRICTLY_BETTER`。
- 实现：`exp/win/oss-0909-isolated-adopt`；许可证 `PASS_FOR_ISOLATED_COPY`；夹具 `tests/fixtures/opponents/oss-shop-router-0909/`；对照锁定时的根买 30，现冻结 `tests/fixtures/opponents/king-buy30-sell25/main.py`。
- 结果：train/validation/holdout 各 64 seed、640 局，0 crash。holdout H2H 60W/2D/2L、Wilson `[0.871, 0.984]`；Tschinkel `INCONCLUSIVE` 6W/58D/0L；aurax7 `STRICTLY_BETTER` 57W/7D/0L。seed 0 vs PASS 奖励 195736.0。
- 决策：`DECIDED_ACCEPT`。根包换成 `main.py` + `actions.json` + `LICENSE.txt`，外层保留 ONLINE PASS。不自动上传。证据 `src/agent/experiments/results/oss_0909_isolated_adopt/`。


<!-- END ORIGINAL eh-036 -->

<a id="eh-038"></a>
<!-- BEGIN ORIGINAL eh-038 -->
## 2026-09-10 CARD-OPPONENT-SHELF IsolatedFileAgent catalog

- 假设：hash 钉死的 IsolatedFileAgent catalog（冻结夹具 + 本地解出的公开 notebook）足以让后续生产卡 `scan` 到 King / Tschinkel / Q=32 / canonical 开源行并 spawn。
- 实现：`exp/win/opponent-shelf`；`replay_catalog/opponent_shelf.json`、`tools/isolated_file_agent.py`、`tools/opponent_shelf.py`；git 跟踪 `tests/fixtures/opponents/{q32-buy32-hold5,buy16-hold0}`，King/Tschinkel 只引用 `tests/fixtures/submissions/`；UNVERIFIED 提取物 gitignored。
- 结果：`audit` 与 `--include-untracked` 均为 `ok 21 rows`。git 四条 seed 0 vs PASS G0 互异。默认 pytest 632 passed / 92 deselected。根 `main.py` 未改。G0 碰撞：公开 King notebook 与 `king-buy30`；Farming Score / y3uanm / shape-the-shop 与 Tschinkel；Ahmed v25 与 aurax7。`not_loadable`：soil-remembers、cow-placement。种子 `3982–4205` 未用，保持 `do_not_reuse`。
- 决策：`DECIDED_ACCEPT_FOUNDATION`。不上传，不改生产默认，不自动开路由或 OPP-01 消费者。证据 `src/agent/experiments/results/opponent_shelf/`。


<!-- END ORIGINAL eh-038 -->

<a id="eh-069"></a>
<!-- BEGIN ORIGINAL eh-069 -->
## 2026-09-10 CARD-KING-SHELF-ARENA

- 来源：`exp/win/king-shelf-arena`，基于 `4831594`；预注册及工具提交 `548c104`。固定生产 King 买 30 / 卖 25，对可加载货架行筛查；不改策略、不上传。
- 样本：survey `4400–4411`，18 个对手、双座位，432 局全部 DONE。计划记录于 `2026-09-10T09:28:08.963882+00:00`，汇总生成于 `2026-09-10T10:13:43.201091+00:00`。逐局唯一键完整，重算与 `survey.json` 全部字段一致。跳过自身 King；`oss-y3uanm-v4-impact` 与 `oss-yamakawanin-adaptive-multi-route` 缺源码，未假装运行。以下 W/D/L 为 **King 视角的 seed 聚类结果**；中间 seed 均值不等于现金平局。
- 主要结果：对 `tschinkel-router`、`oss-farming-score`、`oss-tetsutani-shape-the-shop`，King 均为 12W/0D/0L，中位现金差 +122；公开 King notebook 为 0W/12D/0L，逐局实际为 1W/22D/1L。seed 4411 两座位的 King 分差为 +457 / -457，其余 22 局现金相等；seed 均值全平与平均分差 0 不等于逐局全平，也不能仅凭这两局断言策略不同。King 对自己的买 32 为 0W/0D/12L，对买 16 为 1W/0D/11L；这些族内结果不改变买 32 族外否决。
- 商店路线：King 对 0909、seven-turn、tetsutani-market-smart 均为 1W/0D/11L；对 aurax7 与 ahmed-v25 均为 0W/1D/11L；对 0908 为 1W/1D/10L。Tschinkel 后作 `oss-tschinkel-95-5` 为 3W/1D/8L、`oss-tschinkel-93-8` 为 5W/1D/6L。这是小样本筛查，不给这些对手排总体实力座次，也不代表击败对应队伍的线上私有策略。
- 身份补充：保留 `cluster_identity.py/json`。0909 / seven-turn / tetsutani-market-smart 整局动作指纹不同；survey 对应的 24 局 King 现金全部相同、对手现金全部不同。seven-turn 的 `router_parent.py` 与 0909 的 `main.py` 相同；seven-turn 与 tetsutani-market-smart 共用另一份 `actions.json`。原预注册仅列 seed 0 对 PASS，后来六个对手之间 30 局 seed 0 互打标为 `UNREGISTERED_POSTHOC` 身份补充：不计入 432 局、不用于 Wilson 排名或晋级，不补写原预注册。原身份文件没有内置运行时间；其文件哈希与结项审计时间另记在 `decision.json`。
- 身份探针中，上述三者互打现金差为 2 / 5 / 7；aurax7 对 King 的中位优势更大，却在 seed 0 互打输给 0909。只能说明“对 King 分差”不能代替两者直接对局，不能由此给簇内排座次。源码家族解释继续引用 `replay_catalog/references/oss-families.json` 与 `docs/OPEN_SOURCE_COMPARISON.md`，不因共享部分文件而合并许可证。
- 验证：竞技场、货架、逐局聚类的既有聚焦测试 28 passed；货架默认 audit 通过。包含本地提取物的完整 audit 仅报上述两份计划内缺失源码，已参赛文件无哈希漂移。生产根文件与 `4831594` 一致。
- 决策：`DECIDED_ACCEPT_DIAGNOSTIC`；交付固定样本结果和已有候选名单，停止。`UNVERIFIED` 只作对手，不进入生产或夹具；本卡未开展许可证审查。种子 `4400–4411` 已决且不重用，后续块从 `4412` 起，未新分配。
- 后续：`STOP_AND_REPORT`，没有 `PLAN_READY`。自主离线生成动作表是值得讨论的方向，但公开动作表不公开其完整生成方法，更多表也不自动证明收益；C++ 是执行载体。磁带工厂和去重后夜间互打均待操作者点名，必须另从最新 fetched `origin/main` 新开分支，本卡不启动。
- 证据：`src/agent/experiments/results/king_shelf_arena/{decision.json,survey.json,survey_games.jsonl,plan.json,cluster_identity.json,cluster_identity.py}`。归档标签 `archive/win/king-shelf-arena` 标识结项源码。



<!-- END ORIGINAL eh-069 -->

<a id="eh-070"></a>
<!-- BEGIN ORIGINAL eh-070 -->
## 2026-09-14 OSS source screen and V39 module closeout

- Branch `exp/win/oss-v41-composition`, base `8a97e70`. Historical stages were named
  `CARD-OSS-V41-COMPOSITION` (whole-source screen) and `CARD-OSS-V39-MODULE-COMPOSITION`
  (module transplant). This two-card branch and missing independently frozen V39
  preregistration are recorded as execution deviations, not retroactively repaired.
- Source screen: 144 complete games on 5000–5007, V39/V41/aurax_v5 each 48W/0D/0L;
  source cash statistics favour V39 descriptively. The production control required
  by the preregistered strict-advantage gate is absent from the complete panel.
  Interrupted broad-screen rows remain separate and cannot fill that gate.
- Module screen: 240 games on 5100–5107, both seats, Tschinkel/Two Coins/Herd-Safe.
  A/C/D each 48W/0D/0L; B/E each 18W/0D/30L. Raw unique keys and summary arithmetic
  were checked exactly. The original rejection is retained only in status history;
  the current status is invalidated because assembly and telemetry were insufficient.
- Closeout static audit found B omits r124, and B/E duplicate parent wrappers due
  to overbroad opening extraction. Correct-module effects are inconclusive. C/D
  equality is terminal reward/outcome equality, not action or trigger equality;
  swallowed error and illegal-action telemetry were not collected. No original
  game or assembled artifact was overwritten. Original hashes and findings are
  in `src/agent/experiments/results/oss_v41_composition/closeout_audit.json`.
- Engineering fixes bound opening replacement, append the missing B module,
  reject output overwrite, skip missing local OSS in default tests, and prevent
  failed ingest refreshes from probing stale extracted code. Corrected candidates
  were compiled in memory only; no new rollout or holdout access followed.
- Stop: `STOP_AND_REPORT`, no PLAN_READY. The next bottleneck is trusted module
  identity/telemetry, not a larger search. Current production bytes are unchanged.
  Actual V41 upload 56227059 is separate historical ledger maintenance in SUBMISSIONS.


<!-- END ORIGINAL eh-070 -->

<a id="eh-071"></a>
<!-- BEGIN ORIGINAL eh-071 -->
## 2026-09-15 CARD-OSS-LATE-REFRESH

- **状态**：`DECIDED_NO_UPLOAD` / `STOP_AND_REPORT`。本卡是
  `PRODUCTION_CANDIDATE`，但三锚只负责增量定位，不直接授权确认或上传。
  本次未修改根 `main.py`、`actions.json` 或 `LICENSE.txt`，未读取
  validation/holdout，未启动后续天梯或缝合实验。
- **抓取与入库**：使用带竞赛过滤的
  `kaggle kernels list --competition kaggriculture --search kaggriculture`
  发现来源，并以 `oss-captures-2026-09-15-late.json` 登记 14 个来源。
  静态提取后 5 个来源有 agent 结果；其中两个行为指纹与已登记 V43
  同组，1 个源码在第 696 行语法错误，最终只有
  `market_momentum` 与 `fields_of_fortune` 进入三锚。notebook 未执行；
  原始来源、捕获时间、命令、源码哈希和 probe 状态均保留在 catalog。
- **预注册与样本**：使用 seeds `5356–5363`，每个候选分别对
  `ahmed_v42`（high）、`lynn_v4`（middle）和 `shop0913`（weak），
  双座位共 48 局/候选、96 局合计；实际并发为 2。所有局均 `DONE`，
  0 crash，面板存在负局，故为 `RESOLVED`，不是
  `SATURATED_NO_RESOLUTION`。
- **结果**：
  `market_momentum` 对 high/middle/weak 分别为 `0W/16L`、
  `0W/16L`、`2W/14L`；`fields_of_fortune` 对三个锚均为
  `0W/16L`。两者均定位为 `BELOW_WEAK_ANCHOR`。弱锚的两场胜利
  不足以抵消对高锚和中锚的全败，不能据此进入完整天梯、机制缝合或上传。
- **机制账本**：`market_momentum` 记录为压缩路线库、多级商店前缀
  路由和 terminal sweep，当前归类为 `action_sequence`；`fields_of_fortune`
  记录为状态驱动目标分配、每日物流规划和动态市场订单，当前归类为
  `state_function`，但尚不可消融。两个条目都保留作者归因与静态观察，
  未把作者自述写成已证实机制。
- **证据**：
  `replay_catalog/references/oss-captures-2026-09-15-late.json`；
  `src/agent/experiments/results/oss_late_refresh/anchor_triage.jsonl`；
  `src/agent/experiments/results/oss_late_refresh/anchor_triage_summary.json`；
  `replay_catalog/references/oss-mechanism-inventory.json`。
- **后续边界**：本卡不产生可上传候选，也不产生可缝合机制。
  新版本若再次出现，必须重新捕获并核对源码哈希；不得沿用本卡低位
  结果作永久性机制否定。


<!-- END ORIGINAL eh-071 -->

<a id="eh-073"></a>
<!-- BEGIN ORIGINAL eh-073 -->
## 2026-09-20 CARD-OSS-20260920-V49-SCREEN

 - **范围**：从 2026-09-20 目录快照中识别 4 个新来源，完成拉取、源码解码、seed-0 探针、主源码/行为摘要去重，并对唯一两个可运行行为族与 V49 做 8-seed 双座位筛选。
 - **去重**：`haideptry/countering-the-big-3-meta` 与 `laveshjadon/kagriculture-winning-notebook` 的解码 `main.py` SHA `bd5edbf3...6161da0e` 和 seed-0 行为摘要相同；只运行一次。`destbreso/every-community-agent-one-arena` 是 arena/数据分析 notebook，无可上传 agent。
 - **结果**：Peak Farm `6W/0D/2L`、Countering 行为族 `5W/0D/3L`；均 0 crash，均为 `INCONCLUSIVE`，没有候选通过 V49 严格优胜门。本轮无上传、无 production 修改。
 - **方法收割**：记录 zero-idle wheat micro-cycle、day-11 sheep commitment、公共库存差分抢售、反 22-wheat shock 现金策略、二级作物分散，以及按行为族去重和共同世界 arena 设计。`NO_UPLOAD` 不等于 `NO_INSIGHT`。
 - **证据与边界**：捕获索引为 `replay_catalog/references/oss-captures-2026-09-20-latest.json`，决定为 `src/agent/experiments/results/oss_20260920_v49_screen/decision.json`；来源许可证仍 `UNVERIFIED`，notebook 自报结果未独立复现。

<!-- END ORIGINAL eh-073 -->

<a id="rs-020"></a>
<!-- BEGIN ORIGINAL rs-020 -->
## 当前研究卡状态（2026-09-19，OSS V49 refresh and method harvest）

`CARD-OSS-20260919-V49-SCREEN` 已完成公开代码刷新、入库去重、V46
快速筛选与确认。Ahmed V49 的解码源码 SHA-256 为
`7d5777978465a2dd18b85fbef9d354d3cc9e008c279630e7655e5a517058b960`，
不是 V46/V47/V48 的同一源码或 seed-0 行为摘要。对 source-locked V46
（线上 latest-two 强对照 `56289850`）在 seeds `5–20`、双座位共 32 局为
`16W/0D/0L`，Wilson seed-cluster 下界 `0.8064`，0 crash；V49 已于
**2026-09-19T01:07:14.877000+00:00 UTC** 作为 challenger 上传为
`56344682`，当前状态 `PENDING`。这证明候选通过本地 promotion gate，
不证明线上 publicScore 已收敛或 V49 机制的独立因果价值。

Tetsutani `demand-preserving-turn-sale-timing` 也是独立源码，在 seeds
`1–16` 对 V46 为 `16W/0D/0L`、Wilson 下界 `0.8064`，本轮不重复上传；
保留为独立方法候选。Thomas 方案为 `4W/0D/1L`，不晋级。Alperen
`first-in-line-stock-into-income` 已抓取但没有可运行 agent 提取，登记为
`NO_AGENT_EXTRACTED`，不能当作弱方案结论。

博弈论 notebook 整包在 seed-0 对 V46 为 `1W/1D`，不构成晋级，但方法信号
保留：它正确抓住了共享市场、订单交错、shed overflow 和有限规划的研究对象；
“SELL 全部前置严格支配”只能作为带固定可行订单多重集、库存、价格和槽位约束的
窄合同假设，不能当全局定理。账本已登记可证伪预测：在该窄合同内用引擎微状态
验证 SELL-before-BUY_PRODUCT 不降低终局现金，合同外主动寻找反例。


<!-- END ORIGINAL rs-020 -->

<a id="rs-025"></a>
<!-- BEGIN ORIGINAL rs-025 -->
## 当前研究卡状态（2026-09-18，OSS method-preserving rescan）

`CARD-OSS-METHOD-RESCAN-20260918` 已完成当前公开代码的 promotion screen 与 method
harvest 双轨扫描，结论为 `DECIDED_NO_UPLOAD_METHODS_RECORDED`。本轮没有上传。

新增扫描项包括 `lynnsakurai/farming-score-v2-a-better-approach`、
`anhadmahajan06/kaggriculture-autonomous-ai-farming-agent`、
`alperen5252525/kaggriculture-before-dawn-stock-cash-sales` 和
`sunil123kumar/kaggriculture-v8`。Lynn 在 seed-0 双座位对 V46 为 1W/1L、0 crash，
只能判定为 `INCONCLUSIVE`；Anhad 为 0W/2L、0 crash，关闭上传路径。Sunil 的解码载荷
与已筛过的 Ahmed V48 相同，关闭上传路径但保留“死订单槽清理/重复 SELL 合并”的方法信号。

Alperen 的 notebook 原先被标为 `no_agent_extracted`，复核发现是提取器漏掉了
`SOURCE_B85 -> gzip -> main.py`。现已加入通用的显式编码源码提取路径，恢复源码 SHA-256
`87142c0e6576d5ca40935a6e51d28818766e424f7173da2f50b558dbe4843b39`；seed-0 双座位对 V46
为 `2W/0L`、0 crash。该结果只是便宜定位信号，尚未满足确认门，也不能替代作者自述的
`78W/2L/0T`（仍为 `UNVERIFIED_CLAIM`）。因此 Alperen 从“提取失败”升级为“待确认候选”，
但本轮仍不上传。Lynn 的市场微观结构、终局规划与恢复层，以及 Anhad 的自主策略，均作为
方法假设记录，不把整包弱结果外推为方法必然无效。

完整证据见 `replay_catalog/references/oss-captures-2026-09-18-method-rescan.json` 和
`src/agent/experiments/results/oss_method_rescan_20260918/decision.json`。


<!-- END ORIGINAL rs-025 -->

<a id="rs-026"></a>
<!-- BEGIN ORIGINAL rs-026 -->
## 当前研究卡状态（2026-09-18，OSS dependency false-negative audit）

`CARD-OSS-DEPENDENCY-AUDIT-20260918` 已完成对既往 `no_agent_extracted` / `CRASH`
开源捕获的依赖复查，状态为 `DECIDED_ACCEPT_DIAGNOSTIC_NO_UPLOAD`。本轮没有上传。

结论：此前确实还有一条类似 mzcao7 的误判：`premaananda108/rule-agent-ecobot-v7-arena-analytics`
notebook 本身未提取到 agent，但其 attached Dataset `premaananda108/kaggricult-eco7lite`
包含多文件 agent `bots/eco7Lite/main.py`。修复 `tools/isolated_file_agent.py` 的真实模块加载后，
EcoBot v7 可运行；seed 0 双座位对 V46 为 0W/0D/2L，0 crash，因此不进入 release gate。
其他带 Dataset 的 `no_agent_extracted` 条目经复查更像分析/遥测/可视化资产，不是漏掉的提交包。
证据见 `src/agent/experiments/results/oss_dependency_audit_20260918/decision.json`。


<!-- END ORIGINAL rs-026 -->

<a id="rs-027"></a>
<!-- BEGIN ORIGINAL rs-027 -->
## 当前研究卡状态（2026-09-18，latest OSS refresh vs V46）

`CARD-OSS-20260918-LATEST-V46-SCREEN` 已完成最新公开代码刷新、入库去重和 V46
准入筛选，状态为 `DECIDED_NO_UPLOAD_NO_CANDIDATE_BEATS_V46`。本轮没有上传。

新增/更新来源：`mzcao7/kaggriculture-2476-8-peak-lightgbm-xgboost`、
`yeshawang/kaggriculture-agent-evolution-public-notebook`、`degnonguidi/best-agent-ranking`
和 `georgymamarin/kaggriculture-what-2600-farms-do-differently`。`degnonguidi` decoded
`main.py` SHA 与上一轮已筛的 Ahmed V48 相同；`yeshawang` 与上一轮 Evgen 相同；`georgymamarin`
未提取到 loadable agent。`mzcao7` 的 notebook-only 提取缺少 Kaggle Dataset 资产
（`router_base.py` / `ensemble.json` / `actions.json` 等），因此 isolated seed-0 fingerprint
出现 `RuntimeError isolated agent pipe failed`。随后抓取公开 Dataset
`mzcao7/kaggriculture-lightgbm-xgboost-agent` 后，完整资产版可运行，但 seed 0 双座位对 V46
为 0W/0D/2L，不进入 release gate。它没有上传价值，但其 late-game route selector 结构已记录为
`MODELING.md §D.3` 的方法线索。
证据见 `replay_catalog/references/oss-captures-2026-09-18-latest.json` 和
`src/agent/experiments/results/oss_20260918_latest_v46_screen/decision.json`。


<!-- END ORIGINAL rs-027 -->

<a id="rs-029"></a>
<!-- BEGIN ORIGINAL rs-029 -->
## 当前研究卡状态（2026-09-18，OSS V46 successor screen）

`CARD-OSS-20260918-V46-SCREEN` 已完成最新公开代码刷新、入库去重和 source-locked V46
直接筛选，状态为 `DECIDED_NO_UPLOAD_NO_CANDIDATE_BEATS_V46`。本轮没有上传。

Kaggle code 列表使用 `--search kaggriculture` / `dateRun`。本轮 12 个来源写入
`replay_catalog/references/oss-captures-2026-09-18.json`，其中 7 个提取到 loadable
agent：Ahmed V48、Ahmed V47、Salem 2900、Aurax7 v7、Evgen、Anhad、Lynn v2。
Xman auto top1、tetsutani shop-aware、Alperen earlier-sales、Chaimaa competition 和 haodou
notebook 未提取到 loadable agent 或更像分析/方法 notebook。

由于 V46-family 代码已证实受 Python hash/order 和模块级状态影响，本轮 H2H 使用
`tools/oss_reload_h2h.py`：固定 `PYTHONHASHSEED=0`，并对 `IsolatedFileAgent` 使用
`reload_on_reset=True`。4-seed smoke 对 V46：V48/V47/Evgen 均 `0W/4D/0L` seed clusters；
Salem 2900 为 `0W/0D/4L`；Aurax7 v7、Anhad、Lynn v2 均为 `1W/0D/3L`。考虑 V47/V48
是同作者后继，又各自扩到 16 个新 seed：V48 vs V46 `6404–6419` 为 `0W/16D/0L`
seed clusters，game 层 `3W/26D/3L`；V47 vs V46 `6420–6435` 同为 `0W/16D/0L`
seed clusters，game 层 `3W/26D/3L`。两者都没有严格优于 V46，上传门未触发。

完整结果见 `src/agent/experiments/results/oss_20260918_v46_screen/decision.json`。


<!-- END ORIGINAL rs-029 -->

<a id="rs-042"></a>
<!-- BEGIN ORIGINAL rs-042 -->
## 当前研究卡状态（2026-09-17，Ahmed V46 isolated OSS challenger）

`CARD-OSS-V46-ISOLATED` 已完成 2026-09-17 最新公开代码刷新、入库去重、对 Pipe7
repaired 的直接闭环筛选、发布检查并上传，状态为 `UPLOADED_WAITING_PUBLIC`，class 事后登记为
`PRODUCTION_CANDIDATE`。本卡由操作者明确要求“线上有新代码则入库去重，能打赢 pipe-7 就上线”
触发；执行时无独立 `PLAN_READY`，因此 seed 与结论必须按本节和
`src/agent/experiments/results/oss_20260917_pipe7_screen/decision.json` 的 caveat 阅读。

Kaggle code 列表使用 `--search kaggriculture` / `dateRun` 抓取到 2026-09-17 最新批次。
`sunil123kumar/kaggriculture-wheat-microstructure` 与
`uninhibitedscholar/kaggriculture-pipe-7-market-microstructure` decoded `main.py` SHA-256
同为 Pipe7 原始不可运行 payload `3ee672a4...0d64a3`，判为 Pipe7 clone；`aasim2003`
可加载但 smoke 对 Pipe7 为 `0W/0D/4L` seed clusters；Nathan Pipe-8 原始提取仍在 line 696
`SyntaxError`；`jaxa623`、`seyitkaangunes` 和 beyond-48 notebook 未提取到 loadable agent。

唯一过门候选为
`ahmedberatozer/kaggriculture-v46-first-turn-microstructure-and-s`，decoded `main.py`
SHA-256 `735c3703...acedb6`，capture 见
`replay_catalog/references/oss-captures-2026-09-17.json`，license 仍 `UNVERIFIED`。
快速 smoke `6064–6067` 对 Pipe7 为 `4W/0D/0L` seed clusters；fresh promotion H2H
`6068–6083`、双座位、控制为 Pipe7 repaired `56280528`，结果为 `16W/0D/0L`
seed clusters、`32W/0D/0L` games、Wilson95 下界 `0.806`、0 crash。

发布检查：package `dist/sub-v46-isolated.tar.gz`，canonical v3
`4ea7b77354b051462534fd488d952b86e93502645a6341e272024d84c0915275`；
empty-dir seed-0 PASS fingerprint `2d397e9a531bf95f7be6aa084561c3c0ade20d4ce0bab0592f7666cc3065c72d`；
`boundary_scan` OK；root `smoke720` OK；`run_episode` seed `6068` 对 Pipe7 为
`DONE/DONE` 且 `101461` vs `101037`；全量 pytest `926 passed, 93 deselected`；
`submission_guard` allowed。过程中修正了
`pipe7_r95_r97_event_attribution.json` 中 Pipe7 parent `raw_sha256` 的记录错误，使其与当前
tracked source 和 canonical SHA 一致；对应契约测试 `7 passed`。

上传：`56289850`，上传时间 **2026-09-17T00:23:26.957000+00:00**。Kaggle CLI
`submissions --csv` 于 **2026-09-17T01:12:16.1088270Z** 显示 latest-two 为
`{56289850, 56280528}`、今日剩余 4 次提交，V46 已 `COMPLETE` 且 publicScore `1675.5`；
同拍 Pipe7 `56280528` 为 `2690.1`。这是未收敛动态公开榜观察，不是机制证明，
也不是 V46 线上强弱结论；不得用它提前判定 V46 弱于 Pipe7，或停止 V46 观察。
同时，V46-vs-Pipe7 本地 H2H 也不能替代当前发布硬门或证明单个 V46 机制的因果价值。
后续自研候选仍必须直接过当前有效 promotion control，并按新的预注册重新验证。
复查：Kaggle CLI 于 **2026-09-17T02:29:45.328586+00:00** 显示 V46 `56289850`
publicScore 已变为 `2687.9`、Pipe7 `56280528` 为 `2696.7`，latest-two 不变、今日剩余 4。
这直接说明 01:12Z 的 V46 低分不能作为收敛、失败或停止观察依据；02:29Z 仍只是动态公开观察，
不能替代最终收敛判断或发布门禁。证据见
`replay_catalog/references/submissions-2026-09-17T0229Z.json`。
Replay 复核：`tools/sync_submission_replays.py 56289850` 于本轮同步当前 API 窗口，
`tools/replay_catalog.py audit replay_catalog/submissions/56289850.json --raw-root replay/submissions/56289850/episodes`
通过，catalog 最初覆盖 38 局（37 public + 1 validation self-play）。公开窗口为 `31W/1D/5L`、
win rate `0.838`、我方 mean/median reward `107035/103447`、margin mean/median `14938/3092`、
最差 margin `-710`；5 场败局 margin 分别为 `-166/-57/-112/-710/-83`。后续增量同步于
**2026-09-17T02:56Z** 将 catalog 扩为 45 局（44 public + 1 validation），公开窗口
`35W/1D/8L`，新增三场败局 `-68/-615/-482`，最差 margin 仍为 `-710`。这支持
`READY_FOR_REVIEW_NOT_CONVERGENCE`：足以推翻“01:12Z 低分失败”的解释，但仍不是最终收敛、
官方排名或自研机制因果证明。


<!-- END ORIGINAL rs-042 -->

<a id="rs-056"></a>
<!-- BEGIN ORIGINAL rs-056 -->
## 当前研究卡状态（2026-09-16，OSS Pipe7 repaired challenger）

`CARD-OSS-PIPE7-REPAIRED-ISOLATED` 已完成最新公开代码刷新、去重、V45 直接
H2H、发布检查并上传，状态为 `UPLOADED_WAITING_PUBLIC`，class 事后登记为
`PRODUCTION_CANDIDATE`。本卡由操作者明确要求“线上有新开源代码则入库去重，能打赢
V45 就上线”触发；执行时无独立 `PLAN_READY`，因此所有 seed 与结论必须按本节和
`src/agent/experiments/results/oss_late_v45_screen/decision.json` 的 caveat 阅读。

Kaggle code 列表使用 `--search kaggriculture` / `dateRun`。V45 后的新来源中，
`flexonafft/kaggriculture-multi-route-farming-agent`、
`ayodejiibrahimlateef/kaggriculture-cloning-v45-open-78-experiment`、
`kunaldesale2408/kaggriculture-2026-v1` 与 Ahmed V45 的 decoded `main.py`
SHA-256 同为 `2536d41e...f210d94`，判为 V45 克隆；`evgendvorkin/kaggriculture`
源码不同，但 2 个 seed 双座位对 V45 为 `0W/2D/0L` clusters；
`hesoponyo/pure-rl-agent-bc-ppo-self-play` 单 seed smoke 超出 intake 时间预算后中断。

唯一显示增益的新增包来自
`xuanzhang001/kaggriculture-pipe7-public-top1` 与
`nathanjacob/kaggriculture-pipe-7-wheat-microstructure`，二者 decoded `main.py`
SHA-256 相同：`3ee672a4...0d64a3`。原始提取文件不可运行：第 696 行因反斜杠续行后
空行触发 `SyntaxError: expected ':'`。本卡只做一处机械修复：删除该续行空行，
得到 tracked repaired source
`src/agent/experiments/results/oss_late_v45_screen/pipe7_repaired_main.py`，
SHA-256 `5f558cd3...8b95d0`。因此该候选是 **repaired-source reproduction**，
不是 byte-exact upstream capture；license 仍 `UNVERIFIED`。

注意一次执行偏差：初始 smoke/confirmation 误用了 V45 commitment-finance 已封存的
`5522–5532` 区间，已标为 `CONTAMINATED_DO_NOT_USE_FOR_AUTHORIZATION`，不得作为上传门。
真正授权来自 fresh promotion H2H：seeds `5554–5569`、双座位、控制为在槽最强 V45
`56266203`，结果为 `15W/1D/0L` seed clusters、`31W/0D/1L` games、
Wilson95 下界 `0.759`、0 crash。seed `5566` 双座位一胜一负，因此按 seed 聚类为平。

发布检查：package `dist/sub-pipe7-repaired-isolated.tar.gz`，canonical v3
`37fed1c1b83d1f9351fb0b7ff0202276f678d96696bfbf35d6631ecb4fcdb23a`；
empty-dir package smoke 选择 `agent/2`、无外部模块、step-0 非空；`boundary_scan`
OK；root `smoke720` OK；`run_episode` seed `5532` 对 V45 为 `DONE/DONE`
且 `120279` vs `120043`；全量 pytest `794 passed, 93 deselected`；
`submission_guard` allowed，fresh behavior fingerprint
`ac809203026a28eb6ee1e2ab9aae33c94ee4c8ff9fa3fae6e9f2c81dd2886cbf`。

对后续自研的可迁移结论必须保持边界：忽略空白和行尾空格后，Pipe7 与 V45 的已定位行为
差分只有开局往返量 `_OPEN_UNITS: 70 → 5`。因此 fresh H2H 证明的是该近镜像比较中固定
`Q=5` 显著优于 `Q=70`，说明开局市场事务是高杠杆脆弱点；它不证明 `Q=5` 对异构 field
普遍最优，也不证明 Pipe7 有新架构。后续不得把固定 Q 网格当作自研主线。更有价值的可证伪
问题是：以 Pipe7 为冻结父包，是否能只使用当时可观察状态，在明确的市场情境选择结构动作，
同时用精确自子模型/支配证书保护库存、shed、worker 入库前缀和 parent continuation，再在
族外活对手上取得独立严格增益。共享价格、对手隐藏订单及整局耦合不在证书覆盖范围内，仍须
闭环验证。

操作者已把 Pipe7 指定为下一次上传的硬晋级考官。每张后续 `PRODUCTION_CANDIDATE` 仍须分列
`mechanism_control` 与 `promotion_control`；上传前必须核验 Pipe7 repaired source SHA-256
`5f558cd3...8b95d0`、canonical-v3 package SHA-256 `37fed1c1...db23a` 和行为指纹
`ac809203...86cbf`，并直接通过对 Pipe7 的严格配对门。若届时最强可恢复在槽包强于或不同于
Pipe7，则两者都要过，不能用 Pipe7 替代动态最强包。该要求不把 Pipe7 转化为自研成果。

上传：`56280528`，上传时间 **2026-09-16T14:13:57.300000+00:00**，
Kaggle CLI 上传后状态 `PENDING`，latest-two 为 `{56280528, 56277621}`，
今日剩余 2 次提交。V45 `56266203` 已被挤出 latest-two；这正是本卡最大的线上风险，
因此至少等到 **2026-09-16T16:13:57.300000+00:00** 且有足够 public episodes 后再
判断，不按 PENDING 或早期 publicScore 轮换。

<!-- END ORIGINAL rs-056 -->

<a id="rs-063"></a>
<!-- BEGIN ORIGINAL rs-063 -->
## 当前研究卡状态（2026-09-16，V45）

`CARD-OSS-V45-REPRODUCTION` 已完成预注册验证并上传，状态为
`UPLOADED_WAITING_PUBLIC` / `WAITING_FOR_CONVERGENCE`，class 为
`PRODUCTION_CANDIDATE`。捕获来源为
`ahmedberatozer/kaggriculture-v45-first-turn-wheat-round-trip`，解码源码
SHA-256 为 `2536d41ed5a00c75204b6350f1c76c54259c774cb065ba2a3a0072eedf210d94`，
固定 seed-0 探针为 `DONE` / `204781.0`。该探针只用于身份和可运行性检查。

V45 相对 V44 的直接闭环验证使用双座位、16 个独立 seed：
train `5404–5411` 为 `8W/0D/0L` seed clusters，confirmation `5412–5419`
为 `8W/0D/0L` seed clusters、`16W/0D/0L` games，Wilson 95% 下界
`0.676`，0 crash。V45 的隔离包通过空目录 smoke、包结构审计、
`boundary_scan`、`smoke720`、`run_episode` 和全量测试
`753 passed, 93 deselected`；`submission_guard` 允许其作为新 challenger。

V45 于 **2026-09-16T01:27:43.820000+00:00** 上传为 `56266203`。CLI 在
**2026-09-16T01:46:58.6976309Z** 观测其状态为 `COMPLETE`、publicScore
`873.8`；后续 CLI 在 **2026-09-16T08:36:33+00:00** 观测 publicScore
`2720.5`，latest-two 为 `{56266203, 56258575}`。这些都是动态公开榜观察，
必须带时间戳引用；早期低分不得称为 V45 收敛分数、最终强弱或停止观察依据。
包 canonical v3 为
`c6cd3dd6fcd4736847caa3792e648ae04414c72ffb3ada4a201dfa0d56a7c1a1`，
行为指纹为 `73f9d929a786a414daa962c2f5d95cbc35f751ccbcf38c3799913b2d6bf47770`。
当前只记录线上观察，不据动态分数轮换，也不命名 incumbent。

静态差异中作者明确标注新增 `EXP284` first-turn WHEAT round trip。
机制账本已将其登记为 `action_sequence`，但 V45 整包的闭环胜负不能证明
`EXP284` 的单独因果价值；尚未进行该机制消融。V45 confirmation 是
8 个 seed clusters / 16 mirrored games；16 seed clusters / 32 games 是
train+confirmation 合并口径。


<!-- END ORIGINAL rs-063 -->

<a id="rs-064"></a>
<!-- BEGIN ORIGINAL rs-064 -->
## 当前研究卡状态（2026-09-15，V44）

`CARD-OSS-V44-REPRODUCTION` 已完成并上传，状态为
`UPLOADED_WAITING_PUBLIC` / `WAITING_FOR_CONVERGENCE`，class 为
`PRODUCTION_CANDIDATE`。它承接 Ahmed V44 的直接来源捕获：
`ahmedberatozer/kaggriculture-v44-winning-the-same-turn-sale-race`。
V44 的源码 SHA-256 为 `797d9bca...10264e2f`，seed-0 探针为
`DONE` / `204781.0`，但探针只作身份检查，不能替代闭环比较。

本卡的观察是 V44 新增 `EXP283` 同回合销售竞争保护：在检测到路线和
销售前缀形成抢售时，将 `_R37` 销售保留窗口从 8 延长到 24。假设该
状态条件在闭环中可触发且改善胜负，而非只改善终局现金。三锚定位使用
新种子 `5364–5371`，对 V42、Lynn V4、shop0913 均为 `ABOVE`，但整体
仍是 `SATURATED_NO_RESOLUTION`，只作继续门，不作排序或上传授权。
确认段使用 `5372–5387`：V44 对 V43 为 `16W/0D/0L` seed clusters、
`32W/0D/0L` games，Wilson lower `0.806`；对 V42 同为
`16W/0D/0L` seed clusters、`32W/0D/0L` games，Wilson lower `0.806`；
0 crash。`5388–5403` 保持封存未读。

证据 caveat：预注册文件的 `registered_at` 为
**2026-09-15T16:10:00+00:00**，晚于 `decided_at`
**2026-09-15T16:06:57.149302+00:00** 与上传时间
**2026-09-15T16:07:13.717000+00:00**；因此不能用该时间戳证明“先预注册
后运行”。此外，预注册确认文字写的是 V42 加两个独立参考对手，实际确认记录为
V43 与 V42；独立参考只出现在三锚 continuation screen。该上传决策因此应表述为：
同族直接 H2H package gate + 发布验证支持 challenger 上传，但不证明 `_EXP283`
的独立因果价值。

发布验证通过：`753 passed, 93 deselected`，JSON 解析 552 个文件 OK，
机制账本校验 OK，`boundary_scan` OK，`smoke720` OK，`run_episode`
seed `5399` 为 `DONE/DONE`，production package check OK，V44 隔离包
smoke OK，`submission_guard` allowed。V44 上传为 `56258575`，上传时间
**2026-09-15T16:07:13.717000+00:00**，同刻 `PENDING`。至少
**2026-09-15T18:07:13.717000+00:00** 后再观察，不按早期分数轮换。
CLI 在 **2026-09-16T08:36:33+00:00** 观测其状态为 `COMPLETE`、
publicScore `2680.7`，latest-two 为 `{56266203, 56258575}`。
包级结果不证明 `_EXP283` 的因果价值；机制账本中保留为可复核候选。


<!-- END ORIGINAL rs-064 -->

<a id="rs-074"></a>
<!-- BEGIN ORIGINAL rs-074 -->
## 当前研究卡状态（2026-09-20，OSS refresh vs V49）

`CARD-OSS-20260920-V49-SCREEN` 已完成公开代码刷新、入库去重、方法收割与 V49 快速筛选；原始筛选决策为 `DECIDED_NO_UPLOAD_NO_CANDIDATE_BEATS_V49`。随后操作者指出当前 8/16/24 seed 门禁低功效，可能无法检出小效应，并明确要求上传 Peak Farm 与 Countering Big 3 观察线上后效；这两次上传是 `operator override / observation challenger`，不是严格 promotion gate 通过。本轮目录快照捕获于 `2026-09-20T03:35:57Z`，四个相对前一拍的新来源于 `2026-09-20T03:37:11Z`–`03:37:37Z` 拉取；完整捕获索引见 `replay_catalog/references/oss-captures-2026-09-20-latest.json`。引擎固定为 `kaggle-environments==1.32.7`。

唯一两个可运行行为族各取 8 个独立 seed、双座位、0 crash，与 V49 解码源码 `7d577797...7058b960` 比较：`haideptry/the-2950-peak-farm` 为 `6W/0D/2L`，Wilson seed-cluster 95% 下界 `0.4093`；`haideptry/countering-the-big-3-meta` 为 `5W/0D/3L`，下界 `0.3057`。两者均为 `INCONCLUSIVE`，不是严格优胜者。操作者 override 后，Peak Farm 已上传为 `56380562`（`2026-09-20T04:38:43.027000+00:00`），Countering Big 3 已上传为 `56380573`（`2026-09-20T04:39:17.517000+00:00`），上传后 latest-two 为 `{56380573, 56380562}`，剩余 3 次提交。Peak Farm notebook 的“2950+ / +1045”及 Countering 的“100-game audit”均保留为作者自述或静态来源观察，未当作本地闭环证据。

`laveshjadon/kagriculture-winning-notebook` 与 Countering 解码后的 `main.py` SHA 和 seed-0 行为摘要完全相同，只保留一个行为族筛选；`destbreso/every-community-agent-one-arena` 没有可提取提交 agent，不能判弱，但登记为方法信号。其核心可迁移思想是：按实测行为族去重、双座位、共同商店世界、按遭遇频率加权，并明确小样本只是 harness smoke test，不是测量；完整矩阵和 C++ 加速引擎的具体数字仍未由本仓独立审计。

方法收割不等于 promotion：Peak Farm 提供“消除开局空闲的小麦微循环 + day-11 羊群承诺 + 公共库存差分驱动的抢售”；Countering 提供“针对 22-wheat opening 的现金保留、羊毛抢跑和番茄/甜瓜分散”。这些方法可进入后续机制假设，但本轮结果不足以证明其独立因果价值，也没有 `PLAN_READY` 卡。机器可读决定见 `src/agent/experiments/results/oss_20260920_v49_screen/decision.json`。

### 2026-09-20 OSS full-directory repair and V50 upload

操作者指出 `ahmedberatozer/kaggriculture-v50-early-yarn-commit` 已在 Kaggle code 页面存在但未进入本轮筛选。复查确认旧扫描把有限 `dateRun` 页和默认来源集误当完整目录：`tools/audit_open_source.py` 的默认 `SOURCES` 是种子列表，`kaggle kernels list` 又曾受页数和 Windows 控制台编码影响，不能证明“没有新代码”。已修为 `python tools/audit_open_source.py --discover`，使用 `--page-size 1000 --csv` 和 UTF-8 输出列出完整 competition directory；显式 `--source owner/slug` 不再被旧白名单阻断。今后任何“全量开源扫描”结论必须引用该完整目录快照或等价证据，不能引用有限页结果。

修复后从完整目录中补抓一批漏网来源。直接可运行并完成 V49 快速闭环者：

| 来源 | 本地筛选 vs V49 | 决策 |
|---|---|---|
| `ahmedberatozer/kaggriculture-v50-early-yarn-commit` | `8W/0D/0L` seed clusters；`16W/0D/0L` games；0 crash；Wilson lower `0.6756` | 上传 `56383801` |
| `aurax7/kaggriculture-shop-router-reactive-v6` | `0W/0D/8L`；0 crash | 明确退化，不上传 |
| `dmitriigluzdov/kaggriculture-a-smaller-market-shock` | `7W/0D/1L`；0 crash | `INCONCLUSIVE`，不上传 |
| `guruprasaathas111/kaggriculture-master-engine-v4` | `7W/0D/1L`；0 crash | `INCONCLUSIVE`，不上传 |

另有若干来源只登记方法或静态信号：`haideptry/demystifying-2900-meta-reflex-engine-and-bot` 可运行但 seed-0 与 Master Engine 类似，未优先扩筛；`alperen5252525/kaggriculture-market-rhythm-sale-policy`、`djamilabenchikh/graph-reinforcement-learning`、`haideptry/v46-vs-pipe-8-vs-jaxa-turn-1-microstructure-war`、`shiiin9/beat-v48-100-0-your-herd-is-decided-on-day-6` 等不是本轮直接上传候选，但保留方法收割入口。

V50 上传包 `dist/oss-v50-early-yarn-20260920.tar.gz`：源码 SHA-256 `044a2660...ac1e8a5`，tar SHA-256 `af7492a2...402a08e0`，canonical v3 `773795bf...1efb26a2`，fixed probe fingerprint `57d16ec0...02c1d908`。`tools/submission_guard.py` 判定 `allowed=true`，理由为 new challenger package and behavior fingerprint。已于 **2026-09-20T06:46:54.087000+00:00** 上传为 `56383801`，状态 `PENDING`，latest-two `{56383801, 56380573}`，剩余 2 次提交。至少等到 **2026-09-20T08:46:54.087000+00:00** 且有足够公开局后再判断；V50 整包胜利不证明 `v233x` 或 `weedlag` 的独立因果价值。

### 2026-09-20/21 OSS full-directory refresh and V53 upload

现查目录快照为 `.research/open_source/kernel_list_20260920T155723Z_live.csv`，共 100 条；相对上一拍发现 14 个新来源、9 个已有来源更新。抓取索引为 `.research/open_source/oss-captures-20260920-live.json`，引擎为 `kaggle-environments==1.32.7`。初始探针误用系统 Python，导致 4 个可运行来源显示缺少 `kaggle_environments`；改用仓库 `.venv` 后确认 V51、More Wheat、Demand-Preserving、MetaV4 均可运行，0 crash。V52/V53 先被静态提取器漏掉，随后仅解析 notebook 中的字面量 `SOURCE_BLOB`，按 `zlib + base85` 解码并校验源码 SHA，未执行 notebook。

V51 对 V50 为 `8W/0D/0L`、`16W/0D/0L`，Wilson lower `0.6756`；More Wheat、Demand-Preserving、MetaV4 均为 `7W/0D/1L`，记为 `INCONCLUSIVE`。静态恢复的 V52 SHA-256 为 `8c0f7d90...f7c24`，V53 为 `20fe549d...9d0e`；两者对 V50 均为 `8W/0D/0L`、0 crash，且 seed-0 fingerprint 相同。选最新 V53 作为候选；额外对 Peak Farm 为 `6W/0D/2L`，不宣称打赢所有已上传开源包。

V53 包 `dist/oss-v53-opening-signature-20260921.tar.gz` 的 canonical v3 为 `690e61d5...c3f5f`，fixed probe fingerprint `6696ddff...6cf73`。`submission_guard` 放行；查询工具的 `NO_PROXY=*` 路径上传超时且未产生 submission，随后使用不注入 `NO_PROXY=*` 的直接 Kaggle CLI 上传成功。submission `56401279` 于 **2026-09-20T16:33:42.113000+00:00** 创建，状态 `PENDING`，latest-two `{56401279, 56383801}`，剩余 1。至少等待至 **2026-09-20T18:33:42.113000+00:00** 且有足够公开局后再评价；该包是开源整包，不计入自研成果。

### 2026-09-20 策略模块装配管线

操作者要求把此前分散的 OSS 模块、自研低功效模块和方法类资产纳入一个可复用装配流程，而不是继续一次性硬缝。已新增机器可读注册表
`replay_catalog/references/strategy-module-registry.json` 和治理工具
`tools/strategy_module_assembly.py`。这条线的正式名称为**策略模块装配管线**；它不是 V39 专属，也不预设模块跨所有家族通用。V39 仅作为归因基准；当前默认产品化父包为 V50，因为它是现有本地证据中相对 V49 最强的整包父包。

初始注册表纳入的候选包括：terminal dominance certificate、OVERFLOW/SHEDROOM、h5 sale race、ORDERPRI2、front-run/race gate、anti wheat shock、funded opening、zero-idle wheat micro-cycle、day11 sheep/v233x、weedlag、CARROT2/HERD2/COWSWAP、macro_mix、market_priority、third_land_option、yarn selector、jitter residual，以及 method-suite、LightGBM/XGBoost、博弈论 order selector、局部 RL/learner ranker 等方法资产。已在 V50 中存在的 `funded_opening`、`day11_sheep_v233x`、`weedlag` 只登记为 parent capability，不重复装配。

当前可审计结论：

- **本地最强父包**：V50（artifact `ART-OSS-V50-EARLY-YARN-20260920`）。这是本地父包选择，不是公开分数收敛判断。
- **V50 静态能力审计**：`python tools/strategy_module_assembly.py audit-source --parent V50 ...` 发现 terminal dominance certificate、OVERFLOW/SHEDROOM day-end room guard、h5/EXP283 sale race、ORDERPRI2 sale-order frontload、front-run/race horizon、funded opening、day11 sheep/v233x 和 weedlag 均已在 V50 源码中有对应结构。它们改记为 `PRESENT_IN_PARENT`，不得重复装配。
- **组合池**：尚无外部模块达到 `RUNTIME_SAFE` 或 `NONREGRESSION`，因此还没有比 V50 更强的装配包。
- **anti wheat shock 归因收口**：对 Countering 与 V50 做 AST 归一化比较，`_r95_reserve`、`_r95_replenish`、`_r97_market_stock`、`_r97_delivery`、`_r97_budget`、`_r97_supply`、`_v9_carrot` 及其 V9 胡萝卜阈值完全一致。当前没有可独立接入 V50 的新增差异，因此将 `anti_wheat_shock` 标为 `BLOCKED_INTERFACE`：保留“现金保留/小麦冲击/胡萝卜与承诺层交互”的方法洞见，但不把整包标签包装成单模块，也不进入 H2H 或上传。证据见 `src/agent/experiments/results/strategy_module_assembly_20260920/anti_wheat_shock_interface_audit.json`。
- **下一步**：按更新后的 `python tools/strategy_module_assembly.py queue --parent V50` 输出做单模块安全筛选；当前真正还未测试的前排从 `zero_idle_wheat_microcycle`、`carrot2_herd2_cowswap` 开始，随后是若干低功效自研 selector。小样本只淘汰明显坏模块，低功效未分辨保留为 `INCONCLUSIVE_LOW_POWER`。
- **上传边界**：`compose-plan` 产物必须保持 `not_upload_authorizing=true`。只有后续候选通过单模块安全、组合消融、严格 paired gate、release 套件和 submission guard，才可能进入上线流程。


<!-- END ORIGINAL rs-074 -->

### 2026-09-22 OSS refresh: latest-two 胜出但保护集失败

本轮目录捕获索引为
`replay_catalog/references/oss-captures-2026-09-22-new.json`，共 29 个本次返回
条目；其中 6 个可运行，21 个 `no_agent_extracted`，2 个拉取失败。哈希和 seed-0
行为指纹在本批没有形成重复组。详细筛选结果和时间范围见
`replay_catalog/references/oss-refresh-2026-09-22-new.json`；DAG 已由
`python tools/build_oss_lineage_dag.py --capture replay_catalog/references/oss-captures-2026-09-22-new.json`
更新，新增 29 个 source 节点，无 upload 节点。

现查 latest-two 为 `pipe18` 与 `farmer-wheat`。新来源中只有
`aurax7/kaggriculture-shop-router-reactive-v7` 同时通过 16-seed 双座位直接筛选：
对 farmer-wheat 为 `15W/0D/1L`（Wilson 下界 `0.717`），对 pipe18 为
`16W/0D/0L`（Wilson 下界 `0.806`），全部 `DONE`。然而它对 V53、V50、Peak Farm、
Countering 和 Peak holdout 的异构保护筛选分别为 `0/8`、`0/8`、`1/8`、`1/8`、
`0/8` seed-cluster 胜，均无 crash但明确退化。结论是 matchup-specific，不能称
本地最强，未打包、未运行 submission guard、未上传、未创建 submission tag。

`harveyel/kaggriculture-v15-market-stack` 在 8-seed 初筛对两个 latest-two 均为
`7W/0D/1L`，但没有完成发布级保护证据，不能上传。其余四个可运行来源没有通过
当前筛选。此次保留的 method signal 是 reactive horizon、同回合 sale race、
front-loading、survival guard 和低 spread attack 的组合；整包结果不证明任一模块
的独立因果价值。21 个未提取来源仍保留为方法信号或待补资产，不作空壳结论。
