# Kaggriculture 建模方案

> 文档作者：OpenAI Codex（GPT-5）  
> 当前研究状态由 `RESEARCH.md` 维护；本文保存机制与方法合同。

## 1. 文档职责

实现边界：当前 production 是 shop-router-0909：13 条 719 步动作磁带加杂草/卖单/终局薄修补。
King 的商店条件块与市场近邻匹配仍是冻结对照，不是生产热路径。
本文的日级规划、账本消费者和 Hungarian 调度是旧实现或研究模型，不能据此描述 0909。
`oracle` 专指有明确正确性判据或最优性依据的参考实现；固定资源目标、启发式估值
和普通规则不称 oracle。历史实验中的名称只标识当时实现，不证明其最优性。

本文是多模型机制库：定义 Kaggriculture 的状态、经济机制、约束、对手不确定性、可用数学表达和证据边界，回答“系统如何运作、某种模型何时适用”。它不承诺由一个统一运筹模型生成 production，也不维护当前研究任务；可执行子问题合同见 `PROBLEM_MAP.md`，当前卡片见 `RESEARCH.md`，工程接口见 `BLUEPRINT.md`。机制以 pin 引擎行为、源码与确定性测试为真源；[COMPETITION_OVERVIEW.md](COMPETITION_OVERVIEW.md) 集中转述，不能覆盖可执行证据。

所有经济数值必须与环境版本、源码哈希及 capability 结果一起版本化。未解决的机制不得折算成无条件单点 ROI。

比赛的完整任务是有限时域 POSG；运筹、账本和约束模型提供可验证的局部结构，离线规划、策略学习及二者混合是并列的策略生成方式。BC、RL、value/ranking learning、监督式预测与潜变量估计各自解决不同问题，不必共享一个教师或控制器架构。形式化不等于可求解：每种模型必须声明状态压缩、不可观测量、**预算等级**、可验证输出和失效边界；无法与引擎微场景或数据指标对齐的公式只保留为假设生成器。

计算预算分两级，不得混用：

- `unbounded-offline`：历史名称，意为不受线上单步时限约束，并非无限算力。用于 teacher、反事实 rollout、运筹求解、BC/RL 训练和 league；每张卡仍须冻结 CPU/GPU、内存、数据量、墙钟和停止条件，并预留独立验证与发布成本。工程故障或预算用尽只说明该实现未在该预算下达标。
- `online-budget`：所有提交热路径，包括磁带、规则、value consumer 和冻结 learned policy。必须满足每回合时限与总 overage；禁止线上搜索、训练/拟合、网络访问或写盘。离线用 RL 训练不妨碍合规的固定参数在线推理。

通过蒸馏继承价值改进的路线，先证明 teacher 相对冻结 control 的独立 gap，再验证 student 保留该改进；BC 初始化或直接 RL 不以更强 teacher 为前置条件。选择哪种路线取决于误差、数据覆盖、完整训练吞吐和可部署性，最终都须经过同一闭环晋级门。公开排名不能代替可执行对照，线上限制也不能被误写成离线算法的机制缺陷。

## 2. 问题定义

比赛是有限时域 POSG：

$$
\mathcal G=(\mathcal S,\mathcal A_1,\mathcal A_2,P,\mathcal O_1,\mathcal O_2,T,u),
\qquad T=720.
$$

终局只比较余额，因此主效用为：

$$
u_i=\mathbf 1[B_i(T)>B_j(T)]-\mathbf 1[B_i(T)<B_j(T)].
$$

现金流、库存价值和生产利润是约束或终局胜率的代理，不与胜负并列成为无约束主目标。终局库存只按剩余回合内实际可搬运、可入库、可占用订单槽并可成交的清算价值计价。

### 2.1 状态与信息

- 公共状态：双方余额、农场地图、土地、单位位置、玩家编号、市场库存与价格、商店和时间；
- 私有状态：己方 seeds、shed 和单位背包；
- 隐状态：对手 seeds、shed、背包、计划和策略类型；
- 随机量：weed 与商店解锁共用日终 RNG（每个空地消耗一次随机数后再抽商店）、订单交错边界及对手行为。同 seed 不保证两名选手经历同一商店世界。

线上策略可写作 `a_t ~ pi(o_t, h_t)`，其中 `h_t` 只由本局已合法获得的历史构成。完整 belief、§6 的库存—余额区间、有限历史窗口、recurrent memory 或无记忆基线是可比较的表示，不预先指定唯一解。区间追踪器可在冷启动、价格地板或观测残差过大时退化为低/中/高供给情景：

$$
\widehat Q^{\mathrm{opp}}_{r,t:t+H}
\in\{Q^{L}_{r},Q^{M}_{r},Q^{H}_{r}\}.
$$

### 2.2 决策变量

一种可选分解是日级经济层与回合级执行层；它帮助描述依赖，不要求所有策略显式实现这些层。直接策略网络可以隐式联合决策，混合策略也可只学习其中一层。

日级经济决策包括：

- 作物、动物和 fertilizer 组合及 cohort；
- `BUY_LAND`、每日 hand 数、wheat make-or-buy；
- 预计生产、shed 峰值、销售批量和清算期限；
- 各产品对手供给情景下的风险暴露。

回合级执行决策包括：

- farmer/hands 的移动、种植、浇水、施肥、收获和物流动作；
- 动物喂养、CARE、产物及 fertilizer 收集；
- 每回合至多 10 条市场订单及其优先级。

### 2.3 研究方法：机制约束的模仿学习

本节保留历史标题与链接；机制约束的模仿学习是研究路径之一，当前框架使用方法中立的证据循环：

```text
Observe -> Infer -> Explain -> Synthesize -> Falsify
```

1. **Observe（观察）**：审计代码、replay 和自身对局，记录来源、时间、信息边界和失效情境。对手 trace、静态源码及作者对训练方法的自述分属不同证据；不能由轻量推理文件反推出训练过程，也不能由排名推断顶尖队伍多数采用某算法。
2. **Infer（提出假设）**：形成关于状态表示、信用分配、执行容量、市场交互或策略结构的可证伪假设。阶段、option 和 archetype 是模型，不是引擎真实隐状态。
3. **Explain（校验约束）**：用 pin 引擎、账本恒等式、路径/调度 oracle 和差分测试验证动作及标签。学习方法可以利用这些约束作为 mask、特征、辅助任务、奖励或诊断；并不要求每个 learned decision 都先转写成人工规则。
4. **Synthesize（构造策略）**：预注册选择离线计划/磁带、BC/RL 策略、value/selector、residual 或混合方案，声明训练数据、对手分布、状态、动作、预算和导出接口。需要 option 的方法另记录 `precondition/target/resource_reserve/task_bundle/termination/fallback/provenance`；直接策略无需强行套入这一表示。
5. **Falsify（检验）**：在独立 split 上区分仪器故障、优化失败、数据覆盖不足和确切负效应。对照由 `EVAL-01` 按角色冻结；任务指标通过后仍须闭环 W/D/L、尾部和发布验证。失败结论限定到实际实现、候选集、训练预算和测试分布。

`observed/inferred/explained/synthesized/promoted` 描述证据类型及成熟度，不是禁止直接策略学习的架构顺序。研究授权与当前卡片由 `RESEARCH.md` 管理，历史结果归档到 `EXPERIMENT_HISTORY.md`。

### 2.4 策略学习的任务合同

学习问题先固定环境、信息、动作和目标，再选择算法。`PROBLEM_MAP.md` 的 `LEARN-01` 为稳定合同；这里给出建模边界。

- **Observation 与 memory**：输入限于合法 `o_t` 和本局历史。统计量、滑动窗口或 recurrent state 必须明确更新、reset、缺失回退、序列截断和 burn-in；训练与部署使用同一 schema。完整环境状态、对手私有库存、未来和隐藏 seed 只能进入显式标记的训练期 critic/oracle，不能流入 actor。要用 runner 支持的状态传递方式，不能假定全局变量跨调用可靠。
- **动作与约束**：可以学习联合原子动作、逐工人动作、任务、宏动作或父策略 residual。mask 要覆盖资源前置条件和多工人/市场订单冲突；schema 合法、引擎接受和有经济效果是不同层。零非法动作不证明生产链完成，静默 no-op、fallback、重复劳动和行动分布须单独观测。
- **数据语义**：`behavior_label` 记录行为，`counterfactual_label` 比较同状态不同动作，`outcome_label` 记录实际闭环结果。BC 可以用于初始化，DAgger 可缓解 student-state shift，RL 可以从交互回报改进；三者的价值结论均不能由 imitation accuracy 或 loss 推出。教师在自身状态合法不代表其动作在学生状态合法。离线 RL 还须处理行为覆盖不足与分布外动作过估值。
- **奖励与效用**：训练 return `G_t = sum_k gamma^k r_train(t+k)`、己方终局现金、双方终局分差和 W/D/L 分开记录。潜势塑形只有在 `r' = r + gamma Phi(next) - Phi(current)` 的折扣、边界和终止条件满足时才保留原目标；截断 bootstrap、奖励缩放或启发式工序奖励也可能改变优化方向。训练回报增加不能替代终局胜负检验。
- **对手分布**：目标是针对声明的分布 `q(opponent, seed, seat, time)` 改善，而非只提高 self-play reward。固定参照对手冻结版本/权重；self-play/league 可按预注册规则更新训练对手，须记录更新时点、checkpoint 哈希、采样概率和实际加载/执行分布。验证考官与 splits 保持冻结；加载异常、镜像路径失效或 fallback 会使原协议失效。训练 league 与未参与训练的异构考官分开。
- **分布漂移**：除独立 seed 外，还要区分训练/学生状态、商店轨迹、载荷家族、行为家族和外部时间窗；shared payload 不能被当作多个独立方法。训练性能、同族泛化及 field 泛化是不同结论，holdout 不参与阈值调优。

### 2.5 模型、模拟器与部署

OR/账本的作用可以是局部 exact oracle、可行性检查、状态特征、奖励核验或离线规划器；神经策略可以是完整控制器，也可以仅替换某个决策层。局部模型精确不等于整个 POSG 已被精确模拟；规划失败也不证明学习失败，反之亦然。选择器的上限受候选集合限制，直接策略的上限不能由该集合的 hindsight 结果给出。

学习环境须与 pin 引擎逐字段核对 observation、动作解码、日界/市场结算、终止和回报；加速器、并行 collector 或 surrogate 需要各自的等价/误差证据。现金恒等式能发现漏账，但不足以证明调度、市场或 opponent mixture 正确。必须保留异常、超时和 fallback 计数，不能让采样器静默更换训练任务。

后缀搜索的快照须覆盖环境元信息/RNG 语义、双方策略内部状态、任务队列与 memory；
仅复制棋盘或调用环境 `clone()` 不证明恢复完整。先与不分叉的整局轨迹逐步等价，再主张加速。
同 seed 不保证干预后同商店轨迹，因为空地/杂草与商店共用日终随机数流；真实干预效果包括这一变化，
不能一边使用它、一边宣称固定了所有未来外生条件。

预算按实测完整采样吞吐、训练更新、评估和导出成本编制。截断 episode 的耗时不能无说明地当作完整对局耗时，假定需要某个步数也不是样本复杂度下界。某个 Transformer 的纯 Python 延迟不能外推到所有小网络、树或混合策略；应测实际部署实现的 p99、总 overage、RAM、包体积及导出前后动作/logits/memory 一致性。

最终冻结权重、schema、memory 协议、依赖和哈希；线上只推理并保留合法 fallback。任务通过与生产晋级分开：`LEARN-01`/`VALUE-01` 回答模型是否完成目标，`EVAL-01` 回答候选是否在当前冻结分布上改善，发布检查回答包能否可靠运行。任何一个门都不能单独证明最终官方排名。

> **教师是脚本时，模仿它的可达上限是查表；但学生分数在架构缺陷排除之前不能当上限用（`CARD-CLONE-PLAN-IDENTITY-20260922`，2026-09-22，含 04:25Z 自我更正）**：出货入口不规划，它按"前两家商店定出的计划号"选一盘 719 行的磁带并做局部修补。把磁带身份（14 格 one-hot）与步的相位量装进观测后，同一个 corpus 上出现两个相距极远的读数：以（身份，步，工位）为键的条件频次表在 16 个未见种子、107,318 个决策位上做到 **0.9997**（多数类地板 0.1653），而用同一批字段训练的 4,094 参数学生只有 **0.3054**，且它在自己的 96 种子训练带上也只有 **0.3060**。把步整数粗化，表立刻塌回地板（精确 0.9997 → 8 步一格 0.1886 → 抹掉步 0.1906）。
>
> 三条可复用的结论，其中第二条是 04:25Z 探针对本卡自身的更正。**其一，判"某个行为能不能从公开状态表示"必须同时报两把尺子**：一把非参数化查表上限（信息在不在状态里）和一把真正可部署对象的读数（给定参数预算压不压得动），只报后者会把"不可压缩"误写成"不可表示"，只报前者会把"背得下"误写成"学得会"。**其二，在说"这套架构表达不出来"之前，必须先跑一个该架构能表达的合成分位标签做通路正对照**：把标签换成"工位下标是否 <6"这种只看输入的答案，登记的每槽路径只有 **0.754**，把每槽特征改成非线性混合后同一对照 **0.901**，而真标签随修复一路走到 **0.7436**（74,844 参数、步 one-hot、非线性混合）——所以 0.3054 是"这套加性每槽架构 + 120 轮"的读数，不是表达力上限。把未排除架构缺陷的学生分数当成表达力结论，是本条线上最贵的一次方法错误；"学生与训练带同分"只能说明没在过拟合，不能说明已到上限。**其三，逐步寻址的信息没有紧凑的连续编码**：718 个位置的任何平滑相位特征都不能替代整数寻址，且六个头里光订单侧就占 4,096 预算的约 2,700 个参数——一个预算大概只装得下一个决策层，这既是限制也是设计提示。
>
> 边界：注册门本身仍然判负，因为它是"可出货的 4,096 预算学生 ≥0.70"，而所有过线臂都在 13k–75k 参数、单是步 one-hot 就要 7,190 个参数；被改掉的只是我额外加的那句"不是没训好，是表达不出来"。这既不否定端到端 RL，也不否定"在 4,096 内把架构做对能到多少"这个还没量的对象，也不构成对其它教师（例如会规划的策略）的可表示性判断。查表 0.9997 仍然说明：任何想在原子粒度上模仿出货入口的尝试，其可达上界就是入口自己那盘带，因此比较必须锚在"同一磁盘带 + 同一局部修补"上，不能把逐拍动作相似度当能力证据。

