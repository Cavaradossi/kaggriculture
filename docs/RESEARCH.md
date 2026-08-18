# Kaggriculture Research Portfolio

本文是唯一的当前、带日期研究状态索引。机制事实看 `MODELING.md`，稳定问题合同看 `PROBLEM_MAP.md`，实现契约看 `BLUEPRINT.md`，完整旧实验按 ID 在 `EXPERIMENT_HISTORY.md` 和结果目录检索。

## 1. 当前状态

状态口径：2026-08-18 CLI；`date` 为 UTC，北京时间 = UTC+8。公开分是动态外部观测，不是跨时间策略消融。墙钟等待至少 **2 小时**；提交后若已出现公开败局，将该 submission 的 publicScore 视为实际上限已锁定。仍须攒够对局看 W/L，禁止按分钟分轮换。

压缩/接管必须保留：`main` 是唯一集成真相；实验分支只许 `exp/<os>/<topic>`；teacher-v1 `0745be0` 是归档；脏工作区已 `stash@{0}`（勿合入 main）。`.wt_value_atlas` 停在 `exp/win/market-03`，不是 VALUE-02。

| 项目 | 当前事实 | 证据与边界 |
|---|---|---|
| `main` production | `staged_cap2=true`、`terminal_sweep=true`、`opening_book=false`；三象限上限，wheat 50 / melon 15 / strawberry 34；Hungarian；其余研究层 OFF | `src/agent/params/strategy.json`；`main` 尚未合入 P3 overlay |
| incumbent | `55475353` / `6ad08fe`，可恢复安全锚；`55514254`、`55575310`、`55594768` 是同策略 lineage 的 restore，不是新策略 | `SUBMISSIONS.md` |
| 最新 challenger | `55599729`，`ART-OVERLAY-FORCESELL`：P3-port 本体 + day≥8 固定 dump_shed。源 `.wt_overlay_window`。val/holdout 对 production、incumbent、sticky `55594744` 均为 `16/16` `STRICTLY_BETTER` | 上传 `2026-08-18 11:24:56` UTC = `19:24` 北京；CLI `PENDING`；canonical `6a91bd72…` |
| 上一 challenger | `55594744`，P3 lookup port；CLI ~11:24 UTC publicScore **902.9**（早先 940.9） | `.wt_p3_port` `p3_port/decision.json`；将被 latest-2 新包挤出 |
| 被挤出槽位 | `55575319` 现 publicScore **889.0**（曾约 941.5） | 同日 CLI；分数随场强变化 |
| latest-2 最近记录 | `{55599729=PENDING, 55594768=883.5}`；`55594744=902.9` 仍在列表直至新包 COMPLETE | CLI 2026-08-18 ~11:25 UTC / 19:25 北京。额度 `numToday=3` `numAllowedNow=2` `numTotal=26`。墙钟等到 `13:24` UTC / `21:24` 北京后再判断 |
| 生产与线上差异 | `main` 仍无 overlay。线上将变为 always-force-sell P3-port，不是 lookup 表 | 实验树 `overlay_lookup.py`；`main` 未改 |
| 总体差距 | 本地对自身 production 的极强结果没有等比例转化为强手层胜率。公开榜第一约 3188（カワシギ，2026-08-18 CLI） | 不可把 rating 当比例尺度 |

## 2. 路线组合看板

| 路线 | Problem ID | 当前最好证据 | 已排除的具体实现 | 当前状态 | 下一问题 |
|---|---|---|---|---|---|
| 机制与账本 | `MECH-01` | 1.32.6 的动作、价格、town、作物、动物与库存关键语义已有源码/微测 | 旧 1.32.4 town 阶跃、错误 SELL/BUY 假设 | `STABLE_FOUNDATION` | 仅在版本或未覆盖边界变化时重开 |
| 生产与资本 | `ECON-01` | staged 三象限、mixed herd、terminal sweep 构成当前启发式基线 | Q48 coarse posture、Windows capital beam v1/v2、P2/P2B 玩具账本 executor | `OPEN` | 需要 engine-aligned、能维持活农场且显示 oracle gap 的资本模型 |
| 市场博弈 | `MARKET-01`、`OPP-01` | opponent tracker 与引擎 market micros 可用；foundation 单品 WHEAT DP 生成 front-run/withhold 假设 | E7/E8 粗响应、E2.A、E3、Q55 错误 consumer 实现 | `OPEN` | 修正 robust/CVaR continuation，并在真实生产状态上验证，不直接接 production |
| 路径与调度 | `ROUTE-01`、`ASSIGN-01`、`SCHED-01` | Hungarian 生产可用；foundation 上 BFS=A* 10,010/10,010 | ROUTE-ZONE-001、mission stick、旧 deadline scheduler；foundation 随机 Manhattan gap 不能评价生产 cost | `OPEN` | 建立含障碍、rank、资源、deadline 的 engine-aligned 小任务图 oracle |
| 搜索与 value | `VALUE-01` | P2K 小 option 曾产生可蒸馏标签；foundation atlas runner 可断点续跑 | P2-P2J 多个饥饿/弱教师；P4 宽目录；P5 当前 terminal evaluator | `OPEN / HIGHEST` | 用 production continuation 生成分层状态 atlas，验证 value 是否预测终局 option 排序 |
| 蒸馏与 ML | `DISTILL-01`、`OPP-01` | P3 lookup 三个 split 均改善 production，端口等价 | replay 动作模仿、无 oracle gap teacher、复用 seed 的 crop-cap 蒸馏 | `OPEN` | 先解决 VALUE/OPP 标签质量；不先选 CART、GBDT 或深网 |
| 评测外部有效性 | `EVAL-01` | 双座位 cluster、Wilson、CVaR、封印 holdout 已形成工具链 | 旧弱锚点饱和、own cash、退化 scripted matrix、短期 public score | `OPEN / CROSS-CUTTING` | 解释本地 24W/0L 与线上有限增益之间的分布差异 |

