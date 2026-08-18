# Kaggriculture Research Portfolio

本文是唯一的当前、带日期研究状态索引。机制事实看 `MODELING.md`，稳定问题合同看 `PROBLEM_MAP.md`，实现契约看 `BLUEPRINT.md`，完整旧实验按 ID 在 `EXPERIMENT_HISTORY.md` 和结果目录检索。

## 1. 当前状态

状态口径：2026-08-18，Asia/Shanghai。公开分是动态外部观测，不是跨时间策略消融。

| 项目 | 当前事实 | 证据与边界 |
|---|---|---|
| `main` production | `staged_cap2=true`、`terminal_sweep=true`、`opening_book=false`；三象限上限，wheat 50 / melon 15 / strawberry 34；Hungarian；其余研究层 OFF | `src/agent/params/strategy.json`；`main` 尚未合入 P3 overlay |
| incumbent | `55475353` / `6ad08fe`，可恢复安全锚；`55514254`、`55575310` 是同策略 lineage 的 restore，不是新策略 | `SUBMISSIONS.md`；submission tags |
| 最新 challenger | `55575319`，P3 15-bucket `overlay_lookup`；本地三块均对 production `8W/0L`，但长期 publicScore 约 `941.5`，只有有限线上改善，未形成夺冠级阶跃 | `sub/2026-08-17-p3-lookup-55575319^{commit}` = `2c6ea81`；动态场强限制跨提交比较 |
| latest-2 最近记录 | `{55575319, 55575310}` | 在线动作前必须重新查询，不从本文推断当前槽位或额度 |
| 生产与线上差异 | `55575319` 的 `overlay_lookup=true` 仍只在远端实验分支；`main` 不能被称为该 artifact 的源码 | 分支 diff 与 submission tag |
| 总体差距 | 多轮局部变体大多落在相近 rating 带；本地对自身 production 的极强结果没有等比例转化为强手层胜率 | P3 线上复核；历史 submissions；不可把 rating 当比例尺度 |

## 2. 路线组合看板

| 路线 | Problem ID | 当前最好证据 | 已排除的具体实现 | 当前状态 | 下一问题 |
|---|---|---|---|---|---|
| 机制与账本 | `MECH-01` | 1.32.6 的动作、价格、town、作物、动物与库存关键语义已有源码/微测 | 旧 1.32.4 town 阶跃、错误 SELL/BUY 假设 | `STABLE_FOUNDATION` | 仅在版本或未覆盖边界变化时重开 |
| 生产与资本 | `ECON-01` | staged 三象限、mixed herd、terminal sweep 构成当前启发式基线 | Q48 coarse posture、Windows capital beam v1/v2、P2/P2B 玩具账本 executor | `OPEN` | 需要 engine-aligned、能维持活农场且显示 oracle gap 的资本模型 |
| 市场博弈 | `MARKET-01`、`OPP-01` | MARKET-02 独立 robust/CVaR Bellman residual 为 0；OPP self-play 标签退化，incumbent 数据非退化 | E7/E8 粗响应、合成 HMM 当真实信念、production self-play 当唯一对照 | `OPEN / HIGHEST` | 唯一 `PLAN_READY`：`CARD-MARKET-03` 端到端生产候选 |
| 路径与调度 | `ROUTE-01`、`ASSIGN-01`、`SCHED-01` | Hungarian 生产可用；foundation 上 BFS=A* 10,010/10,010 | ROUTE-ZONE-001、mission stick、旧 deadline scheduler；foundation 随机 Manhattan gap 不能评价生产 cost | `OPEN` | 建立含障碍、rank、资源、deadline 的 engine-aligned 小任务图 oracle |
| 搜索与 value | `VALUE-01` | production-state atlas 可生成标签，但注册的 `ledger_proxy` macro Spearman `-0.036` | P2-P2J 弱教师；P4 宽目录；P5 terminal evaluator；VALUE-02 当前 evaluator | `OPEN` | 不自动开 VALUE-03 |
| 蒸馏与 ML | `DISTILL-01`、`OPP-01` | P3 lookup 三个 split 均改善 production，端口等价 | replay 动作模仿、无 oracle gap teacher、复用 seed 的 crop-cap 蒸馏 | `OPEN` | 先解决 VALUE/OPP 标签质量；不先选 CART、GBDT 或深网 |
| 评测外部有效性 | `EVAL-01` | P3 对 production `15W/1L`、对 incumbent `16W/0L`，但 per-seed margin transfer Spearman `-0.032` | production 作为唯一 control、own cash、退化 scripted matrix、短期 public score | `OPEN / CROSS-CUTTING` | 所有生产候选必须同时对 production、incumbent、P3 闭环 |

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