### 2.6 经济承诺与任务级学习

学习动作可以是“融资、扩地、定植、维护、兑现”的有限承诺，而不是每拍重新选择所有工人的原子动作。
但宏动作只是接口选择：固定若干回合重复动作、选择旧磁带、下达目标任务和完成整条生产链是不同对象，不能统称宏层成功。
每个任务须显式携带当前意图、目标格、资源预留、依赖、完成谓词、截止时间、失败回退和原计划重连条件；
“上一次工作的位置”不是当前任务意图，弹出动作队列也不证明任务已完成。先度量首个失败前提、交付率和兑现时间，再解释 BC/PPO 的拟合或奖励曲线。

提前投资的收益取决于额外成熟/采收窗口能否覆盖土地、雇工、种子、喂养和融资占用成本。
早买土地却没有及时定植、维护、入库和销售，不形成相同经济干预；局部提前 `BUY_LAND` 不能代表整条承诺链的反事实。
若任务持续时间为 `tau`，semi-MDP 更新须区分任务内累计回报与 `gamma^tau` continuation，终止/截断语义和部署任务状态一致。
净资产估值、现金差、实际终局 W/D/L 分别记录；未兑现作物或牲畜估值不能冒充比赛终局现金奖励。

这些是方法合同，不是对宏层 RL 的效果背书。社区自述、公开任务执行器和本仓负例分别登记在
[OPEN_SOURCE_COMPARISON](OPEN_SOURCE_COMPARISON.md)、[RESEARCH](RESEARCH.md) 与[学习路线档案](EXPERIMENT_HISTORY.md#route-learning)。

## 3. 解析经济模型

所有数值表必须声明消费状态：

- `ledger-derived`：由 pin 后的官方参数和版本化账本确定；源码哈希匹配时可进入候选评分；
- `provisional`：仅用于提出实验先验，不得进入正式 `param_grid`；
- `gated(CAP_ID)`：验证前等同 `provisional`；附录 B.3 对应 capability 为 `verified` 后，必须用实测口径重新生成该行，才转为可消费的 `ledger-derived`。

`generate_candidates` 只能读取当前源码哈希下的 `ledger-derived` 值和已 verified 的 gated 值；任何 provisional、unresolved 或版本不匹配输入都必须被 `prune` 拒绝。

### 3.1 生产账本

生产账本同时输出：连续化土地效率、30 天整数排程、最后一轮可成熟/清算量、单位动作、路线动作、订单槽、shed 峰值和 capability 条件。

状态：`ledger-derived | not-for-quota-search`。以下是理想浇水、不施肥、按 base price 的筛选锚点，不是最终配比依据：

| 作物 | Seed | 首产/满产 | 非肥产量 | 周期占地 | 单周期 base 净收入 | 净收入/格·日 | 30d 完整周期下界 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Wheat | 10 | 2 / 4 d | 4 | 5 d | 90 | 18.0 | 540 |
| Carrot | 20 | 2 / 3 d | 3 | 4 d | 85 | 21.3 | 595 |
| Melon | 80 | 10 / 12 d；可提前达 cap | 6 | 约 11 d | 1,420 | 129.1 | 2,840 |
| Tomato | 50 | 8 d，之后每日 | 4 次计划产出 | 约 12 d | 190 | 15.8 | 380 |
| Strawberry | 100 | 10 d，之后隔日 | 4 次计划产出 | 约 17 d | 380 | 22.4 | 380 + 部分第二周期 |

1.32.7 未改变 base price、作物生命周期或产量，因此本表无需重算；它仍只是 base-price 筛选锚点。凡把库存路径代入 `p_r(I)` 的动态净收益不属于本表，必须使用下节的当前引擎合同。

> **证据边界**：历史 E4 `param_grid` 只搜索过 `WHEAT`/`CARROT`；legacy 策略后来采用过 MELON cap。该 cap 不描述根 production，也不是完整生产—价格联合模型的解；静态 129.1/格·日不能为它提供生产授权。

Wheat 4、carrot 3、melon 6 是未施肥产量；页面 wheat 6、carrot 4、melon 6 是施肥后 cap。按官方公式，买入 100 元 fertilizer 对三者的 base 毛收入增量约为 50、35、0，因此均为负 ROI。Tomato/strawberry 的施肥总产量取决于 `CAP_ONGOING_FERT_CAP`，条件分支见附录 B。

动作效率不能在物流 capability 未校准前写成单点。生产账本按 optimistic/nominal/pessimistic 路线分别计算：

$$
\operatorname{ROI}^{\mathrm{action}}_r
=\frac{\operatorname{Net}_r(q)}
{A_{\mathrm{plant}}+A_{\mathrm{care}}+A_{\mathrm{harvest}}+A_{\mathrm{route}}+A_{\mathrm{storage}}}.
$$

静态土地效率显示 melon 显著领先，但其浅市场限制可清算规模；wheat/egg 等深品承担规模化产能。产品组合的核心张力是“单位生产效率”与“市场可吸收边际收益”，不是只看其中一张表。

### 3.2 生产与价格联立

禁止用 `base × quantity` 直接排序配比。资源 \(r\) 的情景净收益为：

$$
\operatorname{Net}_r(q;I,\omega)
=\sum_{k=0}^{q-1}p_r(I+k+e_{r,k}(\omega))
-C_{\mathrm{seed}}-C_{\mathrm{labor}}-C_{\mathrm{transport}}-C_{\mathrm{storage}},
$$

其中 \(e_{r,k}(\omega)\) 表示 town 消费、玩家购买和对手供给插入库存路径后的净变化。账本输出“产量 → 可清算净收益”曲线，策略只从曲线上选择配额。

### 3.3 双侧市场曲线与过剩深度

状态：`ledger-derived`，但正式配置必须与 pin 后的市场参数哈希一致。

正式实现必须使用双分支，不能把低库存差值传入高库存侧的 `sqrt/log`：

$$
p_r(I)=\max\left(1,\operatorname{round}\left[
\begin{cases}
\mathrm{base}_r+\mathrm{amp}^{\mathrm{below}}_r f^{\mathrm{below}}_r(I_0-I), & I<I_0,\\
\mathrm{base}_r, & I=I_0,\\
\mathrm{base}_r-\mathrm{amp}^{\mathrm{above}}_r f^{\mathrm{above}}_r(I-I_0), & I>I_0,
\end{cases}
\right]\right),
\qquad
\mathrm{amp}^{s}_r=\frac{\mathrm{target}^{s}_r\mathrm{base}_r}{f^{s}_r(T_r)}.
$$

账本同时保存 raw price 到 1 的连续阈值、首次整数报价为 1 的库存，以及指定库存增量下的实际整数价格。

| 产品 | 低库存曲线 | `P(I0-T)` | 高库存曲线 | raw price=1 过剩深度（约） | 解释 |
|---|---|---:|---|---:|---|
| Wheat | sqrt / 0.80 | 45 | log / 0.20 | `3.1e12` | `P(+3000)≈18` |
| Egg | hinge / 0.40 | 70（`P(I0-2T)=250`） | log / 0.20 | `2.3e12` | `P(+1000)≈38` |
| Carrot | hinge / 1.00 | 70（`P(I0-2T)=385`） | sqrt / 0.70 | 867 | 中深；稀缺侧相对 1.32.6 大幅变陡 |
| Tomato | hinge / 0.40 | 84（`P(I0-2T)=300`） | sqrt / 0.60 | 537 | 中深；膝点后稀缺溢价变陡 |
| Fertilizer | linear / 0.40 | 140 | linear / 0.40 | 495 | 无 town 自然恢复 |
| Melon | log / 0.20 | 300 | sq / 3.60 | 158 | 极浅 |
| Milk | sqrt / 0.60 | 256 | linear / 1.60 | 76 | 极浅 |
| Strawberry | sqrt / 0.70 | 204 | linear / 1.60 | 62 | 极浅 |
| Wool | log / 0.20 | 240 | sq / 3.20 | 59 | 极浅 |

低库存侧决定城镇抽取和玩家采购造成的价格上行；高库存侧决定生产过剩造成的价格下行。深度不是成交配额。价格到 1 后仍可成交；town 消费和玩家 `BUY_PRODUCT` 可降低库存。Fertilizer 的 495 只是到地板深度。

**1.32.7 重算边界**：CARROT/TOMATO/EGG 的采购路径、库存低于 `I0` 的反事实 option utility、以及使用这些 utility 的 teacher/student 正式证据全部失去跨版本 promotion authority。高库存 SELL 路径、`MARKET_ABSORB`、base-price 排序和其他未变机制由 1.32.6/1.32.7 官方差分测试确认一致，无需机械重跑全部历史实验。历史 realized-price 结论保留为带版本的观测，若要改变生产行为必须另开 gate。

### 3.4 吸收与共享份额

状态：商店每次消费数量为 `ledger-derived`；线上未揭示解锁序列下的整季期望为 `provisional`；town center 为 `gated(CAP_TOWN_BOUNDARY)` 的恒定 1/事件（无 day10/day20 边界）。官方 environment（kaggriculture.py）对固定 seed **且空地轨迹相同**时可复现解锁序列；空地数量变了，后续商店可能变。seed 不暴露给 agent：离线 benchmark 可在相同空地轨迹下精确枚举，线上仍只能把期望作为情景标签，不能作为开局产能目标或候选网格输入。

数值账本统一表示为：

```text
<期望值> ± <区间> | <capability-condition>
```

| 产品 | 八店型各一份上界 | 解锁顺序粗区间 | 条件/解释 |
|---|---:|---:|---|
| Strawberry | 536 | 392–680 | town 边界校准后更新 |
| Milk | 437 | 302–572 | 同上 |
| Wool | 338 | 212–464 | Yarn 为 2× |
| Wheat | 635 | 500–770 | 深市场 |
| Egg | 338 | 230–446 | 深市场 |
| Carrot | 437 | 266–608 | Pet Cafe 2× + Farmers Market |
| Tomato | 338 | 230–446 | Pizza + Farmers Market |
| Melon | 约 140 | `CAP_TOWN_BOUNDARY` verified（SHOPS 0 次出现；town 解锁可行） | 只有 town center |
| Fertilizer | 0（town） | — | 玩家购买可恢复 |

> 注（有放回抽取）：上表按八种店型各出现一次计算，只是构成上界，不是统计期望。PR #1394 起商店**有放回**抽取，`unlocked_shops` 为多重集、上限 8 实例；单个店型的期望重数恰为 1，但把各品总吸收的这一均值场景称为“期望吸收”会掩盖很大的路径方差。某品专属店（如 Wool→Yarn、Carrot→Pet Cafe）可能整季不出现，线上必须以实际 `town.unlocked_shops` 为准。

吸收池由双方共享：

$$
A^{\mathrm{available}}_{i,r}
=A^{\mathrm{town}}_r+Q^{\mathrm{player\ buys}}_r
-\widehat Q^{\mathrm{opponent\ supply}}_r.
$$

Wheat/egg 在常见产量范围内近似对手无关；melon/wool/strawberry/milk 强依赖对手是否同赛道。后者必须按对手供给情景定价，而不是使用固定期望收益。

整季总量只用于长期配额，cohort、滴卖和清算必须使用在线逐日吸收：

$$
D_{r,d}=D^{\mathrm{center}}_{r,d}
+\sum_{s\in\mathrm{unlocked}_d}m_{s,r}D_s,
\qquad
A_{r,d:d+H}=\sum_{\tau=d}^{d+H}D_{r,\tau}.
$$

正式规则规定普通商店每次每品消费 1 件、单品店 2 件，因此分别约为 6/12 件每天（每 `townShopSellInterval=4` 回合一次）；town center 每 **24** 回合（每天 1 次）消费除 FERTILIZER 外的每种产品 **固定 1 件，全程无 day10/day20 阶跃**（`TOWN_CENTER_DEMAND_SCHEDULE` 已于 PR #1394 删除，见 B.3）。以下端点仅为参考、不是正式配额；线上 `daily_absorption` 必须读取实际 `town.unlocked_shops`（**多重集**，有放回抽取）并禁止把表值写入 `param_grid`。全商店解锁后的双方共享日吸收（按 `center_interval=24` 恒定）为：

| 产品 | 仅 town 初期（center 1/天） | 全解锁（8 实例上限，center 恒定 1/天） |
|---|---:|---:|
| Wheat | 1 | 31 |
| Egg | 1 | 13 |
| Carrot | 1 | 19 |
| Tomato | 1 | 13 |
| Strawberry | 1 | 25 |
| Milk | 1 | 19 |
| Wool | 1 | 13 |
| Melon | 1 | 1 |
| Fertilizer | 0 | 0 |

该函数读取实际 `town.unlocked_shops`，表中端点不能替代在线计算。`CAP_TOWN_BOUNDARY` 校准 `center_interval=24` 与 day refresh / 商店消费 tick 的先后、以及订单交错边界，不再把正式规则已明确的每次消费数量（center 恒定 1、shop 1 或 2×）列为竞争假设；有放回抽取下 `unlocked_shops` 为多重集，重复正常、不保证品类齐全。verified 后，任何端点仍不得直接写入正式生产 quota 或动物规模。

浅品采用观测驱动的分阶段承诺，而不是按 16.5 天期望一次性配满：相关商店未解锁时只保留 town-safe 的基础暴露，并根据剩余商店集合、成熟提前期和解锁概率决定是否预投；商店实际解锁后才扩容。等待商店出现不是硬规则，因为 cow/strawberry 等长周期资产需要提前布局；晚解锁时则停止新的长周期承诺。

#### 3.4.1 从吸收模型到在线策略的边界

吸收模型可以为 plant cap、采购顺序和销售暴露生成候选，但不能直接给出生产配置。采购、种植和销售面对不同的现金、库存、任务与期限约束，应使用不同决策变量；任何数值 cap 或 priority 都必须由当前代码配置和 `RESEARCH.md` 的有效实验授权。

历史作物配比、扩地、空间布局和线上 replay 复盘已经归档到 `EXPERIMENT_HISTORY.md §16/§18`。它们证明过若干具体实现成功或失败，不构成跨版本的最优配比。可长期保留的边界只有：

- town absorption 与共享库存约束必须进入候选估值；
- 增加土地只扩大物理容量，不保证任务吞吐、现金和销售可以变现；
- replay 中的扩张时点和作物组合只能生成 hypothesis；
- 中央 shed 有四个对称访问点，“SW 必须搬到唯一入口”的旧解释不成立。

### 3.5 Wheat、动物与 fertilizer

状态：Wheat 价格公式为 `ledger-derived`；`CAP_ANIMAL_ECONOMY` / `CAP_FEED_COST` / `CAP_HARVEST_GRANULARITY` 已在 pin 后 wheel 下 `version_specific`（哈希匹配即可消费），动物账本行已按实测口径重建为 `ledger-derived`（见 `ledger/animal.py`）。单 farmer goose 与 `1 cow + 4 sheep` 瞬态启动是不同研究设计；回放观察只能提出后者，不能授权默认配方，也不能用前者的稳态 ROI 代表整个动物策略空间。

Wheat 执行 make-or-buy：

$$
C_{\mathrm{grow}}^{\mathrm{wheat}}
=C_{\mathrm{seed}}+C_{\mathrm{land\ day}}+C_{\mathrm{actions}}+C_{\mathrm{transport}},
$$

$$
C_{\mathrm{buy}}^{\mathrm{wheat}}(t,q;\omega)
=\sum_{k=1}^{q}p_{\mathrm{wheat}}(\widehat I^{\mathrm{wheat}}_t(\omega)-k)
+C_{\mathrm{pickup/transport}},
$$

其中共享库存显式包含双方买卖：

$$
\widehat I_{r,t}(\omega)
=I_{r,0}+Q^{\mathrm{sell,self}}_{r,0:t}
 +Q^{\mathrm{sell,opp}}_{r,0:t}(\omega)
-D^{\mathrm{town}}_{r,0:t}
-Q^{\mathrm{buy,self}}_{r,0:t}
-Q^{\mathrm{buy,opp}}_{r,0:t}(\omega).
$$

对 wheat/fertilizer，账本必须从 §6 的对手区间读取 `Q_buy_opp/Q_sell_opp`，按可能的逐单位交错生成采购成本区间。对手采购会抬高我方后续买价；自种 wheat 的影子价值既包含避免的当前采购成本，也包含减少己方采购对后续共享价格路径的推高。不能用开局库存或单人采购曲线给整季买粮定价。动物路线必须比较“提前自种”与“未来时点买入”的完整共享价格路径。

Wheat 的正式参数为 `base=25, T=400, below=sqrt/0.80`，因此库存低于 \(I_0\) 且尚未触及其它边界时：

$$
p_{\mathrm{wheat}}(I_0-x)=25+\sqrt{x},
\qquad P(I_0-400)=45.
$$

连续近似平均买价为：

$$
\bar p_{\mathrm{wheat}}(Q)
\approx25+\frac{2}{3}\sqrt Q,
$$

故买入 1,000/2,000 件的平均价格约为 46/55，边际价格约为 57/70。大规模外购会内生抬高饲料成本；自种 wheat 和在对手倾销后的低价窗口补库都必须进入 animal archetype。

条件化量级锚：若采用 §3.4 的 provisional `D_town≈635`，且在该段路径上双方此前既未卖出也未买入 wheat，则库存相对 \(I_0\) 减少 635，端点价格约为

$$
p(I_0-635)=25+\sqrt{635}\approx50.
$$

这只是 `gated(CAP_TOWN_BOUNDARY)` 的零供给情景端点，不是默认季末价格；任何 wheat 销售、双方采购、实际商店解锁和结算顺序都会改变路径。若在该缺口上再发生合计 1,000 件净采购，对应端点约为 `25+sqrt(1635)≈65`，同样只作共享采购压力测试。

动物布局使用 shed 周边紧凑 feeding tour。对 milk/wool 等浅品，“可用共享吸收量 ÷ 经校准的单头可售产量”只表示需求等价规模；对 egg 等深品，规模主要由动作、土地、wheat 价格路径和边际售价决定，不以 town 吸收量作为上限。

2026-08-06 pin 后 wheel 官方 environment已确认：每次计划产出 base 为 1；每日同时 fed+cared 时 bank `+1`；下一次 fed 的计划产出加入全部 bank 后清零；`HARVEST` 一次取走当前全部 `yield_units`。在每日 FEED+CARE、及时 HARVEST、进入稳态且不撞 `max_held` 的条件下：

| 动物 | 无 CARE 基础产出 | 连续 CARE 稳态产出 | 产品 base 产值/格·日 | 产品动作/日 | 产品毛产值/动作 |
|---|---:|---:|---:|---:|---:|
| Goose | 1 egg/日 | 2 egg/日 | 100 | 3.0 | 约 33 |
| Cow | 1 milk/2 日 | 3 milk/2 日 | 240 | 2.5 | 96 |
| Sheep | 1 wool/3 日 | 4 wool/3 日 | 约 267 | 约 2.33 | 约 114 |

表内动作只含每日 FEED、CARE 和平均 HARVEST，不含 fertilizer 收集、wheat 搬运、成熟期与建筑/购买。它是 pin 后 wheel 源码导出的 `ledger-derived / score_only / not-for-quota-search` 毛值；只有补齐完整成本和市场路径后才能进入配比网格。若动物每日可收集 1 fertilizer，则它是联产品，联合动作价值必须按动态边际肥价计算：

$$
V^{\mathrm{joint}}_{a,t}
=\frac{V^{\mathrm{product}}_{a,t}+p_{\mathrm{fertilizer}}(I_t)}
{A^{\mathrm{product}}_{a,t}+1}.
$$

不执行 `COLLECT_FERTILIZER` 时，分子和分母都不得计入该联产品。

官方页面 `Yield / tile / day` 对 goose/cow/sheep 为 `1.00/0.50/0.33`，只表示 base `1/interval`，不包含 CARE。旧的 `per_event_base∈{1,2}`、`care_increment∈{+1,+2}`、`care_timing` 正交矩阵已被当前源码否定，不再作为实验分支。`CAP_ANIMAL_ECONOMY` 现在是正式 wheel 与上述固定语义的一致性 gate，而不是参数猜测 gate。

这些数值仍未扣 wheat 物流、建筑/购买、成熟期、浅市场冲击和 `max_held` 截断。Fertilizer 从初始价卖至地板的共享累计收入量级约 25,000，但不是己方保证收入，且需扣收集动作并考虑对手先卖。当前 upstream 每个存活动物日终都令 `fertilizer_available=True`，不要求当天 CARE/FEED；未收集的 fertilizer 不累积。

Fertilizer 决策为：

$$
\mathrm{use\ fertilizer}
\iff
\Delta R_{\mathrm{crop}}>
\max(P_{\mathrm{sell\ fertilizer}},C_{\mathrm{storage}},C_{\mathrm{collect/apply\ action}}).
$$

“Wheat/carrot/melon 施肥为负 ROI”只适用于以 100 元固定买入 fertilizer；自产 fertilizer 的机会成本是当期逐单位边际售价，并随共享库存和对手先卖行为变化。

**2026-09-27 第65卡补上这条决策里缺的那一项**：上式把 `C_collect/apply_action` 当成"一次动作的代价"，但日历型策略里真正的约束不是动作本身的单价，而是**脚下那格由谁占着**。实测（`results/fertilizer_spend_versus_sell_20260927/decision.json`）：我方赛季里每季出现 194.4 次"该单位带着肥料、站在当日浇过水且未到 `max_yield` 的植物上"，其中那个单位当拍没有被安排动作的只有 **3.2 次（1.65%）**。允许空闲单位走一步把可达提到 9%，但每季约 12 次走位净亏 0.6k…3.0k/簇；直接改一拍已被选中的动作亏 4.0万…5.1万/簇。⇒ **对任何不改计划的选择型叠加层，这条轴的可实现收益约等于零，尽管 G0 上界（每季 5,022 金币净值）过资金线**。要把这项落成可用条件，`C_apply_action` 必须展开成"把该单位从它当前任务上摘下来的机会成本"，而机会成本要按整条后续计划的重排算，不按一拍算；能给出这个的只有计划生成层，不是回合表上的开关。

Fertilizer 是无 town 自然恢复、双方竞争的高价值价格池：线性曲线下前 100/200 单位平均售价约 90/80。它不严格零和，但先卖会永久占用高价区间；倾销到地板又可能让对手以 1 元回购。规划器必须将“抢卖、保价、施肥自用、对手低价回购”作为独立分支，而不是把 fertilizer 混入普通浅品。

#### 3.5.1 瞬态动物—fertilizer 启动现金流

稳态 ROI 不能解释高分开局。正式账本新增离散启动状态 (z_t=(B_t,H_t,A_t,S_t,I_t))，至少逐回合结算市场订单前缀、逐日结算 fertilizer 刷新和背包入 shed：

$$
B_{t+1}=B_t+R_t^{sell}-C_t^{hire}-C_t^{animal}-C_t^{seed}-C_t^{feed}-C_t^{land},
\qquad B_t\ge0.
$$

历史 archetype 示例为：day 0 雇 4 hand，买 1 cow、4 sheep、5 wheat seed、5 melon seed 和 5 wheat product；建立 5 个 pasture，完成放置、首日 FEED/CARE，并种植/浇水 5 wheat 与 5 melon。每个存活动物在 day 0 日终刷新一个不可累积 fertilizer；day 1 收集 5 个并在日终入 shed；day 2 第一条市场订单出售 5 fertilizer，再用同一订单队列的后续前缀雇人和补 wheat。它是需要执行验证的融资假设，不是当前默认；现金桥表达为：

```text
day 0 近乎满额投入 -> day 1 收集 5 fertilizer -> day 2 先卖后买恢复周转金
                                      -> day 6/8 后 wool/milk 开始兑现
```

这一路径的价值来自“短期联产品融资 + 延迟动物产品 + 作物/饲料协同”，不是把 5 头动物的稳态毛值相加。候选可行性必须检查：day 0 每个订单前缀不透支、day 1 即使不 FEED 动物也不会逃逸、day 2 必须在第二个未喂日结束前补粮、fertilizer 已经由背包入 shed 才可出售。任一条件失败都剪枝。

公共 replay 曾支持“短期开局融资桥”和“有限 option/状态机”作为研究假设，但没有证明固定动作前缀可跨 seed、跨对手泛化。具体 episode、前缀哈希、分歧统计和压缩动作池属于有时间范围的 replay provenance，见 `REPLAY_GOVERNANCE.md`、`replay_catalog/` 与 `EXPERIMENT_HISTORY.md`。

开环 replay 动作在反事实状态下不会响应，因此只能用于动作压力、解析和特征校准，不能作为闭环高分 opponent，也不能用其 reward 或 W/D/L 证明候选价值。

### 3.6 情景可清算前沿

禁止用单一“季度收入天花板”替代多约束联立。账本对每个资源和情景生成：

$$
Q_r^{\mathrm{feasible}}(\omega)
=\min\left(
Q_r^{\mathrm{action}},
Q_r^{\mathrm{land}},
Q_r^{\mathrm{logistics}},
Q_r^{\mathrm{market}}(\omega)
\right),
$$

$$
R_r^{\mathrm{clearable}}(\omega)
=\sum_{k=0}^{Q_r^{\mathrm{feasible}}-1}p_r(I_{r,k}(\omega))-C_r(\omega).
$$

账本还必须输出每个候选的 `binding_constraint`、`clearable_revenue_per_tile`、`clearable_revenue_per_action`、`sale_timing_value_gap`、`latest_commitment_day` 和各资源松弛量，使 §3.1、§3.3、§3.4 真正联立。`sale_timing_value_gap` 必须在相同产量、对手情景和解锁路径下比较集中销售与滴卖，不能拿“卖到地板的少量货”与“整季吸收的全部货”作比。该输出只能由 verified capability、实际解锁状态和明确的对手份额情景生成；不得用“双方均分整季吸收 + 全程 base 成交”替代价格路径积分。

当前实现边界：`ledger/core.py` 已对齐全部官方价格曲线、Wheat/Carrot 未施肥产量 4/3、完整生命周期 5/4 天、同日收获后复种的 4/3 天 cohort 起始间隔、Fibonacci hand 成本、fertilizer 有限覆盖和“价格到 1 仍可卖”的销售路径；`ledger/timeline.py` 以 schema v1 逐回合重放订单前缀、买后报价、双方同价锁步、town tick、现金、真实同时 shed 峰值和溢出，并输出逐日 cash path。`tests/t2_ledger/test_official_differential.py` / `test_timeline.py` 直接以安装的官方解释器为 oracle。路线目前输出 `lower/nominal` 界，真实 task geometry、weed 工作量和实际商店解锁路径仍标为 `uncertain`，不声称最短路最优证明；完整账本只在离线 `build_param_grid(detailed=True)` 运行，ONLINE 使用冻结轻量结论以守住 1 秒冷启动。

离线网格或时间线中的 winner 只是在给定状态空间、情景和近似约束下的最优可行点，不是关于实战策略的定理。历史 E4 数值与关闭决定见[规划路线](EXPERIMENT_HISTORY.md#route-planning)及对应 result JSON。

账本评估应覆盖 CARE 开/关、wheat 自种/买入、对手流量区间和 optimistic/nominal/pessimistic 路线情景，并输出动作、土地、shed 峰值、逐日销售、现金路径和终局余额区间。所有派生表由同一账本生成，禁止人工复制计算后作为新真源。

## 4. 硬约束

### 4.1 双动作通道

第 \(d\) 天第 \(h\) 回合的单位容量为：

$$
C^{\mathrm{unit}}_{d,h}=1+H^{\mathrm{active}}_{d,h},
\qquad
C^{\mathrm{unit}}_d=\sum_{h=0}^{23}(1+H^{\mathrm{active}}_{d,h}).
$$

名义容量不是有效 tile-op。用布局与任务相关的路线效率 \(0<\eta_{d}\le1\) 折损：

$$
C^{\mathrm{effective}}_d=\eta_d C^{\mathrm{unit}}_d.
$$

标准路线模板可解析初始化：5×5 蛇形单操作覆盖为 \(\eta_{crop}=25/(25+24)=0.510\)；25 格、每格连续四个同格操作的模板为 \(\eta_{animal,4}=100/(100+24)=0.806\)。实际任务按操作次数、起终点、hand 分区和障碍重新生成 \(\eta_d\)，replay 只校准模板偏差（**该 replay 校准尚未执行——状态 open**，当前直接以模板值 0.510 / 0.806 初始化，未用冻结回放校正）；这两个模板不是所有作物/动物的固定常数，也不阻塞第一版规划。

市场通道独立，每回合最多 10 条订单：

$$
\text{HIRE slots}+\text{production-buy slots}+\text{sell slots}\le10.
$$

Hand 日成本为 Fibonacci 累加：

$$
C^{\mathrm{hand}}(H)=\sum_{n=1}^{H}F_n=F_{H+2}-1.
$$

边际雇佣先验为 \(F_H<A_H^{effective}V_{action}^{net}\)。其中 \(V_{action}^{net}\) 必须扣除饲料、种畜/建筑摊销、物流、价格冲击和新增库存风险，不能使用动物表中的产品毛产值。当净边际动作价值取 10/25/40 时，名义阈值约为 12/14/15 名 hand；动作价值变化 4 倍只移动约 3 个档位，说明 Fibonacci 使搜索区间相对稳健，但不构成固定 hand 范围。

### 4.2 土地、路径、库存与期限

- 农场为 10×10；开局 `NW` 恒解锁（免费），额外土地按固定 `NE → SW → SE` 顺序购买（`LAND_ORDER`，价格 `1000/2000/4000`），不能自选象限；锁地可通行但不能承载 tile 操作；
- shed 非种子容量 100，日终溢出方案不可行。规划器必须满足 `projected_shed + projected_inbound + required_feed_reserve <= shedCapacity - safety_buffer`；90 只能作为预警阈值。shed 满时 `BUY_PRODUCT`/`BUY_ANIMAL` 订单停止，因此持有策略必须同时保留采购余量，动物路线尤其需要按日 JIT 管理 wheat、产物和 fertilizer。
- `SELL` 只从 shed 出货；背包产品必须先在访问点 `PLACE/DROP` 或日终自动倒仓。可清算量受生产、背包→shed 搬运、100 容量、物流和市场情景约束；市场订单按“不同产品/命令条目数”竞争每回合 10 个槽，`SELL item N` 的件数本身不逐件占槽；
- 生存 deadline、作物衰减、动物喂养、最后成熟日和清算期限是硬时序约束；
- 扩地空格的 weed 维护使用期望工作量缓冲，移动成本另计；
- 所有动作必须经过 schema、资源和 capability safety checks。

### 4.3 资金与资本爬坡

现金是逐时点硬约束，不是只在终局结算的目标。对任一候选计划和情景 \(\omega\)：

$$
B_\tau(\omega)
=B_0+R_{0:\tau}(\omega)-C_{0:\tau}(\omega)
\ge B_{\mathrm{reserve}}\ge0,
\qquad \forall\tau.
$$

成本包括 seeds、动物、建筑、土地、wheat/fertilizer 采购和逐日 hand 工资；收入只在对应销售订单实际成交后计入。市场订单按列表和逐单位结算，因此还要对订单队列的每个前缀检查 `cash_after_prefix >= reserve`，不能把后序预期销售收入提前用于前序采购。钱不足时的部分成交或停止语义必须绑定 B.3 的源码结论；safety layer 不得依赖订单失败来维持可行性。

日级规划器把资本爬坡作为小型时序子问题，输出 `min_cash_balance`、`cash_reserve`、资产最早可行购买时点和因现金约束推迟的 commitment。所谓“快现金 → 资本资产”是账本产生的切换事件，不预设固定作物或固定日期。

把同一回合的采购义务整体前移不是估值问题，而是**同一行内的资金归属问题**：一行里付款方是索引更靠前的卖单，所以买地前移必须连带把付它的那笔卖出前移，而这笔卖出同时也喂着同排后面的饲料与动物采购，前移的结果是那几件被挤掉而不是多出收益。引擎在现金不足的那一刻**静默拒单**：双方仍跑到 `DONE`、逐日现金仍处处非负，因此"日终不为负"这类可行性判据看不见被丢掉的正是被挪的那笔订单，判据必须额外要求**被前移的订单实际成交**。测量范围：出货磁带语法内的单订单前移与"卖单＋买地"联合前移，父包为 shop-router-0909 一代（`CARD-PRODUCTION-CHAIN-GENERATION-20260921`，`src/agent/experiments/results/production_chain_generation_20260921/decision.json`）。该语法下重排已有订单的收益上界是"一块地 × 提前的步数"，线性化按每步约百金币估，而本仓库同 seed 配对终局现金三 seed 标准差已达约 2.5 万金币：读出百金币级均值需要约 6.2 万个两座位簇（1σ）或约 39 万个（单侧 80% 功效），在判定门要求的钉死引擎上分别约 57 与 360 核时。位精确快筛档能便宜地平均到这个数量，但它按自己的合同只做筛选、不授权晋级。所以这条通道是按**效应量与判定成本**关闭，不是被一次配对亏损关闭；换父包或换动作语法时须重新测量。

## 5. 两时间尺度求解

### 5.1 日级经济规划

本节描述可选的离线规划接口，不是 production 热路径。archetype/option 可以组织土地、动物、作物、hand、reserve 与销售窗口，候选集和搜索预算由研究卡冻结：

```text
ArchetypeSpec:
    id
    capability_requires
    param_grid
    persistent_commitments
    fallback_id
    provenance

generate_candidates(state, caps, library) -> options
check_feasibility(options, state, caps) -> feasible | pruned | unknown
evaluate_in_engine(state, options, parent_continuation) -> outcomes
compile_or_learn(options, outcomes) -> frozen_policy
```

局部账本只作已验证的可行性过滤和诊断；`unknown` 不应被误剪，`score_candidate` 不得替代引擎 ranking。离线候选始终包含父包 continuation，记录实际商店轨迹与对手。输出可编成磁带、规则、任务链、value/student 或 mixed policy；是否适合在线消费须另验，不把历史固定 archetype 数量或窗口当通用要求。

规划窗口必须处理长寿命资产的剩余可清算价值，声明 terminal approximation 的偏差。研究效用可写作：

$$
\max_x\;\mathbb E[\widehat u_T(x,\omega)]
-\rho(s,b)\mathrm{Risk}(x)+\epsilon\Psi(x).
$$

其中情景权重、风险项和 tie-breaker 均是待校准模型，不是引擎事实。若场景差值近似正态，`Phi(estimated_margin / estimated_sd)` 仅是胜率代理，不能把场景计数或正态假设当真实胜率。规划输出必须带现金前缀、任务 deadline、shed/维护/清算约束和适用情景，再由闭环 gate 验收。

### 5.2 市场否定与暴露管理

本节沿用 legacy 的 L3 术语描述研究模型，不代表当前 production 能力。按自身现金和库存出售，与“为压低对手清算价值而主动改变销售路径”的 deny 假设应分开消融。

Fertilizer 使用独立 deny 分支：比较当前高价区间的抢卖价值、继续持有/施肥价值，以及倾销后对手以低价 `BUY_PRODUCT` 回购的收益。无 town 自然恢复不等于应无条件砸盘。任何持有/分批方案还必须为后续 wheat、fertilizer 或动物买入保留 shed 容量；shed=100 时 `BUY_PRODUCT`/`BUY_ANIMAL` 会直接停止，不能把“未来可采购”当作可行分支。

浅市场库存既是资产也是可被攻击的暴露。正常滴卖、持有/分批和主动倾销可在同一信息状态下定义比较：

$$
\mathrm{deny}_r
=\mathbf 1\!\left[
\max_{a\in\mathcal A_{\mathrm{deny}}}\widehat U_T(a)
>
\max_{b\in\mathcal A_{\mathrm{normal}}}\widehat U_T(b)
\right].
$$

其中两边需计入己方成交收入、等待损失、未来价格路径、对手清算价值和订单交错。ledger 不能单独给出这个完整反事实；价值须由引擎或经过独立校准的 consumer 检验。区间门控、峰值限制和滴卖是可测试的风险规则，不能由共享库存高低直接推出必然更优。

### 5.3 回合级调度

一个可测试的调度启发式是：有终局价值的生存 deadline → 衰减/溢出前 harvest → shed 周转 → yield bonus → 新生产。它不是最优性定理，应与任务价值、资源冲突及 deadline 一起验收。若 terminal-value 检查证明某作物或动物已不可能再产生可清算价值，可考虑停止 `WATER/FEED/CARE`；不得仅因进入最后几天就无条件放弃维护。

该架构可每日更新有限任务缓存，普通回合执行和监测事件；feeding tour 与分区路径是候选组织方式。线上修补必须是预算内确定性处理，不得运行离线搜索；失败时返回已验证的合法 fallback。

市场订单超过 10 条时，先合并兼容订单，再按不可逆损失、deadline、鲁棒边际价值和资金占用选择 Top-10，不机械截断。

## 6. 对手供给模型

价格未触底时，“公开生产 + 可反演净流量”为对手估计提供一个可验证的区间模型。它可与 learned belief 或直接历史编码比较，不预先指定唯一表示。对非 buyable 产品，可按校准后的结算顺序反演：

$$
\widehat q^{\mathrm{opp}}_{r,t}
=\Delta I_{r,t}-q^{\mathrm{self}}_{r,t}+D^{\mathrm{town}}_{r,t}.
$$

公开余额变化提供第二个独立观测：

$$
\Delta B^{\mathrm{opp}}_t
=R^{\mathrm{opp}}_t-C^{\mathrm{visible}}_t-C^{\mathrm{hidden}}_t.
$$

土地、hands、公开建筑和已放置动物构成近似可计算的 \(C^{\mathrm{visible}}\)；seeds、未放置动物和私有产品购买留在 \(C^{\mathrm{hidden}}\) 区间。追踪器将余额方程与市场库存方程联立，结合公开 tiles、`yield_units`、成熟窗口和 harvest 变化，递推对手生产、买卖和留存区间。它能显著拆解 wheat/fertilizer 的净流量混淆，但不把隐藏采购错误地当成零。

以下情况扩大区间而不伪造确定性：

- 价格为 1 时，额外卖出不再增加市场库存；
- wheat/fertilizer 可同时买卖，库存变化只能给出净量；
- day refresh、衰减、日终倒仓，或异构订单列表/版本差异造成的交错残差；
- 背包与 shed 的初始/中间状态不可见。

一种追踪器可以用显式状态机：冷启动时保持宽区间；价格高于 1 且残差可解释时进行库存更新；价格等于 1 时停止从库存变化推断额外销售，改由余额和公开生产约束；残差收敛后再缩窄区间。低/中/高情景、粒子 belief 或 learned latent 都是可比较方案。其输出可成为价格路径、风险或市场策略的输入，但必须先校准，再单独验收 consumer 的闭环价值。

公开 Kaggle Code 与 leaderboard episode replay 可构建对手策略库，但不把公开分数等同于真实强度。策略库应同时包含官方 starter、行为多样的公开 agent、自有冻结版本和针对性压力测试 agent；按产品份额、扩地日、hand 曲线、wheat 自给率、town-tick 销售、浅品暴露、fertilizer 和清算时点聚类，选择代表策略而不是只取排行榜前几名。所有外部 agent 必须记录来源、环境版本和代码哈希，并在本地统一配对 seed 与交换玩家编号。

### 6.4 交互层战略定位：赢面来自"读对手 + 元博弈"，而非仅"种得准"

保留历史标题；它表达研究假设，不是已证明的唯一获胜路径。终局效用取决于相对现金，共享市场使对手影响我方收益，所以绝对收益、市场交互和风险取向应在同一闭环中评估。是否需要显式 opponent model，还是由鲁棒规则或学习策略隐式处理，需用独立消融回答。

`src/agent/opponent_flow_consumer.py`、`market_impact.py` 和 `meta_controller.py` 是 legacy 管线中的候选实现；`params/strategy.json` 的开关不控制根 production。它们提供的通用假设是供给置信门控、共享市场暴露管理和领先/落后风险调整。旧默认、旧阈值和回归屏不能授权新父包或学习策略。

对手信号需要可观测性、校准和 OOD 回退；市场高库存既可能来自对手，也可能来自我方，因此不能无条件限卖。现金领先并不等于可清算价值领先，风险调整需包含剩余资产、市场和期限。规则、belief consumer 或 learned residual 都须先在模块合同中验收，再通过 `EVAL-01` 的异构闭环比较。历史见[市场路线](EXPERIMENT_HISTORY.md#route-market)。

### 6.5 群体最佳回应、条件选择与混合的边界

令 `A[i,j]` 为策略 `i` 对 `j` 在声明 seed/seat 分布上的期望 W/D/L 效用。
矩阵元素需要真实闭环互动、家族去重及不确定性；回放固定动作不等于该对手策略的回应。
现金最大化、固定对手分布 `q` 下的胜负期望、最坏对手风险是不同目标。

对固定 `q`，开局无额外信息地按 `p` 随机选整包，有
`U(p,q) = sum_i p_i U(i,q) <= max_i U(i,q)`。
因此无条件混合不会凭空超越其最佳成员。混合可能改善最坏情形或漂移下的鲁棒性；
条件选择可能利用合法观测；新最佳回应可能扩大可达策略集合，三者必须分别证明。
有限池上的 minimax 解不保证最终排行榜最优，少量交叉胜负也不证明非传递循环。

条件选择须固定决策时点、当时信息和共同前缀。晚期状态同时由过去策略塑造，不能事后选包；
中途换策略必须恢复双方真实历史、我方任务/库存/位置与策略记忆，或由新策略完整接管余程。
每局一个固定随机选择与每拍随机切换不是同一策略。若最佳纯策略已解释全部价值，
应停止混合/选择器构造；矩阵仍可用于挑选控制和发现反制目标。

## 7. 在线架构与接口

可部署策略的共同边界是合法信息、固定行为参数、受限运行时和安全输出；内部可以是磁带、规则、小网络或混合控制器。以下是接口而非固定调用图：

| 接口 | 输入 | 输出/约束 |
|---|---|---|
| Observation encoder | 当前 observation、合法历史与 memory | 版本化状态；无未来/对手私有信息泄漏 |
| Frozen controller | 编码状态、固定表/规则/权重 | 原子动作、任务、option 或父策略 residual |
| Constraint/decoder | 候选动作、资源前置条件 | 正确处理多单位冲突、市场顺序和订单槽 |
| Memory update | 当前观测与决策历史 | runner 支持的下一 memory；episode reset 明确 |
| Safety/fallback | 异常、OOD、剩余预算 | schema-valid 动作；不以 assert 控制线上流程 |

规划式控制器还可拆成 daily planner、scheduler、market planner； learned controller 可以联合输出。经济账本、对手估计和调度工具是否存在于提交包，必须检查真实 imports 与 package manifest，不能由此表推断已部署。

正式限制为 `actTimeout=1` 秒、整局初始 `remainingOverageTime=60` 秒，字段与 pin 以 `COMPETITION_OVERVIEW.md` 及实际配置为准。需要测实际导出包的普通、日界、事件和冷启动路径 p50/p95/p99/max、总 overage、内存及 fallback；不能只测训练框架 forward。overage 不作为日常超时配额，fallback 本身须在可用预算内返回。

静态表、权重和 schema 随包冻结，step 0 包含 import/初始化成本；线上禁止搜索、模型训练、网络访问和文件写入，不依赖 dev 环境。确定性或随机解码方式须预注册，并验证导出前后动作/logits/memory 一致性。任何预算降级都应有固定顺序和合法 fallback，不能在超时后才启动昂贵恢复。具体部署与 release 合同见 `BLUEPRINT.md`、`TESTING.md` 和 `SUBMIT_CHECKLIST.md`。

### 7.1 Shop-router 磁带与离线工厂

生产 0909 不是日级 OR。它在 `actions.json` 里存 13 条完整 `step 0..718` 动作，步 144 用前两家商店有序对选盘（15 个含纱对点名，其余 49 对共用 plan 0），步 648 切到终局 plan 2，再叠加杂草 DIG、卖单一回合提前和最后一步清仓。plan 0 是默认经济安排，不是 unknown。

当前继承来源只提供查表结果，不能据此推定目标函数或搜索过程，也不能把原始 `actions.json` 自动视为合格训练集。经单独预注册、来源审计和引擎验证后，可以从授权 teacher 生成行为标签，适用 `LEARN-01`。该生产形态的边界为：

- 线上 `online-budget` 不搜；离线对着 pin 后引擎录整局。
- 分叉事件必须是会作废后半盘的**公开**观测。生产已经使用的闭集是：步 144 的前两家商店有序对、该对是否含纱、步 648 终局切盘。后续商店解锁（第 3 家起）必须记录，但不是自动搜索许可。
- 修补是磁带与当步观测错位的胶水，不是第二套规划器。Market-Smart 在步 712 做最多 256 次候选模拟，不是已证明的 1 秒预算，不授权抄进生产。
- 同 seed 不保证同商店：日终杂草与商店抽取共用随机流。磁带身份看实际 `unlocked_shops` 和 submitted action 哈希，不看 seed 号。
- 搜索目标可以是己方终局现金；采用仍是逐局现金 W/D/L。空闲劳动、损耗、shed 峰值、execution no-op 只诊断。
- execution no-op 需要按动作类型、触发状态和实际损失归因；绝对计数不能单独作为跨底盘质量判据。日内 DROP 拒绝、日末入仓截断和无效工作也需分开记录。历史普查见[规划路线](EXPERIMENT_HISTORY.md#route-planning)。
- production continuation 永远是搜索候选（`VALUE-01`）。

分叉须由决策时可知信息定义，不能使用事后结果定义的 `elbow_day` 等未来变量。可观测土地购买事件可作假设，但其 replay 相关性不决定干预价值；补齐商店组合不是任务成功，也不能假定继承磁带的土地选择已最优。

离线工厂 `connected_schedule_factory` 分两截，不得混用：

1. **录回放**（`TAPE-01` 第一张门）：录生产 agent 的 **submitted** 动作（修补之后），再用无状态播放器在同 seed/seat/对手上回放。oracle 是逐步 action JSON 相等且终局现金相等。过门只证明工厂管道，不证明新策略。
2. **命名分叉上的引擎 beam**（另卡才跑）：冻结前缀到分叉点，展开预注册离散 option 集，完整引擎 rollout 到终局，按己方现金选；始终保留 production continuation。option 集必须事先写成有限列表，禁止夜间用旋钮笛卡尔积填满。

合同见 `PROBLEM_MAP.md` 的 `TAPE-01`。当前卡片与种子块见 `RESEARCH.md`。

## 8. 战略分析：上界、止损、固定前缀与竞争评估

本节只保留可跨实验复用的推理边界。当前实现、具体数值和晋级状态分别由代码、`RESEARCH.md`、`BLUEPRINT.md` 与 `SUBMIT_CHECKLIST.md` 管理。

### 8.1 理论上限：多约束上界而非单一产值

有限时域、有限动作和价格地板保证任一固定环境版本下的可实现余额有有限上界。精确上界仍取决于随机路径、双方策略和共享市场交互；不能把单 seed 对 PASS、公开 replay 峰值或离线账本分数称为理论上限。

实用上界应按动作、土地、现金、shed、市场吸收和剩余清算时间分别构造：

$$
Q_r^{max}(\omega)=\min(Q_r^{action},Q_r^{land},Q_r^{cash},Q_r^{logistics},Q_r^{market}(\omega)).
$$

其中最小项只在给定情景与模型假设下指出 binding constraint。经验余额属于 `RESEARCH.md` 或实验归档，不能证明距离全局上界还有多少。

### 8.2 止损边界：比较剩余价值与维护成本

资产是否维护应比较其剩余可清算价值与维护的现金、动作、物流和机会成本，而不是依据沉没购买成本：

$$
\mathrm{maintain}\iff V_{remaining}^{clearable} > C_{cash}+\lambda_{action}+C_{logistics}+C_{opportunity}.
$$

多数非终局情景下，主动枯萎或逃逸还会损失未来产出并产生 weed/重建成本，因此“停止新增暴露”通常比“销毁已有资产”更有希望。但这不是无条件定理：临近终局、维护会挤占更高价值 deadline 或 wheat 极贵时可能存在反例。具体规则必须由剩余期限模型和闭环消融验证，不能从固定商品价格或旧生产 cap 推出。

### 8.3 开局书风险：固定前缀是假设，不是机制结论

固定开局前缀可以减少早期规划误差，但它只复现特定状态下的动作，不会自动适应对手市场行为、随机路径或状态偏移。其有效性必须通过 opening book ON/OFF 的预注册闭环配对实验检验；来源 replay、长度和当前开关状态由代码、catalog 与 `RESEARCH.md` 维护。

### 8.4 竞争评估的统计模型

模型选择比较候选与冻结 control 在相同 seed、对手和座位条件下的闭环结果。至少分开记录：

```text
candidate_game_margin = candidate_cash - candidate_opponent_cash
control_game_margin   = control_cash - control_opponent_cash
paired_delta_margin   = candidate_game_margin - control_game_margin
```

逐局现金比较产生 W/D/L，按 `1/0.5/0` 编码后在 seed cluster 内聚合；己方现金增长、game margin 增长和 win score 增长不等价。双座位用于控制 seat effect，同 seed 两座位不能当两个独立样本；某个面板完全对称也不能被推广为所有策略和世界均完全重复。同 seed 不保证相同商店轨迹，须保存实际轨迹、对手和座位 join key。

对照必须分角色：

| 角色 | 冻结对象 | 能回答的问题 |
|---|---|---|
| Mechanism control | 被修改模块的父包 | 单一变化是否产生预期效果 |
| Promotion control | 当前在槽、可恢复且待比较的策略 artifact | 候选是否值得替换现有竞争基线 |
| Family-diverse examiner | 与双方分别闭环互动的异构对手 | 效应是否跨交互和行为家族成立 |
| Legacy regression control | 历史行为与已知故障用例 | 是否破坏已验证行为 |

同一 artifact 可以承担多个角色，但必须分别声明。若两个在槽策略尚未被有效比较，就同时冻结它们；不能依动态 publicScore 或上传先后挑一个并称其为已证实最强。卡前可刷新考官，卡内不可根据结果换考官、splits 或阈值；饱和或加载失败意味着该验收失去分辨力或协议有效性，应记录并重新预注册。

直接对打与分别对第三方考官的面板测量不同交互，百分比不可互换；两者都受共享市场和对手策略影响。冻结 replay-agent 是开环压力输入，不等于原队伍的线上闭环策略。所有考官均无负局的公开候选筛查为 `SATURATED_NO_RESOLUTION`，不能排序或晋级。

Wilson 只用于预注册且与采样单元一致的二项事件；分数型 cluster 均值或配对现金效应需采用适合其统计量的 cluster bootstrap 等区间。**两臂在同一 seed 集、同一考官、镜像双座下比较胜率时，设计蕴含的检验是 McNemar 的 discordant pairs，不是把每簇当独立抽样取 Wilson／两比例**；Wilson 那一半仍是本仓的历史判据、不得回填改判，配对检验自 2026-09-28 起作为**并列报告字段**（`winrate_gate.mcnemar_vs_baseline`）落进产物。外部读数给出该选择不保守也不单边的两例（同一比较非配对 +1.49 对配对 +2.89；另一例非配对 z=2.69 而配对后效应消失），因此"配对更保守"不成立，规则是**按设计选检验、换了设计就重算**。样本数、W/D/L、现金效应、CVaR/severe loss、crash、illegal、timeout 和 fallback 分开报告。具体严格门禁以 `TESTING.md` 的有效实现为准，不能把 mean margin 填入 win score。

#### 8.4.2 本地配对与线上胜率的换算边界（2026-09-28 定，三条各有翻车记录）

1. **胜率是相对分布量，不是包的固有属性。** 本地考官是我们自己的若干开源磁带包，线上是整个匹配池（含闭环 RL 系）；两个不同分布没有理由给出同一个数，**不一致是必然，不是异常**。所以"本地打赢某考官"不能拿去支持换槽、晋级或上传，除非按 `TESTING.md` §1.2 三条判据外推。外部独立量到同一件事的两种形态：15 对手池里 9 个恰好 0.0%、3 个恰好 100.0% ⇒ 一个"总胜率"基本是池构成读数；同作者的 v9 本地自打比 v8 高 8 个百分点而榜上反而落后。
2. **共享市场 ⇒ 非传递 ⇒ "排序"本身是伪命题。** 双方共 100 格仓与同一市场价格曲线，A 多卖会压 B 的价，因此强弱不满足传递性；本仓已实证三边全过门的环与"两个在槽包配对差 8 金币/簇而榜分差 311"。带整数的局部改进**不在零线附近时可能完全换不来胜率变化**，所以任何"金币改善 ⇒ 名次改善"的推理都必须显式声明它没有换算公式（见 `CLOSED_AXES.md` §六）。
3. **两把尺子的分辨率差两个数量级。** 本地同种子配对消掉 seed 噪声，能分辨几百金币的每簇中位差；线上胜率的 95% 区间在半宽 ±0.13 一档。⇒ 用线上读数验证本地小效应是**结构性不可能**，不是本地仪器坏；反过来本地能分辨的差也不保证线上可辨。判定成本一律按本比较自己的 `sd簇` 现算（`n簇 ≈ (2·sd簇/δ)²`）。
4. **"镜像双座"不增加一次独立观测：换座位得到的是同一局的对折。** 2026-09-29 用两个故意不同的固定策略（一座恒 `PASS`、一座按步数尝试 `BUY_SEED`/`BUY_ANIMAL`）在 `kaggle_environments` 1.32.7、种子 424242 与 777001 上各跑 `[A,B]` 与 `[B,A]`：**两次原始动作流不相同**（所以不是把一局读两遍），**但一次恰等于另一次把两座对折**（`tests/t0_contract/test_seat_mirror_is_a_reflection.py` 钉住这条）。⇒ 一个"簇"的信息量＝**一个种子**，不是两局；任何把 `2×seed` 当样本量去算 se／功效的写法都把方差低估一倍。配对差取 `cash[seat]-cash[1-seat]`（`one(job)` 把左载荷放在 `seat` 座上，读死 `cash[0]-cash[1]` 会在 `seat==1` 的行把两边调换）。本条的实际代价：一次机制探针曾把 8 行当 8 局报 se，按种子去重后是 5 局。

#### 8.4.1 功效分层：发现信号不等于证明无效

发现门用于保留值得复测的信号，晋级门用于决定替换。发现门记录配对效应、置信区间、触发率、动作变化率、尾部和硬失败；可标 `POSITIVE_LOW_POWER_SIGNAL`、`INCONCLUSIVE_LOW_POWER`、`NEGATIVE_SIGNAL` 或 `UNMEASURED`，均不授权上传。

预算取决于当前比较的方差、目标效应、显著性和功效，而非通用的局数。试运行、追加规则和最大预算须事先登记，不得看完结果再选择有利停止点；正式 holdout 不用于测功效或调阈值。低方差的父包 paired cash delta、触发状态效应、teacher advantage 和任务完成度可以用于发现，最终仍报告闭环 W/D/L。

仪器先做空控、正控、负控、动作差分和进程隔离；确认实际对手、seed/seat、哈希与轨迹 join。独立样本不足、未触发或全零差需要先检查分辨率和实现，不能直接写成无效；确定的负方向也不能自动归因于低功效。足够功效下的否定只覆盖预注册设计及效应门槛，不自动关闭整个算法家族。历史分辨率、仪器故障和量尺见[评估与基础设施路线](EXPERIMENT_HISTORY.md#route-foundation)。

### 8.5 实验结论的持久边界

本节只保留可跨实验复用的原则；实验数值、卡片决定、分支资产和时间窗从路线归档检索：

| 路线 | 历史入口 | 结论适用范围 |
|---|---|---|
| 计划生成与执行 | [规划路线](EXPERIMENT_HISTORY.md#route-planning) | 被测试的模板、编译器、任务链和执行器 |
| 余程选择与价值 | [选择器路线](EXPERIMENT_HISTORY.md#route-selector) | 具体候选集、分叉点、状态特征和数据 split |
| BC/RL/蒸馏 | [学习路线](EXPERIMENT_HISTORY.md#route-learning) | 具体训练协议、对手分布、网络与预算 |
| 市场与现金归因 | [市场路线](EXPERIMENT_HISTORY.md#route-market) | 交易表面、资金路径、时点与交互分布 |
| 开源代码与血缘 | [开源路线](EXPERIMENT_HISTORY.md#route-oss) | 已捕获源码、载荷和行为，不推定训练或排名因果 |
| 仪器与评估 | [基础设施路线](EXPERIMENT_HISTORY.md#route-foundation) | 该版本量尺、仪器正确性和分辨率 |

- **局部失败不是家族封闭**：模板执行失败、浅树/粗桶失败、固定尾段选项收益不足、小样本 PPO 不改善、某个 Transformer 超时，各自只约束测试过的实现。扩大结论必须有覆盖该声明范围的证据；不能把未测试架构写成永久无效。
- **选项与学习器分开验收**：固定集合的 hindsight ceiling 限制该集合上的 selector，不限制新增动作、分叉或直接策略。oracle 在有限样本上的估计还受采样误差与多重选择影响。空 context bucket、高 imitation fidelity 或低训练损失都不能提供反事实 gap。
- **执行闭环先于价值归因**：生产候选须同时满足动作、路径、库存、shed、维护、成熟、订单槽和清算约束。移动字符串误计为工作、遗漏前置 BUILD、教师动作在学生状态非法或对手加载失败，首先是实现/协议问题。修复前结果保留但不能混作修复后的证据。
- **相关性不授权动作**：公开动作差异、生产规模和里程碑只生成假设；没有反事实 outcome 的行为差异不是价值标签。分类误差不能证明完整 observation 不含信息；人工特征遗漏历史、任务队列或交互，也不能推出“增加样本无用”。
- **小正效应与晋级分开**：未达资金门槛的正现金信号可保留，不能写成已提高 W/D/L，也不能写成对 W/D/L 必定无效。局部维护层不要求每一步成为完整 challenger，但组合后的最终包仍须严格晋级。
- **现金必须闭合**：pin 引擎的 `终局现金 = 开局现金 + 成交收入 - 采购 - 雇工 - 买地` 应逐局零残差。订单行与真实成交分开，买卖/收获按引擎实际结算记录；平均比率和总额比率回答不同问题。分项抵消时不能拿“占净差比例”代替因果解释。
- **缓存行要记录"这次跑的是哪个 callable"，否则那条边只能算不可核验**：配对门与天梯把每局结果写进缓存，而一个载荷里
  `module.agent` 与"平台最后绑定的可调用体"可以是两个不同函数（09-28 审计：366 个载荷里 **88 个不同**）。0ac2369 起缓存行带
  `entry` 字段；现查 69,743 行里**只有 4,104 行（5.9%）带该字段**（全部与审计的位置入口一致，0 行不一致），其余 65,391 行
  早于该提交 ⇒ **不可核验**，其中 **29,226 行（44.7%）** 的一侧是已知会不同的载荷。
  ⇒ 三条纪律：一，引用旧边要带"入口未核验"边界，但**不得据此断言它错**（§4.42 那批是靠改写 staged 载荷定入口的，
  正确性由预注册步骤担保、不由缓存行担保）；二，**新旧行不得混进同一次比较**（同一三角形里混用已经产生过一条 +664→+255 的错判）；
  三，要复用旧边就得先在新带次重跑。数据：`src/agent/experiments/results/ladder-entry-coverage/entry_coverage.json`（路线第 30 条）。
- **恒等式能证明"没有漏项"，不能证明"差在哪一侧"**：把两席位的卖出所得与五项采购付出各自读出来之后，`现金差 = 卖入差 − 付出差` 在 **367 个录制席位对上逐场残差精确 0.0**（129 场榜上前 10 对场外 ＋ 175 场我方局 ＋ 63 场含前 10 互打），所以卖出、`BUY_SEED/BUY_PRODUCT/BUY_ANIMAL/BUY_LAND/HIRE` 就是全部现金流，没有漏项。但**同一批局里三侧的精度差 5 倍**：现金差 se 517-695，而卖入差与付出差各自 se 1,600-2,843（两者按局强负相关，所以合并后才变紧）。⇒ 凡引用"差在买侧还是卖侧"必须连该侧自己的 se 一起写，**不得用现金差的精度为单侧背书**；符号本身还会随池翻转：顶端档"少付 5,032 而卖入持平"，我方档"少付 2,050 且少卖 2,818"。数据与逐笔：路线第 27 条 `src/agent/experiments/results/top-tier-cash-decomposition/decomposition_aggregate_*.json`。
- **按席位取数必须显式给出席位对**：`tools/recorded_episode_ledger.py` 的 `margin_split`／`result["margin_split"]` 是按"哪一席是我方"猜出来的锚点算的（第三方局默认 0 号），所以任何"某一档席位相对另一档"的量都要自己构造 `(field, tier)` 再调 `margin_split(field_ledger, tier_ledger)`。这条不是纸面警告：本仓第一次跑同局分解时就是复用了默认锚点，报出的"收入差 +2,941／EGG +4,472／WHEAT −9,210"三个数在正确锚定下变成 **−12,385** 等值，已全部作废（`RESEARCH §4.44` 第 7 条第四项）。同族缺陷的第四次复发自证见 §8.5 的入口口径条。
- **同一件商品的"每件均值"有两个分母，必须先说分母**：番茄在我方 175 场里只有 28 场出现过该商品的成交，于是"每件 −8,543 金币/场（分母＝出现场数）"与"−1,367 金币/场（分母＝全部场）"同时为真，相差 6.3 倍。聚合器已经输出逐件的 `n`，任何引用要带上它；跨车道相加前还要把它们化到同一分母。
- **库存不免费，提前放货是换价不是多卖**：固定磁带的 SELL 行按“请求粮仓现有量”成交，一种产品整季的离仓件数由产量决定；把持货提前放出不增加成交件数，只改这些件数的成交价。又因为共享池逐件计价、每个订单索引后刷新价格，一次提前供给会改写整季其它产品的成交价。所以“滞留存货/未卖出的持货”类上界必须写成换价上界并显式扣除跨产品重新计价，否则同一批件数被算两次；归因时必须先看每种产品成交件数是否真的变了。卡片与逐产品数据：`CARD-ENDGAME-CLIP-RELEASE-20260921`，`src/agent/experiments/results/endgame_clip_release_20260921/`。
- **配对金币差额不是距离，不能相加**：`A−B`、`B−C` 推不出 `A−C`。同一带次、同一批 seed 的配对残差 `(a−b)+(b−c)−(a−c)` 在本池量到 **−660 金币/簇（se 41，16 个标准误）** 与 **−299（se 41，7.2 个）**；973 个三边同带次的三角形里 **335 个（34.4%）在 2 个标准误外违例，违例中位幅度 3,101 金币/簇**。恒等分解显示原因：残差等于三个"该字节自己的末拍现金随对手变化"之和（逐簇精确成立），最大一项是某字节换一个对手少赚 673（se 38）——**配对差额度量的是共享市场里的生态位重叠，不是无条件强弱**。因此：任何"槽位/晋级表"只能引用**候选与被替代者之间的直读边**，禁止跨配对拼接。同一条边在 16 簇带上还带几百金币的**带次偏差**（同边 16 簇读 −416.5、513 簇读 −17.0，差 3.25 个合并标准误），故 `>500` 分辨率地板与 `+700` 资金线只允许用在 ≥64 簇的比较上。卡片与逐边数据：`CARD-EDGE-ADDITIVITY-CHECK-20260928`，`src/agent/experiments/results/edge-additivity-check/`。
- **叠加层要证明加载器真的调用了它**：`kaggle_environments` 用 exec 命名空间里“最后插入的可调用对象”作为 agent，而 dict 键保持首次插入位置，于是“先 `_BASE = agent` 捕获父包、再重绑 `agent`”的写法会静默地跑父包——不报错、动作逐位相同、配对差恰为 0。防御有三条：层的包装函数用父包没用过的名字，基函数放进非可调用容器（列表/字典），并在读任何金币前断言层留下过可观测记号。加载器口径必须与被测路径一致：按文件路径装载走“最后可调用”规则，`tools/isolated_file_agent.py` 走名称查 `agent` 规则。**同一规则的镜像也伤过离线测量**：天梯曾按名字取 `module.agent`，而线上跑的是最后一个可调用体，于是某些包的"边"量的是线上根本不会跑的那个函数（订正一例：某条 513 簇过门边 +664 在正确入口下降为 +255＝未分辨，另一例只差 0.3 个标准误＝不变）。两条可复用判据：一，**"名字入口"与"位置入口"必须逐载荷比较，并用同种子两入口各跑一局的现金差定量**——委托壳（wrapper 直接 `return agent(...)`）等价、独立实现不等价，不能凭包名假设；二，**修好入口后，历史缓存行与新行不可混用于同一次比较**，凡引用旧行必须标注其入口口径。数据：`src/agent/experiments/results/edge-additivity-check/v53_entry_defect_correction.json`。
- **公开代码的能力上限由"谁公开"决定，不由我们的扫描力度决定**：本赛榜头基本不公开——2026-09-28 把榜与 Code 页穷举 join（三排序各翻到底、`reached_end` 全 true，608 条内核／251 作者）量到**前 50 名里只有 1 个发布者**（第 34 名），名次最高的发布者远低于榜首，而我们反复挖矿的 `ahmedberatozer` 当时第 284、我方开源基座的作者第 1109。外部还独立量到**公开的包不等于在场的包**：某作者当天第 90 名，其公开包对参照 agent 192 局 0 胜；把公开代码逐拍重放对作者自己的录像，719 拍里 697 拍不同、拍 0 即分歧。⇒ **"再扫一批公开件就能找到夺冠的包"这条推理前提不成立**；扫描结论必须同时报覆盖面（页数／去重条数／是否穷举）与"取码入库"覆盖（registry 覆盖到多少个发布者），两者都不是"扫过了"。同名作者的**新版本**仍要按内容哈希入库并逐边重测，公开≠在场不代表公开件一定弱。**【2026-09-28T23:56Z 操作者补充】那第 34 名 `aurax7` 的高名次来自组队，不是这份代码单独打出来的** ⇒ "公开发代码里名次最高的那批"连当"值得测的理由"都不成立；值得测的理由只剩一个：字节早已在库里却从未有功效地量过（`docs/RESEARCH.md` §4.38 已就地更正）。这条同时是上面那句"能力上限由谁公开决定"的加强版：不仅公开者少，公开者里的名次还可能是组队给的。
- **劳动与上界须带假设**：固定访问集的路径下界不约束重排生产任务、跨工人协作或重选目标；局部 walking census 不证明不存在可回收劳力。可复用现金和动作跨期必须守恒，不能每回合重复花掉同一预算来制造上界。
- **回放先对齐再拟合**：pin runner 的第 `i` 条记录包含该动作执行后的状态，行为样本须核验 `observation[i-1] -> action[i]` 的对齐；不能把结果当输入。缺字段、读不到位置或解码不一致须显式失败，不可当作引擎拒绝。
- **去污按轨迹与簇执行**：同一 episode 的两队或相邻状态不得跨 train/validation/holdout；同 seed 双座位按簇统计。state generator、teacher、对手和外部来源时间均需登记，审计失败或 provenance 不全的外部证据不可引用。
- **仓库与提交分清**：根 `main.py`、冻结提交 artifact、实验 worktree 和遗留 `src/agent/` 是不同对象。引用模块前核对实际归档依赖；未合并工具只算待迁移资产。旧 winner、旧考官与旧门禁不自动继承到新父包或引擎版本。

## 附录 B：Capability 校准

模型只消费与环境版本和源码哈希绑定的 capability profile。

### B.1 P0 Gates

1. `CAP_ANIMAL_ECONOMY`：验证正式 wheel 与 upstream 固定语义一致：`per_event_base=1`、fed+cared 日 bank `+1`、下一次 fed 产出整笔兑现、`max_held` 截断、存活动物日终刷新一个不累积的 fertilizer，且 fertilizer 可收集/出售。不再搜索旧 2×2×2 假设矩阵。
2. `CAP_ACTION_SCHEMA`：默认输出 `farmer/hands/market` 三键；测试省略 `hands`、长度不匹配、索引映射和非法子动作的错误范围。
3. `CAP_SELL_SOURCE`：验证 `SELL` 只从 shed 逐单位取货，背包不可直接出售；shed 不足时该订单停止。
4. `CAP_UNIT_INVENTORY_CAP`：确认当前 wheel 的单位背包无容量检查；版本变化时重新核验。运输成本仍由搬运距离、shed 入口与日终溢出决定。
5. `CAP_HIRE_TIMING`：`HIRE` 生效回合和跨回合动作数。
6. `CAP_SHED_ACCESS_CONCURRENCY`：shed 坐标及同格多单位并发仓储动作的冲突定序。
7. `CAP_PLANT_ATOMICITY`：并发 `PLANT` 种子不足时的失败范围。
8. `CAP_ONGOING_FERT_CAP`：验证 ongoing 生命周期按计划事件计数，fertilizer 只改变当次 `yield_units`，不增加计划事件数。
9. `CAP_BUY_USE_ORDER`：同回合买入结果能否被单位动作使用；默认按结算顺序视为不可用。
10. `CAP_FEED_COST`：验证 `FEED` 从执行单位背包消耗 1 wheat；shed 中的 wheat 必须先 `PICKUP`。
11. `CAP_HARVEST_GRANULARITY`：验证一次 `HARVEST` 取走当前全部 `yield_units`，覆盖一次性作物、ongoing 作物及动物。

`CAP_ACTION_SCHEMA`、`CAP_SELL_SOURCE`、`CAP_HIRE_TIMING`、`CAP_SHED_ACCESS_CONCURRENCY`、`CAP_PLANT_ATOMICITY`、`CAP_BUY_USE_ORDER` 和 `CAP_UNIT_INVENTORY_CAP` 阻塞完整纯作物 L1；`CAP_ONGOING_FERT_CAP` 阻塞 ongoing-fertilizer；`CAP_ANIMAL_ECONOMY`、`CAP_FEED_COST` 和 `CAP_HARVEST_GRANULARITY` 共同阻塞动物核心。

若 `CAP_ONGOING_FERT_CAP` 证明 `max_yield=4` 按计划事件计数，则按 base price、忽略市场冲击和额外动作：

| 作物 | 计划产出日 | Fertilizer | 增量 | 单周期 base 净收入 |
|---|---|---:|---:|---:|
| Tomato | 8/9/10/11 | 1 | +3 | 190 → 270 |
| Strawberry | 10/12/14/16 | 2 | +4 | 380 → 660 |

若按累计单位计数，上表失效。

### B.2 P1/P2 Gates

P1（每条须**显式指派到测试层**，否则等同未覆盖）：

| # | Gate | 内容 | 指派层 | 守护测试 |
|---|---|---|---|---|
| 1 | `CAP_TOWN_BOUNDARY` | Market/Town 顺序、订单交错；**1.32.6 起 town center 为恒定速率，1.32.4 的 day10/day20 阶跃已随 `TOWN_CENTER_DEMAND_SCHEDULE` 删除**，改验「有放回解锁 → `unlocked_shops` 多重集」与 `center_interval=24` | T1 + T2 | `tests/t1_capability/test_cap_town_boundary.py`；`tests/t2_ledger/test_absorption.py` |
| 2 | `CAP_OPP_FLOW_IDENTIFIABILITY` | 己方连续零市场交易，用公开生产、town 消费、市场库存与余额变化测对手净流量残差；价格触底改以余额方程为主。只标定区间宽度，不要求唯一买卖分解 | T2 | `tests/t2_ledger/test_opponent_flow.py`；`tools/calibrate_opp.py`（B.4 实测） |
| 3 | 作物生产次数、未 harvest 衰减、fertilizer 生效边界 | 一次性作物的 WATER 窗口 `[⌈max_yield_day/2⌉, max_yield_day]` 与 max_yield 截断；ongoing 作物的计划事件耗尽；fertilizer 三日窗口且**须当日浇水**方生效；连续 2 日未浇水成 WEED；过 `max_lifespan_step` 后每 2 步掉 1 单位直至 WEED | T1 | `tests/t1_capability/test_crop_lifecycle.py`（10 项，含引擎哈希门；5 个引擎变异全部被捕获） |
| 4 | 价格为 1 时的库存更新、Top-10 截断、异构订单交错 | `price<=1` 的 SELL 不回吐市场库存；`INV-002` 按 `MAX_MARKET_ORDERS=10` 截断且**丢尾不丢头**；异构订单按 `_process_market` 逐 index 交错 | T0 + T2 | `tests/t0_contract/test_schema.py`（`INV-002` 4 项）；`tests/t2_ledger/test_opponent_flow.py`（价格触底致盲卖方） |

第 3 条为本轮新增（此前无任何测试触及作物衰减/施肥边界，属真实缺口而非登记遗漏）。第 4 条的 Top-10 截断此前只有一条 `len(market) <= 10` 的**空断言**（输入仅 2 单，恒真），已替换为真实截断/优先级/计数断言。

P2：

- Notebook artifact 与 CLI submission 的一致性；
- 页面文档、PyPI wheel、仓库 master 和线上 replay 的版本差异。

### B.3 结果表

历史 PyPI wheel 1.32.6 / `fb9215c5...2bcf` 保留用于旧提交复现。当前仓库合同绑定线上 replay 已观察的 1.32.7：wheel SHA-256 `2a1bb862...c4c8f`，源码 SHA-256 `bc8a5487...e653e`。两版源码逐字节差分只包含三种产品的稀缺侧 hinge 参数、`HINGE_GAIN=8`、以及 `_shape` 接收 `T`；升级后的 seed 26000 双 PASS 微测跑满 719 step 并 DONE。`version_specific` 结论必须绑定具体版本/hash，不能跨版本继承。

**1.32.4 → 1.32.6 的引擎增量**（`compare fa8a021e...1fa13d78`，仅 2 个 commit 触及 `kaggriculture.py`，共 +56/−46 行）：

1. `0528e46c`（#1392，2026-08-06）**允许从 LOCKED 的 shed 访问格执行 shed 动作** —— DROP/PLACE 的 shed 分支被移到 `tile == "LOCKED"` 卫语句（行 401）之前。
2. `1fa13d78`（#1394，2026-08-07）**town 再平衡** —— ①删除 `TOWN_CENTER_DEMAND_SCHEDULE` 爬坡，town center 改为**恒定** 1/product/event；②`kaggriculture.json` 的 `townCenterSellInterval` 默认值 **12 → 24**（配合 `turnsPerDay=24`，即由每日 2 次降为每日 1 次）；③shops 改为**有放回抽取**（`unlocked_shops` 是多重集，重复解锁正常，上限 `MAX_SHOP_INSTANCES=8`），单品类店铺仍 ×2。

②是本轮唯一的**经济量级**变化：town center 日吸收减半且不再随天数爬坡。实测健康局 seed0 reward 由 5241.0 降为 5135.0（−106，−2.0%，纯引擎侧差异，见 `tests/t6_stress/test_degrade.py`）。`constants.py:TOWN_CENTER_SELL_INTERVAL` 与 `ledger/absorption.py` 已按此重建（§3.4）。

下表 13 行已于 2026-08-10 逐条对新哈希重新核对源码位置（1.32.4 时代的行号已全部失效并修正；`caps.json` 中原有的 `SELL-handler?` / `hire-handler?` / `blueprint §5 L132` 三个占位符已替换为实测行号）。

| 环境版本 | 源码哈希 | Capability | 源码位置/结论 | 最小动作序列/seed | 实测 | 状态 | 日期 |
|---|---|---|---|---|---|---|---|
| 1.32.6 | `fb9215c5...2bcf` | `CAP_ACTION_SCHEMA` | `kaggriculture.py:901–905`：非 dict action → `{}`（PASS）；非 list hands → `[]`；三键 schema 缺省可安全退化；hands 长度不匹配仍须单独负例测试 | 环境创建 + 720 回合冒烟 | 合法 schema 可用，整局 DONE；非法边界未宣称已验证 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_SELL_SOURCE` | `kaggriculture.py:640–647`：`_commit_unit` 的 SELL 分支只扣 `private["shed"]`，不读单位背包；shed 不足返回 False 并终止该订单剩余量；`price<=1` 的卖出不回吐市场库存 | 源码分支 + 环境冒烟 | 与文档一致 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_HIRE_TIMING` | `kaggriculture.py:559–564,689–698,520–528`：HIRE 是市场阶段的原子单，在本回合单位阶段之后执行，故新 hand 下一回合才可行动；`cost = farmHandCostMult * _fib(hires_today)`；`hands`/`hires_today` 于 `_end_of_day` 清除 | 源码执行顺序 | 与文档一致 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_SHED_ACCESS_CONCURRENCY` | `kaggriculture.py:119–127,330–344,364–396,401,520–528`：四个访问点共享无互斥，`_spawn_hand` 仅按占用数与 NWSE 次序破平；单位动作按 farmer→hands 顺序执行。**1.32.6 变更**：DROP/PLACE 的 shed 路径已移到 `tile == "LOCKED"` 卫语句之前，故 LOCKED 访问格亦可存取 shed；PLACE 仍按 `shedCapacity` 余量截断 | 源码执行顺序 + 差分（`0528e46c`） | 同格不构成互斥锁；LOCKED 访问格可用 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_PLANT_ATOMICITY` | `kaggriculture.py:907–925`：先跨 farmer+hands 汇总同作物 PLANT 需求，超过现有 seeds 时该作物本回合全部 PLANT 转 PASS | 源码执行顺序 | 全组原子失败 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_BUY_USE_ORDER` | `kaggriculture.py:922–928`：单位动作（922–926）先于 `_process_market`（928）；同回合买入 seed/product/animal 不能被该回合单位动作使用 | 源码执行顺序 | 不可同回合买后即用 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_UNIT_INVENTORY_CAP` | `kaggriculture.py:279–297,649–673`：`_farmer_inventory`/`_inv_add` 为无容量检查的普通 dict；仅 shed 在 `_commit_unit` 受 100 限制 | 源码分支 | 当前版本无单位背包上限 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_ONGOING_FERT_CAP` | `kaggriculture.py:773–789`：按计划事件计数（`production_count > max_yield` 即跳过）；施肥且当日浇水时该次 +2，否则 +1；总 `yield_units` 截至 max_yield | 源码日终刷新 | 与正文模型一致 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_ANIMAL_ECONOMY` | `kaggriculture.py:808–820`：base=1；fed+cared 日 bank +1；fed 的计划产出兑现 bank；max_held 截断；fertilizer 每日刷新不累积 | 源码日终刷新 | 与 §3.5 固定语义一致 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_FEED_COST` | `kaggriculture.py:492–499`：经 `_inv_take` 从执行单位背包扣 1 wheat；shed wheat 需先 PICKUP；当日已喂则 no-op | 源码分支 | 每次有效 FEED 消耗 1 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_HARVEST_GRANULARITY` | `kaggriculture.py:433–460`：一次转移当前全部 yield_units 并清零；一次性作物随后移除；动物分支同构 | 源码分支 | 作物/动物均全收 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_TOWN_BOUNDARY` | `kaggriculture.py:715–736,847–878`：town consume 读 `town.unlocked_shops`（**多重集**）；center 每 `townCenterSellInterval`(**24**) 回合**恒定**移除 1/product（1.32.4 的 `TOWN_CENTER_DEMAND_SCHEDULE` 爬坡已删除）；shops 每 `townShopSellInterval`(4) 回合消费、单品类 ×2；每 `townShopUnlockInterval`(3) 天**有放回**解锁 1 个实例、上限 `MAX_SHOP_INSTANCES`(8)，故重复正常、不保证品类齐全；`TOWN_CENTER_PRODUCTS` 排除 FERTILIZER | 源码分支 + 差分（`1fa13d78`）+ E4 网格搜索 | 与重建后的 §3.4 一致；吸收行已按 `center_interval=24` 重建 | `version_specific` | 2026-08-10 |
| 1.32.6 | `fb9215c5...2bcf` | `CAP_OPP_FLOW_IDENTIFIABILITY` | `kaggriculture.py:observation-schema + tools/calibrate_opp.py`：公开 obs（money/tiles/market）界定对手净流量；宽度在冻结 replay 上标定；价格触底时余额方程为主；同回合 BUY+SELL 公开信息下可证不可辨识 | `tools/calibrate_opp.py` 标定（4 seeds × 719 transitions × 2 products） | 上界可行、非唯一分解；实测见 B.4（E6） | `version_specific` | 2026-08-10 |
| 1.32.7 | `bc8a5487...e653e` | `CAP_DAILY_DESPAWN` | `kaggriculture.py:843–857,860–882`：日终 `_drop_inventories_to_shed` 后把 `farm["farmer"]` 复位到出生点、`farm["hands"] = []`、`hires_today = 0`、`private["inventories"] = [{}]` ⇒ 雇工按日解散、全员回仓、随身库存清空。因此跨天的背包接力不可能成立；磁带在每天第一步发出的手位动作打在已解散的队伍上，是静默 no-op （雇来当回合不能同时行动，见 `CAP_HIRE_TIMING`） | 13 条磁带逐日观测：每天第一步前后单位数从 12 变 1，下一帧变 10/12 | 与源码一致 | `version_specific` | 2026-09-19 |

### B.4 实验结果的证据边界

E4/E5/E6 的日期型结果表从[基础设施路线](EXPERIMENT_HISTORY.md#route-foundation)和[规划路线](EXPERIMENT_HISTORY.md#route-planning)检索。B.3 只登记 capability 的源码级结论；当前实验状态、预注册、指标与决策由 `RESEARCH.md` 和对应 JSON 证据负责。历史结果不得因为仍出现在附录或旧提交中而获得生产授权。

## 附录 C：评测与实施边界

评测统计、测试层、性能门、release gate、latest-2 和提交操作分别由 `TESTING.md`、`SUBMIT_CHECKLIST.md`、`BLUEPRINT.md` 与 `AGENTS.md` 维护，本附录不再复制动态流程。

建模层只保留三个统计原则：

1. 候选与 control 必须使用同 seed、双座位的配对 cluster；己方余额不等于 W/D/L。
2. 样本量与门槛应由预注册效应尺度、方差和风险容忍度决定；不得把固定局数或裸 min 当作通用真理。
3. 子问题通过自己的 oracle/指标后，生产消费者仍须通过 `PROBLEM_MAP.md` 的 `EVAL-01` 闭环门禁。
## 附录 D：可选研究方向

核心方法与学习合同见 §2 和 `PROBLEM_MAP.md`；本附录只说明可组合的数学工具与开源设计模式，不选择当前研究卡。

| 工具 | 适用输出 | 验证边界 |
|---|---|---|
| BFS、matching、DP、CP-SAT/MILP | 路径、分配、局部调度、离线计划 | exact oracle 只覆盖明确建模的子问题；完整计划仍经引擎执行 |
| 规则、CART/GBDT、神经 value/policy | 预测、ranking、动作或 residual | 目标、覆盖、独立误差和闭环结果分别验收 |
| BC/DAgger、actor-critic、离线 RL | 行为初始化、序贯改进、策略压缩 | 教师合法性、student-state shift、信用分配、行为覆盖与奖励错位 |
| EM/HMM、区间滤波 | 对手供给或阶段 belief | 可辨识性、预测校准、时间漂移；潜变量不自动等于真实策略类型 |
| 离线搜索、PSRO/league | 候选计划、鲁棒策略池 | 固定预算和对手协议，不声称求得完整 POSG Nash equilibrium |
| 松弛与对偶、Stackelberg/MPEC | 影子价值、局部交互假设 | 凸化或简化条件不适用于原问题时，不能外推最优性 |

训练方法不决定提交形态。规划结果可编成磁带，树和网络可导出为固定推理器，学习策略可与约束、规则或局部恢复层组合。所有线上消费者都受同一禁止在线搜索/训练和运行预算约束。预算结论来自实际采样器及导出包，不从某次单机时耗或预设的总训练步数推出方法族不可行。

**Ledger/P&L 联合边界**：解析账本可证明局部可行性、价格前缀和部分上界，但未完整表达 wheat feed 机会成本、动物存量/产出、劳动力与路线、shed overflow/starvation、融资链及 market timing 的模型，不能形成可靠的联合择优分数。Replay P&L 遗漏关键耦合项时也只能诊断。`LEDGER-FEAS` 的 `score_candidate` 不直接授权 ranking 或 promotion；局部精确子模型须写清范围，最终策略比较仍由 pinned engine 与独立闭环门给出。

### D.1 Mechanistic Imitation 与离线计划编译

replay 的里程碑、阶段与长前缀可提出 option 假设，不能证明存在公共最优脚本。离线编译器可以用 CP-SAT/MILP/DP 或引擎搜索联合考虑资金、土地、动物、作物、雇工、市场窗口与执行容量，输出附前置条件、来源和 fallback 的计划；其目标和预算由卡片预注册。

阶段状态机、宏任务表和 Hungarian 分配是这一方法的候选部署结构，不是全仓库的必选架构。固定录制磁带、计划执行器和 closed-loop controller 需各自验证偏离轨迹后的行为。某个模板或 plan-to-tape 编译器失败，不能关闭整个规划家族；曾有的开局/阶段限定只能在其卡片范围内解释。历史见[规划路线](EXPERIMENT_HISTORY.md#route-planning)。

### D.2 结构化机器学习与潜变量估计

结构化状态可输入树、MLP、序列模型或混合控制器。value/ranking、未来供给、合法任务、宏动作与完整策略是不同任务，不能全部用动作分类准确率验收。行为回报可用于策略下的状态价值估计，但不是另一候选动作的反事实价值；teacher value、TD target 和 observed terminal outcome 必须保留各自语义。

可选输入包括 day/hour、现金、土地、crew、动物、作物 cohort、shed、市场状态、公开对手生产和历史摘要；库存/阶段区间是候选表示，不要求直接复用旧 `opponent_tracker`。完整环境信息只可供声明的训练期 oracle/critic，导出 actor 不得依赖它。

现金恒等式适合核验奖励；机制约束可作 action mask、辅助 loss 或合法任务生成器；经验证的局部模型可提供 rollout/representation 辅助。但现金闭合不证明模拟器等价，surrogate 上改进也不保证引擎上改进。深度、表格与规则基线应按数据覆盖、任务误差和完整计算预算比较；无需先假定原子策略必然失败或复杂模型必然胜出。历史见[学习路线](EXPERIMENT_HISTORY.md#route-learning)与[选择器路线](EXPERIMENT_HISTORY.md#route-selector)。

### D.3 公开 ML route selector：把学习问题压到少量 option ranking

在 `2026-09-18T07:12:32.966907+00:00` 捕获的 `mzcao7/kaggriculture-2476-8-peak-lightgbm-xgboost` notebook 入口及其来源命令、文件哈希见 [capture record](../replay_catalog/references/oss-captures-2026-09-18-latest.json)。该记录的 `lineage_status=UNCLASSIFIED_PENDING_DEDUP`；不能据旧叙述把整个 Dataset 资产已审计当作事实。

可供研究的结构是：冻结候选余程，以合法观测提取特征，用导出的树/小模型选择，并保留父策略 continuation。具体树、特征数、候选条数和完整依赖须以实际资产审计为准；只有入口不能证明 Dataset 内部实现。作者关于 `paired counterfactual training`、交叉验证或 peak 的陈述属于作者主张，不能当作已取得训练集、已复现实验或当前强度证据。

这类形态说明训练库与提交推理库可以分离，不规定下一张卡必须使用 route selector。候选集质量、value 泛化和闭环改进是三个不同的门；完整历史见[开源路线](EXPERIMENT_HISTORY.md#route-oss)。

### D.3a 公开 BC/PPO 烧录范式：训练与提交分离

`hesoponyo/pure-rl-agent-bc-ppo-self-play` 在本地保留了压缩权重与纯 Python 推理源码；静态文件可以核验实体编码、网络 forward、mask、解码和 fallback 等部署结构。文件头声称 `BC + PPO self-play`，但源码形态不能证明训练曲线、实际对手池、PPO 增益或排名因果，也不能据此推断顶尖队伍普遍采用 RL。

历史 [partial capture index](../replay_catalog/references/oss-captures-2026-09-16-late.json) 的索引时间为 `2026-09-16T14:12:37.8106750Z`；该来源行只有文件 mtime 与哈希，缺独立的 `captured_at` 和精确 `source`，因此该行外部捕获证据为**不可引用**。本地已哈希源码的结构审计与补全外部 provenance 是不同工作；在来源修复前不能将它登记为完整可复用训练资产。

可迁移的通用设计是离线训练、导出固定权重、在线仅推理。实际采用仍需来源审计、输入和 memory schema、动作粒度、mask、logits/动作等价、fallback、p99/overage 与未见对手闭环验证；某个导出网络耗时超限只约束该实现。历史见[学习路线](EXPERIMENT_HISTORY.md#route-learning)与[开源路线](EXPERIMENT_HISTORY.md#route-oss)。

### D.4 支配证书（dominance certificate）：把"敢改"建立在校验上

局部精确模型可以在接受计划改动前检查物理守恒与交付前缀，例如无 shed overflow、每个 worker 的实际入库前缀不退化、已售量不退化；观测偏离模型时放弃计划并返回已验证 fallback。证书必须给出可检查的 witness、完整假设和拒绝条件。

若模型只覆盖自身单位、衰变和 SELL 库存，就必须声明不模拟共享价格。物理交付不退化不等于现金或胜率不退化：改动交易时间、市场库存或对手反应仍可能改变收益。证书可以过滤危险改动，闭环强弱仍由 `EVAL-01` 判定，不能把局部守恒写成全策略 dominance。

Pipe-7 是历史设计参考，相关来源保存在 [partial capture index](../replay_catalog/references/oss-captures-2026-09-16-late.json)；索引时间 `2026-09-16T14:12:37.8106750Z`。该行只有 mtime、缺独立 `captured_at/source`，外部捕获证据同样**不可引用**；作者的代际搜索/训练自述也不由静态源码自动验证。代码血缘和已修复版本见[开源路线](EXPERIMENT_HISTORY.md#route-oss)，本节不据它推定主流方法或当前强度。

<a id="town-consumption-vs-revenue-ceiling"></a>
## 城镇消费与收入上界的区别

保留历史锚点供旧链接定位；本节只维护边界，不保留未归档临时探针的数值结论。累计 town 消费刻画某条市场轨迹上的需求，不等于某一玩家可兑现收入上界：初始库存、逐件价格、双方供给、玩家购买、地板价出售、产能、维护、物流与资金共同决定现金。

将消费量乘 base price、局部均价或单个小块曲线不能证明全季上界；反过来，有限种子里的小消费量也不能关闭某种生产策略。完整上界须声明路径、对手、资源守恒及可实现性，并经 pin 引擎核验。临时脚本缺结果文件、版本/hash 与复算入口时，只能保留为 `UNREGISTERED_POSTHOC` 待审计观察，不授权候选。已归档的需求与价格标定见[市场路线](EXPERIMENT_HISTORY.md#route-market)。
