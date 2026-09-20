# Kaggriculture 建模方案

> 文档作者：OpenAI Codex（GPT-5）  
> 修订日期：2026-08-19

## 1. 文档职责

实现边界：当前 production 是 shop-router-0909：13 条 719 步动作磁带加杂草/卖单/终局薄修补。
King 的商店条件块与市场近邻匹配仍是冻结对照，不是生产热路径。
本文的日级规划、账本消费者和 Hungarian 调度是旧实现或研究模型，不能据此描述 0909。
`oracle` 专指有明确正确性判据或最优性依据的参考实现；固定资源目标、启发式估值
和普通规则不称 oracle。历史实验中的名称只标识当时实现，不证明其最优性。

本文是多模型机制库：定义 Kaggriculture 的状态、经济机制、约束、对手不确定性、可用数学表达和证据边界，回答“系统如何运作、某种模型何时适用”。它不承诺由一个统一运筹模型生成 production，也不维护当前研究任务；可执行子问题合同见 `PROBLEM_MAP.md`，当前卡片见 `RESEARCH.md`，工程接口见 `BLUEPRINT.md`。机制真源是 [COMPETITION_OVERVIEW.md](COMPETITION_OVERVIEW.md)。

所有经济数值必须与环境版本、源码哈希及 capability 结果一起版本化。未解决的机制不得折算成无条件单点 ROI。

比赛可以同时表达为 POSG、资源约束调度、共享库存博弈、图算法、潜变量估计和监督式 value/ranking 问题。形式化不等于可求解：每种模型必须声明状态压缩、不可观测量、**预算等级**、可验证输出和失效边界；无法与引擎微场景或数据指标对齐的公式只保留为假设生成器。

计算预算分两级，不得混用：

- `unbounded-offline`：寻找或编译 teacher、反事实引擎 rollout、日界 option 枚举、CP-SAT/MILP/DP/时间扩展网络、archetype 网格。不以比赛 `actTimeout`、整局 overage 或线上 RAM/磁盘上限作为模型停止条件。必须可断点、可复现、可审计；机器资源耗尽是工程故障，不是「教师不够强」的证明。
- `online-budget`：提交热路径与 `DISTILL-01` 学生。必须满足每回合时限与 overage；禁止整局 MCTS、在线拟合、跨 episode 写盘。

教师搜索先按 `unbounded-offline` 穷尽「如何打赢当前公开高分层的可执行对照」；只有出现独立 oracle gap 之后，才把该教师压进 `online-budget`。线上预算不得反向裁剪教师搜索空间。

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

在线不要求完整 belief。第一版以 §6 的库存—余额区间追踪器为主；在冷启动、价格地板或观测残差过大时才退化为低/中/高供给情景：

$$
\widehat Q^{\mathrm{opp}}_{r,t:t+H}
\in\{Q^{L}_{r},Q^{M}_{r},Q^{H}_{r}\}.
$$

### 2.2 决策变量

日级经济层决定：

- 作物、动物和 fertilizer 组合及 cohort；
- `BUY_LAND`、每日 hand 数、wheat make-or-buy；
- 预计生产、shed 峰值、销售批量和清算期限；
- 各产品对手供给情景下的风险暴露。

回合级执行层决定：

- farmer/hands 的移动、种植、浇水、施肥、收获和物流动作；
- 动物喂养、CARE、产物及 fertilizer 收集；
- 每回合至多 10 条市场订单及其优先级。

### 2.3 研究方法：机制约束的模仿学习

本仓库采用 **机制约束的模仿学习**，把顶尖 replay 的 top-down 观察与环境模型的
bottom-up 验证合成一条研究协议：

```text
Observe -> Infer -> Explain -> Synthesize -> Falsify
```

Top-down 用于快速发现重复出现的节奏、里程碑和条件分支，但观察到的相关性只生成候选，
不直接授权生产。Bottom-up 使用官方环境机制、版本化账本、容量与动作可行性分析解释候选，
并通过反事实实验主动证伪。只做前者容易逐字照抄黑盒动作，只做后者则容易在错误或过窄的
模型中缓慢优化；两者必须在同一证据链中闭环。

1. **Observe（观察事件）**：从顶尖与败局 replay 提取状态事件，而非只比较逐回合动作字符串。
   事件至少包括动物数里程碑、第一/第二块新地时点及购前现金、作物峰值和组合、每日 crew、
   集中销售起点、分品销售量与市场条件。`tools/phase_profile.py` 的阶段侧写和同日里程碑有向图
   是当前入口；报告窗口及相关系数只用于发现候选。
2. **Infer（推断阶段）**：由事件、变点和有向转移频次提出有限阶段或 option，并推断转移条件。
   `BOOTSTRAP / FERTILIZER_FINANCE / HERD_RAMP / LAND_1_EXPANSION /
   LAND_2_EXPANSION / STEADY_PRODUCTION / TERMINAL_LIQUIDATION` 是可修订的研究假设，
   不是固定 schema 或环境真实隐状态。
3. **Explain（机制解释）**：检查为什么是某日而非相邻日，以及回收期、现金储备、维护动作、
   animal/crop/shed 容量、产品吸收和对手供给能否共同支持该推断。无法由引擎、账本或可复现
   实验解释的规则标为 `empirical_hypothesis`，不得直接上线。
4. **Synthesize（策略合成）**：通过解释的候选先编译为 `unbounded-offline` 教师（计划编译器 + 引擎反事实），再蒸馏为三层 `online-budget` 控制器：阶段状态机 -> 每日目标与资本配额 -> 实时任务调度与 safety。每个 option 至少携带 `precondition`、`target`、`resource_reserve`、`task_bundle`、`termination`、`fallback` 和 `provenance`。顶尖 replay 只提供 option 网格与剪枝先验，不提供教师标签。agent 必须在杂草、对手和市场轨迹偏离 replay 时重新规划，而非播放固定脚本。
5. **Falsify（主动证伪）**：查找“败局触发却失败”和“胜局未触发反而更好”的反例；检查相同
   seed 双方换位、独立 seed cluster、冻结 incumbent/多样闭环对手/replay 压力输入，并区分胜率提升与
   仅绝对余额提升。生产晋级仍须满足 §8.4 的 paired gate；replay 只能提供校准和压力输入。

候选证据状态依次为 `observed -> inferred -> explained -> synthesized -> promoted`；任一步发现
反例均可标为 `falsified` 并退回修订，不允许跨级。每条记录还应保存适用时间口径、证据路径和
已知 `counterexamples`。具体 option、replay 事件和当前授权状态由 `RESEARCH.md` 管理，历史过程归档到 `EXPERIMENT_HISTORY.md`。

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

> **证据边界**：历史 E4 `param_grid` 只搜索过 `WHEAT`/`CARROT`；后来 production 已通过独立实验采用 MELON cap，因此“melon 从未进入策略”已经过时。但该 cap 不是完整生产—价格联合模型的解，静态 129.1/格·日也不能为它提供生产授权。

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

状态：Wheat 价格公式为 `ledger-derived`；`CAP_ANIMAL_ECONOMY` / `CAP_FEED_COST` / `CAP_HARVEST_GRANULARITY` 已在 pin 后 wheel 下 `version_specific`（哈希匹配即可消费），动物账本行已按实测口径重建为 `ledger-derived`（见 `ledger/animal.py`）。单 farmer goose 仍是负例；当前默认改为经公共高分回放验证的 `1 cow + 4 sheep` 瞬态启动 archetype，不能再用 goose 稳态 ROI 代表整个动物策略空间。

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

Fertilizer 是无 town 自然恢复、双方竞争的高价值价格池：线性曲线下前 100/200 单位平均售价约 90/80。它不严格零和，但先卖会永久占用高价区间；倾销到地板又可能让对手以 1 元回购。规划器必须将“抢卖、保价、施肥自用、对手低价回购”作为独立分支，而不是把 fertilizer 混入普通浅品。

#### 3.5.1 瞬态动物—fertilizer 启动现金流

稳态 ROI 不能解释高分开局。正式账本新增离散启动状态 (z_t=(B_t,H_t,A_t,S_t,I_t))，至少逐回合结算市场订单前缀、逐日结算 fertilizer 刷新和背包入 shed：

$$
B_{t+1}=B_t+R_t^{sell}-C_t^{hire}-C_t^{animal}-C_t^{seed}-C_t^{feed}-C_t^{land},
\qquad B_t\ge0.
$$

当前冻结 archetype 为：day 0 雇 4 hand，买 1 cow、4 sheep、5 wheat seed、5 melon seed 和 5 wheat product；建立 5 个 pasture，完成放置、首日 FEED/CARE，并种植/浇水 5 wheat 与 5 melon。每个存活动物在 day 0 日终刷新一个不可累积 fertilizer；day 1 收集 5 个并在日终入 shed；day 2 第一条市场订单出售 5 fertilizer，再用同一订单队列的后续前缀雇人和补 wheat。因而现金桥是：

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

离线网格或时间线中的 winner 只是在给定状态空间、情景和近似约束下的最优可行点，不是关于实战策略的定理。历史 E4 数值与关闭决定见 `EXPERIMENT_HISTORY.md §18.2` 和对应 result JSON。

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

