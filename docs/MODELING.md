# Kaggriculture 建模方案

> 文档作者：OpenAI Codex（GPT-5）  
> 修订日期：2026-08-10

## 1. 文档职责

本文正文定义 Kaggriculture 的优化问题、经济模型、约束、对手不确定性和在线求解接口，回答“系统如何决定”。具体 L1、机制微测试和实验管理分别放在附录 A–C，不打断建模主线。机制真源是 [COMPETITION_OVERVIEW.md](COMPETITION_OVERVIEW.md)。

所有经济数值必须与环境版本、源码哈希及 capability 结果一起版本化。未解决的机制不得折算成无条件单点 ROI。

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
- 随机量：weed、商店解锁顺序、订单交错边界及对手行为。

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
4. **Synthesize（策略合成）**：把通过解释的候选蒸馏为三层控制器：阶段状态机 -> 每日目标与
   资本配额 -> 实时任务调度与 safety。每个 option 至少携带 `precondition`、`target`、
   `resource_reserve`、`task_bundle`、`termination`、`fallback` 和 `provenance`，使 agent 能在
   杂草、对手和市场轨迹偏离 replay 时重新规划，而非继续播放固定脚本。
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

> **已知缺口（A5）**：Melon 以 129.1/格·日 居筛选锚点首位，但 E4 `param_grid` 仅搜索 `WHEAT`/`CARROT`（`param_grid.py:_E4_CROPS`），melon 从未进入候选网格；即便 `CAP_TOWN_BOUNDARY` 现已 verified，melon 仍属未搜索的已知缺口，须在后续生产—价格联合搜索中显式评估，不可默认其浅市场限制使其不经济。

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
| Egg | linear / 0.40 | 70 | log / 0.20 | `2.3e12` | `P(+1000)≈38` |
| Carrot | log / 0.20 | 42 | sqrt / 0.70 | 867 | 中深 |
| Tomato | linear / 0.40 | 84 | sqrt / 0.60 | 537 | 中深 |
| Fertilizer | linear / 0.40 | 140 | linear / 0.40 | 495 | 无 town 自然恢复 |
| Melon | log / 0.20 | 300 | sq / 3.60 | 158 | 极浅 |
| Milk | sqrt / 0.60 | 256 | linear / 1.60 | 76 | 极浅 |
| Strawberry | sqrt / 0.70 | 204 | linear / 1.60 | 62 | 极浅 |
| Wool | log / 0.20 | 240 | sq / 3.20 | 59 | 极浅 |

低库存侧决定城镇抽取和玩家采购造成的价格上行；高库存侧决定生产过剩造成的价格下行。深度不是成交配额。价格到 1 后仍可成交；town 消费和玩家 `BUY_PRODUCT` 可降低库存。Fertilizer 的 495 只是到地板深度。

### 3.4 吸收与共享份额

状态：商店每次消费数量为 `ledger-derived`；线上未揭示解锁序列下的整季期望为 `provisional`；town center 为 `gated(CAP_TOWN_BOUNDARY)` 的恒定 1/事件（无 day10/day20 边界）。官方 environment（kaggriculture.py）对固定 seed 可复现解锁序列，但 seed 不暴露给 agent：离线 benchmark 可精确枚举，线上仍只能把期望作为情景标签，不能作为开局产能目标或候选网格输入。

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

第一版 library 可包含深品纯作物、goose + 自种 wheat、限量 cow/sheep、melon + 深品、fertilizer 抢卖和混合路线。每个 `param_grid` 必须离线离散化并受 `max_instances` 限制；全库另设经 profiling 确定的 `N_candidates_max`，超限时按 capability、持久承诺和粗账本上界确定性裁剪，禁止在线展开笛卡尔积。预注册切换事件至少包括：商店解锁、价格触底、shed>90、capability 翻转、mirror/自毁信号和终局清算窗。在线流程固定为：状态/能力裁剪不可行候选 → ledger 打分 → 选择最高 → 事件触发切换，不进行组合空间搜索。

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
| L3 对手流消费 | `e6_consumer.py` | 对手净买 WHEAT → 平移 WHEAT/MELON tile；对手倾销 → 持有我方 WHEAT 卖出（不与之共毁价格） | `false` | 仅在 `OpponentTracker.confidence()["WHEAT"]` 高于 `confidence_threshold` 时行动；弱/无读数为 no-op |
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

候选自身余额变化不是 W/D/L；候选对弱 bot 的绝对胜率也不是相对 production control 的改进。镜像座位用于消除 seat bias，同一 seed 的两个座位不能被当作两个独立随机世界。

