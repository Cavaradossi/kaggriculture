# Kaggriculture Research Portfolio

本文是唯一的当前、带日期研究状态索引。机制事实看 `MODELING.md`，稳定问题合同看 `PROBLEM_MAP.md`，实现契约看 `BLUEPRINT.md`，完整旧实验按 ID 在 `EXPERIMENT_HISTORY.md` 和结果目录检索。

## 1. 当前状态

状态口径：2026-08-18 CLI；`date` 为 UTC，北京时间 = UTC+8。公开分是动态外部观测，不是跨时间策略消融。墙钟等待至少 **2 小时**；提交后若已出现公开败局，将该 submission 的 publicScore 视为实际上限已锁定。仍须攒够对局看 W/L，禁止按分钟分轮换。

压缩/接管必须保留：`main` 是唯一集成真相；实验分支只许 `exp/<os>/<topic>`；teacher-v1 `0745be0` 是归档；脏工作区已 `stash@{0}`（勿合入 main）。`.wt_value_atlas` 停在 `exp/win/market-03`，不是 VALUE-02。

| 项目 | 当前事实 | 证据与边界 |
|---|---|---|
| `main` production | `staged_cap2=true`、`terminal_sweep=true`、`opening_book=false`；三象限上限，wheat 50 / melon 15 / strawberry 34；Hungarian；其余研究层 OFF | `src/agent/params/strategy.json`；`main` 尚未合入 P3 overlay |
| incumbent | `55475353` / `6ad08fe`，可恢复安全锚；`55514254`、`55575310`、`55594768` 是同策略 lineage 的 restore，不是新策略 | `SUBMISSIONS.md` |
| 最新 challenger | `55611330` yarn14 | CLI **886.2** COMPLETE。35 公开 19W/16L。低于同窗 melon12 **888.4**、dump **914.2** | catalog `replay_catalog/submissions/55611330.json`；已有公开败局，分视为上限锁定 |
| 上一 challenger | `55604954` melon12。同刻 CLI **888.4** | catalog 37 public 19W/18L |
| dump 仍在榜 | `55599729` dump_shed。同刻 CLI **914.2** | 已不在 latest-2（被 yarn14 挤出） |
| 被挤出槽位 | sticky `55594744`、restore `55594768`、dump `55599729` 均已离开 latest-2 | CLI 2026-08-19T03:41Z |
| latest-2 | `{55611330=886.2, 55604954=888.4}` | 2h 等待已过。yarn14 未过 melon12/dump。禁止再传 yarn 类帽。 |
| 生产与线上差异 | `main` 仍无 overlay、仍 melon 15 / yarn 18。线上最新包是 melon12+yarn14 | 实验树 `.wt_yarn_herd14`；`main` 未改 |
| 总体差距 | 本地对自身 live 近亲的极强结果没有等比例转化为强手层胜率。公开榜第一 **tetsuya 3127.5**（2026-08-19 CLI）；カワシギ **3127.1** 第二。我方启发式带约 890–930 | 不可把 BT rating 当现金比例；第一名会换人 |

## 2. 路线组合看板

| 路线 | Problem ID | 当前最好证据 | 已排除的具体实现 | 当前状态 | 下一问题 |
|---|---|---|---|---|---|
| 机制与账本 | `MECH-01` | 1.32.6 的动作、价格、town、作物、动物与库存关键语义已有源码/微测 | 旧 1.32.4 town 阶跃、错误 SELL/BUY 假设 | `STABLE_FOUNDATION` | 仅在版本或未覆盖边界变化时重开 |
| 生产与资本 | `ECON-01` | staged 三象限、mixed herd、terminal sweep 构成当前启发式基线 | Q48 coarse posture、Windows capital beam v1/v2、P2/P2B 玩具账本 executor | `OPEN` | 需要 engine-aligned、能维持活农场且显示 oracle gap 的资本模型 |
| 市场博弈 | `MARKET-01`、`OPP-01` | opponent tracker 与引擎 market micros 可用；foundation 单品 WHEAT DP 生成 front-run/withhold 假设。TOP10 近窗同时存在「不砸肥」与「肥 1800–2900」两盆，说明共享市场仍可能有价值，但当前瓶颈是我方达不到那些产能/现金路径 | E7/E8 粗响应、E2.A、E3、Q55 错误 consumer 实现；用 TOP10 切片「关闭市场线」 | `OPEN / PORTFOLIO_FROZEN` | 教师能在引擎里达到 dump 规模库存或证明该规模无 oracle gap 之前，不新开 MARKET/OPP 卡 |
| 路径与调度 | `ROUTE-01`、`ASSIGN-01`、`SCHED-01` | Hungarian 生产可用；foundation 上 BFS=A* 10,010/10,010 | ROUTE-ZONE-001、mission stick、旧 deadline scheduler；foundation 随机 Manhattan gap 不能评价生产 cost | `OPEN` | 建立含障碍、rank、资源、deadline 的 engine-aligned 小任务图 oracle |
| 搜索与 value | `VALUE-01` | P2K 小 option 曾产生可蒸馏标签；foundation atlas runner 可断点续跑 | P2-P2J 多个饥饿/弱教师；P4 宽目录；P5 当前 terminal evaluator；把线上 1s/6.5GiB 当作教师停止条件 | `OPEN / HIGHEST` | `unbounded-offline` 计划编译器 + 引擎反事实，目标打赢公开高分层的可执行对照；高分层只做 Observe 网格 |
| 蒸馏与 ML | `DISTILL-01`、`OPP-01` | P3 lookup 三个 split 均改善 production，端口等价 | replay 动作模仿、无 oracle gap teacher、复用 seed 的 crop-cap 蒸馏、**把高分层当教师** | `OPEN` | 教师必须强于高分 frontier；高分层只做搜索剪枝。不先选 CART、GBDT 或深网 |
| 评测外部有效性 | `EVAL-01` | 双座位 cluster、Wilson、CVaR、封印 holdout；`55604954` 全窗口 19W/18L 显示败局主要是对手 SELL/现金更强，我方板面几乎相同 | 8 场 dump 便利样本、只留败局、弱锚点饱和、短期 public score、用 land2 day-6 签名冒充榜首 oracle | `OPEN / CROSS-CUTTING` | 高分层是剪枝/状态网格，不是蒸馏标签；不得用混合场 19/18 当强手层 Wilson |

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

