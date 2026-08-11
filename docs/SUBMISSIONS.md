# SUBMISSIONS.md

| date | kaggle id | tag | git | caps/env | pool hash | 摘要 | 本地指标 | 已知缺口 | 线上状态 |
|------|-----------|-----|-----|----------|-----------|------|----------|----------|----------|
| 2026-08-11 | 55422258 | sub/2026-08-11-b | bdb5889 | 1.32.6/fb9215c5 | 7d69e63b | **动物扩张 5→13 线上验证**：旧 target 约 day16 才到 13，且同回合 snapshot race 偶发超建；该线上包尚未包含本轮 day5–11 加速扩群、严格 structure commitment 和 seed-priority 修复 | 完整 catalog 29 局，其中 28 局真实匹配：12/28 胜，平均余额 66,126；另 1 局 Hoo Woo 自博弈不计胜率；我方 28/28 均为 2 象限 | 后半程峰值作物仍约 35–36；对手在 28 局中的最终象限分布为 1/2/3/4 = 4/8/12/5，说明 production cap=1 与强手常见双扩地存在结构差距 | **COMPLETE**：2026-08-11 catalog 快照 `public_score=663.0`，高于 55413748 的 619.9；动态分数以 Kaggle 实时显示为准 |
| 2026-08-11 | 55413748 | sub/2026-08-11-a | 84d490f | 1.32.6/fb9215c5 | 7d69e63b | **live recovery candidate**：修复混合 PASTURE 主类型、shed-access 动物饲喂、同格重复动作、WHEAT 永久锁仓、统一 working-capital、真实种植 deadline、day-29 `HARVEST→DROP→SELL` 与无效雇工；BUILD_ID `0.1+84d490f.07ad3a03.6b188456.c1660af2` | 354 passed；BOUNDARY/SMOKE720/PERF/PACKAGE 全过；PASS seed0=76,222；冻结池 24/24 DONE、mean=55,039、min=40,708；71.6 KiB/48；包 SHA-256 `9aa615a5...fa4be4c` | 高分动作池为开放环压力源，不能解释真实胜率；ROUTING-GAP、A4/A5、η、E6 consumer 仍开放 | **COMPLETE**：CLI API 于 2026-08-11 显示 public_score=616.5（动态值，以线上为准；上传时间 `2026-08-10 18:19:53 UTC`） |
| 2026-08-10 | 55405320 | sub/2026-08-10-b | ce45fd0 | 1.32.6/fb9215c5 | 7d69e63b | **诊断提交**：入口已修复；live `1 cow + 4 sheep` fertilizer 融资开局；土地上限 1；纳入 E4 schema-v1 时间线修复、六局回放压力池和价格差分测试，但未把 crop-only E4 winner 覆盖到 live 策略 | 333 passed；BOUNDARY/SMOKE720/PERF/PACKAGE 全过；62.9 KiB/44；包 SHA-256 `89defbfe...a03d` | E4 动物行未进统一 quota；E5 cap=0/1 动态门禁、E6 消融、终局物流和在线匹配 reward A/B 仍开放 | **COMPLETE**：CLI API 于 2026-08-11 显示 `public_score=477.5`（动态值，以线上为准；上传时间 `2026-08-10 11:42:34 UTC`） |
| 2026-08-10 | 55397849 | sub/2026-08-10-a | fbd29c3 | 1.32.6/fb9215c5 | — | **【作废：入口未接线，全 720 回合空动作】** WHEAT16+CARROT8+land1（E4 `param_grid` 胜出候选 `WHEAT16+CARROT8+fert0/hands0/seed_cost320/buy_land:1`，`winner_terminal=20914.0 ≥ baseline=13645.0` + E5 `BUY_LAND` live + E6 对手追踪器，观测性挂载）；**本轮将引擎从 1.32.4 重钉至 1.32.6（upstream `1fa13d78`，逐字节一致），重建吸收账本（center_interval=24），接线 INV-004，补 CAP-005/006/INV-002/crop-lifecycle 测试；E4/E5/E6 已基于 1.32.6 重验翻回 `done`** | 266 passed, 720 OK, PACKAGE 39.0 KiB/38 | 见下「已知缺口」 | **COMPLETE / 已作废**：首次记录 `public_score=372.9`，2026-08-10 CLI API 当前返回 `217.6`（疑似赛方重算，动态值以线上为准）。三局 replay（91554731 / 91555655 / 91557526）reward 均恰为 `3000.0`＝初始现金分文未动，对手 54387 / 28266 / 37849。**根因非策略，而是入口绑定顺序，见下「事故复盘 SUB-001」** |

