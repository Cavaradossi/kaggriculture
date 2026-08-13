# Kaggriculture — 接管复盘与可验收目标（Take‑over Review）

> 撰写：2026-08-12 接管时；基线 `git HEAD = d6b1139`（`sub/2026-08-12-b`，hybrid crop mix）。
> **2026-08-13 复核接管 @ `13c2f56`**（`codex/strategy-cluster-research`，"prototype staged cap2 spatial crew challenger"）：见 §8。
> 配套文档：基座三件套 `COMPETITION_OVERVIEW.md` / `MODELING.md` / `BLUEPRINT.md`；漂移登记见 `BLUEPRINT §16`。
> 目的：**接管代码仓库并可持续迭代提交**，把原始（混乱）的 prompt 收敛为可验收目标。

---

## 1. 仓库架构速览（代码真相）

数据流（与 MODELING §7 / BLUEPRINT §3 一致，已落地）：

```
observation
  -> state_parser.GameState        # 规范化公开/私有状态
  -> planner_day.decide()          # 日级经济：plant_caps / buy_land / hire / animal_target / *_priority
  -> scheduler_turn.build_turn_actions()  # 回合级单位动作（Hungarian 路由，ROUTING_MODE="hungarian"）
  -> market_planner.build_market_orders()  # ≤10 条市场订单 + INV-004 shed 不等式
  -> safety_layer.sanitize()       # schema/资源校验；ONLINE 零 assert，异常=>PASS
  -> agent() 返回
degrade.DegradeController          # 预算不足时按固定序剥离上层（最后才动 safety）
opponent_tracker / e6_consumer / market_impact / meta_controller  # L2/L3/L4 战略层，生产全 OFF
```

模块清单（src/agent，~3667 行）：`policy / planner_day / scheduler_turn / market_planner / state_parser / opening_book / safety_layer / degrade / budget / build_id / constants / contracts / capability / consumption / archetypes / opponent_tracker / ledger/* / lib/prices / params/*` + 战略层 `e6_consumer / market_impact / meta_controller / strategy`。

## 2. 实况健康度（接管必检）

| 检查 | 命令/来源 | 结果 |
|---|---|---|
| 边界扫描 | `python tools/boundary_scan.py` | **OK** |
| 720 冒烟 | `python tools/smoke720.py`（vs PASS） | **OK**：DONE/DONE，reward `101457.0` vs PASS，712 非空动作，t_episode 4.9s |
| 单元/集成 | `pytest -q` | 仓库基线 399–409 passed（历史记录） |
| Kaggle 提交限额 | `submission-limits --json` | `numToday=3`（今日剩 3 次）、`numTotal=10`、`numAllowedNow=2` |
| 当前 active 提交 | `submissions` | `55450941`(804.8) + `55448422`(720.6) 为 latest‑2；`55438265`(780.3) 为强 baseline / champion‑lock 目标 |

**结论**：仓库可运行、门禁绿、最新提交 `55450941` 已是当前最高分（804.8）。接管起点健康。

## 3. 文档—代码漂移（详情见 BLUEPRINT §16，已登记）

1. **D1 MELON 上限**：§3.4.1 写 26，代码 `ONE_LAND_MELON_CAP=15`。
2. **D2 WHEAT 每象限增量**：§3.4.1 写 +25，代码 `ONE_LAND_WHEAT_BONUS=9`。
3. **D3 STRAWBERRY 一地上限**：§3.4.1 写 3，代码 `ONE_LAND_STRAWBERRY_CAP=12`。
4. **D4 CARROT 一地上限**：§3.4.1 写 4，代码 1‑land=8 / 2‑land=12；`SUBMISSIONS.md` 的 `55450941` 行「12C」是 2‑land 值混写。
5. **D5 `plant_priority` 死字段**：`planner_day` 按 land 生成 `plan["plant_priority"]`，但 `scheduler_turn._crop_to_plant` 永远用硬编码 `_CROP_PLANT_PRIORITY`，**从不读取**。仅 `seed_priority` 生效。
6. **D6 目录镜像**：`e6_consumer/market_impact/meta_controller/strategy` 曾缺失于 BLUEPRINT §4 树（本次已补）。
7. **D7 双开关源**：`strategy.json` 与代码常量（`E6_ENABLED` / `ROUTING_MODE`）并存，改策略须两处查。
8. **D8 注释过期**：`scheduler_turn.py:5` 仍标 Hungarian 为「experiment」，实为生产默认。

## 4. 风险与未闭环缺口（来自文档「仍开放」）

