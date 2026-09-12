# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-12：生产 git 根仍是 shop-router-0909。latest-two 为隔离 Two Coins `56176853` 与 Herd-Safe 2700 `56178485`。CLI `captured_at` **2026-09-12T08:32:52Z**：2700 COMPLETE **2441.6**，Two Coins COMPLETE **2391.3**（动态；相对 `07:18:47Z` 的 2446.0 / 2379.6 仍在动）。`COMPLETE` 不是评分钉死。不轮换。2700 与 Two Coins 都是 13 盘家族 `tape-shoprouter-first2shops144-plan648-13`；14 盘是 0911 Simple。公开窗败局审计已决 `DECIDED_ACCEPT_DIAGNOSTIC`（断点目录 `captured_at` **2026-09-12T08:32:11Z**）：维持 latest-two，不开命名接口生产卡，工厂仍 `DRAFT`。身份：用户名 `hoowoo`，TeamId `16658365`，`CavaradØssi` / `OnlyFarms`（旧名 `Hoo Woo` 同一队）。下一未用种子 **4964**。Wilson `4612–4803` 仍未读。

2026-09-11：生产源码仍是根 `main.py` 的 shop-router-0909（侧车 `actions.json` + Apache `LICENSE.txt`）。`CARD-OSS-LINEAGE-ARENA`（`DIAGNOSTIC`）过夜互打已落盘：13 盘包装循环赛 `captured_at` **2026-09-11T16:14:51Z**，包装层第一 `two_coins_repair`（mean seed 1.0），第二梯队 `guru_economic` 与 `soil_livestock`（均为 0.786）；交叉对照 **2026-09-11T16:19:42Z**。公开 0911 Simple 对本板 0909 与 Tschinkel 为 8–0，对 `two_coins_repair` 为 3–5，因此不是全维冠军。0911 Simple 不是 0909 磁带补丁，也不是作者私有 0911；不改根包。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`，
`captured_at` **2026-09-12T08:32:52Z**）：`56178485` Herd-Safe 2700 COMPLETE **2441.6**；
`56176853` Two Coins COMPLETE **2391.3**。Guru `56161972` 已被挤出。分数仍在动。
禁止按分钟轮换。单场公开败局不锁定该分上限。默认槽位冻结 2026-09-27；从 2026-09-16 起榜单新鲜度 3 天，场上换血则立即重采样。

种子 `3982–4963` 不重用（含 Two Coins 隔离板 `4892–4939` 与卖窗 H2H `4940–4963`；Wilson `4612–4803` 仍未读）。`CARD-OSS-LINEAGE-ARENA` 占用 `4868–4883` / `4884–4891`。下一未用块从 **4964** 起。

`CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` 仍为 `DECIDED_REJECT`：开局买麦邻域关闭。
`CARD-KING-SHELF-ARENA` 仍为 `DECIDED_ACCEPT_DIAGNOSTIC`。
`CARD-OFFLINE-TAPE-FACTORY` 仍为 `DRAFT`。
`CARD-GURU-SKU-LAG12` 在兄弟分支 `DECIDED_REJECT`（SKU ±12 未过门）；本分支不续做。

## 2. 路线组合看板

| 卡 | class | 状态 |
|---|---|---|
| `CARD-OPPONENT-SHELF` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-EVAL-GATE-PROD-CONTRACT` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` | `PRODUCTION_CANDIDATE` | `DECIDED_REJECT` |
| `CARD-KING-SHELF-ARENA` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OSS-0909-ISOLATED-ADOPT` | `PRODUCTION_CANDIDATE` | `DECIDED_ACCEPT` |
| `CARD-GURU-SKU-LAG12` | `PRODUCTION_CANDIDATE` | `DECIDED_REJECT`（兄弟分支） |
| `CARD-OSS-LINEAGE-ARENA` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OSS-SALE-WINDOW-H2H` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OSS-LATEST-TWO-LOSS-AUDIT` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OFFLINE-TAPE-FACTORY` | `FOUNDATION` | `DRAFT` |

`STOP_AND_REPORT`（组合）：谱系/卖窗诊断与败局审计均已收口。latest-two 维持 Two Coins 与 2700，不轮换。工厂仍为 `DRAFT`。开局买麦邻域关闭。没有命名的销售/订单/库存接口可进入 EVAL-01。

`STOP_AND_REPORT`（行为线）：买 32 / 留 5 相对买 30 未能在 Tschinkel + shop-router-0909 上过门。
对照仍为源码买 30。不得把买 32 / 留 5 写入生产。开局买麦邻域关闭。

开源核血缘在 `replay_catalog/references/oss-families.json` 与 `oss-lineage-dag.json`。13 盘家族与 14 盘 `tape-shoprouter-first2shops144-plan648-14` 分行；0911 Simple 对 0909 只有作者谱系 `derived_from`，没有 `shares_payload_with`。现榜走路普查见
`top-tape-census-*.json`，引用须带 `captured_at`，禁止把名次写进本节当当前状态。
固定 seeds 0–7 是整理回归探针，不是未见样本，不用于 Wilson 推断或策略选择。

竞技场完成了生产 King 的货架筛查。商店动作表路线在本样本上明显压过 King，Tschinkel
原版及同指纹行被 King 小幅击败；自己的买 32、买 16 夹具也能击败 King，因此不能把
“打赢 King”当族外晋级门。完整结果与身份补充见 `src/agent/experiments/results/king_shelf_arena/`。

`CARD-OSS-0909-ISOLATED-ADOPT` 已过闭环门、替换根包，并以上传 `56146840` 进入公开窗。该分已被 Two Coins / 2700 挤出 latest-two；git 根仍是 0909。公开 13 盘库被多份 notebook 共用，但同盘库不是同策略。Two Coins 与 2700 同属 13 盘家族，差别是 `sale_horizon` 2 对 3；14 盘是 0911 Simple。没有找到能重建整季盘库的完整搜索流程。C++ 现在不是优先项。`CARD-OFFLINE-TAPE-FACTORY` 仍为 `DRAFT`：缺生成器、预算和第一张门禁，不能开工。开源 `actions.json` 不是训练集。下一张可执行卡须由操作者新开：补齐规格的生产候选或工厂 `PLAN_READY`，且从最新 `origin/main` 新开分支。种子从 **4964** 起。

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
- **停止 / 决策**：面板未全过 → `DECIDED_REJECT`。生产保持买 30。不打包、不上传。本出族假设关闭。开局买麦局部扰动关闭。
- **预算**：512 局，约 2915 s。无在线搜索。
- **证据**：`src/agent/experiments/prereg/buy32_hold5_out_of_family_panel.json`；`src/agent/experiments/results/buy32_hold5_out_of_family_panel/`。
- **下一卡**：`CARD-KING-SHELF-ARENA`。不得在本分支执行。

### CARD-KING-SHELF-ARENA

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`EVAL-01`（生产 King 对可执行货架行的绝对 W/D/L 摸底）。
- **假设**：根 `main.py` 买 30 对 `replay_catalog/opponent_shelf.json` 每一家可加载 IsolatedFileAgent 行，用未见种子双座位打绝对 seed 聚类 W/D/L，足以排出谁压过生产 King，并标出与 King / Tschinkel 指纹碰撞的同族行。不假设任何一行可进包。
- **唯一变化**：离线竞技场 harness（生产 King 文件代理 vs 货架行）。不改根 `main.py`，不改开局买麦，不上传。
- **输入 / 输出**：货架 catalog + 可加载 `main.py` 路径 → 每行 seed 聚类 W/D/L、Wilson、mean / median margin、`|gap|<100` 占比、指纹家族标签。缺文件记 `not_loadable`，不假装对局。
- **划分**：survey `4400–4411`（12 seed，双座位）。seed 0 vs PASS 只做身份，不是 Wilson 分配。不读 `3982–4205` 与 `4206–4397`。无 holdout；本卡不是晋级门。
- **指标**：逐局现金 `>`/`=`/`<` → 1/0.5/0，再按 seed 取均值；Wilson n = seed 数。主表按绝对 seed 得分排序，**不用**候选相对另一 King 的 `paired_cluster_value`。指纹与 King 或 Tschinkel 相同的行标 `same-fingerprint`，不得算成额外族外胜。median margin 与 `|gap|<100` 只防误读，不宣布领先。
- **门**：0 crash。缺路径跳过。公开提取物可当对手打。CI 缺 gitignored 提取物不得红灯。
- **预算**：约 12 seed × 2 座位 × 可加载行数；断点 JSONL；无在线搜索、无 MCTS。
- **结果**：432 局 = 18 行 × 12 seed × 双座位，全部 DONE；汇总与逐局 JSONL 重算一致。两份缺失源码如实跳过；跳过 King 自身。公开 King 的 seed 聚类 0W/12D/0L 对应逐局 1W/22D/1L，seed 4411 两座位分差 +457 / -457，并非逐局全平。现成聚焦测试 28 passed。货架默认 audit 通过；包含本地提取物的 audit 仅报计划内两份缺失文件，已参赛文件无哈希漂移。完整结果、跳过项、验证范围见 `decision.json`。
- **身份边界**：0909 / seven-turn / tetsutani-market-smart 的整局动作指纹不同，在该 survey 中使 King 获得相同现金，不等于程序相同。另有 30 局 seed 0 互打作为 `UNREGISTERED_POSTHOC` 身份补充，原预注册只列 seed 0 对 PASS；不纳入 432 局筛查、Wilson 排名或晋级证据，不补写预注册。身份原文件没有运行时间字段，结项只记录审计时间，不伪造采集时刻。
- **停止 / 决策**：筛查及候选名单已交付，`DECIDED_ACCEPT_DIAGNOSTIC`。不是实力定级，不授权整包采用、上传或开局买麦调整。
- **环境与判定依据**：引擎 pin `kaggle-environments==1.32.7` 下 IsolatedFileAgent 满 720 局现金。
- **依赖**：`replay_catalog/opponent_shelf.json`、`tools/isolated_file_agent.py`、`tools/winrate_gate.py` 的 `run_game` / `seed_cluster_summary`。
- **未授权**：upload、package、submission_guard、开局买麦搜索、把竞技场胜者直接写入生产。
- **证据**：`src/agent/experiments/results/king_shelf_arena/decision.json`、`survey.json`、`survey_games.jsonl`、`cluster_identity.json`；完成细节归档到 `docs/EXPERIMENT_HISTORY.md` 的本卡条目。
- **下一步**：已点名自研离线动作表为下一研究主方向；本卡仍不启动工厂或互打。

### CARD-OSS-0909-ISOLATED-ADOPT

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`（已上传 `56146840`）。
- **状态**：`DECIDED_ACCEPT`。
- **Problem**：`EVAL-01`、`POLICY-01`（跨家族选择器明确不做进本卡）。
- **假设**：隔离的 shop-router-0909 相对当时生产买 30 King，直接 H2H 为 `STRICTLY_BETTER`；双方打 Tschinkel 不是 `WORSE`；双方打 aurax7 为 `STRICTLY_BETTER`。**成立。**
- **唯一变化**：0909 底盘（`main.py` + `actions.json`）加上既有 ONLINE PASS 外壳。不合并 seven-turn / aurax7 / 0908，不调开局买麦。
- **许可证**：不审查。历史文件 `license_review.json` 只作 0909 当时记录，不构成后续开源必须先审许可。
- **划分**：train `4412–4475`；validation `4476–4539`；holdout `4540–4603`。三门全过，0 crash。
- **对照**：面板锁定时的根买 30 King，现冻结为 `tests/fixtures/opponents/king-buy30-sell25/main.py`。
- **生产**：根 `main.py` + `actions.json` + `LICENSE.txt`。seed 0 vs PASS 奖励 **195736.0**。
- **证据**：`src/agent/experiments/results/oss_0909_isolated_adopt/decision.json`。holdout H2H `STRICTLY_BETTER` 60W/2D/2L，Wilson `[0.871, 0.984]`；vs Tschinkel `INCONCLUSIVE`（`not_WORSE` 过）；vs aurax7 `STRICTLY_BETTER`。
- **下一卡**：上传已完成。谱系竞技场与卖窗 H2H 已收口。`CARD-OFFLINE-TAPE-FACTORY` 仍为 `DRAFT`。线上满 2h 早已过去；禁止按分钟轮换。