> **命名说明**：本次不打 `final/*`——截止 09-30 尚有 5 个开放缺口（INV-011/LED-001、E2E-003/004、A5、A4、η），且 Kaggle 终评取**最后 2 次**提交进 Bradley-Terry，故用蓝图既有 `sub/YYYY-MM-DD-a` 普通提交命名；`bt/1`/`bt/2`（Bradley-Terry 入围提交）留待截止日前锁定末两次时再打。详见 BLUEPRINT §11。
| （回归基线） | — | baseline/v0.1 | 52d3abe | 1.32.6/fb9215c5 | — | pure-crop 16W+4C | 50 passed（历史，已按 1.32.6 重跑） | 无 | 历史 |

> **历史口径说明**：首行中的 E4/E5/E6 `done` 是该次提交时的结论，后续经官方解释器差分和独立消融判定为 false green；当前状态以下方“仍开放”和 `MODELING.md` B.4 为准。

## 本轮候选（2026-08-11 晚 → 2026-08-12，待手动打包上传）

- **配置**：`analysis/replay-gap-review` @ **8dae59f**；= 冠军等价热路径（`scheduler_turn.py` 回退至 `sub/2026-08-11-b` / `bdb5889`，即线上 `55422258` 的线上包）+ `SELL_CAP_PER_TURN` 8→16 + **Hungarian 路由当选**（`ROUTING_MODE="hungarian"`，`scheduler_turn.py`）。
- **动机**：`55436502`（=`420564c`，收敛 ≤800）与 `55430463=680.2`、`55422258=692.8` 三连发分数接近，判断遇瓶颈。瓶颈诊断指向**路由/吞吐**（非土地/作物组合）：cap2 在两种路由下均垮（cap1 mean 58,043 / cap2 legacy 49,006 / cap2 hungarian 56,405，均低于 1-land），第二象限无法变现。在 CURRENT 基线上重测 Hungarian，结论推翻早先 `routing_*_ab.json` 的"不晋级"（当时基于更旧代码）。
- **证据**（均在 `src/agent/experiments/results/`，24 局双边镜像）：
  - `winrate_hungarian_cap1_vs_champion.json` — **交付配置**（Hungarian + cap1 + SELL_CAP16）：8 胜 / 8 平 / 8 负（head-to-head 平局 → 无 BT 回归），mean **64,165** vs 冠军 58,043（**+6,122**），min 45,690，0 崩溃，Wilson95=[0.28,0.72] → `INCONCLUSIVE`（=可提交）；
  - `winrate_hungarian_cap1_pool.json` — 冻结强池（6 场顶级公开 replay：Ezzzzzekki / THUNDER THUNDER / GiovanniCR / Dmitry Belan 等）：0/24 负，mean 70,856.7（vs 旧基线 56,278.8，**+14,577.9**）；该池仅含顶级对手，0/24 仅说明对顶尖局仍落后，不代表整体 field 胜率下降；
  - `routing_hungarian_promotion.json` — 晋升决策与完整证据（`decision.treatment_promoted=true`，`production_default="hungarian"`）；
  - `winrate_cap2_vs_champion.json` / `winrate_hungarian_cap2_vs_champion.json` — 保留：cap2 两种路由均垮，land 仍钉死 1。
  - `winrate_hungarian_cap1_sellcap24_vs_champion.json` — **已排除**：SELL_CAP 16→24 对冠军头对头 mean 64,163.3（vs 16 的 64,165.0，差 −1.7，纯噪声），故 24 不晋级、钉死 16；瓶颈不在稳态卖出吞吐。
