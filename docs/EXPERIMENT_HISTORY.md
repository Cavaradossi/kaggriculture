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
