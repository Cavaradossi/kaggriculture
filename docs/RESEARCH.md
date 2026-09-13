# Kaggriculture Research Portfolio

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

## 1. 当前状态

2026-09-13 阶段收口（`CARD-PORTFOLIO-STAGE-RESET`，`STOP_AND_REPORT`）：近期 root-0909 的 route remap、孤立 feed、terminal fertilizer、sales-first、wheat top-up 等小修补没有形成可晋级的跨考官闭环改善；它们不再构成可继续搜索的旋钮族。**当前线上安全锚是 latest-two，不是根 0909**：Herd-Safe 2700 `56178485` 与 Two Coins `56176853`。上一次有界观察 `.research/competition-observer/latest.json` 的 `captured_at` **2026-09-13T02:01:38.899647Z** 只各抽到一局（2700 为 1L、Two Coins 为 1W），两者均 `WAITING_FOR_OBSERVATIONS`，不得据此轮换、宣称优劣或写成收敛。Herd-Safe 相对根 0909 的旧 file-mode 探针虽为 6/6（`src/agent/experiments/results/herdsafe_vs_root_probe.json`），但该反向结果只说明完整包值得作为参考，不证明任何组成部分，也不授权复制。Two Coins 的外部许可证结论仍为 UNVERIFIED，不能作为生产来源；但其已上传包的完整夹具现由 `main.py`、`actions.json` 哈希和 seed-0 行为指纹冻结，可作为 latest-two 的审计考官。

本阶段不再开 `PLAN_READY`。下一张生产卡的准入前提是：在 latest-two 的同一机制层找出一个可审计、可观察、能接回原日程的分歧，并给出跨至少两个独立考官的预注册闭环设计。每张卡结束先回答最大不确定性是否下降；连续两张未改善 latest-two-control 的闭环胜率后，必须再次 `STOP_AND_REPORT`，不得自动继续相邻旋钮。上传后的 challenger 至少满足 2 小时、完整对局量、约 8 场败局或预注册样本条件、无错误及 latest-two 安全检查前，一律 `WAITING_FOR_CONVERGENCE`。

latest-two 夹具审计随后确认：Two Coins 与 Herd-Safe 2700 的 `main.py`、`policy.py`、`router.py` 逐规范化字节相同，`actions.json` 解析值相同；唯一行为配置差为 `settings.json` 的 `sale_horizon: 2` 对 `3`。因此不得把 Herd-Safe 的差异归因于番茄、饲料、肥料、牲畜或订单重排——这些层已同时存在于两个包。此结论由 `tests/t0_contract/test_latest_two_fixture_integrity.py` 固定；它是代码血缘/行为身份事实，不是 horizon 3 相对 2 的新闭环价值证据。

已归档的 `CARD-OSS-SALE-WINDOW-H2H` 则给出该唯一差异的**同族诊断**价值证据：`captured_at` **2026-09-12T03:45:19Z / 03:48:40Z / 03:51:56Z**，隔离双座位 H2H 的 train、validation、holdout 三个互斥 8-seed 块中，Herd-Safe 2700（horizon 3）均相对 Two Coins（horizon 2）为 `8W/0D/0L`，Wilson 下界各为 `0.676`，零 crash；原始 JSONL 与预注册现存于 `src/agent/experiments/{prereg,results}/oss_sale_window_h2h/`。该卡 class 为 `DIAGNOSTIC`、明确禁止上传，故只解释为何 2700 已在 latest-two，**不**证明相对外部考官或线上场的提升，也不授权重跑 horizon 邻域。

