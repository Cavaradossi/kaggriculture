# Kaggriculture Research Portfolio

本文是唯一的当前、带日期研究状态索引。机制事实看 `MODELING.md`，稳定问题合同看 `PROBLEM_MAP.md`，实现契约看 `BLUEPRINT.md`，完整旧实验按 ID 在 `EXPERIMENT_HISTORY.md` 和结果目录检索。

## 1. 当前状态

状态口径：2026-08-18，Asia/Shanghai。公开分是动态外部观测，不是跨时间策略消融。


| 项目                | 当前事实                                                                                                                        | 证据与边界                                                                |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `main` production | `staged_cap2=true`、`terminal_sweep=true`、`opening_book=false`、`overlay_lookup=true`（P3 冻结表端口）；三象限上限，wheat 50 / melon 15 / strawberry 34；Hungarian | `src/agent/params/strategy.json`；`exp/win/p3-port` |
| incumbent         | `55475353` / `6ad08fe`；最新 restore `55594768`（`PENDING`） | `SUBMISSIONS.md`；CLI |
| 最新 challenger     | `55594744`，P3 overlay 端口；未收敛。前一个 `55575319` 留存约 `889.0`（2026-08-18 CLI） | Kaggle CLI 2026-08-18 ~15:01 Asia/Shanghai |
| latest-2 最近记录     | `{55594768, 55594744}` | CLI；动态槽位须重查 |
| 生产与线上差异           | 本分支 `overlay_lookup=true` 已上传为 `55594744`；`main` 尚未合入 | 分支 diff |
| 总体差距              | 多轮局部变体大多落在相近 rating 带；本地对自身 production 的强结果没有等比例转化为强手层胜率 | 历史 submissions；不可把 rating 当比例尺度 |




## 2. 路线组合看板


| 路线        | Problem ID                        | 当前最好证据                                                                                | 已排除的具体实现                                                                                  | 当前状态                   | 下一问题                                                             |
| --------- | --------------------------------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ---------------------- | ---------------------------------------------------------------- |
| 机制与账本     | `MECH-01`                         | 1.32.6 的动作、价格、town、作物、动物与库存关键语义已有源码/微测                                                | 旧 1.32.4 town 阶跃、错误 SELL/BUY 假设                                                           | `STABLE_FOUNDATION`    | 仅在版本或未覆盖边界变化时重开                                                  |
| 生产与资本     | `ECON-01`                         | 活农场 pickle fork 24 步 mismatch 0；冻结 macro 可执行；`score_candidate` 一日相对 MAE≈2.58 不是活农场 forward | 阈值守卫 `capital_payback`/`day_cash_dp`（OFF）；`option_consumer` 增产但转移给对手；账本当 1 日 forward；ECON-02 三冻结 overlay train 对 production 均值均负 | `OPEN`                 | `CARD-ECON-02` 已 `DECIDED_REJECT`。当前生产卡是 `CARD-POLICY-P3-PORT` |
| 市场博弈      | `MARKET-01`、`OPP-01`              | 合成信念 WHEAT Bellman 已修；OPP-01 标签退化；EVAL incumbent WHEAT 非零日率约 `0.51`；OPP-02 FERTILIZER 守恒否决；MARKET-03 WHEAT 区间未过 `0.9×` persistence | E6 规则消费者、合成 HMM 当真实信念、production self-play 当唯一对照、未过门的 interval CVaR 消费者 | `OPEN`                 | 当前无 `PLAN_READY`。`CARD-MARKET-03` 已 `DECIDED_REJECT`；不自动开 MARKET-04 |
| 路径与调度     | `ROUTE-01`、`ASSIGN-01`、`SCHED-01` | Hungarian 生产可用；foundation 上 BFS=A* 10,010/10,010                                      | ROUTE-ZONE-001、mission stick、旧 deadline scheduler；foundation 随机 Manhattan gap 不能评价生产 cost | `OPEN`                 | `CARD-SCHED-02` 规格已齐但仍不激活；禁止扩 foundation 随机图 |
| 搜索与 value | `VALUE-01`                        | production-state atlas 已能打终局 option 标签；1 日 rollout 在 late/liq 有诊断相关 | P2-P2J 弱教师；P5 terminal evaluator；VALUE-02 `ledger_proxy`；VALUE-02 `phase_option_prior`（连设计集 early 也负） | `OPEN`                 | 快照+option 名的手写净值不够；未证明存在可观测 teacher。不自动开 VALUE-03 |
| 蒸馏与 ML    | `DISTILL-01`、`OPP-01`             | P3 lookup 端口在当前 production 上 validation/holdout 对 production 与 incumbent 均为 `STRICTLY_BETTER`；对冻结 P3 16 平 | replay 动作模仿、无 oracle gap teacher、复用 seed 的 crop-cap 蒸馏                                    | `OPEN`                 | `CARD-POLICY-P3-PORT` 已 `DECIDED_ACCEPT`；教师未过 VALUE/OPP 前不选新模型族 |
| 评测外部有效性   | `EVAL-01`                         | P3 对 production 与 incumbent 双座位 Wilson 均 `STRICTLY_BETTER`；配对 margin Spearman `≈-0.03`，production 不得再当唯一晋级对照 | 弱锚点饱和、own cash、塌缩 scripted、短期 publicScore                                        | `OPEN / CROSS-CUTTING` | `CARD-EVAL-01` 已决。holdout `13624–13639` 未读 |




## 3. 关键路线结论



### 3.1 生产不是统一运筹模型

当前线上策略是机制事实、手写阶段规则、replay 启发和局部实验晋级的组合。解析账本提供价格、吸收、shed、现金和期限边界，但没有一个可求解的统一优化器生成完整策略。运筹学只适用于 `ASSIGN-01`、`SCHED-01`、`ECON-01` 等局部合同；博弈、预测、value learning 和统计评测分别使用自己的模型与指标。

### 3.2 P3 lookup：真实小增益，不是架构阶跃

`CHAMP-P3-CONFIRM` 在 seeds 1070-1077、1086-1093、1094-1101 三块均相对 production `8W/0L`，mean paired margin 分别约 `+6437/+6209/+7378`，CVaR 门通过，0 crash。上传 `55575319` 后长期 publicScore 约 `941.5`；它优于同期 restore 观测，但输给稳定约 1050 的强手样本，不能支持“已接近 top tier”。结论是 lookup overlay 可产生线上可见但有限的改善，同时证明当前本地 control 分布高估了外部效果。

证据由 `sub/2026-08-17-p3-lookup-55575319` 固定于 `2c6ea81`；生产 port 未合入 `main`。

### 3.3 P5：当前 evaluator 失败，不关闭搜索家族

P5 完成 micro、4-seed probe 和 4-seed calibration，未运行 720 train，后续 splits 未读。三个 terminal score 对未来 margin 的 mean Spearman 约 `-0.025`，因此停止扩大深度是正确的。远端 decision 使用 `NO_ORACLE_GAP` 措辞过强；准确状态是 `PROBE_REJECTED / TERMINAL_EVALUATOR_NOT_PREDICTIVE`。它否定当前状态表示和 terminal evaluator，不否定 engine rollout、beam 或树搜索家族。

证据由 `archive/win/p5-daily-beam` 固定于 `7937c59`。

### 3.4 Foundation oracles v1：基础资产，不是 teacher

- Atlas：1,000 状态、0 crash；pooled 1/2/4/8 日 Spearman `0.80/0.86/0.92/0.94`，但多数 generator 的 macro 几乎不改变终局；真正敏感的 `early_sell` 一日 top-1 仅 `0.569`。不能据此训练 student。
- Market：引擎 BUY/SELL/lockstep/order cap/cash/town/terminal micros 通过。当前 lookup 的 robust/CVaR 只在本步比较并复用 expected continuation，不是真正的全程 robust/CVaR Bellman policy。
- Scheduling：BFS 与 A* 全一致；4,025 个 Hungarian gap 比较的是 rank-scaled production cost 与纯 Manhattan exact cost，不能判 Hungarian 错。当前资产是 path/assignment benchmark，不是跨回合 scheduling oracle。