## 4. 当前研究卡片

卡片状态遵循 `PROBLEM_MAP.md`：`DRAFT -> PLAN_READY -> RUNNING -> DECIDED -> ARCHIVED`，也可为 `BLOCKED`。任何目标模式结束后必须重新比较路线瓶颈，只留下一个最高优先级 `PLAN_READY` 卡片；不得因上一轮做过某路线便自动延续。VALUE-02、MARKET-02、OPP-01、EVAL-01、OPP-02 的完整证据由 `archive/win/value-atlas-v1` 保存；当前唯一 `PLAN_READY` 是新分支上的 `CARD-MARKET-03`。

每张卡片必须包含以下组合治理字段：

- **class**：`FOUNDATION` 只建立可复用机制/工具；`DIAGNOSTIC` 只判别假设、数据或评测；`PRODUCTION_CANDIDATE` 必须包含从实现、闭环消融到 release gate 的明确路径。
- **submission_capable**：只有 `PRODUCTION_CANDIDATE` 可为 `yes`；`yes` 仍不替代严格配对、安全、性能、打包和 latest-two 门禁。
- **distance_to_upload**：列出上传前仍需完成的具名阶段数量和名称；若依赖尚未成立，写 `BLOCKED: <dependency>`，不得用主观百分比。

一条 `exp/<os>/<topic>` 分支只能执行一张卡片。卡片内部可以有预注册的分阶段停止门；卡片一旦 `DECIDED`，当前分支必须停止并保存证据，但 submission campaign 不因此结束。若 campaign 预算尚未耗尽，agent 必须重新比较路线，在从最新 `origin/main` 创建的新分支上启动下一张卡；需要前卡资产时只选择性移植已审计依赖，不沿用已决分支。连续两张已决卡若均为 `FOUNDATION`/`DIAGNOSTIC`，不得自动把第三张非生产卡设为 `PLAN_READY`；下一步只能是 `PRODUCTION_CANDIDATE` 或在 campaign 预算确已耗尽时结束。非生产卡不得因某项离线门通过而自动接生产、进入 release gate 或上传。

### CARD-VALUE-02 Production-State Value Atlas

- **状态**：`DECIDED_REJECT`（拒绝当前 evaluator，不关闭 `VALUE-01`）
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: registered evaluator showed no oracle gap`
- **证据**：`archive/win/value-atlas-v1`；development 256 状态；`ledger_proxy` macro Spearman `-0.036`。validation/holdout 未读，未训练 student，未改生产。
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

- **状态**：`DECIDED_ACCEPT`（仅接受合成信念 Bellman 正确性）
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: synthetic belief is not a live production consumer`
- **Problem**：`MARKET-01`。
- **证据**：`archive/win/value-atlas-v1`；WHEAT 45,864 状态和 WHEAT+MELON 小门中 expected/robust/CVaR 独立递推 residual 均为 0。未接生产、未读 holdout。

### CARD-MARKET-03 Interval-Belief Consumer

- **状态**：`PLAN_READY`
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`9: conservation -> forecast -> offpath -> smoke -> validation -> holdout -> release -> dedup guard -> upload`
- **Problem**：`MARKET-01`、`OPP-01`、`EVAL-01`。
- **唯一假设**：从 incumbent/P3 闭环数据得到的非退化次日 WHEAT（门后 MELON）净卖出区间，经独立 robust/CVaR continuation 消费后，能同时提高相对 production、incumbent 和 P3 的配对 game-margin。
- **输入/输出**：仅公开历史、市场状态、己方库存和期限 -> 现有 Top-10 订单内的 WHEAT/MELON sell cap/rank。不得读取对手私有 shed。
- **代码范围**：默认 OFF 的 `interval_cvar_consumer`、离线 forecast/闭环 runner、微测和结果；不复用 `e6_consumer`，不改 P3 artifact。
- **已接入基础资产**：从 `archive/win/value-atlas-v1` 选择性移植 MARKET-02 的独立 expected/robust/CVaR Bellman 实现、预注册、小型结果与微测；通用区间指标位于 `tools/interval_metrics.py`。未合入旧 OPP-02 split/runner 或大型派生表，尚未实现本卡 consumer。
- **数据边界**：forecast `13800-13879`；闭环 `13900-13939`；两个 holdout 密封到各自 validation 通过。既有 `13000-13779` 全部禁止复用。
- **正确性与指标**：WHEAT/MELON 守恒 0 mismatch；forecast interval score/coverage/width；三个冻结对手均用双座位 cluster、Wilson 和 paired game-margin；own cash/publicScore 禁止晋级。
- **通过线**：完整阈值见 `src/agent/experiments/prereg/interval_belief_consumer.json`。任一阶段失败即 `DECIDED_REJECT`，不得开 MARKET-04。
- **上传身份门**：启用层必须产生区别于 production/incumbent/P3 和历史 artifact 的固定 probe 行为指纹；规范 package SHA-256 与行为指纹均须通过 `tools/submission_guard.py`。相同 artifact 不得作为 challenger 重提。
- **预算/停止**：最多 48 小时、8 workers、RSS 75%；fail closed。全门通过后自主上传一次并立即停止等待收敛。