## 5. 两时间尺度求解

### 5.1 日级经济规划

第一版不在线生成任意 \(x\)。离线只构造 5–10 个 archetype；每个 archetype 必须是数据结构和参数网格，而不是文字列表：

```text
ArchetypeSpec:
    id
    capability_requires
    param_grid
    max_instances
    persistent_commitments
    fallback_id

generate_candidates(state, caps, library) -> [ArchetypeInstance]
prune(cands, state, caps) -> feasible
score(cands, ledger, opp_intervals) -> ranked
select_or_switch(prev, ranked, events) -> active
```

第一版 library 可包含深品纯作物、goose + 自种 wheat、限量 cow/sheep、melon + 深品、fertilizer 抢卖和混合路线。每个 `param_grid` 必须离线离散化。`max_instances` 与经 profiling 确定的 `N_candidates_max` **只约束 ONLINE 热路径**：超限时按 capability、持久承诺和粗账本上界确定性裁剪，禁止在线展开笛卡尔积。`unbounded-offline` 教师编译不受 `N_candidates_max` 约束，但仍须把网格写成可复现的离散集合，并始终保留 production continuation 为候选。预注册切换事件至少包括：商店解锁、价格触底、shed>90、capability 翻转、mirror/自毁信号和终局清算窗。在线流程固定为：状态/能力裁剪不可行候选 → ledger 打分 → 选择最高 → 事件触发切换，不进行组合空间搜索。

工程默认先求“离线生成的对手无关生产排程 + 基于实际价格、库存和已解锁商店的轻量闭环修正”。两块农场的直接生产彼此独立，但共享市场使完全开环策略仍可能失效；因此不预设存在全局 opponent-agnostic optimum，也不在 E6 以前引入重型对手模型。只有冻结回放证明对手区间能改善候选选择时，才升级该层。

日级使用滚动评分而非热路径“真 MPC”。战略窗口默认 12–15 天，执行窗口 2–5 天；strawberry、cow 等超出窗口的资产作为 persistent commitment，并用可清算 terminal value 防止被短窗口系统性低估。第一版评分采用可直接实现的词典序：硬约束违反即拒绝；首先最大化显式情景权重下的 `win - loss`（draw 为 0），然后以状态相关尾部分位数破同分——预计领先看 q10，预计落后看 q75，接近持平看中位数；最后最小化 `shed` 峰值、浅品暴露、Error/fallback 与清算截止风险。情景权重、分位点和领先阈值都是版本化配置；没有校准概率时必须报告敏感性，不能把场景计数冒充真实 \(P(\mathrm{win})\)。候选 \(x\) 的抽象效用式仅作离线研究：

$$
\max_x\;\mathbb E[\widehat u_T(x,\omega)]
-\rho(s,b)\mathrm{Risk}(x)+\epsilon\Psi(x).
$$

\(\rho\) 同时依赖清算后的领先状态和产品的对手敏感度。当前双方余额公开，结合各自可清算价值形成 \(\widehat{\Delta\mu}_T\)。若场景差值可近似为正态，可使用：

$$
\widehat P(\mathrm{win})
=\Phi\left(\frac{\widehat{\Delta\mu}_T}{\widehat\sigma_T}\right)
$$

作为胜率代理，而不是分布无关的定理。\(\Phi\)、`Risk`、\(\rho\) 和 \(\Psi\) 不进入第一版在线热路径；它们只用于离线分析。对浅市场，风险情景还要覆盖对手提前卖出、异构订单列表和 town 恢复后卖出；官方同品同量订单逐单位并发处理，默认不存在传统先手优势，只有版本差异和异构列表再做校准。绝对现金流只进入现金可行性，不取代相对胜负目标。

规划器输出：目标产量、cohort、hand/土地决策、采购、销售配额、`min_cash_balance/cash_reserve`、资产最早购买时点、各资产 `latest_commitment_day`、shed 上界、任务 deadline 和对手情景标签。

### 5.2 市场否定与暴露管理

本节是 L3 capability，L1/L2 不实现战略性 deny。L2 可以按普通联产品账本及时出售 fertilizer、避免 shed 溢出并争取当前高价；只有“为压低对手清算价值而主动改变销售路径”的分支属于 L3。

Fertilizer 使用独立 deny 分支：比较当前高价区间的抢卖价值、继续持有/施肥价值，以及倾销后对手以低价 `BUY_PRODUCT` 回购的收益。无 town 自然恢复不等于应无条件砸盘。任何持有/分批方案还必须为后续 wheat、fertilizer 或动物买入保留 shed 容量；shed=100 时 `BUY_PRODUCT`/`BUY_ANIMAL` 会直接停止，不能把“未来可采购”当作可行分支。

浅市场库存既是资产也是可被攻击的暴露。规划器必须用同一 ledger 比较正常滴卖、持有/分批和主动倾销：

$$
\mathrm{deny}_r
=\mathbf 1\!\left[
\max_{a\in\mathcal A_{\mathrm{deny}}}\widehat U_T(a)
>
\max_{b\in\mathcal A_{\mathrm{normal}}}\widehat U_T(b)
\right].
$$

其中两边都计入己方成交收入、等待损失、未来价格路径、对手清算价值和订单交错。对手库存区间宽于预注册阈值时禁止 deny，只做己方峰值限制和滴卖。主动压价不是固定规则；反过来，己方浅品库存应持续限制峰值暴露，避免被对手低成本否定。

### 5.3 回合级调度

任务优先级为：有终局价值的生存 deadline → 衰减/溢出前 harvest → shed 周转 → yield bonus → 新生产。若 terminal-value 检查证明某作物或动物已不可能再产生可清算价值，则允许停止 `WATER/FEED/CARE`，把动作释放给 harvest、运输和销售；不得仅因进入最后几天就无条件放弃维护。

每日生成任务缓存；普通回合只执行、监测事件和局部修复。动物区采用 feeding tour，作物区采用分区路径。任何在线修复超时都返回 cached feasible action。

市场订单超过 10 条时，先合并兼容订单，再按不可逆损失、deadline、鲁棒边际价值和资金占用选择 Top-10，不机械截断。

## 6. 对手供给模型

该局在价格未触底时接近“公开生产 + 可反演净流量”，因此主模型是确定性区间账本，不是先验三档猜测。对非 buyable 产品，可按校准后的结算顺序反演：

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

追踪器使用显式状态机：冷启动前 `N_cold` 天保持宽区间；价格高于 1 且残差可解释时进入库存主导更新；价格等于 1 时停止从库存变化推断额外销售，改以余额方程和公开生产为主；残差再次收敛后才缩窄区间。只有这些模式仍无法约束时才退回低/中/高供给情景；粒子 belief 仅在区间长期过宽时考虑。追踪输出直接进入 §3.2 的价格路径、§5.1 风险和 §5.2 市场否定。

公开 Kaggle Code 与 leaderboard episode replay 可构建对手策略库，但不把公开分数等同于真实强度。策略库应同时包含官方 starter、行为多样的公开 agent、自有冻结版本和针对性压力测试 agent；按产品份额、扩地日、hand 曲线、wheat 自给率、town-tick 销售、浅品暴露、fertilizer 和清算时点聚类，选择代表策略而不是只取排行榜前几名。所有外部 agent 必须记录来源、许可、环境版本和代码哈希，并在本地统一配对 seed 与交换玩家编号。

### 6.4 交互层战略定位：赢面来自"读对手 + 元博弈"，而非仅"种得准"

文档前几节把重心放在"faithfully 建模经济"（生产账本、价格联立、吸收份额），这是**地基**——没有它，任何一个交互层策略都没有可剥削的产出，且自身会先崩。但本局的**计分内核是相对计分**：最终名次由 Bradley-Terry 配对胜率决定，决胜点是"在配对对局中比对手多赚"，不是"绝对收益最大化"。这带来一个文档需显式承认的目标错位：

> **绝对收益 ≠ 胜率。** 一个把自身绝对收益推到局部最优、却在共享市场里被对手反制/搭便车的策略，可能绝对分很高却在对局中落败。因此"补三层"（对手建模 / 市场冲击 / 锦标赛元控制）的方向正确，但它们必须服务于**配对胜率**，而不是服务绝对收益代理。

据此，交互层由三个**正交特性开关**组成（`src/agent/strategy.py` + `params/strategy.json`，与 degrade 阶梯正交；degrade 阶梯顺序由测试钉死，不可作为新层 rung）：

| 层 | 文件 | 作用 | 默认 | 关键护栏 |
|---|---|---|---|---|
| L3 对手流消费 | `opponent_flow_consumer.py` | 对手净买 WHEAT → 平移 WHEAT/MELON tile；对手倾销 → 持有我方 WHEAT 卖出（不与之共毁价格） | `false` | 仅在 `OpponentTracker.confidence()["WHEAT"]` 高于 `confidence_threshold` 时行动；弱/无读数为 no-op |
| L2 共享市场冲击 | `market_impact.py` | 共享盘过剩时收紧单品种卖出上限 | `false` | **仅当过剩由对手贡献时**才收紧（`shared - 我方 shed/背包`）；我方自身 harvest 必须继续卖以实现收益，否则是纯自损 |
| L4 锦标赛元控制 | `meta_controller.py` | 按资金领先/落后校准风险档位 | `false` | 需可观测 `opp_money`（来自公开 `observation.farms[1-p].money`）；无读数时退化为 neutral |

