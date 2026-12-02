# Kaggriculture 测试与 Corner-Case 目录

Observer engineering checks: `tests/t0_contract/test_competition_observer.py`
covers preview/apply retention, protected/pinned IDs, path escapes, hash drift,
OS-lock release/exclusion, CSV footer noise, incomplete replay rejection,
child timeout/output limits, Windows memory enforcement, pressure pruning and
deduplication after eviction. Run with the existing project venv. These are
offline infrastructure checks, not EVAL-01 and not evidence of strategy strength.
One of them is machine-state dependent by design: `test_child_timeout_and_output_budget`
runs through `tools/observer_storage.bounded_run`, which refuses to start a child unless at
least 2 GiB is free, so on a loaded machine it fails with `insufficient available RAM; child
not started`. That red is the guard working, not a regression — read it off `GlobalMemoryStatusEx`
before blaming a branch (measured 2026-09-23T01:23Z: 1.79 GiB free of 15.69, 88% load, while the
other nine cases in the same file passed).

## Production 与旧实现的验收边界

根入口、默认 package、smoke720、run_episode 和 perf_baseline 验证生产 shop-router-0909。
旧机制测试显式导入 `src.agent.policy`，旧包装由 `tools/package.py --legacy` 生成。
旧调参 JSON 仅由离线 `tools/legacy_config.py` 翻译；新旧键同时出现必须报错。
`tests/fixtures/submissions/` 保留原提交字节，任何改动均由哈希检查拒绝。
下文账本、调度和降级测试若显式导入 `src.agent.*`，其通过只证明 legacy 路径；
不得将它们列作 root production 或隔离 OSS 包已验证相同能力的证据。

King 整理回归固定 seeds 0–7，双座位，PASS/冻结 King/冻结 Tschinkel 三类对手；
比较完整动作、每步游戏状态、奖励和 DONE。仅排除不可复现的墙钟字段
`remainingOverageTime` 和 `duration`，不排除现金、库存、价格、位置或任务状态。
这不是 Wilson 胜率实验，不能用这些已见探针调参。
合成状态另覆盖商店边界、step 241 羊采购、385 肥料采购、577 雇工排序、终局和重置。

旧安全层逐订单扣减已安排 SELL 的库存，BUY 不预先增加可售库存；保留顺序，
不把追加 SELL 前移。默认订单上限、输入不变和幂等清洗必须覆盖。

> 当前基线：`kaggle-environments==1.32.7`；`kaggriculture.py` SHA-256 `bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e`。1.32.6 / `fb9215c5...2bcf` 只在显式历史环境中复现旧证据；当前测试 fail-closed 拒绝错版本。
> 职责：本文是详细测试目录；`BLUEPRINT.md` T0–T6 定义验收层级，`COMPETITION_OVERVIEW.md` 定义机制事实，`MODELING.md` 定义模型不变量。
>
> 证据标注约定（遵循 §1 第 2 条三种证据分离）：
> - `【证据: source:kaggriculture.py:LINE】`：直接由官方 environment（kaggriculture.py）源码结论证实。
> - `【证据: microtest:…】`：由官方 environment 微测探针实证（见 BLUEPRINT §15 验收清单与 `tests/` 对应用例）。
> - `【证据: design（待 agent 测试）】`：agent 侧不变量 / 安全层 / 调度 / 账本 / 打包，由本项目 agent 测试覆盖，非官方 environment事实。
> - `【证据: source:LINE + design】`：官方 environment提供前提、其余由 agent 侧保证。

## 1. 测试原则

1. **Error 优先于强度**：任何会抛异常、超时、返回非法 schema、破坏现金/shed/清算可行性的缺陷均阻塞提交。
2. **三种证据分离**：源码结论、官方 environment微测、agent E2E 分别记录，任何一种不能冒充另外两种。
3. **边界三点法**：容量、资金、数量、时间和索引至少覆盖 `limit-1 / limit / limit+1`；空值另测。
4. **顺序成对法**：凡依赖执行顺序的行为，至少测试 `A→B`、`B→A`、同回合并发和缺失一方。
5. **失败必须可控**：环境对非法动作的 no-op/部分成交不等于 agent 可以依赖失败兜底；安全层应提前拒绝并返回合法动作。
6. **ONLINE 永不抛异常**：任意解析、规划或调度异常均降级到当下 schema-valid、资源可行的动作；最末 fallback 为 `PASS`。
7. **不声称穷尽**：本目录通过明确案例 + 属性测试 + 有状态 fuzz + 多 seed 整局压力测试覆盖未知组合。

## 1.1 执行分层（当前默认）

测试按成本和用途分层，覆盖仍保留，只有默认执行面收窄：

```text
默认快速/集成回归（`pytest.ini` 自动排除 release/promotion/research）：pytest -q
  代码契约、schema、纯函数和微型机制测试；目标 <3-5 分钟。

release：pytest -q -m release + boundary_scan + smoke720 + package
  发布前完整性、打包、720 回合和性能冒烟；目标 <6-8 分钟。

promotion gate：pytest -q -m promotion 或对应 tools/*
  paired winrate、opponent matrix、replay diagnostic；按需运行，允许 30 分钟到数小时。

research batch：pytest -q -m research 或独立批处理
  大规模 replay、scaling、蒸馏和历史 campaign；不进入默认 pytest。

完整：pytest -q -m "fast or integration or release or promotion or research"
```

`tests/t2_ledger/test_land_expansion.py` 的 cap1/cap2 多局 A/B、`t6_stress` 的
behavioral/planner 历史实验标为 `research`；E5 土地 A/B 仍是显式晋级门禁，
不会从覆盖中删除。打包、720 回合、多 seed 压力套件以及
`tests/t5_mirror/test_animal_archetype.py` 的动物镜像/极端对手整局检查标为 `release`；
paired winrate、scripted opponent matrix 和 replay diagnostic 的
整局/批量检查标为 `promotion` 或只通过 `tools/` 产出 artifact。这些测试不能作为普通回归
的阻塞门，但在对应发布或晋级清单中仍必须显式运行。分层是隔离成本，不是删除安全断言；
T0 schema、解析、账本纯函数和 OFF 路径 no-op 仍属于默认快速覆盖。

后续 `PRODUCTION_CANDIDATE` 从 `replay_catalog/opponent_shelf.json` 扫描对手，而不是硬编码路径。本机存在 gitignored 提取物时扫描包含 `research_untracked`；CI 缺这些路径可以跳过，但正式实验不能静默跳过预注册必需对手。两文件互打两侧都是 `tools/isolated_file_agent.py` 的 IsolatedFileAgent。`tools/winrate_gate.py --mode file` 不导入根 production；builtin/pool/matrix 才懒加载。公开 replay / 开局买麦分组只是诊断标签。`g0_pass_digest` 是 seed 0 vs PASS 的身份探针，默认 pytest 不跑该 720 步探针；同探针不能证明全局行为等价，不同试题的指纹也不能直接比较。

配对门禁：`seed_cluster_summary` 对每一局先比现金，同一 seed 取逐局 1/0.5/0 的均值；Wilson n = seed 数。`margin_sum` 不决定 `paired_score`。族外配对先比较候选与对照在同一 seed 上对同一考官的得分；配对平局不表示两局现金相同。现金差、生产量、任务完成率可以是局部研究门，但不能替代 W/D/L 晋级门，也不能直接换算成 publicScore 或最终名次。历史 `STRICTLY_BETTER` JSON 只证明其注明的对照、面板与统计口径。

### 1.2 对照角色与面板冻结

| 角色 | 用途 | 不能替代的证据 |
|---|---|---|
| `mechanism_control` | 冻结的父包或消融对照，回答某项改动的作用 | 当前上传晋级比较 |
| `promotion_control` | 从现查 latest-two 中选择并核验的可恢复包，回答是否值得替换在槽方案 | 多样对手上的稳健性 |
| 多样可执行考官 | 不同载荷、行为和市场交互的完整 reactive agent | 在槽包的直接配对比较 |
| 旧回归考官 | PASS、King、Tschinkel 等冻结探针，检查入口、行为等价与历史回归 | 当前竞争强度或泛化胜率 |

新卡必须说明 promotion control 的选择证据。版本号、作者标题、一次动态分数或 registry 的 `current_local_strongest` 标签均不能证明“在槽最强”；无法分辨 latest-two 时，将两包都冻结为必需晋级对照，不任意认定其中一个较弱。根 production 与 latest-two 可以不同，不能互换名称。

面板在 outcome-bearing 运行前冻结：候选和对手的源码/包/动作载荷哈希、source lineage、payload family、behavior family、固定行为探针定义、引擎版本及源码哈希、seed 与双座位安排、数据分割、角色、指标、阈值和停止条件。外部来源附 `captured_at`、确切 `source` 命令、`kind` 与可用路径；未知家族明确标为未知，不按作者人数假装独立性。固定 seed 还需记录进程 hashseed、加载/重置方式和配置；不能只凭 seed 相同声称反事实配对确定性。

考官在新卡选择时复核：当前池变化、源码更新、近亲重复或旧面板饱和都是刷新理由。刷新生成新面板版本，保留旧面板与结果；不得在同一卡中途替换考官、改门槛或回写历史结论。保留有诊断价值的旧回归考官，不把它们继续充当唯一晋级门。具体选择与时间范围只登记在 `RESEARCH.md` 的当前卡及预注册中。