- **PERF‑GAP**：对真人对手 reward 跌到 58–64k（对 PASS ~80–101k），约 20k 缺口；后半程路线/任务/市场响应为主缺口。
- **LOGISTICS/交付（2nd‑quadrant）**：4 种中局 DROP 变体对冠军头对头全回归（最小 −257），不晋级；单中央 shed + 共享盘吸收封顶使「不交付」对强手最优。
- **A5（melon 未进 E4 网格）**、**A4（hand 10–16 未搜）**、**η replay 校准未做**、**ROUTING‑GAP（后半程 task geometry）** 均开放。
- **champion‑lock 真相**：线上 `55450941`(804.8) 已高于 `55438265`(780.3)；win‑rate gate 仍以 `0443629`（`55438265`）为锁版本。下一轮「champion」应以当前最高分提交为基准重新锁定。

## 5. 接管工作流（固化，避免重复踩坑）

- **每次行为改动**：先跑修复后隔离门禁 `python tools/winrate_gate.py --mode file --opponent <champion-lock/main.py>`，须 `STRICTLY_BETTER` 且不破 anchor 才允许打包。
- **出包**：`python tools/package.py`（禁手搓 `tar`，防 `__pycache__`/缺 `package.py`）。
- **提交前强制**：BUILD_ID 首行打印 → `TESTING.md` 提交集 → `boundary_scan` OK → 720 满 → 0 Error → 终局可清算 → 已知回归记入 `SUBMISSIONS.md`。
- **每日配额纪律**（latest‑2 滚动）：先读 `submission-limits --json`；建议 `[候选A, 重提 champion, 候选B, 再重提 champion, 日终锁最佳安全版]`，连续 challenger 须穿插重提 champion，避免两 active 槽同时变实验版。
- **自动提交若被沙箱拒绝**：转告你手动执行 `.venv/bin/kaggle competitions submit kaggriculture -f sub.tar.gz -m "..."`（绝不下发 `~/.kaggle`）。

---

## 6. 可验收目标（原始 prompt 收敛版）

> 原始 prompt 凌乱、含多目标冲突（「了解代码」「记录偏差」「接管」「迭代提分」「沙箱可能拒提交」「优化成可验收目标」）。以下把其收敛为 **7 个带验收标准的目标**，每条可被客观验证。

### G1 — 仓库理解基线可复现  ✅ 已完成
**验收**：能仅凭仓库说出（a）入口契约（`main.py` 末位 callable、ONLINE 零 assert），（b）数据流 7 段，（c）最新提交 `55450941` 的真实作物配比与分数。
**当前状态**：达成（本报告 §1–2）。

### G2 — 文档/代码保真度维护（持续）
**验收**：每次发现代码与三份基座文档冲突，须在 `BLUEPRINT §16` 登记 `Dn` 条目（含 `file:line` 与代码真相），并在改动代码后反向更新。
**完成判据**：本报告 §3 的 D1–D8 已全部登记；后续每发现 1 处偏差即补 1 条，无「文档写了=已存在」误读。

### G3 — 仓库健康门禁常绿（每日/每提交前）
**验收**：
- `boundary_scan` 返回 `BOUNDARY SCAN OK`；
- `smoke720` 输出 `DONE/DONE` 且 `PASS seed0` anchor 不退化（基线 `101457.0`）；
- 改代码后 `pytest -q` 全绿（基线 ≥399 passed）。
**完成判据**：三项任一转红即阻断提交。

### G4 — 严格晋级门禁（每次新提交前）
**验收**：候选对 **当前 champion‑lock**（初始 `0443629`；接管后应改为当前最高分提交）经隔离 `winrate_gate`（`--mode file`，seeds 0..N 双座位）得 `STRICTLY_BETTER`（`ci_low>0.5` 且 mean/min/崩溃率不回归）；否则仅作 challenger，不替换 champion、不污染 latest‑2。
**完成判据**：无 `INCONCLUSIVE`/`WORSE` 晋级；历史 `INCONCLUSIVE` 不得再当可提交（已废止）。

### G5 — 分数稳定增长 & 排名上升（迭代目标）
**验收（滚动 7 日）**：
- 每日至少保留 1 个可复现安全版在 latest‑2，且不为覆盖而挤出稳定版；
- 新 champion 必须 G4 严格更优；公开 score 不要求逐次单调（对手抽样/重算致方差），但 **champion 锁版本分数非减**；
- 截至 09‑30 前，至少完成 1 轮针对「2nd‑quadrant 物流 / 动物效率 / 作物组合」中任一的严格门禁晋升实验。
**完成判据**：champion 锁版本每次刷新均经 G4；排名较接管起点（`55450941`=804.8）不回退。