**护栏设计原则（来自配对门禁的实证教训）：** 这三个层在冻结池双门禁上**初版均回归**（naive 常开版 L2 mean−738/min−1007、L3 mean−656/min−910）。回归根因正是"对未知对手施加 blanket 启发式"——这正是 §6.4 开头"exploit vs 稳健"的张力。修正后改为**对手门控 / 置信门控**：

- L2 不再因"共享盘高"就限我方卖出，而是先扣掉我方自身贡献，只在**对手在倒货**时才限；
- L3 不再逢信号就平移 tile/持有卖出，而是先检查 `OpponentTracker` 的可逆库存信号是否 live、后验区间是否明显窄于先验宽度（`confidence()>=confidence_threshold`）；
- L4 只有在能观测到对手资金（领先/落后）时才可能进入 risk 档，否则恒 neutral。

**晋级纪律（BLUEPRINT §3 / AC-D）：** 每个 flag 默认 `false`。唯有在冻结池配对门禁上对**每一池对手**满足 mean **且** min 非回归、且无对局崩溃，才允许晋级；证据写入 `src/agent/experiments/results/`。初版双门禁证据见 `d_track_gate.json`：L2/L3 在 naive 版下未过门禁；改为对手/置信门控后重新评估（见同文件后续更新）。

**门禁目标错位的公开声明：** 当前 `tools/run_replay_pool.py` 双门禁优化的是"绝对收益 mean/min 非回归"，而真实赛事目标是配对胜率。两者正相关但不等价——某些提升胜率的操作（如针对性反制某类对手）可能不提升、甚至微降绝对收益。因此冻结池门禁只作为**回归屏**（确保不劣化），真正的晋级判据应是**实地胜率配对测试**（针对代表对手库跑 head-to-head 算 Bradley-Terry 胜率），受冻结池规模（仅 6 局）所限，它不足以单独作为胜率判据。文档与代码在此处对齐：晋级前必须以胜率为目标做一次代表性配对，而非仅看绝对收益。

> 注：现有代码对经济建模的覆盖（§3）已较扎实，且 `opponent_tracker` 已实现可逆库存信号（WHEAT/FERTILIZER），故"对手建模基本缺失"的说法对**代码**言过其实；真正缺失的是**文档对交互层战略地位的表述**与"绝对收益 vs 胜率"的目标对齐，本节即补此缺口。

## 7. 在线架构与接口

```text
observation
  -> state parser + calibrated capability profile
  -> economic ledger + opponent supply scenarios
  -> daily planner / cached plan
  -> task scheduler + local repair
  -> market Top-10 + safety layer
  -> schema-valid action
```

模块契约：

| 模块 | 输入 | 输出 |
|---|---|---|
| State parser | observation、环境版本 | 规范化公开/私有状态 |
| Economic ledger | 状态、候选产量、情景 | 可清算净收益曲线与硬约束违反项 |
| Opponent estimator | 公开农场、余额、市场变化 | 各产品供给/库存区间及异常时低中高 fallback |
| Daily planner | 账本、belief、缓存 | 目标、配额、deadline、可行计划 |
| Task scheduler | 计划、单位与地图 | farmer/hands 单位动作 |
| Market planner | 配额、库存、订单槽 | 排序后的至多 10 条订单 |
| Safety layer | capability profile、资源 | 合法动作或确定性 fallback |

正式限制为 `actTimeout=1` 秒、整局初始 `remainingOverageTime=60` 秒、约 1.6 vCPU；机制来源为 `COMPETITION_OVERVIEW.md` §9 observation 与 §10 configuration table，正式实现还必须在 B.3 记录 pin 后 `kaggriculture.json`/源码字段及哈希。日级重规划也必须以低于 1 秒的 profiling 软预算运行并随时返回当前可行解；60 秒 overage 是异常与尾局储备，不按 `60/30` 分摊为常规日预算。每回合从 observation 读取 `remainingOverageTime`，跌破预注册阈值时依次禁用重评分、局部搜索和非必要修复，只执行 cached plan/fallback。线上只使用查表、启发式 DP、滚动缓存和小型 anytime 修复；监控 p50/p95/p99/max、fallback 率和 overage。

预算契约按 profiling 结果冻结，不预设虚假的毫秒常数：普通回合禁止全量 ledger/候选重算，只允许解析、缓存执行、Top-10 和 safety；日边界允许增量更新账本与候选分数；事件触发只标记脏分区并在后续回合增量完成。必须分别记录三类路径的 p99，并保证 parser + scheduler + market + safety 的保留预算不被 planner 占用。若总 p99 越过版本化安全阈值，按固定顺序移除 L3 deny、对手区间细化、候选重评分，最后退化到 L1/L2 cached policy，而不是继续压缩 safety layer。

step 0 单独做冷启动 profiling，计入 import、模块初始化、静态表加载和首次解析。可离线生成的 ledger、路线模板和候选库必须随 submission 序列化；线上不得首次构建大表、导入未使用的重型框架或执行 JIT warm-up。冷启动超预算时直接加载最小 cached policy，不能等待初始化完成后再 fallback。

评测禁止 ingress/egress。线上核心是规则/轻量 OR 加可选小模型；LLM 仅离线用于假设生成和 replay 归因。

### 7.1 Shop-router 磁带与离线工厂

生产 0909 不是日级 OR。它在 `actions.json` 里存 13 条完整 `step 0..718` 动作，步 144 用前两家商店有序对选盘（15 个含纱对点名，其余 49 对共用 plan 0），步 648 切到终局 plan 2，再叠加杂草 DIG、卖单一回合提前和最后一步清仓。plan 0 是默认经济安排，不是 unknown。

公开 notebook 只发表查表结果，不发表目标函数或搜索日志。因此不能从「分支更多就更强」推出生成器，也不能把开源或生产 `actions.json` 当模仿训练集。可钉死的只有：

- 线上 `online-budget` 不搜；离线对着 pin 后引擎录整局。
- 分叉事件必须是会作废后半盘的**公开**观测。生产已经使用的闭集是：步 144 的前两家商店有序对、该对是否含纱、步 648 终局切盘。后续商店解锁（第 3 家起）必须记录，但不是自动搜索许可。
- 修补是磁带与当步观测错位的胶水，不是第二套规划器。Market-Smart 在步 712 做最多 256 次候选模拟，不是已证明的 1 秒预算，不授权抄进生产。
- 同 seed 不保证同商店：日终杂草与商店抽取共用随机流。磁带身份看实际 `unlocked_shops` 和 submitted action 哈希，不看 seed 号。
- 搜索目标可以是己方终局现金；采用仍是逐局现金 W/D/L。空闲劳动、损耗、shed 峰值、execution no-op 只诊断。
- execution no-op 计数另有一条解释边界：磁带族底盘（在槽 production、isolated V46、repaired Pipe7）在同一面板上的静默无效单位订单率为每局 29–41 次、占其订单 0.66%–0.87%，即任何「每局 ≥10 次」阈值对三方同时成立。因此该计数只能诊断单局执行错位，不得用作「我方比头部更浪费劳力」的跨底盘质量判据；普查见 `src/agent/experiments/results/tape_order_repair_20260919/decision.json`。同一次普查另测得日内 `DROP` 从未撞满仓，日末自动入仓截断损失我方每局约 7 件、两个开源参照约 73–84 件。
- production continuation 永远是搜索候选（`VALUE-01`）。

禁止当作分叉旋钮或生成前提的量：`first_land_day`（与终局现金近零相关是方法结论，不是可拧旋钮）、用结果定义的 `elbow_day`、把 49 个 plan 0 世界补成 64 张表、假定磁带骨架从不买第四块地。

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

模型选择必须比较候选与明确 control 在同一 seed、对手和座位条件下的闭环结果。至少区分三个量：

```text
candidate_game_margin = candidate_reward - candidate_opponent_reward
control_game_margin   = control_reward - control_opponent_reward
paired_delta_margin   = candidate_game_margin - control_game_margin
```

候选自身余额变化不是 W/D/L；候选对弱 bot 的绝对胜率也不是相对 production control 的改进。镜像座位用于消除 seat bias，同一 seed 的两个座位不能被当作两个独立随机世界；这条现在有直接证据：12 个 seed 的两端座位跑出双方现金完全相同（`src/agent/experiments/results/fixed_panel_calibration_20260919/decision.json`），所以对岸座位在本 pin 的引擎里是**重复观测而非低相关复现**，样本单元的天花板就是 seed 簇数，任何按「双座位 cell」算出的均值标准误都乐观约 √2 倍。族外面板上的配对 W/D/L 比较的是「同一 seed 上候选相对对照的 seed 均值」：两边都输给对手会记成配对平局，即使两局现金都不相等。无 margin 阈值；逐局平局只在 `our_reward == opp_reward`。

