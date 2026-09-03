# Kaggriculture Research Portfolio

本文是唯一的当前、带日期研究状态索引。机制事实看 `MODELING.md`，稳定问题合同看 `PROBLEM_MAP.md`，实现契约看 `BLUEPRINT.md`，完整旧实验按 ID 在 `EXPERIMENT_HISTORY.md` 和结果目录检索。

## 1. 当前状态

状态口径：**2026-09-03**（UTC `06:24:43Z` 榜单页；`06:25:52Z` top-3 replay 重采样）。公开榜数值均为带时间的动态快照，不能冒充当前排名或跨时间策略消融。线上 replay 已观察 `module_version=1.32.7`；`ENGINE-1.32.7-MILESTONE-001` 已通过完整 release set，作为当前 main 机制、账本、测试和环境合同的接管节点。

**★ 对手池换血警报（2026-09-02 实测，引用外部对照前必读）**：`2026-08-13` 采集的 `top-live.json` 榜首（カワシギ 3244.4）20 天后只剩 **1669.2 / rank 1132**；**旧 top10 全部跌出新 top10，换血 100%**，旧 top10 平均 **−1,293 分**，榜首值 3244.4 → 2891.5。**成因未验证**（全局 BT 重估 / 这些队伍持续产生新对局 / 对手池变强，三者观测相同）——只陈述事实，不断言机制。证据：`replay_catalog/references/leaderboard-2026-09-02.json`。时效规则见 `REPLAY_GOVERNANCE.md §证据新鲜度` 与 `AGENTS.md §Time scope of external evidence`：**榜首身份 3 天**；**top-tier 收益分布 7 天**。过期须标 `STALE:<n>d` 并说明结论中哪些部分不依赖它。引擎事实（定价公式、商店节奏、地价）**不随快照过期**，只随 pin 失效。

压缩/接管必须保留：`main` 是唯一集成真相；实验分支只许 `exp/<os>/<topic>`；teacher-v1 `0745be0` 是归档。`.wt_value_atlas` 停在 `exp/win/market-03`，不是 VALUE-02。

**公开分口径铁律（2026-08-30 定量确认，2026-09-01 复验，禁止违反）**：分数在被挤出 latest-2 时**冻结**（exit 后快照与当前 CLI 值差 0.0）；活跃期内持续漂移且不可拟合——`55931105` 在约 8 小时内 `813.5 → 822.3`（+8.8），而历史观测跨 `-25.6 .. +4.5 分/天`且跨过 0。**不存在可外推的衰减常数**，任何跨 exit 日期的分数校正都是伪造精度。唯一可信比较是**同刻 cohort 中仍处活跃期**的提交。故"challenger 没跑赢 incumbent"这类跨冻结日期的前提**不成立**。

**实验分支记录必须回迁 main**：`exp/win/ship-main-production` 曾完成 prereg→门禁→上传 `55931105`→台账→registry，但全部滞留在未合并分支，导致 `tools/submission_guard.py` 对该 artifact 是**盲区**。已于 2026-09-01 选择性移植修复（台账行、registry 条目、复盘段、`.gitignore`）。按 AGENTS.md 用 transplant，**不要 merge 整个 exp 分支**。

| 项目 | 当前事实 | 证据与边界 |
|---|---|---|
| `main` production | `staged_cap2=true`、`terminal_sweep=true`、`opening_book=false`；三象限上限，wheat 50 / melon 15 / strawberry 34；Hungarian；其余研究层 OFF | `src/agent/params/strategy.json`；`main` 尚未合入 P3 overlay |
| incumbent | `55475353` / `6ad08fe`，可恢复安全锚；`55514254`、`55575310`、`55594768` 是同策略 lineage 的 restore，不是新策略 | `SUBMISSIONS.md` |
| **2026-09-01 challenger（当前）** | `55931105` `ART-SHIP-MAIN-PRODUCTION` = main production 树本身（`staged_cap2` + `terminal_sweep` + Hungarian，无 overlay） | 上传 `2026-09-01 03:46:14Z`。CLI `2026-09-01T15:24:59Z` **822.3**（**活跃**，同日约 `07:20Z` 为 813.5，8h +8.8）。37 局。**与 main `dfc2aa1` 字节等价**（`tools/package.py` 复现 canonical `5199b0cd…`），故本地门禁证据直接适用 |
| 与 `55931105` 同刻唯一可比 | `55772526` **830.5**（仍活跃） | 差 8.2 < `55931105` 自身 8h 漂移 8.8 → **不可判定**。要真比须再花槽位让两者同窗观测 |
| 已冻结、不可比（禁止用于排序） | `55599729` 914.2、`55475353` 931.4、`55594744` 902.9、`55514254` 899.4、`55604954` 836.6、`55611330` 820.5 | 均已退出 latest-2，分在退出时冻结。冻结分高于活跃分是**早期对手弱**的产物，不是策略优劣证据 |
| latest-2 当前 | `{55931105=822.3, 55772526=830.5}`（活跃）；额度 `numToday=1` `numAllowedNow=4` `numTotal=30` | CLI `2026-09-01T15:24:59Z`；上传前必须实时查询 |
| 生产与线上差异 | **已消除**：`55931105` 就是 main production 树（`opening_book=false`、melon 15 / yarn 18、无 overlay） | 字节等价验证见上；`src/` 内 grep 无 `force_sell`/`dump_shed`/`overlay_lookup` |
| 总体差距（2026-09-03 06:24:43Z 顶 50 页） | 榜首 **curiosity 2943.8**、Crop Dusta 2937.1、Dmitry Larko 2935.7。本快照是 `--page-size 50`，**不含**我方名次 | 截止 **2026-09-30 23:59 UTC**。不可把 BT rating 当现金比例；任何当前排名必须实时查询 |
| **收益对照（same-draw，不是无条件均值）** | 见 **§3.9**。差抽取（day-9 草莓店实例 ≤1）上 top-tier 中位收益仍约 9.2万–9.6万，我方约 6.5万 | 禁止再用「我方倒霉子集均值 − 他们无条件均值」当主缺口 |
| 榜单快照时效 | `leaderboard-2026-09-03.json`：身份引用有效至 **2026-09-06**；收益分布有效至 **2026-09-10**。`top-live-2026-09-03.json` 同源 top-3。`leaderboard-2026-09-02.json` / `top-live-2026-09-02.json` 保留作换血对照 | 过期后重采样；旧快照**不覆盖** |
| 榜首身份 | **数小时内会变**：2026-09-02 02:59Z tetsuya 2891.5；08:56Z Crop Dusta 2905.4；**2026-09-03 06:24:43Z curiosity 2943.8** | 引用"榜首"必须带采样时刻；跨小时比较无意义 |

## 2. 路线组合看板

| 路线 | Problem ID | 当前最好证据 | 已排除的具体实现 | 当前状态 | 下一问题 |
|---|---|---|---|---|---|
| 机制与账本 | `MECH-01` | 1.32.7 source/wheel、hinge 价格真源、capability 与差分测试已由 main 里程碑固化 | 旧 1.32.4 town 阶跃、错误 SELL/BUY 假设、跨版本复用 1.32.6 utility | `READY` | 后续机制结论绑定 1.32.7 hash；升级时重新审计差分 |
| 生产与资本 | `ECON-01` | staged 三象限、mixed herd、terminal sweep 构成当前启发式基线 | Q48 coarse posture、Windows capital beam v1/v2、P2/P2B 玩具账本 executor | `OPEN` | 需要 engine-aligned、能维持活农场且显示 oracle gap 的资本模型 |
| 市场博弈 | `MARKET-01`、`OPP-01` | opponent tracker 与引擎 market micros 可用；foundation 单品 WHEAT DP 生成 front-run/withhold 假设。TOP10 近窗同时存在「不砸肥」与「肥 1800–2900」两盆，说明共享市场仍可能有价值，但当前瓶颈是我方达不到那些产能/现金路径 | E7/E8 粗响应、E2.A、E3、Q55 错误 consumer 实现；用 TOP10 切片「关闭市场线」 | `OPEN / PORTFOLIO_FROZEN` | 教师能在引擎里达到 dump 规模库存或证明该规模无 oracle gap 之前，不新开 MARKET/OPP 卡 |
| 路径与调度 | `ROUTE-01`、`ASSIGN-01`、`SCHED-01` | Hungarian 生产可用；foundation 上 BFS=A* 10,010/10,010 | ROUTE-ZONE-001、mission stick、旧 deadline scheduler；foundation 随机 Manhattan gap 不能评价生产 cost | `OPEN` | 建立含障碍、rank、资源、deadline 的 engine-aligned 小任务图 oracle |
| 搜索与 value | `VALUE-01` | P2K 小 option 曾产生可蒸馏标签；foundation atlas runner 可断点续跑 | P2-P2J 多个饥饿/弱教师；P4 宽目录；P5 当前 terminal evaluator；把线上 1s/6.5GiB 当作教师停止条件 | `OPEN / HIGHEST` | `unbounded-offline` 计划编译器 + 引擎反事实，目标打赢公开高分层的可执行对照；高分层只做 Observe 网格 |
| 蒸馏与 ML | `DISTILL-01`、`OPP-01` | D1 teacher/ranking、observable features、table/CART、projection/fallback 与并行 runner 可复用 | replay 动作模仿、day-only/no-op student、best-plan-prefix 状态支持不足、**把高分层当教师** | `HELD` | 不阻塞 `CARD-INTRADAY-BUY-LAND` |
| 评测外部有效性 | `EVAL-01` | 双座位 cluster、Wilson、CVaR、封印 holdout；`55604954` 全窗口 19W/18L 显示败局主要是对手 SELL/现金更强，我方板面几乎相同 | 8 场 dump 便利样本、只留败局、弱锚点饱和、短期 public score、用 land2 day-6 签名冒充榜首 oracle | `OPEN / CROSS-CUTTING` | 高分层是剪枝/状态网格，不是蒸馏标签；不得用混合场 19/18 当强手层 Wilson |

