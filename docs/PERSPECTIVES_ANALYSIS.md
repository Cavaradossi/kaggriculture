# Kaggriculture 多专家视角假设库

> 文档定位：从不同学科生成可证伪的研究假设和可独立求解的子问题。
> 本文不记录当前排名、submission、活动实验、生产配置或实施优先级，也不授权修改策略或晋级。
> 机制事实以 pinned environment、代码和 focused tests 为准；稳定子问题合同见 `PROBLEM_MAP.md`，当前问题与实验决策见 `RESEARCH.md`。

## 1. 使用方法

每条视角只能完成“提出候选解释”这一步。它必须先映射到 `PROBLEM_MAP.md` 的稳定合同，再在 `RESEARCH.md` 转写为字段完整的研究卡片：

```text
可观测现象 -> 机制假设 -> 最小确定性反例/正例
             -> 唯一策略变化 -> 配对闭环评测 -> 接受/拒绝边界
```

Replay 能说明某种行为曾与高分共同出现，不能证明该行为具有反事实价值。公开 notebook、讨论和榜单同理。不同视角得出相同建议，也不构成独立证据。

## 2. 经济学家：动态投资与共享外部性

- 把土地、动物、作物和 hand 看作不同期限、不同流动性的资本品，比较回本期、剩余兑现窗口和机会成本。
- 双方共用市场库存；销售和采购都会改变双方后续边际价格，因此不是价格接受者问题。
- 城镇消费是外生库存吸收过程，应区分已经观测到的需求与未来解锁的不确定需求。
- 可检验子问题：给定生产路径和对手净流量区间，求分批销售、持有和资本再投资的价值差。

拒绝未经验证的简化：用 base price 估整季收益、把高余额等同高胜率、从一场 replay 推断固定最优销售日。

## 3. 量化金融分析师：状态估计、风险与模型失配

- 市场库存是可观测状态，双方隐私库存和未来供给是潜变量；适合做带不确定区间的状态估计，而非单点预测。
- 资产价值应按剩余期限、流动性、市场冲击和清算能力折价。终局未售库存类似到期归零的非流动资产。
- 比较候选时同时观察配对胜率、game margin 分布、CVaR 和 severe-loss rate；单局最低值不是稳健风险量。
- 使用 walk-forward 思路：按时间冻结 replay/catalog，防止把后见信息泄漏到验证集。
- 可检验子问题：预测区间的覆盖率是否足够、consumer 对预测误差是否稳定、风险调整后的 paired improvement 是否为正。

拒绝未经验证的简化：把公开 ladder 分数当平稳收益序列、用同一批 seeds 反复筛选后仍称 holdout、把高 fidelity 蒸馏等同策略价值。

## 4. 期货交易员/做市与执行交易：库存风险和市场冲击

- 每次订单都会沿价格曲线移动库存，决策对象是整条成交路径，不是屏幕上的单一报价。
- 生产计划形成未来供给敞口；对手农场公开部分相当于可观察的未来到期量，但收获、搬运和出售仍有执行风险。
- 抢跑、延迟、分批成交和交叉品类资本轮换都可能有价值，也可能因双方同时反应而失效。
- 做市视角强调 inventory risk：不能只追求高平均售价，还要约束 shed、背包、订单吞吐和终局清算期限。
- 可检验子问题：在确定性市场微场景中验证 front-run/withhold 的充分条件；随后再测试对手感知 consumer。

拒绝未经验证的简化：看到对手先卖就断言其预测了我方库存；固定 day9-11 清仓；把 scripted bot 的名字当作行为差异证据。

## 5. 游戏系统与机制设计师：动作经济与策略反制

- 真正的技能面来自资本、动作、空间、仓储和共享市场的耦合，而非单项 ROI。
- 固定开局可以压缩早期决策，但也可能暴露可被针对的供给和资本轨迹。
- 应寻找设计者设置的约束钩子：日界、维护期限、产量上限、土地顺序、shed 入口、订单顺序与价格地板。
- 可检验子问题：哪些状态变量足以区分需要不同宏策略的局面；哪些行为会被对手单边利用。

## 6. 应用数学家：随机动态博弈与近似分解

- 完整问题可写成有限时域、部分可观测的双人随机动态博弈；线上精确求解不可行。
- 可按时间尺度近似分解为日级资本承诺、回合级任务执行和市场反馈，但必须检验层间耦合误差。
- 价格曲线和确定性生命周期可解析；杂草、商店解锁、对手行为和执行失败形成不确定项。
- 可检验子问题：状态压缩是否保持关键转移；terminal value 是否校准；滚动时域相对 production control 是否有 oracle gap。

## 7. 运筹学专家：资源约束调度与滚动优化

- 单位是机器，浇水、喂养、采收、搬运和建造是带先后关系、地点和 deadline 的任务。
- 单回合 Hungarian 只解决当前指派，不自动解决跨回合连续性、未来 deadline 或资本承诺。
- 可拆成时间扩展网络、resource-constrained shortest path、库存 DP、滚动时域 MILP/CP-SAT 等子问题。
- 可检验子问题：微型场景中计划器的转移是否与 engine 等价；mission 连续性是否减少无效移动且不遗漏高优先任务。

