# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-10：生产仍是 King 提交 `56079669` 的可维护单文件 `main.py`。冻结源码在
`tests/fixtures/submissions/manifest.json`。`CARD-OPPONENT-SHELF` 为
`DECIDED_ACCEPT_FOUNDATION`：hash 钉死的 IsolatedFileAgent 对手台已可扫描，
不改生产、不上传。身份探针仅 seed 0 vs PASS（`not_an_allocation`）。种子
`3982–4205` 不重用。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`
与 `submission-limits`，`captured_at` **2026-09-09T23:48:32Z**）：`56114315`
King restore publicScore **1868.6**；`56120209` 买 16/留 0 **1245.6**。额度
`numToday=3` `numAllowedNow=2` `numTotal=39`。再传一次会挤掉 restore。没有过门的
challenger，**一包都不传**。已挤出包的冻结分不可与活跃分比较，也不授权灌回 Q=32。

没有 `PLAN_READY` 卡。本卡禁止自动开智能路由或 OPP-01 消费者。

## 2. 路线组合看板

| 卡 | class | 状态 |
|---|---|---|
| `CARD-OPPONENT-SHELF` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-KING-OUT-OF-FAMILY-MATRIX` | — | 未开（`DEFERRED`；种子 `3982–4205` 不重用） |

`STOP_AND_REPORT`：下一张行为卡必须从最新 fetched `origin/main` 新开
`exp/win/...`，从 `replay_catalog/opponent_shelf.json` 扫描可执行对手，使用未占用种子，
且不得在本分支续做。候选方向仍是至多一个线上消费者（可观测路线切换，或 OPP-01
的新消费方式），对照为 King 买 30，误分类回退无条件 King，不是 `(16,0)`。族外至少
两个 G0 不同的 shelf 行。手写买 6、HJ、买/留格子、默认灌回 Q=32 均不授权。

## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态特征选择市场订单。它不是统一最优规划器。
公开 notebook 的作者胜率不是公开 BT，也不是本卡指标。本卡只登记可加载 `main.py` 的哈希与 G0 指纹。
`.research/open_source` 有两个根（主仓与 wheat worktree `pulls_20260909`），不得混用未标注时间的旧快照。
seed 0 vs PASS 上 G0 碰撞不是家族身份证明，只说明该探针分不出 overlay。公开买麦标签不是 shelf 行。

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

## 5. 滚动目标与计划模式

本卡已结束。生产卡必须从 opponent shelf 扫描对手（本机有 untracked 提取物时包含它们）。
`tools/winrate_gate.py --mode file` 仍会 import 根 `main.py`，两文件互打必须用
`IsolatedFileAgent`。G0 等于 Tschinkel 或 King 的开源行不得拿来凑族外对照。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
