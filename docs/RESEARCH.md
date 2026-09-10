# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-10：生产源码仍是根 `main.py` 的买 30 King（卖 25；`virtual_cash_entry`）。冻结源码在
`tests/fixtures/submissions/manifest.json`。King 家族线上峰值按操作者观察记为 **Q=32
（买 32 / 留 5）**，采集日 2026-09-10；只写入研究状态，不灌进生产、不授权上传。
`CARD-OPPONENT-SHELF` 与本卡 `CARD-EVAL-GATE-PROD-CONTRACT` 均为
`DECIDED_ACCEPT_FOUNDATION`。种子 `3982–4205` 不重用。本树已含对手货架与 EVAL-01
契约修；合入 `main` 后即事实线。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`，
`captured_at` **2026-09-10T03:43:09Z**）：`56120209` 买 16/留 0 **1252.2**；
`56114315` King restore **1863.5**。已挤出冻结包 `56114304` Q=32 **1962.5**。
冻结分不可与活跃分排序，也不授权灌回 Q=32。再传一次会挤掉 restore。没有过门的
challenger，**一包都不传**。

没有 `PLAN_READY` 卡。本卡禁止自动开智能路由或 OPP-01 消费者。

## 2. 路线组合看板

| 卡 | class | 状态 |
|---|---|---|
| `CARD-OPPONENT-SHELF` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-EVAL-GATE-PROD-CONTRACT` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-KING-OUT-OF-FAMILY-MATRIX` | — | 未开（`DEFERRED`；种子 `3982–4205` 不重用） |

`STOP_AND_REPORT`：下一张行为卡必须从最新 fetched `origin/main` 新开
`exp/win/...`，从 `replay_catalog/opponent_shelf.json` 扫描可执行对手，使用未占用种子，
且不得在已决分支上续做。对照为源码买 30；家族线上峰值仅作参考 Q=32。误分类回退无条件 King，
不是 `(16,0)`。族外至少两个 G0 不同的 shelf 行。G0 等于 Tschinkel 或 King 的开源行
（含 farming-score / y3uanm / tetsutani-shape）不得凑族外对照。手写买 6、HJ、买/留格子、
默认灌回 Q=32 均不授权。

开源核血缘在 `replay_catalog/references/oss-families.json`，不是研究卡。现榜走路普查见
`top-tape-census-*.json`，引用须带 `captured_at`，禁止把名次写进本节当当前状态。
固定 seeds 0–7 是整理回归探针，不是未见样本，不用于 Wilson 推断或策略选择。

## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态特征选择市场订单。它不是统一最优规划器。
公开 notebook 的作者胜率不是公开 BT，也不是本卡指标。本卡只登记可加载 `main.py` 的哈希与 G0 指纹。
本 checkout 没有 `.research/open_source`。seed 0 vs PASS 上 G0 碰撞不是家族身份证明，只说明该探针分不出 overlay。公开买麦标签不是 shelf 行。
配对门禁现为逐局现金 W/D/L，再按 seed 取均值；历史 `STRICTLY_BETTER` 仍按当时口径阅读。

## 4. 当前研究卡片

### CARD-OPPONENT-SHELF

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`（可扫描可执行对照）、`OPP-01`（公开买麦标签 ≠ 可执行对手）。
- **假设**：hash 钉死的 IsolatedFileAgent catalog 足以让后续生产卡 `scan` 到 King / Tschinkel / Q=32 / 公开 canonical 家族并真的 spawn。**成立。**
- **唯一变化**：`replay_catalog/opponent_shelf.json`、`tools/isolated_file_agent.py`、`tools/opponent_shelf.py`、git 跟踪 `tests/fixtures/opponents/{q32-buy32-hold5,buy16-hold0}`（引用已有 king/tschinkel 路径，不复制第二份字节）。UNVERIFIED 提取物只在 gitignored `.research/open_source/extracted_agents/`。
- **划分**：seed 0 vs PASS 身份探针；无 Wilson 块。
- **指标**：`python tools/opponent_shelf.py audit` 与 `--include-untracked` 均为 `ok 21 rows`；git 四条 G0 digest 互异；默认 `pytest -q` **632 passed, 92 deselected**；根 `main.py` 未改。
- **预算**：离线 720 步身份局；无在线搜索。
- **停止 / 决策**：解不出独立 `main.py` 的记 `not_loadable`，未假装登记。不上传。
- **证据**：`replay_catalog/opponent_shelf.json`；G0 `src/agent/experiments/results/opponent_shelf/fingerprint.json`；结项 `src/agent/experiments/results/opponent_shelf/decision.json`。seed 0 vs PASS 上 `oss-king-v4e-rc4-public` 与 `king-buy30` digest 相同；`oss-farming-score` / `oss-y3uanm-v4-impact` / `oss-tetsutani-shape-the-shop` 与 `tschinkel-router` 相同；`oss-ahmed-v25` 与 `oss-aurax7-reactive-router` 相同。解不出：`oss-prvsiyan-soil-remembers`、`oss-gluzdov-cow-placement`。
- **下一卡**：无。不得在本分支开消费者。

### CARD-EVAL-GATE-PROD-CONTRACT

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`（配对门禁口径）、生产验收对象（根 King）。
- **假设**：把 `seed_cluster_summary` 改成逐局胜负再按 seed 聚类、把生产指纹/打包扫描对准根 `main.py`、并给 King 最外层 ONLINE PASS，能使验收对象与门禁口径和实际提交包一致。**成立。**
- **唯一变化**：`tools/winrate_gate.py` 聚类规则与懒加载；`tests/t6_stress/test_production_fingerprint.py` 锚点 149105；打包扫描默认包 `main.py`；根 `agent()` 外层 try/except PASS。不改开局买 30 / 卖 25，不上传，不重算历史实验。
- **划分**：无 Wilson 块；seed 0 vs PASS 仅指纹。
- **指标**：默认 `pytest -q` **638 passed, 92 deselected**；指纹/打包/King baseline/winrate_gate 单测；`boundary_scan` / `smoke720` / `package`；King vs PASS seed 0 仍为 **149105.0**。
- **预算**：离线契约修复；无在线搜索。
- **停止 / 决策**：契约修复成立；不授权挑战者。零张 `PLAN_READY`。
- **证据**：`src/agent/experiments/prereg/eval_gate_prod_contract.json`；`src/agent/experiments/results/eval_gate_prod_contract/decision.json`。
- **下一卡**：无。行为卡必须从更新后的 `origin/main` 新开，并从 opponent shelf 扫对手。

## 5. 滚动目标与计划模式

本卡已结束。生产卡必须从 opponent shelf 扫描对手（本机有 untracked 提取物时包含它们）。
两文件互打必须用 `IsolatedFileAgent`。G0 等于 Tschinkel 或 King 的开源行不得拿来凑族外对照。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
