# Kaggriculture Problem Map

本文把比赛拆成可独立验收、可组合的研究子问题。它不记录当前分数、提交、实验进度或具体策略参数；这些动态事实只属于 `RESEARCH.md` 和 `SUBMISSIONS.md`。

## 1. 职责与使用方式

`MODELING.md` 解释机制、数学表达、假设和证据边界；本文把其中可执行的部分编译为问题合同。`BLUEPRINT.md` 定义代码接口，`TESTING.md` 定义通用验证层，`RESEARCH.md` 用研究卡片选择当前实例。任何问题合同都不能单独授权生产变更或上传。

每个合同必须明确：输入、输出、信息边界、规模与预算、正确性 oracle、任务指标、组合门槛和依赖。指标按任务选择；分类、排序、概率预测、调度和闭环策略不得共用一套泛化阈值。

## 2. 依赖图

```text
MECH-01 ─┬─ ROUTE-01 ─ ASSIGN-01 ─ SCHED-01 ─┐
         ├─ ECON-01 ──────────────────────────┤
         └─ MARKET-01 ─ OPP-01 ───────────────┤
                                               ├─ VALUE-01 ─ DISTILL-01 ─ POLICY-01
EVAL-01 ───────────────────────────────────────┘
```

边表示输入或验收依赖，不表示必须按一个统一运筹模型求解。一个模块 `AC` 只证明它解决了自己的合同；任何生产消费者仍须通过 `EVAL-01` 的闭环配对门禁。

## 3. 问题合同

### MECH-01 引擎语义与状态转移

- **问题**：将合法动作、结算顺序、市场、日界、作物、动物、库存和终局 reward 固定为可执行语义。
- **方法**：源码审计、确定性状态机、官方引擎差分微测。
- **输入/输出**：引擎版本与微型场景 -> 期望状态转移和 capability profile。
- **判定**：固定引擎下逐字段一致，0 mismatch；版本或源码 hash 改变即失效。
- **预算**：T0-T2 微测；不以完整 720 对局替代语义证明。
- **接口**：`COMPETITION_OVERVIEW.md`、`src/agent/capability.py`、`tests/t1_capability/`。

### ROUTE-01 障碍最短路

- **问题**：求单位到单个目标或 waypoint 链的合法最短路径。
- **方法**：BFS/A*；地图较小时以 BFS 为 exact oracle。
- **输入/输出**：网格、障碍、起终点、waypoints -> 距离或 unreachable、路径首步。
- **判定**：reachable/unreachable 100% 正确；A* cost 与 BFS 一致；线上查询满足预算。
- **指标**：exact accuracy、path-cost gap、p99、cache hit；不使用胜率判定算法正确性。
- **接口**：`src/agent/routing.py`；调度只消费经过可达性验证的 cost。

### ASSIGN-01 单回合单位任务指派

- **问题**：在真实 `task_cost` 下将单位分配给互斥或可重复目标。
- **方法**：二分匹配、Hungarian、最小费用流、bitmask exact oracle。
- **输入/输出**：单位、任务、rank、路径 cost、资源前置条件 -> mapping 与未覆盖任务。
- **判定**：小实例对 exact oracle 的 optimality gap；非法/不可达目标不得被分配。
- **指标**：weighted-cost gap、deadline miss、unassigned critical tasks、p99。
- **边界**：纯 Manhattan 最优不等于生产 `task_cost` 最优；单回合指派不证明跨回合调度正确。

### SCHED-01 跨回合资源与期限调度

- **问题**：安排 WATER/FEED/CARE/HARVEST/PICKUP/DROP/SELL 等有依赖、有资源、有 deadline 的任务序列。
- **方法**：时间扩展网络、RCPSP、小窗口 DP/beam、滚动时域。
- **输入/输出**：任务图、路径 cost、库存、单位状态、deadline -> 可执行 mission 序列。
- **判定**：微型任务图与 exact oracle 一致；每一步经真实引擎执行；无资源穿越、无不可达目标。
- **指标**：任务价值、deadline miss、work/move share、optimality gap、p99；闭环再看 paired margin。
- **预算**：线上必须有确定性截止与 production fallback。