- **门禁（全绿）**：t6_stress 复审——`test_degrade` anchor 改为 **79,605.0**、`test_experiment_decisions` 改为断言 `hungarian` 为生产默认并保留历史 A/B JSON 不被篡改，二者均通过（6/6）；PACKAGE OK（**70.7 KiB / 41 members**，root `main.py`，escaping/pycache 均 none，callable `agent/2`；已排除 `src/agent/experiments/*` 开发证据 JSON，避免包 SHA 随证据文件漂移）；seed0 对 PASS anchor = **79,605.0**（Hungarian 单种子较 legacy 80,825 微降 ~1.5%，多种子 mean 显著更高，净正）。
- **判定**：不劣于冠军（head-to-head 平局，mean +6.1k）→ 安全可提交，是已知最稳健增量。但须明确：对**顶级 field** 仍落后（冻结池 0/24，差距约 8k–22k reward），故本轮是"安全增量"而非"突破瓶颈"——瓶颈本质是市场竞价（对 PASS ~80k、对真人对手掉到 58–64k 的 ~20k 缺口），需下一轮专攻扩张田变现/市场策略。上传由用户手动执行（C-2：绝不下发 `~/.kaggle`）。BUILD_ID = **0.1+tfbe27fd.07ad3a03.6b188456.c1660af2**；包 SHA-256 = **7c94596723e72d5cf05869c2f2f820ed8e4ff42c9984814404c76702a4c9b378**。
- **线上状态**：待上传（COMPLETE 待定）。

## 55422258 完整复盘与本轮修正（2026-08-11）

- `replay/submissions/55422258/episodes` 已补齐 29 局；catalog 以 exact team seat 识别并明确排除 1 局双座位自博弈。旧的“5/9=56%”只是未完整下载时的样本，不能继续作为胜率结论。
- 对照 `55413748` 的 25 局真实匹配，平均余额由 56,733 提高到 66,126，但完整胜率由 13/25 变为 12/28。余额提升与 Bradley-Terry 排名提升不是同一个指标。
- 三局手工高分 replay 中，70k–102k 的高分座位全部达到 3 象限，常见解锁时点约 day 6 与 day 10；`91566965` 的 102,671 座位分别在 day 6 hour 17、day 10 hour 1 解锁。
- 本轮修复 seed 采购未消费 land-specific priority 的文档—代码断层，并把多块地采购限制为每回合最多一块；cap 1/2 × 5 seeds × 双座位 × reactive cap-1 champion 的 20 局配对实验中，cap1/cap2 平均 reward 为 53,970.4/42,896.0，最低 reward 为 34,049/22,163，cap2 不晋级。cap2 仍把峰值作物由 38.4 提高到 55.9，并在 day 8/day 10–11 分阶段解锁，证明失败点是现有物流/市场变现能力，而不是土地没有买到或没有种上。
- 因此生产 `ANIMAL_MAX_EXTRA_LAND` 暂时保持 1。准确结论仅是“当前执行策略下 cap2 未通过门禁”；不能外推为“第二块新地没有价值”。下一轮应先优化扩张田任务时序、运输与分品销售，再重新 A/B。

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
  - **per-plan 优先级**：scheduler 消费 `plant_priority`；采购端必须独立消费 `seed_priority`。旧实现只做了前者，`_allocate_seeds` 仍按固定 `_SEED_ORDER` 买种，导致文档所称的扩张田配比并未真正执行。本轮已接线并新增消费测试。
- **扩群实验未晋级**：顶尖 replay 的 day5–11 快速扩群被做成候选，但与旧渐进 target 的 5 seeds × 双座位直接对打只有 5/10 胜，平均 margin **+2,066.9**，最差 **−2,673**；按 mean/min 双门禁不进入 production。当前只保留同回合 structure commitment 修复和旧渐进 target；该修复曾把 seed0 对 PASS 的 golden 设为 **69,723**。但本轮后续**回退了该修复**（冠军头对头门禁证明保守 1/turn 上限反而拉低 mean 余额，且线上冠军含该修复的 `55422258=692.8` > 含该修复的下一轮 `55430463=680.2`），并将 `SELL_CAP_PER_TURN` 由 8 调至 16（"不节流"方向，冻结池门禁已证节流会回归），故**当前 shipped 候选** seed0 对 PASS 的 golden 为 **80,825**（见 `tests/t6_stress/test_degrade.py`）。
- **正式 cap1/2 配对重测**：5 seeds × 双座位 × reactive cap-1 champion 共 20 局；cap1/cap2 mean = **53,970.4/42,896.0**，min = **34,049/22,163**，cap2 在均值与下界均回退。cap2 峰值作物已达 55.9（cap1 为 38.4），故当前瓶颈已从“扩张田未执行”收敛为“路线、任务时序与销售未把增产变现”。
- **下一步**：保持 cap1 与渐进扩群 production 默认；将双扩地和条件化快速扩群作为 reopened 研究方向，先实现现金/市场条件、扩张田专用运输/销售与更晚的第二次融资窗口，再用相同 seed、座位和 reactive 对手重测。旧对 PASS A/B 仅保留为历史筛选，不再作为生产门禁。