同一批底盘在两种面板上的百分比**不可互换**，引用时必须标面板类型。直接对打（两台被测底盘坐在对面）把「自身换现效率」和「与对手抢同一个市场」混在一起；分数面板（各自对同一第三方考官）只测前者，且因为对手弱、市场不受挤压，双方都拿更高的现金。在磁带族上实测：直接对打差距 10.1%，同 seed 配对的分数面板差距 5.6%，差了近一倍（`RESEARCH.md` 2026-09-19 固定面板校准）。因此「我方比参照差 x%」这句话在没有面板类型时没有含义，改善某一面板也不自动改善另一面板：公开榜是多方混合市场，按单一磁带对手优化直接对打份额存在过拟合风险。

Wilson 区间只适用于事前明确定义的二项事件。game-margin CVaR、severe-loss rate、crash、illegal 和 timeout 应单独报告；单局 minimum 可以归因，但不应在没有预注册的情况下独自否决候选。样本不足的正确结论是 `INCONCLUSIVE`。

#### 8.4.1 功效分层：发现信号不等于证明无效

实验必须把「发现门」和「晋级门」分开。发现门用于保留值得复测的小信号，
不要求 Wilson 下界超过 0.5；至少记录配对效应估计、标准误或置信区间、触发率、
动作变化率、尾部变化和硬失败。结果可标为 `POSITIVE_LOW_POWER_SIGNAL`、
`INCONCLUSIVE_LOW_POWER`、`NEGATIVE_SIGNAL` 或 `UNMEASURED`。这些标签都不能
授权上传，也不能把正的点估计写成已证实增益。

晋级门才回答「是否值得替换底盘」：必须使用预注册且独立的 seed cluster，
锁定正确对照，报告 W/D/L、现金效应量、尾部风险、crash/illegal/timeout 和
运行时，并达到该效应量对应的功效预算。`INCONCLUSIVE` 不等于「机制无效」；
只有明确负方向、尾部或行为退化，或在足够功效下未达到预注册目标，才可以关闭
相应机制家族。

本 pin 的实测量尺说明为什么这一区分不可省略：单动作变异相对父包、同 seed、
n=16 的配对现金标准差约为 18,837，而终局现金约为 180,000。按正态近似，
在 2% 效应上，**仅有显著性阈值（无 β 项）**需要约 74 个 seed cluster，而
**80% 功效（单侧）**需要约 **169** 个；1% 约 **677** 个，0.5% 约 **2,708** 个，
0.2% 约 **16,928** 个。旧的 8/16/24 cluster 预算只能检出较大的支配级效应，
不能把 0.2% 量级的局部旋钮判成无效。这里的计算只描述分辨率，不改变线上晋级门。

分辨率不是单值，它由**比较对照**决定：本 pin 的六档实测跨度约 200 倍。
同一份代码只换座位为 **0.00%**（12/12 逐字节相同，故 seed 簇是唯一单位）；
候选对**自己的父包**、同 seed 同考官且**商店世界不变**为 **0.05–1.15%**，
该档 8–24 簇即可分辨约 0.5%，所以历史的局部旋钮否定多为**有信息量的否定**；
同族互打 **1.10%**；异族互打 **8.15–8.20%**；对市场不参与的 PASS 做单动作突变为
**10.46%**。因此**任何卡片都必须先用最初的 8–16 簇测出本设计的分辨率并写明
最小可检出差异，再决定是否追加预算**，不得引用一个通用「功率下限」。

小效应优先改用低方差、机制贴合的发现指标：同 seed paired cash delta、
触发状态上的 conditional effect、action-change rate、teacher advantage、
库存/现金前缀和可执行性证书；最终 W/D/L 仍是采用门。任何此类指标都必须先
通过 hash/order 固定、进程隔离、对照锁定和样本独立性检查，避免把测量错误当成
边际收益。

评估器本身必须先通过空控、正控、负控和座位交换校准。冻结 incumbent 必须从独立 artifact 加载；多个 scripted opponent 必须用动作轨迹和结果证明行为确实不同。工具参数、当前阈值、历史门禁缺陷和晋级结果属于 `TESTING.md`、`RESEARCH.md` 与 `EXPERIMENT_HISTORY.md`，不在建模文档维护。

### 8.5 实验结论的持久边界

日期型作物簇、群规模、静态网格和行为轴实验已归档到
`EXPERIMENT_HISTORY.md §18.1`；当前状态与证据索引只看 `RESEARCH.md`。本节只保留可跨版本使用的结论：

