# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-10：生产源码仍是根 `main.py` 的买 30 King（卖 25；`virtual_cash_entry`）。冻结源码在
`tests/fixtures/submissions/manifest.json`。`CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL`
train 未过：相对买 30，买 32 / 留 5 在族外面板上不是 `STRICTLY_BETTER`。生产保持买 30。
该出族假设关闭，不再回头、不再调开局买麦。validation / holdout 未读。

族外面板在上传前拦住了与买 16 / 留 0 同类的诱惑（族内镜像好看、冻结公开分曾高于 restore）。
该面板保留为 King 家族变体的常设上传前门。开局买麦局部扰动关闭。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`，
`captured_at` **2026-09-10T03:43:09Z**）：`56120209` 买 16/留 0 **1252.2**；
`56114315` King restore **1863.5**。已挤出冻结包 `56114304` 买 32 / 留 5 **1962.5**。
冻结分不可与活跃分排序。再传一次会挤掉 restore。**一包都不传。**

种子 `3982–4205` 与 `4206–4397` 不重用。下一张诊断卡若开跑，用未见块 `4400+`。

## 2. 路线组合看板

| 卡 | class | 状态 |
|---|---|---|
| `CARD-OPPONENT-SHELF` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-EVAL-GATE-PROD-CONTRACT` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` | `PRODUCTION_CANDIDATE` | `DECIDED_REJECT` |
| `CARD-KING-SHELF-ARENA` | `DIAGNOSTIC` | `RUNNING` |

`STOP_AND_REPORT`（行为线）：买 32 / 留 5 相对买 30 未能在 Tschinkel + shop-router-0909 上过门。
对照仍为源码买 30。不得把买 32 / 留 5 写入生产。开局买麦邻域关闭。

下一张唯一最高优先级卡是 `CARD-KING-SHELF-ARENA`：用现成 IsolatedFileAgent harness，让生产买 30
对货架上每一家可加载行打绝对 W/D/L。零上传。压过 King 的 `UNVERIFIED` 行不得进包，须先走许可证审查。
本卡必须从合入后的事实线新开 `exp/win/king-shelf-arena`，不得在买 32 实验分支上续做。

开源核血缘在 `replay_catalog/references/oss-families.json`，不是研究卡。现榜走路普查见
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

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`RUNNING`。
- **Problem**：`EVAL-01`（生产 King 对可执行货架行的绝对 W/D/L 摸底）。
- **假设**：根 `main.py` 买 30 对 `replay_catalog/opponent_shelf.json` 每一家可加载 IsolatedFileAgent 行，用未见种子双座位打绝对 seed 聚类 W/D/L，足以排出谁压过生产 King，并标出与 King / Tschinkel 指纹碰撞的同族行。不假设任何一行可进包。
- **唯一变化**：离线竞技场 harness（生产 King 文件代理 vs 货架行）。不改根 `main.py`，不改开局买麦，不上传。
- **输入 / 输出**：货架 catalog + 可加载 `main.py` 路径 → 每行 seed 聚类 W/D/L、Wilson、mean / median margin、`|gap|<100` 占比、指纹家族标签、许可证状态。缺文件记 `not_loadable`，不假装对局。
- **划分**：survey `4400–4411`（12 seed，双座位）。seed 0 vs PASS 只做身份，不是 Wilson 分配。不读 `3982–4205` 与 `4206–4397`。无 holdout；本卡不是晋级门。
- **指标**：逐局现金 `>`/`=`/`<` → 1/0.5/0，再按 seed 取均值；Wilson n = seed 数。主表按绝对 seed 得分排序，**不用**候选相对另一 King 的 `paired_cluster_value`。指纹与 King 或 Tschinkel 相同的行标 `same-fingerprint`，不得算成额外族外胜。median margin 与 `|gap|<100` 只防误读，不宣布领先。
- **门**：0 crash。缺路径跳过。`UNVERIFIED` 可当对手打，**不得**拷进 `src/agent`、根 `main.py` 或 `tests/fixtures/opponents/`。压过 King 的行只进许可证审查名单。CI 缺 gitignored 提取物不得红灯。
- **预算**：约 12 seed × 2 座位 × 可加载行数；断点 JSONL；无在线搜索、无 MCTS。
- **停止 / 决策**：写出排名与许可证审查名单后 `DECIDED_ACCEPT_DIAGNOSTIC` 或等价结项。不授权整包采用、不授权上传、不授权再动开局买麦。
- **oracle**：引擎 pin `kaggle-environments==1.32.7` 下 IsolatedFileAgent 满 720 局现金。
- **依赖**：`replay_catalog/opponent_shelf.json`、`tools/isolated_file_agent.py`、`tools/winrate_gate.py` 的 `run_game` / `seed_cluster_summary`。
- **未授权**：upload、package、submission_guard、拷贝 UNVERIFIED、开局买麦搜索、把竞技场胜者直接写入生产。

## 5. 滚动目标与计划模式

`CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` 已结束。`CARD-KING-SHELF-ARENA` 正在跑生产买 30 对货架行的绝对 W/D/L 摸底。
没有第二张 `PLAN_READY`。生产对照保持买 30。买 32 / 留 5 出族检验已关闭。开局买麦邻域关闭。
两文件互打必须用 IsolatedFileAgent。seed 0 对 PASS 指纹等于 Tschinkel 或 King 的开源行
不得拿来凑族外对照。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