## 3. 关键路线结论

### 3.1 生产不是统一运筹模型

当前线上策略是机制事实、手写阶段规则、replay 启发和局部实验晋级的组合。解析账本提供价格、吸收、shed、现金和期限边界，但没有一个可求解的统一优化器生成完整策略。运筹学只适用于 `ASSIGN-01`、`SCHED-01`、`ECON-01` 等局部合同；博弈、预测、value learning 和统计评测分别使用自己的模型与指标。

### 3.2 P3 lookup：真实小增益，不是架构阶跃

`CHAMP-P3-CONFIRM` 在 seeds 1070-1077、1086-1093、1094-1101 三块均相对 production `8W/0L`，mean paired margin 分别约 `+6437/+6209/+7378`。`P3-LOOKUP-PORT-001` 把同一 15-bucket 表接到当时 production：val/holdout 各 96 局对 production/incumbent `STRICTLY_BETTER`，对冻结 P3 `INCONCLUSIVE`（mean paired 0）。上传 `55594744`（2026-08-18 06:59 UTC = 14:59 北京）后 CLI publicScore 曾 **940.9**，同日 18:43 北京为 **902.9**，restore `55594768` 同日约 17:47 北京查询为 **883.5**（更早快照 891.8）。这仍是有限场上改善，不是夺冠阶跃。把 CLI `06:59` 误当北京时间会把等待窗多算约 8 小时。

证据：`2c6ea81`（confirm）、`3db76c2`（port，未合入 `main`）。`55575319` 已被挤出 latest-2。

### 3.3 P5：当前 evaluator 失败，不关闭搜索家族

P5 完成 micro、4-seed probe 和 4-seed calibration，未运行 720 train，后续 splits 未读。三个 terminal score 对未来 margin 的 mean Spearman 约 `-0.025`，因此停止扩大深度是正确的。远端 decision 使用 `NO_ORACLE_GAP` 措辞过强；准确状态是 `PROBE_REJECTED / TERMINAL_EVALUATOR_NOT_PREDICTIVE`。它否定当前状态表示和 terminal evaluator，不否定 engine rollout、beam 或树搜索家族。

证据由 `archive/win/p5-daily-beam` 固定于 `7937c59`。

### 3.4 Foundation oracles v1：基础资产，不是 teacher

- Atlas：1,000 状态、0 crash；pooled 1/2/4/8 日 Spearman `0.80/0.86/0.92/0.94`，但多数 generator 的 macro 几乎不改变终局；真正敏感的 `early_sell` 一日 top-1 仅 `0.569`。不能据此训练 student。
- Market：引擎 BUY/SELL/lockstep/order cap/cash/town/terminal micros 通过。当前 lookup 的 robust/CVaR 只在本步比较并复用 expected continuation，不是真正的全程 robust/CVaR Bellman policy。
- Scheduling：BFS 与 A* 全一致；4,025 个 Hungarian gap 比较的是 rank-scaled production cost 与纯 Manhattan exact cost，不能判 Hungarian 错。当前资产是 path/assignment benchmark，不是跨回合 scheduling oracle。

证据由 `archive/win/foundation-oracles-v1` 固定于 `580fb62`。不整体合入其约 29k 行结果；后续只选择性移植可复现工具、微测和摘要。

## 4. 当前研究卡片

卡片状态遵循 `PROBLEM_MAP.md`：`DRAFT -> PLAN_READY -> RUNNING -> DECIDED -> ARCHIVED`，也可为 `BLOCKED`。任何目标模式结束后必须重新比较路线瓶颈，只留下一个最高优先级 `PLAN_READY` 卡片；不得因上一轮做过某路线便自动延续。

每张卡片必须包含以下组合治理字段：