证据由 `archive/win/foundation-oracles-v1` 固定于 `580fb62`。不整体合入其约 29k 行结果；后续只选择性移植可复现工具、微测和摘要。

### 3.5 MARKET-02：合成信念三算子可一致，不是生产策略

`MARKET-BELLMAN-REPAIR-001` 在 pin `1.32.6` / `fb9215c5…` 上微测 0 mismatch。WHEAT 网格 45,864 态、`H=12`，expected/robust/CVaR 各自递推 residual 均为 0；共用 `V_expected` 的 robust 备份与独立 `V_robust` 的 gap 约 `2.72`。固定 dump 路径上 expected 与 robust 动作一致。门 1 WHEAT+MELON `H=3` residual 亦为 0。这只证明合成已知类型信念上的 Bellman 正确性，不能授权 `strategy.json` 消费者或学习 HMM。

### 3.6 OPP-01：守恒可重跑，production self-play 没有 WHEAT 净卖出

`RESIDUAL-SUPPLY-FORECAST-001` 在 1.32.6 上，当座 1 该品订单非零时守恒 0 mismatch。validation 上 WHEAT 与 MELON 的非 OOD 日净卖出恒为 0，persistence 与 3 日均值都退化成零点区间。冻结门禁字面通过，但不证明预报技能，也不能给 MARKET-02 提供真实信念。

## 4. 当前研究卡片

卡片状态遵循 `PROBLEM_MAP.md`：`DRAFT -> PLAN_READY -> RUNNING -> DECIDED -> ARCHIVED`，也可为 `BLOCKED`。任何目标模式结束后必须重新比较路线瓶颈，只留下一个最高优先级 `PLAN_READY` 卡片；不得因上一轮做过某路线便自动延续。`CARD-MARKET-02`、`CARD-OPP-01`、`CARD-EVAL-01`、`CARD-OPP-02`、`CARD-MARKET-03`、`CARD-ECON-01`、`CARD-ECON-02`、`CARD-POLICY-P3-PORT` 均已决。不开 MARKET-04，不激活 SCHED-02，不自动开 VALUE-03。holdout `13564–13579`、`13624–13639`、`13764–13779`、`13864–13879`、`13924–13939`、`14032–14047`、`14128–14143` 仍密封（`14220–14235` 已按冻结阈值读完）。上传 challenger 后本分支停止并等待收敛。当前无新的 `PLAN_READY`。

每张卡片必须包含以下组合治理字段：

- **class**：`FOUNDATION` 只建立可复用机制/工具；`DIAGNOSTIC` 只判别假设、数据或评测；`PRODUCTION_CANDIDATE` 必须包含从实现、闭环消融到 release gate 的明确路径。
- **submission_capable**：只有 `PRODUCTION_CANDIDATE` 可为 `yes`；`yes` 仍不替代严格配对、安全、性能、打包和 latest-two 门禁。
- **distance_to_upload**：列出上传前仍需完成的具名阶段数量和名称；若依赖尚未成立，写 `BLOCKED: <dependency>`，不得用主观百分比。

一条 `exp/<os>/<topic>` 分支只能执行一张卡片。卡片内部可以有预注册的分阶段停止门，但卡片一旦 `DECIDED`，当前分支和目标执行必须停止；下一张卡只能经重新比较组合后在新分支启动。连续两张已决卡若均为 `FOUNDATION`/`DIAGNOSTIC`，不得自动把第三张非生产卡设为 `PLAN_READY`；下一步只能是 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT`，或明确请求组合/合成审批。非生产卡不得因某项离线门通过而自动接生产、进入 release gate 或上传。

### CARD-VALUE-02 Production-State Value Atlas

- **状态**：`DECIDED_REJECT`（本卡已测的可观测 evaluator，不关闭 `VALUE-01`）
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: observable evaluator showed no preregistered oracle gap; a later production card must still synthesize and close-loop gate a consumer`
- **证据**：`exp/win/value-atlas-v1`；256 态 `generator_development_labels.jsonl`；`generator_development_score_13000_13015.json`。未读 validation/holdout，未训 student，未改 `strategy.json`。
- **`ledger_proxy`**：`REJECTED_IMPLEMENTATION`。macro Spearman `-0.036`；mid / liquidation 为负。失败原因可核对：mid 终局赢家经常是 `withhold`（共享市场），该代理把 withhold 排最后；liquidation 赢家经常是 `continue`，该代理用虚构小麦残值抬高 `buy_land`。
- **`phase_option_prior`**：`UNREGISTERED_POSTHOC`。用 13000-13015 的终局赢家做成 phase→option 表后，**同一设计集**上 early 仍为 `-0.084`（两源），已违反“任一层不得 <0”。不再用 13016-13031 去调表，也不读 validation。
- **诊断**：`horizon_1` 在 late/liq 约 `0.70`，mid 约 `0.02`。短视野引擎 rollout 不是线上可观测 evaluator，只说明标签非全噪声。
- **决策**：当前“快照可观测特征 + option 名”的手写净值不能排序终局 option。这不是 teacher 成功，也不能蒸馏。`VALUE-01` 仍 OPEN。
- **下一张 `PLAN_READY`**：无。不自动开 VALUE-03 / SCHED-02。
- **Problem**：`VALUE-01`、`EVAL-01`；服务 `DISTILL-01`，本轮不训练 student。
- **唯一假设**：从真实 production continuation 采样、按 day/phase/liquidation posture 分层的状态，能使至少一种可观测 terminal evaluator 对 option 终局 game-margin 排序产生稳定、非退化的预测力；foundation scripted atlas 的 pooled 高相关不能回答此问题。
- **输入**：从 `main` production 和冻结 P3 artifact 的真实引擎闭环状态；production continuation 必须是每个状态的候选；仅使用线上可观测特征训练/评分，完整环境只用于离线反事实标签。
- **输出**：版本化 state manifest、候选 option、1/2/4/8 日与 terminal margin、分层 rank/regret、资源消耗和 evaluator decision。
- **代码范围**：新建离线 `tools/` runner、prereg 和 `results/` 摘要；不得修改 `strategy.json`、`policy.py`、production scheduler/market planner，不上传。
- **数据边界**：预留互斥 seed blocks：generator-development `13000-13031`、evaluator-train `13032-13095`、validation `13096-13127`、sealed holdout `13128-13159`；正式 prereg 必须先登记到 seed registry。按 episode 切分，同一 episode 的不同 day 不得跨 split。必须覆盖 day `3/5/8/11/14/18/22/25` 与 production/P3 两种状态来源。
- **正确性 oracle**：状态 fork 后 production continuation 的动作序列与未分叉原轨迹一致；相同 root/option/seed 可复现；候选合法且 0 crash；标签使用终局 game margin，不使用 own cash 替代。
- **主指标**：各 phase/generator 的 Spearman、NDCG、top-1 regret；同时报告 ties/no-effect rate。pooled 指标不能单独晋级。
- **通过线**：进入 validation 前，每个 `{source, early/mid/late/liquidation}` 关键层至少 30 个非 tie 状态且至少 3 个 action-hash distinct option；validation macro-averaged Spearman `>=0.35` 且比 cash-only 高 `>=0.15`，NDCG@3 `>=0.75`，median top-1 regret 不高于 cash-only 的 `50%`，任何关键层 Spearman 不得 `<0`。不满足即 `DECIDED_REJECT`，不读 holdout。holdout 门在 prereg 中固定为同指标不回退；不得从 train 结果改阈值。
- **预算**：先做 <=100 状态 smoke；通过 distinctness、fork equivalence、分层覆盖后最多生成 2,000 个 labeled states 或运行 12 小时，以先到者为准。每个 checkpoint 持久化；初始最多 2 workers，RSS 达物理内存 75% 即停止扩并发，单任务失败可恢复但不得重复计样本。
- **停止条件**：fork 不等价、关键层候选无行为差异、validation 不优于 cash-only、资源超过 prereg 上限，任一即停；不以“机器空闲”为扩样理由。
- **交付**：一个 `prereg(...)`、一个 `experiment(...)`、一个 `record(...)` 以内的逻辑 campaign；结果更新本卡与 `EXPERIMENT_HISTORY`，并重新评估下一卡。
- **禁止结论**：smoke/pooled correlation 不得称 teacher 成功；没有 oracle gap 不得蒸馏；本轮不得读 holdout、改生产或上传。