2026-09-10：生产源码是根 `main.py` 的 shop-router-0909（侧车 `actions.json` + Apache `LICENSE.txt`）。被替换的买 30 King 冻结在 `tests/fixtures/opponents/king-buy30-sell25/main.py`。`CARD-OSS-0909-ISOLATED-ADOPT` 为 `DECIDED_ACCEPT`，挑战包已上传为 `56146840`。研究下一主方向是自研离线动作表（`CARD-OFFLINE-TAPE-FACTORY`，`DRAFT`），不是再调 King 外壳或开局买麦。2026-09-11 源码核验修正了公开包分类（同 13 盘库不是同策略），未改生产、未开工生成器、未上传。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`，
`captured_at` **2026-09-10T15:07:28Z**）：`56146840` shop-router-0909 PENDING；
`56120209` 买 16/留 0 **1250.5**。King restore `56114315` 已被挤出（操作者授权）。
上传时刻 `2026-09-10 15:07:24` UTC；满 2h 最早 **17:07:24Z**（北京 09-11 01:07）。
禁止按分钟轮换。单场公开败局不锁定该分上限：操作者观察（2026-09-10）`56114304` 早期输给 Kobe BRYANT 后靠后续胜局把分拉回。

种子 `3982–4205`、`4206–4397`、`4400–4411`、`4412–4603` 不重用。下一未用块从 `4604` 起。

`CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` 仍为 `DECIDED_REJECT`：开局买麦邻域关闭。
`CARD-KING-SHELF-ARENA` 仍为 `DECIDED_ACCEPT_DIAGNOSTIC`。

## 2. 路线组合看板

| 卡 | class | 状态 |
|---|---|---|
| `CARD-OPPONENT-SHELF` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-EVAL-GATE-PROD-CONTRACT` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` | `PRODUCTION_CANDIDATE` | `DECIDED_REJECT` |
| `CARD-KING-SHELF-ARENA` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OSS-0909-ISOLATED-ADOPT` | `PRODUCTION_CANDIDATE` | `DECIDED_ACCEPT` |
| `CARD-OFFLINE-TAPE-FACTORY` | `FOUNDATION` | `DRAFT` |

`STOP_AND_REPORT`（行为线）：买 32 / 留 5 相对买 30 未能在 Tschinkel + shop-router-0909 上过门。
对照仍为源码买 30。不得把买 32 / 留 5 写入生产。开局买麦邻域关闭。

竞技场完成了生产 King 的货架筛查。商店动作表路线在本样本上明显压过 King，Tschinkel
原版及同指纹行被 King 小幅击败；自己的买 32、买 16 夹具也能击败 King，因此不能把
“打赢 King”当族外晋级门。完整结果与身份补充见 `src/agent/experiments/results/king_shelf_arena/`。
`UNVERIFIED` 行仍只作对手；结果里的许可证审查名单不是采用许可，本卡不开展许可证审查。

`CARD-OSS-0909-ISOLATED-ADOPT` 已过闭环门、替换根包，并以上传 `56146840` 进入公开窗。研究下一主方向是自研离线动作表。公开 13 盘库被多份 notebook 共用，但同盘库不是同策略：有的只查表加修补，有的热路径另开经济 overlay 或终局搜索。没有找到能重建整季盘库的完整搜索流程。C++ 现在不是优先项；夜间互打只用于以后给商店磁带排座次，不产生策略。`CARD-OFFLINE-TAPE-FACTORY` 仍为 `DRAFT`：缺生成器、预算和第一张门禁，不能开工。开源 `actions.json` 不是训练集。新卡必须从最新 `origin/main` 新开分支，不在 `exp/win/oss-0909-isolated-adopt` 上续做。种子从 `4604` 起。

开源核血缘在 `replay_catalog/references/oss-families.json`，不是研究卡。2026-09-10 已追加 13 盘家族 `tape-shoprouter-first2shops144-plan648-13`，与 4 盘 shopforge 分行。现榜走路普查见
`top-tape-census-*.json`，引用须带 `captured_at`，禁止把名次写进本节当当前状态。
固定 seeds 0–7 是整理回归探针，不是未见样本，不用于 Wilson 推断或策略选择。

## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态特征选择市场订单。它不是统一最优规划器。
公开 notebook 的作者胜率不是公开 BT，也不是本卡指标。可加载 `main.py` 的身份探针是
seed 0 对 PASS 的动作指纹（字段 `g0_pass_digest`）。配对门禁为逐局现金 W/D/L（`>` / `=` / `<`，
无 margin 阈值），再按 seed 取均值。族外面板再把候选与对照的 seed 得分做成 1/0.5/0 配对：
配对平局表示「该 seed 上两边对对手的得分相同」，不是两局现金打平。
历史 `STRICTLY_BETTER` 仍按当时口径阅读。

