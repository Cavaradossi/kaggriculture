# Kaggriculture Problem Map

本文把比赛拆成可独立验收、可组合的研究子问题。它不记录当前分数、提交、实验进度或具体策略参数；这些动态事实只属于 `RESEARCH.md` 和 `SUBMISSIONS.md`。

## 1. 职责与使用方式

`MODELING.md` 解释机制、数学表达、假设和证据边界；本文把其中可执行的部分编译为问题合同。`BLUEPRINT.md` 定义代码接口，`TESTING.md` 定义通用验证层，`RESEARCH.md` 用研究卡片选择当前实例。任何问题合同都不能单独授权生产变更或上传。

每个合同必须明确：输入、输出、信息边界、规模与预算、正确性 oracle、任务指标、组合门槛和依赖。指标按任务选择；分类、排序、概率预测、调度和闭环策略不得共用一套泛化阈值。

## 2. 依赖图

```text
MECH-01 ─┬─ ROUTE-01 ─ ASSIGN-01 ─ SCHED-01 ─┐
         ├─ LEDGER-FEAS ─ ECON-01 ────────────┼─ offline planning ─┐
         ├─ MARKET-01 ─ OPP-01 ───────────────┤                    │
         └─ LEARN-01 ─────────────────────────┼─ learned policy ───┤
TAPE-01 ──────────────────────────────────────┼─ hybrid policy ────┼─ POLICY-01
VALUE-01 / DISTILL-01 ─ optional consumers ───┘                    │
EVAL-01 ─ task checks, closed-loop comparison, promotion ──────────┘
```

边表示输入或验收依赖，不表示必须按一个统一运筹模型求解。规划、直接学习和混合策略可以独立比较；`DISTILL-01` 是可选压缩路径，不是 `LEARN-01` 的前置条件。一个模块 `AC` 只证明它解决了自己的合同；任何生产消费者仍须通过 `EVAL-01` 的闭环配对门禁。各接口是否已实现由 `BLUEPRINT.md` 和当前分支代码核对，不从合同存在推断工具可用。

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
- **常驻前置量尺**：任何改劳力分配的建造卡，注册时必须附 `tools/tape_walking_census.py` 对目标层所要回收的那类回合的计数（干活/有用走路/白走/空等），用来给通道定价；它**不得替代效应量门禁**，停止条件仍须是情境内的配对效应量。

### TAPE-01 离线磁带录制、衔接与回放

- **问题**：把一整局 `step 0..718` 的 schema-valid 动作序列录成可回放磁带，并只在公开分叉事件上离线搜索可衔接的后半盘；线上只查表加薄修补。
- **方法**：官方引擎回合录制；无状态回放；在命名分叉点做 `unbounded-offline` 引擎 rollout beam。禁止线上搜索、整局 MCTS、在线拟合。
- **输入/输出**：冻结 agent 路径、seed、seat、对手、engine pin -> 719 条 **submitted** 动作 + 实际 `town.unlocked_shops` + `tape_ood` 分层 + 回放等价证明。搜索阶段另输入一个命名分叉事件与预注册离散 option 集 -> 候选磁带；**production continuation 永远是候选**。
- **判定（录回放）**：同 seed / seat / 对手下，回放与原局逐步 submitted action JSON 相等、终局现金相等、`DONE/DONE`、0 crash。`plan 0` 不得标 unknown。seed 0 vs PASS 只做身份。
- **判定（搜索）**：候选必须在引擎上可执行（资金、库存、单位位置、雇工、未完成任务接得上）。搜索目标由卡片声明，可用己方终局现金作诊断，也可针对冻结对手优化现金差或 W/D/L；不得把单方现金默认等同胜负价值。是否采用仍由 `EVAL-01` 决定；本问题不发明 Wilson 阈值。
- **预算**：教师为 `unbounded-offline`，意为不受线上单步限制；仍须预注册总墙钟、CPU/GPU、内存、局数与停止条件。播放器进入 `POLICY-01` 后必须满足 `online-budget`。墙钟写成「局数 × 已测秒/局 × 分割数」并为验证和发布留量。
- **指标**：逐步 action 等价、终局现金差 `=0`、execution no-op 计数（诊断）、`g0_pass_digest`（仅 seed 0 vs PASS）。空闲劳动、损耗、shed 峰值只诊断。不得用 vs-PASS 胜率或公开 BT 关闭本问题。
- **边界**：开源或生产 `actions.json` 本身不构成合格训练集；不能把磁带行号当作充分状态或反事实价值。经独立预注册、来源审计和引擎执行验证后，可由已授权 teacher 收集 `LEARN-01` 的行为标签，但行为复制仍须独立闭环验收。不得把补满商店组合当任务成功，不得将继承磁带的土地/时点选择当生成前提。考官不得只用单一载荷家族镜像或 builtin PASS。同 seed 不保证同商店；分析必须记录实际 `unlocked_shops`。
- **接口**：分层已落地 `tools/tape_ood.py`。录回放入口已落地 `tools/tape_factory.py`（经 `IsolatedFileAgent` 加载生产 0909，禁止 import 根 `main.py`）。两文件互打用 `IsolatedFileAgent`。搜索 beam 不在本接口授权。
- **依赖**：`MECH-01`。衔接语言借用 `SCHED-01`，不把 Hungarian 日级调度当成播放器。`VALUE-01` 的 production-continuation 规则适用于搜索阶段。采用卡才消费 `EVAL-01`。