### 3.5 高分层是剪枝先验，不是教师

蒸馏学生的闭环上限被教师钉住：以高分层行为当标签，压缩后只会「法乎其中得其下」。高分层 replay 仍有用，但只进入 `MODELING.md` §2.3 的 Observe/Infer 网格与剪枝，不是 Synthesize 的教师。教师搜索预算为 `unbounded-offline`；`actTimeout`/overage/线上 RAM 只约束蒸馏学生。`CARD-TOP-TIER-TEACHER` 把 yarn14 上的 land-reserve/草莓序捆绑当成「榜首教师」，规格错误；smoke `19000–19003` 对冻结 yarn14 为 3W/1L、mean +4270、`INCONCLUSIVE`，land2 中位仍为 day 8。P5 否定的是 heuristic terminal，不否定引擎 rollout / CP-SAT / DP 教师家族。打赢冻结 replay 轨迹仍不是打赢 tetsuya 线上策略。

TOP10 各 8 场公开局（`2026-08-19T01:21:25Z`）分成三条**结果盆**，不是因果、不能当 `behavior_label`：

1. **tetsuya**：land2 day 7、购地现金中位 ~2127、day6 畜 8 / 作物格 13 / 现金 ~831、集中卖约 day 13；小麦+草莓为主，肥料件数 ~266。
2. **高通量肥料盆**（カワシギ、peikopon、Gekkotron、Galaxantic、Ueddy、Celiksoy）：land2 day 6、购地现金紧（~200–670）、day6 畜 6 / 作物格 19、集中卖 day 10；肥料 1800–2900，小麦也高。
3. **中小麦、不砸肥**（ReCurSiON、Tschinkel、Timbs）：land2 day 6，肥料规模接近 tetsuya，小麦介于两盆之间。

`day6 hands=0` 与 `hire≈277` 是计量缺陷（obs 未必带齐 crew；HIRE 是下单次数），不是「顶尖零雇工」。这三条盆**支持剪枝网格**，**不支持**克隆或过夜旋钮搜。Explain 已冻结：第一块付费地引擎价 1000；生产另要 1000 储备所以 land2 常拖到 day 8；tetsuya 8 畜+13 作物与砸盘盆 6+19 都超过单象限 25 格（按 2 格/畜）。肥料卖 266 件账本收入约 19551（末件 47），卖 2000 件约 26552（末件 1）。卖窗 day 10 vs 13 仍是 `empirical_hypothesis`。`MARKET-01` 仍冻结优先级。编译器候选 0 永远是 production continuation。

过夜空转的原因是卡片在前提不成立时整卡停止，而不是机器算力不够。教师 v1 已可断点排队（vs-pass seed0 已跑完）；禁止用旋钮笛卡尔积填夜。墙钟按预期约两倍留量，失败后接下一条已预注册作业。`19100–19199` 仍未读。

## 4. 当前研究卡片

卡片状态遵循 `PROBLEM_MAP.md`：`DRAFT -> PLAN_READY -> RUNNING -> DECIDED -> ARCHIVED`，也可为 `BLOCKED`。任何目标模式结束后必须重新比较路线瓶颈，只留下一个最高优先级 `PLAN_READY` 卡片；不得因上一轮做过某路线便自动延续。

每张卡片必须包含以下组合治理字段：

