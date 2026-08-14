# AGENTS.md — Kaggriculture agent 约束卡

## 仓库地图
- `main.py` 提交入口；`src/agent/{policy,l0_starter,scheduler_turn,routing,market_planner,safety_layer,planner_day,state_parser,opponent_tracker,archetypes,degrade,build_id,budget}.py` 流水线
- `src/agent/ledger/{core,timeline,absorption,animal,param_grid}.py` 单一账本源（价格/逐回合现金与仓储/吸收/动物/网格）；`src/agent/lib/prices.py` 价格前缀缓存
- `src/agent/params/{caps,budget}.json` 冻结真源；`experiments/prereg/{e4_l2b,e5_land,e6_opp}.json` 预注册
- `replay/` 是 gitignored 原始复盘缓存；`replay_catalog/` 是 tracked manifest。使用 `tools/replay_catalog.py`、`tools/sync_submission_replays.py` 做下载、构建和审计
- `tools/*` 离线工具（不进提交包）：除出包/门禁/冒烟/性能工具外，`evaluate_e4.py`/`evaluate_e5.py`/`evaluate_e6.py`/`evaluate_routing*.py` 生成版本化实验结果，`build_replay_pool.py` 生成压缩公开回放池
- `tests/t0..t6_*` 七层测试（数量以最近一次全量验收为准）

## 文档归属
- 文档基座只有 `COMPETITION_OVERVIEW.md`（稳定赛事事实）、`MODELING.md`（机制、证据与长期研究结论）和 `BLUEPRINT.md`（实施契约、依赖与验收项）
- `RESEARCH.md` 是唯一当前研究索引（假设/预注册/实验/证据/决策）；`PERSPECTIVES_ANALYSIS.md` 只生成可证伪假设，不授权实现或晋级
- `EXPERIMENT_HISTORY.md` 是 append-only 历史档案，保存从 Blueprint 迁出的原 §15/§16；不得把历史结论当当前晋级授权
- `SUBMISSIONS.md` 只记录版本、实验和线上结果；`REPLAY_GOVERNANCE.md` 只定义 replay 来源、快照、留存与审计；`TESTING.md` / `SUBMIT_CHECKLIST.md` 只定义验证契约
- `replay_catalog/` 与 `src/agent/experiments/results/` 是可再生、可审计证据，不是叙事文档
- 禁止新增日期型 takeover/gap/review 临时报告。确需新文档时，必须先在 `BLUEPRINT.md` 定义 owner、单一职责、更新触发、生命周期、与现有真源的关系及退役条件
- 新结论必须同时带证据路径和时间口径；动态榜单/分数不得写成永久事实；实验流水只进 `RESEARCH.md`，完成后归档到 `EXPERIMENT_HISTORY.md`
- 一个实验的 preregistration、实现、结果 JSON 与结论应组成一个逻辑里程碑提交；禁止把同一实验拆成指令、中间输出和复述型 docs-only 微提交

## 不可违反条款
1. 提交边界：仅经根目录 `main.py` 调 `agent()`；禁绝对路径/侧车依赖
2. 预算：`actTimeout=1s`、60s overage；禁线上重搜索/MCTS/大模型推理
3. fallback：ONLINE 零 assert，异常即 PASS（INV-001/015）
4. 坐标系：NW 永远解锁，象限 NE/SW/SE 按 `LAND_ORDER` 顺序解锁
5. SOURCE：仅消费 `ledger-derived` 且源码哈希匹配的值
6. capability：CAP `verified` 后必须重建账本行，否则门禁绕过（红线）
7. 禁消费 `provisional` 配额；禁线上读 env/网络/写盘
8. 对手区间/学习值默认 `score_only`/`experiment_only`，不得直接进 `param_grid`

## 六命令
- `pytest -q` 全量七层
- `python tools/boundary_scan.py` 提交前门禁
- `python tools/smoke720.py` 720 冒烟
- `python tools/print_build_id.py` 离线 BUILD_ID
- `python tools/run_episode.py --p0 <a> --p1 <b> --seed N` 对手矩阵基准（pass/random/starter 或自定 `.py`；测 reward 与时延）
- `python tools/package.py` 出包（**禁止手搓 `tar`**——会带入 `__pycache__` 且缺 `package.py`/`perf_baseline.py`）
- 提交或复盘分析前必须对相应 `replay_catalog/*.json` 运行 `audit`；开放环 replay 只能作为压力输入，不能充当胜率 oracle

## 必读索引（改机制/状态/fallback/市场分支前读 TESTING.md）
## 实验记录：每次提交填 `SUBMISSIONS.md`