### LEDGER-FEAS 解析账本剪枝与上界

- **问题**：在调用完整引擎反事实前，用 pin 后机制快速拒绝明显不可行的产销 option，并记录约束与价格灵敏度。
- **方法**：复用 `src/agent/ledger/` 的 shed 不等式、route bound、实际商店吸收上界、BUY/SELL 逐件价格路径和 binding constraint；所有候选的最终排序仍由 pinned engine continuation rollout 给出。
- **输入/输出**：可观测状态、父策略后续计划与有限 macro option -> `feasible | pruned | unknown`、逐件价格前缀、binding constraint 和可审计 reason code。`unknown` 不得被剪枝。
- **正确性**：先用引擎微场景验证价格、现金、shed、吸收和路线约束；再在预注册候选集上比较剪枝前后的引擎最优 option。若剪掉任一引擎最优 option，当前剪枝器失败并停止扩大搜索。
- **指标**：引擎最优 option 保留率、候选减少率、墙钟节省、false-prune 计数、Spearman/Kendall（仅诊断）。
- **边界**：`score_candidate` 不是 live reward，不得作 plan 择优、promotion 或胜率代理；账本可以像 Pipe7 终局规划那样声明并验证“精确 own unit/decay/shed/SELL-stock 子模型”，但必须同时显式声明 **No claim to simulate shared prices**，除非共享市场价格路径已由引擎微场景等价证明覆盖。账本不表达空地轨迹造成的 RNG/商店耦合，也没有完整计入 wheat feed 机会成本、动物存量/产出价值、劳动力与路径吞吐、shed overflow/starvation、融资链和 market timing 的联合反事实，不得跨世界外推。任何 replay/P&L 工具若缺这些耦合项，同样只能作诊断，不能反过来为账本择优授权；完整要求见 `MODELING.md` 附录 D 的 ledger/P&L 边界。根 production 不得 import 账本。
- **依赖**：`MECH-01`；为 `TAPE-01`、`ECON-01`、`MARKET-01` 的离线 teacher 提供可选前置过滤，不替代 `VALUE-01` 或 `EVAL-01`。

### ECON-01 资本与生产承诺

- **问题**：联合选择土地、雇工、动物、作物 cohort、现金 reserve 和最晚承诺日。
- **方法**：资源约束 DP、近似动态规划、CP-SAT/beam、情景分析、离线策略/价值学习；宏层 RL 可直接与 pinned engine 交互，不以另建完整运筹求解器为前置。
- **输入/输出**：合法决策时点状态与历史、价格/吸收情景、执行容量 -> 可执行的投资/生产任务或 posture；任务包含意图、资源预留、依赖、完成谓词、截止时间和回退。
- **判定**：先验证动作接口与真实引擎中的融资、定植、维护和兑现链。另用 forward model/加速器时核验其转移等价或显式误差；直接使用 pin 引擎不额外要求构建该模型。收益由独立闭环终局 margin/W/D/L 判断，不能由提前买地或估值增量推出。
- **指标**：任务交付率、首产/兑现时间、机会成本、破产/饥饿率、CVaR、闭环 paired margin；有合格 oracle 时再报告 gap/regret。
- **边界**：可形式化不等于可求解；无法证明状态转移等价的“大模型”只算 surrogate。