- **class**：`FOUNDATION` 只建立可复用机制/工具；`DIAGNOSTIC` 只判别假设、数据或评测；`PRODUCTION_CANDIDATE` 必须包含从实现、闭环消融到 release gate 的明确路径。
- **submission_capable**：只有 `PRODUCTION_CANDIDATE` 可为 `yes`；`yes` 仍不替代严格配对、安全、性能、打包和 latest-two 门禁。
- **distance_to_upload**：列出上传前仍需完成的具名阶段数量和名称；若依赖尚未成立，写 `BLOCKED: <dependency>`，不得用主观百分比。

一条 `exp/<os>/<topic>` 分支只能执行一张卡片。卡片内部可以有预注册的分阶段停止门，但卡片一旦 `DECIDED`，当前分支和目标执行必须停止；下一张卡只能经重新比较组合后在新分支启动。连续两张已决卡若均为 `FOUNDATION`/`DIAGNOSTIC`，不得自动把第三张非生产卡设为 `PLAN_READY`；下一步只能是 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT`，或明确请求组合/合成审批。非生产卡不得因某项离线门通过而自动接生产、进入 release gate 或上传。

**`CARD-YARN-HERD14` 公开窗已审：886.2，19W/16L，未过 melon12/dump，不轮换。`CARD-TOP-TIER-TEACHER` 为 `DECIDED_REJECT`。`CARD-D1-PLAN-COMPILER` 为 `DECIDED_ACCEPT_FOUNDATION / UNREGISTERED_POSTHOC_LIMITED`。`CARD-D1-TEACHER-GAP` 为 `RUNNING`。`CARD-ORACLE-ABOVE-FRONTIER` 的蒸馏/上传仍未授权。** 禁止打包。蒸馏未授权。

Replay 存取：submission catalog / raw 必须保留 API 窗口内全部公开局（含胜局与自对弈标记）。禁止只存败局。解剖可以先看败局和高分层，但必须用胜局当对照。开环 replay 不是反事实价值。高分层统计只允许进入搜索剪枝/网格，不允许当作教师或 student 标签。

### CARD-D1-PLAN-COMPILER Time-expanded offline plan compiler foundation

- **状态**：`DECIDED_ACCEPT_FOUNDATION / UNREGISTERED_POSTHOC_LIMITED`（分支 `exp/win/d1-plan-compiler`，从最新 `origin/main` 单开；从 `exp/win/oracle-above-frontier` 只选择性移植离线 teacher/日界 option 资产，不承接其蒸馏结论。`time_expanded_plan_compiler.py` 在旧分支曾为未跟踪原型，因此本卡只确认工具合同与迁移治理，不授权 promotion、holdout 或上传。）
- **证据**：2026-08-20 本机 `.venv`：`pytest tests/t0_contract/test_day_boundary_compiler.py tests/t0_contract/test_time_expanded_plan_compiler.py -q` -> 8 passed；`python tools/d1_teacher_gap_eval.py --opponents melon_front_run --seeds 0 --days 6-8 --beam 2` -> `games=1`, `mean_delta_margin=11621.0`, `wins=1`, `losses=0`；`python tools/d1_teacher_gap_eval.py --opponents melon_front_run,fertilizer_wheat_dump,top_tier_cow_sheep_profile --seeds 0 --days 6-8 --beam 2 --out-json src/agent/experiments/results/d1_teacher_gap/smoke_001.json` -> `games=3`, `mean_delta_margin=11826.666...`, `wins=3`, `losses=0`；`python tools/boundary_scan.py` -> `BOUNDARY SCAN OK`。
- **class**：`FOUNDATION`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: teacher gap, distillation student, EVAL-01 release gate, package audit, latest-two safety`。本卡通过后必须停止并报告；不得自动进入打包或上传。
- **Problem**：`VALUE-01`、`ECON-01`、`SCHED-01`、`DISTILL-01`、`EVAL-01`。稳定合同见 `PROBLEM_MAP.md`；机制目标见 `MODELING.md` §D.1。
- **首问**：把 D.1 的「真 CP-SAT/MILP/DP/时间扩展网络离线计划编译器」先落成可复用的 engine-aligned 编译器基座：候选 0 永远是 production continuation，转移/打分可以由官方引擎反事实提供，状态合并、断点、结果 manifest 可审计。
- **假设**：时间扩展 DP over day-boundary macro options 可以作为 D.1 的第一层 theory base，复用现有 production option/patch，但不把高分层 replay 当 behavior label，不使用 P5 heuristic terminal。若该基座能稳定运行，后续 CP-SAT/MILP/更细任务图可以替换 transition 或扩展 option generator，而不改线上 production 默认。
- **输入/输出**：输入为离线 option catalog、search day 集合、官方引擎 seed/opponent factory 或 synthetic transition；输出为 checkpoint、frontier、best plan、option provenance、scorer 标记和 no-BC/no-P5 标记。
- **代码范围**：`tools/engine_plan_teacher.py`、`tools/day_boundary_compiler.py`、`tools/time_expanded_plan_compiler.py`、`tests/t0_contract/test_day_boundary_compiler.py`、`tests/t0_contract/test_time_expanded_plan_compiler.py`。禁止改 `src/agent/params/strategy.json`，禁止改线上默认行为。
- **数据边界**：本卡只做工具基座和 smoke。不得读取 sealed holdout；不得用公开高分层 action 作为标签；若运行官方引擎 rollout，seed 0 可作 smoke，不作为 frontier 证据。
- **正确性 oracle**：合同测试证明 production continuation index 0、option catalog 可审计、DP state merge 取最高分、checkpoint resume 不重算已完成层、observation state key 稳定且随战略 posture 改变。官方引擎 transition 的 scorer 必须记录 `official_engine_terminal`。
- **主指标**：t0 合同测试通过；`python tools/time_expanded_plan_compiler.py --synthetic --days 6-8 --beam 4` 可生成 manifest；`python tools/boundary_scan.py` 通过；若本机环境允许，再跑官方引擎短 smoke。
- **通过线**：上述检查通过，且 `git diff` 显示无线上 production 默认改动。
- **预算**：工具与 synthetic smoke 为本地快速检查；官方引擎 transition 属 `unbounded-offline`，但本卡不以搜索墙钟证明 teacher 强弱。
- **停止条件**：测试失败且无法在本卡范围修复；发现需要改线上 production；需要把高分层 replay 当标签；需要读取 holdout；或官方引擎依赖不可用。若只是环境缺依赖，记录为验证缺口，不伪造通过。
- **交付**：独立分支上的 foundation 编译器、合同测试、运行证据与下一步组合决策。通过本卡不代表 challenger 存在。