**2026-09-02 优先级修正（见 §3.6 / §3.7）**：`55931105` 的 34 场公开局显示 win_rate 仅 0.529、CV 34.7%，而我方单局 max 135,177 高于**当时**榜首 114,753、mean 仅差 14.1%。即**产量不是瓶颈，尾部崩溃才是**。§3.7 进一步把机制定位为**外生城镇商店抽取决定的商品日需求 + 生产零响应**，且该条件**可观测、可预测、对手适应度更低**。

> ⚠ 上段中"榜首 114,753 / mean 差 14.1%"取自 `2026-08-13` 快照，**STALE:20d**（见 §1 换血警报）。**不依赖该快照的部分**仍然成立：win_rate 0.529、CV 34.7%、10/34 局收益低于 67,210 刻度、以及 §3.7 的全部机制链条（需求→库存→价格→收入，每步已独立验证）。

**2026-09-03 同窗换血（27 小时）**：`2026-09-02T02:59Z` 的 top-10 到 `2026-09-03T06:24:43Z` **只剩 Crop Dusta 与 3정훈**，其余 8 席换人。08:56Z 的 top-3 replay 对照（Crop Dusta / 3정훈 / RngRng）里，RngRng 已跌出 09-03 top-10。**成因未验证**。same-draw 板面差用 09-02 大样本（n_top=29）做主表、09-03 新鲜 top-3（curiosity / Crop Dusta / Dmitry Larko，n_top=12）做复现。

**`CARD-LAND-FUNDING-WOOL-SELL` train 未过门（2026-09-03）。** 层会改变行为（不再是 8 平），但对 production 克隆 5W/3L、Wilson `[0.306, 0.863]`，`INCONCLUSIVE`。不读 val/holdout，生产层保持 OFF。**败簇不是 even-seed 商店定律**：16/16 局 land2 都是 8→7，早上包是同一组 `SELL 肥 5 + SELL 羊毛 10 + BUY_LAND + 5×HIRE + BUY_ANIMAL SHEEP`。seed 2/4 是座位分裂的小负分；唯一双败是 yarn 世界 seed 6（后期少 1 只羊）。Wilson n=8 要 7/8 才 `ci_low>0.5`。下一张卡仍是日间 `BUY_LAND`（可负担就买，避开雇工包），必须从最新 `origin/main` 新建分支，不能在本分支上改第二个旋钮、不能再调羊毛产品列表。

三条路径的排队判断（余约 27 天）：

| 路径 | 预估周期 | 依赖长 worker | 是否直接命中已定量瓶颈 | 排队建议 |
|---|---|---:|---|---|
| hour-0 用地前卖羊毛 | 短 | 否 | 机制能开火，但 train 5W/3L 未过 Wilson | **已关**；禁止在本卡上加日间买地或再改产品列表 |
| **日间 `BUY_LAND`**（保持 `day≥6` / hour-0 肥料前缀） | 短 | 否 | 引擎允许任意小时买地；hour 0 是我方 10 单雇工包，不是引擎事实。top-tier 的 hour 2/7 是现金出现的时刻 | **下一张**；可负担就买，避开 `HIRE_LAST_HOUR` 包。预测仍是 8→7，且不在 hour 0 抛售羊毛 |
| 当天收剪羊毛并入库（为 day 6 造现金） | 短 | 否 | day 6 峰现金 768，0/34 ≥1000 | 日间买地卡之后 |
| `VALUE-01` / 蒸馏 | **24–48 h** | **是** | 否 | 不阻塞下一张生产卡 |

**`VALUE-01` 的 `HIGHEST` 标注不再自动延续。** 长 worker 不得占用下一张 `PRODUCTION_CANDIDATE` 的门禁与提交槽位。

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

`day6 hands=0` 与 `hire≈277` 是计量缺陷（obs 未必带齐 crew；HIRE 是下单次数），不是「顶尖零雇工」。这三条盆**支持剪枝网格**，**不支持**克隆或过夜旋钮搜。Explain 已冻结：第一块付费地引擎价 1000；生产另要 1000 储备所以当时把 land2 拖到 day 8 归因于 reserve。**2026-09-03 更正**：公开局绑定的是隔夜现金，reserve 整数在实际买地那个早上并不绑，见 §3.9。tetsuya 8 畜+13 作物与砸盘盆 6+19 都超过单象限 25 格（按 2 格/畜）。肥料卖 266 件账本收入约 19551（末件 47），卖 2000 件约 26552（末件 1）。卖窗 day 10 vs 13 仍是 `empirical_hypothesis`。`MARKET-01` 仍冻结优先级。编译器候选 0 永远是 production continuation。

过夜空转的原因是卡片在前提不成立时整卡停止，而不是机器算力不够。教师 v1 已可断点排队（vs-pass seed0 已跑完）；禁止用旋钮笛卡尔积填夜。墙钟按预期约两倍留量，失败后接下一条已预注册作业。`19100–19199` 仍未读。

### 3.6 差距归因：瓶颈是波动性，不是产量（2026-09-02 定量）

数据源 `replay_catalog/submissions/55931105.json`（35 局，1 自对弈，**34 场公开**）；对照 **`replay_catalog/references/top-live-2026-08-13.json`**（`2026-08-13` 快照，当时榜首 カワシギ BT 3244.4，n=11）。这是**胜率/收益证据**，不是动态 publicScore，因此不受 §1 漂移与冻结口径的限制。

> **引用路径已改为冻结副本**：`sync_top_replays.py` 的输出默认写入 `top-live.json`，重采样会**覆盖**它。本节结论依赖 `2026-08-13` 时点的数据，故该文件已另存为 `top-live-2026-08-13.json` 并改为引用它。**重采样后 `top-live.json` 将代表新时点，不得再用于支撑本节的任何数字。**

> **⚠ 对照基准已过期（STALE:20d）**：カワシギ 在 2026-09-02 实测只剩 **1669.2 / rank 1132**，已非榜首、甚至不在 top 1000；旧 top10 **100% 换血**。右列的"カワシギ"应读作"**2026-08-13 时点的榜首水平**"，不是当前榜首。按 §1 与 `AGENTS.md` 的引用纪律，**本节的 3 条结论中，第 1、3 条只依赖我方自身分布（不依赖该快照），仍然成立；第 2 条的"差 14%"依赖该快照，量级待重采样确认**。当前榜首 tetsuya 需重新采样其公开对局后才能替代此对照。

| 指标 | 我方 `55931105` | カワシギ（**2026-08-13 时点** rank1，现 rank 1132） | 差距 |
|---|---:|---:|---|
| **win_rate** | **0.5294**（18W/16L） | — | 五五开 |
| margin mean | **+1,029（+1.3%）** | — | 几乎持平 |
| reward mean | 81,808 | 95,281 | −14.1%（**量级待重采样确认**） |
| reward median | 84,940 | 94,103 | −9.7%（同上） |
| reward **max** | **135,177** | 114,753 | **+17.8%（我方更高）** |
| reward **min** | **18,455** | 67,210 | **−72.5%**（**阈值 67,210 来自过期快照，见下方注**） |
| **CV** | **34.7%** | 16.4% | **2.1 倍** |
| 象限 | 34 场全部 3 象限 | — | 一致 |

> **关于 `CRASH_FLOOR = 67,210`**：该阈值取自カワシギ 的 `reward_min`。快照过期后，它不再代表"当前榜首的下限"，只能作为**一个固定的绝对收益刻度**使用。§3.7 的崩溃分组用它做切分，因此**"10/34 局跌破 67,210"应理解为"10/34 局收益低于 67,210 这个绝对刻度"**，而不是"10/34 局低于当前榜首下限"。§3.7 的机制结论（需求条件化）**只依赖我方自身分布与该阈值的切分，不依赖该阈值的外部含义**。