### MARKET-01 共享市场库存与出售

- **问题**：在双方共享库存、逐单位报价、town 消费和有限订单槽下选择 sell/withhold/front-run。
- **方法**：有限期 DP、鲁棒/分布式 DP、动态博弈、库存控制。
- **输入/输出**：己方库存、市场库存、未来供给区间、剩余期限和订单槽 -> 产品 sell cap/rank。
- **判定**：BUY/SELL/town/lockstep 微场景与引擎一致；expected、robust、CVaR 必须各自递推，不能共享错误 continuation。
- **指标**：policy regret、worst-case/CVaR value、calibration、闭环 paired margin。
- **边界**：单品简化 DP 只能生成假设，不能直接授权多产品生产策略。公开高分层的生产包络切片（土地日、畜、作物格、肥料/小麦卖量）是 Observe 结果，不是对共享市场价格路径价值的证伪；未达 dump 规模库存之前，不得用这些切片关闭本问题。
- **边界更正**：SELL 只受己方仓容与城镇抽取速率约束，**不存在"买方池吸收上限"**。城镇按固定速率抽取（单品店每拍 2 件、多品店每拍 1 件、镇中心每 24 步每种 1 件），库存可被抽到 `I0=10000` 之下；报价就是可见库存代入 `market_price` 的结果，两座位读到的市场是同一份。所以"这个量市场吃不下"不是机制，真正会压价的是自建卖单的逐单位锁步。另有一条已测否掉的路线：用当前店铺表外推未来抽取、再查曲线得到的价格预测，日内不比"沿用上一拍报价"更好，因此不构成可注册的先验。还有一条容易读反的地方：场上价格路径确有带幅（薄商品在季尾尤其明显），但**带幅属于不在边际卖出的人**——同一批录像里我方把奶卖成收尾均价远低于它更早的最高价，说明在这种薄商品里我们自己就是砸价的一方，"场上在涨"不能当作我方推迟卖出的收益。

### OPP-01 对手隐藏供给与阶段估计

- **问题**：仅由线上可观测状态预测对手未来一日供给、扩地、雇工或阶段类型。
- **方法**：区间滤波、EM/HMM、校准分类、CART/GBDT；不预测不可验证的“意图”。
- **输入/输出**：公开历史窗口 -> 数值区间、事件概率或 archetype posterior。
- **判定**：按 episode/opponent/time 切分，禁止同轨迹泄漏；OOD 时回退 unknown。
- **指标**：区间 coverage/width、PR-AUC/F1（稀有事件）、log-loss/Brier、ECE；消费层另做闭环消融。

### VALUE-01 短视野与终局价值

- **问题**：估计候选 option/sequence 对终局 game margin 的排序，而非只预测己方现金。
- **方法**：真实引擎 rollout、Monte Carlo/TD value learning、ranking model、GBDT/小型 MLP；声明目标是指定策略下的 outcome、候选反事实，还是 actor 的 critic，不把三者混用。已在目标域失准的 heuristic terminal 不得继续作为未经校准的价值 oracle。
- **输入/输出**：可观测日界状态和候选 -> value、rank、regret、confidence。
- **判定**：状态生成器必须覆盖声明的消费分布；按 generator/phase/opponent 分层；修改父包后续计划时，父包 continuation 永远作为候选。privileged critic 可用训练期全状态，但必须显式隔离，线上 actor 不得读取这些字段。
- **预算**：离线搜索/训练按卡片冻结资源预算；线上不得运行搜索教师或更新参数。在线 value consumer 必须满足 `online-budget`。
- **指标**：Spearman/Kendall、NDCG、top-k regret、calibration、Bellman/return error（按目标选用）；独立闭环 paired outcome 优先于 pooled correlation。
- **边界**：行为策略下的终局回报是 observational label，不证明另一个动作的反事实价值；离线 RL 须处理行为覆盖和分布外动作估值。固定候选集的 hindsight value 只约束该集合、分叉点和状态分布，不关闭更丰富的动作或策略族。打赢冻结 replay 轨迹不等于打赢该队线上策略。