### CARD-MARKET-02 Robust Bellman Repair

- **状态**：`DECIDED_ACCEPT`（仅合成已知信念网格的 Bellman 正确性；不接生产、不蒸馏）
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: synthetic-belief residual=0 does not specify a live opponent interval or a production consumer`
- **证据**：`exp/win/value-atlas-v1`；`src/agent/experiments/results/market_bellman/summary.json`。未读 `13208-13223`，未改 `strategy.json`，未上传。
- **门 0**：WHEAT `H=12`、45,864 态，三算子 residual `0`；至少一格 CVaR 动作≠ expected/robust；固定 dump 消融 mismatch `0`；共用 expected continuation 的 robust gap `≈2.72`。
- **门 1**：WHEAT+MELON `H=3` residual `0`，337 格动作分歧。只说明联合备份仍可一致，不授权多品生产。
- **快照**：`13200-13207` 投影态上 sell-all 相对 expected DP 的 mean regret `≈488`。不是闭环胜率。
- **决策**：接受已测合成信念 oracle。禁止据此打开 `e6_consumer`、改市场规则或蒸馏。`MARKET-01` 仍 OPEN。
- **下一张 `PLAN_READY`**：无。不自动激活 SCHED-02，不续跑 MARKET 网格。
- **Problem**：`MARKET-01`。依赖 `MECH-01`。不消费学习型 `OPP-01` 信念，不改生产。
- **唯一假设**：在合成已知类型信念（非 replay HMM）的 WHEAT 网格上，expected / robust / CVaR 各自 Bellman 递推后 residual 均为 0，且至少一格 greedy 动作三者不一致。不能授权多产品生产或线上消费者。
- **已冻结的对手转移**：`synthetic_belief`。类型 `{withhold, persist, dump}`，对角占优 3×3 与发射 `{0,1,3}` 写在 prereg，实现不得改。信念为 0.2 单形（21 点），观测合成净卖出后 Bayes 更新。禁止学习 HMM。固定 adversary 只做塌缩消融。`set_valued` 不再是正式 oracle。
- **产品边界**：门 0 只穷举 WHEAT。门 1（WHEAT+MELON、共享订单槽）仅在门 0 通过后跑；失败记 `MULTI_PRODUCT_INCONCLUSIVE`，不得放宽门 0。禁止 STRAWBERRY+。
- **状态与 horizon**：`remaining_days ∈ {0..H}`，smoke `H=6`，全表 `H=12`；`own_shed_wheat ∈ {0,1,2,4,8,16}`；`I` 绕 10000、桶宽 200、7 桶；`orders_left ∈ {0,1,5,10}`。终局库存价值 0。
- **动作**：WHEAT `SELL` `{0,1,2,4,all_legal}`。不枚举 `BUY_LAND`/`HIRE`。
- **三个 continuation**：expected / robust / CVaR(`α=0.4`) 各有 `V_*`，禁止共用 expected continuation。
- **输入**：合成网格为主；快照 `13200-13207` 只评 regret。禁止 VALUE-02 val/holdout、P3 overlay、`13208-13223`。
- **输出**：三张表、residual、分歧证明、固定 adversary 消融、快照 regret、可选门 1 摘要。不改 `strategy.json` / `market_planner.py` / `policy.py`，不上传。
- **代码范围**：`tools/market_bellman.py`、prereg、`results/market_bellman/`。微测 seed `13400-13407`。
- **正确性 oracle**：引擎 BUY/SELL/town/lockstep/订单帽/终局残值；三算子 `max |Bellman residual| = 0`（`1e-9`）。
- **主指标**：residual、policy regret、worst-case/CVaR。禁止胜率。
- **通过线**：微测 0 mismatch；三 residual=0；至少一格三动作不同；固定 dump 路径上 expected 动作=robust 动作。
- **预算**：48 小时，`min(cpu,8)` workers；RSS 75% 停扩。一次修复 pass 后 residual 非 0 即 `DECIDED_REJECT`，不准靠 MELON 或改转移矩阵蒙混。
- **停止条件**：微测失败、residual 非 0、三策略处处相同、超时、改 `strategy.json`、启用学习 HMM/`e6_consumer`。
- **禁止结论**：网格正确 ≠ 生产策略；合成信念 ≠ 对手意图可识别；门 1 ≠ 多品授权。

### CARD-SCHED-02 Engine-Aligned Task Graph

- **状态**：`DRAFT`（规格已齐、阻塞已消；**不是**当前 `PLAN_READY`，计划模式不得实现）
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: not the current PRODUCTION_CANDIDATE; task-graph exact benchmark is not a submission path`
- **Problem**：`ROUTE-01`、`ASSIGN-01`、`SCHED-01`。
- **目的**：用生产 `task_cost` 和真实轨迹切片做小型 exact benchmark，证明单回合指派与最多 3 回合窗口的调度 gap；不扩 foundation 随机 Manhattan 图。
- **已冻结的任务图 schema**：节点 `{id, kind, target:[x,y], rank, bias, compatible, deadline_turn, requires[], produces[]}`。`kind ∈ {water, harvest, feed, care, pickup_wheat, pickup_product, drop, weed_dig, plant}`。**禁止**把 `SELL` 做成单位节点：`SELL` 只从 shed 出货，属同回合 `market_planner`。边是 precedence（空背包则 `pickup_wheat → feed`；背包满则 `harvest → drop`；濒死浇水 deadline 先于低 rank 收获）。
- **已冻结的资源携带**：单位背包小麦（FEED 前置）；单位身上的收获物；shed 容量 100；小麦饲料在背包或 shed。禁止资源穿越（无小麦 FEED、未收获 DROP、未入 shed 当已 SELL）。
- **exact objective**：必须是生产 `src/agent/routing.py:task_cost` = `rank * 1000 + bias + Manhattan`；不兼容为 `INCOMPATIBLE_COST=1e6`。生产 `routing_mode=hungarian`，zone extras OFF。禁止用纯 Manhattan 冒充。跨回合窗口目标 = 各回合 assigned `task_cost` 之和 + `PRIORITY_SCALE`（1000）× 错过的濒死浇水/喂食 deadline。
- **实例来源与规模**：从 **新** production 轨迹切，不复用 VALUE-02 / MARKET-02 seeds。development `13300-13307`，days `3/8/14/22`、hour 0。单回合 brute-force：`≤4` 单位 × `≤6` 任务。跨回合：`≤3` 回合、`≤5` 个仍打开的任务。更大实例只报 Hungarian/greedy，不得称 exact。unused `13308-13315` 本卡未激活故不读。
- **与 ASSIGN-01 的边界**：单回合 exact vs Hungarian 只验收 `ASSIGN-01`。跨回合窗口才碰 `SCHED-01`。单回合 gap 不得宣传为调度已解。
- **正确性 oracle**：小图 exact（指派枚举 / 3 回合 DFS）；每步单位动作经真实引擎合法；无资源穿越。BFS 路径 cost 与生产 `task_cost` 中的 Manhattan 段一致，但不替代 objective。
- **主指标**：`task_cost` optimality gap、deadline miss、illegal/crash=0。禁止胜率。
- **通过线**（激活后才生效）：单回合 Hungarian 对 exact 的 gap=0（或记录可复现反例）；3 回合窗口 production greedy 的 cost gap 与 deadline miss 相对 exact 被报告；0 非法动作。未激活前这些不是执行授权。
- **输入/输出/代码范围**（激活后）：输入为上述轨迹切片 + 生产 `task_cost`；输出为 schema 实例、exact/heuristic 表、gap 摘要。新建离线工具与结果；不改 `scheduler_turn.py` / `routing.py` / `strategy.json`。禁止扩 foundation 随机图。
- **数据边界**：seeds `13300-13315` 已预占，与 `13000-13159`、`13200-13223` 互斥。未激活卡不得跑这些 seed 的结果当决策。
- **预算 / 停止**（激活后）：smoke ≤ 8 个单回合实例 + 2 个 3 回合窗口；最多 4 小时、1 worker。schema/objective 漂移、用 Manhattan 冒充、把 SELL 当单位节点、扩随机图，任一即停。
- **交付**：本轮只冻结规格与 seed 预占。激活需另一次组合重评后把本卡升为唯一 `PLAN_READY`。
- **禁止结论**：foundation 4,025 个 Manhattan gap 不能评价生产 Hungarian；本卡未激活不得实现。

