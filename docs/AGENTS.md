# AGENTS.md — Kaggriculture agent 约束卡

## 仓库地图
- `main.py` 提交入口；`src/agent/{policy,l0_starter,scheduler_turn,market_planner,safety_layer,planner_day,state_parser,opponent_tracker,archetypes,degrade,build_id,budget}.py` 流水线
- `src/agent/ledger/{core,absorption,animal,param_grid}.py` 单一账本源（价格/吸收/动物/网格）；`src/agent/lib/prices.py` 价格前缀缓存
- `src/agent/params/{caps,budget}.json` 冻结真源；`experiments/prereg/{e4_l2b,e5_land,e6_opp}.json` 预注册
- `tools/*` 离线工具（不进提交包）：`package.py`(出包)/`perf_baseline.py`(基线)/`boundary_scan.py`(门禁)/`smoke720.py`(720 冒烟)/`run_episode.py`(对手矩阵基准)/`print_build_id.py`(BUILD_ID)/`calibrate_opp.py`(E6 标定)/`pin_env.py`
- `tests/t0..t6_*` 七层测试（当前 216 passed）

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

## 必读索引（改机制/状态/fallback/市场分支前读 TESTING.md）
## 实验记录：每次提交填 `SUBMISSIONS.md`