### LEARN-01 部分可观测策略学习

- **问题**：从合法在线 observation 与历史学习有限时域策略，可直接输出原子动作、任务/option、余程选择或相对父策略的 residual；与离线规划及混合策略比较。
- **方法**：BC、DAgger、actor-critic/PPO、离线 RL、self-play/league 或模型辅助学习。算法名称不预先决定可行性，也不豁免任务和发布门禁。
- **输入/输出**：来源合格且预注册分割的数据、pinned simulator、对手采样/更新协议、状态/动作 schema -> 固定参数策略、memory 协议、导出包与审计记录。观测历史可以编码为统计量、窗口或 recurrent memory；必须声明 episode reset、序列截断、burn-in 和在线状态传递方式。
- **信息边界**：区分 `behavior_label`、`counterfactual_label`、`outcome_label`；对手私有信息、未来、隐藏 seed 和完整引擎状态只可进入声明的训练期 oracle/critic，不能泄漏到部署特征。不同来源的代码、载荷、replay 和训练数据分别追踪哈希、capture time 和 lineage。
- **正确性**：训练环境须与 pin 引擎在 observation、动作解码、结算、终止和回报上差分一致；合法 mask 覆盖前置条件及多工人/市场资源冲突，并单独记录 schema-invalid、被引擎拒绝、静默 no-op、异常和 fallback。对手加载失败或 fallback 改变声明的混合分布时，相关结果不得按原对手协议验收。
- **奖励**：分别记录训练奖励、己方终局现金、双方 cash margin、W/D/L。塑形奖励声明公式、缩放、折扣、截断 bootstrap、终局处理与可能改变最优策略的偏差；只有满足条件的 potential-based shaping 可声称保持原目标。reward 曲线上升不等于闭环胜率上升。
- **数据与分布**：按 episode/seed cluster 隔离 train/validation/holdout；固定参照对手冻结版本，self-play/league 按预注册规则更新并记录 checkpoint 哈希、更新时点和实际采样权重。验证面板不随训练结果更换。报告 student-state covariate shift、教师标签合法覆盖、未见状态/商店/行为家族和时间窗口的外推边界；self-play improvement 须另经未参与训练的异构考官验收。
- **预算**：预注册 collection steps/episodes、更新次数、CPU/GPU、RAM、总墙钟和停止条件；先测完整回合采样吞吐及实际导出策略延迟。某个网络或 Python harness 超时只否定该实现与预算组合；不能将假定的样本需求写成整个 RL 家族的资源下界。
- **指标**：按输出选择 sequence return、task completion、legal coverage、action distribution、policy/value error、OOD/fallback、p99/overage；BC fidelity、PPO loss 和训练回报仅诊断。独立闭环 W/D/L、现金效应和尾部风险由 `EVAL-01` 判定。
- **部署与依赖**：依赖 `MECH-01`、`EVAL-01`，可消费 `VALUE-01`、`OPP-01`、`SCHED-01`；模型需固定 hash、无在线训练，导出前后动作/logits/memory 一致，符合 `POLICY-01`。BC 可作为初始化，不要求 teacher 已有 oracle gap；独立宣称蒸馏带来价值改进时须满足 `DISTILL-01`。

### 3.11 方法族最小形式化字段

研究卡的三层分类与方法族要素由 `tools/validate_research_card.py` 校验。以下字段只约束“声称采用该方法”的卡，不把路线名称当作证明：

| 方法族 | 最小可核验要素 |
|---|---|
| `RL` | agent、environment、observation/state、action、reward、return、discount factor、policy、value function 或 `not_used`、transition、exploration、learning algorithm、hyperparameters、termination、evaluation |
| `DP` | state definition、transition equation、optimal substructure、boundary conditions、recurrence/order、complexity、oracle or optimality gap |
| `SUPERVISED_ML` | label source、feature boundary、target/loss、data split、calibration、OOD protocol、deployment consumer |
| `OR` | decision variables、objective、hard constraints、feasibility、solver/heuristic、optimality gap、budget、fallback |
| `HEURISTIC` | candidate generation、scoring/priority、trigger condition、applicability domain、safety condition/certificate、fallback |
| `SEARCH` | search space、mutation/operator、evaluator、budget、acceptance rule、deduplication、compiled output |
| `GAME_THEORY` | players、information structure、move order、payoff、opponent assumptions、solution concept、deployment output |