### CARD-ECON-01 Capital Forward Model

- **状态**：`DECIDED`（`LEDGER_FORWARD_REJECTED`；identity fork 与 macro 可执行被接受；不关闭 `ECON-01`）
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: ledger is not a live-farm forward; no closed-loop capital consumer was gated`
- **证据**：`exp/win/econ-01`；`src/agent/experiments/results/econ_forward/decision.json`；validation `summary_validation.json`。smoke `14000–14003` 日 `3/8` fork mismatch `0`。dev 16 seed × 4 日 64 行 fork `0`、macro unsafe `0`、ledger MAE `≈2.56`。validation 64 行 fork `0`、macro unsafe `0`、ledger 相对 MAE `≈2.58`（门 `<=0.15`）。holdout `14032–14047` 未读。未改 `strategy.json`，未上传。
- **决策**：接受引擎 pickle+session identity fork 与冻结 overlay 的可执行性。拒绝 `score_candidate` 季节 `cash_path` 作为活农场一日 forward。禁止据此上 DP/CP-SAT、改生产默认、或把 wheat_cap overlay 当已晋级消费者。
- **下一张 `PLAN_READY`**：无（本卡已决）。组合重评后的唯一下一卡是 `CARD-ECON-02`，在新分支 `exp/win/econ-02`。
- **Problem**：`ECON-01`。experiment ID `CAPITAL-FORWARD-EQUIV-001`。分支 `exp/win/econ-01`。不是 MARKET-04、不是 VALUE-03、不是 SCHED-02、不改生产默认、不上传。
- **事实，不是愿望**：当前生产资本决策就是 `staged_cap2` 手写日界（土地 6/11/12、三象限、wheat/melon/strawberry 上限、mixed herd）加上 `terminal_sweep`。它能活过 720 步，但没有被证明是最优承诺，也没有一个与引擎逐步对齐的联合 forward model。账本 `score_candidate` 评的是离线候选配额，不是“把活农场状态推到终局”的转移函数；`_fast_score_candidate` 只是 online proxy。
- **已排除的是实现，不是“资本建模”这个词**：`capital_payback`（day18 停买动物）和 `day_cash_dp`（现金不足则冻扩张）都是默认 OFF 的阈值守卫，不是求解器。`option_consumer` 把作物产能推高后，出现过己方余额升、对手升得更多的配对（Q52/Q53 诊断）。`ART-TOP1-JOINT` 的第四象限在线上不如三象限 incumbent。这些只说明“再买一层资本/再推一层产能”经常有共享市场外部性，不能推出“必须上 DP/CP-SAT”。
- **唯一假设**：在 production 座 0（in-process，可恢复 `_SESSIONS`）对 incumbent IsolatedFileAgent 座 1 的日界状态上，(A) pickle 引擎并恢复己方 session 后，用录制的对手动作续跑 24 回合，冻结状态向量与未分叉后缀逐字段一致；(B) 冻结 macro  overlay 经 `strategy.temporary_overrides` 执行 24 回合时 0 crash/illegal，且动物数下降不超过 2；(C) 由当前配额构造的 `score_candidate` 季节 `cash_path` 一日差分相对引擎一日 `Δcash` 的 validation 平均相对误差 `<=0.15`。A 是基础设施 oracle。C 失败只否决“账本当活农场 forward”，不关闭 `ECON-01` 家族，不准据此上求解器或改 `strategy.json` 默认。本卡主指标不是配对胜率，也不是 own-cash 晋级。
- **冻结状态向量**（座 0，hour 0 与 +24 回合）：`cash`（farm money，四舍五入到整数）、`paid_land`（`LAND_ORDER` 中已解锁象限数）、`hands`、`animals`（COOP+PASTURE 格数）、`crops`（每种 PLANT 格数）、`shed_units`（private shed 非负整数合计）。A 门要求这些字段全等。
- **饥饿/缺水失败率上限**（B 门）：crash/illegal/timeout = 0；`cash >= 0`；`animals_after >= animals_before - 2`。超过即该 macro 记 `UNSAFE`，不进入比较。不读作物枯死微观字段。
- **冻结 macro**（仅 overlay，默认生产不变）：`continue`；`wheat_cap_plus_5`（`staged_cap2.wheat_full_cap += 5`）；`expansion_hands_plus_2`；`max_paid_land_3`。禁止打开任何 OFF 层。禁止写本树 `strategy.json`。
- **对照**：座 1 = 冻结 incumbent `6ad08fe` IsolatedFileAgent。禁止 production self-play 当唯一对照。禁止把 `overlay_lookup` 写入本树。禁止 ishu。P3 本卡不跑。
- **输入 / 输出**：输入为上述对局的日界 pickle + session + 录制对手动作。输出为逐 seed/day 的向量、fork mismatch、macro 安全标志、ledger 相对误差。结果目录 `src/agent/experiments/results/econ_forward/`。
- **代码范围**：`tools/econ_forward.py`、`tools/econ_forward_common.py`、prereg、t0 契约测试。不改 `planner_day.py` / `policy.py` / 生产 `strategy.json`，不上传。
- **数据边界**：episode 级。smoke/dev `14000–14015`（smoke `14000–14003`）；validation `14016–14031`（本卡唯一晋级读）；sealed holdout `14032–14047`。与 `13000–13939` 及 SCHED 预占 `13300–13315` 互斥。同一 seed 的不同 day 不得跨 split。样本日 smoke `3/8`；dev/validation `3/8/14/22`，均 hour 0。
- **正确性 oracle**：引擎 pin `1.32.6` / `fb9215c5…`；fork 后 production continuation 的动作摘要与未分叉后缀一致（至少前 `min(24, recorded)` 步）；0 crash。缺 incumbent 包则停，不准用 in-tree import 冒充 incumbent。
- **主指标**：fork mismatch 计数；macro `UNSAFE` 率；ledger 相对 MAE。禁止 Wilson/publicScore/own-cash 晋级。
- **通过线**：
  - 进 validation 前：smoke `14000–14003` × 日 `3/8` identity fork mismatch `0`，0 crash/illegal。
  - validation A：全部样本日 identity fork mismatch `0`。
  - validation B：每个冻结非 `continue` macro 在 validation 上 `UNSAFE` 率 `=0`。任一会 `DECIDED_REJECT` 该 macro，不读 holdout。
  - validation C：ledger 相对 MAE `<=0.15`。失败记 `LEDGER_FORWARD_REJECTED`（实现否决），不读 holdout，不打开资本求解器。
  - 全部通过仍不授权上传或改生产默认。holdout 仅在 A+B+C 都过后用同一冻结阈值读。
- **预算**：48 小时，`min(cpu,8)` workers；RSS 75% 停扩。smoke 最多 4 小时。
- **停止条件**：fork mismatch、缺 incumbent 包、读 holdout、改生产默认、上传、打开 OFF 层、把本卡当求解器、续跑 MARKET-04。
- **交付**：`prereg(...)` 含合同与种子；`experiment(...)` 含 runner/微测/结果；`record(...)` 更新本卡并重评下一张唯一 `PLAN_READY`（不得自动开 SCHED-02 / MARKET-04 / VALUE-03）。
- **禁止结论**：fork 成功 ≠ 资本最优；ledger MAE 过门 ≠ 可上 DP/CP-SAT；macro 可执行 ≠ 可晋级 overlay；本卡过门 ≠ 上传。

### CARD-ECON-02 Engine-Selected Capital Overlay

- **状态**：`DECIDED_REJECT`（train 无 macro 对 production 与 incumbent 均值都非负；未读 validation/holdout，未上传）
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`BLOCKED: train selection found no overlay with both mean paired margins >= 0`
- **证据**：`exp/win/econ-02`；`src/agent/experiments/results/econ_overlay/decision.json`。offpath 2 seed 哈希相等。smoke 16 局 0 crash。train 96 局 0 crash。`wheat_cap_plus_5` vs production mean `-3.125`（7D/1L）、vs incumbent `+7830`。`expansion_hands_plus_2` vs production `-6768`（8L）。`max_paid_land_3` vs production `-3231`。未读 `14112–14143`。`capital_macro_overlay` 仍 false。
- **决策**：拒绝本卡消费者。禁止用 train 改阈值或换第四个 macro。禁止上传。本分支停止。
- **下一张 `PLAN_READY`**：`CARD-POLICY-P3-PORT`（新分支 `exp/win/p3-port`）。不是 MARKET-04 / VALUE-03 / SCHED-02。
- **Problem**：`ECON-01`、`EVAL-01`、`POLICY-01`。experiment ID `CAPITAL-MACRO-OVERLAY-001`。分支 `exp/win/econ-02`。不是 option_consumer 续跑，不是 MARKET-04，不写 `overlay_lookup`。
- **唯一假设**：默认 OFF 的 `capital_macro_overlay` 把 train 上按引擎配对 game-margin 选出的**一个**冻结 `staged_cap2` 参数增量接到线上后，validation 对 IsolatedFileAgent production **和** incumbent `6ad08fe` 均为 Wilson `STRICTLY_BETTER`（`ci_low>0.5` 且 mean paired margin `>=0`）；对冻结 P3 `2c6ea81` 不得为 `WORSE`（INCONCLUSIVE 可过）。失败即拒，不改生产默认，不上传。
- **冻结 macro**：`wheat_cap_plus_5`（`wheat_full_cap=55`）；`expansion_hands_plus_2`（`expansion_hands=14`）；`max_paid_land_3`（`max_paid_land=3`）。对照 = 当前 production（层 false）。线上无搜索、无 ledger。
- **Train 选择（一次）**：每 macro 对 production 与 incumbent 做 8 seed 双座位。`score=min(mean_vs_prod, mean_vs_inc)`。只保留两个 mean 都 `>=0` 且 score 最高的唯一 macro。没有则停，不读 validation。不用 own cash、publicScore、P3 来选。
- **数据边界**：smoke `14100–14103`；train `14104–14111`；validation `14112–14127`；sealed holdout `14128–14143`。与 `13000–14047` 互斥。
- **代码范围**：新层默认 false；`planner_day` 只 overlay 上述键；离线 `tools/econ_overlay.py` 只改 artifact `strategy.json`。通过前不改本树生产默认。
- **通过则上传**：打开选出的 macro、跑 SUBMIT_CHECKLIST、查询额度与 latest-2、上传 challenger。之后本分支停止并等待收敛。
- **禁止结论**：ECON-01 fork 可执行 ≠ 本卡 overlay 已晋级；对 production 的 Wilson ≠ 已过 incumbent。

### CARD-POLICY-P3-PORT Frozen Overlay Port

- **状态**：`DECIDED_ACCEPT`
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`0`（本地闭环已过；出包/上传在本卡执行）
- **证据**：`exp/win/p3-port`；`src/agent/experiments/results/p3_port/`。offpath 2 seed 哈希相等。smoke 16 局 0 crash。validation 96 局：vs production `16W/0L` mean `+3379` `STRICTLY_BETTER`；vs incumbent `16W/0L` mean `+8146` `STRICTLY_BETTER`；vs P3 `16D` margin `0` `INCONCLUSIVE`。holdout 96 局：vs production `16W/0L` `+3765`；vs incumbent `15W/1L` `+9294` 均为 `STRICTLY_BETTER`；vs P3 再 `16D`。未改表。
- **决策**：接受冻结 P3 overlay 端口。本树 `overlay_lookup=true`。已上传 challenger `55594744` 与 incumbent restore `55594768`。禁止据此开新蒸馏族或 MARKET-04。本分支停止，等待多小时收敛。
- **下一张 `PLAN_READY`**：无。收敛窗口内不开发、不轮询调参。
- **Problem**：`DISTILL-01`、`EVAL-01`、`POLICY-01`。experiment ID `P3-LOOKUP-PORT-001`。分支 `exp/win/p3-port`。不是新蒸馏族，不是 ECON-02 续跑，不打开 `option_consumer`。
- **唯一假设**：在当前 production（含 OFF 的 ECON-02/MARKET-03 层）上接入冻结 CHAMP-P3 15-bucket `overlay_lookup` 后，validation `14204–14219` 双座位对 IsolatedFileAgent production **和** incumbent `6ad08fe` 均为 Wilson `STRICTLY_BETTER`；对冻结 P3 `2c6ea81` 不得为 `WORSE`。失败即拒，不改表、不调阈值、不上传。
- **代码范围**：`overlay_lookup.py` + `overlay_distill_table.json` 字节端口；`policy.py` 在 sanitize 之后条件调用；层默认 false；离线 `tools/p3_port.py` 只改 artifact。通过前不改本树生产默认。
- **数据边界**：smoke `14200–14203`；validation `14204–14219`；sealed holdout `14220–14235`。与 `13000–14143` 互斥。无 train 选择。
- **通过则上传**：artifact 打开 overlay、跑 checklist、查询额度与 latest-2；若上一线上提交上传后不足 2 小时则只打包并给出 CLI，不代传。
- **禁止结论**：旧 split 8W/0L ≠ 本卡已过；线上 `55575319` publicScore ≠ 本卡门。

### CARD-OPP-01 Residual Supply Forecast

- **状态**：`DECIDED_ACCEPT`（冻结门禁字面通过；标签退化，无预报技能）
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: self-play labels were degenerate; not a consumer path`
- **证据**：`src/agent/experiments/results/opp_forecast/summary.json`。守恒：对手订单非零时 0 mismatch（1.32.6）。validation 上 WHEAT/MELON 非 OOD 日净卖出恒为 0，两套区间都是 `{0,0}`，interval score 0、coverage 1。未读 holdout。未改 `strategy.json`，`e6_consumer` 仍 false。
- **决策**：接受已冻通过线，但**禁止**把这当成 persistence 已被打败或可接 MARKET-02。根因是 production self-play 不产生 WHEAT/MELON 日净卖出，不是 3 日均值更准。holdout `13564–13579` 仍密封。`CARD-OPP-02` 已对 incumbent 测过并因守恒失败关闭。不得把本卡续跑成 OPP-02。
- **Problem**：`OPP-01`。服务后续市场消费者，本卡不改生产、不接 MARKET-02 Bellman、不打开 `e6_consumer`。
- **已完成，不再是唯一 `PLAN_READY`**：MARKET-02 只证明合成类型上 Bellman 可一致。要把那张表喂真实对手，需要非退化净卖出标签；本卡证明 production self-play 给不出。SCHED-02 规格已齐但不激活。
- **必须记住的上下文**：
  - 公开守恒恢复的是**当前净流量**，不是意图。同回合 BUY+SELL 对公开库存净额为 0，故不可辨识；coverage 不得要求 1.0。
  - `opponent_tracker.py` 头注释仍写 1.32.4；生产钉的是 1.32.6（`townCenterSellInterval` 12→24）。旧 4-seed×2 品标定不能当 1.32.6 真理。`TRACKED` 已含 MELON/STRAWBERRY，扩展后没有与当前引擎绑定的新报告。
  - E6 消费者失败（规则折区间）≠ tracker 恒等式失败。`e6_consumer` 现为 false。
  - MARKET-02 的 `{withhold, persist, dump}` 是合成已知类型，**禁止**当成本卡要拟合的 HMM。
  - 标签必须来自双方已执行订单的净额（或与之 0 mismatch 的守恒重建），不能读对手私有 shed。