### CARD-D1-TEACHER-GAP Engine-aligned compiler teacher vs public-frontier proxies

- **状态**：`DECIDED_ACCEPT`（分支 `exp/win/d1-teacher-gap` 已从最新 `origin/main` 单开，先行预注册 `ae75383`，再选择性移植 `f8a0ed4` 的 D.1 foundation 工具与 Stage A micro-oracle 资产；本卡仅在门禁通过后收束，不向 `main` 改 production 默认。）
- **证据**：2026-08-20 本机 `.venv`：`src/agent/experiments/results/d1_teacher_gap/fixture_battery_gate_001.json` -> 12 games, tracked frozen replay pool, mean delta `+4230.6`, `0 crash`, verdict `PASS`；`src/agent/experiments/results/d1_teacher_gap/yarn14_file_gate_001.json` -> 2 games, yarn14 file-agent, mean delta `+5810.5`, `0 crash`, verdict `PASS`；`src/agent/experiments/results/d1_teacher_gap/production_file_gate_001.json` -> 2 games, current production file-agent, mean delta `+5810.5`, `0 crash`, verdict `PASS`。早期 smoke `smoke_001.json`、`live_proxy_smoke_001.json`、`live_proxy_smoke_003.json` 只作开发期探针，不作为通过线。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`（当前视为 `no`，直到 Teacher Gap、Distill、EVAL、release gate 全部通过。）
- **distance_to_upload**：`BLOCKED`，仍需 4 阶段：Teacher Gap -> Student Distill -> EVAL-01 paired gate -> package/submission guard/latest-two safety。
- **Problem**：`VALUE-01`、`ECON-01`、`SCHED-01`、`DISTILL-01`、`EVAL-01`。依赖 `MODELING.md` §D.1 与 `CARD-D1-PLAN-COMPILER` 的 foundation 工具。
- **首问**：D.1 编译器能否在官方引擎反事实评分下产生一个独立 teacher gap：相对 production continuation、冻结 yarn14、以及公开高分层 replay-agent 代理均不差，并在至少一个主要压力集上有正 mean margin。
- **假设**：以 `time_expanded_plan_compiler.py` 为 DP/时间扩展骨架，配合 `day_boundary_compiler.py` 的 production continuation 与有限 option catalog，可以先产出一个可审计离线 teacher plan；若现有 option catalog 不足，允许在本卡预注册范围内扩展 option generator，但每个新增 option 必须有 provenance、precondition、target、resource reserve、fallback，且不得来自高分层 action cloning。
- **输入/输出**：输入为 D.1 foundation 工具、冻结 option catalog、seed split、opponent factories、公开高分层 replay-agent 代理池与 yarn14/production control；输出为 compiler manifest、best/frontier plan、paired matrix、teacher-gap decision、若通过则后续 distill prereg artifact。
- **代码范围**：`tools/` 离线 teacher/compiler/eval；允许新增 `src/agent/experiments/results/d1_teacher_gap/` 结果文件。禁止改 `src/agent/params/strategy.json`、`main.py` 或线上 production 默认。
- **数据边界**：seed 0 仅 smoke；不得读取 sealed holdout；不得复用已污染 `19000-19003`；`19004-19099` 仍封印，除非本卡明确作为 train/validation split 之一先登记并一次性使用。公开 replay 只作压力代理与剪枝来源，不作 behavior label。
- **正确性 oracle**：候选 0 必须为 production continuation；compiler 输出必须记录 scorer、option catalog hash、seed split、control lineage、crash/illegal 计数；官方引擎 rollout scorer 优先，禁止 P5 terminal。任何 replay-agent 胜利只能写成击败该轨迹代理，不能写成击败 live leaderboard leader。
- **主指标**：paired W/D/L、mean game-margin、crash/illegal=0、teacher best plan 相对 production continuation 的 regret、vs yarn14 非 WORSE、vs replay-top proxy 非 WORSE 且目标压力集 mean margin `>0`。
- **通过线**：Teacher Gap 阶段必须同时满足：0 crash/illegal；candidate vs production continuation mean margin `>0`；candidate vs frozen yarn14 非 WORSE；candidate vs replay-top proxy 非 WORSE 且 mean margin `>0`。上述 2026-08-20 gate 已满足，因此本卡收束为 `DECIDED_ACCEPT`，但不直接上传。
- **预算**：`unbounded-offline`；允许断点与分批运行。墙钟/RSS 不是 teacher 停止条件，但工程故障必须记录并可恢复。
- **停止条件**：compiler 无法恢复断点；option 0 不再是 production continuation；使用高分层 action label；使用 P5 terminal；出现 crash/illegal；或无法在官方引擎/代理池上证明 teacher gap。
- **交付**：一个新实验分支、一组可复现 manifests 与结果 JSON、teacher-gap decision、若且仅若通过则留下下一张 Student Distill 卡为 `PLAN_READY`；否则停止并报告 D.1 当前瓶颈。

### CARD-ORACLE-ABOVE-FRONTIER Unbounded-offline teacher vs public frontier

- **状态**：`RUNNING`（Explain 已冻结；教师 v1 vs-pass seed0 **0 crash**。相对 production continuation：expand_land **+6878**，fert_dump_pref **+11080**，fert_withhold **−118254**。对 `pass` 不是高分层证伪。19100 未读。禁止蒸馏/打包。）
- **证据（Observe 2026-08-19T01:21:25Z）**：CLI TOP10 各 8 场最近公开局。三条结果盆见 §3.5。tetsuya 该窗 8/8、カワシギ 0/8 是近窗采样，不是 BT。yarn14 对 tetsuya 开环 8 局 **2W/6L mean −17438**。strategy.json 网格（land_day7/min_herd4/max_paid3）未超过 yarn14。禁止把开环 2/8 写成击败 leaderboard leader。产物：`.wt_oracle_frontier/src/agent/experiments/results/oracle_above_frontier/`（`observe_multislice.json`、`infer_grid.json`）。
- **class**：`PRODUCTION_CANDIDATE`（教师未过 Falsify 前禁止蒸馏与上传）
- **submission_capable**：`yes`（当前视为 `no`，直到 Falsify 过门）
- **distance_to_upload**：`BLOCKED` 直到 Observe → Infer → Explain → Synthesize → Falsify 全过；其后仍须 DISTILL 学生过 `online-budget` 与 `EVAL-01`。本阶段不上传。
- **Problem**：`VALUE-01`、`DISTILL-01`、`EVAL-01`。协议真源 `MODELING.md` §2.3、§5.1、§8.4、§8.5、附录 D.1。
- **首问**：在不施加 `actTimeout`、overage 或线上 RAM 的前提下，如何让离线教师打赢当前公开高分层的可执行对照。模型内收益、900 带旋钮、imitation fidelity、蒸馏时限一律后置。
- **假设**：`unbounded-offline` 计划编译器（CP-SAT/MILP/日界 DP/时间扩展网络 + 官方引擎反事实，production continuation 永在候选集）能产生独立 oracle gap；高分层全窗口事件只生成 option 网格与剪枝先验（Observe/Infer），不得作为 `behavior_label`。
- **分阶段（禁止跨级）**：
  1. **Observe**：同步当前 CLI **TOP 10** 的公开 replay（每队含胜局与败局，禁止只留败局或只看第一名）。用 `tools/phase_profile.py` 提取 land/herd/crew/SELL/作物事件。现 `replay_catalog/references/top-live.json` 仍以 2026-08-13 カワシギ 为主、缺 tetsuya，必须先补。开环相关只生成候选，不是教师。
  2. **Infer**：由变点提出有限 option 网格（土地日、herd、crop cap、hand、卖窗），含独立 exploration 格（少动物高作物、不同扩地日、四象限）。七段阶段名只是假设。
  3. **Explain**：每条网格边用引擎/账本解释，否则标 `empirical_hypothesis`，不得进 Synthesize。
  4. **Synthesize**：在冻结网格上跑 `unbounded-offline` 教师。打分必须是引擎 rollout 或引擎差分，禁止 P5 terminal、禁止 BC。必须可断点。RSS/时限不是停止条件。新分支 `exp/win/oracle-above-frontier` 从当时最新 `origin/main` 起；禁止在 `exp/win/top-tier-teacher` 续做。
  5. **Falsify**：双座位 paired。0 crash/illegal。主压力：冻结高分层 replay-agent 电池（必要负例：打不赢轨迹则教师弱；打赢轨迹仍不得写成击败其线上策略）。次对照：冻结 yarn14，只证明离开 900 带近亲。晋级「frontier oracle gap」需要教师对 replay-top 电池 **非 WORSE** 且 mean margin `>0`，并在独立 seed 上对 yarn14 非 WORSE；仍须写明「非 live tetsuya 策略」。胜率提升与绝对余额分开报。
- **输入/输出**：Observe 输出事件目录；Infer/Explain 输出带 provenance 的 option 网格；Synthesize 输出离线 `agent()` 教师；Falsify 输出 paired JSON。
- **代码范围**：`tools/` 离线编译器与评测；教师 dist 不得改 `main` production 默认。
- **数据边界**：Observe 用 catalog/API，不消耗闭环 seed。Synthesize/Falsify 未读 `19100–19199`。禁止复用 `13000/14700/16600/17000/18000/19000–19003`。`19004–19099` 仍封印。
- **正确性 oracle**：引擎 pin 与仓库现行 hash 一致；教师相对 production 的 unique 是搜索出的计划，不是手拧 cap；网格文件哈希进入结果。
- **主指标**：paired W/D/L 与 mean game-margin vs replay-top 电池与 vs yarn14。Wilson 不单独晋级。
- **通过线**：Observe 未交付则不得 Infer。Explain 未冻结则不得 Synthesize。Falsify 未过则不得蒸馏。蒸馏前再开学生门：学生必须 `online-budget` 且 holdout 相对 yarn14 `STRICTLY_BETTER`，且不得把高分层当标签。
- **上传门**：学生 Falsify 通过之前永不 package。yarn14 2h 窗与公开分不构成本卡上传理由。
- **预算**：Observe/Infer/Explain 为目录与账本。Explain 已冻结。Synthesize/Falsify 为 `unbounded-offline`；第一版教师 `tools/engine_plan_teacher.py` 必须含 production continuation。vs-pass seed 0 是编译器冒烟，不消耗 `19100–19199`。有断点后墙钟按预期约两倍留量并预注册失败后继作业。
- **停止条件**：跨级、把高分层当教师、用 P5 terminal 打分、用线上时限裁剪教师、crash、或把打赢 replay 轨迹写成击败 live leader。
- **交付**：本卡一个 campaign；Observe 产物必须先入库再授权下一阶段。
- **禁止**：CART/GBDT 先于教师；opening_book 当教师；再拧 melon/yarn 后上传。

### CARD-TOP-TIER-TEACHER Closed-loop top-skeleton teacher vs live 900-band

- **状态**：`DECIDED_REJECT`（规格错误：把高分层骨架当教师；smoke 亦未过板面门）。分支 `exp/win/top-tier-teacher`，工作区 `.wt_top_tier_teacher`。不得续做、不得 validation/holdout、不得蒸馏、不得打包。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: rejected`
- **证据**：`.wt_top_tier_teacher/src/agent/experiments/results/top_tier_teacher/summary_smoke.json`。seeds `19000–19003` vs 冻结 yarn14：3W/1L，mean paired margin **+4270**，`INCONCLUSIVE`（非 WORSE）；land2 四 cluster 均为 day **8**，`n_le6=0`。`sell_mean=0` 视为计量缺陷，不作结论。
- **Problem**：`ECON-01`、`VALUE-01`、`DISTILL-01`、`EVAL-01`。
- **拒绝原因**：即使后来把 land2 调到 day 6，教师仍至多是高分层的有损仿制品，压缩后低于 frontier。smoke 还表明「只改 reserve+草莓序」并不能把 yarn14 体推到教师 day-6 节奏；day 8 仍被 `first_land_min_herd` 与现金路径钉住。`19004–19099` 未读，保持封印（`19000–19003` 已污染，下卡不得复用）。
- **对照**：冻结 yarn14。
- **禁止**：在本分支改搜索教师；把 3/4 vs yarn14 写成榜首 oracle gap。