算法外形不是机制正确性证明。任何 oracle 必须先在可枚举小场景与 engine 逐动作对齐。

## 8. 人工智能工程师：分层策略与离线学习

- 线上 1 秒限制适合轻量状态机、规则树、查表和有硬超时的短 horizon 规划。
- 学习可以放在线下：对手供给区间、terminal value、option selection 或策略蒸馏；线上只消费小模型。
- 结构化状态与离散 macro 适合先用 CART/GBDT 建 option value/ranking 基线；模型应学习 engine rollout 的反事实 value 或 regret，而不是只拟合 replay 动作。
- EM 混合模型可估计对手 archetype，HMM/Baum-Welch 可估计局内 phase/regime；聚类稳定性、可辨识性和 walk-forward 校准通过后，posterior 才能作为对手预测或市场 consumer 的输入。
- 完整 env、对手私有库存和搜索 value 属于 privileged teacher feature，不能泄漏给在线 student；训练数据必须按 episode/seed/生成器/时间分组切分。
- 蒸馏前必须证明教师相对 production control 有独立闭环增益。模仿动作只能学行为分布，不能自动获得价值标签。
- 可检验子问题：教师 oracle gap、terminal ranking/regret、蒸馏 fidelity、EM/HMM posterior 校准、蒸馏后闭环价值、分布外 fallback。

多数表、CART、GBDT、小型 MLP 和深度模型应按独立价值与成本比较，不按复杂度预设胜负。端到端
RL 不是原则上错误，但在模拟吞吐、动作空间和剩余赛期不足时机会成本很高。

## 9. ACM-ICPC/IOI 算法视角：精确子问题与复杂度

- 市场批量成交可做精确前缀积分；任务分配可用匹配/最小费用流；deadline 可用时间扩展图；资本选择可用带资源约束 DP。
- 10x10 地图使最短路本身很便宜，困难在动态任务、重复移动、任务依赖和跨回合状态。
- 优先建立不变量、边界条件和最坏时间；所有优化保留 schema-valid fallback。
- 可检验子问题：同回合资源预留、订单前缀现金可行性、终局清算调度、mission 有效性。

## 10. IMO/理论分析视角：上界、支配与反例

- 用动作、土地、现金、shed 和剩余时间分别构造上界；最小上界指出当前 binding constraint。
- 对单调价格路径、生命周期和 deadline 建立局部支配关系，用来剪枝而不是直接声称全局最优。
- 每个“显然更好”的策略都应寻找最小反例，例如多雇 hand、提前卖、扩大土地或维持资产。
- 可检验子问题：特定假设下的 break-even day、最大可清算量、某动作序列的交换论证。

只有明确列出假设并由源码/测试证明的命题才可称为定理；离线网格 winner 和 replay 共识不是定理。

## 11. 数学建模竞赛视角：证据分层与敏感性

- 建立机制模型、校准参数、做灵敏度和情景分析，并报告假设失效时结论如何变化。
- 输出 Pareto 前沿和 binding constraints，而不是单个“最优配置”。
- 区分源码确定量、版本相关量、replay 估计量和 provisional 假设。
- 可检验子问题：结论对商店路径、对手流量、任务效率和市场冲击的敏感性。

## 12. Kaggle 竞赛专家：评测、泄漏和线上治理

- 优化目标是对真实对手分布的胜率；公开动态分数只是带时间戳的外部观测。
- train/validation/holdout 必须互斥；反复查看同一 seeds 会形成实验过拟合。
- 公开 Code 和 Discussion 是假设来源。标题、票数和作者自报分数不证明代码强度，应下载、审计许可、固定版本并闭环复验。
- latest-two 至少保留一个可恢复 incumbent；上传 challenger 后等待至少 2 小时（CLI `date` 为 UTC）和足够对局；禁止按分钟轮换。单场公开败局不锁定分数上限。
- 可检验子问题：评估器正控/负控/空控、seat bias、真实 frozen incumbent、候选相对 control 的 paired improvement。

### 12.1 社区情报作为假设来源（2026-09-15）

用户转述的小红书评论、玩家对话和官方讨论区入口已登记为
`replay_catalog/references/community-intel-2026-09-15.json`
（`kind=community_intel_unverified`）。该记录只有假设生成用途；Kaggle discussion
页面本轮未能独立抓取评论正文，因此不得把其中任何身份、方法或排名说法写成已验证事实。

这批情报与本仓现有模型大体同向：

- 高分方案常见形态可能是“开环底盘 + 分支 / 状态函数 overlay”，而不是完整在线搜索或动作序列拼接。
- Replay 主要用于找失败形态、阶段分歧和可证伪假设；不能把高分 replay 行为直接当反事实价值标签。
- 端到端 RL 仍然不是当前主线：轨迹长、奖励稀疏、线上 1 秒预算和剩余赛期都使机会成本过高。
- 更可行的学习形态是局部、离线、可导出的组件：特殊节点判断、buy/sell/procurement 参数、terminal value、branch selector、对手供给区间或小型规则树。
- 规则驱动动态执行器必须把 p95/p99 时间、fallback 和 schema-valid 安全作为一等验收项；“动态”本身不构成价值证据。
- 公开/社区提到的复制与衍生现象，以及各队频繁替换已提交版本的情况，提示我们继续先做源码/载荷/行为去重，再做天梯或机制归因。（只取结论，不记录任何操作性细节。）