- **唯一假设**：在 production self-play、按 episode 切分的公开历史上，WHEAT **下一完整日**对手净卖出的训练残差分位区间，其 validation interval score 优于“昨日净卖出 + 昨日残差分位”的 persistence；且 coverage 不塌。这不证明意图可识别，也不授权消费者。
- **已冻结的预测目标**：产品门 0 = 仅 `WHEAT`。窗口 = 1 个游戏日（24 回合）。在 day `D` hour 0，用截至 day `D-1` 结束的公开历史，预报 day `D` 的对手净卖出（SELL 单位 − BUY_PRODUCT 单位，座 1）。禁止 hour 级样本（同局泄漏）。禁止预报阶段/扩地/雇工/意图。
- **已冻结的对照与候选（不选 CART/GBDT/深网）**：
  - persistence：点 = 昨日净卖出；区间 = 点 + train-only 残差分位 `{q10, q90}`（相对昨日）。
  - candidate：点 = 最近 `L=3` 个完整日净卖出均值（不足 3 日则 OOD）；区间 = 点 + 该点预报的 train-only `{q10, q90}`。
  - 两套分位只许在 `evaluator_train` 上估一次，不得用 validation/holdout 改。
- **OOD / unknown**：day `0–2`（历史不足）、守恒未就绪的首转、价格地板导致 sell-blind 的日子。OOD 单独报告，不进主宏平均；线上语义是回退 unknown，不是硬编 persistence。
- **分层**：warmup/OOD `0–2`；early `3–7`；mid `8–16`；late `17–25`；liquidation `26–28`。主宏平均 = early/mid/late 三层等权。liquidation 只报告。
- **输入**：in-tree production 双座 self-play（两座都是当前 production）。特征仅公开：历史守恒净额、day、公开 `I`、unlocked shops。禁止 P3 overlay、禁止 VALUE-02 val/holdout（13096–13159）、禁止 MARKET unused/holdout（13208–13223）、禁止对手 private shed。
- **输出**：逐 episode/day 的真净额、两套区间、coverage/width/pinball@0.1/0.9/interval score、守恒 mismatch 表。不改 `strategy.json` / `opponent_tracker` 默认宽度（头注释 1.32.4→1.32.6 的文档修复除外）、不上传。
- **代码范围**：新建离线 `tools/` runner、`src/agent/experiments/prereg/residual_supply_forecast.json`、`results/opp_forecast/`。可复用 tracker 的 `town_consume_units` 与守恒式。实现时必须在 1.32.6 pin 上重跑守恒，不得抄旧 1.32.4 报告。
- **数据边界**：episode 级，已登记。smoke/dev `13500–13515`；train `13516–13547`；validation `13548–13563`；sealed holdout `13564–13579`（本卡不读）。与 VALUE/MARKET/SCHED/微测块互斥。同一 seed 的不同 day 不得跨 split。
- **正确性 oracle**：对已知双方已执行 market 订单，`opp_net = ΔI − our_net + town_consume` 在 TRACKED 品上 0 mismatch（净额；不要求重建被对冲掉的毛额）。引擎 pin `1.32.6` / `fb9215c5…`。标签 = 座 1 当日订单净额，须与守恒重建一致。
- **主指标**：Winkler/interval score（越低越好）、coverage、mean width、pinball@0.1 与 @0.9。禁止胜率、publicScore、own-cash、MARKET residual。
- **通过线**：
  - 进 validation 前：dev/smoke 上守恒 0 mismatch；early/mid/late 每层至少 30 个非 OOD 日。
  - validation 主宏：candidate interval score 相对 persistence 改善 `>=10%`（`score_c <= 0.9 * score_p`）；主宏 coverage `>=0.80` 或不少于 persistence coverage；candidate 主宏 width `<= 1.25 *` persistence width；任一主层 coverage 不得 `<0.50`。
  - 不满足则 `DECIDED_REJECT`，不读 holdout，不准靠 MELON 或换模型族翻盘。
  - 门 1（仅门 0 的 WHEAT validation 通过后）：对 `MELON` 用同一套定义再评一次。失败记 `MELON_INCONCLUSIVE`，不否定 WHEAT。STRAWBERRY+ 本卡不做。