#### 3.6.1 用 2026-09-02 新鲜 top-tier 重算（替代过期カワシギ对照）

按 §1 与 `AGENTS.md` 的引用纪律，已用新鲜采样替换 `STALE:20d` 对照。
数据源 `replay_catalog/references/top-live-2026-09-02.json`（`captured_at=2026-09-02T08:56:03Z`，
`--top 3 --episodes-per-team 8`）。工具 `tools/compare_top_tier_rewards.py`，
按 `--min-episode-id 104000000` 过滤（`sync_top_replays.py` 是累计采集，
不过滤会把 8 月的旧 episode 混进来，把 §3.8 的对手漂移偷渡进对照）。

| 指标 | **当前 top-tier**（n=44 座位，9 队） | 我方 `55931105`（34 局） | 我方 `55772526`（同期 19 局） |
|---|---:|---:|---:|
| reward mean | **95,583** | 81,808（**−14.4%**） | 74,297（−22.3%） |
| reward median | 97,258 | 84,940 | 85,273 |
| reward min | 47,160 | **18,455** | 17,385 |
| reward **max** | 137,135 | **135,177** | 107,424 |
| **CV** | **23.9%** | **34.7%** | 36.0% |
| win_rate | — | 0.529 | **0.263** |

**三条修正 + 一条强化（这是本节最重要的部分）**：

1. **修正**：CV 差距是 **1.45 倍**（34.7% / 23.9%），不是旧快照算出的 2.1 倍。
   min 差 **61%**，不是 72.5%。**结论方向不变，幅度下修。**
2. **强化**：我方 **max 135,177 ≈ top-tier max 137,135**。「上限不是瓶颈」
   从"我方超过当年榜首"升级为"**我方上限与当前 top-tier 持平**"。
3. **交叉验证**：mean 差 **−14.4%**，与过期快照算出的 −14.1% **几乎一致**。
   新鲜 top-tier mean **95,583** vs 20 天前榜首カワシギ **95,281**——**只差 0.3%**。
4. **由此得到的新判断**：**收益的"天花板水平"在 20 天里是稳定的，变的是谁能达到它。**
   这 refine 了 §3.8——不是"所有人都变强"，而是 **top 水平稳定、中间层在追赶**：
   我们的对手是随机匹配的中层而非 top-tier，中层变强直接压低我们的 win_rate
   （§3.8 中 `55772526` 从 0.600 → 0.333），而 top-tier 的绝对收益基本不动。

**对目标的量化含义**：我们**不需要超越 95k，只需要稳定达到 95k**。
我方 max 已具备（135k ≈ top 137k），缺的是**中位数**（84,940 vs 97,258，−12.7%）
和**下限**（18,455 vs 47,160）。这与 §3.7「消除尾部崩溃」的路径一致，
**但把目标从"抬上限"重新定义为"抬中位数与下限"**。

**三条结论**：

1. **上限不是瓶颈**：我方 max 135,177 **高于**榜首 114,753。
2. **平均产量不是主要瓶颈**：mean 仅差 14.1%。
3. **尾部崩溃才是瓶颈**：min 差 72.5%，CV 是对方 2.1 倍，**29.4%（10/34）的局跌破 67,210**。

**为什么绝对收益只差 14% 而 BT 分差 3.5 倍**：BT 评分累积的是**击败对手的一致性**，不是赚钱多少。胜率从 0.53 走向 0.65+ 对 BT 分的影响是超线性的。

**反事实量化**：把 10 个低于 67,210 的局抬到 67,210 → mean 81,808 → 87,543（+7.0%），**W/L 18/16 → 22/12，win_rate 0.529 → 0.647（+11.8pp）**。**这不需要提高产量上限，只需要消除尾部崩溃。**

**崩溃局画像**（10/34，其中 8 局为败局）：最差三局为 18,455（seat1，seed 2034371507）、23,106（seat1，1718368123）、28,408（seat0，960506491）。

**关键反直觉发现**：**崩溃率 seat0 为 7/19 = 36.8%，高于 seat1 的 3/15 = 20.0%**。这与"生产一直担心 seat-1 `step` 缺失"的假设**相反**——seat-1 修复是必要的安全改动，但**不是当前崩溃的主因**。seed 无聚集模式，崩溃表现为**状态/对手依赖**而非特定随机种子。

**对路线组合的直接含义**：§2 看板与 §3.5 长期把主攻方向放在**产量**（土地日、herd 规模、crop cap、卖窗、肥料 1800–2900 件）。本归因表明**产量不是瓶颈**（我方单局上限已超过榜首）。**下一张 `PRODUCTION_CANDIDATE` 应定位为「尾部崩溃消除」，而不是「产量提升」**；先诊断那 10 个崩溃局的具体机制（资本链断裂 / 扩张过早 / 市场价格冲击 / 雇工-饲料链断裂 / 终局未清算），再设计**条件化保守回退**把收益下限抬起来。目标口径：CV 34.7% → 约 20%，win_rate 0.529 → 0.65。

**边界**：本归因基于 `55931105` 的 34 场公开局与 `2026-08-13` 的 top-tier 快照，两者**不同窗**。カワシギ n=11 是近窗采样，不能当 BT 真值；top-tier 快照已 20 天，需在下一张卡重新采样。机制诊断见 §3.7。

### 3.7 崩溃机制：外生城镇商店抽取 + 生产零响应（2026-09-02 定量）

数据源同上（34 场公开局）。工具：`tools/diagnose_crash_cohort.py`（逐日双边快照）→ `tools/compare_crash_cohorts.py`（组间对比）→ `tools/diagnose_price_paths.py`（价格/在途库存路径）→ `tools/attribute_price_collapse.py`（供给侧归属）→ `tools/attribute_shop_draw.py`（商店抽取假说）→ `tools/attribute_shop_leverage.py`（可利用性）→ `tools/attribute_shop_forecastability.py`（决策时可见性）。

**第一步：崩溃组与健康组的我方行为逐日相同。** 把 10 个崩溃局（reward < 67,210）与最好的 10 局对比：

| 指标 | 崩溃组 | 健康组 | 比率 |
|---|---:|---:|---:|
| 第二块地解锁日 | day 8 | day 8 | 1.00 |
| 第三块地解锁日 | day 12 | day 12 | 1.00 |
| 峰值作物数 | 55.0 | 56.5 | 0.97 |
| 峰值畜群 | 18 | 18 | 1.00 |
| 峰值雇工 | 12 | 12 | 1.00 |
| 最低现金 | 194 | 190 | 1.02 |
| 终局作物残留 | 27.5 | 28.0 | 0.98 |
| 终局 shed 残留 | 0 | 0 | — |
| **终局银行余额** | **55,741** | **116,359** | **0.48** |

**草莓 day10=0 → day12=23 → day14=34（封顶）、奶牛 day10=8 → day14=10 的逐日中位数在两组完全一致。** 排除全部五个候选假设中的四个：**不是资本链断裂**（最低现金、最坏回撤两组相同）、**不是扩张过早**（扩张日逐日相同）、**不是雇工-饲料链断裂**（雇工数逐日相同）、**不是终局未清算**（终局 shed 残留均为 0）。剩下的只有**市场价格实现**。

**第二步：价格路径解释全部差异，且价格完全由城镇库存决定。** 引擎定价模型（`kaggriculture.py` `market_price`）：

```
price(inv) = base ± amp * f(|inv − I0|)，I0 = 10000，amp = target * base / f(T)
```

独立复算与观测中位价**逐点吻合**（MILK 10067.5→18 / 9930→233；STRAWBERRY 10058.5→8 / 9868.5→216；WOOL 10054.5→28 / 10048→66），无隐藏状态。

| 商品 | base | T（市场深度） | 打到地板所需过剩量 | 崩溃/健康终局价 |
|---|---:|---:|---:|---:|
| MILK | 160 | **122** | **68 单位** | 18 / 232 |
| WOOL | 200 | **105** | 51 单位 | 28 / 64 |
| STRAWBERRY | 120 | **100** | 75 单位 | 8 / 216 |
| MELON | 250 | 300 | 264 单位 | 19 / 70 |
| WHEAT | 25 | 400 | 极深 | 50 / 52（无差异） |

**市场深度与两个农场的总产量同量级**：只需 68 单位牛奶过剩就能把价格打到 −89%。崩溃组与健康组的牛奶城镇库存相差仅 137.5 单位（1.01 倍），价格却差 12.9 倍。

**第三步：崩溃不是生产过剩，是城镇需求缺失。** `BUY_PRODUCT` 只允许 WHEAT/FERTILIZER，牛奶羊毛草莓**只能卖不能买**。唯一的库存出口是 `_town_consume`：