- replay 中的强手配比只能生成候选，不能直接授权复制；晋级依赖隔离、闭环、配对门禁。
- 无条件静态旋钮的局部搜索不能证明全局最优；失败结果只约束已搜索邻域与当时的对手/seed 分布。
- 生产 King 的开局买麦（买 30 / 卖 25）对其自身对局是校准过的。只改买量 ±2 或沿买/留格子做 Hooke–Jeeves 局部搜索，已在买 16 / 留 0（公开崩）和买 32 / 留 5（族外对 Tschinkel 绝对得分 0.938→0.453）上失败。该邻域关闭，不授权再搜开局买麦。
- 行为分歧若没有反事实 outcome 标签，不能作为 IF 规则的价值标签。
- 任何历史 winner 在代码、引擎、生产基线或门禁口径变化后，都必须重新验证，不能沿用旧授权。
- 打赢冻结 replay 轨迹不是打赢该队线上策略；开环 replay 不是反事实价值，也不能单独证明 oracle gap。
- `unbounded-offline` 教师未被线上时限证伪，不构成可提交策略；`online-budget` 学生未被教师证伪，不构成蒸馏授权。
- 公开 TOP10 近窗切片可分成多个生产包络盆（现金宽裕晚扩地、高通量肥料砸盘、中小麦不砸肥）。切片是结果不是因果，不能当模仿标签，也不能证明共享市场或对手估计无价值；它只约束搜索轴。无条件 `strategy.json` 旋钮网格已在 900 带近亲上饱和，不能代替引擎反事实教师。
- 全量配对 `STRICTLY_BETTER` 是**选最终包**的门，不是增量施工的门。增量层应在其针对的情境里改善，并证明不破坏其它已接受行为；「每层都要打败上一版全量」会把累积变成每次从对照重开。
- 对已收敛的公开磁带库做边缘扰动，期望收益接近零；公开作者的进展是增加读状态、返回调整的模块（市场模型、终局规划、探针、开局资金约束），不是拼接另一段动作序列。任意切点的磁带拼接会破坏下游对上游状态的假设。
- 只有饱和考官（例如 Tschinkel 已 12/12）或同族镜像（Herd-Safe 2700）时，好模块和坏模块看起来一样；公开候选筛查在每个考官均无负局时标记 `SATURATED_NO_RESOLUTION`，保留诊断数据但不产生候选排序或晋级结论，该面板不能单独迭代。
- **入口文件与线上包是两个物件**：Git 里的 `main.py` + `actions.json` 是 shop-router-0909 的逐字节派生（257 行里我们只拥有 22 行），而最高分线上包 V49 是另一个不带磁带的单文件、只存在于 gitignored `dist/`。任何"production 之所以如此，是因为 `src/agent/…` 某个判据"的句子，必须先确认被引用模块在不在打包归档里；`src/agent/` 不在（打包 sidecar 只有 `actions.json`/`LICENSE.txt`）。
- **录下来的动作序列不可移植（本仓早已知道，大样本再确认一次不构成新结论）**：从公开高分对局挖出的磁带盲播回我们的开局，最好一条比继承磁带差 19,731 现金、对同一考官 0/78 胜（继承磁带 10/104）。磁带隐含一条雇工剖面，与所走磁带不同的其它磁带只有约 51% 的步骤雇工相符。所以"照抄别人的动作序列"从来就不是复盘的用法；复盘的价值在提取规律当先验、训练、再把策略编译成线上查表。
- **一个查找表底座的行为上限，等于它表内选项的后见之明上限**：在这 13 条磁带里用后见之明挑最好，只比默认路线多 3,701 现金（se 1,944），且默认路线在 8 个种子里 5 个已是最优 ⇒ 加宽选择器无收益空间。要抬上限必须**新增选项**（生成新磁带），不是在既有选项上更聪明地挑。
- **继承磁带内部没有可回收的劳力浪费**：13 条 shipped 计划、86,808 个工人回合的分类结果是干活 48.7%、走路且在缩短距离 43.7%、原地等待（后面还有活）5.8%、走路但离下一件活更远 1.3%、被挡一步没动 0.0%（仪器 `tools/tape_walking_census.py`，CARD-TAPE-SEQUENCE-EXECUTOR-20260919，seed 34000）。任何"重选目标地块、把路线走短"这类层的上限就是那 1.3% 个回合 ⇒ 劳力侧要更多产出只能**新增活**（更多地、更多雇工、更高价值的作物结构），不是把现有的活排得更紧。这与 CARD-CASH-CONVERSION-ATTRIBUTION"缺口是吞吐量级不是排单"是同一条结论的两面。
- **继承磁带的走路既无路线浪费也无顺序浪费**（两张卡合起来结算）：43.7% 的工人回合在走路，其中 97% 在缩短到下一件活的距离（`tools/tape_walking_census.py`，CARD-TAPE-SEQUENCE-EXECUTOR-20260919）；把每个工人当天的同一批地块换成**最短开路**（Held-Karp 精确解，3,966 个工人-日全部 ≤12 站）也只再省 **10.89%** 的日内干活距离，折合每局约 4.4% 的工人回合上限（`tools/tape_resequencing_ceiling.py`，CARD-JOB-ORDER-RESEQUENCING-20260919，25% 资助线未过）。⇒ 劳力侧要增益只能改**活集**（种什么、买什么、雇多少），不能改怎么走；这条与 CARD-CASH-CONVERSION-ATTRIBUTION"缺口是吞吐量级不是排单"是同一结论的两个测法。
- **建造之前先给最便宜的证伪器定价**：上面那条用 52 秒加一个离线工具否掉了一个多日建造；同一面墙在 CARD-WORKER-TASK-QUEUE-20260919 那里花掉一整个分派模块、三次修复和一轮冒烟才被看见。建造卡的第一个门应当写成"能不能先用一小时量出这条通道的上限"，而不是先建再量。
- **肥料价对我们自己的流量非外生，但收缩卖量不划算**：卖单减半抬升自身报价 +8.0%，而削 1/10 到 1/2 四档现金全部为负（−6,135 至 −19,317）。冲击机制存在≠冲击可套利；两侧夹住之后，卖侧重定时与卖侧节流都已关闭。
- **异常吞成安全兜底的入口，需要一个能识别"静默无所作为"的检查**：磁带数不符时入口 raise，`agent()` 把异常吞成 PASS fallback ⇒ 包能平稳跑完 719 回合、0 崩溃 0 非法、终局只剩初始现金，现有崩溃/非法动作门禁全部通过。`tools/tape_panel.py` 用受控失败样本证明该项必须常驻；动作词表要从引擎 dispatcher 解析，说明文本漏了 `DROP`。
- **本地配对门禁只配当反回退过滤器**：`docs/SUBMISSIONS.md` 里 18 行同时记着本地门禁与线上观测，多次出现 `STRICTLY_BETTER` 之后公开不涨或回落（MELON12 holdout 16/16 → 19W/18L；P3 96 局 → 940.9 回 902.9；DISTILLED-V1 Wilson 下界 0.508 → 未稳定超过）。因此候选排序不得由本地面板单独决定；需要排序时要用公开反馈通道，而那要占用槽位。
- **配对两侧都过得了的门禁不是关于我们的证据。** 引擎规定一格一天只能吃一次浇水增益，任何顺路浇水的巡回都会把大量浇水动作打成零产出：我们每局浪费 638.7 次，同一局对手浪费 645.8 次。因此"我们有浪费劳力"这类断言必须写成**与配对对手比差**的门禁，而不是绝对阈值；绝对阈值只能证伪"资源不够"，不能指出效率缺陷。（`CARD-FERTILISER-YIELD-BUDGET-20260919` Stage A）
- **作物过滤后的零不是机制缺席。** 按小麦统计的 `fertilize_events = 0` 曾被读成"我们从不施肥"，而实测每局施肥 60.9 次、另买 39.6 单位（**2026-09-19 更正：这 60.9 次来自线上磁带里录好的动作，不是 `FERTILIZE_CROPS` 的判据；`src/agent` 不在归档里**）。跨卡引用这类计数时必须带上统计范围，且登记新卡前要先查 `src/agent/constants.py` 与 `replay_catalog/references/fertilizer-oneshot-ablation.json`：legacy 策略里小麦施肥已被接线并配对否决（5 seed 中 2 改善，均值 −2278，最差 −12520），理由是浇水劳力、占营收 13.8% 的肥料收入、以及上限 100 且日末溢出丢弃的粮仓三项系统成本。要重开必须换调度器级触发器，不是翻作物集合。
- **读入口文件不足以下结论，但也不能反着补。** 只读根 `main.py` 就断言"我们的策略不做 X"是错的取证路径；但 corrective 归因同样要查证据：`src/agent/` 并不在打包归档里（sidecar 只有 `actions.json`/`LICENSE.txt`），所以线上动作来自磁带，而不是 `constants.py` 的作物集合或调度器判据。查线上行为的成因，顺序是：归档内容 → 磁带内容 → 入口 overlay；`src/agent/` 只解释 legacy 策略。
- 分辨力是买得到的、不是靠解释得到的：本 pin 下一局约 3.9 秒/worker，48 簇直接对打的簇间标准差约 8%，对应标准误 1.18%、80% 功效下可检最小差约 3.3%；要把可检差压到 2% 需要约 132 簇。单动作变异的另一项实测量尺是 n=16 时配对现金标准差约 18,837，对约 180,000 终局现金而言，80% 功效下约需 74/296/7,400 簇才能检出 2%/1%/0.2%。故任何候选都必须先按其预期效应和指标选择预算；不能沿用 8/16/24 簇的老预算再把 `INCONCLUSIVE` 解释成无效。大效应的旧门仍有效，小效应应先走发现门和低方差指标。
- `hire_d6_n1` 是功效审计的反例：初始 4 簇相对异构考官的绝对点估计为 +349.25，但锁定同一父包并用 32 簇取配对位移后为 0W/0D/32L、−23.875。它同时暴露对照错位和现金噪声，不能被简单归因于样本少；明确的同底座负方向仍是负证据。
- 跨底盘的「钱差在哪」必须穷尽归因，不能抽样猜机制。本 pin 的引擎只改六处钱：`_commit_unit` 里 SELL 入账与 BUY_PRODUCT/BUY_SEED/BUY_ANIMAL 出账，以及 `_do_hire`、`_do_buy_land`，且六处都只由 `_process_market` 调用。因此任一局都满足 `终局现金 = 开局 + 卖出收入 − 采购 − 雇工 − 买地`，并要求残差**恰好为 0**（`tools/cash_conversion_attribution.py` 以此 fail-closed，15 条合成不变量 + 72 局实测全部闭合）。用状态差推销售量已被证伪过一次（父包「收入 5,224」对「现金 116,944」的算术矛盾）。
- 归因门禁要防抵消型退化。分项可以同号反向：实测 Pipe7 对 production 的净现金差 +3,766 由卖出 +18,028 与采购 −12,098 相抵而来，于是份额是 +479% 与 −321%。此时「某分项占净差 ≥50%」这类门会被字面满足而语义为空。写归因门必须同时约束（a）最大绝对分项、（b）净归因下限、（c）分项相互抵消时的处置，并预先声明第三种情况就是停止。
- 差额可能住在少数世界里而不是每个世界里。同一批 24 簇中，4 个簇贡献了卖出/采购 4.3 万–15.5 万的流水 churn 并几乎决定均值，另有 1 个簇以 −25,566 反向。因此跨底盘百分比必须同时报「领先簇数、拖累簇数、流水 churn」，否则会把**仓位大小的方差**读成系统性优势；日界资源画像相同也不等于仓位相同。
- 「多买了多少手」必须先拆成**市场倒手**与**自产出售**两条，再各自按现金结算，不能按笔数或单位数比大小。实测（14 簇、同局对打、恒等式 84/84 为 0）：参照底盘小麦倒手单位数是我们的 2.5 倍（382–408 对 154），倒手净现金却几乎相同（+502–505 对 +475–480），差额全在自产出售量（277.5–278.0 对 150.0 单位）。故「照抄他们的订单量」不是漏项，只是把同样的钱多转几遍。
- 每单位收益有两种算法，且会给出不同的结论：逐局比率的平均（+3.31）与合计毛利除以合计单位（+1.32）。凡是回答「值多少现金」的问题必须用后一种；同时报出两个数，避免读者把平均的比值当收益。
- 对**可跨期复用的资源**做「宽松上界」必须带跨期预算约束，否则上界是空的。允许每回合都花掉全部现金、卖出又不压价的小麦 churn 上界，对我们和参照底盘都算出约 33% 现金，这种数字既不能立项也不能否证，只能当仪器缺陷记录。