`HYBRID` 卡必须填写 `method_components`，并为每个组件声明其最小要素；三层分类仍然必须填写。`deployment_form` 描述线上真实消费者，不描述训练过程：离线 BC/PPO 后烧录的权重是固定模型推理，不能写成线上训练。`FULL_POLICY`、`CRITICAL_NODE`、`MACRO_ACTION`、`ORDER_SELECTOR`、`PARAMETER_SELECTOR`、`RESIDUAL_PATCH` 必须反映实际改动位置。旧卡缺字段时仅标为历史未分类，不追认不存在的预注册信息。

### DISTILL-01 Oracle 压缩

- **问题**：把已经证明具有独立 oracle gap 的慢策略压缩为线上 lookup、规则树或小模型。
- **输入/输出**：反事实 state-option-value 数据 -> 可审计 student 与 fallback。
- **方法**：CART/GBDT、排序蒸馏、紧凑表或神经策略；模型容量由数据、独立误差和导出预算决定。
- **判定**：教师先于学生通过；train/validation/holdout 按 episode 隔离；工具与打包行为等价。
- **预算**：学生必须满足 `online-budget`；不得把线上时限回加到教师搜索。
- **指标**：ranking fidelity、value regret、OOD coverage、p99、闭环 paired margin。
- **边界**：本合同针对“压缩已验证的价值改进”；teacher 应先相对卡内冻结 control 证明该 gap。BC 初始化和行为重建属于 `LEARN-01`，不必先证明 teacher 更强，但不能用 fidelity 授权晋级。公开 agent 可否提供行为标签取决于来源与该卡数据授权；公开分数或 replay 身份不能代替可执行 teacher 的价值验证。

### EVAL-01 实验与外部有效性

- **问题**：判断模块或组合是否提高目标对手分布上的稳定配对胜率。
- **方法**：预注册消融、双座位 seed cluster、Wilson/bootstrap、CVaR、对手分层。
- **输入/输出**：冻结 candidate、分角色 control、**冻结 opponent shelf**（`replay_catalog/opponent_shelf.json` 的 IsolatedFileAgent 行）、splits -> promote/reject/continue/inconclusive。公开买麦标签与 replay 分组不是 shelf 行。
- **对照角色**：mechanism control 是被修改模块的冻结父包，用于单变量归因；promotion control 是按当前槽位与可恢复性冻结的竞争基线，用于决定是否替换；family-diverse examiner 是与候选进行真实闭环互动的异构对手；legacy regression control 只负责已知行为回归。角色可以由同一 artifact 承担，但必须分别写明，不因动态公开分数、上传先后或文件名推定谁最强。多个在槽候选强弱未分辨时同时冻结比较，不任选其一冒充已证实最优。
- **冻结与刷新**：卡片开始前核验 artifact/package/behavior hash、引擎版本、来源、对手家族与时效；对手池可以在两卡之间更新。卡内不得根据结果换考官、阈值或 split；发现加载失败、陈旧来源或面板无分辨力时停止该验收，记录失效范围并另行预注册。
- **判定**：唯一变化、独立 split、0 crash/illegal、风险和性能门；public score 仅是长窗口外部证据。
- **指标**：每局现金先判 W/D/L（`>`/`=`/`<` → 1/0.5/0），再按 seed（或 cluster key）取均值；Wilson 的 n 是 seed 数，不得把双座位当两次独立 Bernoulli。`margin_sum` / mean margin / CVaR 另报，不进入 `paired_score` 与 `STRICTLY_BETTER`。历史 verdict 仍按当时口径阅读。
- **边界**：对旧弱锚点饱和、self-play 或单一 scripted bot 的胜率不能证明 field 泛化。冻结高分层 replay-agent 是压力输入，不是该队线上策略；打赢轨迹不能单独称为击败 leaderboard leader。共享载荷/行为家族的变体不得只用族内镜像 H2H 授权上传；上传前必须过预注册的异构 IsolatedFileAgent 面板。公开候选筛查在每个考官均无负局时为 `SATURATED_NO_RESOLUTION`，不得据此排序或晋级。面板上的配对 W/D/L 是「该 seed 上候选相对对照是否更好」，不是候选对对手的逐局平局。
- **磁带 OOD**：考官覆盖按真实代码/载荷/行为家族和交互定义，具体名称由当前卡冻结；历史考官不自动拥有永久晋级资格。vs-PASS 只做执行/身份诊断，族内镜像只能覆盖该家族交互。