* 每 3 天（day 3/6/9/12/15/18/21/24）用环境 RNG 抽 1 个商店，8 选 1 可重复，共 8 个（`MAX_SHOP_INSTANCES`）
* 每个商店每 4 步（6 次/天）消耗其商品清单，单商品商店消耗 2 单位
* 城镇中心每天消耗 1 单位（除 FERTILIZER）

草莓出现在 4/8 商店类型（BRUNCH_SPOT / ICE_CREAM_SHOP / SMOOTHIE_SHOP / FARMERS_MARKET），牛奶 3/8，羊毛仅 1/8（YARN_STORE）。**实现的日需求因此高度依赖种子**：MILK 1–37、STRAWBERRY 1–43、WOOL 1–37 单位/天。

**第四步：需求与收益强相关，且不对称（可利用）。**

| 商品需求 | r(我方收益) | r(对手收益) | r(paired margin) |
|---|---:|---:|---:|
| STRAWBERRY | **0.686** | 0.359 | **0.412** |
| MILK | 0.479 | 0.324 | 0.199 |
| MILK+WOOL+STRW | **0.705** | 0.587 | 0.162 |

**对手也受益但敏感度明显更低（0.359 vs 0.686）**——这个不对称是全部可利用性的来源。按草莓需求分带：

| 草莓日需求 | n | 我方均值 | 对手均值 | margin | 胜率 |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 56,373 | 67,614 | −11,241 | 0.00 |
| 13 | 4 | 41,586 | 58,717 | −17,131 | **0.00** |
| 19 | 8 | 69,701 | 75,557 | −5,856 | 0.38 |
| 25 | 7 | 82,105 | 79,488 | +2,616 | 0.57 |
| 31 | 8 | 98,149 | 91,434 | +6,715 | **0.75** |
| 37 | 4 | 100,308 | 88,947 | +11,360 | **0.75** |
| 43 | 2 | 119,991 | 97,928 | +22,063 | **1.00** |

**第五步：信息在决策时点已可得（这是可操作性的关键，必须验证否则结论作废）。** 用**决策当时可见的**商店名单重算（非终局名单）：

| 观测日 | 已揭晓商店 | r(收益, 草莓需求) | r(收益, M+W+S) |
|---:|---:|---:|---:|
| day 3 | 1 | 0.516 | 0.594 |
| day 6 | 2 | 0.584 | 0.742 |
| **day 9** | **3** | **0.568** | **0.798** |
| day 12 | 4 | 0.621 | 0.765 |
| day 24（终局） | 8 | 0.686 | 0.705 |

**day 9 的预测力（0.798）高于终局（0.705）**——早期抽中的商店作用时间更长。**不需要等终局**。按 day 12 可见的草莓商店数分带：

| day12 草莓商店数 | n | 我方均值 | 对手均值 | margin | W-L | 胜率 | Wilson 95% |
|---:|---:|---:|---:|---:|:---:|---:|---|
| 0 | 3 | 56,588 | 73,354 | −16,766 | 0-3 | 0.00 | [0.00, 0.56] |
| 1 | 6 | 45,261 | 62,635 | −17,374 | 0-6 | 0.00 | [0.00, 0.39] |
| 2 | 14 | 89,677 | 85,922 | +3,755 | 10-4 | 0.71 | [0.45, 0.88] |
| 3 | 8 | 95,269 | 85,407 | +9,862 | 5-3 | 0.62 | [0.31, 0.86] |
| 4 | 3 | 107,502 | 88,144 | +19,357 | 3-0 | 1.00 | [0.44, 1.00] |

**day 12 草莓商店 ≤1 的 9 局：0 胜 9 负，margin ≈ −17,000**（合并 Wilson [0.00, 0.32]）；**≥2 的 25 局：18 胜 7 负，胜率 0.72**（Wilson [0.53, 0.86]）。两区间**不重叠**。

**第六步：为什么生产代码没有响应（代码层根因）。** 模型是**对的**：`src/agent/ledger/absorption.py` 正确实现了日吸收量，`state_parser.py:331` 暴露 `unlocked_shops()`。但两个吸收感知的消费者都被 `cohort_control` 层把守，而该层在生产是 **`false`**（`strategy.json:74`）：

* `market_planner.py:98` 卖节奏——层 OFF 时直接 early-return
* `planner_day.py:1520` `_cohort_commitment_allowed()` 作物承诺刹车——层 OFF 时死代码

畜群规模 `_animal_target(day) = min(13, 5 + day // 2)`（第 415 行）是**纯天数函数，零需求条件化**。离线网格 `param_grid.py:65` 用的是 `_EXPECTED_SHOPS_AT_CAP`（静态期望）而非实现的抽取。**生产路径对已实现的城镇需求响应为零**，与"两组物理轨迹比率 1.00"完全吻合。

**可操作窗口存在**：草莓承诺发生在 day 10→14（0 → 23 → 34 封顶），而 day 9/12 的商店抽取正好在其之前。**决策点与信息点重合。**

**对路线的含义**：§3.6 说"尾部崩溃是瓶颈、需条件化保守回退"。§3.7 把"条件"具体化为**城镇商店抽取决定的商品日需求**，并证明该条件**可观测、可预测、且对手适应度更低**。2026-09-03：针对草莓 cap 的条件化干预已 `REJECT_TRAIN_GATE`；§3.9 把对 top-tier 的 same-draw 缺口改点名为**更早 land2**，但 **reserve-only 已撤回**（预测 no-op），不是再调草莓。

**自批判与边界（必读，不得跳过）**：

1. **这是观察性归因，不是干预实验。** 商店抽取是外生的，机制链条（需求→库存→价格→收入）每一步都已独立验证，但"减产草莓"的**收益上界未知**。
2. **r² = 0.50 是"被该变量线性解释的方差比例"，不是"消除它就能减少 50% 方差"。** 后者需要干预实验。
3. **分带样本量小**：day 12 草莓商店 ≤1 仅 n=9，≥2 为 n=25。虽然 Wilson 区间不重叠，但 n=9 仍是小样本。
4. **在同一批 34 局上既发现又评估，无留出集。** 验证必须是 preregistered 干预实验。
5. **不对称性可能不稳定**：`r(对手) = 0.359` 来自当前对手池快照。赛事后期对手更强，可能本身就更适应抽取，我们的不对称优势可能消失。
6. **替代品可能更差**：低草莓需求局，MELON 需求恒为 1（无商店消耗）、WOOL 需求不稳定。**减配草莓未必改善**——这是最需要实验否证的假设。
7. **种子混淆未完全排除**：商店抽取来自环境 RNG，同一 seed 也决定其他外生事件。定价公式的逐点复算排除了价格侧的隐藏状态，但不能排除其他 seed 相关因素对残差的贡献。
8. **在机制诊断之外未改动任何生产参数。** 本轮新增文件全部位于 `tools/` 与 `replay_catalog/references/`。

#### 3.7.1 按需求分带与新鲜 top-tier 对位（2026-09-02，任务边界的精确锁定）

把 §3.7 的草莓需求分带，与 §3.6.1 新鲜 top-tier mean **95,583** 对位：

| 草莓日需求 | n | 我方 mean | **vs top-tier** | 对手 mean | margin | 胜率 |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 56,373 | **−41.0%** | 67,614 | −11,241 | 0.00 |
| 13 | 4 | 41,586 | **−56.5%** | 58,717 | −17,131 | **0.00** |
| 19 | 8 | 69,701 | −27.1% | 75,557 | −5,856 | 0.38 |
| 25 | 7 | 82,105 | −14.1% | 79,488 | +2,616 | 0.57 |
| 31 | 8 | 98,149 | **+2.7%** | 91,434 | +6,715 | 0.75 |
| 37 | 4 | 100,308 | **+4.9%** | 88,947 | +11,360 | 0.75 |
| 43 | 2 | 119,991 | **+25.5%** | 97,928 | +22,063 | 1.00 |

**汇总**：
- **高需求（≥31，n=14）：我方 mean 101,886 —— 超过 top-tier 6.6%**
- **低需求（≤13，n=5）：我方 mean 44,543 —— 落后 top-tier 53.4%**

**这是本轮任务边界的精确锁定**：**在需求有利的局，我方产出已达到并超过当时 top-tier
水平；我方内部的崩溃带集中在需求不利的局。** 它与 §3.6.1「目标 = 抬中位数与下限，不抬上限」
完全吻合。

> **§3.7.1 的 53.4% 落后不能再当对 top-tier 的主缺口。** 那一行把我方低需求 n=5 的均值去减他们的**无条件** mean。§3.9 按同一商店前缀切开后，差抽取上他们中位仍约 9.2万–9.6万、我方约 6.5万，缺口还在，但口径换成 same-draw。草莓株数在差抽取上双方仍约 32–34，**不要再碰草莓 cap**。

**反事实上界**（把低于阈值的局抬到该阈值；**假设抬升无代价，故为上界**）：