### G6 — 配额充分利用且不浪费（运营）
**验收**：每日开工先读 `submission-limits --json`；当日配额（上限 5/日）至少用于 1 个 challenger + 穿插重提 champion；不为凑数把两个 active 槽都变实验版。
**完成判据**：单日提交 ≤5 且 latest‑2 中恒有 ≥1 个已知安全版。

### G7 — 提交链路闭环（含沙箱失败兜底）
**验收**：
- 正常路径：`package.py` → 自动/手动 `kaggle submit` → `SUBMISSIONS.md` 回填 id/score/BUILD_ID/包 SHA；
- 若沙箱拒绝自动提交：agent 输出**完整手动命令**交你执行，不静默吞错、不触碰 `~/.kaggle`。
**完成判据**：每次提交都有 `SUBMISSIONS.md` 行 + 包 SHA‑256；自动失败时有可见兜底指令。

---

## 7. 建议的下一步（接管后首轮）

1. **先修 D5/D7/D8**（低风险、纯一致性）：接线或显式降级 `plant_priority`；把 `E6_ENABLED`/`ROUTING_MODE` 收口到 `strategy.json`；改注释。均不触策略热路径，门禁可快速回归。
2. **重锁 champion**：把 `winrate_gate` 的 `--opponent` 指向 `55450941` 的锁定 worktree（当前最高分），使 G4 以真实最强版为基线。
3. **首轮实质实验**：在 G4 门禁下重测「2nd‑quadrant 专用运输 + 对手感知错峰」（LOGISTICS 缺口），或动物效率（A4/A5），任一 `STRICTLY_BETTER` 即晋级。
4. **今日配额**（剩 3 次）：1 次 challenger（上述实验之一）+ 穿插重提 `55450941` champion，遵守 G6。

---

## 8. 2026-08-13 复核接管 @ `13c2f56`（prototype staged cap2 spatial crew challenger）

> 目的：在用户要求下重新接管仓库（code review → take over `13c2f56` → 运行下一门禁）。
> 本轮焦点：把 E5-OPTION-002 的「联合 challenger」推过 `winrate_gate` 的
> **独立 seed cluster + champion 双座位** 门禁。

### 8.1 仓库实况复核（与文档对照，确认无新增漂移）

- **流水线**：`main.py → policy.agent` 经 `GameState → planner_day.decide → market_planner.build_market_orders → scheduler_turn.build_turn_actions → safety_layer.sanitize → opponent_tracker`；`degrade` 降级阶梯第 0 层，**safety 永不剥离**。ONLINE 零 assert（`agent()` 包 try/except → `empty_action()`；各 loader 永不 raise）。与 `MODELING §7` / `BLUEPRINT §3/§4` 一致。
- **路由默认**：`strategy.json:routing_mode="hungarian"`，`strategy.py:DEFAULT_ROUTING_MODE="hungarian"`；`zone` 为实验态（ROUTE-ZONE-001，OFF）。D8 已对齐。
- **`plant_priority` 死字段（D5）**：生产 `staged_cap2=false` 时 `scheduler_turn._crop_to_plant` 只用 `_CROP_PLANT_PRIORITY`，`plan["plant_priority"]` 从不读取。`staged_cap2=true` 且 `buy_land_target>1` 时才接线（1-land 仍走已验证顺序，构成 true superset，修复了「开 flag 即悄悄重排 1-land 导致 seed0 回退 ~20%」的陷阱）。**确认 D5 仍是真实现状。**
- **动物默认开**：`params/budget.json:animals.enable=true, archetype="cow_4sheep_fertilizer_bootstrap"` —— 生产即 cow+4sheep 融资原型。BLUEPRINT §15 已登记 E3 完成，非新漂移。
- **`staged_cap2` 标志默认 OFF**：`strategy.json:layers.staged_cap2=false`。**所以 `13c2f56` 在默认配置下与 cap1 字节级等价**，是 prototype；晋级前不得开启生产默认值（BLUEPRINT 晋级纪律）。

### 8.2 「联合 challenger」的精确构造（关键，避免误测）

`winrate_gate --mode file` 的 candidate 是**根目录 `main.py` 经 file-agent 加载**（读根 `strategy.json`）。
要测「联合 challenger」必须让 candidate 进入 `staged_cap2` 态——其与
`tools/_e5_joint_game.py` 的 `joint` 变体**逐参数一致**：

