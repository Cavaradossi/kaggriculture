# SUBMISSIONS.md

| date | kaggle id | tag | git | caps/env | pool hash | 摘要 | 本地指标 | 已知缺口 | 线上状态 |
|------|-----------|-----|-----|----------|-----------|------|----------|----------|----------|
| 2026-08-11 | 55422258 | sub/2026-08-11-b | bdb5889 | 1.32.6/fb9215c5 | 7d69e63b | **verify: 动物扩张 5→13 线上验证**：仅 planner_day/scheduler_turn/market_planner 接入 day 索引 animal_target（5→13 by day24），草莓/TOMATO 仍未实现；BUILD_ID 沿用 bdb5889 | 354 passed；冻结池 24/24 DONE，our mean 59,436 / opp 130,041、0 win（开放环仅方向性）；seed0 vs PASS = 80,825 命中 golden | 仍无 STRAWBERRY/TOMATO；后半程种植峰值 35–36 vs 顶尖 58–62；SELL 84–104 vs 顶尖 165–207；冻结池仍 0 胜 | **COMPLETE**：CLI API 于 2026-08-11 显示 public_score=735，相对 55413748（616.5） +118.5 / +19.2%；9 局回放实测动物全 13、胜率 5/9=56%、作物 CARROT,MELON,WHEAT |
| 2026-08-11 | 55413748 | sub/2026-08-11-a | 84d490f | 1.32.6/fb9215c5 | 7d69e63b | **live recovery candidate**：修复混合 PASTURE 主类型、shed-access 动物饲喂、同格重复动作、WHEAT 永久锁仓、统一 working-capital、真实种植 deadline、day-29 `HARVEST→DROP→SELL` 与无效雇工；BUILD_ID `0.1+84d490f.07ad3a03.6b188456.c1660af2` | 354 passed；BOUNDARY/SMOKE720/PERF/PACKAGE 全过；PASS seed0=76,222；冻结池 24/24 DONE、mean=55,039、min=40,708；71.6 KiB/48；包 SHA-256 `9aa615a5...fa4be4c` | 高分动作池为开放环压力源，不能解释真实胜率；ROUTING-GAP、A4/A5、η、E6 consumer 仍开放 | **COMPLETE**：CLI API 于 2026-08-11 显示 public_score=616.5（动态值，以线上为准；上传时间 `2026-08-10 18:19:53 UTC`） |
| 2026-08-10 | 55405320 | sub/2026-08-10-b | ce45fd0 | 1.32.6/fb9215c5 | 7d69e63b | **诊断提交**：入口已修复；live `1 cow + 4 sheep` fertilizer 融资开局；土地上限 1；纳入 E4 schema-v1 时间线修复、六局回放压力池和价格差分测试，但未把 crop-only E4 winner 覆盖到 live 策略 | 333 passed；BOUNDARY/SMOKE720/PERF/PACKAGE 全过；62.9 KiB/44；包 SHA-256 `89defbfe...a03d` | E4 动物行未进统一 quota；E5 cap=0/1 动态门禁、E6 消融、终局物流和在线匹配 reward A/B 仍开放 | **COMPLETE**：CLI API 于 2026-08-11 显示 `public_score=477.5`（动态值，以线上为准；上传时间 `2026-08-10 11:42:34 UTC`） |
| 2026-08-10 | 55397849 | sub/2026-08-10-a | fbd29c3 | 1.32.6/fb9215c5 | — | **【作废：入口未接线，全 720 回合空动作】** WHEAT16+CARROT8+land1（E4 `param_grid` 胜出候选 `WHEAT16+CARROT8+fert0/hands0/seed_cost320/buy_land:1`，`winner_terminal=20914.0 ≥ baseline=13645.0` + E5 `BUY_LAND` live + E6 对手追踪器，观测性挂载）；**本轮将引擎从 1.32.4 重钉至 1.32.6（upstream `1fa13d78`，逐字节一致），重建吸收账本（center_interval=24），接线 INV-004，补 CAP-005/006/INV-002/crop-lifecycle 测试；E4/E5/E6 已基于 1.32.6 重验翻回 `done`** | 266 passed, 720 OK, PACKAGE 39.0 KiB/38 | 见下「已知缺口」 | **COMPLETE / 已作废**：首次记录 `public_score=372.9`，2026-08-10 CLI API 当前返回 `217.6`（疑似赛方重算，动态值以线上为准）。三局 replay（91554731 / 91555655 / 91557526）reward 均恰为 `3000.0`＝初始现金分文未动，对手 54387 / 28266 / 37849。**根因非策略，而是入口绑定顺序，见下「事故复盘 SUB-001」** |