可转写为研究卡的最小形式不是“研究 RL”，而是：

```text
一个特殊节点 -> engine 反事实标签 -> 小模型/规则树/表格策略
              -> 确定性 fallback 与时间预算
              -> 单一行为差异闭环评测
```

若配不出几分钟内可跑的反事实标签或聚焦确定性测试，该方向保持 `SPECULATIVE`，
不得进入缝合或上传流程。

### 12.2 Kaggle discussion refresh（2026-09-16）

Kaggle discussion recent-comments 通过 CLI 抓取，登记为
`replay_catalog/references/community-intel-2026-09-16-kaggle-discussion.json`
（`kind=community_intel_unverified`）。新增信息没有推翻 §12.1，反而加强了几个
边界：

- 社区 RL 信号已经出现，但公开说法中的规模是数亿 environment steps，且仍主要是
  静态对手、低于强 tape 经济或缺少 held-out league 验证。它支持“局部/宏动作
  学习值得探索”，不支持当前直接开端到端整局 RL。
- 有人把 RL 改写成“每天选计划，交给确定性执行器”，这与本仓的 bounded
  macro-action / parent continuation 方向一致。可检验形式应是固定宏动作菜单、
  engine counterfactual label、未见对手族验证。
- 数学优化/搜索的主要失败点仍是耦合：种植、喂养、路径、现金、库存、劳动力和共享
  市场互相影响。只调一组加权系数或局部目标，容易变成不可归因的炼金术。
- P&L/replay 工具必须 ledger-aligned：wheat 作为饲料的机会成本、动物价值、雇工
  成本、shed overflow、starvation 和 market timing 不能拆成独立 crop revenue。
- opponent copying 的有用形态不是逐动作复制，而是延迟 market-supply signal、近镜像
  fingerprint 和 sale-timing counterplay；任何这类 overlay 都必须保留 financing-chain
  safety，并做族外保护集。

## 13. Codex 综合视角：把问题编译成可审计决策

各专家视角最有价值的共同点不是某一条策略，而是一条研究编译链：

1. 从 mechanism、replay 或公开代码产生一个解释。
2. 把解释拆成一个可独立求解的标准子问题。
3. 用 pinned engine 的最小场景验证状态转移和边界。
4. 只实现一个行为差异，并绑定可恢复的 control。
5. 先证明评估器能测出已知正负差异，再运行 outcome experiment。
6. 用配对闭环证据决定该实现，不把一次失败扩大成整个 family 的否定。
7. 将当前结论登记到 `RESEARCH.md`，完成细节归档到 `EXPERIMENT_HISTORY.md`。

这一视角特别警惕三种伪进展：算法类名存在但模型语义不等价；对手矩阵有多个名字但行为相同；统计量名为 win-rate 实际只比较自身余额。

## 14. 可优先解耦的标准问题目录

| 比赛问题 | 标准问题 | 首个正确性证明 |
|---|---|---|
| 单位到任务 | 最小费用匹配/时间扩展流 | 微型任务序列与 engine 逐步一致 |
| 跨回合任务 | 带 deadline 的 mission scheduling | 目标有效、失效、抢占三场景 |
| 土地/动物/作物承诺 | 资源约束 DP/滚动时域规划 | 现金、动作、shed、维护均守恒 |
| 分批销售 | 有市场冲击的库存控制 | 逐单位报价和成交前缀一致 |
| 对手供给 | 区间状态估计/分类 | 覆盖率、宽度、错误预测压力测试 |
| 终局清算 | deadline inventory liquidation | 可搬运、可入仓、可下单量精确 |
| 策略蒸馏 | imitation + policy evaluation | 教师有 oracle gap，学生闭环复现 |
| Terminal/option value | CART/GBDT/小型 MLP | 独立生成器上的排序、regret、校准与 OOD fallback |
| 对手 archetype/phase | EM mixture / HMM | 初始化稳定性、BIC/时序验证、posterior 覆盖与闭环 consumer 增益 |
| 局部计划替换 | 精确自子模型 + **支配证书**（见 `MODELING 附录 D.3`） | 证书在微型场景与 engine 逐步一致；**共享市场不在证书范围内**，故只保证"不退化"不保证"更强" |

本表与稳定合同的主要对应关系为：单位到任务 -> `ROUTE-01`/`ASSIGN-01`，跨回合任务 -> `SCHED-01`，资本承诺 -> `ECON-01`，分批销售 -> `MARKET-01`，对手供给 -> `OPP-01`，terminal/option value -> `VALUE-01`，策略压缩 -> `DISTILL-01`。本文可以提出新方向，但不得复制合同或维护当前状态。

优先级不在本文固定。研究负责人根据 `RESEARCH.md` 当前证据、剩余时间和实验成本选择下一题。