### CARD-YARN-HERD14 Cap yarn-branch herd 18→14 vs live dump

- **状态**：`DECIDED_ACCEPT`（已上传 `55611330`；公开审未过 melon12/dump；未合入 `main`）。分支 `exp/win/yarn-herd14`，工作区 `.wt_yarn_herd14`。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`0`；已上传。公开窗已过：CLI **886.2**，catalog 35 公开 **19W/16L**，land2 仍 day 8/9。不构成下一 challenger。
- **证据**：`.wt_yarn_herd14/src/agent/experiments/results/yarn_herd14/summary_{smoke,validation,holdout}.json`。holdout vs dump **15/16** SB mean **+5627**；CVaR10 52388≥44215。canonical `32e9224c…`，fingerprint `9944b577…`。`main` 的 `yarn_branch_animals` 仍为 18。公开 catalog `replay_catalog/submissions/55611330.json`。
- **Problem**：`ECON-01`、`EVAL-01`。
- **假设**：混合场 19/18 不能用 dump 三场 day-8 单象限板解释。`55604954` 全窗口我方 37 场均 `max_quadrants=3`、land2 仅 day 8/9；我方 SELL mean 胜 110.4 / 负 106.2，峰值畜 16.8 / 17.2。败局对手终局现金 mean 108489、SELL 375.7、峰值畜 13.7；胜局对手 78686 / 221.3 / 13.8。`replay_catalog/references/top-live.json` 中カワシギ样本 land2 day 6、峰值畜 14、SELL 441。生产缺口是中后盘 yarn 支线把畜推到 18、挤占周转，而不是再叠 opening_book / 2c2s / staged-bind 捆绑。
- **唯一变化**：在冻结 melon12 包（P3-port + always dump_shed + `melon_early_cap=12`，即 `55604954` 本体）上，仅将 `staged_cap2.yarn_branch_animals` 18→14。不改 `first_land_day`、现金 reserve、`plant_priority` 接线、`opening_book`、herd freeze-until-land。
- **对照**：主对照冻结 `55599729`（当前 live dump）。次对照冻结 `55604954` 本体（证明 14 相对 18 有配对增益）。禁止只打 `main` production（无 overlay、melon 15）。
- **输入/输出**：日界 `YARN_STORE` 支线畜目标 14；输出可执行 `animal_target` 与 schema-valid 动作。
- **代码范围**：`src/agent/params/strategy.json` 的 `yarn_branch_animals`（及实验覆盖）；新分支 `exp/win/yarn-herd14` 从最新 `origin/main` 起，再移植 melon12 冻结本体。不得在已决的 `exp/win/melon12-prereg` / `overlay-window` / `ledger-herd` 上续做。
- **数据边界**：未读 seed `18000–18035`；smoke 4、val 16、holdout 16；双座位 cluster。禁止复用 `14700`、`16600`、`17000`、`13000` 块。
- **正确性 oracle**：0 crash/illegal；无 `YARN_STORE` 的 cow 支线保持 `cow_branch_animals=14`；候选相对 melon12 冻结包的 unique 仅为该整数。
- **主指标**：双座位 paired W/D/L 与 mean game-margin vs `55599729`；兼报 vs `55604954`。Wilson 不得单独晋级。
- **通过线**：smoke vs dump 4 cluster 非 `WORSE` 且 0 crash 才读 validation。validation vs dump `>=13/16` 且 mean margin `>0` 才读 holdout。holdout 同门且 CVaR10 终局现金不低于 dump 对照。任一对 `55604954` 本体为 `WORSE` 则 `INCONCLUSIVE`，不上传。不得用公开 19/18 或 8 场 dump 样本当本卡门。
- **预算**：每 split 最多按 prereg 固定矩阵（16 seed × 2 seat × 对照数）；p99 与 overage 不超过现行 production 门；RSS 75% 停扩。
- **停止条件**：smoke `WORSE`、validation 不足 13/16、holdout 回退、非法动作、或发现实现不是唯一变化。
- **交付**：一个 `experiment(...)` 含 prereg+实现+结果+decision；更新本卡与 `EXPERIMENT_HISTORY.md`。通过才考虑 release/package；不自动上传。
- **禁止**：CART/GBDT；只下载/只分析败局当门；把 LEDGER-HERD（开局冻 1c4s）或 STAGED-BIND 捆绑当作本卡；在本分支再改 land cash / plant_priority。
- **与三把锁的关系**：dump 便利样本的「day-8 单象限」已被 melon12 全窗口证伪。仍可能相关的是畜群占格（本卡）以及 `buy_land_target>1` 才消费草莓 `plant_priority`（本卡不做，失败后再单独立项）。现金 reserve 导致 land2 晚于教师 day 6 是第三条候选，同样必须单独卡、未读 seed。