King 家族历史族外门由 `tools/out_of_family_panel.py` 实现；`tools/king_shelf_arena.py` 是绝对 W/D/L 摸底，不授权上传。0909 历史采用工具 `tools/oss_0909_isolated_adopt.py` 的 Tschinkel/aurax7 面板只对应当时卡片，不是后来所有候选的固定考官。

公开候选筛查另有分辨力门：若一个候选对面板中的每个考官均**无败局**（该对手逐局的
`game_wdl.L == 0`），该候选标为 `SATURATED_NO_RESOLUTION`（`schema` v2 起）。
判定**只看逐局负局，不看 seed 簇 `losses`**：同一 seed 一胜一负会聚成平局簇，
旧口径因此把"已观测到负局"的面板误判成饱和，恰好掩盖了唯一能否决候选的证据；
`paired_score` / `ci_low` 仍保留在摘要中供报告，其 `== 1.0` 已隐含零负局。
只要面板中出现此状态，工具保留原始逐局摘要但清空 `ranking`，不得从该面板输出接受或晋级结论。
饱和状态下仍可报告 `paired_shifts_vs_first_candidate`：比较同一 opponent/seed/seat cell
上的离散 `W/D/L` 位移，用于候选发现，不得替代族外门、validation、holdout 或上传闸门。
其统计口径：**符号检验与"无退化"标志以 seed 簇为单位**（`sign_test_two_sided_p`、
`seed_outcome_better/same/worse`），格级视图另存为 `cell_sign_test_two_sided_p`；
**效应量一律按"每局"报**——`margin_delta_per_seed` / `mean_margin_delta_per_seed` 是**在同一 seed 的
cells 上取的均值**（该 seed 两个座位的和另存为 `margin_delta_sum_by_seed`，两倍的数不得当效应量）；
"自身现金 Δ"（`own_reward_delta_per_seed`）不等于对手调整后的 margin 效应或 W/D/L 改善，不得替代二者。契约测试见
`tests/t0_contract/test_public_candidate_screen.py`。

**本地配对结果外推到线上的判据。（2026-09-28 定。）** 本地确定性配对与线上公开胜率冲突时，默认原因是
**效应量本身落在噪声里**，而不是本地面板有系统性偏差；因此不得用"本地赢过某个考官"去支持换槽、晋级或上传。
只有同时满足下列三条的边才允许外推到线上，其余一律按 `INCONCLUSIVE` 处理：

1. 效应量 `|逐局 margin Δ 均值| > 2×SE`，且 SE 在该比较**自己的样本**上现算，不得套用别处的 `sd`；
2. **逐局符号一致**（非零方向的所有 game 同号，如 16/16）。出现 12/4、15/1 这类分布即不满足——它说明效应被少数离群局撑出来；
3. 在**第二条独立种子带次**上符号复现。

满足时本地与线上会同向，实测活例：v53 对 melon 薄底盘 `+5,637 / 16 局全胜 / sd 2,910 / 2se 1,455`
（约 7.8 SE），与它线上 142 局 0.817 同向。不满足的活例：haideptry 族 `80b97ae30c0f` 在本地赢 4 名考官
（+1,515…+2,556）却在 v15 上 −39，线上只有 0.419——它的本地优势本就是噪声；且本地胜负非传递
（该族赢前四名、melon 只赢 v15）⇒ 本地面板排不出序时不许用跨考官均值差当排序。

**配套：跨包公开胜率必须先做对手池强度对照。** 共享市场下对手弱会**同时**抬高我方金币与胜率，
所以比较两个包的公开胜率之前先比它们的**对手中位金币**。实测反例：`sub-v40-isolated` 公开胜率 0.937、
中位胜差 +19,682 看似最强，但它的对手中位金币只有 83,529（全场最低），melon 0.805 的对手是 98,232；
本地配对 v40 反而 1W/7L 输给 melon。⇒ **对手池差 1 万金币量级的两个胜率不可直接排序。**

**上传决策的最小样本纪律。（2026-09-29 定。）** `tools/winrate_gate.py` 默认跑 8 seed × 2 座，
但对磁带式包**镜像两座会逐位相同**——因为 agent 用 `obs['player']` 索引自己的农场，而商店序列由
`seed` 与 `day` 决定、不由座位决定。所以默认一次门跑下来的**有效独立样本只有 8 个**，不是 16 个。
若拿全部 16 行去算 `se`，`2se` 会被低估约 √2 倍，很容易读出假的"过 2×SE"。

- 因此：**单带次 8 seed 的读数不得单独用于上传决策**；它只能用于发现候选。
- 与既有大样本读数（数百簇）冲突时，**以大样本为准**，先按新带次复测再动槽，不得用小样本推翻大样本。
- 实例（2026-09-29）：8 seed 报 `e9f4024bd018` 对现役 v9-3 **+1,558（判 STRICTLY_BETTER）**，
  据此建议上传；而既有 1,154 簇读数（17800-18312／30000-30512／37000-37127 三带次一致）为
  **−1,303、胜率 0.047–0.097**，符号相反 ⇒ 小样本读数无效，上传依据作废。
- 更正一条旧说法：`tools/isolated_file_agent.py` 的 `__init__` **默认就是 `reload_on_reset=True`**，
  `winrate_gate.py` 两处虽未显式传参但走默认值，**不存在"未传 reload_on_reset"这个缺陷**；
  同时"双座逐位相同"对磁带包是**正常**的，不得据此判错。

**两个门不要混用：开卡门（效应量）与采纳门（统计显著性）。（2026-09-30 定。）**

这两者回答的是不同问题，本仓曾因混用而错否掉一个真实改进：

- **开卡门（投入算力之前）用效应量**：先验上界 < 700 金币/簇 ⇒ 不开卡。它过滤的是
  "真实但太小、不值得花几百局去测"的问题。此时没有读数，只能靠上界估计。
- **采纳门（已有读数之后）用统计显著性**：看置信区间下界是否过线（胜率口径 Wilson 下界 > 0.5，
  或现金差 |Δ| > 2×SE）。它过滤的是"这个方向是不是噪声"。
  **一个显著为正的改动，无论效应量多小，采纳它都是正 EV**——不得因为"效应量没到 700"而否掉。

实例（2026-09-30）：`531a423a4318` 对在槽 `03165654e70b`，簇胜率 **0.664、Wilson 95% [0.542,0.768]**
（下界 >0.5，采纳门过），而簇均值现金差仅 **+206**、2se **257**（现金差口径不过 2×SE）。
按采纳门应采纳；若误用开卡门的 700 去卡它，会错否一个显著改进。

配套的时间纪律：**终评是截止后约两周继续攒局再做 BT 锦标赛**（`docs/COMPETITION_OVERVIEW.md` §3.3），
所以"截止前还剩几小时、攒不够局"**不能**作为否决上传的理由——把中间态读数当终局是本仓已犯两次的错误。

### 1.3 训练采样的实际执行