Wilson 区间只适用于事前明确定义的二项事件。game-margin CVaR、severe-loss rate、crash、illegal 和 timeout 应单独报告；单局 minimum 可以归因，但不应在没有预注册的情况下独自否决候选。样本不足的正确结论是 `INCONCLUSIVE`。

评估器本身必须先通过空控、正控、负控和座位交换校准。冻结 incumbent 必须从独立 artifact 加载；多个 scripted opponent 必须用动作轨迹和结果证明行为确实不同。工具参数、当前阈值、历史门禁缺陷和晋级结果属于 `TESTING.md`、`RESEARCH.md` 与 `EXPERIMENT_HISTORY.md`，不在建模文档维护。

### 8.5 实验结论的持久边界

日期型作物簇、群规模、静态网格和行为轴实验已归档到
`EXPERIMENT_HISTORY.md §18.1`；当前状态与证据索引只看 `RESEARCH.md`。本节只保留可跨版本使用的结论：

- replay 中的强手配比只能生成候选，不能直接授权复制；晋级依赖隔离、闭环、配对门禁。
- 无条件静态旋钮的局部搜索不能证明全局最优；失败结果只约束已搜索邻域与当时的对手/seed 分布。
- 行为分歧若没有反事实 outcome 标签，不能作为 IF 规则的价值标签。
- 任何历史 winner 在代码、引擎、生产基线或门禁口径变化后，都必须重新验证，不能沿用旧授权。

## 附录 A：L1 参考策略

本附录是接口连通性规格，不是可长期调参的经济策略。L1 只验收跑满 720 回合、零 Error/非法动作、生产—物流—销售闭环和终局可清算；验收通过后进入 L2a，不在低效配比上继续寻优。

### A.1 开局脚手架

默认 day 0：

| 项目 | 数量 | 预算 |
|---|---:|---:|
| Wheat seeds | 16 | 160 |
| Carrot seeds | 4 | 80 |
| Farm hands | 3 | 4（1+1+2） |
| 保留现金 | — | 2,756 |

不买土地、动物或 fertilizer。使用 NW 中 20 个可维护格并保留通路。16 wheat + 4 carrot 是低市场方差的管线回归脚手架，不是经济最优配比；melon 与其它 premium 品只在后续生产—价格联合搜索中启用。

> **对齐说明（A4）**：上表是 day-0 规划脚手架，其 "3 hands" 不是 live 固定值。E4 离线网格扫描 `hands ∈ {4,6,8}`；历史 crop-only winner 为 8 hands，统一时间线中的动物 winner 为 4 hands。live 动物策略仍按启动现金逐日爬坡，E4 的 hand 轴是可执行性筛选，不是固定在线配额。

### A.2 参考伪代码

```text
offline preconditions (never runtime assert):
    require CAP_ACTION_SCHEMA, CAP_SELL_SOURCE, CAP_HIRE_TIMING
    require CAP_SHED_ACCESS_CONCURRENCY, CAP_PLANT_ATOMICITY
    require CAP_BUY_USE_ORDER, CAP_UNIT_INVENTORY_CAP

day 0 market:
    BUY_SEED WHEAT 16; BUY_SEED CARROT 4; HIRE x3
    do not schedule newly bought seeds until CAP_BUY_USE_ORDER allows them

each day:
    forecast maintenance, harvest, planting and transport tasks
    H_target = minimum feasible hands under cash/tasks/path/shed/market/slots
    submit HIRE early while reserving critical buy/sell slots

unit priority:
    survival deadline
    harvest before decay or overflow
    shed turnover
    watering yield bonus
    planting and ordinary transport

crop policy:
    keep at most 16 wheat and 4 carrot active in bootstrap L1
    choose cohorts by small interval search; do not assume same-day or 2/day
    every newly planted tile must receive WATER on its planting day
    replant only if the crop can mature and clear before episode end
    disable premium crops/animals/fertilizer/land in bootstrap L1

sell policy:
    sell deep products promptly or on shed pressure
    for any shallow-product experiment, maintain a rolling sell-by schedule
    normally drip-sell shallow products against marginal price and town recovery
    keep projected day-end shed below 90

liquidation:
    continuously recompute sell-by deadlines; start shallow-product clearance early
    reserve turns to route every sellable backpack item through a shed access tile
    keep total shed + inbound within 100; overflow has zero terminal value
    allow deep products to use later high-volume clearance
    at each item's final feasible shed-ready deadline, sell all residual shed inventory even at the floor

fallback:
    emit schema-valid, resource-feasible actions from cached plan  # 现已由 src/agent/degrade.py 实现，见 §C.1
```