- **预算**：smoke ≤ 4 个 dev seed 全长 720；通过守恒后再跑全 split。最多 24 小时，`min(cpu,8)` workers。RSS 75% 停扩。train 分位估一次。
- **停止条件**：守恒 mismatch、split 泄漏、读 holdout、改 `strategy.json`、启用 `e6_consumer`、把合成类型当学习目标、用私有 shed 当特征或标签。
- **交付**：本轮只冻结合同与 prereg。实现后一个 `experiment(...)` 含 runner/微测/结果；`record(...)` 更新本卡，并重评下一张唯一 `PLAN_READY`（不得自动开 MARKET 消费者或 SCHED-02）。
- **禁止结论**：预报优于 persistence ≠ 意图可识别；≠ 可接 MARKET-02；≠ 可上线 E6。旧 e6 coverage 0.8 是当时毛流量区间门，不是本卡已通过的证明。

### CARD-EVAL-01 Local-vs-Field Transfer

- **状态**：`DECIDED_ACCEPT`（转移假设成立：production 不得再当唯一晋级对照；不晋级 overlay、不上传）
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: evaluation card; P3 overlay is not this card's candidate`
- **证据**：`src/agent/experiments/results/eval_local_field/summary.json`。smoke `13600–13603` 16 局 0 crash/illegal。validation `13608–13623` 64 局、16 cluster。holdout `13624–13639` 未读。未改 `strategy.json`。
- **转移**：Spearman `≈-0.032`，bootstrap 95% CI `[-0.48, 0.48]`，触发 `spearman_fire`（点估计 `<0.35` 且 CI 上界 `<0.50`）。符号一致率 `15/15=1.0`（`|x|<500` 的 13614 已过滤）；Wilson 对 production `15W/1L`、对 incumbent `16W/0L`，均为 `STRICTLY_BETTER`，无定性分歧。P3 能打赢两个冻结对手，但相对 production 的配对 margin **不能**排序相对 incumbent 的 margin。
- **塌缩诊断**：validation 上 incumbent-as-seat1 WHEAT 非零日率 `≈0.508`（`>=0.10`），当时允许把 `CARD-OPP-02` 升为唯一 `PLAN_READY`。production-as-seat1 约 `0.65`。这不是预报技能。`CARD-OPP-02` 现已 `DECIDED_REJECT`（守恒）。
- **决策**：接受预注册门。禁止再用 production self-play 当唯一对照。禁止把本卡当成线上 1050 差距的解释。本卡不打开 `e6_consumer`。
- **Problem**：`EVAL-01`（横切，不实现新策略，不上传）。
- **事实**：`55575319` 对**我们自己的 production** 三块各 `8W/0L`（mean paired margin 约 `+6.4k/+6.2k/+7.4k`），长期 publicScore 约 `941.5`。同策略 incumbent `55475353` 留存约 `931.4`，更晚 restore `55575310` 约 `894.7`。P3 相对 restore 有可见但有限改善，并输给长期约 1050 的外部样本（`ishu`，人工观察，**无冻结包**）。动态 publicScore 不是机制证明，也不能当跨日消融。
- **“分布差”不是新发现，是评测设计错误**：本地 24W/0L 的对照是 self-play production，不是场上对手。脚本对手曾塌缩成同一 production 玩法（Q51）。用这种对照过 Wilson，再对“线上没有等比例增益”感到惊讶，是把容易打的 adapter 当成了 field。`ART-OPENING-OFF` 本地 Wilson 正、线上仍落在同一启发式 rating 带，是同一类现象。OPP-01 的零净卖出是同一塌缩在会计标签上的表现。
- **唯一假设**：对冻结 candidate P3（`2c6ea81` / IsolatedFileAgent），validation 上每个 seed cluster 相对 in-tree production 的配对 game-margin **不能**预测相对冻结 incumbent（`6ad08fe6…` / `55475353` IsolatedFileAgent）的配对 game-margin。若预注册的预测失败统计触发，则 production self-play 不得再当唯一晋级对照。这是评测合同，不是新 agent，也不晋级 `overlay_lookup`。
- **冻结对手矩阵**：
  - candidate：P3 `dist/p3-55575319`（`git archive` `2c6ea81`），禁止把 `overlay_lookup` 写进本树 `strategy.json`。
  - opponent A：in-tree production。
  - opponent B：incumbent `dist/incumbent-6ad08fe`（`git archive` `6ad08fe6bc4435176c6ee1ee98a812045b88b636`）。
  - 禁止：`ishu` 或任何无冻结 IsolatedFileAgent 的外部队；P3 vs P3；production vs production 作为转移对；`scripted_opponent_matrix` 当转移对照；publicScore 当门。