- 「谁种得多」和「谁种得好」必须用恒等式分开，不能一起报。收获量 = 种植数 × 每株产量，于是 `他们−我们 = (种植差)×他们每株 + (每株差)×我们种植`（代数闭合，残差为 0）。实测 16 簇同局对打：种植与收获次数两边都是 160，浇水 500 对 494，差距 100% 落在每株产量（3.19 对 3.70），对应的是肥料动作 0 次对 41.2 次——引擎在成熟期给浇水 +1 单位、若当日被肥料覆盖则 +2。凡产量类差额先做这个拆分再谈机制。
- 观测到的行为差异必须区分「订单下了」与「引擎真成交」。磁带的 SELL 数量常超过现有库存，引擎静默拒单，按订单行求和会在某一局报出「卖出 24,277 单位、割下 517 单位」这种荒谬值。卖出/买入单位一律来自 `_commit_unit` 的逐件成交，不来自动作列表。
- 读 `env.steps` 就能拿到引擎真状态：每格记录里 `observation.farms[i].tiles` 是原始地块字典（含 kind/crop/planted_day/yield_units/watered_today/fertilized_until_day），而 `steps[i]` 的动作其效果落在 `steps[i]` 的观测里（不是 i+1）。因此作物决策可完全事后归因，不必给引擎打补丁；但仍要单独统计「位置读不到」的次数并 fail-closed，读不到就是仪器坏了而不是引擎拒了。
- 同一条格式事实对**行为拟合**是反向约束：`core.py:275-301` 追加的是解释器返回的**动作之后**状态，所以录像第 i 条记录里的 `observation` 不是第 i 条动作面对的世界，第 i−1 条才是。做「状态→动作」样本必须用 `(observation[i−1], action[i])`；用同一记录自配会把动作的结果当成动作的理由，PLANT 会全部站在已出苗的地块上、WATER 全部站在已浇过水的地块上，指标虚高且不可核验。提取器必须把这条做成运行期门禁（`tools/prior_extract_actions.py`：PLANT 落在裸露地块的比例低于一半即拒绝出数）。磁带按 `observation.step` 索引时，整条计划相对决策点晚一步，逐回合对齐须先在此校准。
- 从录像做**逐回合动作模仿**的上界已量出来：8 训练 / 4 验证 / 3 封存的 15 个入选提交、90 局、637,965 条工人回合样本，十个可见特征分桶后编译成查表，封存测试档精确命中率 33.85%（按录像聚类 33.87% ± 0.67）、比「按天+槽位+脚下地块」粗基线只高 3.72 ± 0.39 个百分点。分族看才有效：干活类 50.2%（比基线 +1.5）、原地等待 46.5%（+1.5）、走路 12.4%（占 42% 的回合，四向加静止均匀乱猜约 20%）。机制结论：**每回合可见状态不含「这个工人要去完成哪件事」，而方向与队列才是差距所在**；缺的是信息不是样本，故该通道不产出可替换继承磁带的动作来源。这与此前「整本磁带移植 −19,731、0/78」是同一件事的两面——计划不在动作序列里。
- 划分必须按**录像**去污，不能按提交。两个入选提交可以同处一局，若各自落在不同档位，同一份录像就既是训练又是封存测试。规则：一份录像只属于一个档位，冲突时归入更稀有的档位（封存 > 验证 > 训练），代价是训练样本变少，收益是封存档真的没被看过。实测 90 份里 2 份冲突（`tools/prior_extract_actions.py` 的 `episode_band`）。
- 继承的 day6–9 日程在**随机微扰意义**下也是局部最优：40 个随机采样的窗口微移动（市场单同日内挪 ±1/±2 步、小麦购量 ±3/±6、卖量 ±3/±6、种子只增、牲畜只减，全部先过磁带窗口校验器），在 13 个路由命中的同格配对上，30 个被入口覆盖层与引擎静默拒绝**吸收为行为无效**（|平均位移| < 50 现金），6 个均值为正但最大仅 +2.9（标准误 3.1，统计上即零），其余落负，最深 −14,963。分辨率内不存在随机单步上行；「哪一格被保护层吸收」倒是免费的鲁棒性地图。**范围声明**：探针覆盖两个窗口。差异窗口 day6–9 的 40 臂里 30 个被覆盖层吸收为无效、6 个为正的统计零，无一确认；**day10–27 窗口的同型探针则有 3/40 在全新 16 粒种子带上确认**（`jitter2W2_14/19/40`：把第 602 步的 2 单位肥料卖单并入 600 步槽位、第 614 步小麦卖单 10→16、第 482 步肥料卖单 3→6 加第 591→593 步胡萝卜种子单挪一格；合并位移 +2.3/+6.9/+12.0，27 格内同号，单个约 0.01% 季现金）。量级对胜率无意义（中位终局分差 ~1,600），但它推翻了「整条带子处处局部最优」的强主张：**后期散单是带子唯一可确认的微残余**（相对父行变长才触发十槽帽，因为父带后期行本就常挂 11–12 单、由入口截断尾巴）。销售时机与节流一族仍是被具名卡关闭的（前置三卖卡、oracle 天花板图），不是被本探针关闭的。证据 `jitter_verdict.json`、`jitter2_verdict.json`、`jitter2_confirm.json`（分支 `special/win/method-suite`，种子带 35072–35103，2026-09-20）。
- 任何「臂集合对控制全零差」的配对批先按仪器故障处理，不是结论。抖动探针第一批 1312 局的生成器 lambda 只**返回**编辑函数而没**执行**它，包内是无编辑复制，于是四十一臂位移精确为 0；修复并作废重跑后才见真分布。防御线已固化为统计前的第一性检查：至少一个命中格必须与控制不同，否则整批作废。
- 选项集没有正选项时，选择型学习器的实测上限=选项质量：决策树退化为常量父盘（留出逐格位移精确 0.000，同时构成编译器的正确性锚）；全反馈策略梯度在 1–2 样本的上下文上过拟合，留出 −718 至 −1,198；连后见之明的逐桶择优也明确退化（−1,378/−1,799）。另记一条分桶缺陷：出厂路由表覆盖一切含羊毛店的开局对，「有羊毛」上下文桶结构性为空——任何按状态分桶的学习评测必须先证明每桶在路由下非空。证据 `round2_verdict.json`、`learning_verdicts.json`（同一分支）。

早期 `16 WHEAT + 4 CARROT + 3 hands` 方案只用于验证 720 回合连通性，已经完成历史使命，也不描述当前 production。其具体配方、E4 hand 网格和逐轮调整只从 Git 历史或 `EXPERIMENT_HISTORY.md` 检索，不再作为建模附录维护。

仍然有效的抽象约束是：生产候选必须同时满足动作、路线、shed、订单槽、维护、成熟和清算可行性；hand 与土地的边际价值必须使用可执行、可清算的净价值，不能使用理想产量或 base 毛收入。这些要求分别由 `PROBLEM_MAP.md` 的 `ECON-01`、`SCHED-01` 和 `EVAL-01` 验收。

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

E4/E5/E6 的日期型结果表已迁入 `EXPERIMENT_HISTORY.md §18.2`。B.3 只登记 capability 的源码级结论；当前实验状态、预注册、指标与决策由 `RESEARCH.md` 和对应 JSON 证据负责。历史结果不得因为仍出现在附录或旧提交中而获得生产授权。

## 附录 C：评测与实施边界

评测统计、测试层、性能门、release gate、latest-2 和提交操作分别由 `TESTING.md`、`SUBMIT_CHECKLIST.md`、`BLUEPRINT.md` 与 `AGENTS.md` 维护，本附录不再复制动态流程。

建模层只保留三个统计原则：

1. 候选与 control 必须使用同 seed、双座位的配对 cluster；己方余额不等于 W/D/L。
2. 样本量与门槛应由预注册效应尺度、方差和风险容忍度决定；不得把固定局数或裸 min 当作通用真理。
3. 子问题通过自己的 oracle/指标后，生产消费者仍须通过 `PROBLEM_MAP.md` 的 `EVAL-01` 闭环门禁。
## 附录 D：可选研究方向

本附录只比较方法的适用范围，不记录当前 production 落地状态或研究优先级；两者分别见代码/`BLUEPRINT.md` 和 `RESEARCH.md`。

- **动态规划 / 滚动时域**：适合日级 cohort、现金和 `latest_commitment_day`，状态压缩为余额区间、各品库存桶、土地/动物数和剩余日；精确 DP 只做离线 oracle，线上使用截断 beam 或缓存的 2–5 天滚动修正。原始地图与两方私有库存直接入状态会爆炸，不可行。
- **图论**：单位到任务的路径是带障碍最短路；多单位到浇水/收获/喂养任务可表示为二分匹配或最小费用流。它能处理重复目标和局部 deadline，但单回合匹配不自动解决跨回合任务连续性。
- **网络流 / 时间扩展网络**：可把 hand-hour、shed 入库、市场订单槽和任务 deadline 表为容量边，离线检验一个生产计划是否真的可执行；完整 720 层网络不进热路径，可按日滚动或只在事件触发时解小窗口。
- **整数规划 / CP-SAT**：适合离线生成 5–10 个 archetype、联立土地/动物/cohort/hand；非线性价格先离散为分段边际收益。它用于生产候选和反例，不在线求整局。
- **模拟退火 / 禁忌搜索**：适合离线调整布局、cohort 和参数组合，尤其当离散价格、weed 和路线让目标非凸时；必须用冻结 seed 与 incumbent/challenger 评测防止过拟合。模拟退火可作为网格搜索之后的局部邻域优化。
- **蚁群算法**：原则上可用于多单位巡回路线，但本题地图很小、任务持续变化、且最短路加最小费用匹配有更强的可解释性和确定性；除非基准显示经典图算法成为瓶颈，否则不采用。
- **监督式表格学习**：CART、梯度提升树和小型 MLP 适合从结构化状态预测 terminal value、option value/ranking、未来供给区间或搜索 residual。训练标签优先来自 pinned engine 的反事实 rollout 或已证明 oracle gap 的教师；replay 动作相似度和高 fidelity 本身不构成价值标签。线上优先消费可审计的纯 Python 小树、规则表或定点参数，并保留分布外回退。
- **潜变量学习**：混合模型 EM 可离线估计对手 archetype，HMM/Baum-Welch 可估计局内阶段或供给 regime；潜变量只表示对公开轨迹的一种压缩，不自动等同真实策略类型。必须报告可辨识性、BIC/稳定性、walk-forward 覆盖和 posterior 校准，再由独立闭环 consumer 实验检验是否有决策价值。
- **RL / 离线强化学习**：适合学习 terminal value、OR baseline residual、opponent supply prediction、
  route/option selector 或宏动作策略；首版不从原始 720 步动作空间端到端起步。若动作空间已压缩为
  少量可执行余程，且标签来自 pinned engine 反事实 rollout 或搜索 teacher，则它与 GBDT/CART 一样
  是结构化学习候选，而不是被排除的方法族。