### CARD-SCHED-02 Engine-Aligned Task Graph

- **状态**：`DRAFT`
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: task schema, exact objective, and production consumer are unspecified`
- **Problem**：`ROUTE-01`、`ASSIGN-01`、`SCHED-01`。
- **目的**：从真实 production `task_cost` 和任务依赖构造小型 exact benchmark。
- **阻塞**：尚未冻结任务图 schema、资源携带语义和 exact objective；不得把 foundation 随机 Manhattan benchmark直接扩到更多实例。

## 5. 滚动目标与计划模式

计划模式收到卡片 ID 后先做 completeness audit，再将步骤逐项映射到该卡的 oracle、指标、预算、停止条件和交付物。若卡片不是 `PLAN_READY`，只补规格或报告阻塞，不实现。

一次 submission campaign 可以在同一轮对话或长任务中连续执行多张原子卡片。调用 prompt 必须明确卡片数、repair、算力/墙钟和上传授权预算；本文负责当前路线和卡片状态，不缓存该次授权。单卡失败、接受 foundation 或完成诊断都不是 campaign 结束条件。

每张卡结束时必须：

1. 将本轮卡片标为 `DECIDED`、`BLOCKED` 或保持 `RUNNING`，附 evidence commit/path。
2. 重新比较路线看板，不默认继承当前 lane。
3. 检查连续非生产卡计数；达到两张时下一张必须是 `PRODUCTION_CANDIDATE`，不得自动续开第三张非生产卡。
4. 若 campaign 预算尚未耗尽，留下恰好一个合规的 `PLAN_READY` 下一卡，并从最新 `origin/main` 创建新实验分支继续；不得等待用户手工翻卡。

一轮对话、目标执行或其他 agent 长任务的最终回复必须输出以下且仅以下一个正常终态：

- `UPLOADED_WAITING_CONVERGENCE`：一个行为指纹全新的 challenger 已实际上传，submission ledger、artifact registry、commit/tag、包哈希和上传时间均已记录。随后立即停止开发与轮询。
- `NO_QUALIFIED_CHALLENGER`：调用 prompt 给定的 campaign 卡片/repair/算力或墙钟预算已经耗尽，或所有可执行路线均有证据阻塞，且没有候选通过全部上传门禁。必须列出已关闭实现、剩余不确定性和下一轮最高价值路线；不得为制造上传而重提旧 artifact、提交失败候选或放宽门禁。

`DECIDED_*`、`BLOCKED`、`FOUNDATION_PASS`、完成 release 之前的打包，以及单张卡没有 survivor，都只是卡片状态，不得冒充 campaign 终态。未明确给出上传授权的调用不构成 submission campaign；agent 必须在 completeness audit 阶段请求授权，不得先运行 outcome-bearing campaign 后再用权限缺失制造第三种终态。

## 6. 维护规则

- 当前路线状态和卡片只写本文；完成细节归档到 `EXPERIMENT_HISTORY.md`。
- `PERSPECTIVES_ANALYSIS.md` 只能生成 DRAFT 假设，不能直接创建 PLAN_READY 或授权实现。
- `SUBMISSIONS.md` 只记录实际上传与 artifact 复盘；没有可靠旧证据时标 `LEGACY_NO_REVIEW`，禁止补写故事。
- 远端实验结果必须带 branch、commit 和 evidence path。只有选择性审计合入后，才可称为 `main` 资产。
- 在线动作前重新查询 submission、latest-2 和额度；本文不缓存操作授权。