### A.3 Hand 与扩地

15 个 hand 默认总成本为每日 1,596。若前两回合分别雇 10 和 5 人，理论新增容量约为 `10×23 + 5×22 = 340`。边际筛选表为：

| 第 H 名 hand | 边际成本/约 23 动作 | 全队日成本 | 连续 30 天 |
|---:|---:|---:|---:|
| 10 | 约 2.4/动作 | 143 | 4,290 |
| 13 | 约 10.1/动作 | 609 | 18,270 |
| 15 | 约 26.5/动作 | 1,596 | 47,880 |
| 16 | 约 42.9/动作 | 2,583 | 77,490 |

筛选条件为 `F_H < A_H_effective × V_action_net`。`V_action_net` 使用联立账本的净边际清算价值，不得抄用 §3.5 的产品毛产值。表中 23 是早雇且任务充足的上界；实际饱和点仍由剩余有效天数、路线效率、任务密度、现金、shed、市场深度和订单槽决定，不能预先锁死为 8–13 或其它固定区间。

> **对齐说明（A4）**：本小节的 10–16 hand 边际筛选仍只是现金/动作充足时的理论上界。重开的 E4 实证网格覆盖 `hands ∈ {4,6,8}`，winner 为 8；10–16 仍未经联合搜索，不属于已部署配置。

扩地阶段搜索 `BUY_LAND` 时点，同时计入种子、hand、路径、shed、清算、weed 和对手供给。买地价格低不等于自动高 ROI，必须比较新增可清算利润。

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
| 2 | `CAP_OPP_FLOW_IDENTIFIABILITY` | 己方连续零市场交易，用公开生产、town 消费、市场库存与余额变化测对手净流量残差；价格触底改以余额方程为主。只标定区间宽度，不要求唯一买卖分解 | T2 | `tests/t2_ledger/test_e6_opp.py`；`tools/calibrate_opp.py`（B.4 实测） |
| 3 | 作物生产次数、未 harvest 衰减、fertilizer 生效边界 | 一次性作物的 WATER 窗口 `[⌈max_yield_day/2⌉, max_yield_day]` 与 max_yield 截断；ongoing 作物的计划事件耗尽；fertilizer 三日窗口且**须当日浇水**方生效；连续 2 日未浇水成 WEED；过 `max_lifespan_step` 后每 2 步掉 1 单位直至 WEED | T1 | `tests/t1_capability/test_crop_lifecycle.py`（10 项，含引擎哈希门；5 个引擎变异全部被捕获） |
| 4 | 价格为 1 时的库存更新、Top-10 截断、异构订单交错 | `price<=1` 的 SELL 不回吐市场库存；`INV-002` 按 `MAX_MARKET_ORDERS=10` 截断且**丢尾不丢头**；异构订单按 `_process_market` 逐 index 交错 | T0 + T2 | `tests/t0_contract/test_schema.py`（`INV-002` 4 项）；`tests/t2_ledger/test_e6_opp.py`（价格触底致盲卖方） |

第 3 条为本轮新增（此前无任何测试触及作物衰减/施肥边界，属真实缺口而非登记遗漏）。第 4 条的 Top-10 截断此前只有一条 `len(market) <= 10` 的**空断言**（输入仅 2 单，恒真），已替换为真实截断/优先级/计数断言。

P2：

- Notebook artifact 与 CLI submission 的一致性；
- 页面文档、PyPI wheel、仓库 master 和线上 replay 的版本差异。

### B.3 结果表

本地已 pin PyPI wheel `kaggle-environments==1.32.6`（wheel 发布于 2026-08-07T17:20:19Z）。wheel 内 `kaggriculture.py` SHA-256 为 `fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf`，经 GitHub contents API 逐字节核对，与 upstream commit `1fa13d78387eb3661b1e621a4f5df150e6c3b646`（"Kaggriculture town rebalance" #1394，2026-08-07T16:42:16Z）**内容完全一致**（39801 bytes）。已实际创建环境并完成 720 回合冒烟；这证明本地运行链可用，但不证明 Kaggle 线上后台部署相同构建。下表的 `version_specific` 表示结论已由该源码哈希确定，升级 wheel 或线上指纹不匹配时必须回退为 `unresolved`。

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

### B.4 实验结果的证据边界

E4/E5/E6 的日期型结果表已迁入 `EXPERIMENT_HISTORY.md §18.2`。B.3 只登记 capability 的源码级结论；当前实验状态、预注册、指标与决策由 `RESEARCH.md` 和对应 JSON 证据负责。历史结果不得因为仍出现在附录或旧提交中而获得生产授权。