| floor | 抬升局数 | mean | vs top-tier | W-L | win_rate |
|---:|---:|---:|---:|:---:|---:|
| 当前 | — | 81,808 | **−14.4%** | 18-16 | 0.529 |
| 67,210 | 10 | 87,543 | −8.4% | 22-12 | 0.647 |
| 75,000 | 13 | 90,314 | −5.5% | 26-8 | 0.765 |
| 97,258（top 中位数） | 25 | 102,198 | +6.9% | 30-4 | 0.882 |

越高越不现实（floor=97,258 需抬 25 局，等于要求策略整体升级）。
**合理目标区间是 floor 67,210–75,000**（抬 10–13 局）。

**边界**：
- 反事实是**横截面上界**，**不含** §3.8 的对手池持续侵蚀——实际达成会低于表中数值。
- 低需求带 n=5、高需求带 n=14，均为小样本；显著性来自**单调趋势**而非单点。
- **抬升不是免费的**：§6 边界 6（替代品 MELON/WOOL 可能更差）未否证前，
  不能假定抬升可行。这些数字定义的是**机会规模**，不是**承诺**。

### 3.8 第二个机制：静态策略会被对手池持续侵蚀（2026-09-02 定量）

数据源：`replay_catalog/submissions/55772526.json`（我方 `55772526`，122 场公开）与
`55931105.json`（34 场公开）。工具：`tools/compare_same_window_cohorts.py`。

`episode_id` 全局递增，可作时序代理。把 `55772526` 的 122 局按 id 等分为 8 段：

| episode id 段 | n | W-L | win_rate | 我方 mean | margin |
|---|---:|:---:|---:|---:|---:|
| 99318006..99350152 | 15 | 9-6 | **0.600** | 91,819 | **+11,409** |
| 99352430..99516628 | 15 | 8-7 | 0.533 | 94,518 | +5,983 |
| 99532569..100052537 | 15 | 8-7 | 0.533 | 89,477 | −1,100 |
| 100095897..101026464 | 15 | 6-9 | 0.400 | 83,238 | −4,535 |
| 101165556..102165458 | 15 | 7-8 | 0.467 | 85,552 | +734 |
| 102226072..103102815 | 15 | 5-10 | 0.333 | 91,420 | −7,338 |
| 103105106..104147516 | 15 | 7-8 | 0.467 | 83,700 | −3,236 |
| 104236808..104705094 | 15 | 5-10 | **0.333** | 78,510 | **−13,458** |

**同一份代码、同一个 agent，win_rate 从 0.600 单调衰减到 0.333，margin 从
+11,409 衰减到 −13,458。** 我方 mean 同步下降（91,819 → 78,510）。

**这不是评分口径问题，是行为退化**：胜负与绝对收益双双下降，说明**对手的收益在上升**。
它定量证实了贯穿本项目的前提——「历史提交最高分不代表模型最优，提交作品会随着对手
实力增强而比分下降」——而且首次把这句话从**分数**层面落到**胜率/收益**层面。

**三条直接推论（都会改变路线判断，必读）**：

1. **"win_rate 0.529 → 0.65"是移动的靶子。** 即使我们一行代码不改，对手池变强也会
   持续压低胜率。任何绝对胜率目标都必须绑定观测时点，否则会被时间效应吞掉。
2. **§3.6 的"波动性瓶颈"需要加时间维度。** 注意 `55772526` 的 **CV 29.9% 低于**
   `55931105` 的 34.7%，但它的 **win_rate 0.451 反而更低**——因为它的对手更强。
   即：**波动小不等于赢得多；对手水平才是 margin 的主项。** §3.7 的机制（商店需求）
   是**同窗横截面**归因，不受此影响，仍然成立；但"消除尾部就能把胜率抬到 0.65"
   这个**跨时**推断不成立。
3. **同窗对照目前不可得。** `55772526` 落在 `55931105` 的 id 窗口
   （104491953..104565024）内只有 **2 局**，同窗比较 n=2，Wilson [0.09, 0.91]，
   **不可判定**。要真做同窗对照必须再花提交槽位让两者在同一窗口被观测。

**与 §3.7 的关系**：两个机制**独立且叠加**。§3.7 是同窗横截面（同一时点上，因外生
需求不同导致部分局崩溃）；§3.8 是纵向时间趋势（同一策略，因对手变强而整体下滑）。
**§3.7 可以被干预实验改变，§3.8 不能**——后者只能通过"比对手适应得更快"来相对缓解。

**边界**：
- 8 个分带每段仅 n=15，单段置信区间很宽；显著性来自**单调趋势**而非单点比较。
- `episode_id` 是时序代理，不是精确时间戳（catalog 无 `created_at`）。若引擎对局
  有并行分配，代理可能失真——但 122 局的单调趋势很难用分配噪声解释。
- 未验证对手池变强的**成因**（新队伍涌入 / 存量队伍改进 / 匹配机制变化）。

### 3.9 same-draw 板面差：差抽取上稳定出现、且不是草莓株数（2026-09-03）

商店计数是 `constants.SHOPS` 多重集，前缀长度 = `unlocked_instance_count(day)`，**从不用 `set()`**。same-draw = 同一 day-9 草莓店实例数档，不是同一 episode。工具：`tools/same_draw_board_gap.py`。我方：`55931105` 公开非自对弈 34 座位。

两份 top-tier 对照（都必须带采集时间）：

| 对照 | captured_at | 队伍 | n_top | 差抽取 n（草莓店≤1） |
|---|---|---|---:|---:|
| `top-live-2026-09-02.json` | `2026-09-02T08:56:03Z` | Crop Dusta / 3정훈 / RngRng | 29 | 14 / 16 |
| `top-live-2026-09-03.json` | `2026-09-03T06:25:52Z` | curiosity / Crop Dusta / Dmitry Larko | 12 | 14 / 8 |

09-03 是当前 top-3 的 4 局/队重采样（episode_id ≥ 105000000）。09-02 样本更大，含他们的差局；09-03 的 0 店档终于有 n_top=3。完整 replay 同步曾因缓存 11.93 GB > 8 GB 预算被拒，top-3 用 `--force` 写入，未覆盖 09-02 冻结副本。

**差抽取行为表（中位数，top − 我方；主表 09-02，括号内 09-03 复现）**

| 指标 | 我方低档 | top 低档 09-02 | 低档差 | pooled 差 | 09-03 低档差 |
|---|---:|---:|---:|---:|---:|
| reward | 64,807 | 96,075 | +31,268 | +17,238 | +27,007 |
| land2_day | **8** | **6** | **−2** | **−2** | **−2** |
| land2 购地时现金 | 1,832 | 519 | −1,313 | −1,406 | −1,593 |
| wheat_day13 | 7 | 24 | +17 | +17 | +17 |
| melon_day10 | 13 | 0 | −13 | −13 | −13 |
| first_strawberry_sell_day | **22** | **15** | **−7** | **−7** | **−7** |
| buy_fertilizer | 0 | 51 | +51 | +51 | +45 |
| cows_day10 | 8 | 7 | −1 | 0 | −0.5 |
| cows_day6 | 4 | 6 | +2 | +2 | +1 |
| strawberry_day13 | **34** | **32** | −2 | −1 | −2.5 |
| terminal_weeds | 14.5 | 0 | −14.5 | −15 | −13.5 |

**完全分隔（两份对照零重叠）**：我方 34/34 座位 land2 = day 8、首次卖草莓 = day 22、不买商店肥料、day-10 甜瓜=13、day-13 小麦=7。top-tier land2 只有 day 5 或 6；首次卖草莓只有 day 13/15/16。

**09-03 的 0 店档（n=6/3）**：我方中位 55,741 / 草莓 30 / land2 day 8；他们 87,449 / 草莓 32 / land2 day 6。差抽取上他们仍种满草莓。**草莓 cap 关闭。**

**队伍不是一个教师**（09-03 中位）：Crop Dusta land2 day 5、草莓 24、小麦 27.5、卖窗 day 13；curiosity（当时榜首）land2 day 6、草莓 38、小麦 21、卖窗 day 15、购地现金 24；Dmitry Larko land2 day 6、草莓 35。禁止把肥料件数或草莓株数写成克隆教师。

**牛奶/畜群未点名**：day-10 奶牛在差抽取上不稳（09-02 低档 8 vs 7，pooled 8 vs 8）。09-02 的 0 牛奶店档（n=9/10）双方 day-10 奶牛都是 8。他们没有在低牛奶店时少养牛。

**门禁**：非草莓株数的稳定差 ≥1 条 → **通过**。本卡不实现 unique_change。

**观测 ≠ 因果**：更早的地、更多小麦、更早卖窗高度共线。下一张生产卡只许动其中一个。