- **Cluster**：seed `s`、双座位；`paired_margin = mean(candidate_cash - opponent_cash)` 两局。标签是 game-margin，不是 own cash。
- **输入**：上述冻结包 + 引擎 pin `1.32.6` / `fb9215c5…`。
- **输出**：逐 cluster 的配对 margin、W/D/L、Wilson、Spearman、符号一致率、CVaR；以及 WHEAT 日净卖出非零率（seat 1 = production / incumbent / P3）。不改 `strategy.json`，不上传。
- **代码范围**：新建离线 `tools/` runner、`src/agent/experiments/prereg/eval_local_field_transfer.json`、`results/eval_local_field/`。可复用 `winrate_gate` 的双座位语义。本轮交付是规格；实现须另一次 `experiment(...)`。
- **数据边界**：episode 级。smoke `13600–13607`；validation `13608–13623`（本卡唯一晋级读）；sealed holdout `13624–13639`。与 VALUE/MARKET/SCHED/OPP-01/OPP-02 块互斥。无 evaluator_train，阈值已写在 prereg。
- **正确性 oracle**：0 crash / 0 illegal；缺 incumbent 或 P3 包则停，不准用 in-tree import 冒充 incumbent。
- **主指标 / 预测失败统计**（validation）：
  1. Spearman：`x=margin vs production`，`y=margin vs incumbent`；1000 次 bootstrap，种子 13608。
  2. 符号一致率：丢掉 `|x|<500` 或 `|y|<500` 的 seed。
  3. Wilson 定性分歧：对 production `STRICTLY_BETTER` 且对 incumbent `WORSE`（或相反）。
- **通过线**：
  - 进 validation 前：smoke seeds `13600–13603` × 两对手 × 双座位，0 crash/illegal。
  - 假设**成立**（production 不得再当唯一对照）：Spearman 点估计 `<0.35` 且 bootstrap CI 上界 `<0.50`，**或** 符号一致率 `<0.70`（过滤后至少 8 个 seed），**或** Wilson 定性分歧。
  - 假设**不成立**：Spearman `>=0.35` 且 CI 下界 `>=0.20` 且无 Wilson 定性分歧。仍不授权 publicScore 或 overlay 晋级。
  - 其余：`INCONCLUSIVE`；不读 holdout。
  - 基础设施失败：`DECIDED_REJECT`，不读 holdout。
- **塌缩诊断（给 OPP-02 的门，不是本卡策略晋级）**：WHEAT 日净卖出 `|net|>0` 占 day `3–25` 的比例。incumbent 为 seat 1 时该率 `>=0.10` 才允许之后把 `CARD-OPP-02` 升为唯一 `PLAN_READY`。否则 OPP-02 保持 BLOCKED，禁止退回 production self-play。
- **预算**：smoke ≤ 4 小时；全 validation 最多 24 小时，`min(cpu,8)` workers；RSS 75% 停扩。
- **停止条件**：缺包、crash、读 holdout、改 `strategy.json`、用 publicScore 当门、把 ishu 当对手、在塌缩诊断前激活 OPP-02、写市场消费者卡当 PLAN_READY。
- **交付**：本轮冻结合同、prereg、seed registry 与 t0。实现后一个 `experiment(...)`；`record(...)` 更新本卡并重评下一张唯一 `PLAN_READY`（仅当 incumbent 非零率过门时才可把 OPP-02 升格；不得自动开 SCHED-02 / MARKET-03）。OPP-02 已决，当前无下一张 `PLAN_READY`。
- **禁止结论**：转移失败 ≠ 已解释线上 1050 差距；非零净卖出率 ≠ 预报技能；本卡过门 ≠ 可上线 E6 或 Bellman 消费者。

### CARD-OPP-02 Residual Supply vs Incumbent

