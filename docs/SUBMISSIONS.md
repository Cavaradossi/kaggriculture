# SUBMISSIONS.md

| date | kaggle id | tag | git | caps/env | pool hash | 摘要 | 本地指标 | 已知缺口 | 线上状态 |
|------|-----------|-----|-----|----------|-----------|------|----------|----------|----------|
| 2026-08-10 | 55405320 | sub/2026-08-10-b | ce45fd0 | 1.32.6/fb9215c5 | 7d69e63b | **诊断提交**：入口已修复；live `1 cow + 4 sheep` fertilizer 融资开局；土地上限 1；纳入 E4 schema-v1 时间线修复、六局回放压力池和价格差分测试，但未把 crop-only E4 winner 覆盖到 live 策略 | 333 passed；BOUNDARY/SMOKE720/PERF/PACKAGE 全过；62.9 KiB/44；包 SHA-256 `89defbfe...a03d` | E4 动物行未进统一 quota；E5 cap=0/1 动态门禁、E6 消融、终局物流和在线匹配 reward A/B 仍开放 | **COMPLETE**：`public_score=600.0`（上传时间 `2026-08-10 11:42:34 UTC`；提交后 API 显示当日余 3 次） |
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

### 仍开放
- **`PERF-GAP`（仍开放）**：本轮引入冻结 cow+4 sheep fertilizer 融资开局并修复多单位调度；最终本地对 PASS seeds 0/1/2 为 `25282/25286/17915`，exact self-play 为 `17754:16833 / 16659:16659 / 17317:17317`。已消除 4555 的主要结构性退化，但仍显著低于高分 replay 的 70k–100k，后半程路线/配比仍是主缺口。
- ~~`INV-011` / `LED-001`~~：已新增针对官方解释器的 9 产品价格曲线、BUY/SELL 方向和作物生命周期差分测试。
- ~~`E2E-003` / `E2E-004`~~：已改为真正 exact self-play、少 1 melon seed 的 live 参数扰动，并加入冻结高分 opening 对手。
- `A5`：melon 以 129.1/格·日为筛选锚点首位，但 E4 `param_grid`（`_E4_CROPS`）从未搜索（仅 WHEAT/CARROT）。
- `A4`：§A.1/A.3 的 hands 10–16 雇佣分析仍未经搜索；重开的 crop-only E4 实证仅覆盖 `hands ∈ {4,6,8}`、胜出 `hands=8`，且尚未晋级 live 动物策略。
- `η` replay 校准未执行（§4.1，状态 open）。
- `E4` **live promotion 仍开放**：schema v1 时间线已联立逐回合 BUY/SELL/town/cash/shed/Top-10，并完成 972 个 crop-only 候选筛选；动物-fertilizer archetype 尚未进入同一 quota 网格，路线 geometry、weed 和实际商店路径仍属 `uncertain`。
- `E5` **动态门禁仍开放**：90 局配对消融已稳定排除 cap=2，cap=1 暂为 live champion；cap=0/1 仍须由 reactive 冻结对手或真实 submission replay 做条件性 A/B，开放环 replay 不可充当反事实 oracle。
- `E6` 守恒标定保留，WHEAT 区间已有 live 消费者，但尚待开关消融。
- 在线 Hungarian 匹配仅完成 6 场、720 状态的 kernel 离线实验；私有背包兼容、真实任务提取、尾延迟预算和 reward A/B 均未关闭。