> **命名说明**：本次不打 `final/*`——截止 09-30 尚有 5 个开放缺口（INV-011/LED-001、E2E-003/004、A5、A4、η），且 Kaggle 终评取**最后 2 次**提交进 Bradley-Terry，故用蓝图既有 `sub/YYYY-MM-DD-a` 普通提交命名；`bt/1`/`bt/2`（Bradley-Terry 入围提交）留待截止日前锁定末两次时再打。详见 BLUEPRINT §11。
| （回归基线） | — | baseline/v0.1 | 52d3abe | 1.32.6/fb9215c5 | — | pure-crop 16W+4C | 50 passed（历史，已按 1.32.6 重跑） | 无 | 历史 |

> **历史口径说明**：首行中的 E4/E5/E6 `done` 是该次提交时的结论，后续经官方解释器差分和独立消融判定为 false green；当前状态以下方“仍开放”和 `MODELING.md` B.4 为准。

## 事故复盘：`SUB-001` 入口绑定顺序（2026-08-10）

**现象**：55397849 三局全部 720 回合零动作，终局 reward 恰为 3000.0（初始现金），状态 `DONE`（非 `ERROR`），agent log 无任何 stderr，每回合耗时 ~10ms，每步打印一行 `BUILD_ID=`（step 0 打印两次）。

**根因**：`kaggle_environments.agent.get_last_callable` 按**位置**而非名字取 agent：

```python
return [v for v in env.values() if callable(v)][-1]   # agent.py:64
args = args[: agent.__code__.co_argcount]              # agent.py:153/172
```

当时的 `main.py` 先绑定 `agent`、后绑定 `print_build_id`，于是 Kaggle 选中了 `print_build_id`（`co_argcount=0`）→ 截参为零 → 每回合调用它、打印 BUILD_ID、返回 `None` → `None` 非合法动作 → 引擎替换为缺省 `{"farmer":["PASS"],"hands":[],"market":[]}`。全程**没有任何异常**，所以 `policy.agent` 的 ONLINE 兜底从未触发，`GameState` 的防御式解析也与此无关。step 0 的双份 BUILD_ID 正是 `get_last_callable` 先 exec 模块（缓冲后回显）、再作为 agent 调用一次所致。

**为何 266 个测试全绿**：所有既有测试与 `tools/package.py` 冒烟都按名字取函数（`from main import agent` / `main.agent(obs, cfg)`），绕过了 `get_last_callable`。冒烟仅校验动作 dict 含 `farmer/hands/market` 三键——而引擎缺省 PASS 同样满足该 schema，构成双重假绿。

**修复**：
1. `main.py` 改为 `agent` 为模块作用域**最后**绑定的 callable，实现委托给 `_agent_impl`；文件顶部写明该约束与本次事故。
2. `tools/package.py` 冒烟改为**按位置**取 agent（复刻 `get_last_callable` 语义），并新增两条断言：被选中者必须为 `agent/2`；step 0 动作不得等于引擎缺省 PASS。已用旧版 `main.py` 反向验证守卫确实 FAIL（`selected='print_build_id' argcount=0`）。
3. 新增 `tests/t0_contract/test_submission_entrypoint.py`（6 例）与真实线上观测夹具 `tests/fixtures/server_obs_step0.json`。

**修复后实测**（`env.run` 走真实文件 agent 路径，seed=250185118 自博弈）：461/720 回合产出真实动作，reward `4555.0`（此前恒为 3000.0）；`272 passed`；`BOUNDARY SCAN OK`；`PACKAGE OK`（`kaggle-selected callable : agent/2`）。