### CARD-OSS-LINEAGE-ARENA

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`EVAL-01`（可执行对照的身份与离线座次，不是晋级门）。
- **假设**：同一 13 盘载荷上，digest 去重后的可加载包装可以用双座位 seed 均值 W/D/L 排出包装层强弱；另开一板看公开 0911 Simple（14 盘简化底盘）相对生产 0909、包装冠军和 Tschinkel。0911 Simple 不是 13 盘包装，也不是生产候选。
- **唯一变化**：`oss-families.json` 新增 `tape-shoprouter-first2shops144-plan648-14`；`oss-lineage-dag.json` 补 wraps / 身份边；`tools/oss_lineage.py`、`tools/oss_arena.py`、`tools/oss_kernel_scan.py`。不改根 `main.py`。
- **划分**：身份 seed 0 vs PASS。包装循环赛 `4868–4883`（16 seed 双座位）。交叉对照 `4884–4891`。不重用 `3982–4867`。Wilson `4612–4803` 不读。
- **包装池**：生产 0909 + 可加载且与 13 盘磁带哈希有交集的包装；同一 digest 只留一个代表。Tschinkel 与 0911 Simple 不进循环赛。C++ / 解不出 `agent()` 的只记节点。
- **指标**：逐局现金 W/D/L，再按 seed 取均值。现金差只解释。崩溃记 CRASH 并停该对手。
- **扫描器**：`kaggle kernels list --sort-by dateRun --page-size 50` 的哈希差写入 gitignored `.research/open_source/kernel_delta_<UTC>.json`。不开局、不画边、不消耗种子。
- **未授权**：改根包、上传、把 0911 Simple 当生产、把扫描结果自动写进 DAG。
- **证据**：`src/agent/experiments/prereg/oss_lineage_arena.json`；产物 `src/agent/experiments/results/oss_lineage_arena/`。身份 `identity.json`（seed 0 vs PASS，engine 1.32.7）。包装循环赛 `wrap_round_robin.jsonl` 896 局全 `DONE`（`4868–4883` 双座位），`wrap_ranking.json` `captured_at` **2026-09-11T16:14:51Z**：`two_coins_repair` mean seed **1.0**；`guru_economic` 与 `soil_livestock` 并列 **0.786**；生产 0909 垫底 0.009。交叉对照 `cross_board.json` **2026-09-11T16:19:42Z**，80 局全 `DONE`（跳过已在循环赛打过的 0909 vs 包装层第一）；0911 Simple 对本板 0909 为 8–0（n=8），对 `two_coins_repair` 为 3–5，对 Tschinkel 8–0。包装层第一不是全维冠军。`root_main_py_changed=false`。扫描差 `.research/open_source/kernel_delta_20260911T151338Z.json`（`starts_games=false`）；本机计划任务 `KaggricultureOSSKernelScan` 每 8 小时只跑扫描。卖窗筛 `sale_window_skins.json` `captured_at` **2026-09-12T03:29:07Z**：Herd-Safe 2700 digest `294837d1…` / 195776（`sale_horizon=3`）；High Noon 与 hgh1024 digest 等于 Two Coins `1c5e277a…` / 195817；sunil 等于 2700。未开局。
- **停止 / 决策**：对局证据已齐，`DECIDED_ACCEPT_DIAGNOSTIC`。不授权把 0911 Simple 或 `two_coins_repair` 写入生产，不把 2700 与 Two Coins 合并成一条因果。
- **下一卡**：`STOP_AND_REPORT`。连续诊断已满两张；不得自动再开诊断卡。