### POLICY-01 模块组合与线上控制

- **问题**：在一秒推理预算内组合生产、市场、对手、调度和 fallback。
- **方法**：固定磁带、分层控制、事件触发、contextual selection、冻结 learned policy 或混合控制器；PSRO/league 只在离线训练侧。策略模块装配必须先经过 `strategy-module-registry`：登记模块来源、触发条件、动作表面、fallback、风险、证据等级和父包兼容状态，再由显式 compose plan 排序；不得靠复制粘贴顺序临时缝合。
- **输入/输出**：在线 observation、合法历史/memory 和已晋级模块输出 -> schema-valid action 与下一 memory。memory 的跨调用保存、episode reset、丢失/版本不符回退必须与实际 runner 一致，不能假定跨进程全局变量可靠。
- **判定**：每个 consumer 独立消融；组合必须证明非冲突；degrade 后仍合法。
- **指标**：闭环 paired gate、风险、p99/overage、fallback rate、package equivalence。小样本安全筛选只负责淘汰 crash、illegal、非触发不等价、明显退化或运行时超限；低功效未分辨的模块标记为 `INCONCLUSIVE_LOW_POWER`，不能写成无效。
- **装配门槛**：同一父包上先做单模块迁移测试，父包 continuation 永远作为 fallback。只有 `RUNTIME_SAFE` 或 `NONREGRESSION` 的模块进入组合池；组合完成后必须做反向消融，移除无贡献、负贡献或冲突层。已在父包中存在的模块只登记为 parent capability，不重复装配。
- **磁带 OOD（离线分层，不是线上 unknown）**：三类分开记录——（1）提交动作被引擎静默 no-op 的执行错位；（2）实际 `unlocked_shops`（前两家是闭集 64 对；未点名的 49 对共用 plan 0，仍在支持集内）；（3）考官标签。族谱指纹只做身份。生产不得把 plan 0 改成 PASS。实现：`tools/tape_ood.py`。查表输入若来自自研盘，必须先满足 `TAPE-01` 的录回放判定。

### BASE-RL-01 出货组合：开源基座 ＋ 后段决策头（组合合同，不重述子问题）

- **性质**：这是一条**组合合同**——它不新增子问题，只规定已有合同怎么拼成一条出货路线。
  字段级形式化（agent/environment/observation/action/reward/return/discount/policy/value/transition/
  termination/exploration/learning algorithm/hyperparameters/evaluation/deployment）住在
  `docs/ROUTE.md` §3；本合同只钉**接口与依赖**。
- **问题**：在不退化基座的前提下，把"日 20+ 的变现/放行决策"从基座里挖出来当**一个具名决策点**，
  先**枚举**它的取值并用活对手配对门直测（TOP 互打回放在此合同的职责是**定对手分布与教师集**、以及零引擎局的
  上界测量，不是逐步模仿的语料主体），使组合体在活对手配对上稳定优于两个在槽现任。
