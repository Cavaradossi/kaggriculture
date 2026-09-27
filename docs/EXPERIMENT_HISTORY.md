# Kaggriculture Experiment History

> Owner：已完成研究的检索与解释；当前状态只见 [RESEARCH](RESEARCH.md)。
> 时间轴仍可检索，新增路线、失败阶段、可复用资产和重开条件。原始记录按路线分卷保存，不重写当时结果。

## 如何读取

先按路线定位，再用卡 ID、submission ID、commit 或工具名搜索分卷，不必通读全部档案。
原文中的“当前”、`PLAN_READY`、关闭路线或下一步指令是历史事实，不是现行授权。

历史卡的方法族、决策范围和部署形态索引见
`replay_catalog/references/research-method-classification.json`。该索引只做
可追溯归类，不改变原卡结论；无法从证据确认的字段保留为未知，不按卡名猜测。
部分记录缺合格外部来源或含过时排行榜，只能定位待核实材料，不能直接引用数字。
引擎机制按 pin 保持有效，对手池和榜单按 [REPLAY_GOVERNANCE](REPLAY_GOVERNANCE.md) 判断时效。

## 路线索引

| 路线 | 主要问题 / 定位标签 | 判读与复用 |
|---|---|---|
| [规划与执行](#route-planning) | 产能、整季计划、任务队列、路径、P2/P5、tape factory | 区分计划可行、实际执行与竞争收益 |
| [选择器](#route-selector) | continuation / value / final-route selector | 库内天花板不代表库外上限；现金资助线不等于零价值 |
| [策略学习](#route-learning) | BC、PPO、distillation、baked policy | 训练失败、表示、教师接口与协议缺陷分别记录 |
| [市场与修补](#route-market) | h5、R95/R97、sale race、cashflow、market-order | 同包优势不等于某模块因果收益 |
| [开源复现](#route-oss) | King、0909、V39–V53、OSS inventory | 血缘、行为、训练方法和线上强度分别建证 |
| [基础与审计](#route-foundation) | engine、replay、evaluator、power、组合评审 | 工具与结论分开；基础门通过不授权上传 |
| [上传台账](#route-submissions) | 实际上传、包恢复链、latest-two 观测 | 不设独立历史卷：逐上传事实只在 [SUBMISSIONS](SUBMISSIONS.md) 记一次 |
| [评测与审计工具](#route-tools) | 仪器接线、门禁、仓库卫生、登记脚本 | 不设独立历史卷：工具合同与在册状态见 [BLUEPRINT](BLUEPRINT.md) §4 |

<a id="route-planning"></a>
### 规划与执行

[完整原记录](history/planning.md)。重点串联早期 option consumer、录回放工厂、磁带变体与重排、
任务队列/任务链和整季计划（第14–19卡）。跨期旧 §16 施工记录在
[foundation 分卷](history/foundation.md#eh-052)，保留原编号。
可复用：引擎会计、录回放恒等、实际 submitted action 记录、任务与库存衔接诊断。
重开须有新的选项生成或执行合同，证明账面任务能实际完成；一次失败不证明规划族耗尽。
第19卡“永久关闭计划编译”原文保留；维护更正为仅覆盖当时未完成畜牧链的实现。

<a id="route-selector"></a>
### 选择器与价值学习

[完整原记录](history/selector.md)。第20卡估计有限库后见价值，第21卡检验浅树与粗粒度策略梯度；
第28卡在另一固定尾段库止于资助门。它们没有覆盖所有状态表示与策略空间。
可复用：反事实标签、弃权/恒等基线、库去重、按 seed 聚类比较。
重开须明确新增状态/选项、可用观测与独立验证；“未过 +2000 现金资助线”不等于“对胜率无影响”。
第28卡在 commit `f54c793`，路径 `src/agent/experiments/results/final_route_selector_20260921/decision.json`；
未合入 main；注册门槛文字差异见当前 RESEARCH。

<a id="route-learning"></a>
### BC、RL 与蒸馏

[完整原记录](history/learning.md)，早期高容量 student / residual distillation 另见
[pre-King 卡片](history/foundation.md#eh-066)。核心方法框架见 [MODELING](MODELING.md)。
第22卡模板吞吐与假设训练局数不构成神经策略一般不可行的证明。
后续分支的小网络低延迟和闭环学习失败是两类不同证据：

| 卡 | commit / results 后缀 | 失败阶段与可复用资产 |
|---|---|---|
| 24 BC | `d6f3450` / `bc_ppo_tape_executor_20260921/decision.json` | 学生分布产出坍塌；候选枚举、训练/纯 Python 导出可复用，本卡未跑 PPO |
| 25 PPO | `c656662` / `ppo_from_bc_executor_20260921/decision.json` | 未学成完整生产链；评测失败保留，训练镜像路径缺陷须披露 |
| 26 shaped PPO | `ecbb1ad` / `shaped_horizon_ppo_20260921/decision.json` | 塑形未救回该候选；不能泛化到其他表示/协议 |
| 27 on-policy distillation | `58dce02` / `onpolicy_distillation_20260921/decision.json` | 可标率不足，未做 DAgger 聚合；修复并披露前两卡 WorkerState 导入缺陷 |

路径前缀是 `src/agent/experiments/results/`；未合入 main，使用 `git show <commit>:<path>` 阅读。
重开须改变并验证任务意图、历史/记忆、可标域、动作语义或训练对手，不能只增加局数。
失败不证明 RL 无效；公开推理件也不证明完整训练流程或 top-tier 使用比例。

<a id="route-market"></a>
### 市场、现金流与局部修补

[完整原记录](history/market.md)，含 h5 release、Pipe7 sale race / R95、终局现金与卖单修补。
可复用：逐事件现金归因、确定性恒等校准、区分工具故障/未触发/效果不足的停止阶段。
第23卡 commit `422e80d`，`src/agent/experiments/results/market_order_policy_layer_20260921/decision.json`，
小额现金正增益未过资助线；不等于已测胜率增益，也不等于零效应。
重开须说明新机制、父包接口与功效；包级关联不能给某个修补独立归因。

<a id="route-oss"></a>
### 开源复现与机制血缘

#### 2026-09-23 OSS-Direct / OSS-Compose 双路线制度化与 V7-M1 组合负例

开源 intake 现固定拆成两个独立产物：`direct_candidate` 负责完整包的恢复、
去重、整包筛选和发布；`module_harvest` 负责模块边界、接口、fallback、冲突
和迁移测试。两者共享血缘与证据，但一个失败不覆盖另一个，具体制度见
`docs/STRATEGY.md §5`、`docs/BLUEPRINT.md §OSS intake and semantic dedup contract`
和 `docs/OPEN_SOURCE_COMPARISON.md`。

对 Pipe18 叠加 reactive-v7 市场层的既有候选
`ART-V7-M1-ONTO-PIPE18-20260923` 做了组合归档：本地相对 Pipe18 为
`13/0/3` seed clusters、Wilson lower `0.570`，但相对 V50 为 `14W/0D/2L`，
而 Pipe18 parent 同块为 `16W/0D/0L`；线上 submission `56470272` 在
`2026-09-22T17:20:24.7720555Z` 观察为 `COMPLETE`、publicScore `600.0`。
结论是条件性收益，未形成稳健组合，不能晋级或上传替换。

2026-09-23 重新运行策略模块注册表后，V50 的 `combo-pool` 大小为 `0`：
安全层、订单层、funded opening 和 day-11 sheep 已在 V50，anti-wheat-shock
接口阻塞，其余候选尚未完成 V50 单模块迁移或仍属
`INCONCLUSIVE_LOW_POWER`。因此本轮没有合法的 V50 组合可继续装配；下一步
必须先为一个未测试模块建立新的、单独预注册的 V50 迁移卡。证据见
`src/agent/experiments/results/oss_compose_v7m1_20260923/decision.json`。

随后按操作者纠正，将目标切换为同一 `0909/V45` 家族，而非要求跨血统。
该家族的共同 `family_id` 为
`tape-shoprouter-first2shops144-plan648-13`，从 `0909 -> V39 -> V42 ->
V43 -> V44 -> V45 -> V46 -> V49`。以 V39 为共同父包，从已审计的 V41
边界提取器重新生成 5 个候选，包含 funded opening、grain priority 和
service credit 的单模块及组合版本。

在源锁定 V45、seed `7000,7001`、双座位快速筛选中，5 个候选均为
`0W/0D/4L`、零 crash；A/C/D 在该面板行为相同，B/E 形成另一组由 opening
模块造成的行为分层。结论是“同族组合已真正执行，但本批没有 survivor”，
不是“同族没有可组合模块”。完整结果见
`src/agent/experiments/results/oss_compose_0909_v45_family_20260923/decision.json`。

[完整原记录](history/oss.md)。V44/V45 因果表述、确认口径和 tag 恢复限制已在历史记录中更正；
V53 上传备注保留在 [原 OSS refresh](history/oss.md#rs-074)，上传瞬间状态不当作当前值。
可复用：静态提取、载荷哈希、DAG、家族指纹、隔离加载和包级比较。
重开条件是新增可执行行为、可靠来源/许可及相对当前控制的可检验差异，不是作者名或版本号。
源码相同、共享载荷、行为相似、闭环等价是不同关系，合同见 [OPEN_SOURCE_COMPARISON](OPEN_SOURCE_COMPARISON.md)。

#### V7-M1（OSS-Compose 的第一次尝试）失效机制核查

**路线定义（操作者更正）**：`v7m1-onto-pipe18` 是 OSS-Compose 的**第一次尝试**——
把 reactive-v7 的改进移植到 pipe18。尝试之后，操作者提出 OSS-Compose 的真正构想：
**把现有本地开源代码的改进层/模块通过消融实验解耦出来，再对改进层/模块做排列组合，
利用已有开源代码造出本地最强**。因此"OSS-Compose 无一成功"指的是**这条构想下的实验**
（见下节 0909/V45 家族那批），不是指 v7m1 本身。本节只核查 v7m1 这一次尝试。

操作者质疑该路线存在蹊跷。本轮对已归档的 `ART-V7-M1-ONTO-PIPE18` 做了实现级核查。
方法是直接加载 `.research/v7_onto_pipe18/main_on.py` 并插桩运行（seed 7300，对 V53，
单局 719 步），而不是只读源码。

**先排除的两个怀疑**：

- **挂载是真的**：`_V7_PORT_PARENT_AGENT = agent` 之后重新定义 `agent`，并在返回处
  `return v7_port_apply(observation, _v7_act)` ⇒ 模块确实接在链条末端，不是"定义了没调用"。
- **`_future_market` 不是惰性的**：该预测器依赖 `impl.chassis.players[player].get("route")`
  与 `impl.chassis.routes[route][step]`，实测解析 **1377 / 1378 次**（唯一一次 None 出现在
  step 717 的边界）⇒ `advance_sales` 拿得到父包磁带的未来市场，不是空转。

**真正的失效点（两个，互相叠加）**：

1. **`frontload` 的前置条件在 pipe18 上很少成立。** 其第一行是
   `if not isinstance(market, list) or len(market) < 2: return market`。
   实测 pipe18 每步的 market 订单长度分布：**0 个占 290 步、1 个占 233 步**，
   **≥2 个仅 196 步（27.26%）**，全程均值 **1.409**。
   ⇒ 无论 v7 的排序规则多好，**72.7% 的步骤它在结构上就无法触发**。
2. **`advance_sales` 的商品白名单覆盖不到 pipe18 的订单主体。** v7 的
   `PREMIUM = ('STRAWBERRY','WOOL','EGG','MILK','MELON','CARROT','TOMATO')`，
   而同一局 pipe18 的订单构成是 **WHEAT 247 笔、FERTILIZER 129 笔**——
   两者**都不在白名单内**，合计占全部订单的约 52%；白名单内最大项 STRAWBERRY 仅 70 笔。
   ⇒ 提前卖出逻辑对 pipe18 最主要的两种商品**根本不适用**。

**两者叠加后的观测**：`_V7_PORT_REPORT = {"calls": 719, "changed": 36, "errors": 0}`
⇒ 每步都调用，但**只有 5.0% 的步骤真的改动了 market 列表**，零错误。

**结论（机制，不是实现缺陷）**：v7 的该模块是**在 v7 自己的动作分布上调出来的**
（每步多订单、以高价商品为主），移植到 pipe18 后，它的触发前提（多订单步 + 高价商品）
在目标父包上大面积不成立 ⇒ **结构性半失效**。这与本仓反复出现的
"抠出来的块脱离原包即失效"是同一个病灶，只是这次把触发率量了出来。

这也解释了三处此前看起来矛盾的结果：本地对 pipe18 略胜（那 5% 的改动均值略正）、
但对 V50 从父包 `16-0` 掉到 `14-2`（改动在某些世界是噪声甚至有害）、
线上 submission `56470272` 长期低于 pipe18（5% 的改动不足以稳定取胜，反而引入方差）。

**可迁移的门（建议写进后续 OSS-Compose 预注册）**：模块迁移在跑任何胜负面板之前，
必须先报 **触发条件在目标父包上的成立率**（本例应为：订单数 ≥2 的步骤占比 27.26%、
白名单商品占比约 48%）。成立率过低时，零效应应判为
`INERT_PRECONDITION_NOT_MET`，而不是"模块无效"——两者对后续决策的意义完全相反：
前者应换父包或重写接口，后者才是否定该机制。

**遗留两点**：① `main_on.py` 未带 ATTRIBUTION 头（`main.py`/`main_m1_on.py`/
`main_m12_on.py` 均有）⇒ 需确认最终隔离包用的是哪个变体，若用的是无头版本则归属声明缺失；
② 本核查只跑了单局（seed 7300 对 V53），触发率应在多 seed 上复核后再作为门槛数值写死。

#### OSS-Compose 本体（0909/V45 家族消融解耦与组合）为何"无一成功"

对 `CARD-OSS-COMPOSE-0909-V45-FAMILY-20260923` 做复核。该批以 **V39 为共同父包**、
从 V41 边界提取器再生成 5 个候选（A 裸父包 / B funded+atomic opening / C grain priority /
D service credit / E 全组合），结论记为 `NO_SURVIVOR_ON_FAST_SCREEN`、5 个候选对 V45 全为
`0W/0D/4L`。**复核发现三处，其中两处是实验设计问题，不是"组合思路不行"。**

**① 对照选错，真实增量被已知事实淹没。** 5 个候选里 **A 是裸父包、modules 为空**，
而 A 对 V45 同样是 `0W/0D/4L`。V39 是 V45 的祖先（0909 → V39 → V42 → V43 → V44 → V45），
V45 更强本就是已知的。⇒ 用**后代 V45** 当对照去评估"V39 + 模块"，结果全部被
"V45 ≫ V39"主导，**模块的增量根本没有被测到**。decision 自己也写了
"not sufficient to close the family or claim a general module failure"，
但 verdict `NO_SURVIVOR` 的措辞容易被后续读成"组合失败"。

**② 用"裸父包 A"当对照重算，真实图景完全不同**（免费，无需新对局；
直接读 `oss_compose_v45_family_20260923_{A..E}_fast.json` 的 `mean_reward` 与逐 seed margin）：

| 候选 | mean_reward | Δ vs 裸父包 A | 逐 seed 差（7000 / 7001） | 判读 |
|---|---:|---:|---|---|
| A 裸父包 | 110264.0 | — | — | 基线 |
| C grain priority (r127) | 110264.0 | **0.0** | 0.0 / 0.0 | **零效应** |
| D service credit (r127+r128) | 110264.0 | **0.0** | 0.0 / 0.0 | **零效应** |
| B funded+atomic opening (opening_v41+r124) | 94656.5 | **−15,607.5** | −767 / −752 | **显著有害（约 −14%）** |
| E 全组合 | 94656.5 | **−15,607.5** | −767 / −752 | 与 B 逐字相同 |

**③ 零效应是"结构性惰性"，不是没接线。** 三个独立证据：
- 文件确实不同：A 2852 行 → C 2950 → D 3097（模块代码追加在末尾）；
- 接线确实存在：`_R127_PARENT = agent` 后重定义 `agent`、末尾 `agent = globals().pop('agent')`，
  与 v7m1 同一 monkey-patch 模式；
- **模块确实在执行**：实测 `seed 7000` 单局后 `_R127_REPORT` 有 **106** 个键、
  `_R128_REPORT` 有 **120** 个键，`_R127_STATES` 也记录到 `step 718`；
  但 **C / D 的终局现金与裸父包 A 逐字相同（139513 / 143314）**。
⇒ 结论：代码在跑、遥测在记，**输出零改变**。加上 **E 与 B 完全相同**（E 多挂了 r127/r128
却没有任何差别），可判定 r127/r128 在 V39 上惰性。

**综合**：这批实验"无一成功"的真正原因是 **对照选错（掩盖信号）+ r127/r128 惰性 +
r124/opening 有害 + 只有 2 个 seed / 4 局的低分辨率**，**不是"模块组合这条路不成立"**。
它与上一节 v7m1 是**同一病灶**：模块在来源包（V41 / v7）上有意义，迁到目标父包
（V39 / pipe18）后触发条件不成立或本身有害。

**重做该批的最低要求**：① 对照改为**裸父包 A**（机制归因），另设"在槽最强包"作晋级对照，
两者不可互相替代；② 对每个模块先报 **telemetry 的 changed 计数**，为 0 即判
`INERT_PRECONDITION_NOT_MET`，不要进胜负面板；③ seed 扩到 ≥8 簇再谈 survivorship。

#### telemetry 门实测（零对打局，已执行）

按上述要求 ② 实跑了该门：**不打任何胜负对局**，只把每个候选对 PASS 单独跑一局
（seed 7000，前 199 步），然后读模块 report 的 confirmed 计数，并与裸父包 A 做
**逐动作序列比对**。全程约 20 秒。

| 候选 / 模块 | 与裸父包 A 不同的步数 | 模块 confirmed 计数 | 判定 |
|---|---:|---|---|
| C `r127` grain priority | **0 / 199** | `priority_grain_confirmed=0`、`priority_grain_shortfalls=0` | **INERT_PRECONDITION_NOT_MET** |
| D `r127`+`r128` service credit | **0 / 199** | `service_swaps_started=0`、`service_swaps_completed=0`、`sale_credit_confirmed_units=0` | **INERT_PRECONDITION_NOT_MET** |
| B `r124` funded atomic opening | **1 / 199** | `opening_day1_hires_confirmed=3`、`opening_day1_hire_shortfalls=0` | **生效，但有害** |

**两点值得记下**：

1. **`r124` 只改了 1 步就造成 −15,607.5。** 那一步是**首日多雇 3 人**。
   这与本仓早先 `CARD-TAPE-VARIANT-ROLLOUT-SEARCH` 测到的量级完全吻合
   （"每天多雇 1 人 −14,042"、"第 1 天不买动物 −65,786"）⇒
   **早期人力/采购结构的改动在本引擎上是极端敏感的**，不是该模块独有的问题。
   今后任何"改开局"的模块都应按此先验先做小样本否定。
2. **该门的性价比极高。** 判定 3 个模块只需 4 个单局（约 20 秒），
   而原批为了得到同样的结论跑了 20 局胜负对打却**没能得出**（因为对照选错）。
   ⇒ 顺序应当是：**telemetry 门 → 只让通过门的模块进胜负面板**，而不是反过来。

`opening_v41` 未产生独立的 report 字典，其效果无法从该门单独分离，
只能与 `r124` 合并观察（B 与 E 逐字相同也说明这个开口只由 `r124` 一侧驱动）。

#### 同一道门用在当前最强包（pipe18 / V53），并修正门本身

对 `pipe18` 与 `V53` 各跑了该门（seed 7000，720 步）。
完整包没有外部父包可 diff，因此改为**直接读每个内建层的 confirmed 计数**。

**⚠️ 先说对门本身的修正（重要）**：先用 PASS 对手跑了一遍，随后用**真实对手**
（pipe18 vs V53）复核，发现 PASS 版**会漏检对抗性层**——`_RACE_REPORT` 对 PASS 时
计数全 0（判惰性），真实对局下却是 `race_clone_turns=458`、`race_horizon_turns=458`；
`_V9_RACE_REPORT` 也从 `rival_sales=13 / leads=11` 跳到 `127 / 37`；
`_OR2_REPORT` 从 `rival_sold=75 / reordered=14` 跳到 `rival_harvest=1441 / rival_sold=1225 / reordered=30`。
⇒ **该门必须用真实对手跑，PASS 只能用于"完全不依赖对手"的层。** 下面是真实对局版。

| 分类 | 层 |
|---|---|
| **两侧都活跃（24）** | `_CA` `_CH` `_E334` `_OR2` `_R36_SALE` `_R37` `_R44` `_R46` `_R51_INPUT` `_R51_WAREHOUSE` `_R70` `_R85` `_R95` `_R97` `_R127` `_RACE` `_RELEASE` `_SR` `_V219` `_V231` `_V44Y` `_V92_P` `_V9_COURIER` `_V9_FERT` |
| **仅 pipe18 活跃（6）** | `_ALT` `_CL` `_E402` `_E410` `_IG` `_V9_RACE` |
| **仅 V53 活跃（9）** | `_ADV` `_E352` `_E353` `_OPEN` `_PG` `_R124` `_R128` `_R148` |

（pipe18 侧 30 层活跃，V53 侧 32 层；终局现金 pipe18 122352 对 V53 121966，本局差 386。）

**三点判读**：

1. **`_ADV_REPORT` 是 V53 独有且活跃的核心层**（`adv_units=82`、`adv_turns=30`、
   `front_turns=20`），而 pipe18 根本没有这一层 ⇒ 这正是 v7m1 想移植的
   `advance_sales → frontload` 的**原产地**。它在 V53 上真的在做事，
   移植到 pipe18 后只触发 5%，与前述惰性结论一致。
2. **pipe18 的独门是对抗侧的 `_V9_RACE`（`rival_sales=127`、`leads=37`）与 `_IG` `_CL` `_ALT`**，
   V53 没有。⇒ 两个最强包是**靠不同的活跃层取胜**，不是同一套机制的强弱差别。
3. **`_V44Y` 两侧都活跃**（pipe18 `reorder_gain=181 / 12 turns`），说明重排收益是共同底盘能力。

**可操作结论**：若要做 OSS-Compose，候选模块应从**上表的"仅某侧活跃"**里挑
（那里才是两包的真实差异所在），而不是从两包共有的惰性层里挑。
且任何候选在进胜负面板前，都要先用**真实对手**跑这道门。

#### "OSS-Compose 无一生还"的来龙去脉与三层因果

**先把目标说准（操作者更正）**：起点不是凭空做组合。起点是发现
**`aurax7/kaggriculture-shop-router-reactive-v7` 能打赢 pipe18、却打不赢 V50/V53**
的非传递现象，目标是造出一个（暂定名 `adjust`）**同时打赢 pipe18、V50/V53 与
reactive-v7** 的包。首轮尝试即 `sub-v7m1-onto-pipe18-isolated.tar.gz`（`56470272`），
线上表现不佳；随后做了大范围 OSS-Compose 的拆解/迁移/组合/消融，**无一生还**。

**第一层：非传递循环确实成立（有记录）**
`docs/OPEN_SOURCE_COMPARISON.md` 记录：reactive-v7 对 pipe18 为 **16 胜 0 负**、
对 farmer-wheat 15 胜 1 负；但**在异构保护集上对 V53、V50、Peak Farm、Countering
均明显退化**。结合本仓既有的 pipe18 对 V50 `16-0`，循环 **v7 > pipe18 > V50 > v7** 成立。

**第二层：为什么"挪过来的模块"不起作用——本仓其实早就测过**
`docs/RESEARCH.md` 第31卡（分支 `exp/win/program-overlay-mutation`，
`DECIDED_SMALL_BATCH_NO_GAIN`）已给出三条实测：

| 第31卡结论 | 与本轮 OSS-Compose 的对应 |
|---|---|
| 动工人的 M1：对两个考官 **−11~13% 大负**，原因是**田块动词作用于脚下格，挪动闲置工人会把该工人后续所有磁带动词重锚到错误地块** | 对应 `r124`：首日多雇 3 人 ⇒ **1 步改动换来 −15,607.5**（量级吻合）⇒ 凡"改早期人力/动作"的迁移都踩同一个雷 |
| 只加市场单的 M4：**位置中性**，残余 **+0.08%** | 对应 `v7m1`：市场层只触发 **5%**，本地略正但不足以取胜 |
| 现金门槛类 M2/M3：**触发计数 0** | 对应 `r127`/`r128`：**confirmed 全 0**，结构性惰性 |

⇒ 也就是说，**"模块迁过去不生效"这件事，本仓在 09-21 的第31卡就已经实测到了**，
只是当时写在"A 路线"下，没有和 09-23 的 OSS-Compose 结果并到一起看。

**第三层：最根本——前提与方法冲突**
`docs/OPEN_SOURCE_COMPARISON.md` 同一段写得很明确：
**"整包优势不能归因到其中任何一个模块"**。
而 OSS-Compose 的方法前提恰恰是**"优势可分解为模块，再重新排列组合"**。
⇒ **在"不可分解"的对象上做"分解—重组"，无一生还不是意外，是预期结果。**
三个非传递家族各自的优势是**涌现的**：它来自该包内部各层的耦合与顺序，
不是若干独立模块的加总。

**由此得到的判断**：

1. **"造一个支配三家的新包"不等于"把三家的优势拼起来"**。循环克制只说明
   现有三个策略里没有支配者，逻辑上不排除存在第四个支配者；但要得到它，
   需要的是一次**新的涌现**（新的整包行为），而不是模块的重新排列。
2. **因此 OSS-Compose 应停止按"拆解 + 组合"的形态继续**，它的方法前提已被本仓
   自己的两条记录否定（整包不可归因 + 第31卡的三条实测）。
3. **可保留的形态是 `RESEARCH.md §2.4 B` 已写明的**：**保留去重后的多个可执行候选，
   只在"合法早期观测能辨别适用方案"时才做条件选择**；且"固定对手分布下，无条件
   随机混合不能超过成员中最佳纯策略的期望收益"。切换必须有共同前缀或完整重连证明。
4. 若仍要追求单一支配包，应回到 **A 路线（整份程序为个体的生成搜索）**，
   并明确接受第31卡的教训：**动工人/改早期动作是高危区，只加市场单是中性区**。

**遗留**：`adjust` 这个名字尚未在任何预注册中登记；上表"仅某侧活跃"的 15 个层
可作为**候选差异清单**保留，但按第三层结论，它们更适合用于**理解两包差异**，
而不是当作可搬运的零件。

<a id="route-foundation"></a>
### 基础设施、证据与组合评审

[完整原记录](history/foundation.md)，含旧 §15–§25、早期研究索引、评测失效与组合判断。
可复用：pin 环境、差分/恒等验证、provenance、seed 分组、协议偏离披露和数据消费记录。
重开须回答当前生产问题；连续基础卡完成不自动授权再开基础卡。

<a id="route-submissions"></a>
### 上传台账

本 lane 不设 `docs/history/submissions.md`：一次上传的不可变事实（ID、UTC 时间、包哈希、观测窗口、角色）
已由 [SUBMISSIONS](SUBMISSIONS.md) 每上传记一次，再开第二套真源必然与它分叉。此处只登记判读规矩：
台账行是历史事实，不是上传指令——`role=incumbent restore` 尤其不意味着"应该再传一次"；
`publicScore` 只在带 `captured_at` 的那一行内成立，出槽之后不得再当当前值引用；
latest-two 属于动态观测，任何用到它的判读都要现查（窗口见 `REPLAY_GOVERNANCE.md`）。

<a id="route-tools"></a>
### 评测与审计工具

本 lane 不设 `docs/history/tools.md`：工具的存在性、依赖与合同归 [BLUEPRINT](BLUEPRINT.md) §4，
证据产物归 `src/agent/experiments/results/`；第三份清单就是第三个真源。此处只登记判读规矩：
**一把仪器的结论只适用于它实际跑过的那份字节和那条通道**——"字段登记了"不等于"该字段进了判据"，
"计数显示 0 crashes"不等于"动作合法"；新增或改动门禁必须同时给出**它会失败**的证据
（照 `tests/t0_contract/test_boundary_scan.py` 的双向判据加触发反证写）；
未被任何提交引用的仪器要么登记要么归档，不长期悬空，因为悬空状态既不能复用也不能删。

## 记录与维护

新归档至少索引：卡 ID/日期、路线、机制控制、考官/引擎、停止阶段、决定范围、证据路径、
可复用资产和重开条件。可跨路线链接，同一原记录只保存一次。
更正旧结论时追加说明和证据，不编辑原 decision，不回填预注册。
两份旧文全文按 H2 段迁移，保留 **163** 段，包括原未提交 V53 备注。
[migration-manifest.json](history/migration-manifest.json) 记录源哈希、原序、逐段哈希与目标锚点；
除 CRLF/LF 规范化外可按 source + ordinal 重建原文。清单只证明文档完整性，不提高证据等级。

<!-- GENERATED CHRONOLOGY -->

## 原记录时间目录

标题保留原日期；同日先后不代表研究依赖。旧章节中的嵌套日期保留在原文。精确原顺序见 migration-manifest.json 的 source + ordinal。


### 2026-09-20

- [2026-09-20 - Special action: method families on the base tape closed as all-negative](history/planning.md#eh-001) [eh-001]
- [2026-09-20 CARD-OSS-20260920-V49-SCREEN](history/oss.md#eh-073) [eh-073]
- [当前研究卡状态（2026-09-20，OSS refresh vs V49）](history/oss.md#rs-074) [rs-074]
- [组合判断与登记建造卡：整季计划生成（2026-09-20 09:35Z，`CARD-SEASON-PLAN-GENERATION-20260920`）](history/planning.md#rs-075) [rs-075]
- [登记建造卡第十五张：把地块、队列、劳力按基带量级联合排程（2026-09-20 10:47Z，`CARD-SEASON-PLAN-JOINT-SCALE-20260920`）](history/planning.md#rs-076) [rs-076]
- [登记建造卡第十六张：收入前置、承诺后置的资金桥整季计划（2026-09-20 10:58Z，`CARD-SEASON-PLAN-FUNDING-BRIDGE-20260920`）](history/market.md#rs-077) [rs-077]
- [登记建造卡第十七张：把日程编译成工人级任务链（2026-09-20 11:35Z，`CARD-MISSION-CHAIN-EXECUTOR-20260920`）](history/planning.md#rs-078) [rs-078]
- [第十七卡收口（2026-09-20 12:12Z，`DECIDED_DISPATCH_DELIVERS_WORK_THE_PLANS_INCOME_LINE_DOES_NOT_SURVIVE_THE_MARKET`）](history/planning.md#rs-079) [rs-079]
- [第十八卡：卖出价格路径标定（2026-09-20 13:00Z，`DECIDED_INCOME_LINE_IS_DRAIN_AND_SHED_TIMING_NOT_THE_PRICE_CURVE`，DIAGNOSTIC）](history/market.md#rs-080) [rs-080]
- [第十九卡收口（2026-09-20 13:22Z，`DECIDED_ANIMAL_CENTRE_PLAN_ALSO_LOSES_TO_BASE_REALISATION_ABSTRACTION_IS_DEAD`）](history/planning.md#rs-081) [rs-081]
- [登记第二十卡（RL 线首卡）：跨延续选择天花板——在库内"换一盘带"到底值多少钱（2026-09-20 13:45Z，`CARD-CONTINUATION-SELECTOR-CEILING-20260920`）](history/selector.md#rs-082) [rs-082]
- [第二十卡收口（2026-09-20 15:05Z，`DECIDED_IN_LIBRARY_SELECTOR_BELOW_FUNDING_LINE`，DIAGNOSTIC，RL 线首卡）](history/selector.md#rs-083) [rs-083]
- [登记第二十一卡（RL 线第二卡）：价值学习选择器——用二十卡的反事实标签训练"该换哪盘带"（2026-09-20 15:20Z，`CARD-VALUE-SELECTOR-BASELINE-20260920`）](history/selector.md#rs-084) [rs-084]
- [第二十一卡收口（2026-09-20 15:35Z，`DECIDED_VALUE_LEARNER_DOES_NOT_BEAT_ROUTER_ON_FRESH_BAND`，PRODUCTION_CANDIDATE，RL 线第二卡）](history/selector.md#rs-085) [rs-085]
- [登记第二十二卡（RL 线第三卡）：端到端可烧录策略网络四问审计——先证明这条路本季度能不能走（2026-09-20 15:45Z，`CARD-BAKED-POLICY-AUDIT-20260920`）](history/learning.md#rs-086) [rs-086]
- [第二十二卡收口（2026-09-20 16:13Z，`DECIDED_BAKED_END_TO_END_ROUTE_INFEASIBLE_THIS_SEASON`，FOUNDATION，RL 线第三卡）](history/learning.md#rs-087) [rs-087]
- [RL 专项线组合评审（2026-09-20 16:20Z，`STOP_AND_REPORT`，操作员目标=本线授权源）](history/learning.md#rs-088) [rs-088]

### 2026-09-19

- [登记搜索卡二：用整局 rollout 搜"这盘磁带买多买少"（2026-09-19 14:55Z，`CARD-TAPE-VARIANT-ROLLOUT-SEARCH-20260919`）](history/planning.md#rs-001) [rs-001]
- [登记搜索卡（方法族轮第一张）：同一批活，换个顺序做，走路能省多少（2026-09-19 14:40Z，`CARD-JOB-ORDER-RESEQUENCING-20260919`）](history/planning.md#rs-002) [rs-002]
- [登记建造卡：保留录音的活序，只把"去哪块地"交给活状态（2026-09-19 14:10Z，`CARD-TAPE-SEQUENCE-EXECUTOR-20260919`）](history/planning.md#rs-003) [rs-003]
- [组合评审：六条生成通道由量测定价，下一张卡是方法族轮的搜索卡（2026-09-19 14:35Z 改写）](history/planning.md#rs-004) [rs-004]
- [登记建造卡：把磁带翻成任务清单，线上逐回合决定每个工人下一件事（2026-09-19 13:05Z，`CARD-WORKER-TASK-QUEUE-20260919`）](history/planning.md#rs-005) [rs-005]
- [先验查表卡：录像里的每回合动作有多少能从可见状态复现（2026-09-19 12:20Z，`CARD-PRIOR-COMPILED-POLICY-20260919`）](history/learning.md#rs-006) [rs-006]
- [组合判断：这张卡之后没有自动登记新卡（2026-09-19 12:25Z）](history/foundation.md#rs-007) [rs-007]
- [磁带编译层卡与一处结构性更正（2026-09-19 08:40Z，`CARD-TAPE-COMPILER-LAYER-20260919`）](history/planning.md#rs-008) [rs-008]
- [组合评审的修订（2026-09-19，登记 `CARD-CONDITIONAL-FERTILISER-TRIGGER-20260919`）](history/planning.md#rs-009) [rs-009]
- [正式组合评审与下一张卡（2026-09-19，施肥产量预算：把我们已经在浪费的工时换成小麦）](history/planning.md#rs-010) [rs-010]
- [当前研究卡状态（2026-09-19，close game decider：势均力敌的局到底输在哪）](history/foundation.md#rs-011) [rs-011]
- [当前研究卡状态（2026-09-19，purchase feasibility census：没有任何采购被现金挡下）](history/market.md#rs-012) [rs-012]
- [当前研究卡状态（2026-09-19，wheat book profitability：缺口不在市场倒手，在实物产出）](history/market.md#rs-013) [rs-013]
- [当前研究卡状态（2026-09-19，wheat output source：整段产量差是「每株产量」，而他们用肥料我们从来不用）](history/planning.md#rs-014) [rs-014]
- [当前研究卡状态（2026-09-19，top tier cash provenance：榜首那一档并没有比我们多做什么）](history/market.md#rs-015) [rs-015]
- [当前研究卡状态（2026-09-19，rating schedule fit：榜分比我们的战绩低约 320 分，但只在自己池子里可测）](history/foundation.md#rs-016) [rs-016]
- [模块可移植性三步法收口（2026-09-19）](history/foundation.md#rs-017) [rs-017]
- [当前研究卡状态（2026-09-19，功效审计：小效应未检出不等于无效）](history/foundation.md#rs-018) [rs-018]
- [当前研究卡状态（2026-09-19，cash conversion attribution：缺口是「做多大仓」而不是「怎么排单」）](history/market.md#rs-019) [rs-019]
- [当前研究卡状态（2026-09-19，OSS V49 refresh and method harvest）](history/oss.md#rs-020) [rs-020]
- [当前研究卡状态（2026-09-19，固定面板校准：把量尺本身先校准）](history/foundation.md#rs-021) [rs-021]
- [当前研究卡状态（2026-09-19，chassis gap attribution：两条已命名机制都被否）](history/foundation.md#rs-022) [rs-022]
- [当前研究卡状态（2026-09-19，tape order repair stopped at Stage D）](history/planning.md#rs-023) [rs-023]
- [当前研究卡状态（2026-09-19，front-loaded sale release Stage 0）](history/market.md#rs-024) [rs-024]

### 2026-09-18

- [2026-09-18 - Stable top-50 high-quality replay census accepted as data](history/foundation.md#eh-002) [eh-002]
- [当前研究卡状态（2026-09-18，OSS method-preserving rescan）](history/oss.md#rs-025) [rs-025]
- [当前研究卡状态（2026-09-18，OSS dependency false-negative audit）](history/oss.md#rs-026) [rs-026]
- [当前研究卡状态（2026-09-18，latest OSS refresh vs V46）](history/oss.md#rs-027) [rs-027]
- [当前研究卡状态（2026-09-18，Stable top-50 high-quality replay census）](history/foundation.md#rs-028) [rs-028]
- [当前研究卡状态（2026-09-18，OSS V46 successor screen）](history/oss.md#rs-029) [rs-029]

### 2026-09-17

- [2026-09-17 - Expansion option extraction rejected as local prefix](history/planning.md#eh-003) [eh-003]
- [2026-09-17 - Expansion reconnect contract accepted as foundation](history/foundation.md#eh-004) [eh-004]
- [2026-09-17 - V46 deep tail refresh confirms coarse-only reject](history/foundation.md#eh-005) [eh-005]
- [2026-09-17 - Pipe7 opening microstructure rejected at instrumentation](history/foundation.md#eh-006) [eh-006]
- [2026-09-17 - V46 loss refresh attribution confirms previous reject](history/foundation.md#eh-007) [eh-007]
- [2026-09-17 - V46 public loss attribution rejected as production entry](history/foundation.md#eh-008) [eh-008]
- [2026-09-17 - Tape fork trigger census accepted without Stage 1 entry](history/planning.md#eh-009) [eh-009]
- [2026-09-17 - Pipe7 race lost planned-window rejected at instrumentation](history/market.md#eh-010) [eh-010]
- [2026-09-17 - Pipe7 race mirror rejected at instrumentation](history/market.md#eh-011) [eh-011]
- [2026-09-17 - V46 module attribution accepted as diagnostic](history/foundation.md#eh-012) [eh-012]
- [2026-09-17 — Pipe7 R95→R97 event link accepted as diagnostic](history/market.md#eh-013) [eh-013]
- [2026-09-17 — Pipe7 R95 replenishment cycle rejected at instrumentation](history/market.md#eh-014) [eh-014]
- [2026-09-17 — Pipe7 R95-neutral round-trip rejected at strict Stage S](history/market.md#eh-015) [eh-015]
- [2026-09-17 — Pipe7 R95 ablation rejected at strict Stage S](history/market.md#eh-016) [eh-016]
- [2026-09-17 — Pipe7 overflow quote order rejected at instrumentation](history/market.md#eh-017) [eh-017]
- [2026-09-17 — Pipe7 product-scoped sale race rejected at instrumentation](history/market.md#eh-018) [eh-018]
- [2026-09-17 — Pipe7 critical-bundle swap rejected at instrumentation](history/planning.md#eh-019) [eh-019]
- [2026-09-17 — Pipe7 step-1 signal lineage validation rejection](history/learning.md#eh-020) [eh-020]
- [2026-09-17 — Pipe7 step-1 signal predictability source-gate rejection](history/learning.md#eh-021) [eh-021]
- [2026-09-17 — Pipe7 step-1 WHEAT netting](history/market.md#eh-022) [eh-022]
- [自研搜索重启：累积式群体搜索（2026-09-17 夜，脚手架 + gen1）](history/planning.md#rs-030) [rs-030]
- [当前研究卡状态（2026-09-17，Expansion option extraction DIAGNOSTIC）](history/planning.md#rs-031) [rs-031]
- [当前研究卡状态（2026-09-17，V46 deep tail refresh）](history/foundation.md#rs-032) [rs-032]
- [当前研究卡状态（2026-09-17，Pipe7 opening microstructure）](history/foundation.md#rs-033) [rs-033]
- [当前研究卡状态（2026-09-17，V46 tail loss attribution）](history/foundation.md#rs-034) [rs-034]
- [当前研究卡状态（2026-09-17，V46 loss refresh attribution）](history/foundation.md#rs-035) [rs-035]
- [当前组合判断（2026-09-17，no PLAN_READY）](history/foundation.md#rs-036) [rs-036]
- [当前研究卡状态（2026-09-17，V46 public loss attribution）](history/foundation.md#rs-037) [rs-037]
- [当前研究卡状态（2026-09-17，Tape fork trigger census）](history/planning.md#rs-038) [rs-038]
- [当前研究卡状态（2026-09-17，Pipe7 race lost planned-window）](history/market.md#rs-039) [rs-039]
- [当前研究卡状态（2026-09-17，Pipe7 race mirror）](history/market.md#rs-040) [rs-040]
- [当前研究卡状态（2026-09-17，V46 module attribution）](history/foundation.md#rs-041) [rs-041]
- [当前研究卡状态（2026-09-17，Ahmed V46 isolated OSS challenger）](history/oss.md#rs-042) [rs-042]
- [当前研究卡状态（2026-09-17，Pipe7 R95→R97 bounded carry）](history/market.md#rs-043) [rs-043]
- [当前研究卡状态（2026-09-17，Pipe7 R95→R97 event attribution）](history/market.md#rs-044) [rs-044]
- [当前研究卡状态（2026-09-17，Pipe7 R95 replenishment cycle）](history/market.md#rs-045) [rs-045]
- [当前研究卡状态（2026-09-17，Pipe7 R95-neutral round-trip）](history/market.md#rs-046) [rs-046]
- [当前研究卡状态（2026-09-17，Pipe7 R95 ablation）](history/market.md#rs-047) [rs-047]
- [当前研究卡状态（2026-09-17，Pipe7 overflow quote order）](history/market.md#rs-048) [rs-048]
- [当前研究卡状态（2026-09-17，Pipe7 product-scoped sale race）](history/market.md#rs-049) [rs-049]
- [当前研究卡状态（2026-09-17，Pipe7 critical-bundle swap）](history/planning.md#rs-050) [rs-050]
- [当前研究卡状态（2026-09-17，Pipe7 step-1 signal lineage）](history/learning.md#rs-051) [rs-051]
- [当前研究卡状态（2026-09-17，Pipe7 step-1 signal predictability）](history/learning.md#rs-052) [rs-052]

### 2026-09-16

- [2026-09-16 CARD-PIPE7-JOINT-TERMINAL-ASSIGNMENT rejected](history/planning.md#eh-023) [eh-023]
- [2026-09-16 CARD-PIPE7-CRITICAL-PATH-RESCUE rejected](history/planning.md#eh-024) [eh-024]
- [2026-09-16 CARD-V45-ROBUST-OPENING-TRANSACTION](history/market.md#eh-025) [eh-025]
- [2026-09-16 CARD-V45-COMMITMENT-FINANCE-MACRO](history/market.md#eh-026) [eh-026]
- [2026-09-16 CARD-V45-SHORT-WINDOW-TEACHER-SEARCH](history/market.md#eh-027) [eh-027]
- [2026-09-16 CARD-H5-SALE-RACE-RELEASE-CONFIRMATION](history/market.md#eh-028) [eh-028]
- [2026-09-16 CARD-LEDGER-PRUNED-SALE-RACE-CONTINUATION](history/market.md#eh-029) [eh-029]
- [2026-09-16 CARD-OSS-V45-REPRODUCTION](history/oss.md#eh-030) [eh-030]
- [2026-09-16 CARD-LATE-PRODUCTION-CASHFLOW-DIAGNOSTIC and CARD-V44-PRODUCTION-CASHFLOW-HEAD](history/market.md#eh-072) [eh-072]
- [当前研究卡状态（2026-09-16，Pipe7 step-1 wheat netting）](history/market.md#rs-053) [rs-053]
- [当前研究卡状态（2026-09-16，Pipe7 joint terminal assignment）](history/planning.md#rs-054) [rs-054]
- [当前研究卡状态（2026-09-16，Pipe7 critical-path rescue）](history/planning.md#rs-055) [rs-055]
- [当前研究卡状态（2026-09-16，OSS Pipe7 repaired challenger）](history/oss.md#rs-056) [rs-056]
- [当前研究卡状态（2026-09-16，V45 robust opening transaction）](history/market.md#rs-057) [rs-057]
- [当前研究卡状态（2026-09-16，V45 commitment-finance macro）](history/market.md#rs-058) [rs-058]
- [当前研究卡状态（2026-09-16，V45 short-window teacher search）](history/market.md#rs-059) [rs-059]
- [当前研究卡状态（2026-09-16，自研 h5 release confirmation）](history/market.md#rs-060) [rs-060]
- [当前研究卡状态（2026-09-16，自研 ledger-pruned continuation）](history/market.md#rs-061) [rs-061]
- [当前研究卡状态（2026-09-16，自研 cashflow）](history/market.md#rs-062) [rs-062]
- [当前研究卡状态（2026-09-16，V45）](history/oss.md#rs-063) [rs-063]

### 2026-09-15

- [2026-09-15 CARD-OSS-V44-REPRODUCTION](history/oss.md#eh-031) [eh-031]
- [2026-09-15 CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE](history/oss.md#eh-032) [eh-032]
- [2026-09-15 CARD-OSS-ANCHOR-TRIAGE](history/oss.md#eh-033) [eh-033]
- [2026-09-15 CARD-OSS-LATE-REFRESH](history/oss.md#eh-071) [eh-071]
- [当前研究卡状态（2026-09-15，V44）](history/oss.md#rs-064) [rs-064]
- [当前研究卡状态（2026-09-15，最新）](history/foundation.md#rs-065) [rs-065]
- [当前研究卡状态（2026-09-15）](history/foundation.md#rs-066) [rs-066]

### 2026-09-14

- [2026-09-14 OSS source screen and V39 module closeout](history/oss.md#eh-070) [eh-070]

### 2026-09-13

- [User-requested observer maintenance (2026-09-13)](history/foundation.md#rs-067) [rs-067]

### 2026-09-12

- [2026-09-12 CARD-0909-LOSS-MECHANISMS](history/foundation.md#eh-034) [eh-034]
- [2026-09-12 CARD-OFFLINE-TAPE-FACTORY](history/planning.md#eh-035) [eh-035]

### 2026-09-10

- [2026-09-10 CARD-OSS-0909-ISOLATED-ADOPT](history/oss.md#eh-036) [eh-036]
- [2026-09-10 CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL](history/foundation.md#eh-037) [eh-037]
- [2026-09-10 CARD-OPPONENT-SHELF IsolatedFileAgent catalog](history/oss.md#eh-038) [eh-038]
- [2026-09-10 CARD-KING-SHELF-ARENA](history/oss.md#eh-069) [eh-069]

### 2026-09-08

- [Archived pre-King research index (baseline migration 2026-09-08)](history/foundation.md#eh-062) [eh-062]

### 2026-08-27

- [25. 引擎 1.32.7 里程碑与高容量 student 接管（2026-08-27）](history/learning.md#eh-061) [eh-061]

### 2026-08-26

- [2026-08-26 Replay evaluator invalidation](history/foundation.md#eh-039) [eh-039]

### 2026-08-19

- [2026-08-19 YARN-HERD14-001 uploaded 55611330](history/planning.md#eh-040) [eh-040]
- [2026-08-19 YARN-HERD14-001 validation pass holdout sealed](history/planning.md#eh-041) [eh-041]

### 2026-08-18

- [2026-08-18 MELON12-PREREG-001 uploaded 55604954](history/planning.md#eh-042) [eh-042]

### 2026-08-17

- [2026-08-17 P3 lookup、P5 daily beam 与 foundation oracles](history/foundation.md#eh-043) [eh-043]

### 2026-08-16

- [22. Re-verification of suspected-wrongly-killed candidates: no survivor（2026-08-16）](history/foundation.md#eh-058) [eh-058]
- [23. option_consumer v1 翻倍种子复验（Q51）：显著正信号但仍 PROMISING / INVALID_COMPARISON / UNREGISTERED_POSTHOC / NOT_UPLOADABLE（2026-08-16）](history/planning.md#eh-059) [eh-059]
- [24. option_consumer v1 权威复验（Q52）：冻结 incumbent 头对头 = INCONCLUSIVE，仍 PROMISING / NOT_UPLOADABLE（2026-08-16）](history/planning.md#eh-060) [eh-060]

### 2026-08-15

- [2026-08-15 P2 基座：day-option-compiler-001](history/planning.md#eh-044) [eh-044]
- [2026-08-15 P2/P3 候选：option-consumer-001](history/planning.md#eh-045) [eh-045]
- [2026-08-15 P2 归因：option-consumer-001-attribution](history/planning.md#eh-046) [eh-046]
- [2026-08-15 P2 轨迹归因：option-consumer-001-trajectory](history/planning.md#eh-047) [eh-047]
- [2026-08-15 P2/P3 候选：herd-feed-oracle-001](history/planning.md#eh-048) [eh-048]
- [2026-08-15 P2 repair lane：option-consumer-v2-001（ARCHIVED + COOLDOWN）](history/planning.md#eh-049) [eh-049]
- [2026-08-15 P2 未预注册实验：resource-oracle-001（POSTHOC RECLASSIFIED）](history/foundation.md#eh-050) [eh-050]
- [19. Imported blackbox crop lanes: no survivor（2026-08-15）](history/planning.md#eh-055) [eh-055]
- [20. Cohort-control standalone risk gate rejected（2026-08-15）](history/market.md#eh-056) [eh-056]
- [21. Maintenance fallback rejected; switch lane（2026-08-15）](history/foundation.md#eh-057) [eh-057]

### 2026-08-12

- [16. 文档—代码漂移登记（2026-08-12 接管复核）](history/foundation.md#eh-052) [eh-052]

## 旧章节定位

原章节号保留在分卷中。旧 EXPERIMENT_HISTORY §15/§16 与旧 RESEARCH §1–§6 只用于历史检索，不含当前授权。

- docs/EXPERIMENT_HISTORY.md: [15. P0 速查清单（E0–E2 必过；动物三项移至 E3）](history/foundation.md#eh-051)
- docs/EXPERIMENT_HISTORY.md: [17. 从边界文档迁入的历史材料](history/foundation.md#eh-053)
- docs/EXPERIMENT_HISTORY.md: [18. 从 MODELING 迁入的日期型实验结果](history/foundation.md#eh-054)
- docs/EXPERIMENT_HISTORY.md: [1. 当前状态](history/foundation.md#eh-063)
- docs/EXPERIMENT_HISTORY.md: [2. 路线组合看板](history/foundation.md#eh-064)
- docs/EXPERIMENT_HISTORY.md: [3. 关键路线结论](history/foundation.md#eh-065)
- docs/EXPERIMENT_HISTORY.md: [4. 当前研究卡片](history/foundation.md#eh-066)
- docs/EXPERIMENT_HISTORY.md: [5. 滚动目标与计划模式](history/foundation.md#eh-067)
- docs/EXPERIMENT_HISTORY.md: [6. 维护规则](history/foundation.md#eh-068)
- docs/RESEARCH.md: [1. 当前状态](history/foundation.md#rs-068)
- docs/RESEARCH.md: [2. 路线组合看板](history/foundation.md#rs-069)
- docs/RESEARCH.md: [3. 关键实现与证据边界](history/foundation.md#rs-070)
- docs/RESEARCH.md: [4. 当前研究卡片](history/foundation.md#rs-071)
- docs/RESEARCH.md: [5. 滚动目标与计划模式](history/foundation.md#rs-072)
- docs/RESEARCH.md: [6. 维护规则](history/foundation.md#rs-073)

## 归档补录：有判决与证据、但任何 ref 上都找不到预注册文件的决定卡（2026-09-24 11:3xZ）

本表 18 行按 route 计：learning 9、oss 4、market 2、planning 2、foundation 1（逐行统计，不是估的；落这批的第一条提交信息里手抄成 8/5/3/2/2，那是抄错，以本行为准）。

这批 18 张由 `tools/decided_card_landing_audit.py` 量出：判决写在 `results/<目录>/decision.json`，证据也在同一提交里，但 `src/agent/experiments/prereg/` 下没有对应预注册文件（早于登记格式或当时漏写）。按 `AGENTS.md`「漏预注册不得补写伪预注册」，这里只做补录，**不新建预注册、不据这些行授权任何动作**；判决与理由逐字取自各自 `decision.json` 的 `decision`/`status` 与 `reason`/`conclusion` 字段，未重写、未截断成别的说法。

- **`CARD-SHIP-MAIN-PRODUCTION`**（route `foundation`，无预注册文件）判决 `DECIDED_ACCEPT`
  证据 `src/agent/experiments/results/ship_main_production/`；复查 `git show origin/exp/win/ship-main-production:src/agent/experiments/results/ship_main_production/decision.json`。
- **`CARD-D1-TEACHER-DISTILL`**（route `learning`，无预注册文件）判决 `DECIDED_REJECT_DAY_LOOKUP_CAPACITY`；理由：Day alone cannot represent the accepted D1 teacher plans. A future card needs observable state features and counterfactual option values; threshold tuning on this card is forbidden.
  证据 `src/agent/experiments/results/d1_teacher_distill/`；复查 `git show origin/exp/win/d1-teacher-distill:src/agent/experiments/results/d1_teacher_distill/decision.json`。
- **`CARD-FRONTIER-ORACLE-GAP-REVERIFY`**（route `learning`，无预注册文件）判决 `DECIDED_ACCEPT_D1_TEACHER_GAP`
  证据 `src/agent/experiments/results/frontier_oracle_gap_reverify/`；复查 `git show origin/exp/win/d1-teacher-distill:src/agent/experiments/results/frontier_oracle_gap_reverify/decision.json`。
- **`CARD-V45-OFFLINE-TEACHER-INPUTS`**（route `learning`，无预注册文件）判决 `DECIDED_ACCEPT_INPUTS_REJECT_SIMPLE_VARIANTS`；理由：The useful offline-training path is not to hand-write shallow sell or terminal-purchase wrappers. V45's terminal buy/hire actions and production-phase sale timing appear integrated into the …
  证据 `src/agent/experiments/results/v45_offline_teacher/`；复查 `git show origin/exp/win/v45-offline-teacher:src/agent/experiments/results/v45_offline_teacher/decision.json`。
- **`CONSERVATIVE-INTENT-EVAL-CONFIRM-001`**（route `learning`，无预注册文件）判决 `DECIDED_REJECT_EVAL_YARN14`
  证据 `src/agent/experiments/results/conservative_intent_eval_confirm/`；复查 `git show origin/exp/win/conservative-intent-eval-confirm:src/agent/experiments/results/conservative_intent_eval_confirm/decision.json`。
- **`CONSERVATIVE-INTENT-POLICY-DISTILL-001`**（route `learning`，无预注册文件）判决 `DECIDED_ACCEPT_DISTILL_NOT_UPLOADABLE`
  证据 `src/agent/experiments/results/conservative_intent_policy_distill/`；复查 `git show origin/exp/win/conservative-intent-policy-distill:src/agent/experiments/results/conservative_intent_policy_distill/decision.json`。
- **`HIGH-CAPACITY-STATE-DISTILL-002`**（route `learning`，无预注册文件）判决 `DECIDED_REJECT_DEVELOPMENT_FEASIBILITY`
  证据 `src/agent/experiments/results/high_capacity_state_distill_v2/`；复查 `git show origin/exp/win/high-capacity-state-distill-v2:src/agent/experiments/results/high_capacity_state_distill_v2/decision.json`。
- **`YARN14-CALIBRATED-ENSEMBLE-DISTILL-001`**（route `learning`，无预注册文件）判决 `DECIDED_REJECT_OFFLINE_CALIBRATION`；理由：The frozen 0.80 committee agreement and q10-positive execution rule selected no intent on any grouped OOF row; no model was eligible for closed-loop train.
  证据 `src/agent/experiments/results/yarn14_calibrated_ensemble_distill/`；复查 `git show origin/exp/win/yarn14-calibrated-ensemble:src/agent/experiments/results/yarn14_calibrated_ensemble_distill/decision.json`。
- **`YARN14-ENSEMBLE-CAPACITY-DISTILL-001`**（route `learning`，无预注册文件）判决 `DECIDED_REJECT_OFFLINE_MODEL_SELECTION`；理由：No preregistered model passed grouped OOF precision and trigger-rate eligibility; no primary model was frozen.
  证据 `src/agent/experiments/results/yarn14_ensemble_capacity_distill/`；复查 `git show origin/exp/win/yarn14-ensemble-capacity:src/agent/experiments/results/yarn14_ensemble_capacity_distill/decision.json`。
- **`YARN14-SAFE-RESIDUAL-DISTILL-001`**（route `learning`，无预注册文件）判决 `DECIDED_REJECT_CONFIRM_TRAIN`；理由：The calibrated intent has causal value on the calibration clusters but the frozen single-CART selector does not generalize with positive mean margin or a strict Wilson lower bound on disjoint …
  证据 `src/agent/experiments/results/yarn14_safe_residual_distill/`；复查 `git show origin/exp/win/yarn14-safe-residual-distill:src/agent/experiments/results/yarn14_safe_residual_distill/decision.json`。
- **`CARD-ECON-02`**（route `market`，无预注册文件）判决 `DECIDED_REJECT`
  证据 `src/agent/experiments/results/econ_overlay/`；复查 `git show origin/exp/win/econ-02:src/agent/experiments/results/econ_overlay/decision.json`。
- **`CARD-OVERLAY-FORCESELL`**（route `market`，无预注册文件）判决 `DECIDED_ACCEPT`
  证据 `src/agent/experiments/results/overlay_window/`；复查 `git show origin/exp/win/overlay-window:src/agent/experiments/results/overlay_window/decision.json`。
- **`CARD-FAMILY-CHAMPION-MATRIX`**（route `oss`，无预注册文件）判决 `DECIDED_ACCEPT_DIAGNOSTIC`
  证据 `src/agent/experiments/results/family_champion_matrix/`；复查 `git show origin/exp/win/family-champion-matrix:src/agent/experiments/results/family_champion_matrix/decision.json`。
- **`CARD-GURU-ISOLATED-CHALLENGER`**（route `oss`，无预注册文件）判决 `DECIDED_ACCEPT_PACKAGE`
  证据 `src/agent/experiments/results/guru_isolated_challenger/`；复查 `git show origin/exp/win/guru-isolated-challenger:src/agent/experiments/results/guru_isolated_challenger/decision.json`。
- **`CARD-GURU-SKU-LAG12`**（route `oss`，无预注册文件）判决 `DECIDED_REJECT`
  证据 `src/agent/experiments/results/guru_sku_lag12/`；复查 `git show origin/exp/win/guru-sku-lag12:src/agent/experiments/results/guru_sku_lag12/decision.json`。
- **`CARD-PUBLIC-PACKAGE-HUNT`**（route `oss`，无预注册文件）判决 `DECIDED`
  证据 `src/agent/experiments/results/public_package_hunt/`；复查 `git show origin/exp/win/public-package-hunt-2026-09-08:src/agent/experiments/results/public_package_hunt/decision.json`。
- **`CARD-0909-HIRE-FEED-TAKEOVER`**（route `planning`，无预注册文件）判决 `DECIDED_REJECT`；理由：Stage 1 flipped no screen hire-hole L
  证据 `src/agent/experiments/results/own_0909_hire_feed/`；复查 `git show origin/exp/win/0909-hire-feed-takeover:src/agent/experiments/results/own_0909_hire_feed/decision.json`。
- **`CARD-POLICY-P3-PORT`**（route `planning`，无预注册文件）判决 `DECIDED_ACCEPT`
  证据 `src/agent/experiments/results/p3_port/`；复查 `git show origin/exp/win/p3-port:src/agent/experiments/results/p3_port/decision.json`。

**这张表不关任何东西**：它只把这 18 个结论的证据地位标成「已判定但缺登记」。要复用其中任何数字，先按上行读出原始字段，再判断它能不能支撑新说法；把它当成「已登记的结论」就是越权。


---

## 迁移自 `docs/HANDOVER.md`（2026-09-27，冷启动改造）

本节以下到文件末尾是从 `docs/HANDOVER.md` 原文照搬的档案：该文件被改写为唯一的接手入口，带日期的治理记录、工具与制度审计、卫生清单与已作废的现榜读数挪到这里保留。**这些内容是当时的观测，不是当前状态**；当前状态一律看 `docs/HANDOVER.md` 与现查命令。其中若干论断在本轮已被就地更正（分支位、归档体积、`check_seed_band_free.py` 与 `external-evidence.json` 是否存在、三行上线登记与 tag、`56575557` 是否为最强包），更正记录保留在原文里，没有回写。
# Kaggriculture 冲刺交接文档

> **owner**：本文件（`docs/HANDOVER.md`），单一职责＝"新会话/新人接手时的唯一入口"。
> **更新触发**：每次实际上传、每次切主检出分支、每次仓库结构治理。
> **生命周期**：仅在冲刺期（2026-09-26 → 2026-09-30 截止）有效；终评提交完成后并入
> `docs/EXPERIMENT_HISTORY.md` 并删除本文件。
> **退役条件**：比赛结束且最终两个提交已记账。
> 建立依据：用户 2026-09-26 明确要求"以上任务全部服务于后续交接"。
> 本文件不替代 `AGENTS.md`（契约）、`docs/RESEARCH.md`（研究状态）、`docs/SUBMISSIONS.md`（上传台账）。

---

## 2026-09-27 15:3x 增量（新到公开件：试探面板 360 局，判定"无新最强"）

按操作者要求"先跑几场对三档考官、内部互打、严格去重"。登记：**本会话消耗种子带
`260927000-260927003`（7 对象 21 边，168 局）与 `260927004-260927019`（4 对象 6 边，192 局）**，
跑前均由 `tools/check_seed_band_free.py --strict` 判 FREE；两批均 0 error 0 illegal。
产物在 gitignored `.research/probe_20260927_oss_sprint/`（探针级，不当证据引用）。门槛照 `AGENTS.md`：
**|中位| > 500 金币 且 > 2×SE**；资助线 2,000/簇。

**入库与去重（24 份抓取 → 7 份可加载 agent → 只有 4 个字节身份 → 3 个行为身份）**：

| 字节身份 | 上架标签 | 去重判决 |
|---|---|---|
| `127ed3e62988` | `abhinav0370/cha22-agent` ＋ `guruprasaathas111/master-engine-v3` ＋ `flexonafft/multi-route-farming-agent` | **三个名字一份代码**；09-26 已入库 |
| `1cb28df50353` | `kunaldesale2408/2026-v1` ＋ `evgendvorkin/version-31` | 昨夜已判负 |
| `6ab076b92773` | `syedtahahassan/kaggriculture-hack` | 字节与上一行差 2 B，**逐簇差值恒为 0 ⇒ 行为等同**（四层去重的第 3 层） |
| `701c0157cb5f` | `haideptry/the-2965-master-hybrid-engine` | `UPDATED_VERSION_OF_SHIPPED`＝在槽 `56506987` 作者的新版 |

**逐边结果（合并两带次；正数＝左胜，金币/簇）**：
`1cb28df50353`/`6ab076b92773` 对 v45 −7,972、对 v53 −4,352、对 pipe18 −5,994、对 `127ed3e62988` −4,666 **全部过门判负**；
`127ed3e62988` 对 v45 **＋7,012**、对两弱件 ＋4,666 过门，对 v53 ＋162、对 pipe18 ＋269 **未分辨**；
`701c0157cb5f` 对 v45 ＋8,798、对 v53 ＋1,214（过门未到资助线），对 pipe18 ＋758（14/20 同向，se 579）**未分辨**，
**对我们在槽的那一版 `661d35ff8512` 只有 −216（7/16 同向）＝未分辨**。
`nb1 80b97ae30c0f` 对 pipe18 ＋176（se 171）、`nb2` 对 `nb1` −4 ⇒ **这一整片全在 500 金币分辨率之下**。

**判定**：`无新最强`——没有任何新到件对我们在槽档位跑出过门胜边；唯一值得看的血缘（2965 新版）与槽内版本
统计上同一。**不进入打包/上传**。内部最强＝`127ed3e62988`，但它不高于 v53/pipe18。

**顺带抓到的三处仪器缺陷（都影响"严格去重"）**：
① `open_source_lineage_ingest.py` 的新旧判别**不扫已量过的载荷库** `.research/oss_reproduce_20260921/payloads/`，
导致 `1cb28df50353`（昨夜已判负）与 `6ab076b92773` 今天都被报 `NEW_BYTES_NOT_PREVIOUSLY_HELD`；
② `oss_ladder.py report` **把一个覆盖完整的节点整片丢掉**（`6ab076b92773` 有全部 48 个 in-band 缓存文件，
报告却只给 6 节点/15 边并写 `pairs_attempted: 15`，`pairs_dropped_every_game_failed` 还是 0）⇒ 静默缩面板；
③ `allpairs --only` 在 `registry` 刷新前直接拒绝新载荷（"unknown method names"），流程上必须先 `oss_ladder.py registry`。


## 2026-09-27 14:3x 增量（`56575557` 对手档位实测 ＋ 撤回两句）

**撤回**：本节 §1.2/§1.3 与本轮会话初稿里"BT 高分≠高胜率，所以败局对手是高分队这件事解释不了低分"一类的
因果说法**没有依据**——`COMPETITION_OVERVIEW §3.2/§3.4` 明写 rating 初值、更新系数、`mu/sigma` 口径都不公开，
不能从实时分数反推 BT 参数。涉及打分的句子只允许写观测。

**实测**（44 局计分局，对手分数取 09-27T06:30:32Z 全榜下载 `competitions leaderboard -d`，10,063 行）：

| 第几局 | 对手 | 该队现榜分/名次 | 现金差 |
|---|---|---|---:|
| 1 | Rairo Mukamuri | 2341.9 / 523 | −2,363 |
| 15 | **Vadim Vasilenko** | **2994.0 / 名 3** | −22,026 |
| 34 | elmo | 2754.9 / 37 | −27,291 |
| 38 | 我小栗帽要娶藤正进行曲💍 | 1854.3 / 1750 | −51,548 |

40 场胜局对手榜分**中位 1201**（min 358 / max 2152）。分档：对手 <1300 → 31/31 胜；1300–1800 → 7/7 胜；
>1800 → 2 胜 4 负。**四场败局全部来自名次 3–1750 的队。**
⇒ 这支包的 0.909 终身胜率**几乎全部来自一个异常弱的池**（池中位分 1227，历史各包是 1591–2029）；
它对 ≥1800 档是 2/6。复算工具 `.scratch/tier_join.py`（一次性，36 份 catalog 全跑）。
**同一把尺横比 ourselves**（局数｜池中位分｜pooled｜对手≥1900 档 n:胜率｜现榜分）：
`56207467` 30｜1804｜.917｜13:.88｜1895.7 ＋ `56401279`(v53) 116｜1735｜.832｜51:.74｜2306.6 ＋
`56246289`(v43) 38｜1825｜.855｜18:.69｜2649.1 ＋ `56266203`(v45) 99｜1931｜.702｜51:.66｜2703.5 ＋
`56445007`(pipe18) 161｜2029｜.503｜102:.43｜2533.1 ＋ **在槽 `56575557` 44｜1227｜.909｜5:.40｜1433.5**。
⇒ **在槽两支里唯一有 catalog 的那支，是全部历史包里对强队最差的一支。**
**跨时代比较本身有偏**（榜分随赛季整体收缩，V46 曾三天跌 540 分），所以上表只作档位量级参照，
**不构成"谁最强"的判定**；判定仍须同档同池的本地配对。

**新的空白（比之前所有断言都更该先补）**：当前替我们持有 1766.2 榜分的 `56506987` 有 **400 局计分、5.14 局/时**，
`56506970` 有 292 局，**两支都从未编目**（`replay_catalog/submissions/` 里没有它们的行）。
⇒ 在决定"截止时留哪两支"之前，这两份 catalog 是唯一能改变判断的缺失证据。

---

## 2026-09-27 14:0x 增量（版本治理第二轮 ＋ 就地更正）

本节由第二轮治理会话写。**下面 §0/§1/§2/§3/§5 中标 ⚠ 的句子已在错误对象上测过**（前一轮的测量发生在
`transplant/20260924-ledger` 那个陈旧检出上，不是 main），已就地更正，保留原判断痕迹以便追责。

- **主检出已在 main**：`D:\project\kaggriculture` ＝ `main` @ `18646bd`，与 `origin/main` **0 ahead / 0 behind**，
  跟踪文件零改动（本轮有 8 个文件被有意改动未提交，见下条）。⇒ §0 第 2 条与 §2.1 的表格作废。
- **本轮 8 个未提交文件**（等复核后由人 commit）：`.gitattributes`（`actions.json`/`LICENSE.txt` 钉 `text=crlf`，
  自证重建包 canonical v3 仍是 `f63d529e0949…` 逐位不变）、`tools/replay_catalog.py`（audit 不再对空清单／不存在的
  raw 根报 OK）、`tools/winrate_gate.py`（`--allow-inconclusive` 不再赦 WORSE；取消落在已消耗带 `0-45` 的默认种子；
  对手路径 abspath）、`tools/smoke720.py`（四条裸 `assert` 改显式检查＋非零退出，`python -O` 不再让门禁消失）、
  `tools/run_episode.py`（入口改用平台自己的 `get_last_callable`，不再按名字取）、`tools/package.py`（仅 docstring：
  说清 `verify_params` 属 legacy，生产路径的等价检查是 `missing_production_members`＋`check_packaged_agent`）、
  `docs/BLUEPRINT.md`（新增 §4.1 工具地基与上手清单）、`AGENTS.md`（§Repository map 指向 §4.1 ＋ 新增
  "Time-scoped relaxation"，让 §2.5 的冲刺精简在 bootstrap 里可见）。
- **版本治理**：删 5 个死工作树 ＋ 1 个 `.codex` detached 残留（删前把各自 `.research` 复制进抢救区）；
  `_kag_archive_20260926` 实测 **18.5 GB**（本文件 §3.1/§3.2 写的"约 10.4 GB"少报 8.1 GB，因为清点用了
  `git status --porcelain -uall`，看不见 gitignored 的 raw）已整体删除，删前救出 16 个唯一小文件（88 KB）。
  剩 **9 个在用工作树**，其中 4 支在治理期间仍在提交 ⇒ 统一到单一地址要等它们落 main，
  复核 `git rev-list --count main..<branch>` 为 0。D: 空闲 63.4 → 81.4 GB。
- **⚠ 更正 §5.2.5**：`tools/check_seed_band_free.py`、`replay_catalog/external-evidence.json` **在 main 上都在**；
  seed registry 的实际路径是 `src/agent/experiments/prereg/seed_registry.json`（不是 `replay_catalog/` 下）。
  真只在分支、main 上没有的是 `tools/live_slot_strength_panel.py` 与 `tools/release_candidate_sheet.py`
  （main 共 313 个工具脚本，另有 59 个只在未合并分支上）。⇒ "seed 带防冲突与 provenance 门禁没有执行面"
  这句不成立；门禁有执行面，只是**没人自动跑**（无 CI）。
- **⚠ 更正 §5.2.4 后半**：`56506970`/`56506987`/`56575557` 现已各有 `docs/SUBMISSIONS.md` 行、
  `submission_artifacts.json` 行（含 `package_sha256`）和 `sub/` tag ⇒ §7 第 4 条已完成。
  **但 `restore_eligible` 32 行全为 false、`current_incumbent_artifact_id` 仍为 null ⇒ `submission_guard`
  现在拒绝一切 restore**，也就是说"截止时刻把某支已上传过的包放回槽里"这条动作目前**不可执行**。
- **本轮新发现的仓库内死物**：根目录 `_block.py`（已跟踪，7 个函数逐字复制 `tools/oss_ladder.py` 的
  `coverage_flags`/`resolution_floor` 等，零引用，调用即抛）与 `run_stage2.sh`（已跟踪，它点名的
  `tools/run_stage2.py`/`stage2_verify.py`/`param_search.py` 三个都不存在）。两者删除各一行命令。
- **4 个测试红，且都与本轮改动无关**（跑过 pristine-main 对照臂）：`test_provenance_gate` ← 13 个
  **从未提交**的 `replay_catalog/references/oss-ladder-*`、`top-live-*` 未登记（其中 9 个三字段完备，
  `docs/RESEARCH.md §4.3/§4.5` 正在引用它们 ⇒ fresh clone 上引用链断裂）；`test_artifact_recoverability`
  ← `dist/sub-ship-main-production.tar.gz`（mtime 09-01）与 registry 记录不符，而 `dist/` 被 ignore
  ⇒ 在别人机器上这测试**静默全绿**；`test_prereg_card_verdict_coverage` ×2 ← 这个测试文件本身
  连同 `tools/card_verdict_backfill.py`、`tools/deploy_latency_curve.py`、`tools/render_oss_lineage_graph.py`
  是堆在 main 工作副本里**未跟踪**的。

---

## 2026-09-27 06:xx 增量（WorkBuddy 接替兄弟会话）

- **版本治理已推进**：① 12 个本地-only 分支全部 push 到 origin（含抢救 `.codex` 悬空链
  `109e59a` → `exp/win/module-portability`，原不在任何分支）；② `origin/main` 快进
  **8785e1c → ad743ba**（落地 `integrate/win/20260927-ledger-and-fixes`，仅 docs/台账/provenance
  修复，不碰 `main.py`/`src/agent`/生产件）。origin 分支数 162→174。
- **已删**：`memory/OPERATIONS.md`（内容早并入 `MEMORY.md`）、2 个 `*.bak-2026092*`、5 个重复
  ladder 脚本（`_ladder3/3b/3c`、`_promo2`、`_inslot_round_robin`）。
- **仍未做**：P0-1 冲突（`oss-lineage-dag.json`）、§4.3 的 P0/P1 修复、`56506970/56506987/56575557`
  三个 `sub/` tag、`premium-glut-cliff` 与 `live-slot-state-refresh` 两支对 `RESEARCH.md` 卡序冲突。
- **⚠️ 本文件本身未被 git 跟踪**（`git ls-files docs/HANDOVER.md` 为空），须尽快 commit 到 main。

---

## 0. 先读这三行（最重要）

1. **我们当前在榜单上是 Rank 1786 / 10048，Score 1872.6**（`captured_at 2026-09-26T16:24:32Z`）。
   ⚠️ **这个分数不能用来判断包的强弱**。在槽的 `56575557` 显示 1403.9 只是因为它 09-26 09:23 才上传、
   当时只有 45 局样本、Bradley-Terry 评级尚在爬升；**它的逐局胜率是 90.9%（40/45）**。
   对比 09-21 的 pipe18：分数 2533.1 却只有 **48.8%** 胜率。
   **判断包强弱只看逐局 W/D/L 与现金差，不看 publicScore。**（详见 §1.2，本条是本文件最重要的一条）
2. ⚠ **已作废（09-27 14:0x 更正）**：主工作区 `D:\project\kaggriculture` 现在**就在 `main`** @ `18646bd`，
   与 `origin/main` 同步（0 ahead / 0 behind），无未解决冲突；上一条是在 `transplant/20260924-ledger`
   那个陈旧检出上测的。可以在此开新卡，但**并行会话仍占着 9 个兄弟工作树**（清单见顶部增量）。
3. 距截止 **2026-09-30 23:59 UTC ＝ 北京时间 2026-10-01 07:59**（09-27 14:03 北京时点剩 3 天 17 小时）；
   每日提交配额 5 次；**终评只取 latest-two**，其分数 = 两条的较大值。

---

## 1. 竞赛现状（必须现查，不要相信任何文档里的分数）

### 1.1 本队实时状态

| 项 | 值 | 来源 |
|---|---|---|
| TeamId / 队名 / 用户 | `16658365` / `OnlyFarms` / `hoowoo` | `replay_catalog/references/operator-identity.json` |
| 榜单 Rank / 总队数 | **1980 / 10060**（09-26 读数 1786/10048） | `kaggle competitions list -s kaggriculture --csv` 的 `userRank`，现查于 09-27 14:03 北京 |
| 榜单 Score（best-of-two） | **1760.6**（＝`max(56575557 1429.5, 56506987 1760.6)`；09-26 读数是 1872.6） | 现查于 09-27 14:03 北京，`competitions submissions --csv` |
| Leaderboard leader | `DSM` 3086.9、`Boey` 3035.6（09-26 读数 leader 是 Boey 3080.2） | `competitions leaderboard -s` 前 20 行，现查于 09-27 14:0x 北京 |
| 截止 | 2026-09-30 23:59 UTC ＝ **北京 2026-10-01 07:59** | `competitions list` 的 `deadline` 字段现查 |
| 每日提交配额 | 5（`numToday` 0、累计 69） | `competitions submission-limits kaggriculture` 现查 |
| 在槽包公开局窗口 | `56575557` 共 **70** 局计分＋1 局 validation，跨 19.88 h ⇒ **3.52 局/时**，最后一局止于 09-27T05:20Z | `tools/sync_submission_replays.py 56575557 --list-only` 现查 |

`kaggle competitions leaderboard --csv` 这一版本不支持（只接受 `--show/--download`），
`-s` 只返回前 20 行且无翻页参数 ⇒ 自己的名次只能用 `competitions list ... --csv` 的 `userRank` 读；
仓库里**没有**读取自身名次的工具，别手写第二份。

### 1.2 latest-two 与被挤掉的包

| submission_id | 上传时间(UTC) | 内容 | publicScore | 局数 | **逐局胜率** | 状态 |
|---|---|---|---:|---:|---:|---|
| **56575557** | 2026-09-26 09:23 | card54 melon chassis + population late takeover，canonical `cf049678` | 1403.9 | 45→55 | **90.9%**（40/45） | 在槽（最新），**仍在爬分** |
| **56506987** | 2026-09-24 00:21 | OSS nb2 2965-hybrid 隔离挑战者 | 1872.6 | 350 | 未编目 | 在槽（次新） |
| ~~56506970~~ | 2026-09-24 00:20 | OSS nb1 shepherds-ledger | ~~1923.0~~ | — | 未编目 | **已被 56575557 挤出 latest-two** |

**榜单分 = max(1403.9, 1872.6) = 1872.6**，与榜单行完全吻合 ⇒ best-of-two 口径得到现查印证。

### ⚠️ 为什么这两个包的分数不可比（读 §1.3 之前必读）

同一时点的实测对照，`replay_catalog/submissions/*.json`：

| 包 | publicScore | 局数 | **胜率** | 我方现金均值 | 对手现金均值 | captured_at |
|---|---:|---:|---:|---:|---:|---|
| **56575557** | 1397.6 | 45 | **0.909** | 110,043 | 90,264 | 2026-09-26T12:20Z |
| 56445007 (pipe18) | 2533.1 | 169 | **0.488** | 98,125 | 96,016 | 2026-09-26T06:58Z |

**分数低 1,136 分的那个，胜率高 42 个百分点。** 三个原因：
① 局数差 3.8 倍（45 vs 169）——BT 评级需要局数才收敛；
② BT 分数取决于**匹配到的对手强度**，强池里赢球涨分慢；
③ 已知 56575557 的败局对手含 **TOP-10 选手**。
⇒ 本仓 `MEMORY.md §2` 的"**BT 高分 ≠ 高胜率**"在此得到最强印证。
**结论：⚠ 已被 09-27 14:3x 的档位实测否证。** 原文"56575557 是目前本地＋线上证据下最强的包，1403.9 是爬升期读数"
不成立：它那 0.909 里 38 场来自榜分中位 1201 的对手（历史各包的池是 1591–2029），而它对 >1800 档是 2 胜 4 负、
四场败局对手名次 3–1750（含第 15 局负于当时名 3 的 `Vadim Vasilenko` −22,026）。
**准确说法是：它的终身胜率高到 0.909 主要因为池子弱，而不是因为它强**；爬升期读数这半句仍然成立。
详见顶部 09-27 14:3x 增量的横比表。

### 1.3 最后 4 天真正要算的事（不要用 1872.6 当基准）

**先纠正一个会被误用的算术**。若现在上传 1 个包 X ⇒ latest-two 变 `{56575557, X}`，
`56506987` 被挤掉；再传第 2 个包 Y ⇒ `56575557` **出局**。
⇒ **连续两次上传会把当前最强的包挤掉**，这是本阶段最大的操作风险。

**为什么 1872.6 不是有效基准**（三条，缺一不可）：

1. 终评取 best-of-two 的**较大值**，但两个槽的读数处于**不同的生命阶段**：
   `56575557` 在**爬升期**（45→55 局，1397.6@12:20Z → 1403.9@16:24Z），
   `56506987` 已 350 局、处于**衰减期**。把爬升期读数与衰减期读数取 max，比较的是生命阶段不是实力。
2. `MEMORY.md §2`：**唯一可信比较＝同刻 cohort**。跨时点的 publicScore 相减没有因果含义。
3. 分数随竞争深化整体衰减（V46 三天跌 540 分）⇒ 09-16 的 2703.5 今天重传不会还是 2703.5。

**正确的决策口径（按此执行）**：

- **衡量候选强弱只用本地天梯的逐局 W/D/L 与配对现金差**，`publicScore` 只用于记录不用于判断。
  `56575557` 的本地基准是 **90.9% 胜率 / 我方均值 110,043 / 对手 90,264**——
  任何新候选要在本地天梯上**接近或超过这个数**才值得占槽。
- **观测而不是下结论**：持续记录两个槽的 `publicScore × 时间 × 累计局数` 三条序列，
  等 `56575557` 局数收敛（经验阈值 >150 局）后再判断它的稳定位。
- **禁区**：在没有本地天梯证据前，不要做会挤掉 `56575557` 的操作（即不要连续上传两个新包）。

历史提交（**观测值，仅作候选来源；"高分"≠"强"**，见 §1.2 对照表）：
⚠️ 下表 pipe18 分数 2533.1 但实测胜率仅 **48.8%**；`56575557` 分数 1397.6 而胜率 **90.9%**。
选候选时**先查 `replay_catalog/submissions/<id>.json` 的 `summary.win_rate`**，没有编目的先编目再说。

| submission_id | 内容 | 当时 publicScore | 观测时间 |
|---|---|---:|---|
| 56445007 | OSS pipe18 | 2533.1 | 2026-09-21 |
| 56426854 | OSS farmer-john idle seller | 2535.0 | 2026-09-21 |
| 56480046 | OSS v15 market stack（`harveyel/...`） | 2347.6 | 2026-09-23 |
| 56266203 | OSS V45 isolated | 2703.5 | 2026-09-16 |
| 56246289 | OSS V43 isolated | 2649.1 | 2026-09-15 |

### 1.4 可执行的上传决策（需要人拍板，AI 不自动上传）

沙箱阻止 AI 自动上传。命令模板（PowerShell，走 `tools/kaggle_cli.py` 封装，不要手写 `NO_PROXY`）：

```powershell
cd D:\project\kaggriculture
.\.venv\Scripts\python.exe tools\kaggle_cli.py competitions submissions -c kaggriculture
.\.venv\Scripts\python.exe tools\kaggle_cli.py competitions leaderboard kaggriculture -d -p $env:TEMP
```

---

## 2. 仓库现状（2026-09-26 核对结果）

### 2.1 分支与提交

| 项 | 值 |
|---|---|
| 主工作区 HEAD | `2fe0b5c`（分支 `transplant/20260924-ledger`） |
| `origin/main` | `ad743ba`（本会话已快进，原 `b61c934`→`8785e1c`→`ad743ba`） |
| HEAD vs origin/main | **0 ahead / 142 behind**（HEAD 是 origin/main 的祖先） |
| 12 个本地分支 | 已全部 push 到 origin（详见顶部增量） |
| 未提交改动 | **718 条**（含 staged 与 unstaged） |
| **未解决冲突** | `replay_catalog/references/oss-lineage-dag.json`（`UU`，298 处冲突标记） |
| 远端分支 | 163 个，其中 `origin/exp/win/*` 141 个 |
| tag | 146 个；`git fetch` 报 1 个冲突：`archive/win/v7-m1-onto-pipe18`（would clobber） |

**接手第一步**：决定主检出切到哪条线。**不要**在 `transplant/20260924-ledger` 上开新卡
（`AGENTS.md` 要求 `main` 是唯一事实源）。切换前先按 `.workbuddy/memory/MEMORY.md §8`
走 `git status --porcelain` 核对（沙箱 `git checkout` 只删不写）。

### 2.2 根生产入口

- `main.py`（257 行）＝ **shop-router-0909**：13 盘磁带、按前两家店选 plan、终局清算。
  标准库 only，`def agent(observation, configuration=None)` 在 248 行。
- 依赖：`actions.json`（5.5 MB，13 盘动作）+ `LICENSE.txt`。
- `src/agent/params/strategy.json` **只配置 legacy Hungarian 策略，不控制生产**。
- 线上 latest-two 是**隔离拷贝的开源包**，与 git 根 `main.py` 不是同一个 agent。

### 2.3 证据目录审计（fail-closed 结论）

`replay_catalog/references/` 共 221 个 JSON：

| 类别 | 数量 |
|---|---:|
| 三字段（`captured_at`+`source`+`kind`）完备、可引用 | **100** |
| **缺字段 ⇒ 按 `AGENTS.md` 判为不可引用** | **121** |

⇒ 任何依赖 `references/` 内部实验产物的结论，引用前必须先查这一条。
外部证据（榜单、top-tier）另遵守新鲜期规则（距截止 <14 天 ⇒ 窗口 1 天）；
**最新榜单快照在 `replay_catalog/references/leaderboard-2026-09-19.json`，已过期** ⇒
所有"与榜首差距"类论断当前不合法，写之前重采样。

---

## 3. 版本治理（已完成）

### 3.1 做了什么

- 目标：`D:\project\kaggriculture` 成为唯一工作地址。
- **删除前强制保全**：扫描 `D:\project` 下全部 90 个 Kag 相关目录，对每个目录记录
  分支 / SHA / 未提交改动清单，并把**全部未提交改动文件复制**到抢救区。

| 结果 | 值 |
|---|---|
| 扫描目录 | 90（其中 89 个为待治理目录） |
| 含未提交改动的目录 | 15 个 |
| **抢救的未提交改动文件** | **1,282 个** |
| 移入归档区目录 | 89 个（约 **10.4 GB**） |
| 清单 | `D:\project\_kag_handover_20260926\worktree_manifest.json` |

### 3.2 现在的 `D:\project` 布局

```
D:\project\
├─ kaggriculture\                     ← 唯一工作地址（保留）
├─ Kaggriculture.herd-stocking-plan\  ← 在册 worktree，另一个会话在用（保留）
├─ _kag_archive_20260926\             ← 89 个旧分支目录的归档（可释放，约 10.4 GB）
├─ _kag_handover_20260926\            ← 抢救区：manifest + 1,282 个未提交文件（必须保留）
└─ （其它非 Kag 项目：CASMI / AgriClimateRisk / IndiciumForge 等，未触碰）
```

### 3.3 事故与恢复（如实记录）

- **误伤**：`Kaggriculture.herd-stocking-plan` **不在**用户给的删除清单里（它是新开的
  `exp/win/herd-stocking-plan`），被目录名正则一起扫进归档。
- **已完整恢复**：目录已移回原位，3,012 文件，分支 `exp/win/herd-stocking-plan`、
  SHA `b61c934`、dirty=0、worktree 元数据完好 ⇒ 另一个会话可直接继续。
- **教训（已写入 `MEMORY.md`）**：治理脚本必须**白名单比对用户清单**，禁止用名称正则批量删除；
  在册 worktree 默认视为"有人在用"。

### 3.4 归档区处置（需要人确认后执行）

归档区内容**均已保全**（改动已抢救、commit 仍在主仓库对象库、分支大多在 `origin`），
确认无遗漏后可一次性释放约 10.4 GB：

```powershell
Remove-Item -LiteralPath "D:\project\_kag_archive_20260926" -Recurse -Force
```

未完成的：`D:\project\Kaggriculture.candidate-release-audit` 仍残留 45 个 `__pycache__` 文件
（归档副本完整，SHA `61e1c37`）；回收站机制对此目录报 `trash` 失败，需手动删：

```powershell
Remove-Item -LiteralPath "D:\project\Kaggriculture.candidate-release-audit" -Recurse -Force
```

---

## 4. 工具资产盘点与代码审计（已完成）

### 4.1 体量

| 层 | 文件 | 行数 |
|---|---:|---:|
| `tools/` | 286 个 `.py` | 74,218 |
| `tests/` | 180 个 `.py` | 49,769 |
| `src/agent/` | 78 个 `.py` | 160,975 |

### 4.2 判定分布（`tools/`）

| 判定 | 数量 | 说明 |
|---|---:|---|
| 核心保留 | 30 | 冲刺期地基，见 §4.4 |
| 有缺陷待修 | 14 | 含 2 个 P0 |
| 重复实现 | 31 | 被核心工具覆盖 |
| 死代码候选 | ~55 | 零引用且非历史收据 |
| 历史收据 | ~75 | **归档不要删**（docstring 记录了实验结论） |
| 边缘有用 | ~68 | 有 CLI、有单据 |

⇒ **约 60% 的 `tools/`（~170 个 / ~41,000 行）应在赛后归档**。

### 4.3 必须修的缺陷（按严重度）

**P0 — 阻断**

| # | 位置 | 问题 | 后果 |
|---|---|---|---|
| P0-1 | `replay_catalog/references/oss-lineage-dag.json` | `UU` 冲突，298 处 `<<<<<<<` 标记，**`json.load` 直接抛异常** | `build_oss_lineage_dag.py`、`render_oss_lineage_graph.py` 及依赖它的分析链全部不可用；被上层 `except` 吞掉后会产出"看似合理的空结论"。**冲刺期第一件事** |
| P0-2 | `tools/pop_search.py:69-73` | `except Exception: pass` 包住 transform 的全部异常，静默回落到 parent 动作 | 坏候选 100% 表现得和 parent 一样 ⇒ 测到的"改进为零"可能是"变换根本没跑过"。同类注入式 wrapper 需全局排查 |

**P1 — 结果不可信（不报错但数字可能错）**

| # | 位置 | 问题 |
|---|---|---|
| P1-1 | `tools/winrate_gate.py:228,238` | `IsolatedFileAgent(...)` **未传 `reload_on_reset=True`**，且全文件无 `PYTHONHASHSEED` ⇒ **决定 adopt/kill 的门本身不确定** |
| P1-2 | 约 **120** 个驱动真实对局的脚本 | 缺 `PYTHONHASHSEED` 和/或 `reload_on_reset`。**杠杆修法**：在 `tools/isolated_file_agent.py` 的 spawn 入口统一注入 `PYTHONHASHSEED=0`，并把构造默认改为 `reload_on_reset=True`（一处改覆盖全库） |
| P1-3 | `tools/audit_open_source.py:59-62,138-153`、`tools/open_source_lineage_ingest.py:68-76` | 自拼 `kaggle` 命令，**未经 `tools/kaggle_cli.py`** ⇒ 缺 `NO_PROXY`/`PYTHONIOENCODING` ⇒ **间歇性**下载失败（最坏的一类 bug：时好时坏会被当成网络问题） |
| P1-4 | `tools/observe_competition.py:102` | 用 `python -m kaggle` 绕过 `kaggle_executable()` ⇒ 在 linked worktree 里找不到 CLI |
| P1-5 | 8 个脚本硬编码 `D:\project\Kaggriculture` | `expansion_option_extraction.py:137-155` 甚至成对写了仅大小写不同的两条路径（Windows 上等价，等于把同一目录查 6 遍；换机器一半路径不存在） |
| P1-6 | `tools/reverify_survivor.py:422,437` | 两处 `except Exception: pass` 吞掉 worker 消息读取与终止失败 ⇒ 残缺 shard 被静默 merge 成"看起来完整"的验证结论 |

**P2 — 可维护性**：`conftest.py:29` 用硬编码文件名集合划 research marker（新增测试不会自动降级）；
`src/agent/policy.py:64-71` `reset_sessions` 内的 `except Exception: pass` 会放大跨局状态泄漏。
正面结论：`tools/` 全库**零** `FIXME/TODO/HACK/XXX` ——问题都藏在没有标记的地方，
建议把 `ruff` 的 `S110 (try-except-pass)` 规则接进 CI。

### 4.4 冲刺期最小工具集（12 个）

| 工具 | 干什么 |
|---|---|
| `tools/package.py` | 打包 + 产物校验，唯一能证明"上传的就是测过的那个" |
| `tools/submission_guard.py` | 上传前 fail-closed 的最后一道闸 |
| `tools/boundary_scan.py` | CI 边界扫描，提交前必须绿 |
| `tools/winrate_gate.py` | 决定 adopt/kill 的成对胜率门（**先修 P1-1**） |
| `tools/oss_ladder.py` | 天梯唯一正主 |
| `tools/kaggle_cli.py` | Kaggle CLI 唯一封装（查榜单/名额/提交全靠它） |
| `tools/isolated_file_agent.py` | 隔离执行基座（**先修 P1-2，全库杠杆点**） |
| `tools/opponent_shelf.py` | 对手货架 |
| `tools/replay_catalog.py` | 回放清单 + 可引用性审计 |
| `tools/smoke720.py` | 720 回合冒烟 |
| `tools/perf_baseline.py` | 延迟/冷启动预算 |
| `tools/top_submission_ledger.py` | 记账链，防重复占槽 |

### 4.5 重复造轮子（归档候选）

- **天梯类**：`king_shelf_arena`(423)、`out_of_family_panel`(718)、`currentgen_matrix`(100)、
  `oss_reload_h2h`(155)、`run_replay_pool`(35)、`scripted_opponent_matrix`(257) → 统一到 `oss_ladder.py`。
- **胜率门类**：`conditional_winrate_search`(461)、`conditional_winrate_fast`(215)、
  `strategy_override_gate`(145) → 统一到 `winrate_gate.py`。
- **回放画像类**：`analyze_replay`(268)、`trace_episode`(66)、`summarize_replays`(156)、
  `reference_replay_profile`(308)、`replay_seat_provenance`(425) → 统一到 `replay_io.py` + `phase_profile.py`。
- **学习式执行器族 `tape_executor_*`**：8 个文件 ~3,000 行，**全族外部引用 = 0**，
  `tape_executor_ppo.py`(725) 与 `tape_executor_shaped_ppo.py`(751) 几乎是同份代码两次复制
  ⇒ 本次审计发现的**最大单一浪费块**，建议整族归档。

---

## 5. 制度盘点与冲刺期精简（已完成）

### 5.1 现有制度（26 条，完整清单在审计报告中）

主干：研究卡 / pre-registration / 晋级门 / 四角色对照 / 三字段证据 / STALE 新鲜期 /
回放分级留存 / OSS 入库 13 步 / OSS 语义去重四层 / 边界扫描 / SUB-001 / branch-per-card /
一卡一次 commit / 里程碑上限 / 实验历史归档 / upload+tag 记账 / candidate audit /
latest-two 安全锚 / capability 三态 / seed 带登记 / 文档 ownership / SATURATED_NO_RESOLUTION。

### 5.2 制度缺陷（已确认，含证据）

1. **有实证拦截过灾难的制度只有 5 条**：晋级门（h5 惨案 `0W/0D/16L`）、
   branch-per-card+一卡一次 commit（1147 文件垃圾 commit）、SUB-001+边界扫描（720 回合全空动作却全绿）、
   OSS 语义去重（避免两槽押同一血缘）、upload/tag 记账。
   **其余 20 余条在仓库里找不到它拦截过任何真实风险的记录** —— 冲刺期属于纯成本。
2. **同一条规则重复 4–5 处且口径不一致**：「上传后观察纪律」5 处、「incumbent restore 五条件」4 处、
   「考官四角色」4 处、「SATURATED_NO_RESOLUTION」5 处；「OSS 快速上线路径」在两个文档里步数不一致。
3. **制度与实证结论直接冲突**：文档主门是稀疏 W/D/L 配对 Wilson，而实测结论说
   "正确量尺是确定性配对的 dense 现金差"（`MEMORY.md §4.2`）。
4. **制度已被违反但无人发现**：在槽的 `56506970`/`56506987` 在 `docs/SUBMISSIONS.md` 里**零记录、零 tag**
   （违反"每次上传一行 + 打 tag"）；`replay_catalog/references/` 有 121/221 文件缺三字段。
5. **文档声称存在、代码里不存在**（实测）：`tools/check_seed_band_free.py`、
   `replay_catalog/seed_registry.json`、`tools/release_candidate_sheet.py`、
   `replay_catalog/external-evidence.json` 在本检出**均不存在** ⇒ seed 带防冲突制度与
   provenance 门禁**没有执行面**。
6. `docs/OSS_LINEAGE_DAG.md`（586 行）在 `AGENTS.md` 与 `BLUEPRINT.md` 里**零登记** ⇒ 无 owner、无退役条件。

### 5.3 冲刺期只保留 7 条（已写入 `MEMORY.md §12`）

① branch-per-card + 一卡一次 commit + commit 后验父提交；
② `boundary_scan.py` + `package.py` SUB-001；
③ 晋级门 + 冻结 promotion control；
④ OSS 语义去重 + `submission_guard`；
⑤ latest-two 安全锚（任一时刻至少一槽可恢复）；
⑥ 上传即补 `SUBMISSIONS.md` 行 + `sub/` tag；
⑦ SATURATED_NO_RESOLUTION + seed 带登记。

**暂停**：pre-registration 九字段（只留"唯一变化/冻结对照/停止条件"）、实验历史九字段索引、
文档 ownership 与"禁建 dated 文档"、STALE 重采样、账本 capability 三态门禁、
Hot/Warm/Cold 与压缩护栏、里程碑提交上限与命名规范。

**精简后仍可交接**，因为身份（canonical v3 + `fingerprint_v1` + `source_sha256`）、
决定（`src/agent/experiments/results/<topic>/decision.json`）、
入口（根 `main.py` + `actions.json` + `LICENSE.txt` + BUILD_ID 源码树哈希）三件事都不依赖被暂停的制度。

### 5.4 记忆文档治理（已完成）

`OPERATIONS.md` 是因"MEMORY.md 装不下"而生的折衷文件，**已全文合并回 `MEMORY.md` 并退役**。
依据：本轮实测 `MEMORY.md` 196 行 / 18,848 字符被**完整注入**（§11 尾部可见＝哨兵通过）
⇒ 生效上限 ≥ 18,848 字符，旧的"≤10,000 字符"假设已失效。
合并后写作红线定为 **≤22,000 字符 / ≤280 行**。

---

## 6. 仓库卫生（待执行清单）

主检出 `D:\project\kaggriculture` 的未跟踪/临时产物（**未删除**，需确认后执行）：

| 项 | 说明 | 建议 |
|---|---|---|
| `kaggriculture.zip`（320 KB，untracked） | 榜单下载产物，可随时重下 | 删 |
| `land_6_0_1.py`（untracked，无 docstring） | 文件名不回答"它是什么"，且**放在根目录易被误当成另一个入口** | 移到 `.scratch/` |
| `.workbuddy/_*`（约 200 个临时 `.py/.txt/.json`） | 一次性探针输出，如 `_align_git.txt` 60 KB、`_gnn_cells.txt` 100 KB、`_insights.txt` 147 KB | 归档到 `.workbuddy/_tmp_20260926/` |
| `.workbuddy/{tmp,_tmp,scratch,gitrepair,lb,_nb3,_stash_backup,__pycache__}` | 历史临时目录 | 同上 |
| `.workbuddy/memory.zip`（209 KB） | memory 的旧打包 | 删 |
| `sub.tar.gz`（168 KB，untracked） | 上传产物残留 | 删 |
| `replay_catalog/references/*.bak-2026092*` | 两个冲突备份 | 保留到 P0-1 解决后删 |
| `.scratch/replay-mining/*` | 6 个一次性分析脚本 | 归档 |

执行前注意：**`.workbuddy/ladder_config.json` 与 `.workbuddy/_oom_resume.py` 是在用资产，不要动。**

---

## 7. 最后 4 天的行动顺序（建议）

| 序 | 动作 | 为什么 |
|---|---|---|
| 1 | 解 `oss-lineage-dag.json` 冲突（P0-1） | 不解决则所有血缘/去重分析拿不到数据，且会被静默吞成空结论 |
| 2 | 修 `winrate_gate.py` 的 `reload_on_reset` + `PYTHONHASHSEED`（P1-1/P1-2） | 否则后续每一次"要不要晋级"的判断都不可信 |
| 3 | 修 `pop_search.py` 静默回落（P0-2） | 否则搜索结果可能是幻觉 |
| 4 | 把 `56506970`/`56506987` 补进 `SUBMISSIONS.md` 并补 `sub/` tag | 终评取用的两个包必须可复现 |
| 5 | 决定主检出切到哪条线（当前 `transplant/20260924-ledger` 落后 121） | 不切则新卡开在错误基线上 |
| 6 | 上传决策：**不要以 publicScore 为基准**。先用本地天梯证明候选的逐局胜率接近/超过 `56575557` 的 90.9%，再决定占哪个槽；**禁止连续上传两个新包**（会把 56575557 挤掉） | 见 §1.3 |
| 7 | 清理 §6 卫生清单（在确认没有别的会话在读之后） | 减少误操作风险 |

**不要做的事**：不要在 `transplant/20260924-ledger` 上开新卡；
不要按分钟轮换上传（至少等 2h UTC + 足够公开局）；
不要用稀疏胜负门去量 0.2% 级效应（`MEMORY.md §4.2`）；
不要相信任何没有 `captured_at` 的分数。