### CARD-OSS-SALE-WINDOW-H2H

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **假设**：`sale_horizon=3` 对冻结 Two Coins（2）直接 H2H 为 `STRICTLY_BETTER`。**成立。** High Noon 对 PASS 与 Two Coins 同 digest，但对 Two Coins 也是 8–0，说明镜像层在对相似农场时会开火；3 再对 High Noon 8–0。
- **划分**：train `4940–4947`；validation `4948–4955`；holdout `4956–4963`。各 8 seed 双座位，三对 48 局/门，0 crash。
- **证据**：`src/agent/experiments/results/oss_sale_window_h2h/`。holdout `captured_at` **2026-09-12T03:51:56Z**。Wilson n=8，`ci_low≈0.676`。
- **未授权**：改根 `main.py`、替换线上 Two Coins `56176853`、把 High Noon 镜像抄进生产。隔离拷贝 2700 已由操作者另开上传（`56178485`），不是本诊断卡的晋级。
- **下一卡**：操作者后开 `CARD-OSS-LATEST-TWO-LOSS-AUDIT`；该卡现已 `DECIDED_ACCEPT_DIAGNOSTIC`。

### CARD-OSS-LATEST-TWO-LOSS-AUDIT

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`EVAL-01`（公开窗自身 W/D/L 与败局对手，不是晋级门）。
- **假设**：Two Coins `56176853` 与 Herd-Safe 2700 `56178485` 的公开败局可按对手名和现金缺口聚类，为后续窄接口修补提供观察，而不是随机噪声。开环回放不能证明补丁。
- **唯一变化**：同步当前 API 窗口、catalog 审计、败局摘要，再对焦点局做对手身份与销售/买地轨迹。不改根 `main.py`，不上传，不轮换。
- **划分**：无 Wilson 种子。公开非自博弈；validation 自博弈排除。
- **指标**：公开 W/D/L；败局对手直方图；最差现金缺口；土地节奏是否像 13 盘；第 288 步后 PLACE 牲口次数、满订单槽、SELL 量；双方买地时点。
- **第一段证据**（catalog 审计通过，`captured_at` **2026-09-12T07:31:25Z**）：2700 公开 **37W/3D/12L** n=52；最惨 vs Crop Dusta `108086932`（47413 vs 69183，仍 3 象限、牲口峰 17）。Two Coins 公开 **43W/13D/23L** n=79；最惨 vs Planned Economy `108087803`（79983 vs 86676，4 象限）；`Ken_Ken_Pa` 2 场。
- **第二段证据**（断点目录 `captured_at` **2026-09-12T08:32:11Z**）：8 场焦点局里 7 场对手土地节奏像 13 盘（同磁带撞车或近亲），只有 Crop Dusta 是未知。Crop Dusta 第 8 天买第三块地（我们第 11 天），商店 `BAKERY`/`BAKERY`（走默认 plan 0）；第 288 步后 PLACE 牲口次数为 0，SELL 量与其他 2700 败局接近。Chiranjieev 是高分三象限惜败、几乎锁步到第 24 天。King-damon 已在第 18 天买满四象限。`Ken_Ken_Pa` 两场都是同节奏小分差。
- **停止 / 决策**：`DECIDED_ACCEPT_DIAGNOSTIC`。维持 latest-two。没有可命名的销售/订单/库存接口进入 EVAL-01。第 288 步后 PLACE 牲口跳过销售未出现，不得据此改 `reserve_sales`。四象限已经发生，不得把工厂卡建在「磁带不买第四块地」上。Crop Dusta 是单次 plan-0 世界里的未知快扩，不是反复出现的骨架失败。
- **未授权**：改根包、上传、轮换、把某场败局写成生产补丁、从本卡自动开生产候选或工厂。
- **证据**：`src/agent/experiments/prereg/oss_latest_two_loss_audit.json`；`src/agent/experiments/results/oss_latest_two_loss_audit/`（`public_losses.json`、`breakpoint_catalog.json`、`decision.json`、`live_slots_snapshot.json`）；`replay_catalog/submissions/56178485.json`、`56176853.json`。
- **下一卡**：`STOP_AND_REPORT`。新的生产候选或工厂 `PLAN_READY` 须由操作者从最新 `origin/main` 另开分支。