**现金路径更正（2026-09-03，`55931105` 全部 34 公开座位 EOD；不是 20 局样本）**：`BUY_LAND` 只在 `hour == 0` 发出（`market_planner.setup_land_hire`）。planner 门槛是 `day≥6` 且 `herd≥5` 且 `money ≥ 1000 + LAND_CASH_RESERVE + WORKING_CAPITAL`（各 500，合计还要再留 1000）。Herd 不是瓶颈：day 6 畜群中位已是 8。绑定的是**隔夜现金**。

| day | 我方中位 | ≥2000 | ≥1000 | top 09-02 中位 |
|---|---:|---:|---:|---:|
| 5 | 320 | 0/34 | 0/34 | 47（许多人已经买过地） |
| 6 | 364 | 0/34 | 0/34 | 465（仅 4/29 ≥1000） |
| 7 | 2219 | 34/34 | 34/34 | 361 |
| 8 | 1230 | 2/34 | 32/34 | 858 |

降 reserve 到 0，day 7 早上仍只有 364，**连地价 1000 都不够**。day 7 晚上已经 2219，现行 2000 门槛在实际买地的那个早上并不绑。因此 reserve-only 对 `land2_day` 的预测是 **no-op（仍是 day 8）**。`first_land_day=6` 冻结则不能复制 Crop Dusta 的 day 5；他们能在 day 5 hour 2 买地，是因为**当天中途有现金尖峰就买**，EOD 只剩个位数。

**day 6（绑定日）作物**：我方甜瓜 8 / 小麦 5；top-tier 甜瓜 12 / 小麦 7——他们早期甜瓜**更多**不是更少。13×80=1040 是 **day-10** 甜瓜（我们 day 8 买地后再加种）。`melon_early_cap=15` 在 day 6 **未绑定**（只种了 8）。`wheat_full_cap=50` 也未绑：一地时 `seed_priority = [MELON, STRAWBERRY, CARROT, TOMATO, WHEAT]`（小麦最后）；第二块地之后才变成草莓/小麦优先。`opening_sell_slots=1`。day-13 小麦 24 vs 7 主要是扩地后的共线项，不是独立的早期杠杆。

**因此撤回** `CARD-EARLIER-LAND2-VIA-CASH-RESERVE`，也**不**开 `reserve × melon_early_cap` 2×2。

**羊毛才是 day 7 现金（2026-09-03，同一 34 座位逐小时扫描）**：`market_planner` 在 `hour == 0` 把 `sale_items` 收成只卖 `FERTILIZER`，注释写「其余销售留给当天另外 23 个小时」。结果是：

| | 我方 34 座位 | top 09-02 34 座位 |
|---|---|---|
| land2 时刻 | **34/34 都是 day 8 hour 1** | day 6 hour 7（20）、day 5 hour 2（12）、day 6 hour 11（2）；**从无 hour 0** |
| day 6 hour 0 棚 | 小麦 5.9 + 肥 5，**无羊毛**；峰现金 768；0/34 ≥1000 | 小麦 15.8 + 肥 2.1；当天卖羊毛 11.3 / $2273；13/34 峰≥2000 |
| day 7 hour 0 棚 | 现金 364 + 棚值 **3626**（小麦 26、**羊毛 9.1**、肥 5.1） | 已买过地，棚值 ~1189 |
| day 7 售出 | 羊毛 9.1 / $1800、肥 $462、小麦 $160 | 肥/小麦为主 |

所以：日间 `BUY_LAND` 在 day 6 **点不着**（峰 768），只能在 day 7 把已经卖掉的羊毛现金提前花掉。wheat 种子序也不是绑定杠杆。**绑定的是 hour 0 不准卖羊毛**：day 7 早上棚里已经够付地价+储备，却要等到 day 8。下一 unique_change 只许在用地 hour 把 WOOL 加入 `sale_items`（仅当 `buy_land_target` 被现金挡住），让已有的 `projected_sale_cash` 把门打开。

## 4. 当前研究卡片

卡片状态遵循 `PROBLEM_MAP.md`：`DRAFT -> PLAN_READY -> RUNNING -> DECIDED -> ARCHIVED`，也可为 `BLOCKED`。任何目标模式结束后必须重新比较路线瓶颈，只留下一个最高优先级 `PLAN_READY` 卡片；不得因上一轮做过某路线便自动延续。

每张卡片必须包含以下组合治理字段：

- **class**：`FOUNDATION` 只建立可复用机制/工具；`DIAGNOSTIC` 只判别假设、数据或评测；`PRODUCTION_CANDIDATE` 必须包含从实现、闭环消融到 release gate 的明确路径。
- **submission_capable**：只有 `PRODUCTION_CANDIDATE` 可为 `yes`；`yes` 仍不替代严格配对、安全、性能、打包和 latest-two 门禁。
- **distance_to_upload**：列出上传前仍需完成的具名阶段数量和名称；若依赖尚未成立，写 `BLOCKED: <dependency>`，不得用主观百分比。