### ECON-01 资本与生产承诺

- **问题**：联合选择土地、雇工、动物、作物 cohort、现金 reserve 和最晚承诺日。
- **方法**：资源约束 DP、近似动态规划、CP-SAT/beam、情景分析。
- **输入/输出**：日界状态、价格/吸收情景、执行容量 -> 少量可执行 macro option 或 posture。
- **判定**：先证明 forward model 的现金、产能和执行约束与真实引擎等价，再比较反事实终局 margin。
- **指标**：oracle gap、regret、破产/饥饿率、CVaR、闭环 paired margin。
- **边界**：可形式化不等于可求解；无法证明状态转移等价的“大模型”只算 surrogate。

### MARKET-01 共享市场库存与出售

- **问题**：在双方共享库存、逐单位报价、town 消费和有限订单槽下选择 sell/withhold/front-run。
- **方法**：有限期 DP、鲁棒/分布式 DP、动态博弈、库存控制。
- **输入/输出**：己方库存、市场库存、未来供给区间、剩余期限和订单槽 -> 产品 sell cap/rank。
- **判定**：BUY/SELL/town/lockstep 微场景与引擎一致；expected、robust、CVaR 必须各自递推，不能共享错误 continuation。
- **指标**：policy regret、worst-case/CVaR value、calibration、闭环 paired margin。
- **边界**：单品简化 DP 只能生成假设，不能直接授权多产品生产策略。公开高分层的生产包络切片（土地日、畜、作物格、肥料/小麦卖量）是 Observe 结果，不是对共享市场价格路径价值的证伪；未达 dump 规模库存之前，不得用这些切片关闭本问题。

### OPP-01 对手隐藏供给与阶段估计

- **问题**：仅由线上可观测状态预测对手未来一日供给、扩地、雇工或阶段类型。
- **方法**：区间滤波、EM/HMM、校准分类、CART/GBDT；不预测不可验证的“意图”。
- **输入/输出**：公开历史窗口 -> 数值区间、事件概率或 archetype posterior。
- **判定**：按 episode/opponent/time 切分，禁止同轨迹泄漏；OOD 时回退 unknown。
- **指标**：区间 coverage/width、PR-AUC/F1（稀有事件）、log-loss/Brier、ECE；消费层另做闭环消融。

### VALUE-01 短视野与终局价值

- **问题**：估计候选 option/sequence 对终局 game margin 的排序，而非只预测己方现金。
- **方法**：真实引擎 rollout（教师）、ranking model、GBDT/小型 MLP（仅学生）；禁止把已证伪的 heuristic terminal 当作教师打分。
- **输入/输出**：可观测日界状态和候选 -> value、rank、regret、confidence。
- **判定**：状态生成器必须覆盖真实生产分布；按 generator/phase 分层；production continuation 永远作为候选。
- **预算**：教师搜索为 `unbounded-offline`；线上不得运行该教师。学生必须满足 `online-budget`。
- **指标**：Spearman/Kendall、NDCG、top-k regret、rank calibration；教师闭环 paired margin 优先于相关。随 compute/horizon 的 scaling 只用于描述离线教师，不得用来裁剪教师。
- **边界**：pooled 高相关若来自不改变终局的退化 macro，不算可用 teacher。打赢冻结 replay 轨迹不等于打赢该队线上策略。

### DISTILL-01 Oracle 压缩

- **问题**：把已经证明具有独立 oracle gap 的慢策略压缩为线上 lookup、规则树或小模型。
- **输入/输出**：反事实 state-option-value 数据 -> 可审计 student 与 fallback。
- **方法**：CART/GBDT、排序蒸馏、紧凑表；数据充足后才考虑更深网络。
- **判定**：教师先于学生通过；train/validation/holdout 按 episode 隔离；工具与打包行为等价。
- **预算**：学生必须满足 `online-budget`；不得把线上时限回加到教师搜索。
- **指标**：ranking fidelity、value regret、OOD coverage、p99、闭环 paired margin。
- **边界**：behavior cloning fidelity 不能代替反事实价值；学生不能粉饰无 oracle gap 的教师。教师必须强于公开高分层的可执行对照，而不能以高分层为教师。