**遗留**：4555 相对同 seed 对手的 54387 仍有约 12x 差距，259/720 回合仍为 PASS。这是**策略与调度**问题，与本次入口缺陷无关，另行处理——见「已知缺口」。

## 已知缺口（提交前须知晓，不阻塞提交）

### 本轮已关闭（2026-08-10 引擎重钉 1.32.6）
- `INV-004`：已接线进 `market_planner.py`（:70、:157）生产路径，不再"零调用"；覆盖见 `tests/t3_consumption/test_consumption.py`。
- `CAP-005` / `CAP-006`：已补测试（`tests/t3_consumption/test_consumption.py` cap005/cap006），版本特定哈希匹配与 schema 损坏 fail-closed 均覆盖。
- `INV-002`（Top-10 市场截断 `MAX_MARKET_ORDERS=10`）：已接线（`market_planner.py:170`）并覆盖（`tests/t0_contract/test_schema.py`）。
- `tools/ledger/build.py`：经证据关闭——`budget.json` 无 size-cap 键、代码中无 pack 依赖、既有 `LEDGER_SHA8` 用源码树哈希已满足版本治理，无需新建序列化（BLUEPRINT §7）。
- `E4`（2026-08-11）：`1 cow + 4 sheep` 经 quota 重建进入与作物相同的逐回合 cash/task/feed/fertilizer/product 时间线；972 候选中 33 feasible，动物候选胜出。名义 67,692 仅是 mean-field 可行性分数，不是 live reward 预测。
- `E5`（2026-08-11）：cap 0/1 × 10 seeds × 玩家换位 × reactive cap-1 champion 共 40 局；cap1 平均 reward +1,029.2、margin +1,873.75，关闭并冻结生产上限 1。
- `E6` 消融（2026-08-11）：修复上一日区间跨 day boundary 丢失后完成 84 局。`12/*` 与 off 无可观测差异，`6/5` 在 pressure replay 上 seed-dependent；消费者拒绝晋级并默认关闭，tracker 继续观测。
- 在线匹配（2026-08-11）：接入真实任务与每单位 FEED/PLACE/PICKUP 背包兼容，完成 constrained greedy/Hungarian reward A/B；二者均未过门禁，生产继续 `legacy`。
- 恢复期与终局物流（2026-08-11）：修复混合 PASTURE 主类型、shed-access 动物饲喂、同格重复动作、WHEAT 永久锁仓、种植 deadline、day-29 `HARVEST→DROP→SELL` 和无效雇工；统一 land/seed working-capital 门槛。

### 仍开放
- **`PERF-GAP`（仍开放）**：恢复期修复后，对 PASS seeds 0..4 为约 `76.2k/75.7k/77.4k/66.4k/64.2k`；exact self-play 为约 `50.2k:48.9k / 48.3k:59.6k / 37.9k:37.9k / 66.1k:53.4k / 56.3k:57.9k`。冻结 6 场 replay 的 24 个 seat/side 组合全 DONE，己方 mean 55,039、median 55,137、min 40,708，但对开放环高分动作池仍为 0 胜；后半程路线、任务定义与市场响应仍是主缺口。
- ~~`INV-011` / `LED-001`~~：已新增针对官方解释器的 9 产品价格曲线、BUY/SELL 方向和作物生命周期差分测试。
- ~~`E2E-003` / `E2E-004`~~：已改为真正 exact self-play、少 1 melon seed 的 live 参数扰动，并加入冻结高分 opening 对手。
- `A5`：melon 以 129.1/格·日为筛选锚点首位，但 E4 `param_grid`（`_E4_CROPS`）从未搜索（仅 WHEAT/CARROT）。
- `A4`：§A.1/A.3 的 hands 10–16 雇佣分析仍未经搜索；统一 E4 只覆盖 `hands ∈ {4,6,8}`，动物 winner 为 4 hands，不能外推更大 crew。
- `η` replay 校准未执行（§4.1，状态 open）。
- `ROUTING-GAP`：真实约束与 reward A/B 已完成，但 constrained greedy/Hungarian 均未晋级；后半程 task geometry、weed 路径和 deadline-aware 小窗口流仍开放。
- `E6-CONSUMER`：消融已关闭且默认 off；尚无通过门禁的阈值/切换量，不能宣称 opponent-aware 策略收益。