| 参数 | 根 `strategy.json` staged_cap2 块 | `joint` 因子筛选变体 |
|---|---|---|
| expansion_hands | 12 | 12 |
| strawberry_pre_cap/open/full | 6 / 12 / 18 | 6 / 12 / 18 |
| spatial_cluster | true | true |
| first_land_day / second_land_day | 6 / 10 | (DEFAULTS，因子筛选未覆盖→继承) |
| first/second_land_min_herd | 5 / 10 | (同上) |

⇒ 把 `strategy.json:layers.staged_cap2` 临时翻 `true`（参数块已精确等于 `joint`），
即复现因子筛选的 `joint` 配置；跑完**立即 `git checkout` 还原**，不污染生产默认值。

> 注：`first/second_land_min_herd` 在 `planner_day._staged_land_target` 中是否实际接线
> 仍属 §16.6 登记的「crew/herd 前置未实现（仅注释）」开放项；但因子筛选本就用同
> 一份参数经 `temporary_overrides` 得出 `joint` 结果，故门禁 candidate 行为与之等价。

### 8.3 下一门禁（独立 seed cluster + champion 双座位）

- Champion 锁定：`replay_catalog/champion-lineage.json` → `55455634` / `af14b0f` / `.wt_fert_base/main.py`（cap1，3 层全 off，无 `staged_cap2` 键 → 默认 cap1）。
- 命令：`python tools/winrate_gate.py --mode file --opponent .wt_fert_base/main.py --seeds 3,4,5,6,7,8,9,10 --out-json replay_catalog/references/joint_vs_champion_seedcluster.json`（seeds 独立于因子筛选用的 0,1,2；默认双座位 mirror）。
- 判据：`STRICTLY_BETTER` = Wilson `ci_low > 0.5` 且 `mean/min` 不回退；否则 `WORSE`/`INCONCLUSIVE`，candidate 不得替换 champion、不得进 latest-2。
- 状态：**已完成 — VERDICT = WORSE（未晋级）**。结果见下表，已同步写入 `BLUEPRINT §16.6` 的「下一门禁」行。

| 项 | 值 |
|---|---|
| VERDICT | **WORSE**（未晋级；candidate 不得替换 champion、不得进 latest-2、不得提交） |
| seeds | 3,4,5,6,7,8,9,10（独立 cluster，避开因子筛选用过的 0,1,2） |
| 双座位 | 是（mirror） |
| games / wins / draws / losses | 16 / 1 / 0 / 15 |
| independent_clusters / wins / draws / losses | 8 / 0 / 0 / 8 |
| seed_clustered_score | 0.000 |
| Wilson95% | [0.000, 0.324]（远低于 0.5） |
| mean_cand / min_cand | 77574.7 / 39988.0 |
| crashes | 0（运行干净，纯胜率落败） |
| 证据 JSON | `replay_catalog/references/joint_vs_champion_seedcluster.json` |

**判定与处置**：联合 challenger（staged_cap2 + 草莓 6→12→18 + 空间聚类 + 12-hand crew）在配对胜率上
**显著劣于** cap1 冠军 `55455634`：8 个独立 seed cluster 全负（0/8），Wilson 上界 0.324 < 0.5。
这与 BLUEPRINT §16.6 复核结论一致——「扩地本身对精英对手中性偏负，须补齐 crew 缩放、cohort、维护预算
和运行时 cap1 fallback 后再复验」；ROUTE-ZONE-001 已完成独立实验但未达 throughput 目标，继续保持 OFF，
不能把它列为联合方案的必需组件。单因子筛选里它只赢 `pass`（133k vs 123k），
但 `pass` 远弱于真实冠军，不能作为晋级证据（D12 治理教训：门禁≠LB，须以真实对手胜率为据）。
⇒ 按 G4 晋级纪律，**联合 challenger 不晋级、不打包、不提交**；生产 `staged_cap2` 维持 `false`（已 `git checkout` 还原，未污染默认值）。下一轮若再攻 throughput 缺口，应从「种植簇空间布局」或 E5 联合 option 的其余未实现组件切入，且须以独立 seed cluster + champion 双座位门禁复验。

### 8.4 治理结论

- 文档保真度：**高**。BLUEPRINT §16（D1–D14）是当前可信漂移登记的单一真源；本次复核未发现文档之外的新偏差（D5 死字段、hungarian 默认、动物默认开均已在册）。
- 健康门禁：`tools/boundary_scan.py` → **BOUNDARY SCAN OK**（13c2f56 复测）。`smoke720` / `pytest` 沿用历史基线（≥399 passed）。
- 接管判定：仓库可运行、门禁绿、champion 锁定溯源清晰（`af14b0f`/`55455634`）。可进入「联合 challenger 门禁」阶段。