## 4. 当前研究卡片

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
- **下一卡**：本卡上传已完成。研究下一张是 `CARD-OFFLINE-TAPE-FACTORY`（`DRAFT`），不在本分支执行。线上满 2h 最早 `2026-09-10T17:07:24Z`；禁止按分钟轮换。

### CARD-OFFLINE-TAPE-FACTORY

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DRAFT`。
- **Problem**：`POLICY-01`（线上预算内播盘、修补与已晋级 overlay）、`EVAL-01`（自研盘的考官是 Tschinkel 与商店磁带，不能只打赢 King）。
- **假设（未钉死，缺生成器故不能升 `PLAN_READY`）**：从明确的失败机制出发，离线生成我们自己的经济计划和可执行日程（资金、库存、单位位置、雇工、未完成任务都要接得上），再按经济条件切路线，用独立对手检验新增胜利。生产 `SHOP_PLANS` 给 **15** 个含纱店有序对起了名，其余 **49** 个无纱组合共用默认 plan 0；默认不是缺失。新增路线应回答「哪类公开条件下现有安排反复造成可挽回的失败」，不是把表堆到 64。现金、空闲劳动、损耗用于诊断和搜索辅助；是否采用仍由逐局现金 W/D/L 及其跨对手稳定性决定。同一种子不保证同商店：日终杂草与商店抽取共用随机流，空地数量变了后续商店可能变，分析必须记录实际 `town.unlocked_shops`。公开 notebook 共用 13 盘库，但同盘库不是同策略，也没有公开的整季盘库搜索流程；局部规划、搜索代码和动态执行器已经公开，不能统称为「只有查表」。「复制恢复约 88% 评级」和「榜首玩家的盘最差」都不能关闭本方向。
- **OOD 合同（已落地分类器，不是生成器）**：`tools/tape_ood.py` 把三类分开。执行错位 = 提交单位动作被引擎静默 no-op。商店世界 = 实际 `unlocked_shops`（64 对闭集；15 含纱点名，49 走 plan 0，plan 0 不是 unknown）。考官 = Tschinkel / 商店磁带才算独立；vs-PASS 与 King 家族不够。族谱仍只做身份。本分类器不改生产播盘、不消耗 `4604+`、不授权上传。
- **已锁定的边界**：
  - 线上 1 秒不搜。离线录整局。修补是磁带与观测的胶水。Market-Smart 步 712 最多 256 次候选模拟不是已证明的 1s 预算，不授权抄进生产。
  - 开源 `actions.json`（含 UNVERIFIED，也不把生产 0909 磁带当模仿训练集）不得当训练集；0909 只作生产对照/考官。
  - 考官：Tschinkel + 商店磁带族。打赢 King 或族内镜像不够。
  - 本卡不做 C++ 迁移，不做夜间互打排座次，不调开局买麦，不上传。
- **缺的 `PLAN_READY` 字段（补齐前禁止实现）**：命名的离线生成器（目标函数、分叉事件集、搜索算法）；第一张卡是「能录并能回放」还是「自研盘对 0909 过闭环门」；种子块（下一未用从 `4604` 起，锁定前不写入 `do_not_reuse`）；墙钟/进程/断点预算；停止条件。
- **划分**：未分配。seed 0 vs PASS 只做身份。不重用 `3982–4603`。
- **指标**：身份用 `g0_pass_digest`；闭环仍用逐局现金 W/D/L、seed 均值、Wilson n = seed 数。未发明新阈值。
- **未授权**：在本 `DRAFT` 上写生成器、拷贝公开磁带当训练、C++、夜间互打、改根包、上传。
- **下一卡**：无。升 `PLAN_READY` 须先补生成器与预算，并从最新 fetched `origin/main` 新开 `exp/win/offline-tape-factory`。

## 5. 滚动目标与计划模式

研究主方向是自研离线动作表。当前唯一研究卡是 `CARD-OFFLINE-TAPE-FACTORY`，状态 `DRAFT`，不是 `PLAN_READY`，不得实现。0909 已上传 `56146840`，公开窗未满。买 32 / 留 5 与开局买麦邻域关闭。C++ 与夜间互打不进本卡。
两文件互打必须用 IsolatedFileAgent。seed 0 对 PASS 指纹等于 Tschinkel 或 King 的开源行
不得拿来凑族外对照。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