### 实验：土地上限 A/B（2026-08-11）
- **问题**：顶级选手统一开 2 块地（3 象限 `['NW','NE','SW']`），我方被 `ANIMAL_MAX_EXTRA_LAND=1`（planner_day:94）+ 账本 `want=_land_winner_buy()=1` 双钉死在 1 块（2 象限 `['NW','NE']`）。直接放开上限能否增产？
- **方法**：进程内 monkeypatch `planner_day.ANIMAL_MAX_EXTRA_LAND=2` 且 `_land_winner_buy()=2`（同时放开两道天花板，不落仓库），vs PASS 与自博弈对照 seed 0–3。
- **结果**：第 2 象限（SW）**确实买到且中局已种上**（day20 总 tile 40→64、已种 25→41，无空田）；但收益**不升反降**——vs PASS 均值 `80384(cap1)→79016(cap2)`（−1.7%），自博弈 `101.6k→90.5k`（−11%）。
- **根因**：非「种不上/养不活」，而是**作物组合未随农场扩大而优化**——扩地后多出的 16 块田仍倒进已饱和的 MELON/WHEAT（MELON 吸收 ~150 单位即触底价），且 STRAWBERRY 仍被钉在 token 3、TOMATO 8，未做吸收感知的多样化；2000 地价 + 饱和边际产出无法回收。
- **结论**：**不能只抬上限**。土地是乘性杠杆，但必须先有「吸收感知的作物组合（含 STRAWBERRY）」才能 monetize 第 2 象限。→ 先做 P1（STRAWBERRY + 作物组合多样化），再在同一改动下重跑本 A/B；若 cap2 届时转盈，再捆绑抬 `ANIMAL_MAX_EXTRA_LAND` 与 `_land_winner_buy` 账本胜者参数。

#### P1 落地（2026-08-11）
- **改动**（`planner_day.decide` + `constants._CROP_PLANT_PRIORITY` + `scheduler_turn._crop_to_plant`）：
  - **STRAWBERRY 入组合**：1-land 维持回归安全值 3；2+ land 按 `extra = land−1` 扩为 `3 + 9·extra`（不再是 token 钉死 3）。
  - **MELON/TOMATO/CARROT 上限改为吸收感知**：MELON 钉死 26（仅 town center 吸收 ~1/天、~150 单位即触底价，多扩张只崩价）；CARROT `4·land + 4·extra`、TOMATO `8 + 2·extra`，随 land 数扩张而非倒进饱和带。
  - **新增 per-plan `plant_priority`**：1-land 维持 `MELON→WHEAT→CARROT→TOMATO→STRAWBERRY`；2+ land 改为 `MELON→STRAWBERRY→CARROT→TOMATO→WHEAT`，使扩张田真正多样化而非被 WHEAT 填充吞没；scheduler 与 `market_planner._allocate_seeds` 共用该字段（caps 既驱动种植也驱动买种）。
- **回归安全**：1-land 与 golden 完全一致，seed0 reward = **80825**（无回归，`test_degrade_is_inert_on_a_healthy_episode` 通过）。
- **土地 A/B 重测（同改动下，seeds 0–4）**：cap1 均值 **81957** vs cap2 均值 **77783（−5.4%）**，2-land 仍不转盈——扩地田仍被 WHEAT/MELON 主导、多样化增量不足以回收 2000 地价。故 `ANIMAL_MAX_EXTRA_LAND=1` 维持冻结。原单 seed 守护测试（`rewards[1] > rewards[2]`）因 seed0 翻转（82567 > 80825）而改为**均值守护**（seeds 0–4），见 `tests/t2_ledger/test_e5_land.py`。
- **下一步**：抬土地上限需先做「扩张田专用配比」（如纯 STRAWBERRY/CARROT 象限、独立滴卖节奏），而非复用 1-land 混合；届时再捆绑抬 `ANIMAL_MAX_EXTRA_LAND` 与 `_land_winner_buy` 账本胜者参数并重测。