一条 `exp/<os>/<topic>` 分支只能执行一张卡片。卡片内部可以有预注册的分阶段停止门，但卡片一旦 `DECIDED`，当前分支和目标执行必须停止；下一张卡只能经重新比较组合后在新分支启动。连续两张已决卡若均为 `FOUNDATION`/`DIAGNOSTIC`，不得自动把第三张非生产卡设为 `PLAN_READY`；下一步只能是 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT`，或明确请求组合/合成审批。非生产卡不得因某项离线门通过而自动接生产、进入 release gate 或上传。

**`CARD-YARN-HERD14` 公开窗已审：886.2，19W/16L，未过 melon12/dump，不轮换。`CARD-TOP-TIER-TEACHER` 为 `DECIDED_REJECT`。`CARD-ORACLE-ABOVE-FRONTIER` 为 `BLOCKED_EVALUATOR_REPAIR`。**

**蒸馏仍未授权**：`CARD-ON-POLICY-RESIDUAL-DISTILL` 未过 state-support gate，任何教师标签不得进 production。

**`CARD-SHIP-MAIN-PRODUCTION` 为 `DECIDED_ACCEPT`，已于 2026-09-01 上传 `55931105`，占住 latest-2 候选槽（详见下方卡片）。** 该卡的性质是「把 main production 树本身送上线并验证可恢复」，**不是**新策略增量、**不是**蒸馏产物、**不是**对 incumbent 的线上超越证明。

Replay 存取：submission catalog / raw 必须保留 API 窗口内全部公开局（含胜局与自对弈标记）。禁止只存败局。解剖可以先看败局和高分层，但必须用胜局当对照。开环 replay 不是反事实价值。高分层统计只允许进入搜索剪枝/网格，不允许当作教师或 student 标签。

### CARD-SHIP-MAIN-PRODUCTION Ship main production tree as recoverable challenger

- **状态**：`DECIDED_ACCEPT`（2026-09-01）。分支 `exp/win/ship-main-production`，base `origin/main@dfc2aa1`；prereg `29c12c2`、experiment `4010e04`、record `e5f041d`；tag `sub/2026-09-01-ship-main-55931105`。结构化决定见该分支的 `src/agent/experiments/results/ship_main_production/decision.json`。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：已完成（0）。
- **动机**：`55772526` 是 artifact 不可恢复的 repaired-yarn14，`55611330` 已被挤出 latest-2。latest-2 需要一个**从 main 可重建、座位正确、通过完整 release 门禁**的槽位，避免终评时 latest-2 里只有不可恢复或已冻结的包。
- **唯一行为变化**：提交当时 `origin/main` 的 production 树本身（1.32.7 + seat-1 `step` 修复 + `staged_cap2` + `terminal_sweep` + Hungarian + `opening_book=false`）。**无** overlay / melon12 / yarn14。**不是** `6ad08fe` restore。
- **本地证据**：`SHIP-MAIN-PRODUCTION-001`，seeds `20000–20035` vs 冻结 incumbent `6ad08fe`。smoke 4/4（Wilson [0.510, 1.000]，mean +4767）；validation 16/16（Wilson [0.806, 1.000]，mean +7195）；holdout 14/16（败 cluster `20025`/`20033`）Wilson [0.640, 0.965]，mean +4993，CVaR10 cand 56356.75 ≥ opp 54291.75；0 crash。release：default 543 / release 64 / boundary OK / smoke720 `[151593, 3000]`。`submission_guard` `allowed: true new challenger`。
- **字节等价（2026-09-01 复验，重要）**：对 main `dfc2aa1` 重跑 `tools/package.py` 得 canonical `5199b0cdb081dc45cffb4c7f82cc5d0ff05691fbedc3d9c85f78eca36f984c60`，与上传记录逐字节相同。→ **main 工作树与线上 `55931105` 是同一个 agent，本地门禁证据对该包直接适用。**
- **线上证据**：上传 `2026-09-01 03:46:14Z`；CLI `2026-09-01T15:24:59Z` publicScore **822.3**（活跃，8h 内 +8.8）；37 局。公开窗已过。
- **`forbidden_claims`（禁止写成别的结论）**：① 没打赢 yarn14 `55611330`；② 没打赢 tetsuya 或任何 leaderboard leader；③ **没**在本 file-agent harness 里证明 seat-1 塌到约 3000 的崩溃。
- **结论与边界**：目标是**可恢复性 + 门禁合规**，不是线上分数超越。公开分因活跃漂移与冻结口径**无法与任何历史包排序**；同刻唯一可比 `55772526` 差 8.2 分 < 自身 8h 漂移 8.8 → 不可判定。要真比须再花槽位让两者同窗观测。

### CARD-DEMAND-CONDITIONED-STRAWBERRY Condition the strawberry target on the day 9 town draw

- **状态**：`DECIDED_REJECT_TRAIN_GATE`。实现树由 annotated tag `archive/win/demand-conditioned-strawberry`（`de7756d`，parent `origin/exp/win/demand-conditioned-strawberry` `5b69a2e`）固定；本地 stash 仍保留至确认后可丢。实现**不在**本诊断分支上。本树不改 `strategy.json`。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`no`；**distance_to_upload**：关闭。
- **结果（对 production 克隆，seeds 0–7 双座位）**：arm A cap 17 与 arm B cap 8 均为 0W/3D/5L；1 店档全败，2–3 店档与对照打平；砍得越多输得越多。留空的替代收益是 0。
- **同日 §3.9**：差抽取上 top-tier 仍种约 32–34 株草莓。**禁止再调草莓 cap，禁止把失败改口成种小麦。**

### CARD-SAME-DRAW-BOARD-GAP Same-draw shop-prefix board gap vs top-tier

- **状态**：`DECIDED_PASS`（诊断门通过，2026-09-03）。分支 `exp/win/same-draw-board-gap`。prereg `src/agent/experiments/prereg/same_draw_board_gap.json`。证据：`src/agent/experiments/results/same_draw_board_gap.json`（09-02 对照）与 `same_draw_board_gap_2026-09-03.json`（当前 top-3 复现）。
- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`not applicable`。
- **假设**：按 day-9/12 商店实例前缀切开后，差抽取上至少有一条**不是草莓株数**的稳定板面差。
- **门禁**：通过。稳定差包括 land2 日/购地现金、小麦/甜瓜株数、首次卖草莓日、买肥、终局杂草。草莓株数仍约满。
- **禁止**：本卡不实现、不晋级 unique_change；不读草莓卡 val/holdout；不把肥料件数当教师；不用我方倒霉均值减他们无条件均值。
- **下一问**：`CARD-LAND-FUNDING-WOOL-SELL`（hour 0 用地前卖羊毛）。本分支停止。

### CARD-EARLIER-LAND2-VIA-CASH-RESERVE Buy the second land earlier by lowering the cash reserve

- **状态**：`WITHDRAWN`（2026-09-03 现金路径更正）。**不是** `PLAN_READY`，也不是当前唯一下一卡。不得新建该分支、不得在诊断分支上改 planner。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`no`；**distance_to_upload**：关闭。
- **撤回原因**：公开局 EOD 在 day 6 中位 364（0/34 ≥1000），day 7 早上仍不够地价；day 8 早上已有 2219，现行 reserve 在实际买地那个早上不绑定。预测 land2 **仍为 day 8**。`melon_early_cap` 在 day 6 未绑定，2×2 测不到杠杆。
- **禁止**：不把撤回改口成「已证明更早土地无用」；缺口仍在（land2 day 8 vs 5–6）。下一张生产卡是 `CARD-LAND-FUNDING-WOOL-SELL`，不是再降 reserve。
- **`forbidden_claims`**：① 不得把 land2 日相同的内部崩盘组说成已解释（§3.7 崩溃组与健康组 land2 都是 day 8）；② 不得把小麦/卖窗的伴随变化写成第二个变量已经过门；③ 不得克隆 top-tier 肥料件数；④ 不得用 `first_land_day` 冒充早扩。

### CARD-LAND-FUNDING-WOOL-SELL Sell wool at hour 0 when cash is blocking the first paid land

- **状态**：`DECIDED_REJECT_TRAIN_GATE`（2026-09-03）。分支 `exp/win/land-funding-wool-sell`，base `origin/main@5b69a2e`。prereg `src/agent/experiments/prereg/land_funding_wool_sell.json`。证据 `src/agent/experiments/results/land_funding_wool_sell.json`。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`no`；**distance_to_upload**：关闭。
- **实现**：默认 OFF 层 `land_funding_sell`。hour 0 在 `land_desired_target`（日/畜群，未按现金钳）大于已有付费地且隔夜现金不够时卖 WOOL，再用 `projected_sale_cash` 买地。作物 cap 仍读现金钳过的 `buy_land_target`。`strategy.json` 保持 `false`。
- **接线空转**：第一版按 `buy_land_target` 开门，该值已被现金钳成 0，train 8/8 簇平（双方字节对称）。不算假设证伪。
- **正式 train**（seeds 0–7 双座位 vs production）：5W/3L，Wilson `[0.306, 0.863]`，mean 91,355，min 36,407，0 crash，`INCONCLUSIVE`。败簇 seed 2/4/6。不读 validation/holdout。
- **败局复核（2026-09-03，对已决 train 的机制扫描，不是第二张卡）**：16/16 局候选 land2 均为 day 7（对照 day 8），所以不是 MECHANISM_MISS。n=8 的 Wilson 晋级线是 7/8（6/8 的 ci_low 仍约 0.41）。seed 0 偶数且赢，seed 5 奇数且有一局败，even-seed 不是商店定律。真实耦合是：把 `BUY_LAND` 和 10 单位羊毛塞进 hour-0 的 10 单雇工/买羊包，day 9 现金更薄，yarn 世界（seed 2/6 有 `YARN_STORE`）少羊，高草莓世界（seed 4/5）少牛和小麦。禁止按 2/4/6 再调产品列表。
- **禁止**：不在本卡上加日间 `BUY_LAND`、不改产品列表、不降 reserve、不改 `first_land_day`。不得把 5/8 说成可晋级。

### CARD-INTRADAY-BUY-LAND Buy the first paid land on any hour once day and cash allow

- **状态**：`PLAN_READY`，且是**唯一下一卡**（2026-09-03，羊毛卡 train 未过门）。必须**新建** `exp/win/intraday-buy-land` 分支，base 为最新 fetched `origin/main`。不得在 `exp/win/land-funding-wool-sell` 上改第二个旋钮；不要合入未晋级的羊毛层。本羊毛分支在本 `record` 之后停止。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：prereg → implement + OFF no-op → train vs production clone → validation → sealed holdout → EVAL-01 / release set / package / `submission_guard`。
- **Problem**：`ECON-01`（何时把现金变成付费象限）、`EVAL-01`（闭环配对门）。
- **假设**：生产把 `BUY_LAND` 锁在 `hour == 0`，而 hour 0 的 10 单被雇工/买羊占用。公开 `55931105` 路径上羊毛在 day 7 的 hour 1+ 滴卖，EOD 现金 2219（34/34 ≥2000），足够过现有 `buy_land_target` 现金钳（地价 1000 + `LAND_CASH_RESERVE` + `WORKING_CAPITAL`）。把买地改成「日历与现金钳已允许，且不在雇工包里」后，land2 中位 8→7，且不把 10 单位羊毛塞进早上包。这不能复制 top-tier day 5–6（day 6 峰 768）。
- **唯一行为变化**：默认 OFF 层 `intraday_buy_land`。当层 ON、`day` 与畜群已让现金钳过的 `buy_land_target` 大于已有付费地、且 `state.money() + projected_sale_cash` 够地价+市场储备时，允许在 **`hour > HIRE_LAST_HOUR`（当前 5）** 发出至多一笔 `BUY_LAND`。仍走现有 SELL→BUY 前缀和 10 单上限。不改 `first_land_day`、planner 现金钳、reserve、作物 cap、畜群、hour-0 `sale_items`、`land_funding_sell`。禁止用 `land_desired_target` 绕过现金钳（那是羊毛卡的第二效应）。禁止把 hour 写成 7。
- **代码范围**：`src/agent/strategy.py` + `strategy.json`（默认 `false`）；`src/agent/market_planner.py`（hour-0 买地循环保持；层 ON 时在雇工包之后复用同一负担循环）；`src/agent/planner_day.py` 只透传开关，不改 cap。`tools/boundary_scan.py` / `docs/BLUEPRINT.md` 层表同步。测试 `tests/t3_consumption/test_intraday_buy_land.py`。prereg `src/agent/experiments/prereg/intraday_buy_land.json`；spec `src/agent/experiments/specs/intraday_buy_land.json`；结果 `src/agent/experiments/results/intraday_buy_land.json`。
- **对照 / 数据**：生产控制 = 当时 `origin/main` 树（`staged_cap2` + `terminal_sweep`，本层 false）。候选只经 `temporary_overrides` 打开本层。train `[0..7]`、validation `[8..15]`、holdout `[16..23]`，双座位 cluster。holdout 封印至 validation 通过。按 day-9 草莓店实例分层报告；另报 yarn 世界（`YARN_STORE` 在 day-9 前缀）因为羊毛卡败在少羊。
- **指标**：主指标 EVAL-01 双座位 cluster Wilson；机制指标 land2_day 中位、首次 `BUY_LAND` 的 hour（须 `> HIRE_LAST_HOUR`）、hour-0 是否出现 `SELL WOOL`（须否）。次指标 mean/min reward、crash=0。
- **门禁**：train `STRICTLY_BETTER` 当且仅当 Wilson 95% 下界 `> 0.5`、候选 mean 与 min 不低于配对对照、0 crash。n=8 实际要 7/8。validation / holdout 各读一次、同一严门。OFF 路径必须与生产字节级 no-op（8/8 簇平或订单指纹对称）。
- **预算**：无在线搜索；每回合常数级。本地 train 16 局官方 env，约 2 分钟。
- **停止**：train 非 `STRICTLY_BETTER` 则关卡，不改 hour 阈值、不打开羊毛层、不降 reserve、不改 `first_land_day`。land2 中位仍为 8 则 `MECHANISM_MISS` 并关闭。不得把 5/8 说成可晋级。
- **预测**：land2 8→7，买地 hour 落在 6–23。不能声称 day 5/6。
- **`forbidden_claims`**：① 不得把羊毛层一并打开；② 不得声称打到了 top-tier 的 day 5/6；③ 不得把 `first_land_day` 改成 5；④ 不得把 hour=7 写成常数。
- **实施顺序（映射到验收，尚未开工）**：
  1. `git fetch origin` 后从最新 `origin/main` 建 `exp/win/intraday-buy-land`。可选择性移植本文件与 `EXPERIMENT_HISTORY.md` 的已决羊毛/same-draw 段，**禁止** merge 羊毛分支、禁止带上 `land_funding_sell` 实现。
  2. `prereg(...)`：落地 prereg/spec JSON，卡片 `RUNNING`。
  3. `experiment(...)`：层 + market_planner + OFF/ON 单测 + 边界扫描所列层表。先证明 OFF no-op，再 `tools/strategy_override_gate.py --spec ... --seeds 0,1,2,3,4,5,6,7`。
  4. `record(...)`：写入结果、Wilson、land2_day/hour 分层、是否读 val/holdout、生产层保持 false。分支停止。

### CARD-ENGINE-1.32.7-MILESTONE Repository engine authority migration

- **状态**：`DECIDED_ACCEPT_FOUNDATION`。分支 `exp/win/engine-1.32.7-milestone`，base `origin/main@88f6c84`。prereg `86b3855`，implementation `d604e93`；结构化决定见 `src/agent/experiments/results/engine_1_32_7_milestone/decision.json`。这是引擎升级 FOUNDATION，不是策略实验。
- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`not applicable`。
- **Problem**：`MECH-01`、`ECON-01`、`VALUE-01`、`DISTILL-01`。协议见 `src/agent/experiments/prereg/engine_1_32_7_milestone.json`。
- **假设**：将价格真源、差分测试、解析经济模型、环境 bootstrap 和证据版本边界统一绑定到线上已观察并审计的 1.32.7，可消除跨版本假绿，同时保留 1.32.6 作为历史复现环境。
- **影响边界**：源码逐字节差分只发现 CARROT/TOMATO/EGG 稀缺侧新增 hinge 及 `_shape(..., T)` 接线；其余引擎行为和所有过剩销售侧曲线不变。动态价格/采购/teacher utility 需重算；base-price 筛选锚点和未变机制不整体推倒。
- **交付与通过线**：engine contract、1.32.7 price oracle、官方差分/版本 hash/hinge anchors、`.venv` 当前默认与历史环境约定、文档重算边界、完整 release set；全部通过后才允许快进 `origin/main` 并创建 `baseline/kaggriculture-1.32.7`。
- **验收**：focused `76 passed`；默认 `562 passed`；release `39 passed`；boundary、smoke720、seed 26000 双座位、package 全绿。degrade 改为同候选 normal-vs-bypass 差分，production reward fingerprint 独立为 release-only canary。
- **禁止**：本卡不改 production strategy flags，不授权 student/teacher 晋级，不读取 holdout，不上传 Kaggle，不删除历史证据。

### CARD-HIGH-CAPACITY-STATE-DISTILL-V2 Best-plan-prefix student feasibility

- **状态**：`ARCHIVED / DECIDED_REJECT_DEVELOPMENT_FEASIBILITY`。证据由 `archive/win/high-capacity-state-distill-v2` 固定；正式 teacher、train、validation、holdout、EVAL-01、package、upload 均未运行/读取。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`no`；**distance_to_upload**：`BLOCKED: tested implementation rejected`。
- **结论**：1.32.6 partial rows 上 table 近记忆但闭环 fallback 约 0.992、action-change 约 0.00035；CART 在 1.32.7 development seeds 对 production mean margin `-24205.875`，四个 cluster 全负。根因是 teacher-best trajectory 与 production/student-reachable state distribution 不匹配。确定不运行同 pipeline 的约 30 小时 teacher；不拒绝蒸馏、tree/table 或可复用工具。

### CARD-ON-POLICY-RESIDUAL-DISTILL Production-supported residual student

- **状态**：`HELD`（**不是唯一下一卡**。草莓条件化卡已 `DECIDED_REJECT_TRAIN_GATE`；羊毛用地卡已 `DECIDED_REJECT_TRAIN_GATE`；下一生产卡是 `CARD-INTRADAY-BUY-LAND`）。按 `AGENTS.md` 第 119 行，下一张卡必须解决**当前**瓶颈且不得因连续性继承上一条 lane；本卡（teacher 蒸馏提策略质量）不直接命中。恢复本卡需重新走组合评审。若日后重启，仍必须从最新 fetched `origin/main` 新建分支，不能续做已决 CARD-002。
- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：development state-support gate -> teacher/train -> validation -> sealed holdout -> EVAL-01 -> release/package/guard。
- **唯一设计变化**：label state generator 从 teacher-best-only 改为 production roll-in + bounded on-policy/intervention mixture；feature、official-engine utility/rank/regret、projection/fallback、checkpoint v2 与 runner 冻结复用。
- **解锁条件**：1.32.7 main milestone 已完成。先用未封存 development seeds 证明 state-support overlap、非 no-op action-change、fallback 和正向闭环信号，才允许请求长 teacher 的 workers。
- **⚠ 2026-09-02 状态复核（三处冲突，起长 worker 前必读）**：
  1. **"唯一下一卡"的标注已过期。** 该标注产生于 §3.6/§3.7 之前。按 `AGENTS.md` 第 119 行「下一张卡必须解决**当前**瓶颈，不得因连续性继承上一条 lane」，而 §3.6/§3.7 已把当前瓶颈定量为**外生城镇商店需求 + 生产零响应**——本卡（teacher 蒸馏提策略质量）**不直接命中**该瓶颈。**须在下次组合评审重新裁定，不得自动继承 `PLAN_READY`。**
  2. **解锁条件本身尚未满足。** 卡片明文要求"**先**用未封存 development seeds 证明 state-support overlap / 非 no-op action-change / fallback / 正向闭环信号，**才**允许请求长 teacher 的 workers"。该 development-seed 可行性门禁**尚未执行**。未通过就起 24–48 h 长 worker 属违反本卡 prereg。
  3. **成本与收益不匹配已确认部分。** 24–48 h 长 worker 在 28 天预算中占 2–7%，绝对成本可接受；但 §3.6 已证明**产量不是瓶颈**（我方单局 max 超过当时榜首），而 teacher 蒸馏优化的主要是产量/策略上限。
- **建议顺序**：① 先跑本卡自己的 development-seed 可行性门禁；② 当前生产卡是 `CARD-INTRADAY-BUY-LAND`；③ 再裁定是否为蒸馏投长 worker。**长 worker 不得占用门禁与提交槽位。**

### CARD-ORACLE-ABOVE-FRONTIER Unbounded-offline teacher vs public frontier

- **状态**：`BLOCKED_EVALUATOR_REPAIR`。旧 frontier/top-live Falsify 电池使用了错误 replay row 与非确定 seed fallback，统一标为 `INVALID_REPLAY`，不得授权晋级；详见 `src/agent/experiments/results/stage2_replay_invalidation.json`。原电池 8 个 raw episode 当前不在本地，禁止用当前 top-live 池替代原 prereg，因此重跑在恢复原始审计数据前阻塞。Explain 与 vs-pass 过程记录保留；19100 未读。禁止蒸馏/打包。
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