## 附录 C：评测与实施

### C.1 性能与冻结阶梯

先测 `t_episode`，再由可用核数决定样本量。在线记录 p50/p95/p99/max、fallback、Error 和 overage；离线先做小样本配对筛选。

线上性能护栏已落地为 `src/agent/degrade.py`（layer 0）：单调整数 `level` = `LADDER` 前缀（`safety` 非 rung，`enabled(SAFETY,*)` 恒 True）；预测触发（`remainingOverageTime` vs `budget.overage_degrade_threshold()`=10s）+ 反应式 latch（回合内墙钟 vs `budget.perf_budget_s[bucket]`，`recover_turns=8`）；L3 deny rung `implemented=False`。已注册进 `tools/boundary_scan.py` 的 `LAYER`，由 `tests/t6_stress/test_degrade.py`（40 tests）覆盖；BLUEPRINT §6/§8 记录设计。

L1 的硬验收仅为：跑满 720 回合、Error/非法动作为零、生产—物流—销售闭环成立、终局库存已按能力清算。L1 不以战胜 starter/random 为必要条件，也不因短期胜率继续调参。

- `L0`：官方 starter；
- `L1`：纯作物参考策略，跑满、合法、可清算；
- `L2a`：最小动物/CARE/wheat/fertilizer 闭环，验证条件化高收益是否兑现；
- `L2b`：动物数量、wheat 自给率、hand 和 fertilizer 联合优化；
- `L2c`：在胜出生产核心上搜索土地扩张时点；
- `L3`：接入市场深度、共享吸收和对手供给情景。

每层同时做广度搜索。候选先经过经济账本过滤，再进行配对 seed 和交换玩家编号的对局；无人通过上一层时先 `widen`，不 `deepen`。

L2a 以后单列 mirror robustness 硬门槛：exact mirror、同 archetype 参数扰动和玩家编号交换均不得出现 Error、不可接受的终局余额下界、浅品价格崩塌或未售库存。Mirror 的目标不是胜率超过 0.5，而是证明策略不会在相似供给下结构性自毁。

### C.2 选择与提交

先用少量配对局估计交换玩家编号后的有效标准差 \(\widehat\sigma_{eff}\)，再计算给定算力下的最小可检测提升：

$$
\mathrm{MDE}(n)
\approx
(z_{1-\alpha/2}+z_{1-\beta})
\frac{\widehat\sigma_{eff}}{\sqrt n},
\qquad
n\approx\left(
\frac{(z_{1-\alpha/2}+z_{1-\beta})\widehat\sigma_{eff}}{\delta}
\right)^2.
$$

在独立 Bernoulli、基准胜率 0.5、双侧 5% 和 80% power 的保守近似下，识别 \(\delta=0.05\) 约需 785 个有效样本；未配对双组比较约再翻倍，配对设计的实际节省由实测协方差决定。若预算只能识别 \(\delta\ge0.10\)，细粒度参数差异由经济账本和消融指标筛选，不送入完整胜率评测。

每个 challenger 在开跑前预注册：冻结代码/配置哈希、对手集合、mirror 专项、配对 seed 生成规则、玩家编号交换、最小与最大配对局数、批次大小、置信水平、晋级边界、futility/淘汰边界，以及 Error、p99、fallback、旧层回归和 shed 损失上限。运行中不得根据中间结果更换 seed、指标或边界。

每个预注册检查点只允许三种结果：

- `promote`：win/draw/loss bootstrap 区间下界超过晋级边界，且所有安全门槛通过；
- `reject`：区间上界低于 futility 边界，或任一硬安全门槛失败；
- `continue`：两者皆否且未达到最大样本；达到最大样本仍未越界则记为 `inconclusive`，不得解释为提升。

`>0.55` 仅是可配置晋级边界示例，不对应固定 90 局或其它统一样本量。若频繁查看中间结果，置信程序必须使用预注册的序贯校正或仅在登记检查点决策。

采用 incumbent/challenger：最近两次提交至少保留一个可恢复的冻结 incumbent，另一个槽只给通过内部门槛的 challenger。每日额度是上限而非目标；截止前预留锁版和故障修复额度，并锁定两版可复现 artifact、依赖和哈希。

线上提交战术必须服从 latest-2 的滚动语义。每天开始先读取官方
`submission-limits --json`，再读取 submissions 状态；不依赖上下文猜测“每天 5 次”。
不得预先分配“五槽战术”或为了穿插而机械重提 incumbent。只要 latest-two 中已有可恢复 incumbent，就保留剩余额度；仅在安全槽即将丢失、artifact 不可恢复或 challenger 已通过完整门禁时执行线上动作。