- **class**：`FOUNDATION` 只建立可复用机制/工具；`DIAGNOSTIC` 只判别假设、数据或评测；`PRODUCTION_CANDIDATE` 必须包含从实现、闭环消融到 release gate 的明确路径。
- **submission_capable**：只有 `PRODUCTION_CANDIDATE` 可为 `yes`；`yes` 仍不替代严格配对、安全、性能、打包和 latest-two 门禁。
- **distance_to_upload**：列出上传前仍需完成的具名阶段数量和名称；若依赖尚未成立，写 `BLOCKED: <dependency>`，不得用主观百分比。

一条 `exp/<os>/<topic>` 分支只能执行一张卡片。卡片内部可以有预注册的分阶段停止门，但卡片一旦 `DECIDED`，当前分支和目标执行必须停止；下一张卡只能经重新比较组合后在新分支启动。连续两张已决卡若均为 `FOUNDATION`/`DIAGNOSTIC`，不得自动把第三张非生产卡设为 `PLAN_READY`；下一步只能是 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT`，或明确请求组合/合成审批。非生产卡不得因某项离线门通过而自动接生产、进入 release gate 或上传。

### CARD-OVERLAY-FORCESELL Always dump_shed from day 8

- **状态**：`DECIDED_ACCEPT`（已上传，未合入 `main`）。分支 `exp/win/overlay-window`，工作区 `.wt_overlay_window`。窗口化 overlay 与二次 sanitize 相对 sticky 为 `WORSE` 或行为恒等。Always `force_sell` 通过 smoke/validation/holdout。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`0`；已上传 `55599729`。公开收敛窗口未到。
- **Problem**：`MARKET-01`、`DISTILL-01`、`EVAL-01`。
- **唯一变化**：P3-port 本体上，day≥8 每回合 dump_shed，替代 15-bucket lookup + sticky 锁定。
- **证据**：`exp/win/overlay-window` @ `9d58eee`；`src/agent/experiments/results/overlay_window/summary_{smoke,validation,holdout}_forcesell.json`。
- **禁止结论**：本地 16/16 不能当作公开榜阶跃；`main` 生产默认未改。

### CARD-VALUE-02 Production-State Value Atlas

- **状态**：`RUNNING`。隔离分支 `exp/win/value-atlas-prod`，工作区 `.wt_card_value_02`。Runner：`tools/card_value_02_atlas.py`。Smoke 8 状态（seed `13000`，days `5/11/18/25`，sources production+P3）：fork 等价通过；每层 ≥6 个 action-hash distinct option；0 crash。必须用 Kaggle `__get_shared_state` 观测，直接读 `env.state[i].observation` 会让座位 1 近乎 PASS。可观测 shed-MTM evaluator 的分层 Spearman 约 0 且 mid/liquidation 为负；labeled cash-only 与 game-margin 高度相关（~0.97）。**未进 validation、未读 holdout、未改生产、未上传**。不得把 smoke 称为 teacher 成功。证据 `exp/win/value-atlas-prod` @ `031dfc2`；`src/agent/experiments/results/card_value_02/smoke.json`。本卡 `submission_capable: no`，不能由 smoke 上传。
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: observable evaluator must first show a preregistered oracle gap; a later production card must still synthesize and close-loop gate a consumer`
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

- **状态**：`DRAFT`
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: opponent transition and production consumer are unspecified`
- **Problem**：`MARKET-01`。
- **目的**：把 expected/robust/CVaR continuation 分开递推，并用小状态穷举验证 Bellman consistency。
- **阻塞**：尚未确定 opponent transition 是否采用固定 adversary、set-valued transition 或 belief distribution，也未登记多产品耦合边界。补齐前不得直接执行。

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

目标模式每轮结束必须：

1. 将本轮卡片标为 `DECIDED`、`BLOCKED` 或保持 `RUNNING`，附 evidence commit/path。
2. 重新比较路线看板，不默认继承当前 lane。
3. 检查连续非生产卡计数；达到两张时执行 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT` 或请求组合/合成审批，不得自动续开第三张非生产卡。
4. 留下恰好一个合规的 `PLAN_READY` 下一卡，或者明确记录“当前无可执行卡片”及缺失条件。
5. 若上传 challenger，立即切换为收敛等待（至少 2 小时 UTC 墙钟 + 足够对局；CLI `date` 先按 UTC 换算）。不在等待窗口继续开发或轮询。首场公开败局视为该分实际上限已锁定。

## 6. 维护规则

- 当前路线状态和卡片只写本文；完成细节归档到 `EXPERIMENT_HISTORY.md`。
- `PERSPECTIVES_ANALYSIS.md` 只能生成 DRAFT 假设，不能直接创建 PLAN_READY 或授权实现。
- `SUBMISSIONS.md` 只记录实际上传与 artifact 复盘；没有可靠旧证据时标 `LEGACY_NO_REVIEW`，禁止补写故事。
- 远端实验结果必须带 branch、commit 和 evidence path。只有选择性审计合入后，才可称为 `main` 资产。
- 在线动作前重新查询 submission、latest-2 和额度；本文不缓存操作授权。
