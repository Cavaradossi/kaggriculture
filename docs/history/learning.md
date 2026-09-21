# Historical records: learning

> ARCHIVED: 原记录逐段保留。旧文中的当前状态、PLAN_READY、执行指令和榜单只属于原时点，不构成现行授权。
> 路线解释和结论更正见 [研究历史索引](../EXPERIMENT_HISTORY.md)，当前状态见 [RESEARCH](../RESEARCH.md)。
> 原文中的仓库路径以仓库根目录为基准；缺少 captured_at/source/kind 的外部观察不可引用。

## 本卷目录

- [2026-09-17 — Pipe7 step-1 signal lineage validation rejection](#eh-020)
- [2026-09-17 — Pipe7 step-1 signal predictability source-gate rejection](#eh-021)
- [25. 引擎 1.32.7 里程碑与高容量 student 接管（2026-08-27）](#eh-061)
- [先验查表卡：录像里的每回合动作有多少能从可见状态复现（2026-09-19 12:20Z，`CARD-PRIOR-COMPILED-POLICY-20260919`）](#rs-006)
- [当前研究卡状态（2026-09-17，Pipe7 step-1 signal lineage）](#rs-051)
- [当前研究卡状态（2026-09-17，Pipe7 step-1 signal predictability）](#rs-052)
- [登记第二十二卡（RL 线第三卡）：端到端可烧录策略网络四问审计——先证明这条路本季度能不能走（2026-09-20 15:45Z，`CARD-BAKED-POLICY-AUDIT-20260920`）](#rs-086)
- [第二十二卡收口（2026-09-20 16:13Z，`DECIDED_BAKED_END_TO_END_ROUTE_INFEASIBLE_THIS_SEASON`，FOUNDATION，RL 线第三卡）](#rs-087)
- [RL 专项线组合评审（2026-09-20 16:20Z，`STOP_AND_REPORT`，操作员目标=本线授权源）](#rs-088)

<a id="eh-020"></a>
<!-- BEGIN ORIGINAL eh-020 -->
## 2026-09-17 — Pipe7 step-1 signal lineage validation rejection

- **Card / branch**: `CARD-PIPE7-STEP1-SIGNAL-LINEAGE` /
  `exp/win/pipe7-step1-signal-lineage`; `FOUNDATION`.
- **Question**: does frozen Pipe7-Q5 post-step0 public state predict an unseen
  source lineage's first effective step-1 WHEAT order direction?
- **Identity boundary**: two raw line-696 failures were excluded before
  preregistration. All 19 frozen sources in the card passed canonical hash and
  raw load checks. Known derived/fork/clone lineage components stayed wholly in
  one split.
- **Result**: train seeds `5744–5747` yielded 88/88 `SELL` labels. Validation
  seeds `5748–5751` yielded 32/32 `SELL` labels. The fixed depth-2 tree reduced
  to constant `SELL`; its validation macro-F1 `0.333333` equaled the train
  majority baseline, with BUY support and recall both zero.
- **Decision**: `DECIDED_REJECT_VALIDATION_NO_CLASS_SUPPORT`. The observed
  public-source panel contains no BUY/SELL classification branch at this node;
  this does not establish universality outside the panel. Holdout `5752–5755`
  stayed unread and is closed. No consumer, production, package, or upload
  change was made.
- **Portfolio boundary**: this was the second consecutive non-production card.
  A third FOUNDATION/DIAGNOSTIC card cannot be marked ready automatically.
- **Evidence**:
  `src/agent/experiments/results/pipe7_step1_signal_lineage/decision.json`.


<!-- END ORIGINAL eh-020 -->

<a id="eh-021"></a>
<!-- BEGIN ORIGINAL eh-021 -->
## 2026-09-17 — Pipe7 step-1 signal predictability source-gate rejection

- **Card**: `CARD-PIPE7-STEP1-SIGNAL-PREDICTABILITY`, `FOUNDATION`.
- **Question**: can public post-step0 Pipe7 state predict an unseen source
  family's first effective step-1 WHEAT order direction?
- **Result**: stopped at the preregistered source gate. The first source matched
  canonical SHA-256 `6150b7f9...a200` but raw-text compilation failed at line
  696 with `SyntaxError: expected ':'`. Canonical line-ending normalization had
  hidden the execution failure in an initial audit implementation; a regression
  test now requires raw-text compilation separately from canonical hashing.
- **Data boundary**: no seed, action, feature or label was read. `5732–5743`
  remain unread and are closed. No model was fit and no consumer was built.
- **Decision**: `DECIDED_REJECT_SOURCE_GATE`; source manifest cannot be changed
  post-preregistration on this branch.
- **Evidence**:
  `src/agent/experiments/results/pipe7_step1_signal_predictability/source_audit.json`.



<!-- END ORIGINAL eh-021 -->

<a id="eh-061"></a>
<!-- BEGIN ORIGINAL eh-061 -->
## 25. 引擎 1.32.7 里程碑与高容量 student 接管（2026-08-27）

- **版本审计**：线上 replay 观察 `module_version=1.32.7`。审计 wheel/source SHA-256 为 `2a1bb862...c4c8f` / `bc8a5487...e653e`；历史 1.32.6 source 为 `fb9215c5...2bcf`。逐字节 diff 只改变 CARROT/TOMATO/EGG 稀缺侧 hinge 参数、`HINGE_GAIN=8` 与 `_shape(...,T)` 接线；所有高库存销售侧锚点相同。
- **CARD-001**：旧 1.32.6 high-capacity teacher 在 32/64 jobs 后中断，另有 16 个 layer-14 checkpoint。因 release base、engine、checkpoint identity 与不可达 day-30 合同失效，决定 `SUPERSEDED_BY_RELEASE_BASE_AND_ENGINE_CHANGE`。原数据只作诊断/耗时核算，禁止续跑或授权 promotion。
- **checkpoint takeover**：`74529aa` 将 payload 升级为 schema v2，绑定 run/card/seed/seat/source/prereg/engine/opponent/code/initial-state；legacy 或交换 seed/seat fail closed。由 `archive/win/high-capacity-state-distill-takeover` 固定。
- **CARD-002**：在 1.32.7 development smoke 中 table 近 no-op（action-change ~0.00035、fallback ~0.992），CART 对 production mean margin `-24205.875` 且四 cluster 全负；健康项全过。决定 `DECIDED_REJECT_DEVELOPMENT_FEASIBILITY`，根因是 best-plan-prefix label states 不覆盖 production/student-reachable states；不运行同 pipeline 的长 teacher，不关闭蒸馏或模型家族。由 `archive/win/high-capacity-state-distill-v2` 固定。
- **main 里程碑**：`ENGINE-1.32.7-MILESTONE-001` 从 `origin/main@88f6c84` 事前注册并决定 `DECIDED_ACCEPT_FOUNDATION`。价格真源升级 hinge；当前/历史环境可分别 hash 验证；capability 语义与源码区间重绑 1.32.7；`.venv` 约定为当前默认，历史环境显式版本命名。默认 `562 passed`、release `39 passed`，boundary/smoke720/双座位/package 全绿。该 FOUNDATION 不改 production strategy flags、不授权上传；下一卡唯一为 on-policy residual distillation。



<!-- END ORIGINAL eh-061 -->

<a id="rs-006"></a>
<!-- BEGIN ORIGINAL rs-006 -->
## 先验查表卡：录像里的每回合动作有多少能从可见状态复现（2026-09-19 12:20Z，`CARD-PRIOR-COMPILED-POLICY-20260919`）

卡只有一个问题：**公开录像里高手每回合的动作，有多少是我们自己的智能体在同样的可见信息下能复现的？**
如果能复现大部分，就把复现结果编译成线上查表，替换继承磁带里"照抄这一步动作"的来源。预注册
`src/agent/experiments/prereg/prior_compiled_policy_20260919.json`（11:50Z，先于任何拟合与实现），
两条门槛当时就写死：在从未参与拟合的那批对局上，逐动作精确命中率 ≥35%，且比"按天 + 槽位 + 脚下
地块"的粗基线高出 ≥10 个百分点。**结论：两条都没过，停止，不造候选，不发布。**

**采集与提取**：按操作员定的选取规则（榜内前 50、上传满 2 天、累计 ≥20 局、排除自己）从
`replay_catalog/references/top-submission-ledger-2026-09-19.json` 取 15 个提交 / 90 局录像
（2,952,970,110 字节，每次下载的来源与 sha256 记在 `collection_manifest.json`），按提交冻结
8 训练 / 4 验证 / 3 封存测试。提取出 637,965 条"一个工人一个回合"样本
（训练 334,488 / 验证 171,414 / 测试 132,063；测试档 17 局）。

**先修一条数据格式事实，它决定这张卡的可信度**：`kaggle_environments/core.py:275-301` 先把上一步状态
连同动作交给解释器，再把解释器返回的**动作之后**的状态追加进 `steps`。所以录像第 i 条记录里的
`observation` 是第 i 条动作落地之后的世界，动作真正面对的观测是第 i−1 条。提取器最初按同一记录取
特征和标签，等于把动作的结果当成动作的理由：那种错法下 254 条 PLANT 样本全部站在已经长出苗的地块上、
WATER 样本全部站在已经浇过水的地块上，命中率会虚高到完全不可信。修正后同一批 PLANT 样本 99.88%
站在裸露或杂草地块上（`tools/prior_extract_actions.py` 把这条做成运行期门禁：一旦比例翻转就拒绝出数）。
这条口径与仓库早先施肥追踪用的 `(obs[i-1], obs[i])` 归因一致；顺带记一处后果——磁带若按
`observation.step` 索引，整条计划会比动作真正的决策点晚一步，再用磁带做逐回合对齐时须先在此处校准。

**结果**（同一张表、同一批未见过数据，静默当作打错，覆盖 99.7% 的回合）：

| 档位 | 行数 | 精确命中率 | 粗基线 | 高出 | 门槛 |
|---|---|---|---|---|---|
| 验证 | 171,414 | 33.63% | 30.46% | +3.17 点 | 35% / +10 点 |
| 封存测试 | 132,063 | 33.85% | 30.13% | +3.72 点 | 35% / +10 点 |

按录像聚类的测试档精确命中率 33.87%，标准误 0.67 个百分点；增益 3.72 ± 0.39 个百分点。两档数字互相
一致（封存档还略好），排除过拟合；每局命中率区间 28.8%–38.7%，没有一个样本扛起整个数字。

**按动作族拆开才看得见差在哪**（测试档）：干活类（浇水/种植/收获/喂养…）占 45.98% 的回合，表 50.2%
对基线 48.7%；原地等待 PASS 占 12.01%，46.5% 对 45.1%；**走路（四向移动）占 42.01%，表只有 12.4%**
——四个方向加原地不动，均匀乱猜也有约 20%，可见状态连"它要去哪"都没提供。整个 +3.7 点的增益几乎全部
来自走路那一族，而它恰恰是最不可用的。

**缺失的特征族（预注册要求这张卡停下时交出这份清单）**：

1. **走路的目的地**。方向只是通向某件事的一段路，"某件事"不在脚下这块地里。
2. **该工人自己的任务队列**。录制选手内部有一份排好序的待办（哪块先浇、谁去背粮），观测里只有世界，
   没有这份队列。这就是"每回合快照学不到计划"的机制原因，也和早前"磁带不能拼接"是同一件事的两面。
3. **相对目标的方位与距离**。特征只有脚下格与空手/负重，没有到粮仓、到最近待浇植株的方向。
4. **它自己上一步做了什么**。走路会连着走；这一步在线完全可观测（自己的历史），本卡没放进键里。
5. **更细的时间与库存构成**。小时被并成 4 档，库存只分空手/负重，具体作物与数量没有进键。

**为什么这个停止不是量测噪声**：增益门槛差 6.3 个百分点，聚类标准误 0.39，差 16 个标准误；精确率
门槛差 1.1 个百分点，聚类标准误 0.67，差 1.7 个标准误——即便把后者判为"再采点数据也许能过"，前者
也不可能靠更多同族数据补上，因为缺的是信息不是样本。

**留下的资产**（不依赖本卡结论）：入选提交台账与采集清单、能流式解析 32MB 录像并按工人拆回合的提取器
（含配对门禁与档位去污规则）、按录像聚类的评分器，以及一条已核到引擎源码的录像格式事实。
`tools/prior_paired_eval.py` 与候选入口按预注册停止条件未建。


<!-- END ORIGINAL rs-006 -->

<a id="rs-051"></a>
<!-- BEGIN ORIGINAL rs-051 -->
## 当前研究卡状态（2026-09-17，Pipe7 step-1 signal lineage）

`CARD-PIPE7-STEP1-SIGNAL-LINEAGE` 已决定为
`DECIDED_REJECT_VALIDATION_NO_CLASS_SUPPORT`，class 为 `FOUNDATION`、
`submission_capable=false`、`distance_to_upload=one_separate_production_consumer_card_plus_full_release_gates`。
上一张 signal 卡在任何 seed/action 前因 raw source 不可加载而关闭，不能回答 Pipe7 Q5 下公开
post-step0 状态能否预测对手 step-1 首个有效 WHEAT 订单方向。预注册前的非 outcome 资格检查又
识别出第二个同类 line-696 失败源；其余 19 个 raw 文件 canonical hash 匹配、可在独立进程执行并
暴露 agent callable。失败源不修补、不进入新卡。

本卡复用既有两回合 evaluator，不改 agent，只拟合一个 depth-2、min-leaf-4 确定性树。
Ahmed V39–V45、Aurax V4/V5、Lynn V4/V5、Guru/Rohitt clone 等完整已知血缘组件不得跨
train/validation/holdout；source/hash/lineage/seed、终局 reward 与对手 private state 均不得作为
特征。新鲜互斥 seeds 为 train `5744–5747`、validation `5748–5751`、holdout `5752–5755`，
均双座位；validation 未通过不得读取 holdout。validation 与 holdout 都必须相对 train-majority
baseline 提升 macro-F1 至少 0.15，且 BUY/SELL 支持各至少 4、召回各至少 0.5。

通过只接受 predictability foundation，不授权修改 production。消费者必须另立
`PRODUCTION_CANDIDATE`，保留完整 Pipe7 continuation，用新鲜闭环 seed、异构活对手和直接
Pipe7 promotion H2H 证明价值。

身份门 19/19 通过。Train `5744–5747` 产生 88 行，全部为 `SELL`；validation
`5748–5751` 产生 32 行，也全部为 `SELL`。因此固定树只能输出 `SELL`，validation macro-F1
与 train-majority baseline 均为 `0.333333`，且 BUY support/recall 均为 0；预注册的类支持与
提升门同时失败。这不是高准确率信号，而是已测开源族里没有分类分支。Holdout `5752–5755`
保持未读并关闭；不得通过改标签、换 split 或加入别的 step 来追认。step-1 classifier 路线关闭，
Pipe7 的 failed SELL timing prefix 保持父行为。

本卡是连续第二个 FOUNDATION/DIAGNOSTIC 槽，当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；
下一步必须正式 portfolio synthesis，并只能选择 `PRODUCTION_CANDIDATE`、继续停报或请求明确
portfolio 批准，不能自动登记第三张非生产卡。完整合同与证据见
`src/agent/experiments/prereg/pipe7_step1_signal_lineage.json`、
`src/agent/experiments/results/pipe7_step1_signal_lineage/decision.json`。


<!-- END ORIGINAL rs-051 -->

<a id="rs-052"></a>
<!-- BEGIN ORIGINAL rs-052 -->
## 当前研究卡状态（2026-09-17，Pipe7 step-1 signal predictability）

`CARD-PIPE7-STEP1-SIGNAL-PREDICTABILITY` 已决定为 `DECIDED_REJECT_SOURCE_GATE`，class 为 `FOUNDATION`、
`submission_capable=false`。step-1 netting 卡证明 Pipe7 此时 own WHEAT 为 0，首个 `SELL 13`
是失败订单，但该 dead prefix 会把真实 `BUY 5` 推迟到 lockstep index 1：对手 index 0 卖货时
这个延迟可能降低买价，对手 index 0 买货时则可能提高买价。直接删前缀没有普适方向；真正的
瓶颈是能否在提交 step-1 动作前，仅由公开 post-step0 状态预测对手首个有效 WHEAT 订单方向。

本卡不改 agent、不看终局 reward。冻结 Pipe7 只生成前两回合状态；21 个 canonical-source
去重的本地可执行对手按整个源码家族切为 train 11、validation 5、holdout 5，分别使用互斥
seeds `5732–5735`、`5736–5739`、`5740–5743`，均双座位。只拟合一个固定 depth-2、
min-leaf-4 的确定性树；source/name/hash/seed 和对手 private state 禁止进入特征。validation
必须相对 train-majority baseline 提升 macro-F1 至少 0.15，且 BUY/SELL 支持各至少 4、召回
各至少 0.5，才可读取 holdout；holdout 需重复同门。即使通过也只接受 predictability
foundation，消费者必须另立 `PRODUCTION_CANDIDATE` 并重新走活对手闭环与 Pipe7 晋级门。
完整合同见 `src/agent/experiments/prereg/pipe7_step1_signal_predictability.json`。

Source gate 在任何 seed/reset/action 前停止：manifest 第一项的 canonical SHA-256
`6150b7f9...a200` 匹配，但按原始 CRLF 文本加载时在第 696 行报
`SyntaxError: expected ':'`。这与 Pipe7 intake 已知的反斜杠续行空行缺陷一致；canonical hash
核验不能替代原始执行可加载性。不得在本卡把来源悄悄换成 repaired Pipe7，因为那会改变已冻结
的 source-family split。`5732–5743` 全部未读并关闭；没有拟合模型、没有 production 或上传
变化。证据见
`src/agent/experiments/results/pipe7_step1_signal_predictability/source_audit.json`。当前
`STOP_AND_REPORT`，没有 `PLAN_READY`。


<!-- END ORIGINAL rs-052 -->

<a id="rs-086"></a>
<!-- BEGIN ORIGINAL rs-086 -->
## 登记第二十二卡（RL 线第三卡）：端到端可烧录策略网络四问审计——先证明这条路本季度能不能走（2026-09-20 15:45Z，`CARD-BAKED-POLICY-AUDIT-20260920`）

操作员 RL 目标明文：**端到端深度 RL 不默认否定，但必须单独注册并先通过吞吐/动作空间/reward/可部署性
四问审计**。二十、二十一卡已把"在库选择"用天花板+学习器双重关闭，本卡是目标路线 5 的守门审计，
class `FOUNDATION`、不上线、不消费任何 seed 段。审计对象=已登记方法资产 hesoponyo BC+PPO 烧录件
（MODELING D.3a：lzma+base85 权重、纯 Python Transformer 前向、动作 mask、PASS fallback），
**只测不训、不引用其自报分数**。

**四问与冻结线**：G1 线上吞吐——该件对我方 tschinkel 考官跑 6 局，逐调用 p95 ≤ 200 ms 且我方整局
推理 ≤ 30 s（预算是 1 s/回合+全局 60 s 超额；磁带入口整局用不到 1 s）；G2 动作空间——从 pin 引擎源码
带行号列举原子面（14 动词×≤12 单位+市场单帽 10），mask 必须只凭观测可算；G3 学习预算——纯算术：
按 G1 实测每局成本推 2,000,000 局（注册的最小可辩护 PPO/自博弈预算，理由：720 步稀疏回报+共享市场
耦合下更低预算在本仓连 246 现金恒等底噪都分辨不动）在 32 核上是否 ≤ 40 小时；G4 可部署形态——
模块级不得 import 训练框架、损坏观测必须返回 schema-valid 动作、权重载荷体积如实上报。

**判定规则（注册时写死）**：任一问过不了 ⇒ `DECIDED_BAKED_END_TO_END_ROUTE_INFEASIBLE_THIS_SEASON`
带数字归档，RL 线本季无可再注册的深网卡；全过 ⇒ 才允许登记第二十三卡（九卡 63.8 万工人回合语料 BC
预训练+G3 预算内 PPO），且审计通过**不**授权任何上线动作——闭环门照常。诚实先验：G1 纯 Python
Transformer 与 G3 的 2M 局算术大概率各差两个数量级，本卡存在的意义就是把先验换成带引用的数字。
预算：静态阅读+6 局实测（逐局落盘可断点）。预注册
`src/agent/experiments/prereg/baked_policy_audit_20260920.json` 先于任何测量。


<!-- END ORIGINAL rs-086 -->

<a id="rs-087"></a>
<!-- BEGIN ORIGINAL rs-087 -->
## 第二十二卡收口（2026-09-20 16:13Z，`DECIDED_BAKED_END_TO_END_ROUTE_INFEASIBLE_THIS_SEASON`，FOUNDATION，RL 线第三卡）

`CARD-BAKED-POLICY-AUDIT-20260920`（分支 `exp/win/baked-policy-audit`，prereg `2ffce99` 先于一切测量）。
操作员目标要求端到端深 RL"单独注册、先过四问审计"，本卡执行完毕：**G1 吞吐负**（公开 BC+PPO 烧录件
纯 Python 前向实测均值 **602.7 ms/回合、p95 741 ms**，且这是 3 并发争核下的宽松读数；六局全部触发
90 秒推理熔断——整局外推我方推理约 **435 秒**，对 30 秒线超 ~14 倍、对 p95 200ms 线超 ~3.7 倍）；
**G3 学习预算负**（注册最小可辩护预算 2,000,000 局 ÷ 32 核实测 = **868 小时**，线 40 小时）；
G2 动作空间过（14 动词×≤12 单位+市场单帽 10，mask 全凭观测可算，引擎行号引用入档）；
G4 部署形态过（无训练框架 import、损坏观测返回 schema-valid PASS、载荷 775,828 字节；如实记录
`import kagg_native` 的解析未验证注意项）。**按注册规则"任一问不过即路线关闭"：端到端烧录网络本季判负，
RL 线无可再注册的深网卡。**

**机制读法**：杀死这条路的是算术不是架构——逐工人逐回合推理的网络形态真实可部署（G2/G4 为证），
但"每回合 0.6 秒的线上推理 × 分辨稀疏对决所需的 870 核·小时训练"与本季剩余日历不相容；磁带入口
<1 ms 查表的对立面正是这个成本。仪器诚实入档：第一轮 gate1 记录零调用，根因是工具给单参数 `agent(obs)`
传了两个参数、TypeError 被引擎逐步吞掉——6 行污染账本改名保留，修复先于任何门线数字被读取；
90 秒熔断与 3 worker 并行是预算保险丝，未移动任何注册线。**RL 专线至此三条通道全部定价**：
在库选择双重关闭（二十+二十一）、端到端审计关闭（二十二）、蒸馏按既有处置"搁置未证伪"。
交回组合级的，是那条完整归因链和 09-25 前的槽位决断、main/标签推送、Apache 归属欠账。
证据：`src/agent/experiments/results/baked_policy_audit_20260920/{gate1..4,audit_summary,decision}.json`
与逐局账本。


<!-- END ORIGINAL rs-087 -->

<a id="rs-088"></a>
<!-- BEGIN ORIGINAL rs-088 -->
## RL 专项线组合评审（2026-09-20 16:20Z，`STOP_AND_REPORT`，操作员目标=本线授权源）

目标要求的顺序 1–5 已全部由注册卡消费：**选择器天花板**（二十：F1 train 下界 +712<2000，异质性真实但重尾）、
**价值学习器基线**（二十一：CART 与 BC 热身 PG 在 fresh 段双双负、弃权格逐字 0）、
**端到端四问审计**（二十二：G1 603 ms/回合、G3 868 小时两问不过；G2/G4 过——形态可行、算术不可行）。
顺序 2（BC→PPO）与 5（更大原子动作空间）被同一审计约束；顺序 4（蒸馏）卡在 DISTILL-01 的先决合同上——
**当下不存在"先于生产控制有独立闭环增益"的可执行教师**（生成线十四~十九关闭、OSS 高分层按合同不得为教师），
这是合同推理不是实验否定，维持"搁置未证伪"。顺序 6–7（导出接入、发布）没有过门模型可消费。
**结论：本季度 RL 专项线无可再注册的深网卡，状态 STOP_AND_REPORT。** 交回操作者的三件（全部与线无关但同一时钟）：
09-25 前终评槽位决断（现 latest-two V50 2448.4 / Countering 2354.4，Peak Farm 槽外 2498.9，未收敛）；
main 推送与三笔 09-20 上传补 `sub/` tag；Apache 归属欠账。线资产已入库：96 簇×13 臂×2 座反事实标签带
960000–960047（标签已消费声明在册）、三件量尺工具、四问审计仪器与其冻结门线。

<!-- END ORIGINAL rs-088 -->