- **PSRO**：仅在稳定策略池和充足算力下用于离线鲁棒性，不声称求得完整 POSG Nash equilibrium。
- **对偶**：LP relaxation 的影子价值可用于动作、土地、shed、wheat 和 deadline 排序；整数、非凸市场和非平稳对手使 KKT 只适用于凸化子问题。
- **Stackelberg/MPEC**：仅用于离线小规模分析。

上线顺序不由方法名称固定。通常先建立 engine-aligned oracle 与反事实数据，再比较解析规则、CART/GBDT、小型 MLP、滚动 DP、RL/value residual 或搜索 residual；只有离线 ranking/regret 与闭环增量均成立，才导出最小在线 consumer。任何在线方法都必须保留确定性超时、cached plan 和 safety；蚁群、整局 MCTS、在线拟合和端到端原子动作 RL 不进入当前 submission 热路径。

**本机预算边界（2026-09-16）**：同类闭环 file-agent 对局实测约 `5.6 s/game`；按
720 step/局折算为约 `7.8 ms/step` 单核，`1e8` steps 约 `9.0` 天，`1e9` 约 `90` 天。
在约 9 天剩余赛期和当前单机资源下，端到端整局原子动作 RL 连训练本身都接近或超过窗口，更无
held-out league 与 release 余量，因此当前不作为首发实现形态。该结论是资源/时间预算，不是对 RL
方法族的永久否定，也不排除局部 RL、离线 value、宏动作/route selector 或 teacher-student 蒸馏；依据和公式见
`src/agent/experiments/results/local_rl_throughput_budget_20260916.json`。

**Ledger/P&L 联合边界**：解析账本可以证明局部可行性、价格前缀和部分上界，但不能把
wheat feed 机会成本、动物存量/产出价值、劳动力与路线吞吐、shed overflow/starvation、
融资链和 market timing 压成可靠的单一择优分数。Replay P&L 若遗漏任一关键耦合项，也
只能作诊断，不能作为 option ranking、promotion 或胜率代理。这正是 `PROBLEM_MAP.md`
`LEDGER-FEAS` 禁止 `score_candidate` 择优的机制理由；最终排序仍由 pinned-engine parent
continuation 和独立闭环门给出。

### D.1 Mechanistic Imitation 与离线计划编译

公开 replay 可以揭示队内长前缀和跨队策略簇，但不能证明存在公共最优脚本。研究对象因此是
“恢复生成动作的 option 与阶段状态”，而不是复制动作。Top-down 只负责提出
`precondition/target/reserve/task bundle/termination/fallback` 候选；Bottom-up
账本、官方环境差分和 paired A/B 负责证伪。固定 opening book 不扩展到 96/161/213，
这些边界仅作为聚类与变点观察点。

OR 求解器作为**离线计划编译器**（预算等级 `unbounded-offline`）：CP-SAT/MILP/DP/时间扩展网络联合搜索土地时点、动物与作物目标、hand、现金储备、销售窗口和任务容量，用官方引擎反事实而不是启发式 terminal 打分，输出少量带来源与适用条件的 archetype。首问是「在不施加线上时限/内存的前提下，如何打赢当前公开高分层的可执行对照」；模型内收益、900 带旋钮和 imitation fidelity 都排在其后。ONLINE 只执行阶段识别、宏任务查表、Hungarian 分配和局部恢复（`online-budget`）；禁止每回合全局 MILP、整局 MCTS、网络或跨 episode 写盘。冻结 incumbent/yarn14 近亲对照只能证明离开 900 带启发式，不能代替对高分层的证伪。

此前提出的“融资、填充、第一次扩地、第二轮扩张、第二次扩地、中期维护、终局清算”
七段仅是 replay 宏事件的研究分解，不是真实隐状态或固定 schema。option 候选统一记录
`precondition/target/resource_reserve/task_bundle/termination/fallback/provenance`，
阶段数由事件检测、变点和反事实验证决定。Top-down 负责发现候选，Bottom-up 负责证伪。

排行榜可视为多个启发式搜索器共享信息后的群体搜索，但复制和同质化可能使全体停在局部
最优。保留独立 exploration lane，至少搜索少动物高作物、不同扩地时点、四象限和不同
市场品类；主流 replay 共识只能生成假设，不能证明全局最优。

### D.2 结构化机器学习与潜变量估计

本题适合机器学习的原因不是动作像自然语言，而是 observation、经济状态和候选宏动作高度
结构化。可在线消费的输入包括 day/hour、现金、土地、crew、动物、作物 cohort、shed、市场
库存/价格、对手公开成熟供给和剩余清算期限；输出应优先压缩为 option value/ranking、风险区间
或少量 macro，而非直接生成原始逐单位动作。

离线监督数据统一区分三类标签：

1. `behavior_label`：replay 或 agent 实际采取的动作，只能学习行为分布；
2. `counterfactual_label`：同一 engine state 下不同 option 的 rollout value、ranking 与 regret；
3. `outcome_label`：完整闭环的终局 margin、W/D/L 与风险统计。

策略学习的主要证据必须来自后两类。推荐先比较多数表、CART、GBDT 与小型 MLP；评价指标至少
包含独立 split 上的 rank correlation、top-option regret、校准误差、分布外 fallback 率和闭环
paired improvement。分类准确率、teacher fidelity 或训练损失不能单独授权上线。训练/验证/holdout
按 seed、状态生成器、对手类型和时间来源分组，避免同一 episode 的相邻状态跨 split 泄漏。

EM/HMM 的研究对象是不可直接观测但可能影响决策的对手 archetype、供给 regime 或局内阶段。
输入仅使用 ONLINE 可观测特征；完整环境、对手私有库存和搜索 value 必须标为
`PRIVILEGED_TEACHER_ONLY`。离线模型需验证不同初始化的一致性、cluster collapse、时间批次混淆、
posterior 覆盖与预测区间宽度。即使潜变量稳定，也只能先作为 forecast/market/commitment consumer
的输入；必须通过默认 OFF 的闭环消融，不能把聚类可视化直接解释成因果策略类型。

既有账本与部分可观测建模为学习侧提供三个现成接口（特别行动 2026-09-20 确认，分支
`special/win/method-suite`）：其一，现金恒等式（终局 = 开局 + 卖出 − 采购 − 雇工 − 买地，残差
恰为 0，`tools/cash_conversion_attribution.py`）让每条 rollout 的奖励标签自带可核验性，仪器错的
标签在入库前就能被拒；其二，§3.3–3.4 的吸收与份额区间是一个便宜的共享市场转移动型——先在区间
模型上批量改进策略、再用引擎配对纠正，可显著低于整局推演成本（本轮全反馈表格式策略正是它的单步特例；加速倍率取决于实现，未做基准前不得引用任何具体数字）；其三，宏观策略的状态表示应直接取 `opponent_tracker` 的区间与阶段 belief
而不是原始观测，配合 §8.1 的分约束上界可作价值初值。反向的实测限制同样入档：单步选择形态下学习
者只是选项质量的放大器（见 §8.5 三条新边界），序贯信用分配要等多工人任务队列供出真正的多步选项。

尚未有人吃的一块学习接口，与上面三条并列登记：从已保留录像拟合**状态→结局**的价值模型
（输入 = `(observation[i−1], 局面摘要)`，标签 = 该局真实终局分差/现金，划分按录像去污、封存
档不参选）。它和已被量死上限的「状态→动作」模仿不同：结局是引擎真发出的结果，不是行为分布，
与 §8.5「行为分歧没有反事实标签不能当价值标签」的边界一致的前提是它只用于**给自家候选预打分**
（队列层候选、风险层止损、选择器状态特征），不得用作他人动作的价值证明。语料与提取器已在盘上
（603 局公开池、90 局入选池、`tools/prior_extract_actions.py`），零新增对局，属半天级离线实验。依赖政策（操作者 2026-09-20）：训练库可装，
线上交付形态不变——烧录查表或小策略；本轮全部实验在纯 numpy 下完成，未装任何包。

深度模型不被原则排除，但需与结构化基线同场比较。只有当数据量、状态交互和表格模型的独立
验证误差显示明确容量瓶颈时，才升级到更深网络；GPU 空闲或模型更复杂不是采用依据。所有 student
必须支持固定版本、内容哈希、输入 schema、确定性推理、超时/异常回退和无需在线依赖的提交导出。

### D.3 公开 ML route selector：把学习问题压到少量 option ranking

