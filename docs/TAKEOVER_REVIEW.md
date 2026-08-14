# TAKEOVER_REVIEW.md — Codebase Takeover Code Review

> 作者：AI takeover review · 时间：2026-08-14 (Asia/Shanghai) · 基线 commit：`b4fe134` (HEAD, `codex/strategy-cluster-research`)
> 目的：在「了解代码全貌」之后，给出接管（takeover）视角的 code review，供后续实施直接消费。**本文是过程/接管道具，使命完成后可被归档，但当前仍是接管事实源。**
> 文档不是真理：凡代码与本文/其它文档不一致，以代码为准，并在本文 §4 登记差异。

---

## 1. 接管结论（Verdict）

**可以接管。** 代码库是一个成熟的、确定性规则型（非学习）agent，模块边界清晰、治理严格、445 项测试全绿。没有发现阻断接管的致命 bug。接管后实施的真实工作量在「研究层」（见 §5），不在「工程修复」。

接管者必须守住的三条红线（来自 BLUEPRINT / RESEARCH）：
1. **`main.py` 的 `agent` 必须是模块作用域最后一个可调用绑定**（SUB-001 教训：曾被 `print_build_id` 抢占，720 回合全 PASS）。
2. **任何 feature-flag 层默认 OFF**，上线前必须过 BLUEPRINT 双门（mean + min 不回退 on frozen replay pool）。ONLINE 绝不 raise。
3. **提交前验收四件套**：`pytest` + `boundary_scan` + `smoke720`` + package audit + BUILD_ID echo 必须全过；latest-2 必须保持 `{challenger, champion}`。

---

## 2. 回归基线（Regression Baseline）

| 项目 | 结果 | 备注 |
|---|---|---|
| `pytest -q` | **445 passed** (347.21s) | 2026-08-14 第二次全量；RESEARCH.md 旧记为 444，见 §4-D1 |
| `boundary_scan` | 文档记 `BOUNDARY SCAN OK` | 接管后首次提交前须重跑确认 |
| `smoke720` | 文档记 `127065/3000`、714 非空动作、双方 DONE | 同上，须重跑确认 |
| `main.agent` 末位绑定 | 已确认（见 §4-D3） | SUB-001 已缓解，`tools/package.py` 构建期强制校验 |

---

## 3. 架构地图（Runtime Module Map）

| 模块 | 职责 | 接管要点 |
|---|---|---|
| `main.py` | 入口 shim；`KAGG_AGENT=l0`→`l0_starter`，否则 `policy.agent`；`agent` 末位绑定 | 不得重排绑定顺序 |
| `src/agent/policy.py` | `agent(obs, cfg)`；per-seat `_Session`、`DegradeController`；编排 `decide→opening→market→turn→sanitize`；`_track_opponent`(E6) | ONLINE 永不 raise → `empty_action()` |
| `src/agent/state_parser.py` | `GameState` 防御式归一化 observation；`tile/quadrant_of/is_unlocked/unit_positions/shed/seeds/money/price/...` | 所有下游只读入口 |
| `src/agent/planner_day.py` | `decide()` 返回 plan dict；大量 flag-gated 分支（`_staged_land_target`、`_staged_animal_targets`、`_cohort_commitment_allowed`、`_plant_deadline`） | 生产走 `staged_cap2` 分支 |
| `src/agent/market_planner.py` | `build_market_orders()`；SELL 先于 BUY（INV-004）；`SELL_CAP_PER_TURN=16`、`HIRE_ORDERS_PER_TURN=5`、`LIQUIDATE_FROM_DAY=28`；`_enforce_shed_inequality` | 订单发射的唯一来源 |
| `src/agent/scheduler_turn.py` | `build_turn_actions()`；per-unit `_unit_action`（harvest→water→fertilize→weed→plant/build→animal→fertilizer→move）；`_routing_tasks()`（hungarian/legacy/greedy/zone）；`_behavior_context()` 解析 P0 knobs | 935 行，最大模块；层 OFF 时 books 字节不变 |
| `src/agent/safety_layer.py` | `sanitize()` 幂等 schema/可行性清洗；`_clean_unit`/`_clean_market`（INV-005 钳制 SELL 至 shed） | 永不 raise |
| `src/agent/strategy.py` | feature-flag 层；`load()` 合并 `params/strategy.json` 与 `PARAM_DEFAULTS`；RunMode-aware；`temporary_overrides()` | 所有层默认 False |
| `src/agent/params/strategy.json` | **生产配置**：`routing_mode=hungarian`、`staged_cap2=true`、其余 OFF | 权威源；见 §4-D2 |
| `src/agent/params/budget.json` | `cash_reserve=0`、`shed_buffer=10`、`animals.enable=true, archetype=cow_4sheep_fertilizer_bootstrap`、`perf_budget_s` | 覆盖 budget.py DEFAULTS |
| `src/agent/constants.py` | 钉死常量：`LAND_PRICES=[1000,2000,4000]`、`HANDS_PER_DAY=10`、`CROPS`、`hire_cost()`(Fib memo)、`is_production_day/is_fertilizer_day`、`MARKET_BASE/ABSORB`、`SHOPS` | HIRE-FIB-001 / FERT-ONESHOT-001 / LABOUR-CEILING 注释详尽 |
| `src/agent/archetypes.py` | `FERTILIZER_BOOTSTRAP`（COW1+SHEEP4, WHEAT5+MELON5）；name 与 budget.json 一致 → **生产已启用 mixed-herd bootstrap** | 这是 champion 行为 |
| `src/agent/opponent_tracker.py` | `OpponentTracker` 市场库存守恒推断区间；`TRACKED=[WHEAT,FERTILIZER,MELON,STRAWBERRY,TOMATO,CARROT]`；`confidence()` 门控 L3 | E6 信号源 |
| `src/agent/ledger/*.py` | `core`（价格/吸收/作物周期/时间线评分）、`absorption`（镇吸收，1.32.6 multiset）、`animal`（钉验动物经济锚）、`param_grid`（E4 离线联合搜索）、`timeline`（日级经济模拟） | 离线 oracle，ONLINE 不进热路径 |
| `src/agent/lib/prices.py` | **价格唯一真源** `_MARKET` 完整表 + `price_for/price_path/sale_price_path` + 前缀缓存 | LED-001/002 锚 |
| `src/agent/routing.py` | 分配 kernel：`hungarian_assignment`（O(U²(T+U))）、`greedy_assignment`、`zone_assignment`；`unit_home_quadrant` 跨回合稳定 | zone 模式在单象限下与 hungarian 字节同 |
| `src/agent/l0_starter.py` | 官方 starter 胡萝卜循环冻结基线；`KAGG_AGENT=l0` 启用 | E2 对照基线 |
| `src/agent/contracts.py` | `RunMode` 枚举、`empty_action()`、钉死容量常量 | INV 常量集中处 |
| `src/agent/capability.py` / `consumption.py` | `CAP_ID` 三态（verified/version_specific/unresolved）+ 消耗门（`can_score`/`can_enter_param_grid`） | 防未验证机制被当无条件 ROI |
| `src/agent/degrade.py` | `DegradeController` + `LADDER`（l3_deny→opponent_interval→candidate_rescore→cached_l1_plan） | 安全不在梯级内 |
| `src/agent/build_id.py` | `compute_build_id()` 内容哈希 `t`-form VCS7（无 .git/subprocess） | 漂移检查点 |
| `src/agent/opening_book.py` | `_DAY0` 49 步钉验 replay（episode 91600096）bootstrap | day0/1/2 |
| `src/agent/e6_consumer.py` | L3 对手流消费：`apply_production`（对手净买 WHEAT→护饲/现金）、`sell_hold_products`（对手净卖→捂售） | **OFF**，A/B 关 `production_enabled:false` |
| `src/agent/market_impact.py` | L2 共享价协调：每产品每回合 SELL 上限；仅对手驱动的 glut 才节流 | **OFF** |
| `src/agent/meta_controller.py` | L4 锦标赛 meta：领先→`safe`、落后→`risk`（多扩一象限）、中段→`neutral` | **OFF** |

---

## 4. 文档↔代码差异登记（Doc-vs-Code Divergences，忠实记录）

### D1 — 测试数 444 vs 445
RESEARCH.md §1「代码质量」记 `444 passed`；2026-08-14 第二次全量 `pytest -q` 实测 **445 passed**（347.21s）。差异 +1，疑为文档之后新增测试或文档当时为 stale。**不作为策略回归**——仅记录基线校正。

### D2 — `strategy.py` PARAM_DEFAULTS 与 `strategy.json` 不同
`strategy.py` 内 `L_STAGED_CAP2` 默认 `max_paid_land=3 / wheat_full_cap=40 / melon_early_cap=20`，而 **`params/strategy.json`（权威）为 `max_paid_land=2 / wheat_full_cap=50 / melon_early_cap=15`**。`load()` 以 JSON 覆盖 DEFAULTS，故生产行为以 JSON 为准，二者一致无 bug；但接管者若只改 `strategy.py` DEFAULTS 会误以为改了生产——**生产变更必须改 `strategy.json`**。

### D3 — `agent` 末位绑定（已确认安全，非差异，登记为已验证）
`main.py` 第 41 行 `def agent(...)` 确为模块末位可调用；`tools/package.py` 构建期校验「末位 + 两参数」。SUB-001 已缓解。接管者不得在此文件新增可调用绑定于 `agent` 之后。

### D4 — champion 不在 latest-2 安全槽（关键运营差异）
RESEARCH.md §1 明确：champion `55475353`（~931.4，commit `6ad08fe`）**不在** latest-2 `{55498624, 55476302}`（926.1 / 868.8）；`55476302=868.8` 明显弱于 champion。文档 §8 规定「下一次线上动作应优先重提 champion 恢复安全槽」。此为已登记、待执行动作（见 §6）。

### D5 — `day_indexed_ledger` 返回的 `route` 是占位 stub
`ledger/timeline.py` 末行 `return {..., "route": route_bounds(0, 1)}` 为占位；真实 route 分析在 `ledger/core._timeline_score` 内用 `route_bounds(task_count, 1+active_hands[day], 0.510)`。任何读取 `ledger["route"]` 的代码会被误导。当前无热路径消费它；标记以防后续误用。

### D6 — BUILD_ID 漂移检查点
RESEARCH.md §1 记生产 BUILD_ID `0.1+t068924b.07ad3a03.8b39324d.c1660af2.edf789dc`（caps/ledger/budget/strategy 内容哈希）。本次接管**未改动代码**，BUILD_ID 应仍有效；但凡后续任何代码/参数变更，必须在提交前重跑 `print_build_id()` 验证，避免漂移（hard error 治理）。

---

## 5. 接管风险 / 薄弱点（Takeover Risks）

| ID | 风险 | 严重度 | 缓解 / 接管动作 |
|---|---|---|---|
| R1 | 研究层（market_impact / e6_consumer / meta_control / spatial_cluster / terminal_crew / behavioral_search / planner_behavior / route_zone）全部 OFF；若未经双门直接翻 ON，会改写 `HEALTHY_SEED0_REWARD` 锚 → 回退 | 高 | 翻 ON 前必须跑 `src/agent/experiments/results` 双门；DEFAULTS 字节不变不变量由 `if layer OFF` 守卫保证 |
| R2 | `build_param_grid` detailed 路径重（~4k 候选 × 30 天 ledger），模块级 `_DETAILED_CACHE` 全局缓存 | 中 | ONLINE 走 `detailed=False` 快速 proxy；禁止在热路径 import detailed 路径 |
| R3 | `score_candidate` 对手区间路径假设 `Q_buy_opp`/`Q_sell_opp` 键齐备，malformed 会 KeyError | 低 | 仅离线用；如需在线消费须加 try/except 或 schema 校验 |
| R4 | `meta_controller.adjust_plan` 读 `plan.get("buy_land_target",1)` 与 `plan.get("buy_land",0)` 两键；须与 scheduler 消费键一致 | 低 | 层 OFF 当前无影响；翻 ON 前核对 key 一致性 |
| R5 | `budget.py` DEFAULTS（step0=0.5/normal=0.05）被 `budget.json`（step0=0.90/normal=0.30）覆盖 | 低 | 文件优先，符合预期；变更预算须改 json |
| R6 | 榜首 ~3245 vs 我方 ~931（≈3.5× BT 分差）；仅靠 cap/清算微调不足以夺冠 | 高（战略） | 研究目标须回到强对手胜率与生产吞吐，而非单局余额（RESEARCH §1 / Q5 / §4） |

---

## 6. 下一步动作（operator-in-the-loop；沙箱禁止自动上传）

### 6.1 立即（推荐）：恢复 champion 到安全槽
文档 §8 规定从 commit `6ad08fe` 重建、完整验收后重提 champion，使 latest-2 = `{champion, 55498624}`。

> ⚠️ 以下命令由**用户手动执行**（沙箱阻止 AI 上传；且重建会切换工作树到旧 commit，须用户确认）。

```bash
cd /Users/minerva/Downloads/Kaggriculture
git stash                       # 保护当前未提交改动（当前应为空）
git checkout 6ad08fe            # 切到 champion 构建点
.venv/bin/python tools/package.py -o /tmp/champion_6ad08fe.tar.gz
# 提交前验收四件套（在 6ad08fe 下跑）：
.venv/bin/python -m pytest -q
.venv/bin/python tools/boundary_scan.py
.venv/bin/python tools/smoke720.py
.venv/bin/python tools/package.py   # 触发 BUILD_ID echo + package audit
# 验收全过后再上传：
.venv/bin/kaggle competitions submit kaggriculture \
  -f /tmp/champion_6ad08fe.tar.gz \
  -m "restore champion 55475353 from 6ad08fe (safe-slot recovery)"
git checkout codex/strategy-cluster-research   # 回到集成分支
git stash pop                  # 如有改动
```

当前额度：`numToday=1, numTotal=18, numAllowedNow=4`（2026-08-14 查询）。每日剩余额度**不是必须消耗的 KPI**（RESEARCH §8）。

### 6.2 后续实施（subsequent implementation）的真实工作量
代码工程已成熟；差距在研究层与吞吐：
- **PERF-GAP / ROUTING-GAP**：中段路线/任务调度（Top-10 与我方 work/move 比例、扩张田变现、后半程任务时序）。
- **A4 / A5 / LOGISTICS**：扩地/crew 融资耦合、日级滚动调度、清算时序。
- 蒸馏路线已被证伪部分前提（RESEARCH §3）：须独立 train/val/holdout seed + 对手分层 + 闭环 rollout 反事实标签，不把 replay 相关性当价值。

---

## 7. 接管验收清单（Takeover Acceptance）

- [x] 全量代码阅读（21+ 核心模块 + 三份基座文档 + RESEARCH/SUBMISSIONS）
- [x] 回归基线：445 passed
- [x] 架构地图建置（§3）
- [x] 文档↔代码差异登记（§4，D1–D6）
- [x] 接管风险登记（§5，R1–R6）
- [x] 下一步动作与命令就绪（§6，operator-in-the-loop）
- [ ] 用户手动恢复 champion 安全槽（待执行）
- [ ] 首次提交前重跑 boundary_scan + smoke720（待执行）