- **依赖（谁给谁什么）**：
  `MECH-01` → 结算相位与静默拒单语义（头的分母必须是投影后仓容）；
  `LEDGER-FEAS` → 逐件金钱账（`tools/recorded_episode_ledger.py`，含 lockstep 差一格的声明）；
  `VALUE-01` → 短视野/终局价值的排序质量与消费分布覆盖（头的打分器，不上线）；
  `OPP-01` → 对手阶段估计只作条件，不当标签；
  `LEARN-01` → 数据分割、标签类型（`behavior_label`/`counterfactual_label`/`outcome_label`）、训练环境差分一致；
  `EVAL-01` → 唯一变化、冻结对照、seed cluster、0 crash/illegal、性能门；
  `POLICY-01` → 头的接入必须是**可消融的单 consumer**，且 degrade 后仍合法。
  本合同**不依赖** `DISTILL-01`：蒸馏的前提是"已验证的独立 oracle gap"，而逐步模仿已判死（查表 0.9997 对
  学生 0.3054），所以头不是压缩器，是新增决策面。
- **信息边界**：头只能看基座该拍可见的字段 ＋ 我方定长历史 ＋ **基座自己算出来的量**；不得用对手私有、未来、隐藏 seed；
  离线标签必须按 `action[t]↔obs[t-1]` 对齐（晚一行会错 2,030/3,289 件）。三条按 pin 源码钉死的边界：
  ① **对手农场是合法可见的**——`farms` 是同一个 list 分给两席（`kaggriculture.py:266-274`），只有 `private` 按席拆，
  所以"对方 tiles/money/hands"不是泄漏，"对方 shed/seeds/inventories"才是；② 城镇店是**有放回**抽取、总数封顶
  （`:118`、`:886-892`），所以店特征按**计数**写、不按 multi-hot 写；③ `hands` 是位置表、`private.inventories` 变长
  （`:880-882`），所以单位侧是集合结构，池化分母必须用 mask 之和。
  合法但易被误判为泄漏的一类：**计划残量**（本季剩余计划卖单量、下一个到期拍、未成交欠账）是基座自己的模块状态，
  线上可零成本算出，必须允许作为特征——把它当私有信息删掉，模型就退回去从历史里重建磁带（第40卡那条老路）。
  **仪器缺口**：现有 `boundary_scan.py` 只查 import 方向与禁网禁写盘，**不查观测字段访问**，所以上面这几条目前靠读源码维持，不靠门禁。
- **判定**：基座不动是唯一变化；同字节候选必须逐簇 0.0；头的收益要在第二条独立带次上复现符号；
  上槽前还须满足"新字节新行为且不属在槽血缘"。两条附加：**θ 若可枚举，先用枚举＋配对门直测，不得先训打分器**
  （`docs/ROUTE.md` §3 learning algorithm ⓪）；**网格规模跑前预登记，选择与确认分带次**（A 带选格、B 带认格），
  多格取 argmax 是已量到的负偏来源。`V` 若训，**θ 必须是它的输入**——`V(s)` 排不了 θ 的序。
- **预算**：离线训练与搜索不得进线上；**只有当上线物是"按状态选 θ 的表"时**才受时延合同约束
  （参照数：纯 Python 前向 4,094 参数 p99 0.66 ms／整局 ＋0.289 s；每拍 ≤1 ms、整局增量 ≤0.5 s、
  随包权重 ≤ `actions.json` 量级），且那时容量由**实测** p99 定，不按参数量外推；
  `actTimeout=1`、`remainingOverageTime=60`。
- **本合覆盖不到的（要显式承认）**：反事实价值（固定动作流不能给净买入定价）、
  基座内部层的可移植性（已判死）、榜分与金币差的换算（不存在公式）、
  **末拍清算类改动**（该形状已由零引擎局的上界测量关闭，见 `docs/RESEARCH.md` §4.19），
  以及**自产语料的覆盖域**（只覆盖基座自己会走到的状态，不得外推到未走过的分支）。

### SALES-ALLOC-01 卖出量的跨拍分配（响应函数已量出，待建模求解）

**问题**：给定本季要卖出的总量，如何把它分配到各拍，使总收入最大。它是 `MARKET-01` 的决策侧，
不是观测侧——观测侧（价格曲线可见）已解决，未解决的是"每拍下多少"。

**四要素（先钉死，求解前不得改）**
- 状态：各商品在手库存、市场可见库存、剩余天数（或剩余拍数）、未成交欠账（基座自己的计划残量，合法特征）。
- 决策：第 t 拍对商品 i 下多少件（以及拆成几笔单）。
- 约束：每拍 `market` 订单数 ≤ `maxMarketOrdersPerTurn=10`；仓容 100 格；总拍数 720；`actTimeout=1`。
- 目标：整季卖出总收入最大（不要写成"中位现金最大"——中位改善不在零线附近，见下）。