- **状态**：`DECIDED_REJECT`（守恒门失败；未评预报技能；不读 train/validation/holdout 晋级）
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: TRACKED conservation vetoed before WHEAT interval scoring`
- **证据**：`src/agent/experiments/results/opp_forecast_v2/summary.json`。seat 0 = in-tree production IsolatedFileAgent，seat 1 = incumbent `6ad08fe` IsolatedFileAgent，`env.run`。smoke `13700–13703` 守恒 0 mismatch，终局现金约 5–12 万。generator_development 在 seed `13707` day 26 `FERTILIZER` 上 `label_net=12` vs `conserved_net=13`（1 回合，TRACKED 守恒）。按预注册 `conservation_mismatch==0` 停止。未拟合分位，未读 `13716–13763`，holdout `13764–13779` 未读，`13564–13579` / `13624–13639` 未读。未改 `strategy.json`，`e6_consumer` 仍 false。
- **决策**：拒绝本卡的 TRACKED 全品守恒合同。禁止声称 3 日均值打败 persistence。禁止退回 OPP-01 self-play 标签当信念。1 单位肥料偏差不是意图识别。FERTILIZER mismatch 改为后续 `CARD-MARKET-03` 的诊断项，不得在本卡上放宽阈值重跑。
- **下一张 `PLAN_READY`**：无。`CARD-MARKET-03` 已在 `exp/win/market-03` 执行并 `DECIDED_REJECT`。
- **Problem**：`OPP-01`。新卡，不是 OPP-01 续跑或 addendum。
- **激活已满足**：`CARD-EVAL-01` 已决；EVAL validation 上 incumbent-as-seat1 WHEAT 非零日率 `≈0.508 >= 0.10`。禁止退回 production self-play。
- **必须记住**：OPP-01 在 production self-play 上标签恒为 0。holdout `13564–13579` 仍密封，禁止拿来调阈值或当新训练。MARKET-02 合成类型不是要拟合的 HMM。净流量是会计不是意图。
- **唯一假设**（已测，未到达评分）：在 **production 座 0 vs incumbent IsolatedFileAgent 座 1**、按 episode 切分的公开历史上，WHEAT 下一完整日对手净卖出的 3 日均值残差区间，其 validation interval score 优于 persistence；且非 OOD 标签非退化（主宏 `|net|>0` 日比例 `>=0.10`）。守恒未过门，假设未评。
- **输入**：与 EVAL 相同的 incumbent 包；in-tree production 为座 0。禁止 production self-play。禁止 VALUE/MARKET/EVAL/OPP-01 holdout。
- **输出 / 指标 / 通过线**：与 OPP-01 同一套 interval score / coverage / width；另加标签非退化门。失败则 `DECIDED_REJECT_DEGENERATE` 或 `DECIDED_REJECT`，不读 `13764–13779`。
- **数据边界**：smoke `13700–13715`；train `13716–13747`；validation `13748–13763`；sealed holdout `13764–13779`。
- **代码范围**：`tools/opp_forecast_v2.py`、`residual_supply_forecast_v2.json`、`results/opp_forecast_v2/`。不改 `strategy.json`，`e6_consumer` 仍 false。
- **禁止结论**：守恒失败 ≠ 意图可识别；≠ 可把 MARKET-02 表接进生产；≠ 授权放宽 TRACKED 守恒只看 WHEAT。

### CARD-MARKET-03 Interval-Belief Consumer

- **状态**：`DECIDED_REJECT`（预报区间门失败；未开消费者、未闭环、未上传）
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`BLOCKED: forecast interval_score missed frozen 0.9× persistence; remaining stages unread`
- **Problem**：`MARKET-01`、`OPP-01`、`EVAL-01`。新 experiment ID `INTERVAL-BELIEF-CONSUMER-001`，不是 MARKET-02 续跑、不是 OPP-02 addendum、不重开 `e6_consumer`。
- **唯一假设**：默认 OFF 的窄消费者把 **production vs incumbent / production vs P3** 的次日 WHEAT（门 1 再 MELON）净卖出区间喂进 MARKET-02 已验证的**独立** robust / CVaR continuation 后，在 validation 上对 in-tree production、冻结 incumbent `6ad08fe`、冻结 P3 `2c6ea81` **三个**对手的配对 game-margin 均为 `STRICTLY_BETTER`。预报须先在非退化标签上打败 persistence。
- **三个对照**：candidate = 本树 production + `interval_cvar_consumer`（默认 false，通过后才 true）。对手矩阵必含 IsolatedFileAgent：`main.py` production、`dist/incumbent-6ad08fe`、`dist/p3-55575319`。禁止 self-play 当唯一对照，禁止 ishu，禁止把 `overlay_lookup` 写进本树。
- **守恒**：只让消费者实际使用的 `WHEAT`/`MELON` 在座 1 订单非零且非 sell-blind 时 0 mismatch 可以否决。OPP-02 seed `13707` day 26 `FERTILIZER` `12` vs `13` 必须写进诊断，但**不得**否决本卡。用 `env.run`，不用错误的 `env.step` dict 循环。
- **预报**：标签 = 座 1 已执行 `SELL − BUY_PRODUCT` 次日合计。persistence vs L=3 均值 + train-only `{q10,q90}`。主拟合对手 = incumbent；P3 只报告。禁止 production self-play、CART/HMM、读 `13564–13579` / `13764–13779`。退化门：validation 主宏 WHEAT `|net|>0` 日率 `>=0.10`。区间门与 OPP-01 相同（`score_c <= 0.9 score_p`，coverage `>=0.80` 或不少于 persistence，width `<=1.25×`，无主层 coverage `<0.50`）。
- **消费者**：新层 `interval_cvar_consumer`，默认 false，必须证明 OFF 无操作。信念是区间离散原子，**不是** MARKET-02 合成类型表。动作只碰 WHEAT（MELON 仅在预报与 WHEAT 闭环都过后）`SELL {0,1,2,4,all_legal}`，走现有 Top-10。robust 与 CVaR(`α=0.4`) 不得共用 expected continuation。
- **闭环**：smoke `13900–13903` × 3 对手 × 双座位 = 24 局，0 crash/illegal。validation `13908–13923` 是晋级读：对三个对手均为 Wilson `STRICTLY_BETTER`（CI low `>0.5` 且 mean paired margin `>=0`）。任一 `WORSE` 即拒。holdout `13924–13939` 仅在 validation 通过后用**同一冻结阈值**读。指标是 game-margin，不是 own cash 或 publicScore。
- **数据边界**：预报 `13800–13879`（holdout `13864–13879` 密封至预报与闭环 val 都过）。闭环如上。与 `13000–13779` 互斥。
- **通过则上传**：打开 `interval_cvar_consumer`、跑 `SUBMIT_CHECKLIST`（pytest、boundary_scan、smoke720、package、perf、额度查询、latest-two 安全锚），然后**自主上传**。上传后本分支停止，进入收敛等待。
- **失败即停**：任何阶段失败 `DECIDED_REJECT` / `DECIDED_REJECT_DEGENERATE`；不读后续 holdout；**不**生成 MARKET-04 或另一张基础卡；生产默认保持 OFF。
- **代码范围**：新 prereg `interval_belief_consumer.json`、离线 runner、默认 OFF 的 `interval_cvar_consumer` 层。通过前不改生产默认，不上传。
- **预算**：48 小时，`min(cpu,8)`，RSS 75% 停扩。
- **禁止结论**：预报过门 ≠ 意图可识别；MARKET-02 网格 ≠ 本卡消费者；对 production 的 Wilson ≠ 已过 incumbent/P3；上传后的 publicScore 不是本卡门。
- **证据**：`exp/win/market-03`；`src/agent/experiments/results/interval_belief/summary.json`。smoke `13800–13803` 与全预报 splits 上 WHEAT/MELON 守恒 mismatch `0`。FERTILIZER 诊断仍为 OPP-02 `13707` day 26 `12` vs `13`，未否决。incumbent validation WHEAT `|net|>0` 日率 `≈0.511`（过退化门）。候选 interval score `20.78` 对 persistence `22.91`，未满足 `<=0.9×`（阈值约 `20.62`）。coverage `0.86`、width 未超 `1.25×`。MELON 未评。未读 `13864–13879` / `13908–13939`。`interval_cvar_consumer` 仍 false。
- **决策**：拒绝本卡消费者。禁止用验证集改分位、禁止开闭环、禁止上传、禁止 MARKET-04。本分支停止。
- **下一张 `PLAN_READY`**：无（本卡已决）。组合重评后的唯一下一卡是 `CARD-ECON-01`，在新分支 `exp/win/econ-01`，不是 MARKET-04。

## 5. 滚动目标与计划模式

计划模式收到卡片 ID 后先做 completeness audit，再将步骤逐项映射到该卡的 oracle、指标、预算、停止条件和交付物。若卡片不是 `PLAN_READY`，只补规格或报告阻塞，不实现。

目标模式每轮结束必须：

1. 将本轮卡片标为 `DECIDED`、`BLOCKED` 或保持 `RUNNING`，附 evidence commit/path。
2. 重新比较路线看板，不默认继承当前 lane。
3. 检查连续非生产卡计数；达到两张时执行 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT` 或请求组合/合成审批，不得自动续开第三张非生产卡。
4. 留下恰好一个合规的 `PLAN_READY` 下一卡，或者明确记录“当前无可执行卡片”及缺失条件。
5. 若上传 challenger，立即切换为收敛等待，不在等待窗口继续开发或轮询。



## 6. 维护规则

- 当前路线状态和卡片只写本文；完成细节归档到 `EXPERIMENT_HISTORY.md`。
- `PERSPECTIVES_ANALYSIS.md` 只能生成 DRAFT 假设，不能直接创建 PLAN_READY 或授权实现。
- `SUBMISSIONS.md` 只记录实际上传与 artifact 复盘；没有可靠旧证据时标 `LEGACY_NO_REVIEW`，禁止补写故事。
- 远端实验结果必须带 branch、commit 和 evidence path。只有选择性审计合入后，才可称为 `main` 资产。
- 在线动作前重新查询 submission、latest-2 和额度；本文不缓存操作授权。