BC/RL/self-play 的采样器须记录实际 opponent/checkpoint、逐步 status、异常/超时日志、
调用次数和 fallback；外层函数没有抛异常不等于双方策略正常完成。
pin 环境的 `core.py:175` 会跳过非 ACTIVE 席位，`core.py:282–284` 将异常标为 ERROR；
`kaggriculture.py:914` 将非 dict action 视为空动作，终局 `:960–963` 又可能覆盖为 DONE。
因此只看最终 DONE/DONE、现金 reward 或外层 crash note 会漏掉中途失败。
训练对手混合须按实际执行轨迹验收；声明的镜像策略失效时，不得假定自动退回完整基带。
固定验证对手的权重、全局 mode flag、随机状态与 collector 生命周期须与训练隔离；
在同一 runner 下对照其独立执行轨迹、有效劳动和产出，防止 self-play 晋级实际来自对手被削弱。
该检查是冻结策略的执行一致性，不要求任意镜像双方现金必然相等。
任务级策略另记录当前意图、首个失败前提、实际交付和重连结果；逐动作 accuracy、合法 mask 或队列耗尽不代表经济任务完成。
这些是新增验收要求，不表示本仓所有历史训练器已实现或通过。
源码行号绑定本文 pin，版本变化时重新核对；相关负例定位见 [学习路线](EXPERIMENT_HISTORY.md#route-learning)。

## 2. 记录格式与状态

每个测试记录：`id / layer / source_hash / seed / initial_state / actions / oracle / observed / status / regression_file`。

状态仅允许：

- `specified`：已定义 oracle，尚未实现；
- `implemented`：测试已实现但未绑定当前环境指纹；
- `passing`：在当前版本/哈希通过；
- `version_specific`：只对指定环境指纹成立；
- `blocked`：前提未满足；
- `quarantined`：仅允许非提交阻塞的外部不稳定测试，必须有原因和解除条件。

所有失败必须输出 `BUILD_ID`、环境版本/哈希、seed、step/day/hour、玩家编号、最小状态摘要和最后 N 个动作；私有状态只落本地测试产物。

## 3. 全局不变量

| ID | 不变量 | 证据 |
|---|---|---|
| `INV-001` | `agent(obs, cfg)` 在任何可解析输入上返回对象；ONLINE 模式不向外抛异常。 | 【证据: implemented `tests/t6_stress/test_degrade.py::test_perf004_a_raising_planner_still_yields_a_valid_action_online`（Hungarian raise 路径仍合法 PASS）；King 最外层 `tests/t0_contract/test_king_online_fallback.py`（非法 `player` / 非 dict observation 不抛，返回 schema-valid 动作）。不声称官方会喂这些输入】 |
| `INV-002` | 返回值始终满足 action schema；market 订单数 `<=10`，hands 动作数不越过公开 hand 数。 | 【证据: source:kaggriculture.py:537（`q[:max_orders]`, `maxMarketOrdersPerTurn=10`）+ design（schema 由安全层保证）】 |
| `INV-003` | 计划订单每个执行前缀的预计现金均 `>= cash_reserve >= 0`。 | 【证据: implemented `ledger/timeline.py::simulate_market_turn` + `tests/t2_ledger/test_timeline.py::test_sell_then_buy_cash_prefix_and_shed_are_order_sensitive`；live 发单另由 market planner 预算门禁】 |
| `INV-004` | `projected_shed + inbound + feed_reserve <= shedCapacity - safety_buffer`。 | 【证据: implemented `check_shed_inequality` 经 `tests/t2_ledger/test_ledger.py` 单测，并由 `market_planner._enforce_shed_inequality` 接入所有 shed-inbound 订单；混合动物 feed reserve 与背包 inbound 有回归覆盖】 |
| `INV-005` | `SELL(item,n)` 的 n 不超过当前 shed 可售量；背包货先经过 shed。 | 【证据: source:kaggriculture.py:631（SELL 仅查 `private["shed"]`，背包货不成交）+ design】 |
| `INV-006` | 新种作物在种植日结束前必须被 WATER；否则该 PLANT 不得发出。 | 【证据: source:kaggriculture.py:747-763（未浇当晚/连续 2 日变 weed）+ implemented `tests/t3_consumption/test_routing_constraints.py::test_sch004_does_not_plant_when_no_same_day_water_turn_remains`】 |
| `INV-007` | 有终局价值的动物不得达到连续两日未喂；混合动物计划按全部已放置动物保留 feed；无 wheat 时不创建虚假 FEED 任务。 | 【证据: source:kaggriculture.py:783-798（连续未喂 2 日逃跑）+ implemented `tests/t5_mirror/test_animal_archetype.py::test_fertilizer_bootstrap_keeps_all_animals_alive_after_financing_day`】 |
| `INV-008` | 任务图资源消耗、单位位置和 deadline 在每次局部修复后仍可行。 | 【证据: design（agent 调度；待 agent 测试）】 |
| `INV-009` | provisional/unresolved/哈希不匹配的数据不能进入正式 quota；CAP 通过后仍须重建账本行。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_inv009_hash_mismatch_rejects_ledger_values` + `test_cap005_*`（hash mismatch 不可进入 quota；能力重建仍受 pin 约束）】 |
| `INV-010` | 终局价值只计剩余回合内可完成 `HARVEST→背包→shed→SELL` 的数量。 | 【证据: implemented `src/agent/scheduler_turn.py::_terminal_action` + `tests/t4_e2e/test_terminal.py` END-001/006 cases】 |
| `INV-011` | 任意市场前缀模拟与 pin 后官方 environment在 money/inventory/price/shed 上一致。 | 【证据: implemented `tests/t2_ledger/test_official_differential.py`（9 产品曲线、BUY/SELL 方向）+ `test_timeline.py`（买后报价、town 顺序、双方同价锁步）】 |
| `INV-012` | 固定 seed、构建和玩家编号时输出可复现；交换玩家编号不产生 schema/Error 差异。 | 【证据: source:kaggriculture.py:869-891（同 seed **且空地轨迹相同**时可复现；杂草与商店共用日终 RNG）+ design】 |
| `INV-013` | 普通回合不得触发全量日级规划；超时/预算不足时只降级复杂度，不移除 safety。 | 【证据: implemented 前半句 `tests/t6_stress/test_perf.py::test_perf002_normal_turns_do_not_recompute_the_grid`（`param_grid` 每局重建计数 = 1）；后半句 `src/agent/degrade.py` + `tests/t6_stress/test_degrade.py`（剥离前缀 + safety 恒开 + 同一候选 normal-vs-bypass 的完整 action trace/reward/final-state 差分，避免把 degrade 正确性与策略收益指纹混为一谈）】 |
| `INV-014` | 非有限数、负数量、越界索引和未知枚举不得进入最终 action。 | 【证据: implemented `tests/t0_contract/test_schema.py::test_inv001_rejects_non_finite_counts_without_raising` + `test_inv014_*`，含 op-specific item enum 清洗】 |
| `INV-015` | 任意完整 episode 最终状态不是 `ERROR`/`INVALID`，且无未记录 fallback 风暴。 | 【证据: implemented `tests/t4_e2e/test_e2e.py::test_e2e_full_run`（720 turn DONE/DONE、非 false-green）+ `tests/t6_stress/test_degrade.py::test_degrade_is_inert_on_a_healthy_episode`（健康 episode degrade snapshot 无 stripped/floor/peak）+ `test_perf004_episode_survives_a_slow_planner_without_error` / `test_perf004_a_raising_planner_still_yields_a_valid_action_online`（慢/异常 planner 仍 DONE 或 ONLINE PASS fallback）】 |

## 4. T0：输入、Schema 与解析

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `TAPE-OOD-001` | 64 个前两家有序对；未知店名；NORTH 未位移 | 15 含纱点名、49 为 in-support plan 0；未知店名才是 shop-key OOD；位移失败记 execution_noop。plan 0 不得标 unknown。 | 【证据: implemented `tests/t0_contract/test_tape_ood_strata.py` + `tools/tape_ood.py`。生产 `SHOP_PLANS.get(..., 0)` 不变】 |
| `TAPE-OOD-002` | 生产 0909 vs PASS，截到步 150 | 记录实际 `unlocked_shops`，不是 seed 身份；vs-PASS 标 `builtin_not_eval01`。 | 【证据: implemented `tests/t0_contract/test_tape_ood_probe.py`】 |
| `TAPE-FACTORY-001` | 生产 0909 submitted 动作录成 719 步磁带后无状态回放 | 同 seed/seat/对手逐步 action JSON 相等、终局现金相等、DONE/DONE、0 crash；plan 0 不得标 unknown。seed 0 vs PASS 奖励 195736.0。 | 【证据: implemented `tests/t0_contract/test_tape_factory_record_replay.py` + `test_offline_tape_factory_prereg.py`；Stage 0 `python tools/tape_factory.py stage0` → `src/agent/experiments/results/offline_tape_factory/decision.json`（16/16，墙钟 91.841 s，`captured_at` 2026-09-12T11:47:35Z）】 |
| `LOSS-MECH-001` | 0909 绝对败局按命名公开状态计数，写出 ≤8 条 option 草稿 | 不搜盘；King 败局只加注；公开层开放环；不占新 Wilson 种子。Tschinkel JSONL 绝对负 2，King 26。公开 0909 败局 82；top-10 现金败局 69 仅作对照。 | 【证据: implemented `tests/t0_contract/test_0909_loss_mechanisms_prereg.py`；`python tools/loss_mechanisms.py decide` → `src/agent/experiments/results/0909_loss_mechanisms/decision.json`（`DECIDED_ACCEPT_DIAGNOSTIC`，`captured_at` 2026-09-12T15:20:05Z，草稿 8 条含 continuation）；番茄在 0909 公开败局为 0，未进草稿】 |
| `ACT-001` | 标准 `farmer/hands/market` 三键 | 合法并保持语义。 | 【证据: implemented `tests/t0_contract/test_schema.py::test_act001_standard_three_key_action_is_preserved`】 |
| `ACT-002` | action 为 `None`、字符串、列表、空对象 | safety 输出默认合法 PASS；不抛异常。 | 【证据: source:kaggriculture.py:891（非 dict→`{}`→PASS）+ implemented `tests/t0_contract/test_schema.py::test_act002_non_dict_or_empty_action_becomes_schema_pass`】 |
| `ACT-003` | 缺 farmer/hands/market 中任一键或全部缺失 | 缺失项使用安全默认值。 | 【证据: source:kaggriculture.py:892-893（缺键→`["PASS"]`/`[]`）+ implemented `tests/t0_contract/test_schema.py::test_act003_missing_top_level_keys_use_safe_defaults`】 |
| `ACT-004` | farmer op 为空列表、未知 op、参数缺失/多余、大小写错误 | ONLINE 清洗为 PASS；LOCAL_DEV 可记录明确错误。 | 【证据: implemented `tests/t0_contract/test_schema.py`（未知/缺失 op、非法 item、非有限数量清洗）】 |
| `ACT-005` | hands 为非列表、少于/等于/多于公开 hand 数 | 归一化为恰好公开 hand 数；不让环境索引越界。 | 【证据: source:kaggriculture.py:894-895（非 list→`[]`）+ implemented `tests/t0_contract/test_schema.py::test_act005_hands_normalize_to_public_hand_count`】 |
| `ACT-006` | hand 位置重叠、位置为边界、锁地或 shed 访问点 | parser 保留合法公开状态；同格单位最多一个执行原地写动作，其余重新选取不同目标。 | 【证据: implemented `tests/t3_consumption/test_routing_constraints.py::test_colocated_units_do_not_duplicate_an_in_place_harvest` + `test_colocated_units_do_not_duplicate_an_in_place_plant` + `test_shed_access_tile_is_never_selected_as_a_plant_target`】 |
| `ACT-007` | market 非列表；订单为空、未知、数量缺失 | 删除非法订单而不影响其余合法订单。 | 【证据: source:kaggriculture.py:584,608-626（非法订单→`None` 丢弃，其余继续）+ implemented `tests/t0_contract/test_schema.py::test_act007_market_malformed_orders_are_dropped_without_losing_valid_tail`】 |
| `ACT-008` | market 订单 9/10/11 条 | 最多保留 10 条；裁剪后重新验证资源前缀。 | 【证据: source:kaggriculture.py:537（`q[:max_orders]`, `max_orders=10`）+ implemented `tests/t0_contract/test_schema.py::test_inv002_*`】 |
| `ACT-009` | 数量 `-1/0/1`、浮点、字符串整数、极大整数、NaN/Inf | 仅接受有限正整数；非有限、非整数和非正数在安全层丢弃。 | 【证据: implemented `tests/t0_contract/test_schema.py::test_inv001_rejects_non_finite_counts_without_raising` + `test_inv014_*`；官方 environment仅拒 `<=0`/非数值 见 :620-623，浮点会被 `int()` 截断】 |
| `ACT-010` | observation 缺共享字段、私有字段或新增未知字段 | 缺必需字段走 fallback；未知字段向前兼容。 | 【证据: implemented `tests/t0_contract/test_state_parser.py::test_act010_*`（非 mapping、缺 private、未知字段、嵌套字段畸形均不抛；核心缺失时 agent 返回 PASS）】 |
| `ACT-011` | farms/player/private 长度或索引不一致 | 不读取越界；返回 PASS 并记录解析告警。 | 【证据: implemented `tests/t0_contract/test_state_parser.py::test_act011_*`（负 player 不触发 Python 负索引；越界/非列表 farms 均 PASS）】 |
| `ACT-012` | day/hour 与 step 不一致 | 以 pin 后契约的 step 派生值为校验，冲突时降级且记录。 | 【证据: source:kaggriculture.py:888,926（day/hour 由 step 派生）+ implemented `tests/t0_contract/test_state_parser.py::test_act012_bad_or_inconsistent_time_marks_state_invalid`】 |
| `ACT-013` | money/price/inventory 为负、超大或非有限 | 不进入 ledger/action；安全 fallback。 | 【证据: implemented `tests/t0_contract/test_state_parser.py::test_act013_*`（异常 money/market price/inventory 标记解析无效；`policy.agent` 返回 PASS；accessor 返回保守默认）】 |
| `ACT-014` | `remainingOverageTime` 缺失、0、负数、非有限 | 使用最保守预算档，不抛异常。 | 【证据: implemented `tests/t0_contract/test_state_parser.py::test_act014_*` + `tests/t6_stress/test_degrade.py::test_perf003_unreadable_overage_uses_conservative_degrade`】 |

### 4.1 Replay 治理门禁

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `RPL-001` | team 不存在、重复命名或 self-play | 只接受 exact match；self-play 记录双座位且不猜主座位、不计普通胜率。 | 【证据: implemented `tests/t0_contract/test_replay_catalog.py`】 |
| `RPL-002` | 同 episode 重复、JSON 损坏、raw 缺失或新增 raw 未入 catalog | build/audit fail-closed，不静默跳过或产生部分统计。 | 【证据: implemented `tools/replay_io.py`、`tools/replay_catalog.py` + catalog tests】 |
| `RPL-003` | raw 内容或解析指标变化 | SHA-256、字节数和全部派生 episode record 必须逐项匹配；drift 阻断分析/提交。 | 【证据: implemented `replay_catalog.py audit`；对每个 manifest 点名的 raw 根 fail-closed。局数不是冻结常量】 |
| `RPL-004` | Kaggle episode listing 与本地下载不完整 | sync 后 listed IDs 必须与 catalog IDs 完全相等，否则失败。 | 【证据: implemented `tools/sync_submission_replays.py`】 |

## 5. T1：环境 Capability 边界

### 5.1 单位、地图和仓储

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `UNIT-001` | 地图四边和四角移动出界 | 规划器不发越界移动；环境对照为 no-op。 | 【证据: source:kaggriculture.py:312-313（越界→`return`）】 |
| `UNIT-002` | 穿越锁定象限 | 移动可通过，tile 操作不可安排。 | 【证据: source:kaggriculture.py:313-316（穿锁地移动允许）；324-325（锁地 tile 操作 no-op）】 |
| `UNIT-003` | shed 四访问点逐一执行 PICKUP/PLACE/DROP | 四点等价可访问；其它坐标不可访问。 | 【证据: source:kaggriculture.py:118-125（`_shed_access_tiles` 恰 4 点 NWSE，`_is_shed_adjacent` 严格匹配）】 |
| `UNIT-004` | 多单位同一访问点同回合存取 | 按官方 environment farmer→hands 顺序重放，结果守恒。 | 【证据: source:kaggriculture.py:912-916（farmer 先于 hands 循环）】 |
| `UNIT-005` | 单位背包 0/1/100/>100 件 | 当前 wheel 无背包容量截断；版本变化立即失败。 | 【证据: source:kaggriculture.py:285-286（`_inv_add` 无容量检查）】 |
| `UNIT-006` | PICKUP 请求 0/现有量/超出现有量 | 非正数 no-op；超量最多取现有量。 | 【证据: source:kaggriculture.py:342-359（`n=min(n,available)`，非正→`return`）】 |
| `UNIT-007` | PLACE 到 shed，剩余容量 0/1/n-1/n | 只放可容纳量，余量留背包。 | 【证据: source:kaggriculture.py:463-480（`n=min(n,room)`, `room=shed_cap-current`）】 |
| `UNIT-008` | DROP 到 shed，剩余容量 0/1/n-1/n | 可容纳部分入仓，所有背包余量被丢弃。 | 【证据: source:kaggriculture.py:327-340（`take=min(n,room)`，未取部分留背包 `del` 仅 `take`）】 |
| `UNIT-009` | 日终自动倒仓，容量 99/100/101 | 最多保留 100，溢出丢弃；所有单位背包清空。 | 【证据: source:kaggriculture.py:821-835（`_drop_inventories_to_shed` 溢出丢弃，`del inv[item]`）】 |
| `UNIT-010` | 多种物品共享 shed 容量 | 总和而非单品分别受 100 限制。 | 【证据: source:kaggriculture.py:830（`current = sum(v for k,v in shed.items())`）】 |
| `UNIT-011` | day boundary 后 hands 和 inventories | hands 消失，主 farmer 重生，inventories 重置。 | 【证据: source:kaggriculture.py:856-860（日终 `_drop_inventories_to_shed`、farmer 重生、hands=`[]`、inventories=`[{}]`）】 |
| `UNIT-012` | HIRE 发生在 hour 0/23，连续 1/10/11 个 HIRE | 本回合不可行动；下一回合可用；日终清除；仅前 10 订单。 | 【证据: source:kaggriculture.py:528,537,548-558（HIRE 为市场单、前 10 订单）；859（日终 `hires_today=0`）；单元动作当回合已先执行】】 |

### 5.2 种植、作物与肥料

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `CROP-001` | 同回合买 seed 并 PLANT | 单位动作先执行，不能使用当回合买入种子。 | 【证据: microtest（interpreter 单位动作循环 kaggriculture.py:890-916 先于 `_process_market` :918）；探针: 同回合 PLANT+CARROT / BUY_SEED CARROT 1，step1 种子=1 但 tile(4,4) 仍 None，step2 PLANT 才成功】 |
| `CROP-002` | 同作物并发 PLANT 需求为 seeds-1/seeds/seeds+1 | 前两者成功；超出时该作物全部 PLANT 转 PASS。 | 【证据: source:kaggriculture.py:897-910（atomic PLANT：`demand>seeds`→`blocked`→全作物转 PASS）】 |
| `CROP-003` | 不同作物中只有一种超卖种子 | 只阻断超卖的作物，另一种照常处理。 | 【证据: source:kaggriculture.py:905（`blocked={crop for crop,n in plant_demand if n>seeds}` 逐作物）】 |
| `CROP-004` | 空地/已有作物/结构/weed/锁地上 PLANT | 仅解锁空地可种。 | 【证据: source:kaggriculture.py:324-325,367-368（tile 为 `None` 才可种；LOCKED/非 None 均 no-op）】 |
| `CROP-005` | planting day WATER/未 WATER | WATER 存活；未浇当晚变 weed。 | 【证据: source:kaggriculture.py:747-763（`consecutive_unwatered>=2`→WEED；未浇当晚 `+=1`）】 |
| `CROP-006` | 连续未浇计数 0/1/2，跨日边界 | 达 2 时变 weed；重复 WATER 当日无额外效果。 | 【证据: source:kaggriculture.py:756-763（`watered_today` 当日只清一次；`>=2`→WEED）】 |
| `CROP-007` | 一次性作物奖励窗口前一日/首日/末日/后一日 | 只在闭区间内增加 yield，受 max cap。 | 【证据: source:kaggriculture.py:382-388（窗口 `window_start..max_yield_day`，`min(max_yield,...)`）】 |
| `CROP-008` | melon age 8/10/11/12/13，施肥与否 | 验证提前触顶、死回合、衰减起点。 | 【证据: source:kaggriculture.py:11-17,210,382-388（MELON `max_yield_day=12`/`first_yield_day=10`/`interval=0`；WATER 窗口 +1/+2）】 |
| `CROP-009` | ongoing 首产日前/当天/各 interval/超过 max_yield | 只在计划事件累积，事件数达到上限后停止。 | 【证据: source:kaggriculture.py:14-15,767-775（`days_since_first%interval==0` 才生产；`production_count>max_yield` 停止）】 |
| `CROP-010` | ongoing 同日 WATER+有效肥、缺 WATER、有 WATER但肥过期 | 分别 +2/+1/+1，且总 yield_units 截至 max_yield。 | 【证据: source:kaggriculture.py:376-388（`fertilized=was_watered and ...>=day`→+2，否则 +1；ongoing 未浇仍 +1 但连续 2 日未浇变 weed）；`min(max_yield,...)`】 |
| `CROP-011` | FERTILIZE 未来 3 日边界及 day rollover | 生效日集合与 wheel 一致，无 off-by-one。 | 【证据: source:kaggriculture.py:419-426（`fertilized_until_day=max(...,day+2)`→day/day+1/day+2 共 3 日）】 |
| `CROP-012` | HARVEST yield 0/1/max、成熟前/成熟日/衰减期 | 0 为 no-op；有效时一次全收；一次性作物移除。 | 【证据: source:kaggriculture.py:390-417（`yield_units<=0`→no-op；取全部；一次性作物 `tiles[y][x]=None`）】 |
| `CROP-013` | weed 上 DIG；结构占用时 DIG；锁地 DIG | weed 可清；占用动物的结构与锁地按官方 environment no-op。 | 【证据: source:kaggriculture.py:428-435（DIG 清 plant/weed/空结构；含 animal 或锁地→`return`）】 |
| `CROP-014` | harvest 后同回合尝试 PLANT/WATER | 单单位每回合仅一动作，调度器不得假定原子复种。 | 【证据: source:kaggriculture.py:298-302（单位动作单 op；HARVEST 后无二次动作）】 |

### 5.3 动物

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `ANM-001` | BUILD_COOP/PASTURE 在空地、占用地、锁地 | 仅解锁空地成功。 | 【证据: source:kaggriculture.py:437-446（BUILD 要求 tile 为 `None`；LOCKED 在 :324-325 先 no-op）】 |
| `ANM-002` | PLACE 正确/错误动物到结构，n=0/1/>1 | 匹配结构一次只放一个；错误类型 no-op。 | 【证据: source:kaggriculture.py:449-462（匹配结构且 `"animal" not in tile` 才放；`_inv_take` 扣 1）】 |
| `ANM-003` | 同回合买动物并 PLACE | 市场后结算，不能当回合放置。 | 【证据: source（同 interpreter 顺序：PLACE 为单位动作 kaggriculture.py:449，BUY_ANIMAL 为市场单 :581，单位动作循环 :890-916 先于 `_process_market` :918）。行为探针待 E3 脚手架——PLACE 需站在已有结构(如 COOP)且动物已在背包，step0 不可构造】 |
| `ANM-004` | FEED 时背包 wheat 0/1/>1，shed 有但背包无 | 仅从执行单位背包扣 1；重复 FEED 不再扣。 | 【证据: source:kaggriculture.py:482-490（FEED 仅 `_inv_take(inv,"WHEAT",1)`；`fed_today` 防重复）】 |
| `ANM-005` | 连续未喂 0/1/2 天 | 达 2 天逃跑，结构保留。 | 【证据: source:kaggriculture.py:783-798（`consecutive_unfed>=2`→结构保留，动物移除）】 |
| `ANM-006` | CARE 但未 FEED、FEED 但未 CARE、两者都有 | 仅 fed+cared 日 bank +1。 | 【证据: source:kaggriculture.py:800-808（`pending_care_bonus+1` 仅 `cared_today and fed_today`）】 |
| `ANM-007` | CARE bank 跨 goose/cow/sheep interval | 下一次 fed 的计划产出兑现全部 bank 后清零。 | 【证据: source:kaggriculture.py:804-808（生产日 `pop` 消费 bank，非生产日不清零）】 |
| `ANM-008` | 计划产出日未 FEED | base 仍按源码路径核对，care bank 不被错误兑现。 | 【证据: source:kaggriculture.py:800-808（未 FEED 不进入生产分支，bank 不兑现）】 |
| `ANM-009` | yield_units 在 max_held-1/max_held，叠加 base+bonus | 截断到 max_held，不产生隐藏溢出。 | 【证据: source:kaggriculture.py:805（`min(a["max_held"], ...)`）】 |
| `ANM-010` | HARVEST 0/1/max_held 产物 | 一次取走全部当前 yield_units。 | 【证据: source:kaggriculture.py:413-417（取全部 `yield_units`）】 |
| `ANM-011` | fertilizer_available false/true，重复收集 | true 时收 1 后置 false；同日不可重复收。 | 【证据: source:kaggriculture.py:492-499（COLLECT 置 false）；809（日终刷 true）】 |
| `ANM-012` | 未 FEED/CARE 的存活动物日终 fertilizer | 当前 wheel 仍刷新 true；不累积超过 1。 | 【证据: source:kaggriculture.py:809（`tile["fertilizer_available"]=True` 直接赋值，非累加）】 |
| `ANM-013` | 动物逃跑当日 fertilizer/CARE/yield 处理 | 逃跑后只留结构，不产生幽灵产物或任务。 | 【证据: source:kaggriculture.py:795-797（逃跑仅留 `{"kind": structure}`）】 |
| `ANM-014` | 最后可产日前后停止维护 | terminal value 为 0 时可停；仍可清算时不得误停。 | 【证据: source:kaggriculture.py:780,800-805（末产日 `max_lifespan_step` 设定；仍可产时正常累积）】 |

### 5.4 市场、资金和土地

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `MKT-001` | SELL 数量 0/1/shed/shed+1 | 非正数被安全层拒绝；超量只成交至 shed 清零后停止。 | 【证据: source:kaggriculture.py:630-638（`shed.get(item,0)<=0`→False；逐单位 `remaining-=1`）】 |
| `MKT-002` | 背包有货、shed 无货时 SELL | 不成交；agent 不应发出。 | 【证据: source:kaggriculture.py:631（SELL 仅查 `private["shed"]`，背包货不可售）】 |
| `MKT-003` | BUY_PRODUCT/BUY_ANIMAL 在 shed 总量 99/100 | 99 可买 1；100 立即停止。 | 【证据: source:kaggriculture.py:639-648,656-663（BUY 写 shed，`sum(shed)>=shed_capacity`→False）】 |
| `MKT-004` | BUY_SEED 在 shed 满时 | seeds 独立，不受 shed 100 限制。 | 【证据: source:kaggriculture.py:650-655（BUY_SEED 不查 shed，写 `private["seeds"]`）】 |
| `MKT-005` | money 为 price-1/price/price+1 | 分别失败/成功/成功；每个订单前缀均验证。 | 【证据: source:kaggriculture.py:641,651,657（`money<price`→False）】 |
| `MKT-006` | 一个批量订单中途现金耗尽或 shed 填满 | 已成交前缀保留，订单随后停止，其它订单按列表继续。 | 【证据: source:kaggriculture.py:589-603（每单位 commit，`ok` 失败则 `order_states=None`）】 |
| `MKT-007` | 9/10/11 个市场订单，合法与非法混排 | 环境只看前 10；agent 先清洗再裁剪并重算资源。 | 【证据: source:kaggriculture.py:537（`queues.append(q[:max_orders])`）】 |
| `MKT-008` | BUY/SELL 跨 `I0-1/I0/I0+1` | 双侧公式、四舍五入和下限与官方 environment逐单位一致。 | 【证据: source:kaggriculture.py:178-192（`market_price` 双侧公式；`int(round(price))`，`max(PRICE_FLOOR,...)`）】 |
| `MKT-009` | 售价恰为 1 | 成交并收 1，但市场 inventory 不再增加。 | 【证据: source:kaggriculture.py:636（`if price>1: inventory+=1`，price==1 不增）】 |
| `MKT-010` | 双方同品同量同方向订单 | 每单位使用相同 pre-commit quote，随后共同更新。 | 【证据: source:kaggriculture.py:560-603（per-unit lockstep 同 `quoted` 再 `commit`）】 |
| `MKT-011` | 双方同品异量、反向 BUY/SELL、异构订单列表 | ledger 按真实 lockstep 与订单索引顺序一致。 | 【证据: source:kaggriculture.py:560-603（按 `order_states` 索引逐单位 lockstep）】 |
| `MKT-012` | BUY 后立即 SELL（净收益 0）；SELL 后立即 BUY（净损失，非 0） | BUY→SELL：官方 environment对 BUY_PRODUCT 用 post-buy 库存 `inv-1` 报价（kaggriculture.py:578），无变化市场下往返净收益 0，且仅对 WHEAT/FERTILIZER 成立（二者在 PRODUCTS 可 SELL）。SELL→BUY：SELL 用当前库存报价、BUY 用 `inv-1` 报价，方向相反不抵消，净为负（探针实测 WHEAT：-26.0）。BUY_SEED/BUY_ANIMAL 为固定价且不可 SELL，不适用本断言。 | 【证据: microtest（WHEAT BUY step1/SELL step2 net=0.0；SELL step1/BUY step2 net=-26.0）】 |
| `MKT-013` | fertilizer 无 town 消费；wheat/fertilizer 可回购 | 共享库存变化正确，不虚构自然恢复。 | 【证据: source:kaggriculture.py:101,724（`TOWN_CENTER_PRODUCTS` 排除 FERTILIZER；库存仅随交易变动）】 |
| `MKT-014` | HIRE 边际成本、余额刚好不足、日内 hires_today | Fibonacci 成本与失败前缀一致；日终重置计数。 | 【证据: source:kaggriculture.py:675-685（`_hire_cost=mult*fib(n)`）；859（日终 `hires_today=0`）】 |
| `MKT-015` | BUY_LAND 余额边界及超过全部象限 | 按 NE→SW→SE；无钱或全解锁时 no-op。 | 【证据: source:kaggriculture.py:83-84,689-702（`LAND_ORDER=["NE","SW","SE"]`；`LAND_PRICES`；`n_unlocked_extra>=len(LAND_ORDER)`→no-op）】 |
| `MKT-016` | 同回合 HIRE/BUY_LAND 与其它订单的位置交换 | 原子订单按订单索引处理，现金路径随顺序改变。 | 【证据: source:kaggriculture.py:548-558（HIRE/BUY_LAND 先于 per-unit lockstep，按 `player_id` 顺序）】 |
| `MKT-017` | 1.32.7 CARROT/TOMATO/EGG 稀缺侧 `I0-T` / `I0-2T` | 仓库 price oracle 与官方 hinge 完全一致；锚点分别为 CARROT 70/385、TOMATO 84/300、EGG 70/250。 | 【证据: implemented `tests/t2_ledger/test_official_differential.py::test_1327_hinge_price_anchors`】 |
| `MKT-018` | 1.32.6 -> 1.32.7 所有产品高库存侧 `I0+T` / `I0+2T` | 两版官方解释器逐项相同；仓库 price oracle 固定这些不变锚点，防止升级误伤 sell-side ledger。 | 【证据: implemented `tests/t2_ledger/test_official_differential.py::test_excess_supply_price_anchors_remain_unchanged_from_1326`】 |

### 5.5 Town、日界和随机性

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `TOWN-001` | step 0、hour 0/23、day rollover | day/hour/step 映射无 off-by-one。 | 【证据: source:kaggriculture.py:888,926（`day=step//turns_per_day`；`obs0.day=next_step//turns_per_day`）】 |
| `TOWN-002` | town tick 前一回合/当回合/后一回合 | 玩家市场先执行，town 后消费，价格刷新顺序一致。 | 【证据: source:kaggriculture.py:918-919,727（`_process_market`→`_town_consume`→`_refresh_prices`）】 |
| `TOWN-003` | day 9/10/19/20 与每 24 回合 center tick | 1.32.6 无 day-threshold ramp；每个 tick 对非 fertilizer 产品恒定消费 1。 | 【证据: `tests/t2_ledger/test_absorption.py::test_center_demand_constant_no_day_thresholds`；pinned source `townCenterSellInterval=24`】 |
| `TOWN-004` | 商店解锁日 day 3/6/9/12/15/18/21/24（每 3 天，共 8 个实例） | 每次有放回抽取一个商店实例；允许重复，不保证八类齐全。 | 【证据: `tests/t1_capability/test_cap_town_boundary.py::test_unlock_is_with_replacement_not_a_permutation` 与固定 seed 多重集轨迹】 |
| `TOWN-005` | 普通店、单品店、无关产品 | 每 tick 分别 1/2/0 件。 | 【证据: source:kaggriculture.py:715-720（单品店 `multiplier=2`，多品店 `=1`，无关产品不在 SHOPS 内则不减）】 |
| `TOWN-006` | 市场库存不足 town 消费量 | 允许库存降至官方 environment定义范围，价格同步刷新。 | 【证据: source:kaggriculture.py:715-725（直接 `inventory-=mult`，无下限钳制，可为负）】 |
| `TOWN-007` | 同 seed 重跑、不同 seed、玩家编号交换、空地轨迹变化 | 同 seed **且空地轨迹相同**时解锁序列可复现；空地数量变了后续商店可能变。线上 agent 不读取隐藏 seed。 | 【证据: source:kaggriculture.py:869-891（`rng = Random((seed * 1_000_003) ^ day)`；先 `_spawn_weeds` 再 `rng.choice` 抽店）；`+design`（不读隐藏 seed 为 agent 约束）。E2E-006 已记录该耦合】 |
| `TOWN-008` | 已有 8 个商店实例后继续到解锁日 | 列表不再增长但可包含重复类型；实例数不超过 8。 | 【证据: `tests/t1_capability/test_cap_town_boundary.py` 的 cap 与 duplicate guards】 |
| `TOWN-009` | weedSpawnChance=0/1/default，固定 seed | 0 不生成、1 对可用空地生成、default 可复现。 | 【证据: source:kaggriculture.py:836-840（仅 `None` 格、概率 `weedChance`；RNG 由 seed 与 day 派生，与商店抽取共用日终流）】 |

## 6. T2/T3：账本和 Capability 门禁

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `LED-001` | 每个产品库存位于 `I0±{0,1,T,2T}` | 解析价格与官方 environment 锚点一致（`price_for(WHEAT,10000-400)==45`、`price_for(WHEAT,10000)==25`）。**注意：仅锚点断言，无针对官方 `market_price` 的差分测试（INV-011 缺口）**。 | 【证据: implemented `tests/t2_ledger/test_ledger.py::test_wheat_anchor`】 |
| `LED-002` | 批量 0/1/小量/跨曲线锚点/触底 | 逐单位积分等于官方 environment模拟；不使用 `base×q`。 | 【证据: implemented `tests/t2_ledger/test_official_differential.py::test_led002_marginal_paths_cover_empty_single_small_and_floor_cases` + `test_buy_and_sell_paths_move_inventory_in_opposite_directions`】 |
| `LED-003` | 双方买卖 + town 同回合 | inventory、money、price 状态方程守恒。 | 【证据: implemented `tests/t2_ledger/test_timeline.py::test_led003_two_player_sales_and_town_tick_match_official_state` + `test_two_players_receive_same_precommit_quote_per_unit`】 |
| `LED-004` | 现金恰好够总额但不够中间高价前缀 | 按真实顺序判不可行，不用平均价放行。 | 【证据: implemented `tests/t2_ledger/test_timeline.py::test_sell_then_buy_cash_prefix_and_shed_are_order_sensitive`（先卖后买成功；先买后卖记录失败订单且不获得 WHEAT）】 |
| `LED-005` | shed 峰值恰为 buffer 边界及超 1 | 边界可行，超 1 拒绝。 | 【证据: implemented `tests/t2_ledger/test_ledger.py::test_shed_inequality`（buffer 边界与 +1）+ `tests/t2_ledger/test_timeline.py::test_day_ledger_reports_real_peak_and_overflow_at_capacity_boundaries`】 |
| `LED-006` | 生产可行但无法在终局前搬运/出售 | 超出部分 terminal value=0。 | 【证据: implemented `tests/t4_e2e/test_terminal.py::test_end001_final_day_skips_harvest_when_round_trip_cannot_finish` + `test_end006_day28_harvest_still_has_a_day_end_drop`（只执行可完成 HARVEST→DROP→SELL 链）】 |
| `LED-007` | 同候选集中销售 vs 滴卖 | 相同数量/对手/解锁路径比较，避免口径漂移。 | 【证据: implemented `tests/t2_ledger/test_param_grid.py::test_led007_sale_timing_gap_uses_same_quantity_concentrated_baseline`（`sale_timing_value_gap = clearable_revenue - concentrated same-quantity sale path`）】 |
| `LED-008` | wheat 自产/采购/对手采购区间 | shared procurement cost path 覆盖真实官方 environment 结果。 | 【证据: implemented `tests/t2_ledger/test_opponent_flow.py`（`test_led008_shared_path_uses_opp_intervals` 等 5 项）】 |
| `CAP-001` | provenance 为 provisional/unresolved | `can_score` 与 `can_enter_param_grid` 均拒绝。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_cap001_provisional`】 |
| `CAP-002` | ledger-derived + score_only | 可 score，不可进入 param_grid。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_cap002_score_only`】 |
| `CAP-003` | ledger-derived + quota_allowed | 两接口均放行。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_cap003_quota`】 |
| `CAP-004` | CAP verified 但账本行未重建 | 仍拒绝。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_cap004_gated_unverified`】 |
| `CAP-005` | version_specific 哈希匹配/不匹配 | 匹配才允许重建；不匹配回 unresolved。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_cap005_*`（shipped pin 对齐、整体/逐 entry mismatch revoke、verified 不受 version_specific pin 影响）】 |
| `CAP-006` | caps/ledger schema 版本未知或内容哈希损坏 | 构建失败；ONLINE 使用最保守内置 fallback。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_cap006_*`（坏 JSON/根类型/entry 类型/未知 state/缺文件均 fail closed；corrupt profile 仍产出合法 turn）】 |

## 7. T4：调度、安全层与终局

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `SCH-001` | 候选/计划/任务图为空 | 合法 PASS，不异常。 | 【证据: implemented `tests/t3_consumption/test_routing_constraints.py::test_sch001_empty_or_missing_plan_returns_pass_per_unit`（空 dict/None plan 均按公开单位数返回 PASS，不隐式执行成熟作物任务）】 |
| `SCH-002` | 同一单位多个同 deadline 任务 | 稳定确定性排序；资源只消耗一次。 | 【证据: implemented `tests/t3_consumption/test_routing_constraints.py::test_sch002_same_rank_tasks_keep_stable_insertion_order`（同 rank/bias 任务按稳定插入序排序）】 |
| `SCH-003` | 单位路径被 weed、结构或新锁地状态破坏 | 局部修复或 PASS，不发不可达动作。 | 【证据: implemented `tests/t3_consumption/test_routing_constraints.py::test_sch003_stale_free_target_is_repaired_when_board_changes`（weed 改走 DIG 路径；结构/锁地目标丢弃并 PASS）】 |
| `SCH-004` | 新种后剩余动作不足以 WATER | 取消 PLANT，而不是种下后死亡。 | 【证据: implemented `tests/t3_consumption/test_routing_constraints.py::test_sch004_does_not_plant_when_no_same_day_water_turn_remains`（hour 22 可种、hour 23 拒绝种植）+ source:kaggriculture.py:747-763】 |
| `SCH-005` | FEED deadline 与 harvest/shed 冲突 | `consecutive_unfed>=1` 的全部动物先于作物扩张；shed-access 上的动物仍可 FEED；实验层同回合 WHEAT PICKUP 总量不超 shed。 | 【证据: design（agent 调度；结合 source :783-798 动物生存不变量；`tests/t3_consumption/test_routing_constraints.py::test_sch005_same_turn_wheat_pickups_do_not_exceed_shed_stock` 覆盖 `shared_pickup_budget=true`；`test_sch005_default_keeps_historical_unbudgeted_pickup_behavior` 锁定生产默认 OFF。`sch005-pickup-budget-001` train 1/8 clusters 且 mean 回退，故不晋级生产）】 |
| `SCH-006` | shed 90/99/100 与 inbound 同时出现 | 触发 WHEAT 超额周转并为背包入仓腾位；仅保留短期 feed，不得永久锁仓。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_sch006_warn_flush_covers_shed_90_99_100_boundaries` + `test_sch006_backpack_inbound_counts_toward_the_warn_flush` + `test_inv004_flush_never_liquidates_the_feed_reserve`（warn threshold、inbound、feed reserve）】 |
| `SCH-007` | market planner 合并/排序订单后 | 重新验证现金、shed、数量和 Top-10 前缀。 | 【证据: implemented `tests/t3_consumption/test_consumption.py::test_inv004_*`（SELL 前缀、shed/feed reserve、重复 SELL 合并）+ `tests/t4_e2e/test_terminal.py::test_end002_terminal_liquidation_keeps_top_10_sale_values` + `tests/t0_contract/test_schema.py::test_inv002_*`】 |
| `SCH-008` | 事件触发切换但新 archetype capability 不满足 | prune 后留在旧可行计划或 fallback。 | 【证据: design（agent 调度；待 agent 测试）】 |
| `SCH-009` | planner 抛异常、超时、返回半成品/非法动作 | safety 返回 cached feasible action；无缓存则 PASS。 | 【证据: implemented `tests/t6_stress/test_degrade.py::test_perf003_max_degrade_without_a_cached_plan_returns_pass` + `test_perf003_max_degrade_reuses_the_cached_plan` + `test_perf004_a_raising_planner_still_yields_a_valid_action_online` + `test_perf004_episode_survives_a_slow_planner_without_error`】 |
| `SCH-010` | cached plan 与最新状态漂移 | 每回合轻量校验；失效任务局部删除，不盲执行。 | 【证据: implemented `tests/t3_consumption/test_routing_constraints.py::test_sch010_stale_preferred_free_task_is_locally_repaired`（缓存 free-task 作物与当前预算不一致时丢弃 stale target 并重选）】 |
| `SCH-011` | 多单位 FEED/PLACE/PICKUP 与私有背包不匹配 | 任务只分配给实际持有对应物品的单位；当前 wheel 无背包容量上限，携带其它货不构成不可分配。 | 【证据: implemented `tests/t3_consumption/test_routing_constraints.py` + `CAP_UNIT_INVENTORY_CAP`】 |
| `SCH-012` | legacy/greedy/Hungarian 或 E6 开关的实验结果与生产默认漂移 | 版本化结果文件的 decision 必须与 `ROUTING_MODE` / land cap / E6 默认一致。 | 【证据: implemented `tests/t6_stress/test_experiment_decisions.py`】 |
| `GATE-ISO-001` | 两个 file agent 来自不同 worktree，但导入同名 package（如 `src.agent.*`） | 每个 agent 必须在独立解释器加载并持续执行；不得通过共享 `sys.modules` 复用另一 worktree 的实现。两个同名 package 返回不同 marker 时必须保持可区分。 | 【证据: implemented `tools/isolated_file_agent.py::IsolatedFileAgent`（`tools/winrate_gate.py` 再导出）+ `tests/t0_contract/test_winrate_gate_policy.py::test_file_agents_isolate_same_named_packages`】 |
| `END-001` | day 29 成熟作物在近/远 shed、剩余回合恰好不足/足够 | 只安排能在 step 718 前完成 `HARVEST→移动→DROP→SELL` 的作物；不可 blanket PASS。 | 【证据: implemented `src/agent/scheduler_turn.py::_terminal_action` + `tests/t4_e2e/test_terminal.py::test_end001_*`】 |
| `END-002` | 最终回合 shed 多产品且订单种类 9/10/11 | Top-10 选择最大可清算价值，未入选货价值为 0。 | 【证据: implemented `tests/t4_e2e/test_terminal.py::test_end002_*`，含 11 类合成输入 Top-10 截断】 |
| `END-003` | 最终销售价格为 1 | 仍出售，严格优于持有归零。 | 【证据: implemented `tests/t4_e2e/test_terminal.py::test_end002_end003_liquidate_all_shed_products_even_at_price_floor`】 |
| `END-004` | 最后生产事件发生但无运输回合 | 不计虚假 terminal value。 | 【证据: implemented by deadline-aware terminal routing; synthetic boundary cases remain covered by END-001】 |
| `END-005` | 维护已无后续可清算产出 | 可停止 WATER/FEED/CARE，释放动作。 | 【证据: implemented day-29 terminal branch; day-29 hire count is zero and no new seed commitments are made】 |
| `END-006` | 日终自动倒仓与 episode 结束同边界 | day 28 hour 23 仍可收获并在日终入仓；day 29 无下一次倒仓。 | 【证据: implemented `tests/t4_e2e/test_terminal.py::test_end006_day28_harvest_still_has_a_day_end_drop` + END-001】 |

## 8. T5/T6：整局、镜像、性能与打包

| ID | Corner case | Oracle | 证据 |
|---|---|---|---|
| `E2E-001` | agent vs PASS，固定 seed 集 | 720 回合、0 Error、所有全局不变量成立。 | 【证据: implemented `tests/t4_e2e/test_e2e.py::test_e2e_full_run`】 |
| `E2E-002` | agent vs starter/random/冻结版本/公开回放压力池 | 交换玩家编号均跑满；不以环境失败制造胜局。公开回放动作只作 open-loop pressure，不冒充 reactive 原 agent。 | 【证据: implemented `tests/t5_mirror/test_replay_pool.py` + `tools/run_replay_pool.py`；6 场 DONE/DONE、action SHA-256 固定】 |
| `E2E-003` | agent 精确自博弈，固定 seed | 双方调用相同 `agent`，均 DONE 且己方余额 >3000。 | 【证据: implemented `tests/t5_mirror/test_animal_archetype.py::test_e2e003_exact_mirror`】 |
| `E2E-004` | 同 archetype 小参数扰动 | 对手少买 1 melon seed，其余继续走 live policy；双方 DONE/DONE。 | 【证据: implemented `tests/fixtures/frozen_top_opening.py::perturbed_agent` + `test_e2e004_param_perturb`】 |
| `E2E-005` | 对手极端（`random` agent）早卖/晚卖/不卖/大量买 wheat | 己方仍保持现金、shed、feed 和清算可行（双方 DONE/DONE）。 | 【证据: implemented `tests/t5_mirror/test_animal_archetype.py::test_e2e005_opponent_extreme`】 |
| `E2E-006` | 多 seed 覆盖所有首店及解锁排列代表 | 不依赖隐藏 seed；观测驱动承诺正确。 | 【证据: implemented `tests/t6_stress/test_seed_coverage.py`（首店映射**运行时自发现**，不可钉表：source :836-840/:869-891 中 `_spawn_weeds` 与首店抽取共用同一 rng，抽取位置随 agent 行为漂移。seed 擦除为置 `None` 而非删键，见 `utils.py:227-230`）】 |
| `PERF-001` | step 0 冷启动 | import、初始化和首动作在预算内；不在线建大表/JIT。 | 【证据: implemented `tests/t6_stress/test_perf.py`（**必须新进程测**，同进程会量到热缓存假绿）；2026-08-11 实测 0.0286s / budget 0.900s】 |
| `PERF-002` | 普通/日界/事件触发回合 | 分别记录 p50/p95/p99/max；普通回合无全量重算。 | 【证据: implemented `tests/t6_stress/test_perf.py` + `tools/perf_baseline.py`；2026-08-11 normal p99 0.00137s / day_boundary p99 0.00048s；`param_grid` 每局重建计数 = 1】 |
| `PERF-003` | overage 60/阈值/0 | 按固定顺序降级，safety 永不被关闭。 | 【证据: implemented `src/agent/degrade.py` + `tests/t6_stress/test_degrade.py`。剥离集恒为固定序列的**前缀**（`stripped_stages` 断言），故「跳序剥离」在结构上不可能；`safety` 不是 rung，`enabled(SAFETY, *)` 恒 True。档位表实测：overage 60→L0、10（阈值）→L1、5→L2、2.5→L3、0→L4；断言打在 `decide`/`build_market_orders`/`_track_opponent`/`sanitize` 四个**真实调用点**上而非控制器自述。L3 deny 标记 `implemented=False`（E7 未落地，不虚报保护）】 |
| `PERF-004` | 人工注入慢 ledger/planner | 超时返回 cache/PASS，episode 不 Error。 | 【证据: implemented `tests/t6_stress/test_degrade.py`。差分实验注入 360ms planner（超过冻结 normal 300ms）；对照组预算抬至 999s，处理组必须显著减少慢调用并保留再探测；整局 status `DONE/DONE`、reward 非 None】 |
| `PERF-005` | 当前 production 配置 + 当前 engine pin | seed-0 固定行为指纹只作为 release-only production canary；不得代替 degrade、OFF-path 或候选机制测试。 | 【证据: implemented `tests/t6_stress/test_production_fingerprint.py`（根 shop-router-0909 vs PASS seed 0 锚点 **195736.0**）；**149105 是 displaced King buy 30**；**149519 是 legacy Hungarian**；历史 Hungarian main 锚点 151593】 |
| `PKG-001` | tar.gz 根目录 main.py、大小边界、无父目录依赖 | 空目录解压后可导入和调用。 | 【证据: implemented `tests/t6_stress/test_packaging.py` + `tools/package.py`；0909 生产包约 167.6 KiB / 3 members（main.py + actions.json + LICENSE.txt）】 |
| `PKG-002` | 禁网络、只读 cwd、无项目环境变量 | 720 回合可运行且零写盘。 | 【证据: implemented `tests/t6_stress/test_packaging.py`（socket 打桩为抛异常 + 清空 env + 前后文件快照比对）】 |
| `PKG-003` | 仅提交白名单依赖 | 无本地 `.venv`、绝对路径或隐式 site-packages 依赖。 | 【证据: implemented `tests/t6_stress/test_packaging.py`（`-S` 无 site 冒烟 + 绝对路径扫描）。扫描口径为**真实机器绝对路径**：裸 `.venv` 子串会误伤 `build_id.py` 中的相对 walk 过滤器】 |
| `PKG-004` | caps/budget/strategy 缺失或损坏 | BUILD 阻断；SIM_EVAL fail-fast；ONLINE 不抛异常但记录错误并降级。 | 【证据: implemented `tests/t6_stress/test_packaging.py`、`tests/t0_contract/test_repair_regressions.py` + runtime validators】 |
| `SUB-001` | Kaggle 按**位置**取 agent：`get_last_callable` 返回 `[v for v in env.values() if callable(v)][-1]`，再按 `args[:fn.__code__.co_argcount]` 截参 | 被选中者必须是 `agent` 且 `co_argcount == 2`；对真实线上观测的 step 0 动作**不得等于**引擎缺省 `{"farmer":["PASS"],"hands":[],"market":[]}`。 | 【证据: implemented `tests/t0_contract/test_submission_entrypoint.py`（6 例，含"尾随零参 callable"反例）+ `tools/package.py` SUB-001 门禁（打印 `kaggle-selected callable`，非 `agent/2` 或返回缺省动作即 FAIL）。夹具 `tests/fixtures/server_obs_step0.json` 取自真实 episode 91554731。**此前所有测试都按名字 `from main import agent` 取函数，故对该缺陷完全不可见——这正是 55397849 全 720 回合空动作却测试全绿的原因**】 |
| `COV-001` | 任何"公开池里没有更强的／没有新代码"的结论 | 引用方必须带**覆盖三件套**：`pages`、去重 `unique refs`、`reached_end=true`。缺任一件只能写成"本次返回范围未见"。API 实测单次只回 100 行（`--page-size` 给 100／200／1000／2000 结果相同），所以请求更大不报错、只返回短页，而短页会被翻页终止判据读成"到头了" | 【证据: implemented `tests/t0_contract/test_open_source_discovery.py`（5 例：翻到尽头、跨页重复只数一次、不穷举即抛、空清单即抛、超限请求被夹到 100 且第一页 100 行不得算作全量）＋ `tests/t0_contract/test_competition_observer.py`（清单翻页与 `page_size_effective` 上报）＋ `tests/t0_contract/test_top_tier_kernel_census.py` 的夹取与穷举例。**成因**：`audit_open_source.py --discover` 此前固定 `--page-size 1000` 且不翻页、无测试，把"608 条里看 100 条"报成全量，文档还把这条命令写给后来人】 |
| `STAT-001` | 两臂在**同一 seed 集、镜像双座、同一考官**下比胜率 | 设计蕴含的检验是 **McNemar 的 discordant pairs**，不是把簇当独立抽样取 Wilson／两比例；报告时把"任一方平局"的配对单独计数、不折进检验。**判据不变**：Wilson 那一半仍是本仓历史门禁，McNemar 自 2026-09-28 起只作并列上报字段，`p` 在无共同种子时为 null 而非 0 或 1 | 【证据: implemented `tests/t0_contract/test_winrate_gate_policy.py` 的手算已知答案 4 例（b=10,c=2 → 158/4096；b=8,c=0 → 2/256；b=7,c=1 → 18/256；对称与 1-0 必须封顶 1.0）、平局排除与无共享种子报 null 的计数例；`winrate_gate.py` 的改动为**纯新增 56 行、0 行删除**，故 `classify_verdict` 与两条阈值不可能被改到】 |

> **`SUB-001` 为何单列**：它不检验 agent 的任何行为，只检验**入口绑定顺序**。`main.py` 曾先绑 `agent` 后绑 `print_build_id`，Kaggle 于是选中后者、以零参调用、拿到 `None`，引擎替换为缺省 PASS——全程无异常、无 stderr，ONLINE 兜底从未触发。任何"按名字取 agent"的测试都测不到它。

### 8.1 策略模块装配管线检查

策略模块装配管线是离线研究与治理层，不授权上传，也不替代 `EVAL-01`。

```bash
python tools/strategy_module_assembly.py validate
python tools/strategy_module_assembly.py matrix
python tools/strategy_module_assembly.py queue --parent V50
python tools/strategy_module_assembly.py compose-plan --parent V50
python tools/strategy_module_assembly.py audit-source --parent V50 --source .research/open_source/extracted_agents/ahmedberatozer__kaggriculture-v50-early-yarn-commit/capture-refresh/main.py
pytest -q tests/t0_contract/test_strategy_module_assembly.py
```

- `validate` 只校验 `replay_catalog/references/strategy-module-registry.json` 的 schema、来源和状态枚举。
- `matrix` / `queue` 只分类兼容性；`INCONCLUSIVE_LOW_POWER` 不是拒绝结论。
- `compose-plan` 必须输出 `not_upload_authorizing=true`，且已在父包中的模块不得重复装配。
- `audit-source` 是静态源码审计，只能把模块标为父包已内置；不能证明该模块的独立因果价值。
- 真正 release candidate 仍需单模块安全筛选、组合反向消融、严格 paired gate、package audit 和 submission guard。

## 9. 属性测试与有状态 Fuzz

### 9.1 生成域

- 数值：`-1, 0, 1, limit-1, limit, limit+1, large, NaN, ±Inf`；
- 时间：`step 0/1/22/23/24`、day 3/10/20 边界、step 718/719；
- 库存：每品 0/1、shed 总量 99/100/101、市场 `I0±1` 和价格地板；
- 地图：四角、四边、shed 四入口、锁定/解锁、空地/作物/结构/weed；
- 动作：合法、未知、缺参、超参、乱序、重复、跨资源冲突；
- 对手：PASS、同订单、反向订单、异构列表、极端供给/采购；
- capability：每种 provenance/usage/status/hash 组合。

### 9.2 必测属性

1. 任意生成 observation 经 parser/safety 不抛异常并返回 schema-valid action。
2. safety 是幂等的：`safe(safe(action)) == safe(action)`。
3. 增加不可用资源不能增加可执行任务；增加合法资源不能使原可行计划无故变非法。
4. 市场逐单位模拟前后 money + inventory 变化与官方 environment一致，价格始终为有限整数且 `>=1`。
5. 调度器每一步只移动到相邻合法坐标或执行当前位置动作。
6. 任意局部修复后重新满足 `INV-002` 至 `INV-010`。
7. 同 seed/同构建重放动作轨迹得到同一公开状态与终局 reward。
8. 任意异常注入仅增加 fallback/告警，不产生 Error 或越过 safety。

Fuzz 失败必须自动保存 seed 与动作轨迹，并执行 shrinking，固化为具名回归用例后才能关闭。

## 10. 覆盖门槛

- **每次修改**：受影响模块的确定性案例 + 全局不变量 + 最小 E2E。
- **E2 前**：`ACT/UNIT/CROP/MKT/TOWN/LED/CAP/SCH/END` 中与纯作物相关的 P0 全部 passing；至少一组随机状态 fuzz 和多 seed 720 回合。
- **E3 前**：全部 `ANM-*` passing；动物 mirror 与 wheat 紧缺压力局通过。
- **E4 前**：`TOWN-*`、共享市场账本和解锁路径代表集通过。
- **任何提交前**：T0–T6 对应强制集、step0 冷启动、只读/无网络打包冒烟、完整 720 回合、exact mirror、玩家编号交换全部通过。

代码覆盖率只作漏测信号，不作唯一门槛；关键分支必须以测试 ID 明确覆盖。新增机制、状态字段、fallback 或市场分支时，必须先在本文新增/更新测试 ID，再实现代码。