### CARD-OFFLINE-TAPE-FACTORY

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DRAFT`。
- **Problem**：`POLICY-01`（线上预算内播盘、修补与已晋级 overlay）、`EVAL-01`（自研盘的考官是 Tschinkel 与商店磁带，不能只打赢 King）。
- **假设（未钉死，缺生成器故不能升 `PLAN_READY`）**：从明确的失败机制出发，离线生成我们自己的经济计划和可执行日程（资金、库存、单位位置、雇工、未完成任务都要接得上），再按经济条件切路线，用独立对手检验新增胜利。生产 `SHOP_PLANS` 给 **15** 个含纱店有序对起了名，其余 **49** 个无纱组合共用默认 plan 0；默认不是缺失。新增路线应回答「哪类公开条件下现有安排反复造成可挽回的失败」，不是把表堆到 64。现金、空闲劳动、损耗用于诊断和搜索辅助；是否采用仍由逐局现金 W/D/L 及其跨对手稳定性决定。同一种子不保证同商店：日终杂草与商店抽取共用随机流，空地数量变了后续商店可能变，分析必须记录实际 `town.unlocked_shops`。公开 notebook 共用 13 盘库，但同盘库不是同策略，也没有公开的整季盘库搜索流程；局部规划、搜索代码和动态执行器已经公开，不能统称为「只有查表」。「复制恢复约 88% 评级」和「榜首玩家的盘最差」都不能关闭本方向。
- **OOD 合同（已落地分类器，不是生成器）**：`tools/tape_ood.py` 把三类分开。执行错位 = 提交单位动作被引擎静默 no-op。商店世界 = 实际 `unlocked_shops`（64 对闭集；15 含纱点名，49 走 plan 0，plan 0 不是 unknown）。考官 = Tschinkel / 商店磁带才算独立；vs-PASS 与 King 家族不够。族谱仍只做身份。本分类器不改生产播盘、不消耗 `4964+`、不授权上传。
- **已锁定的边界**：
  - 线上 1 秒不搜。离线录整局。修补是磁带与观测的胶水。Market-Smart 步 712 最多 256 次候选模拟不是已证明的 1s 预算，不授权抄进生产。
  - 开源 `actions.json`（含 UNVERIFIED，也不把生产 0909 磁带当模仿训练集）不得当训练集；0909 只作生产对照/考官。
  - 考官：Tschinkel + 商店磁带族。打赢 King 或族内镜像不够。
  - 本卡不做 C++ 迁移，不做夜间互打排座次，不调开局买麦，不上传。
- **缺的 `PLAN_READY` 字段（补齐前禁止实现）**：命名的离线生成器（目标函数、分叉事件集、搜索算法）；第一张卡是「能录并能回放」还是「自研盘对 0909 过闭环门」；种子块（下一未用从 `4964` 起，锁定前不写入 `do_not_reuse`）；墙钟/进程/断点预算；停止条件。
- **划分**：未分配。seed 0 vs PASS 只做身份。不重用 `3982–4603`。
- **指标**：身份用 `g0_pass_digest`；闭环仍用逐局现金 W/D/L、seed 均值、Wilson n = seed 数。未发明新阈值。
- **未授权**：在本 `DRAFT` 上写生成器、拷贝公开磁带当训练、C++、夜间互打、改根包、上传。
- **下一卡**：无。升 `PLAN_READY` 须先补生成器与预算，并从最新 fetched `origin/main` 新开 `exp/win/offline-tape-factory`。

## 5. 滚动目标与计划模式

当前没有 `PLAN_READY` 或 `RUNNING` 卡。`CARD-OSS-LATEST-TWO-LOSS-AUDIT` 已 `DECIDED_ACCEPT_DIAGNOSTIC`。工厂仍为 `DRAFT`。git 根保持 0909。latest-two 保留 Two Coins 与 2700：2700 是观察到的包装在位，Two Coins 是独立样本。CLI `captured_at` **2026-09-12T08:32:52Z** 分数仍在动，不轮换。从 2026-09-16 起榜单新鲜度 3 天；场上换血立即重采样。默认 2026-09-27 冻结两槽，丢失 2700 才允许原包恢复。夺冠路线仍见 `docs/MODELING.md` §8.5。
两文件互打必须用 IsolatedFileAgent。seed 0 对 PASS 指纹等于 Tschinkel 或 King 的开源行
不得拿来凑族外对照。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