### CARD-LIVE-TEACHER-DISTILL Engine teacher vs live dump

- **状态**：`DECIDED_REJECT`。分支 `exp/win/live-teacher-distill`，`.wt_live_teacher`。Smoke `17000–17003` vs `55599729`：8 局 4 cluster **0W/4L**，mean cluster margin **−3368**，0 crash。标签 56 次：`force_sell` 30 / `prod` 26。Train/val/holdout 未读。
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: no oracle gap vs live dump; student forbidden`
- **Problem**：`VALUE-01`、`DISTILL-01`、`EVAL-01`。
- **禁止**：用这批标签拟合表/CART/GBDT；在同 seed 上调宏重跑。

### CARD-MELON12-PREREG Dedicated melon_early_cap=12 vs 55599729

- **状态**：`DECIDED_ACCEPT`（已上传，未合入 `main`）。隔离分支 `exp/win/melon12-prereg`，工作区 `.wt_melon12_prereg`。把 dump-gate 的 POSTHOC 瓜 12 重新预注册到未读 seed `16600–16635`。候选冻结包 P3-port + overlay + cap 12。未叠 staged-bind、未冻 5 头、未开 `opening_book`。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`0`；已上传 `55604954`。CLI ~23:19 UTC publicScore **903.4**；catalog 37 public **19W/18L**。
- **Problem**：`ECON-01`、`EVAL-01`。
- **唯一变化**：`melon_early_cap` 15→12。
- **证据**：`.wt_melon12_prereg/src/agent/experiments/results/melon12_prereg/summary_{smoke,validation,holdout}.json`；decision `decision.json`。holdout vs `55599729` 14/16 mean +4752。
- **禁止**：把分钟级 publicScore 当轮换理由；在本分支再叠 bind/herd/2c2s。

### CARD-EVAL-PUBLIC-WL Public episode W/L vs local self-family gates

- **状态**：`DECIDED`。隔离分支 `exp/win/eval-public`，工作区 `.wt_eval_public`。Listing：`55599729` 14 public + 1 validation（自对弈，座位无法消歧）。Replay 样本 8 场公开：5W/3L，mean margin +17902，但败局对 `MinerUNLEASHED` (−8160)、`nattapon nakakong` (−8322)、`hxaxd` (−538）。弱手 blowout（如 `Lady and tech` +70361）抬高均值。假设得到支持：本地自家族门看不到这些对手。不晋级、不上传。
- **class**：`DIAGNOSTIC`
- **submission_capable**：`no`
- **distance_to_upload**：`BLOCKED: diagnostic has no upload path`
- **Problem**：`EVAL-01`。
- **证据**：`src/agent/experiments/results/eval_public/{episode_listings.json,replay_sample_wl.json,decision.json}`。
- **禁止**：用该 8 场样本给 melon12 晋级或估计公开胜率；原始 replay 进 Git。后续公开诊断必须用 API 全窗口再按高分层，不得再抽便利 8 场。

### CARD-DUMP-GATE Delay dump vs 55599729

- **状态**：`DECIDED_REJECT_PROMOTION`（预注册 DELAY12/FLOOR 失败或无效；POSTHOC melon12 不得作为本卡上传授权）。Melon12 已由 `CARD-MELON12-PREREG` 独立完成。`DUMP-STRAW-FIRST-001` validation 14/16 但 holdout 未读，不得在本卡续跑。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`BLOCKED: card decided; straw-first would need a new branch and unused seeds`
- **Problem**：`MARKET-01`、`EVAL-01`。
- **证据**：`.wt_dump_gate/src/agent/experiments/results/dump_gate/{probe_ledger.json,decision.json}`。
- **禁止**：2h 窗未到不上传；把 POSTHOC holdout 当预注册晋级；把 `55599729` 早期低分当锁定上限。

### CARD-OVERLAY-FORCESELL Always dump_shed from day 8

- **状态**：`DECIDED_ACCEPT`（已上传，未合入 `main`）。分支 `exp/win/overlay-window`，工作区 `.wt_overlay_window`。窗口化 overlay 与二次 sanitize 相对 sticky 为 `WORSE` 或行为恒等。Always `force_sell` 通过 smoke/validation/holdout。
- **class**：`PRODUCTION_CANDIDATE`
- **submission_capable**：`yes`
- **distance_to_upload**：`0`；已上传 `55599729`。CLI ~23:19 UTC **906.7**（16:32 UTC 快照 874.7）。仍在 latest-2。
- **Problem**：`MARKET-01`、`DISTILL-01`、`EVAL-01`。
- **唯一变化**：P3-port 本体上，day≥8 每回合 dump_shed，替代 15-bucket lookup + sticky 锁定。
- **证据**：`exp/win/overlay-window` @ `9d58eee`；`src/agent/experiments/results/overlay_window/summary_{smoke,validation,holdout}_forcesell.json`。
- **禁止结论**：本地 16/16 不能当作公开榜阶跃；`main` 生产默认未改。

### CARD-VALUE-02 Production-State Value Atlas

- **状态**：`DECIDED_REJECT`。隔离分支 `exp/win/value-atlas-prod` @ `031dfc2`。Smoke 8 状态已证明可观测 shed-MTM evaluator 无排序力（分层 Spearman 约 0，mid/liquidation 为负）；cash-only 与 game-margin ~0.97 只说明固定对手时 margin≈own cash，不是 teacher。按停止条件不扩到 2,000 状态、不读 holdout、不蒸馏。fork 与 shared-state 观测事实保留给后续 VALUE 卡。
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