### EVAL-01 实验与外部有效性

- **问题**：判断模块或组合是否提高目标对手分布上的稳定配对胜率。
- **方法**：预注册消融、双座位 seed cluster、Wilson/bootstrap、CVaR、对手分层。
- **输入/输出**：冻结 candidate/control、**冻结 opponent shelf**（`replay_catalog/opponent_shelf.json` 的 IsolatedFileAgent 行）、splits -> promote/reject/continue/inconclusive。公开买麦标签与 replay 分组不是 shelf 行。
- **判定**：唯一变化、独立 split、0 crash/illegal、风险和性能门；public score 仅是长窗口外部证据。
- **预算默认（人等得完）**：每个 split **8** 个未见 seed、双座位、对冻结对照 **直接 H2H**。Wilson n = 8；8 连胜即可 `STRICTLY_BETTER`（`ci_low≈0.675>0.5`）。train 失败立即停，不读 val/holdout。默认墙钟目标 **≤ 20 分钟**（按已测秒/局 × 局数写进卡，禁止只报 train 局数）。**禁止**把 64 seed × 双座位 × 多对手 × 三门（约 1920 局 / 数小时）当成默认。更大 n、场上第二考官或过夜矩阵必须在该卡写明 `budget_class=overnight`、局数和墙钟；未写则按 8/8/8 H2H。隔离拷贝公开 agent 不走本条，见 `AGENTS.md` 第 11 条。
- **指标**：每局现金先判 W/D/L（`>`/`=`/`<` → 1/0.5/0），再按 seed（或 cluster key）取均值；Wilson 的 n 是 seed 数，不得把双座位当两次独立 Bernoulli。`margin_sum` / mean margin / CVaR 另报，不进入 `paired_score` 与 `STRICTLY_BETTER`。历史 verdict 仍按当时口径阅读。
- **边界**：对旧弱锚点饱和、self-play 或单一 scripted bot 的胜率不能证明 field 泛化。冻结高分层 replay-agent 是压力输入，不是该队线上策略；打赢轨迹不能单独称为击败 leaderboard leader。King 家族变体（开局买麦微调、同指纹克隆）不得用族内镜像 H2H 授权上传；上传前必须过族外 IsolatedFileAgent 面板。面板上的配对 W/D/L 是「该 seed 上候选相对对照是否更好」，不是候选对对手的逐局平局。
- **磁带 OOD**：对手池 OOD 用本问题的考官（Tschinkel 与商店磁带），不能用 vs-PASS 或 King 族内镜像代替。

### POLICY-01 模块组合与线上控制

- **问题**：在一秒推理预算内组合生产、市场、对手、调度和 fallback。
- **方法**：分层控制、事件触发、contextual policy selection、有限 PSRO。
- **输入/输出**：在线 observation 和已晋级模块输出 -> schema-valid action。
- **判定**：每个 consumer 独立消融；组合必须证明非冲突；degrade 后仍合法。
- **指标**：闭环 paired gate、风险、p99/overage、fallback rate、package equivalence。
- **磁带 OOD（离线分层，不是线上 unknown）**：三类分开记录——（1）提交动作被引擎静默 no-op 的执行错位；（2）实际 `unlocked_shops`（前两家是闭集 64 对；未点名的 49 对共用 plan 0，仍在支持集内）；（3）考官标签。族谱指纹只做身份。生产不得把 plan 0 改成 PASS。实现：`tools/tape_ood.py`。

## 4. 研究卡片引用规则

`RESEARCH.md` 中的动态卡片必须引用一个或多个 Problem ID。卡片状态固定为 `DRAFT -> PLAN_READY -> RUNNING -> DECIDED -> ARCHIVED`，也可转入 `BLOCKED`。只有字段完整的 `PLAN_READY` 卡片可直接交给计划模式；缺少 oracle、数据边界、主指标、预算或停止条件时，agent 只能补规格，不能开始实现。