来源：公开包 **Kaggriculture | 2476.8 Peak | LightGBM + XGBoost**
（`mzcao7/kaggriculture-2476-8-peak-lightgbm-xgboost`，notebook 抓取 2026-09-18；
完整资产来自公开 Dataset `mzcao7/kaggriculture-lightgbm-xgboost-agent`，Apache-2.0）。
该包不是端到端原子动作 RL，也不是逐步生成动作。其在线结构是：复用 yhay81 0908 的完整 tape/router
资产，先用固定路由跑到后段，再在 step 648 从 ONLINE 可观测状态提取 99 个特征，用导出的
LightGBM + XGBoost 树集成给 4 条后段 route 打分；只有预测增益超过 `minimum_gain` 才切换路线。
提交热路径不依赖 `lightgbm` 或 `xgboost` Python 包，而是把每棵树导出为 JSON，用几十行解释器
确定性推理。

这条公开证据支持的不是“现在应做端到端原子动作 RL”，而是更窄、更可部署的路线：

1. **学习对象是 option/routing ranking**，不是 720 回合原子动作。候选动作先由可执行 tape
   library 或宏计划库给出，模型只决定“哪个已验证余程更适合当前状态”。
2. **标签应来自反事实 rollout**。作者 header 写明 `paired counterfactual training` 与
   `grouped CV`；我们不能直接复原训练集，但这与本仓要求的 `counterfactual_label` 一致，
   优于 replay imitation。
3. **在线特征必须只用可观测状态**。该包特征覆盖商店、双方公开农场、己方私有库存、市场价格/库存
   和当前 early route，不使用隐藏 seed、对手私有库存或未来信息。
4. **发布形态是轻量 student**。训练可以用 LightGBM/XGBoost；提交只携带 JSON 树、schema 和
   fallback，不在线拟合、不导入重型训练库。

边界也要写清：该包完整资产版 seed 0 双座位对 V46 为 0W/0D/2L（2026-09-18 本仓探针），
因此它不是当前可上传候选；其 2476.8 peak 是 2026-09-09 的动态线上观察，也不能外推到当前
对手池。它的价值在于证明“离线训练 -> 导出轻量 route selector -> 烧录上线”是可行提交形态。
下一张自研 ML 卡应从同一形态出发：父包 continuation 永远作为候选，先离线生成少量完整余程，
用官方引擎反事实 rollout 训练 ranking/student，再用未见 seed 和族外考官验证闭环 W/D/L。

### D.3a 公开 BC/PPO 烧录范式：训练与提交分离

来源：`hesoponyo/pure-rl-agent-bc-ppo-self-play`，本地捕获
`.research/open_source/extracted_agents/hesoponyo__pure-rl-agent-bc-ppo-self-play/capture-dtvpo3qj/main.py`
（捕获索引记录为 2026-09-15；该来源的单 seed intake smoke 曾超出预算，以下只描述源码形态，
不把它写成闭环强度证明）。

该提交展示了可烧录的学习策略：训练侧使用 `BC + PPO self-play`，提交侧不携带训练框架，
而是把策略网络权重压缩后嵌入源码，并提供纯 Python 推理器。源码可见：

- `lzma` + base85 权重载荷；
- 纯 Python 的实体 token 编码、Transformer forward pass 和多头 categorical logits；
- 分阶段合法动作 mask、动作解码和 market shadow；
- 异常时返回 schema-valid 的 `PASS` fallback。

因此，“使用 PPO”应拆成两个阶段：离线用行为克隆初始化策略，再用 PPO/self-play 更新；线上只执行
固定权重的前向推理和确定性解码，不在线训练，也不依赖 `torch`、`gym` 或
`stable-baselines`。这为本仓提供了明确的“训练模型 → 导出推理器/权重 → 烧录提交”的参考模板。

证据边界仍需保留：捕获的 `main.py` 能证明提交形态和推理结构，不能单凭文件头证明训练曲线、
self-play 对手池、最终 PPO 增益或线上排名因果。后续若采用，应登记为
`BC_PPO_BAKED_POLICY` 方法资产，复核状态 schema、动作粒度、mask 完整性、权重哈希、单步延迟、
fallback、未见 seed 闭环和导出前后的 logits 一致性。

### D.4 支配证书（dominance certificate）：把"敢改"建立在校验上

来源：公开包 **Pipe-7 Wheat Microstructure**（`nathanjacob/kaggriculture-pipe-7-wheat-microstructure`，
抓取 2026-09-16）在 step 712–718 的终局规划里，用**精确的自身状态子模型 + 支配证书**决定是否接受一次计划替换。
该包作者自述的 `7 generations, 4,600+ games, 1 parameter change that mattered` 应读作
**离线代际经验爬坡 + 稀疏高杠杆旋钮筛选**，而不是在线 RL 或运行时搜索：捕获源码内没有训练循环、
价值函数或游戏树搜索，只有大量代际 `EXP###` 注释、冻结计划库、状态门控和少量有界规划。
这与本仓观察一致：公开强包更像把离线选择出的计划/参数烧录上线，再在失效局部用状态函数补丁保护。
其写法可直接复用为三件套：

1. **窄而精确的自子模型**：只模拟**自己的**单位/衰变/售出库存，并**显式声明不建模共享价格**
   （该包原文：`Exact own unit/decay and SELL-stock transitions. No claim to simulate shared prices.`）。
2. **支配证书**：候选相对基线必须同时满足 ① 零 shed overflow ② **每个 worker 的实际入库前缀不退化**
   ③ 已售量不退化，且要求物理交付有正增益；任一不成立即拒绝并回退基线。
3. **偏差恢复**：一旦观测状态或基线动作偏离预测，立即放弃计划，只做**有界搬运回收**，不沿用旧位置指令。

为什么值得采用：我们现有的局部分支用「保护集 + 不触发时逐局等价」，**跑完对局才知道是否等价**；
证书能在**精确子模型**上**提前**否决危险改动，代价毫秒级，并留下可复核的见证（witness）。

**边界（必须继承原作者的克制）**：证书只覆盖**自子模型内的守恒量**，**不覆盖共享市场**；
因此它只能保证"不退化"，**不能证明"更强"**——强弱判断仍须闭环族外面板（`EVAL-01`）。

对自研的直接启发不是“堆更多 wrapper”，而是先找**高触发率、强机制杠杆、可证不退化**的窄旋钮。
Pipe7/V45 已定位的整包行为差分主要是开局 WHEAT 往返量 `_OPEN_UNITS: 70 -> 5`；它说明
市场微观结构是高杠杆位置，但不证明固定 `5` 对异构对手池普遍最优。后续卡若复用这一思想，
应先普查触发率与单次价值，再用支配证书或官方引擎 continuation 保护 parent 行为，最后用闭环
paired W/D/L 判断是否真正变强。

- 公开回放能观测到的**类别与规模**已经见底，剩下的差额住在**分配时机**里，而时机无法从对手池外部定价。
  2026-09-19T04:22Z 的 top-tier 普查（现役 top-15 全部队伍的 48 局加我们 V49 的 53 局，202 个座位-局）
  显示：象数 3–4、当日雇工 9–15、施肥 61–210、播种 137–315、浇水 752–1470、HIRE 订单 259–320 对
  所有人都一样，我们落在同一档位的中段，且他们没有任何我们没有的动作类别。结论的边界要说清楚：
  这**不**说明我们与他们等价，只说明公开 trace 里可数的量已经不能再区分两者。
- 阶梯没有重叠时，横截面对比不可得。同一窗口里我们 53 局对上现役 top-15 的次数为 **0**，而他们的
  源码不公开，本地也无法配对。因此任何「与榜首差多少」的量化都必须标注为**榜单分数差**（外部动态观察），
  不得写成机制估值；能改变这一点的只有公开配对，属于观察不属于实验。

## 城镇饮量界：一个世界一季的可兑现已测数量（2026-09-20，收入线标定的推论）

方法：双座位全 PASS 的 pin 引擎局（dev seeds 1,2,3,5,7,11,13,17），市场库存每步的净减少全部来自城镇（无任何买卖方）；商店实例到季末恒为 8（3 天一个、有放回抽取、上限封顶）。实测每季净饮量区间（单位）：WHEAT 444–786、STRAWBERRY 174–570、WOOL 30–714、MILK 120–570、EGG 156–408、TOMATO 84–390、CARROT 30–552、MELON 30（甜瓜几乎不被饮，价 250 是陷阱而非水槽）。

推论（边界，非策略授权）：
- 若一家农场供给全部饮量，按十八卡的小块曲线均价（各品在 24–120 块量内接近 base），季毛收入上限约 **15 万–20 万**；基带实测 9 万–17 万位于其 ~60% 以下 ⇒ 需求侧不构成对基带级计划的封顶，十八卡"两店小麦 8k 天花板"只描述早期世界，季末 8 实例才是有效口径。
- 高值水槽的供应资格在畜产与浆果：羊毛/奶/蛋的饮量与单价同高，而我们的执行器从未跑通过一条活的畜链（十卡 FEED/CARE 实现数为零）。任何后续生成尝试的假设必须以**饮量结构**为日程中心，而不是作物格数。
- 对手同池竞争：饮量在两家间分配、且对方供给压低曲线；上界是"独占"理想化，配对门禁才是裁判。此界不授权任何候选，只约束未来计划的收入记账。

证据：本会话探针（临时脚本，方法如上，一局可复算）；`src/agent/experiments/results/sell_price_calibration_20260920/source_math.json`（曲线与商店表）；`docs/RESEARCH.md` 第十七、十八卡节。