晋级不能依据刚过 validation 的默认分或单个早期 score；应等待预注册的最小真实
episode 数，使用相同 seed/座位/对手的 paired replay、错误率、p99、fallback、
shed 损失和胜负区间共同判断。由于对手抽样、在线更新和重算，公开 score 不保证
逐次单调上升；失败或不确定的 challenger 应回滚为重提已知 tag，而不是继续堆叠实验。
目标是保持 `[incumbent, best challenger]` 两个可复现安全版本，截止前再锁定
两份独立 artifact。

### C.3 实施顺序

实施顺序只表达依赖，不规定日历；每一步都应产出、降级或停止：

1. Pin wheel、源码 commit 和配置；读源码填 B.3，只对歧义项做最小微测，并测 `t_episode`。
2. 完成 P0 gates；未 verified 的 capability 不进入正式 quota 或候选 `param_grid`。
3. 实现并冻结 L0/L1，验收零 Error、合法动作、闭环和终局清算；L1 不做经济参数精调。
4. 实现最小动物闭环 L2a；若预注册收益或 mirror 安全门槛未通过，回退到深品 ± 限量 melon。
5. 生成整数排程—价格—逐日吸收—动作联立账本，在 L2b 搜索动物、wheat、hand 和 fertilizer。
6. 在胜出生产核心上搜索 `BUY_LAND`、通路、shed 和 weed。
7. 从 Kaggle Code、replay、自有版本和压力 agent 建立带来源/许可/版本/哈希的对手库，校准流量追踪器。
8. 仅在前层稳定后接入市场否定、共享份额、价格恢复、滴卖和清算倒推；若追踪区间或 mirror 指标未改善，冻结简化 L3。
9. 研究方法（轻量 MPC、terminal value、有限 PSRO）仅在规则/账本收益趋缓时尝试。

完成步骤 1–4 后冻结 `MODELING.md v1`。后续结果优先写入附录 B.3（capability）与 B.4（实验结果）和生成账本；只有新证据改变动作合法性、核心策略排序或线上稳定性时才修改正文。所有派生数值必须由同一版本化账本生成，不再手工追加静态表。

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
- **RL**：学习 terminal value、OR baseline residual 或 opponent supply prediction；不从原始动作空间端到端起步。
- **PSRO**：仅在稳定策略池和充足算力下用于离线鲁棒性，不声称求得完整 POSG Nash equilibrium。
- **对偶**：LP relaxation 的影子价值可用于动作、土地、shed、wheat 和 deadline 排序；整数、非凸市场和非平稳对手使 KKT 只适用于凸化子问题。
- **Stackelberg/MPEC**：仅用于离线小规模分析。

上线顺序不由方法名称固定。通常先建立 engine-aligned oracle 与反事实数据，再比较解析规则、CART/GBDT、小型 MLP、滚动 DP 或搜索 residual；只有离线 ranking/regret 与闭环增量均成立，才导出最小在线 consumer。任何在线方法都必须保留确定性超时、cached plan 和 safety；蚁群、整局 MCTS、在线拟合和端到端 RL 不进入当前 submission 热路径。

### D.1 Mechanistic Imitation 与离线计划编译

公开 replay 可以揭示队内长前缀和跨队策略簇，但不能证明存在公共最优脚本。研究对象因此是
“恢复生成动作的 option 与阶段状态”，而不是复制动作。Top-down 只负责提出
`precondition/target/reserve/task bundle/termination/fallback` 候选；Bottom-up
账本、官方环境差分和 paired A/B 负责证伪。固定 opening book 不扩展到 96/161/213，
这些边界仅作为聚类与变点观察点。

OR 求解器作为**离线计划编译器**：CP-SAT/MILP/DP/时间扩展网络联合搜索土地时点、
动物与作物目标、hand、现金储备、销售窗口和任务容量，输出少量带来源与适用条件的
archetype。ONLINE 只执行阶段识别、宏任务查表、Hungarian 分配和局部恢复；禁止每回合
全局 MILP、整局 MCTS、网络或跨 episode 写盘。首个目标不是最大化模型内收益，而是
生成可执行的运输/种植/销售 bundle，并在 strict gate 中击败冻结 incumbent control。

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

深度模型不被原则排除，但需与结构化基线同场比较。只有当数据量、状态交互和表格模型的独立
验证误差显示明确容量瓶颈时，才升级到更深网络；GPU 空闲或模型更复杂不是采用依据。所有 student
必须支持固定版本、内容哈希、输入 schema、确定性推理、超时/异常回退和无需在线依赖的提交导出。
