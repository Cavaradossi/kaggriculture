# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-10：生产源码仍是根 `main.py` 的买 30 King（卖 25；`virtual_cash_entry`）。冻结源码在
`tests/fixtures/submissions/manifest.json`。King 家族线上峰值按操作者观察记为开局
**买小麦 32 / 留 5**（夹具 `tests/fixtures/opponents/q32-buy32-hold5`，公开提交
`56114304`），采集日 2026-09-10；只写入研究状态，不灌进生产。
`CARD-OPPONENT-SHELF` 与 `CARD-EVAL-GATE-PROD-CONTRACT` 均为
`DECIDED_ACCEPT_FOUNDATION`。唯一 `PLAN_READY` 卡是
`CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL`：授权把买 32 / 留 5 当挑战者打族外面板，
过门不等于换包。种子 `3982–4205` 不重用；本卡 Wilson 块为 `4206–4397`，锁定面板
后才写入 `do_not_reuse`。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`，
`captured_at` **2026-09-10T03:43:09Z**）：`56120209` 买 16/留 0 **1252.2**；
`56114315` King restore **1863.5**。已挤出冻结包 `56114304` 买 32 / 留 5 **1962.5**。
冻结分不可与活跃分排序。再传一次会挤掉 restore。本卡预注册 `upload: forbidden`。

## 2. 路线组合看板

| 卡 | class | 状态 |
|---|---|---|
| `CARD-OPPONENT-SHELF` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-EVAL-GATE-PROD-CONTRACT` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` | `PRODUCTION_CANDIDATE` | `PLAN_READY` |

对照为源码买 30。候选为冻结买 32 / 留 5。族外面板：`tschinkel-router` 加一个
seed 0 对 PASS 指纹与 King / Tschinkel / 买 32 / 买 16 均不同的货架行（优先
`oss-shop-router-0909`，否则 `oss-seven-turn-rescue`）。farming-score / y3uanm /
tetsutani-shape / 公开 King notebook 不得凑第二席。两文件互打用 IsolatedFileAgent。
手写买 6、买/留格子、默认把买 32 / 留 5 写入生产均不授权。

开源核血缘在 `replay_catalog/references/oss-families.json`，不是研究卡。现榜走路普查见
`top-tape-census-*.json`，引用须带 `captured_at`，禁止把名次写进本节当当前状态。
固定 seeds 0–7 是整理回归探针，不是未见样本，不用于 Wilson 推断或策略选择。

## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态特征选择市场订单。它不是统一最优规划器。
公开 notebook 的作者胜率不是公开 BT，也不是本卡指标。可加载 `main.py` 的身份探针是
seed 0 对 PASS 的动作指纹（字段 `g0_pass_digest`）。seed 0 vs PASS 上指纹碰撞不是
家族身份证明，只说明该探针分不出 overlay。公开买麦标签不是 shelf 行。
配对门禁现为逐局现金 W/D/L，再按 seed 取均值；本卡再把候选与对照的 seed 得分做成
1/0.5/0 配对。历史 `STRICTLY_BETTER` 仍按当时口径阅读。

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
- **下一卡**：无。行为卡必须从更新后的 `origin/main` 新开，并从 opponent shelf 扫对手。

### CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：核对身份并锁定面板 → train → validation → 封印 holdout → 由操作者按日历决定是否上传。本卡 `upload: forbidden`。
- **状态**：`PLAN_READY`。
- **Problem**：`EVAL-01`。
- **假设**：相对生产买 30，买 32 / 留 5 在锁定的族外面板上对每个对手都 `STRICTLY_BETTER`（相对对照的配对胜负，不是要求绝对打赢 Tschinkel）。
- **唯一变化**：候选开局买 32 / 留 5（夹具 `tests/fixtures/opponents/q32-buy32-hold5/main.py`，提交 `56114304`）；对照为根 `main.py` 买 30 / 卖 25，两侧 IsolatedFileAgent。无新门控，不搜买/留，不改根 `main.py`。
- **划分**：身份探针 seed 0 vs PASS（不是 Wilson 分配）。train `4206–4269`；validation `4270–4333`（train 通过后读一次）；holdout `4334–4397`（validation 通过后读一次，否则封印）。`3982–4205` 不重用。面板锁定成功后才把 `4206–4397` 写入 `do_not_reuse`。
- **面板**：`tschinkel-router` 必选。第二席按序 `oss-shop-router-0909` / `oss-seven-turn-rescue`，文件必须存在且 `g0_pass_digest` 与 King、Tschinkel、买 32 / 留 5、买 16 / 留 0 均不同。两条都缺则 `BLOCKED`，不跑 Wilson。禁止对打 King 或 `buy16-hold0`。
- **指标**：同一 seed 双座位先判现金 W/D/L，再取座位均值；配对 cluster 为候选得分相对对照的 1/0.5/0。Wilson n = seed 数。`gate_policy=winrate_primary`。绝对现金与最差一成现金均值另报。任一只对手 `INCONCLUSIVE` 或 `WORSE` 即面板失败。禁止把两只对手合成一个 Wilson。禁止看完结果改买/留或换对手。
- **预算**：离线 720 步对局；每分期约 512 局；JSONL 断点。无在线搜索。
- **停止 / 决策**：面板锁失败则停止且不占用种子。任一门失败 → `DECIDED_REJECT`，生产保持买 30，本假设关闭。holdout 全过且 UTC `≤ 2026-09-23T23:59:00Z` → `ELIGIBLE_FOR_UPLOAD_CONSIDERATION`，仍不拷贝、不打包、不上传。过该时刻则 `ELIGIBLE_TOO_LATE`。
- **证据**：`src/agent/experiments/prereg/buy32_hold5_out_of_family_panel.json`；产物目录 `src/agent/experiments/results/buy32_hold5_out_of_family_panel/`。
- **下一卡**：无自动下一张。拒绝则 `STOP_AND_REPORT`；合格则等上传决定。

## 5. 滚动目标与计划模式

当前唯一可执行卡是 `CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL`。生产对照保持买 30。
两文件互打必须用 IsolatedFileAgent。seed 0 对 PASS 指纹等于 Tschinkel 或 King 的
开源行不得拿来凑族外对照。本卡即使合格也不自动进入打包或上传。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