**已量出的响应函数（2026-09-29，92 局 v9-3 回放，我方胜局 vs 败局自对比）**
这是本卡唯一的新资产。件数越大 ⇒ 成交均价越低，且**幅度与超订倍数同序**：

| 商品 | 胜·件/单 | 负·件/单 | 胜均价 | 负均价 | 价差 |
|---|---|---|---|---|---|
| TOMATO | 10.9 | 279.4 | 250.8 | 102.3 | −59.2% |
| MELON | 9.8 | 56.6 | 214.5 | 133.7 | −37.7% |
| STRAWBERRY | 5.5 | 15.0 | 109.6 | 93.2 | −15.0% |
| CARROT | 11.0 | 83.0 | 55.9 | 48.1 | −14.0% |
| WOOL | 4.8 | 15.5 | 129.1 | 115.5 | −10.5% |
| WHEAT | 9.9 | 26.0 | 41.1 | 38.1 | −7.5% |
| EGG | 3.9 | 27.7 | 52.8 | 53.0 | +0.3% |
| MILK | 4.5 | 13.0 | 91.8 | 106.6 | +16.0% |

EGG 与 MILK 是天然对照：件数没爆的商品均价就没跌 ⇒ **排除"市场整体饱和"这一替代解释**，
支持"单笔件数本身压价"的因果。合计：胜局 1,682 件/局、均价 79.9；负局 6,343 件/局、均价 73.4。

**已判负的解法（不要再试）**
- **裁剪**：`clamp_sells`（v9-3 第 854 行，本就存在、第 949 行 `_SETTINGS` 里关着）打开后
  对 melon 基座 **−22,488（0/16，过 2×SE）**、对 nb3 −1,042（2/14） ⇒ **减少卖出永远是亏的**，
  因为终局未售库存价值 0，"卖得更全"是纯上行。单价涨的那点（均价差仅 −8%）补不上总量损失。
- 相邻已判负：`CLOSED_AXES.md` §二 第 70 行（限**次数** cap，中位 −6,345.5）、第 76 行（价带余量结构性）、
  第 82 行（把 melon 每件价抬到 v53 水平，上界 992/簇）。注意第 70 行限的是"订单次数"，与本卡的"单笔件数"是不同量。

**正确的方向（待验证，不是结论）**：**拆分而非裁剪**——保持总卖出件数不变，把大单拆成多笔小单，
使单价上升而总量不减。槽位不是瓶颈：10 单/拍 × 720 拍 = 7,200 单，容纳 6,343 件拆成 15 件/单（423 单）绰绰有余。

**求解路径（任选，须先做零引擎局上界）**：DP（状态＝库存 × 剩余拍）、或把响应函数当奖励做有界搜索、
或对小动作集做枚举＋配对门。**不得先训打分器**（`docs/ROUTE.md` §3 learning algorithm ⓪）。

**判定与停止**
- 先验上界若 < 700 金币/簇 ⇒ 不开卡（资助线，见 `docs/RESEARCH.md`）。
- 判负要两条边：对在槽最强包 ＋ 对至少一个跨族考官（只测第一条会全读成"不可分辨"——
  2026-09-29 的 v55/v56 就是这个错误）。
- 改善必须落在**零线附近**（负局占比、p25/p75 是否跨零），只看中位会得出反向结论。

## 4. 研究卡片引用规则

`RESEARCH.md` 中的动态卡片必须引用一个或多个 Problem ID。卡片状态固定为 `DRAFT -> PLAN_READY -> RUNNING -> DECIDED -> ARCHIVED`，也可转入 `BLOCKED`。只有字段完整的 `PLAN_READY` 卡片可直接交给计划模式；缺少 oracle、数据边界、主指标、预算或停止条件时，agent 只能补规格，不能开始实现。冲刺制度下（`AGENTS.md` 的 Sprint regime）三条式任务简报等效于字段完整的卡片：规格读 `docs/ROUTE.md`，缺的项按该文件 §7 标"待钉"，不得凭偏好补。