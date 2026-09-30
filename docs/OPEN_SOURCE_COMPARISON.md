# 开源方案与本地实现比较

## 双路线 intake

每次开源入库都必须同时形成两个相互关联、结论独立的产物：

- `direct_candidate`：完整开源包的恢复、去重、可运行性、统一考官筛选和发布状态；
- `module_harvest`：从该包提取的机制模块、父包血缘、状态/动作接口、触发条件、
  fallback、组合冲突和最小迁移测试。

前者回答“现在直接提交谁”，后者回答“哪些机制值得移植和组合”。完整包
`WORSE`、`CRASH` 或 `DUPLICATE_PAYLOAD` 不会自动抹掉方法洞见；静态方法洞见
也不能替代整包闭环或上传门禁。模块组合必须经过单模块迁移、组合消融和未见
考官检查，不能把多个整包直接拼接当成组合证据。

本文记录公开实现的结构级审计和本地代码卫生边界。公开分数只作为带时间的外部观察，不作为机制证明或生产授权。

> **Owner**：开源证据维护者。本文维护来源比较、方法证据边界和历史审计导航；当前候选、优先级、线上槽位与缺口由 [RESEARCH.md](RESEARCH.md) 唯一维护。新来源/版本进入时更新结构化账本；只有新增稳定区别或更正误判才扩充正文。完成实验进入 [开源路线历史](EXPERIMENT_HISTORY.md#route-oss)，不在本文再追加第二套实验流水账。终评后冻结。

## 阅读导航与证据层级

| 要回答的问题 | 入口 |
|---|---|
| 来源、代码 DAG、动作载荷与行为家族 | 下方留存规则；`oss-mechanism-inventory.json`、`oss-families.json` 和各次 capture 清单 |
| 学习/RL 方法究竟被证明到哪一步 | 下方方法证据表；[MODELING.md](MODELING.md) |
| 旧公开实现的结构差异 | [历史源码审计](#historical-source-audits)，按捕获日期与 owner/slug 检索 |
| 当前强包、考官与后续研究卡 | [RESEARCH.md](RESEARCH.md)、[STRATEGY.md](STRATEGY.md)；不得直接沿用历史候选顺序 |
| 已做对打与研究决定 | [EXPERIMENT_HISTORY.md](EXPERIMENT_HISTORY.md#route-oss)，由对应结果 JSON 核验 |

| 证据 | 可以证明 | 不能单独证明 |
|---|---|---|
| 标题、讨论或作者自述 RL/BC/PPO | 存在一种方法主张 | 实际训练流程、训练收益、榜单上该方法的占比 |
| 提交代码含权重、forward、mask、树或路由表 | 固定部署表示和可见动作逻辑 | 权重/磁带由何种算法生成、隐藏训练数据与对手池 |
| 可核验训练源码、配置、数据和产物 | 可重建的训练机制和产物关系 | 泛化收益或相对当前在槽包的胜率 |
| 独立闭环与消融 | 冻结实现、样本与对手上的包级/干预效果 | 所有 TOP 选手的方法或整个算法家族上限 |

已有资料足以将策略学习列为正式研究路线，尚不足以统计断言“TOP 选手大多使用 RL”。
未公开生成流程的磁带记为 `GENERATION_METHOD_UNKNOWN`；不能由运行时无 RL 关键词推断训练时未用 RL。
BC/PPO 烧录网络、GBDT/route selector、条件磁带与局部规划应分别记录部署形态和训练来源，不能互相替代。

### 可迁移方法与反例

本轮来源固定在 [OSS 证据](../replay_catalog/references/insight-oss-2026-09-21.json)
（捕获 2026-09-21 01:41–02:00 UTC）和[论坛证据](../replay_catalog/references/insight-forum-2026-09-21.json)
（捕获 2026-09-21 01:41–01:45 UTC）。当前优先级只查 `RESEARCH.md`；以下比较接口，不声称收益。

| 来源 | 静态实现 / 直接自述 | 可迁移点与不能照搬之处 |
|---|---|---|
| Nathan Jacob Pipe16 | 临时小麦从种植、浇水、收割到恢复牧场；只卖实际入库量 | 完整有限生产链比孤立动作旋钮更有意义；规模有限，线上 assertions 需处理 |
| EcoBot v7 数据集 | 原子任务束、取货/回仓完整路径成本、跨工人仓库预占和用工覆盖搜索 | 可参考任务接口；队列未逐步确认成功，贪心覆盖随工人数单调也未获证明 |
| `rafifariqrabbani/kaggriculture-greedy-optimizer-staged-frozen-rl` | 真实 REINFORCE/PPO 训练代码，持续日级经济选择及阶段冻结 | 可研究信用时域；其净资产判胜、仅对前阶段训练和非本仓精确引擎 pin 均不能照搬 |
| 论坛 741743 / Snorlax | 本人明确 BC warm-up、Macro level、PPO 和分阶段奖励 | 方法自述已补实；宏动作、频率、执行器、代码与独立强度仍缺，不证明 TOP 多数用 RL |
| 论坛 742246 / xaxipiruli | 高 BC/DAgger 拟合仍破坏动物任务链；全局 flag 误伤训练对手 | 提醒任务完成与独立对手验收；无复现资产，不能据此否定整个 DAgger/PPO |

去重：本次 Pipe16 与 `tetsutani/demand-preserving-turn-sale-timing`、Metav4 v13 与
`anhadmahajan06/kaggriculture-autonomous-ai-farming-agent` 分别具有相同解码主源码哈希；标题不形成独立方法证据。
V53 新捕获与本地冻结源码相同，已包含 V219/V233、CARROT2、PREDICT；这些不是待补的新能力。
共享 `_R108_DATA` 只证明该载荷组件关系，不证明完整策略行为等价。每个 source 的 ID、未知 version 与哈希见清单。

### 社区情报归纳（小红书 / 论坛，持续维护）

本节是**社区情报的归纳归属**：按来源、主张、可迁移点、反例整理，供后续立项参考。
原始主张快照仍留在其时点文件（如
[community-intel-2026-09-15](../replay_catalog/references/community-intel-2026-09-15.json)），
但**新增情报不追加到那些时点文件**，一律写到本节。全部条目均为
`UNVERIFIED_COMMUNITY_CLAIM`：可用于生成假设，不得当作事实引用、不得据此授权上传或晋级。

| 来源 | 主张（原文要点） | 可迁移点 | 不能照搬 / 反例 |
|---|---|---|---|
| 小红书 `zzxhee`（农场主，2026-09-15） | 录像要看，但主要看自己的；训练是分阶段 RL 迭代 | 自己的败局切片可能比模仿 top 回放更有用；训练目标应分阶段而非端到端 | 无实现、无分数，只是方向主张 |
| 小红书 `keeplooking`（2026-09-15） | 终局磁带没那么重要；常见做法是开环加分支，或开环加 RL；并自述到达目标名次后用弱包替换强包来隐藏 | 公开 meta 可能是"开环底盘 + 轻量状态分支" ⇒ 价值应在状态函数覆盖与分支选择，不在动作序列拼接 | 自述的"隐藏提交"意味着**公开分与公开包可能不对应**，不能用榜分反推包强度 |
| 小红书 `QQ Farming / 自己找差距`（2026-09-15） | 奖励稀疏、端到端 RL 弱；有人建议 ML 只用于特殊节点；另有人描述规则驱动动态执行器并提示超时风险 | ML/RL 更适合窄决策点 + 稠密反事实标签，而非 720 步全动作空间 | 动态执行器必须测 p95/p99，否则线上超时 |
| **小红书「吃白饭的大肥鱼」队长 `gengsr` / 队员 `deepios`（2026-09-23）** | 引入 `deepios` 后实力大增；其提交压缩包名为 `dsm-d10-rust-all.tar.gz`，分数 **3010** | 命名拆三段推测：`dsm`＝DSM 队伍（可能对其做了 BC，或针对 DSM 的定向应对）；`d10`＝第十天（某个 day-10 机制或检查点）；`rust-all` 含义未知 | **仅凭文件名推断**，未见包内容、未做回放比对。若"针对特定对手族做 BC/定向建模"成立，则说明强队间存在定向建模——但这仍是待证伪假设 |
| **小红书 `deepios` 谈启发式（2026-09-23）** | "启发式只是占很小的一部分，你觉得差不多是因为前半程是相对没有那么多变化，然后后半程动态的成分很大，但是因为前半程的起点很多构型会相对类似，所以看起来会有点一样" | 主要收益在后半程动态成分（响应式决策/状态分支/重规划），**不在启发式规则本身**；前半程构型趋同只是磁带式开局的共同形态 | 个人自述，非复现证据。其与本仓已测事实（磁带 step 0–69 逐字节相同、step 145 才全面分叉）**方向一致，但两者不能互相证明** |
| **论坛 731215 `Daily Top Episodes Dataset`（Bovard Doerschuk-Tiberi，Kaggle  staff，2026-09-27 05:54Z 读）** | 原文：**"Each day we order episodes by the average rating of the agents playing (at the time). Then we download up to 20 GB of replays and make a new daily dataset!"** | 官方每日 `kaggriculture-episodes-YYYY-MM-DD` 是**按对局双方评分排序后按 20 GiB 截断**的当日头部子集；`manifest.csv` 里 `top_avg_score`／`median_avg_score` 是**选手评分**，不是局内金币 | **本仓已用公开索引自行核验（不是抄帖）**：59 天里 **58 天 `total_bytes` ≥ 19.9 GiB**（只有 2026-07-30 未触顶，12.703 GiB），且平均单局体积从 15.8 MB 涨到 37.2 MB（2.35 倍）——episode_count 从 864 掉到 596 **完全由体积上涨解释**，与"当日强局变少"无关。⇒ 每条公开局 ≈1,440 个决策位、每日 82.9 万–133.6 万个、全档案 **58.0 M 个位置 / 1,258 GB / 40,306 局**；"30 万局"超过全档案 7.4 倍，**不可能是官方局数**。第67卡 `CARD-EPISODE-CORPUS-TIERING-20260927` 已据此登记修订 A1：**日期不是免费的质量轴**，索引里的中位数上涨是评分标度在涨 |
| **论坛 738619 `Learnings from PPO to 80k terminal cash`（Mark Schatza，2026-09-27 05:55Z 读）** | JAX 端到端约 10k SPS、CPU 受限；全动作空间仅屏蔽非法动作、限 16 工人；用开源启发式造 trace 做预训练**只到约 7% 动作逐字一致**；PPO 1000 次更新×128 rollout，50% 自战／25% 活跃对手／25% 对手库；奖励 75% "比对手卖出更多自产件" ＋ 25% "终局现金高于对手"，为破"只会种甜瓜"加每种商品首次卖出 +0.2，后来把两项倒置并加 50k→120k 绝对缩放；**卡在 80k**：logits 饱和、探索即崩、critic 说 EV 很高但转不成前半程 rollout；下一步改成"每格意图＋本季是否养护"的上层策略＋下层执行器 | ①"上层意图／下层执行"与 738079 的 BC 困惑与本仓 `CRITICAL_NODE`／`MACRO_ACTION` 判的路线同形；② 他独立撞到"**前半程转不动**"，与第66卡日 0 六个节点扰动 std 14,711、最优 +29,073 的观测同一方向；③ 7% 逐字一致与我们 BC 线 0.305–0.74 的区间量级一致 | 自述、未复现、无公开代码；他 80k 终局现金远低于头部 3,000 分线的水平，**不能当强度基准**；"评分排序"与"终局现金"是两件事，他的 80k 不等于名次提升 |
| **论坛标题指针（正文未读，不得引用其内容）** | 736567 `End-to-End RL Is Harder Than It Looks: Many Replays from Leaderboard, but Not Much to Learn From`；738079 `If I'm Going to Write Rules Anyway, Why Train a Model?`；741743 `Finally reached the silver medal zone with Reinforcement Learning`；742130 `I guess we will have 30 gold medals`；734000 `How path dependent is the current leaderboard rating?`；739273 `I ended up building a replay-measurement pipeline` | 标题与 731215 的"按评分排序"合起来提示：多人独立得出"公开回放信息量有限"，与本仓 `docs/history/learning.md:136`"缺的是信息不是样本"同方向 | **仅标题，未读正文**。若要引用必须先读并标捕获时间；742130 的奖牌线对本仓"冲顶价码"有用，待读 |
| **Kaggle 论坛帖 743716 `DZJIANN`（本赛自述第 93 名，发帖时刻按页面"8 hours ago"折合约 2026-09-26 15:1x UTC，7 条评论）** | 在 196 核服务器上跑 PPO：高层动作、稀疏胜负奖励、约 **100 万局**、后加自对弈、**不复用上一轮 rollout 的旧轨迹**更稳更快；结果是"对公开脚本接近 **90% 胜率**"之后**提升就停了**，自对弈很快到平台，**对强手最好只到前 100**，而且**比他早先用数学推理/动态规划写的版本更弱**。帖内附图为一张 17 行的对局表（列名由操作者补），每行 224–256 局、胜率 87.5%–100% | ① 独立复现了本仓"学习线五条形状各自带数字关闭"的那个墙，且是在**比我们多三个数量级算力**的条件下；② "planning 代码在强手面前胜过 RL"与操作者定的形状（扎实磁带打底＋关键节点小而快的在线决策）同向；③ 表里 17 个名字基本就是社区公认的"公开脚本层"，其中 `Ahmed v57` 87.5%、`Farmer John Idle Seller` 87.9% 最难被打，`Night Harvest` 100%、`Market Smart v24` 95.3% 最易被打 | 仍属 `UNVERIFIED_COMMUNITY_CLAIM`：无代码、无日志、无第三方复跑。而且**这张表不能拿来排公开层的强弱**——每行 224–256 局时 0.89 胜率的标准差约 **2.1 个百分点**，87.5%–91% 整段彼此都在 1.6 个标准差之内，真正离群的只有两行，而这两行恰好是**最老**的脚本（`Night Harvest` ＝ `lucifer19/kaggriculture-night-harvest`，最后运行 2026-08-07）。作者名下**没有**公开 kaggriculture kernel（`kernels list -s dzjiann` → Not found）⇒ 帖子里没有可下载的新对象，槽位选择不因它改变 |
| **Kaggle 论坛帖 742943 `DEBMALYA ROY`（本赛自述第 294 名，发帖 3 天前，2026-09-27 04:31Z 读正文）** | 放出 Apache-2.0 的 **Rust 移植解释器＋评测工具链**（`github.com/debmalyaroy/kaggriculture-simulation`，另有可直接用的静态 Linux 二进制数据集）：gym 式 `reset/step`、并行锦标赛（逐对手/逐世界/逐座位分数＋置信区间、两套构建之间的 **McNemar 配对判定**）、带标签自对弈数据流、磁带（replay/splice/validate/turn-tape-into-main.py）、以及"从任意步用不同动作续跑"的回放工具。自称 ~550k 步/秒、逐步与官方 1.32.7 一致（逐步比较完整状态摘要：两块银行按 IEEE-754 位型、每格每字段、双方私有块、市场库存与价格、已解锁商店；CI 每次 push 50 局、每晚 500 局） | ① **文中四条引擎口径我方可逐条对 pin 核验**（见下一段"已核验的两条"）；② 它把我们已有的能力做成了通用工具：配对判定（我方=同 seed 双座位成簇＋2×SE 门）、"任意步改动作续跑"（我方=`tools/recorded_episode_rule_intervention.py` 与第66卡的单拍替换）；③ 它承认 719 而非 720 次问动作，与我方 09-26 抓到的"步 719 是日 29 黄昏、其现金即终局分"一致 | 仍属 `UNVERIFIED_COMMUNITY_CLAIM`：其"字节等价"未经我方复跑；速度也不构成优势（我方 `tools/fastsim/rollout.exe` 实测 1,590 季/秒/核 ≈ **1.14M 步/秒**，比其 550k 步/秒高约一倍，且逐步等价已有 8/8 与 40 季 28,760 拍的记录）。**不引入**：本仓已有等价仪器，换实现要重跑全部保真证明，收益只是"多一份独立对照"；要用的场景仅剩"交叉验证我方 C++ 端口"，归入交接建议 |

**从 742943 里核验出来的两条引擎口径（对 pin 1.32.7 源码直接读，2026-09-27 04:32Z）**：
① **"第一个商店在步 71 结束前定死、第二个在步 143"**——成立：`_end_of_day` 里 `next_day % townShopUnlockInterval(=3) == 0` 才抽商店，而 `turnsPerDay=24` ⇒ 第 3 次日终在步 71 末、第 6 次在步 143 末。
② **"世界是被打出来的"**——成立且比我方旧记录更锋利：同一段 `_end_of_day` 里 `rng = random.Random((seed*1_000_003) ^ day)` **同时**喂给 `_spawn_weeds`（每个空格子抽一次）和后面的商店抽取 ⇒ **任何改变"空格子数量"的早拍动作都会移动 RNG 消耗量，从而改变几天后解锁到哪个商店**。这解释了第66卡在种子 8800 的六拍试跑里看到的量级：把那 6 个节点（全在日 0）的全部备选混在一起，终局现金相对"原样重放"的标准差是 **14,711 金币**、单个最优备选 +29,073。改动本身只是"让某个空闲工位换个方向站"，摆动这么大最合理的解释不是那几拍的价值，而是它移动了后面 26 天的商店抽取。**推论（可复用）**：任何"早拍小改动"的配对效应里都混着一条**世界重构**通道，它不是策略质量；判"某个开局改动值多少钱"必须先确认它有没有改变空格数/除草节奏，否则读数部分是抽卡。

**由论坛帖 743716 引出的判据（本仓当日即执行）**：既然"对公开脚本的胜率"可以把一支第 93 名的队伍推到 90%，它就**不能当作进度证据**。我方在槽自研包 `56575557` 同一时刻是 62 场公开局 52 胜（**0.84**）而榜分只有 **1,419.7**，23:11Z 重采的 top-12 区间是 **2,873.7–3,055.3**——两侧是同一现象。⇒ 第64卡 `CARD-ONLINE-LOSS-REPLAY-SCALE-20260927` 的判据据此定死：任何"我们输局与赢局不一样"的量，必须同时通过**我们不在场的那批局**（当前 top-12 的第三方互打）的对照，才算候选手柄；只打赢公开脚本的比率一律不作为门槛，也不作为进展汇报。
 `deepios` 这条引出的可检验判据**（尚未执行）：对 top-tier 回放按前后半程分段，
统计动作分布的族内/族间方差。若前半程方差显著小于后半程，则支持该说法，
并意味着自研增量应投向**后半程的条件分支**，而不是前半程的采购/开局（后者本仓已多次测到零分离度）。
⚠️ 这与本仓已有的"day6 状态近乎确定、无分离度"是一致的，但**一致不等于验证**，
该判据需独立跑一遍才算数。

## 留存与更新规则

应当拉取代码，但采用分层留存：

1. **临时副本**：经 `tools/kaggle_cli.py` 封装调用 `kaggle kernels pull <owner>/<slug> -p .research/open_source/<slug> -m` 获取源码和元数据；目录保持 ignored，采集不等于执行或部署授权。
2. **长期证据**：记录 owner、slug、kernel/version ID（未知则显式缺失）、`captured_at`、精确 `source`、`kind`、页面更新时间、源码 SHA-256、规范化动作载荷哈希和审计状态。缺 `captured_at/source/kind` 的外部记录不可引用；本地登记时间不得冒充原始抓取时间。
3. **血缘**：代码父节点/派生、共享载荷、行为相似分开建边。共享 `actions.json` 不证明 wrapper 相同；单个 probe 相同不升级为 `CLONE_OF`。解析失败保留原始字节与失败状态，不补造版本。
4. **可部署实现**：整包隔离复现、修复来源代码、本地机制移植分别登记。实际入口与依赖按候选包核验，不一概写成进入 legacy `src/agent`；生产消费仍须满足来源、研究卡和发布合同。

外部页面会变化，因此每次复查都新建一条带时间的记录，不覆盖旧结论。页面分数只记录为当时快照；结构结论只有在源码再次拉取、哈希变化检查和本地复现实验后才能升级。每次新 notebook 出现、源码 hash 改变、赛事引擎 pin 改变或当前研究卡切换时更新本文；单纯分数波动不触发生产改动。

### 目录扫描纪律

2026-09-20 复查发现一次流程缺陷：有限页 `dateRun` 快照和工具内置默认 `SOURCES`
曾被误当作完整 Kaggle code 目录，导致 `ahmedberatozer/kaggriculture-v50-early-yarn-commit`
漏入筛选。此类扫描结论不得再写成“全量”。

规则：

- “有没有新代码”必须先保存或引用带覆盖范围的目录快照。**2026-09-28 实测更正：本条此前写的
  `kernels list --competition kaggriculture --sort-by dateRun --page-size 1000 --csv` 是错的命令**——
  `kernels list` 不论 `--page-size` 给 100／200／1000／2000，**单次调用只回 100 行**（现算，非记忆），
  所以那次“全量”扫描实际只看到 608 条里的 100 条。当前入口改为
  `python tools/audit_open_source.py --discover`，它**逐页翻到列表尽头**、去重、
  在 stderr 打印 `kernel listing exhausted: <pages> pages, <refs> unique refs (page size 100)`，
  **没翻到头就报错**（`did not exhaust`），空清单也报错（`came back empty`）。
  引用它时必须带上这行覆盖数；`page-size` 被 `clamp_page_size` 夹到 100，请求更大不会骗过终止判据。
  穷举普查用 `python tools/top_tier_kernel_census.py`（三个排序各翻到底，`reached_end` 写进产物）。
- `audit_open_source.py` 的内置 `SOURCES` 只是默认种子列表，不是 allowlist。
  显式 `--source owner/slug` 可拉取新公开 kernel；不能因为来源不在旧列表中就跳过。
- 若只检查了前 N 行、某个排序、某个作者、或失败的编码输出，结论只能写作“局部快照未见”，
  不能写作“没有新代码”。
- 补抓后仍须分开记录 promotion screen 和 method harvest：整包弱、重复、分析本或暂时不可提取，
  都不能自动关闭方法价值。
- 每次 refresh manifest 完成后，必须运行 `tools/build_oss_lineage_dag.py` 并在 manifest
  的 `lineage_tracking.status` 记录 `RECORDED_IN_DAG`；来源节点、上传节点和
  `derived_from` 边缺一不可。没有这一步，refresh 只能算临时结果，不能算完成入库。

### 2026-09-22 新一轮目录捕获与保护筛选

本轮目录捕获索引为
`replay_catalog/references/oss-captures-2026-09-22-new.json`，覆盖本次返回的
29 个条目：6 个可提取并通过 seed-0 身份冒烟，21 个 `no_agent_extracted`，
2 个拉取失败。它是带时间范围的目录快照，不是“全站无遗漏”的证明；失败和暂时
不可提取的来源仍保留为方法收割对象。结果汇总见
`replay_catalog/references/oss-refresh-2026-09-22-new.json`，并已写入
`oss-lineage-dag.json` 的 29 个 source 节点。

六个可运行来源中，`aurax7/kaggriculture-shop-router-reactive-v7` 是唯一同时
通过两个当时 latest-two promotion controls 的候选：对 farmer-wheat 为
16 个 seed clusters 中 15 胜 1 负，对 pipe18 为 16 胜 0 负，均无 crash。
但在异构保护集上对 V53、V50、Peak Farm、Countering 以及 Peak holdout 均明显
退化；因此它是 matchup-specific observation，不是当前最强候选，也没有上传。
`harveyel/kaggriculture-v15-market-stack` 在 8-seed 初筛中表现较好，但没有进入
16-seed/保护集发布门。其余新可运行来源在当前 latest-two 初筛中未形成严格优胜。

本轮的可复用方法信号包括 reactive market horizon、same-turn sale race、
front-loading、survival guard 和低 spread attack 的组合，但整包优势不能归因到
其中任何一个模块。无可提取来源不写成“无 insight”；它们继续进入方法注册和后续
人工/资产补抓队列。无候选满足发布门，`upload` 保持为 `null`。

### 2026-09-28 开源覆盖面普查与四篇方法文（读方法，未取任何 agent 代码）

**普查读数**（`captured_at` 2026-09-28T18:26:34Z，证据
`replay_catalog/references/kernel-coverage-census-2026-09-28T1825Z.json` ＋
`leaderboard-2026-09-28T1825Z.json`；我方当时名次 2248、分 1605.3、榜 10,135 队）：

- Code 页 **608 条去重内核／251 个作者**；`dateRun`／`scoreDescending`／`voteCount` 三个排序各翻 7 页、
  `reached_end` **全 true** ⇒ **页面本身没有被漏扫**。
- **缺的一直是"取码入库"那一步**：排在我们前面的发布者 **92 个作者**，我们 registry 里有其字节的 **26 个**
  （registry 236 行／36 owner），未取的 **66 个**。
- **但"再拉 66 个"不是夺冠路径**：发布者名次分布 **1-50 名只有 1 个作者**／51-250:1／251-500:11／501-1000:27／1001+:195；
  名次最高的发布者＝第 **34** 名（2735.3，6 个内核，`aurax7`）；`ahmedberatozer` 第 **284**（2390.3），
  我们基座 `the-shepherds-ledger-herd-safe-sovereign` 的作者 `haideptry` 第 **1109**（2024.7）。
  ⇒ **榜头基本不公开**，本表此前多次"新到公开件打不过手里锚点"与此一致。
- **本次普查顺带抓出并修掉的仪器错**：本文件"目录扫描纪律"一节此前写 `--page-size 1000` 当全量入口，
  实测 `kernels list` **单次只回 100 行**（对 100／200／1000／2000 都一样）⇒ 那条被文档指使人去用的
  "有没有新代码"命令实际只看到 608 条里的 100 条，且工具无测试。已改为翻页到尽头＋不穷举即报错
  （`tools/audit_open_source.py --discover` 现报 `kernel listing exhausted: 7 pages, 608 unique refs`）。

**四篇方法文（读正文，notebook 落在 gitignored `.scratch/oss-methods/`，重取命令见本节末）——每条都是别人的读数，标 `UNVERIFIED_COMMUNITY_CLAIM`，未我方复跑**

1. `rogerrogerroger3r/test-a-public-agent-before-you-spend-a-slot`：作者当天**第 90 名**，其**公开的包**
   提取 `main.py` 后不执行其 notebook、对固定参照 agent 打 **192 局**（奇数 seed 换座位）＝**0 胜 192 负、0 崩溃**，
   均现金 **74,419 对 91,239**（z = −13.9）。并引 `destbreso/97-predictable-extracting-decision-trees`：
   把该作者公开代码逐拍重放对作者自己的榜上录像，**拍 0 就分歧、719 拍里 697 拍不同**。
   ⇒ **公开的包 ≠ 在场的包**；作者的榜分是关于作者的先验，不是关于你刚下载的那件 artifact 的测量。
   该文另给出胜率侧的功效表：**192 局只能分辨约 60% 胜率**（真 55% 时要 p<0.01 期望需 664 配对局、要 80% 功效约 1,170 局）
   ⇒ 与我方"判定成本换算"同形，但**单位是胜率不是金币**。
2. `rogerrogerroger3r/the-best-player-s-tape-is-not-the-best-tape`：16 条取自评分 **2970-3074**（含当天第 1 名）的磁带，
   编进同一公开 C++ 底盘（`yhay81`，Apache-2.0）、对同一基座磁带**各 4,000 局** ⇒ **14/16 为负**；
   第 1 名的磁带 **−22,714**、最差一条 −85,932；唯二为正的来自集合里分数最低的 **2982／2977**；
   评分与磁带表现 **Spearman −0.476**（n=16，置换 p=0.065 ⇒ 相关性只算提示，硬的是 14/16 的符号分布）。
   两条把作者带偏的选择指标：**录像那局的终局现金**（12 条高现金带对基座全落在 **82,685±50**，不同文件、同一盘玩法）
   与**看得见的评分**。⇒ 与本仓"回放学不出接管拍／13 带几乎同一布局"同向，见 `docs/CLOSED_AXES.md` §三。
3. `dariushafshar/18-144-episodes-local-win-rate-ranks-backwards`：作者两个自家 agent 对 15 对手池各 2,880 配对局；
   本地自打 v9 比 v8 高 **8 个百分点**，榜上 **v9 反而落后** ⇒ **本地池胜率把序排反**。
   原因读数：**15 个对手里 9 个恰好 0.0%、3 个恰好 100.0%** ⇒ "总胜率"基本是池构成的读数。
   方法：**两臂同种子双座 ⇒ 该用 McNemar 的 discordant pairs**，且非配对检验偏差不固定方向
   （一例 +1.49 对 +2.89 低估；另一例非配对 z=2.69、配对后效应消失＝高估）。
   另给"影子旋钮"最便宜诊断：**逐局银行与基线字节相同 ⇒ 参数结构性够不着**（雇工数需 Fibonacci 两道门同时开，
   `fib(11)=89`，只挪一个不动作）。⇒ 与本仓 G0 可达性门同源；McNemar 缺口记在 `docs/CLOSED_AXES.md` §五，
   我方已在 2026-09-28 把该检验补成 `winrate_gate` 的**并列报告字段**（判据未动）。
4. `dariushafshar/the-engine-changed-under-us`：称 1.32.6 把 town center 消费间隔 **12 → 24 回合**、
   删除 `TOWN_CENTER_DEMAND_SCHEDULE`（旧 1x/2x/4x 阶梯）、商店改**有放回**抽取（上限 8 实例），melon 需求 −88%。
   **对钉住的 1.32.7 源码现核**（`sha256 bc8a5487…e653e` 与 `docs/COMPETITION_OVERVIEW.md` 的钉一致）：
   `:734 townCenterSellInterval` 默认 **24** ✓、`TOWN_CENTER_DEMAND_SCHEDULE` **不存在** ✓、
   `:118 MAX_SHOP_INSTANCES = 8` ✓ ⇒ 三条机制断言成立，但**我方无新事实要补**：
   `docs/COMPETITION_OVERVIEW.md` §7.2 与 `docs/MODELING.md` 附录 B（PR #1394＝`1fa13d78`，2026-08-07）
   早已记录，契约测 `TOWN-003` 也在。**可复用的警示是它那一句"1.32.5 之前调出来的数描述的是已经不存在的游戏"**：
   任何引用 2026-08-07 之前外部数值的结论都要先问它跑的是哪一版引擎。

**重取这些正文的命令**（只读 notebook，不入库、不执行其中代码）：

```
mkdir -p .scratch/oss-methods
.venv/Scripts/python.exe tools/kaggle_cli.py kernels pull <owner>/<slug> -p .scratch/oss-methods/<owner>_<slug> -m
```

`.scratch/` 里的东西默认可引用性为零；本节只把**数字与结论**登记在此，引用时须重新拉取并核对时刻。

### 机制账本（2026-09-15）

结构化机制账本位于 `replay_catalog/references/oss-mechanism-inventory.json`
（`kind=oss_mechanism_inventory`）。本文只解释读法；机器可验证的 DAG 节点、
机制行、可证伪测试、可组合性和验证状态以 JSON 为准。账本把 `nodes`
（chassis / lineage / version / parent / edge_type）与 `mechanisms`
（作者层名、observation、assumption、solution、composable、ablatable、measured）
分开，避免把 `CLONE_OF` 误记为 `DERIVED_FROM`，也避免把作者自述洗成我们的证据。

机制行的 `observation` / `assumption` 可以留空；推断项若没有
`falsifiable_test`，只能是 `SPECULATIVE` 或空。`claim_status` 从
`UNVERIFIED_CLAIM` 到 `CLOSED_LOOP_CONFIRMED` 分层，版本分数上涨只提供高先验，
不提供因果证明。进入缝合候选队列至少需要 `composable=state_function`、
`ablatable=true`、可证伪测试和实测状态；`action_sequence` 行只作血缘/诊断，
不得直接缝合。

完整包强度和方法价值分开登记。一个来源即使在 H2H 中 `WORSE`、只与已知 payload 重复、
notebook 本体 `no_agent_extracted`、或缺少可上传入口，仍可能证明某种研究方向值得投入。
这类条目应登记为 `method_signal`，至少写明：

- 它声称或实现的方法形态（例如 offline teacher、GBDT/RL/selector、动态规划、终局搜索、
  支配证书、遥测工具、回放特征工程、市场微观结构实验）；
- 可见输入和输出是否符合 ONLINE 信息边界；
- 作者自述、静态代码、Dataset 资产、运行探针和闭环结果分别处于哪一层证据；
- 能把它升级或证伪的最小实验。

因此 `NO_UPLOAD` 不是 `NO_INSIGHT`。对分析 notebook，要记录可迁移方法而不是把它们混入天梯；
对 Dataset-backed notebook，要先拉取附属资产再判断是否真无 agent。mzcao7 和 EcoBot v7
复查后形成的规则是：notebook-only 提取失败只能关闭本次直接上传，不能关闭方法账本登记。

辅助工具：`python tools/oss_mechanism_inventory.py --validate` 校验账本，
`--diff <from_node> <to_node>` 输出版本新增/删除/修改机制，
`--stitch-queue` 只列出达到缝合最低门槛的机制。

2026-09-06 的首批候选为 `destbreso/97-predictable-extracting-decision-trees`、`paiky1995/inside-the-kaggriculture-market-machine`、`thomastschinkel/kaggriculture-public-state-router-74-5-win-rate`、`flexonafft/kaggriculture-adaptive-farm-intelligence` 和 `prvsiyan/where-the-wheat-remembers-tomorrow-kaggriculture`。下文保留当次获取与后续更正过程，不再代表待办队列。

2026-09-06 批量审计结果保存在 ignored manifest `.research/open_source/manifest.json`：Adaptive Farm、Apex、800 paired 成功并记录文件 SHA-256；Decision Trees、Market Machine、Public State Router、Wheat 拉取因 Kaggle API 连接重置失败，manifest 保留了错误和时间戳，不能视为已审计源码。

<a id="historical-source-audits"></a>

## 历史源码审计

本节及后续带日期的审计均限定于各自捕获。原文“当前”“下一步”“未上传”只描述当时状态，不继承为现行计划、考官或槽位。旧排名/对手窗口按 REPLAY_GOVERNANCE 标记过期；静态源码事实仍限定在所列哈希。缺完整 provenance 的早期文字只作检索线索，不作为可引用结论。

### 2026-09-06 手动下载补充审计

本地登记时间 `2026-09-06T07:43:01Z`（不是浏览器下载时间）。用户提供此前失败的四个原始 notebook，并补充同作者的 `destbreso/x-ray-your-agent`。五份文件均可解析为 nbformat 4，原始字节保留在 ignored `.research/open_source/<owner>__<slug>/`；静态代码单元提取到其下 `extracted/<notebook-sha256>/cells.txt`。未执行第三方 notebook、安装依赖或运行其评估。以下 owner/slug 来自用户给定页面和文件名映射，页面版本与更新时间仍待页面核验；papermill 的运行时间不能代替页面更新时间。

| 来源（Kaggle owner/slug） | 原始 ipynb SHA-256 |
|---|---|
| `destbreso/97-predictable-extracting-decision-trees` | `1828304ca3883006402ab82adec5d6da0a15a096c77fbb31bf1a4405ced94a6e` |
| `paiky1995/inside-the-kaggriculture-market-machine` | `ceed330ba7da3cbf16ee9a90fad08a69b9188e456cd8be0ad917dd1fa6be19de` |
| `thomastschinkel/kaggriculture-public-state-router-74-5-win-rate` | `10fdff92519130f3224a1e252725e374fca8c2e4abcc2add787a4106ea8d8803` |
| `prvsiyan/where-the-wheat-remembers-tomorrow-kaggriculture` | `e1e2d32103f31993ce3bce732a33d140e943541ad065e98c4084bb9df97997f1` |
| `destbreso/x-ray-your-agent` | `fcab9f5bf5d83fd6ec5b4becb8cf2883ba78ff189c99fc5d93a48305398b1ec1` |

登记命令为 `python tools/audit_open_source.py --local`（可用 `--source <owner>/<slug>` 限定）。它不伪造浏览器下载命令，保留 notebook metadata，使用明确的本地登记时间。旧版工具单来源重跑曾覆盖其他来源的 manifest；被覆盖的原始失败日志无法从当前 manifest 恢复，早期“失败证据完整保留”的表述撤回。旧条目中由本地重建写入的 API 命令和时间也不能当作真实抓取日志；以 `kind=local_notebook_inventory` 新记录及原始文件哈希为准。工具现将旧 manifest 按内容哈希备份，追加新记录，API 新下载使用独立时间目录。

| 来源 | 静态源码/文本实际内容 | 本地对应与边界 |
|---|---|---|
| Decision Trees | 分支点提取、可见特征 decision stump、置换检验和 leave-one-out；上述登记版本声称 123/126 个留出分支预测正确 | 映射 replay fingerprint / `OPP-01`。不是环境或全部动作的 97% 可预测率；不是策略胜率，不能直接产生反事实 oracle |
| X-ray | PLAN/WHOLE 动作一致性、日级 barcode、按商店 world 分组、经济/行动分布、分支诊断；含在线 replay 获取代码 | 映射离线 replay catalog 工具。必须替换为本地审计输入；其 crater 损失是数量乘价差的一阶相关性估计，不是因果收益 |
| Market Machine | `price_at`、`sell_series`、价格跌至 floor 的量与需求恢复；`market_aware_sell` 按边际单价阈值限制数量 | 映射 `ledger` / `market_planner`。示例在线导入引擎并有 fallback 参数，不直接复制；缺现金缺口、饲料储备、容量、终局约束及对手成交后的调整 |
| Public State Router | `_switch_ok` 比较全部历史动作前缀；`future_sells` 后缀销售表；同回合 DROP/PLACE 入库预估、卖单数量夹紧、余货清理和杂草修复 | 映射 intent / `market_planner` / `safety_layer`。前缀相同不能保证经过在线修复后的实际状态完全相同；原 notebook 胜率图为内嵌数字，没有随 notebook 提供完整基准原始局 |
| Wheat | 文本说明固定公开轨迹的开局从 buy 53 / sell 48 改成 buy 45 / sell 40；嵌入 Base64 agent，执行单元会物化、exec 和打包 | 更接近开局资金/共享市场扰动，而非通用跨日记忆。尚未解码审计 payload；本轮不执行，也不认定其模拟大样本等价于精确引擎验证 |

同次静态复核：Adaptive Farm 也采用 C++ tape、step 360 路由和 72-turn budget guard，与 Apex 属同类结构，不能按标题算作独立自适应算法证据。800 paired 文本报告市场预测更准但替换路由后结果下降；完整 runner、市场模型和逐局结果在附属 dataset，当前 notebook 不足以复现。它支持将“价格拟合准确度”和“闭环晋级”分开验收，不能证明市场路线整体无效。

本地实现的主要优势是可验证性：引擎 1.32.7 已 pin，生产是根 `main.py` 的 King 72 步块加市场近邻，`ledger` 统一经济推导仍服务 legacy Hungarian，回放 catalog 对 raw、哈希和派生指标 fail-closed。Hungarian 路由是 `legacy_main.py` 入口，不是默认提交包。本地提取物可位于 gitignored `.research/open_source/extracted_agents/`；各行是否存在及哈希是否匹配须由货架审计确认。

本地实现的主要短板是 King 不是统一最优规划器；上层决策与开源 notebook 的作者胜率都不能代替 EVAL-01 闭环。大量历史实验模块是有意保留的离线证据，不应仅因文件名含 `e6`、`q56`、`v2` 等标识而删除。

seed 0 vs PASS 上 G0 与 Tschinkel 相同的货架行（`oss-farming-score` / `oss-y3uanm-v4-impact` / `oss-tetsutani-shape-the-shop`）不是独立族外对照。G0 与 King 相同的公开 King 提取物同理。

### 2026-09-09 四盘 shop-state 磁带（追加，不覆盖上文）

本地登记 `2026-09-09T07:17:36Z`（`python tools/audit_open_source.py --local`）。机器指纹在 `replay_catalog/references/oss-families.json`，`family_id=tape-shopforge-yarn144-egg648`。原始 ipynb 在 ignored `.research/open_source/<owner>__<slug>/`，未执行 notebook 单元。

| 来源（Kaggle owner/slug） | 原始 ipynb SHA-256 | overlay |
|---|---|---|
| `flexonafft/kaggriculture-farm-signal-engine` | `973fa79b75627c964ae3c70469b58218b99b977a49391eeeafecf397dce15ce2` | `none`（四文件包整步回放） |
| `aurax7/kaggriculture-reactive-router` | `a2a329405ea8d1ae2fd0b5170adc1a6e4e175a0d587a9f9a75630fbe849747e8` | `repair`（工人对齐、除草、提前卖、步 718 清仓） |

两条 notebook 的四条 719 步磁带哈希相同。切点是步 144 纱店是否解锁、步 648 鸡蛋库存是否 ≤ 9888。第一笔 `BUY_LAND` 为第 6 日 6 时、第 150 步；开局步 1 为 5 次雇工 + 牛 2 羊 2，随后买瓜种。这不是 Tschinkel（226/360/433）、不是 King 72 步块（麦 30/25、买地 151）、不是 Apex C++ `tape.inc` 第 360 步决策，也不是 SpaTaro 那种按对局从第 2–4 步就分叉的走路。匹配该 `family_id` 不等于打赢 Otter 或 SpaTaro。

## 已审计的公开结构

### Apex V7 God Emperor

来源：Kaggle Kernel `avioon/kaggriculture-apex-v7-god-emperor`，通过 `kaggle kernels pull` 于 2026-09-06（Asia/Shanghai）成功获取；本地审计副本为临时目录，未纳入提交。

可验证亮点：

- C++ submission 采用离线生成的固定 action tape，运行时只做数组查找和少量状态分支，适合 1 秒 turn budget。
- 以 72 turn segment 为单位计算未来购买/雇佣需求，在 segment 边界运行 `six_day_budget_guard`，只出售超过静态储备的库存来筹资。
- 在 step 360 根据公开商店、市场肥料库存和对手作物数量选择路线；其余回合保持 tape 行为，降低在线策略抖动。

可借鉴部分：把离线计划、滚动现金可行性检查和在线执行明确分层；将跨天资金缺口变成可测试的 guard，而不是散落在 crop cap 条件中。

不可直接移植部分：C++ ABI、编译期 tape 和外部 runtime 类型不适合直接进入当前 Python submission；固定 tape 也可能把隐藏 seed 和对手变化过拟合，必须先在本地 disjoint seed 上验证。

## 比较时必须核对的边界

| 维度 | 可见公开结构 | 本地核对对象 | 证据边界 |
|---|---|---|---|
| 宏观决策 | 磁带、路线选择、状态函数或固定网络 | 分别核对根 production、候选包和在槽控制 | 旧 King/Tschinkel 只是可用历史对照，当前晋级控制须重新冻结 |
| 现金流 | segment guard、动态补给或 learned consumer | 实际热路径及 ledger/配置依赖 | 文件存在不等于被当前入口消费 |
| 销售时机 | 规则、价值预测或有限计划 | 实际成交及双方终局结果 | 不从 replay 相关性或策略命名推断训练方法/胜率 |
| 执行与移动 | 固定动作、修补、任务执行器 | 源码身份、状态语义及部署时延 | legacy 单测不能冒充另一份隔离包的 canary |
| 评估 | 作者报告或本仓独立实验 | 逐局 W/D/L、seed 聚类、独立对手 | 大量局数不自动解决同族重复、饱和和选择偏差 |

## 代码卫生边界

已确认不应删除：`e6_consumer`、`market_impact`、`meta_controller`、`opening_book` 等按 feature flag 延迟加载或被测试/离线工具引用；`l0_starter` 是显式测试入口；`ledger` 和 `replay_catalog` 是证据源。实验编号和 P0/P1/P2 严重级别属于治理标识，不按普通命名问题处理。

可继续清理的低风险对象：只被离线调试脚本引用的临时工具、重复的历史生成脚手架、以及没有任何 import/test/catalog 引用的缓存文件。每项删除前必须用 `rg` 和 `git grep` 证明引用为空，并运行完整测试和 package audit；不得删除带 provenance 的结果文件。

## 下一步研究接口

研究入口由当前 RESEARCH 卡决定，可能是整包比较、机制移植、计划生成或策略学习。历史 `CARD-OFFLINE-TAPE-FACTORY` Stage 0 只验证录回放管道，不能给后续搜索/训练自动授权。共享盘库不等于同策略；未找到完整生成流程只能记为未知。下文热门本仍是假设来源，数据能否进入训练须由来源、数据划分和当前卡分别决定。

### 2026-09-09 公开 notebook 快照指针

`captured_at` **2026-09-09T15:40:24Z** 的 kernel 列表在 wheat worktree
`.research/open_source/kernels_list_20260909T154024Z.json`（461 份，未穷尽）。
可加载提取物进 `replay_catalog/opponent_shelf.json` 的 `research_untracked` 行，
不把作者本地胜率写成机制证明。克隆折叠：Shop Router 0909 / 0908 / Seven-Turn /
Farming Score `1dc166ae` / Ahmed v27 近克隆各一条 canonical。C++ tape（Apex /
Adaptive Farm）与分析本不是 IsolatedFileAgent。

### 2026-09-10 oss-families 指针

家族指纹在 `replay_catalog/references/oss-families.json`（`kind=oss_family_fingerprint`）。
本地提取物不是 Git 资产；不得把其他 worktree 路径写进契约。
G0 与 Tschinkel 相同的行不得当独立族外对照。

### 2026-09-10 热门本静态审计（追加，不覆盖上文）

拉取命令 `kaggle kernels pull <owner>/<slug> -p .research/open_source/pulls_20260910T153000Z/<owner>__<slug> -m`，`captured_at` **2026-09-10T15:30:00Z**。清单 `kaggle kernels list --competition kaggriculture --sort-by dateRun --page-size 50` 写入 ignored `.research/open_source/kernel_list_20260910.csv`（不是全库）。未执行第三方 notebook 单元。禁止把 notebook Best Score 写成当前线上实力。

人点名的四份：

| 来源 | 页面分数（检查时刻） | 可执行物（2026-09-11 源码核验） | 与生产 0909 |
|---|---|---|---|
| `leoprovorov/kaggricult-man-reverse-engineering-top-agents` | 2026-09-10T15:40Z：Best Score **2605.5** V1 | 冻结 Seven-Turn 底盘；最终入口 `sale_mode="adaptive_lead_two"` **且** `crop_guard=True`（低价暂缓销售、有限草莓换番茄）。分析图不是提交热路径 | 同 13 盘叙事，不是 0909 逐字节 |
| `guruprasaathas111/kaggriculture-structured-economic-policy-v2` | 约 15:45Z：Public **1383.3**，Best **2712.8** V3 | **不是无损包装。** 文件头仍写 prvsiyan lossless，热路径在 0909 磁带之上启用补饲料、劳动调度、番茄投资、牛羊替换。长文公式仍不是可执行策略 | 货架仍把该 slug 标成 0909 别名，该别名过时。禁止当 0909 马甲对照 |
| `tetsutani/market-smart-farming-kaggriculture` | 约 15:38Z：Best Score **2698.4** V6 | 同一 13 盘库 **加上在线终局搜索**：步 712 规划剩余 7 步，候选模拟上限 256；基线模拟另计。上限不是已证明的 1s 预算 | 货架 `oss-tetsutani-market-smart` 已有 2026-09-09 提取物。磁带文件哈希 `17d503f2…` 与 Reyhan 解开后的 `actions.json` 相同 |
| `reyhanksatria/kaggriculture-dynamic-route-agent` | 约 15:46Z：Public/Best **2501.3** V2 | Base85 解开后 13×719 磁带；`json.loads` 与生产 0909 `actions.json` 相等；`main.py` 另有除草顺延、提前卖、仓容阀 | 同盘库的薄修补。这是四份里最接近「查表加胶水」的 |

### 2026-09-15 Thomas Tschinkel 当前私有包回放诊断

本条记录当前线上行为边界，不把公开分数当机制证明。榜单页
`replay_catalog/references/leaderboard-2026-09-15-current-page.json`
在 `captured_at` **2026-09-15T08:00:33.745356+00:00** 观测到
`Thomas Tschinkel` teamId `16719123` page rank 45、score **2895.8**。
该队当前两条提交和 6 局公开 replay 的来源见
`replay_catalog/references/tschinkel-current-submissions-2026-09-15.json`
与 `replay_catalog/references/tschinkel-current-replays-2026-09-15.json`。
raw replay 只保存在 ignored `replay/reference/tschinkel-current/episodes/`。

`tools/tschinkel_lineage_probe.py` 对同一批 recorded states 逐步调用四个
旧实现并比较 submitted action：我方 frozen `56079695` fixture
`e83be8fa...b997e`、Thomas 74.5 版 `3d343a3e...36b7`、93.8 版
`91772fda...a434`、95.5 版 `a47db032...1f96`。四组结果均为
6/6 行 `match_rate=0.0`，旧 Tschinkel 三个路由观察点 step `226/360/433`
匹配数均为 0。这个结果只说明当前私有包不再提交这些旧公开包的同一动作轨迹；
它不证明没有共享思想，也不能重建其私有源码。

`tools/reference_replay_profile.py` 生成的画像显示，当前 Thomas 6 局中
6/6 采用 day-0 WHEAT 买卖融资、step 2 雇 5 人并买 `2 COW + 2 SHEEP`；
6/6 于 step 151 / 266 解锁第 2 / 第 3 象限，1/6 于 step 434 解锁第 4 象限。
峰值资产包含 WHEAT/CARROT/STRAWBERRY/MELON 与 COW/SHEEP/GOOSE。可借鉴的不是
旧公开磁带本身，而是“早动物融资开局是否能接上 day-6/day-11 扩地曲线”这个
可证伪问题；在消融前它只是 `UNVERIFIED_REPLAY_OBSERVATION`。结项见
`src/agent/experiments/results/tschinkel_live_lineage_probe/decision.json`。

`leoprovorov` 附图（Field Worlds，自称 2026-09-10 研究服务器截图，不是合成数）：日 6 前两家商店有 **64** 种有序对。生产 `SHOP_PLANS` 配置了 **15** 个含纱店的有序组合，其余 **49** 个无纱组合共用默认 plan 0。默认路线是刻意的经济安排，不等于缺失路线。「只覆盖 14 个世界」不准确。作者 98 局样本只覆盖 54/64 世界。该图的「平局率 0%」是跨许多无关队伍对局的波动描述，不是我们的 Wilson。Field Ledger 明写预计价值用收获时的**实际未来价格**，「自由现金」扣除完整回放里后来发生的支出：只适合事后找问题，不能当当时可用的预测特征。商店世界也不是与谁参赛无关，见下节引擎 RNG。

同次 `dateRun` 前 50 里其余 46 份已于 `captured_at` **2026-09-10T15:55:14Z–15:59:38Z** 拉进 ignored `.research/open_source/pulls_20260910T160000Z/`（`kaggle kernels pull -m`，代理 `127.0.0.1:7897`）。45 份成功；`ahmedberatozer/notebook22beb6025a` 返回 API 403，未审。未执行第三方单元。静态提取在 `.research/open_source/extracted_hot_20260910_remaining/`。13 盘家族行已追加到 `replay_catalog/references/oss-families.json`，不改 `tape-shopforge-yarn144-egg648`。

#### Daily Replays 方法（不是策略家族）

`georgymamarin/kaggriculture-daily-replays-the-live-meta-report`（notebook sha256 `e2016c38f97a…`）是挂在 `kaggriculture-episodes` 数据集上的定时报告。本地 `kernels pull` 没有带运行输出，所以不能引用它正文里的现算数字；能用的是方法。

- 指纹来自 `episode_features.csv`：`peak_crew`、`total_hires`、`first_land_day`、作物计数。作者自己把 `elbow_day` 从相关图里拿掉：它和终局现金相关约 0.8，但是用终局现金定义的（跨过自身终值 1/10 的那一天），是算术不是策略。
- 劳动力与终局现金的 Spearman 最强；`first_land_day` 接近 0。买地日不是可直接当旋钮的相关项。
- 同一局里两家现金相关 +0.73（共享市场/天气）；跨局比绝对现金脏，局内分差更干净。这和我们对局现金 W/D/L 一致。
- 连续对局串相关（匹配链），把 Wilson 当成「n 局独立」会过窄。环境杂草骰子只移动几百现金（destbreso ablation），同 bot 跨局价差是数万，主要是对手不是骰子。
- 血缘用前缀 `stream_hN`，不是 `stream_h719`。满盘哈希标识的是那一局，不是那个 agent。turn 48 前几乎没有可观测差异，所以开局前两天一致不是抄袭证据。
- 爬取不是普查；指纹默认每份提交只看最好一局；H2H 格子常常只有几局。验证自对弈必须滤掉。

这些支持现有门禁（局内现金、seed 聚类、前缀身份），不授权抄它的现算排行。

#### Colosseum 测试框（不是 file agent）

`nathanjacob/colosseum-876-2600-agent-testing-framework`（sha256 `9b55a4ba6703…`）。可执行洞察几乎全在包装：他的 agent 要 `actions.json`（13 盘），`tar czf submission.tar.gz main.py` 漏了侧车，每局崩溃，公开分 876。0909 包必须继续带 `actions.json` + `LICENSE.txt`，提交前 `tar tzf` 不够，还要解到临时目录再跑。

框架本身是 round-robin + 换座位 + Wilson。比我们松：`except: continue` 会把崩溃局丢掉；没有 seed 聚类；约 2 秒/局的自称墙钟不能代替我们的实测。他画的 H2H 有非传递：D 对所有更弱对手 100%，对 B 只有 14%。「对一个对手 100%」没有意义。样本表：真胜率 60% 时 20 局 95% CI 约 39–78%，50 局才到 46–72%。这支持「不要用小样本轮换」，不授权换成他的 runner。

#### destbreso x-ray（点名集外，但同页）

2026-09-10 拉取 sha256 `846156b91b90…`，与 2026-09-06 本地登记 `fcab9f5bf5…` 不同，本已更新。WORLD 定义为步 72 与 144 揭示的前两家商店有序对（64 个世界）；第三家是未决问题。全局看起来很自适应、同一世界内几乎不变 = 商店路由器；同一世界内计划通道也分叉 = 活策略。PLAN 一致 / WHOLE 一致区分底盘与卖单 overlay。这和 13 盘家族切点、leoprovorov 的 64 世界图是同一张地图。

先前点到、当时未拉的 6 份现已哈希：Two Coins 是 Moon/0909 的日 12 / 步 288 起 `sale_horizon=2` overlay（`actions.json` 文件 `17d503f2…`）；Soil Remembers Rain 是可加载畜牧 overlay（09-09 空提取作废）；crystalbaby 与 tetsutani 同标题、同 27 格、同磁带文件，notebook 字节不同——若 tetsutani 热路径含终局搜索，克隆本默认同样对待，直至另证；Melon Baseline v4 是启发式 `submission.py`，不是 13 盘；Daily Replays 与 Colosseum 见上。

#### 其余 dateRun-50（点名 4 + 上面 6 份之外还有 40 份）

| 来源 | 角色 | 身份 |
|---|---|---|
| `prvsiyan/kaggriculture-frontier-the-moon-counts-melons` | 0909 单文件包装实验室 | 13 盘家族 `packaging`；货架已有 09-09 行 |
| `destbreso/x-ray-your-agent` | 分析 | 见上；不当 `family_id` 成员 |
| `destbreso/can-i-clone-you-from-your-dna` | 分析 | DNA/前缀；不当成员 |
| `ashok205/top10-replay-dataset-archive` | 数据集维护 | 不当成员 |
| `yhay81/when-do-daily-top-episodes-see-your-agent` | 分析 | 匹配时滞 |
| `busyaprime/what-actually-wins-on-the-kaggriculture-ladder` | 分析 | 回放读榜 |
| `busyaprime/kaggriculture-five-days-of-the-ladder` | 叙事/观察 | 未当家族键 |
| `dariushafshar/18-144-episodes-local-win-rate-ranks-backwards` | 评测 | 本地池胜率与公开分可以反向，这点仍有用。**统计代码不能照搬**：同一种子的双座位被当成独立样本；现金平局记成非胜、与输同值。「参数不可达」若只比终局余额，证据不足 |
| `dariushafshar/same-file-9-days-apart-1839-vs-1238` | 评测 | 同文件隔 9 天分数变 |
| `dariushafshar/rating-decay-near-the-medal-line-80-pts-day` | 评测 | 奖牌线附近衰减 |
| `zhincez/replaying-someone-elses-tape-gets-you-88-percent` | 分析 | **站不住。** 把两份回放的现金恢复比例直接乘公开评级，既无转换模型也无胜负分布。不能当作复制策略的普遍上限，更不能关闭自研动作表 |
| `zhincez/ten-ppo-runs-one-fake-win-zero-real-ones` | 分析 | PPO 失败叙事 |
| `hesoponyo/pure-rl-agent-bc-ppo-self-play` | 方法资产 | **BC/PPO/self-play 烧录范式。** 捕获的提交源码包含压缩权重、纯 Python Transformer 推理、合法动作 mask、动作解码和 `PASS` fallback；训练曲线、对手池、最终增益及闭环强度未由该捕获单独证明。 |
| `zhincez/the-market-half-is-worth-zero-on-its-own` | 分析 | 市场半边单独为 0 |
| `rogerrogerroger3r/the-best-player-s-tape-is-not-the-best-tape` | 分析 | 只证明**特定移植实验**：同一 C++ 执行器、单一基准下 16 条高分带 14/16 为负。不能单独归因「原作者更动态」；执行器不兼容、起始状态和样本选择都未排除。不关闭自研盘方向 |
| `rogerrogerroger3r/test-a-public-agent-before-you-spend-a-slot` | 评测短文 | 槽位前试公开包 |
| `starkhushi/kaggriculture-6-engine-traps-each-one-measured` | 引擎陷阱 | 不当成员 |
| `az05192000gmailcom/kaggriculture-from-orders-to-actual-trades` | 订单≠成交 | 映射 ledger |
| `adilshamim8/kaggriculture-101` | 教程 | 不当成员 |
| `yhay81/shop-router-0909` | 生产底盘 | 本次拉取 notebook 哈希相同 `a36029e34448…` |
| `yhay81/shop-router-0908` / `navazshfathi/shop-router-0908` / `nusrati/2715-6` | 0908 马甲 | 货架 0908 行；不是 13 盘家族 |
| `aurax7/kaggriculture-reactive-router` | 4 盘 shopforge overlay | 已在 `tape-shopforge-yarn144-egg648` |
| `aurax7/kaggriculture-shop-router-reactive-v2` | 0909 马甲 | 货架 0909 `aliases` |
| `dmitriigluzdov/kaggriculture-7-turn-rescue-historical-lb-2800` | 13 盘 + 终局 7 步搜索 | 已入 13 盘家族 `terminal_search` |
| `flexonafft/kaggriculture-most-powerfull-route` | seven-turn 马甲 | 货架 alias |
| `ahmedberatozer/notebookfea7d71a35` / `notebook07b5f4563e` / `notebook5d4a0f4e5c` | v27 / v25 / v31 | 货架 Ahmed 行；v31 标题含生产优先，未并进 13 盘 |
| `ahmedberatozer/notebook22beb6025a` | 拉失败 | 403 Forbidden |
| `evgendvorkin/kaggriculture` | 近克隆 v27 | 货架 alias |
| `mzcao7/kaggriculture-forkable-baseline-paired-tests` | 可叉基线 | 货架已有 |
| `tokenjunkielabs/tokenjunkielabs-farm-manager` | TITAN 包装 | 2 格，未当新家族 |
| `dmitriigluzdov/kaggriculture-cow-placement-historical-lb-2531` | 历史 overlay | 09-09 `not_loadable` |
| `dmitriigluzdov/kaggriculture-what-we-learned` / `kc-last-mile-harvest-planner-historical-lb-2409` | Gluzdov 实验叙事 | 未并家 |
| `ayeshasummaiyya/fields-of-fortune-strategic-farming-agent` | 自写 agent | 未并家 |
| `nagatakengo/kaggriculture` | V6.1 `%%writefile main.py` | 未并家 |
| `salemali7/kaggriculture-2900` | HarvestForge-X | 从三条公开轨迹多数表决；目标 8 牛 4 羊，与 0909 开局不同；本地自称 60/60，未当机制证明、未并进 13 盘 |
| `muelsyse111/kaggriculture-exp20260908-01-funding-audit` | 已拒绝的资金触发实验 | 不当生产 |

0909 的 `PASS_FOR_ISOLATED_COPY` 不覆盖 seven-turn、tetsutani 终局搜索、Reyhan overlay、Two Coins、Soil 畜牧层、Economic Policy 经济 overlay。开源 `actions.json` 仍不得当训练集。

#### 身份哈希摘要（本批）

| 键 | 值 |
|---|---|
| 0909 13 条规范化磁带 | `oss-families.json` `tape-shoprouter-first2shops144-plan648-13` |
| 与 4 盘 shopforge 共享的那一条 | `291af96e4f62…`（不并家） |
| Two Coins / tetsutani / crystalbaby `actions.json` 文件 | `17d503f2fd20d59f…` |
| 生产夹具 `actions.json` 文件 | `978925b8f2e14963…`（`json.loads` 仍可相等） |
| x-ray 相对 2026-09-06 | `fcab9f5bf5…` → `846156b91b90…` |

#### 2026-09-11 源码核验（追加，不覆盖拉取 provenance）

核验对象是 2026-09-10T15:30Z 的四份点名本，以及 15:55–15:59Z 其余热门本。静态源码与附图已核验；作者内嵌实验数字未独立复跑；动画因 notebook 无运行输出未验证。

**同盘库不能推出同策略。** 四份 `actions.json` 内容相同，但 Economic Policy v2 热路径是经济 overlay，Market-Smart / Seven-Turn 有在线终局搜索，Dynamic Route 才是薄修补。没有公开的整季盘库搜索流程。次数上限（256）不等于已证明符合 1 秒预算。

**Economic Policy 作者记录（未复跑）** 比标题有用。同次采集 `late_summary.json` 的 fresh **72** 局：新旧都是 **60 胜 12 负、零胜负翻转**，平均现金差改善约 **921**。发现样本有改善，但 fresh 提醒：赚得更多尚未转化成更多胜利。采用仍看逐局胜负及其跨对手稳定性。

**引擎：同种子不保证同商店。** pin `kaggle-environments==1.32.7` 的 `_end_of_day` 先对两边空地 `_spawn_weeds`（每个 `None` 格消耗一次 `rng.random()`），再用**同一随机流**抽商店。策略改变空地数量，可能改变后续商店。配对种子仍有价值，分析必须记录实际 `town.unlocked_shops`，不能默认两名选手经历同一商店世界。Field Worlds「商店与谁参赛无关」不成立。

自研方向因此具体化为：从明确的失败机制出发，离线生成自己的经济计划和可执行日程（资金、库存、单位位置、雇工、未完成任务都要接得上），再用独立对手检验新增胜利。现金、空闲劳动、损耗用于诊断；是否采用仍由真实逐局 W/D/L 决定。新增路线应回答「哪类公开条件下现有经济安排反复造成可挽回的失败」，而不是把 49 个默认世界都补成新表。磁带 OOD 分层在 `tools/tape_ood.py`：执行错位、实际商店世界、考官标签分开记；plan 0 不是 unknown；族谱不做覆盖率。`CARD-OFFLINE-TAPE-FACTORY` Stage 0 为 `DECIDED_ACCEPT_FOUNDATION`（录回放）；Stage 1 beam 未授权。开源磁带仍不得当训练集。

#### 2026-09-14 公开核复扫（追加，不覆盖上文）

拉取命令与 notebook 哈希见 `replay_catalog/references/oss-captures-2026-09-14.json`（`captured_at` **2026-09-14T03:20:47Z**）。未执行 notebook 单元。页面热度不是实力。
Aurax v5 的独立捕获、哈希与 family 去重记录见
`replay_catalog/references/oss-captures-2026-09-14-v5.json`
（`captured_at` **2026-09-14T11:42:56.822083+00:00**）；同样未执行 notebook 单元。

| 来源 | 静态结论 | 家族 |
|---|---|---|
| `ahmedberatozer/kaggriculture-v41-review-candidate` | v39 底盘 + Rayk 资金化原子开局（`_r124/_r127/_r128`）。13 盘与 0909 逐条哈希相同。作者文称对 v39/v40 各 128/128，精英回放门失败；本仓 seed 0 双座位草图 V41 胜过 aurax7 v4 与 0913，`UNREGISTERED_POSTHOC` | `tape-shoprouter-first2shops144-plan648-13` `repair` |
| `ahmedberatozer/kaggriculture-v39-ready-before-the-rush` | 13 盘 + 修补 SETTINGS + r42 开局买麦改写。`main.py` 与 Guru v53 / Renji best-agent 逐字节相同 | 同上 |
| `aurax7/kaggriculture-shop-router-reactive-v4` | 同一 13 盘 payload，不同 `main.py`。已隔离上传 `56207479` | 同上 |
| `aurax7/kaggriculture-shop-router-reactive-v5` | v4 的直接后继；capture 已按 `oss-families.json` 去重到同一 13 盘 payload。静态新增资金化开局、care horizon、wheat reserve、输入保护和动物存活保护。seed-0 PASS 为 `DONE` / `204781.0`，仅作身份探针 | 同上 `repair` |
| `ahmedberatozer/kaggriculture-v40` | 本拍 pull `403`；公开列表无此 slug。仅存本仓隔离上传 `56207467` | 未再解码 |
| `yhay81/shop-router-0913` | **新盘库**：29 条 719 步磁带、64 个前两店世界、步 648 固定 plan 1。作者写明无修补/销售/终局。与 0909 的 13 盘零重叠 | `tape-shoprouter-0913-first2shops144-plan648-29` `none` |
| `guruprasaathas111/kaggriculture-master-engine-v53e01d74d8f` / `renjistarfall/kaggriculture-best-agent` | v39 克隆 | 13 盘 `clone` |
| `reyhanksatria/kaggriculture-dynamic-route-agent` | 同 slug 2026-09-14 重跑已变成 V41 头克隆（notebook `461a60ba…`），不是 09-10 的 0909 修补成员 `e979309f…` | 保留两条捕获，不并成一个身份 |
| `xuantianfengwu/kaggriculture-adaptive-land-allocator` | 自写 2/3/4 地分配，非磁带家族 | 未并家 |
| `degnonguidi/kaggriculture-utils-v1` | 评测/梯子工具，热度第一 | 不当成员 |
| `alperen5252525/kaggriculture-metacounter-r1` | 分析 | 不当成员 |
| `nathanjacob/no-cow-left-behind-v40-autopsy-fix` | v40 公开败局法医（日 1 死牛）；分析 | 不当成员 |

本拍曾把 **Aurax v5** 列为后续候选、V41 列为资金化开局参考；这是 2026-09-14 的历史选择，不是当前优先级。两者的 seed-0 探针都不能替代跨考官闭环。0913 是作者换盘库，不是更强 overlay。当时 V41 已作为隔离包上传为 `56227059`，v5 尚未上传。0909 的 `PASS_FOR_ISOLATED_COPY` 不覆盖 V41、v4、v5、0913。

### 计划库结构审计（2026-09-15 追加，不覆盖上文；本小节已于同日更正）

来源与重建方法：对**已登记捕获**的 `main.py` 解码后统计——
`json.loads(zlib.decompress(base64.b85decode(<载荷字符串>)))`（**注意是 b85，不是 base64**）。
只读本地已提取源码，不下载、不执行 notebook、不跑对局、不改生产；不另存审计脚本。

**一、谱系与表示法**

| 谱系 | `_DATA` 键 | 含义 |
|---|---|---|
| `…-plan648-13`（Ahmed/aurax 系） | `base`, `patches` | `base` 719 步 + **`patches=12`** ⇒ 1 底带 + 12 补丁 = 13 个 plan，与 family 名后缀一致（V39 / V41 / aurax_v5 均 12） |
| `…-plan648-29`（yhay 系） | `tapes`, `routes` | 29 盘显式 719 步磁带 + 64 格路由，与前文记载一致 |
| `ahmedberatozer/kaggriculture-v42-*` | `actions`, `routes`, `shops` | 稀疏表示：`routes` = **动作索引序列**、`actions` = **动作池**、`shops` = **路线映射**（`actions=3982`、`routes=41`、`shops=64`）。**解码方式就在该包源码自身的读取段，无需另造框架** |

**二、路由覆盖分布（0913：64 格 → 27 个 plan）**

- `plan 5` 覆盖 **21/64 格（33%）**；`plan 26`/`plan 7` 各 5；`plan 3` 3；6 个 plan 各 2；**16 个 plan 各只覆盖 1 格**；
  tape id `0`/`1` 未被任何格引用（回退默认 + 步 648 终局 = `plan 1`，与前文一致）。
- **读法（已更正）**：这是**研究线索，不是次优证明**。"一个 plan 服务 21 个世界"不代表它在其中某些世界必然较差；
  "单世界 plan"也不等于小样本过拟合。**必须先测量可行替代方案的收益**才能下结论。

**三、分叉剖面（29 盘 × 719 步）**

- 全部 plan 动作**完全一致**的 step 仅 **145/719（20.2%）**；相对 `tape 0` 首差中位 **step 0**、末差中位 **step 647**；
  **28/28 盘在 step 432（day 18）之后仍不同**；但任一步只有 **2–4** 种不同动作。
- **读法（已更正）**：计划库是"窄分叉"（共享大部分结构，差异散布全程），晚期确有分化。
  但这**不能**用来推断"晚期守卫类改动效果小"——那类判读要按**干预实际生效位置**设计测量（见"五"）。

**四、架构表述更正（同日，逐条对源码复核）**

前稿"交付代码完全开环""没有 DP/RL/数值库"属**过度概括**，更正为：

- **V43（`capture-o62mymwp`）存在有界局部规划**：`_r51_input_path` 中 `beam=[…]` + `for depth in range(8)`
  即 **beam 搜索（深度上限 8）**；`_r148_seed_prefund` 模拟单位动作以判断下一步种植资金需求；
  另有按实际市场/库存/农场状态修正动作的修补层。
- 准确结构：**预计算计划库 + 商店路由 + 状态修补 + 局部有界规划**。
- **关键词检索不足以判断算法**：`grep` 不到 `beam`/`policy` 等词**不能**推出"没有搜索/规划"；
  同理**不能**由"没有 RL 关键词"推断作者是否用离线 RL/DP 生成磁带——**生成方法仍未知**。

**五、R95 配对位移的数值更正（同日）**

前稿引用的 `sign_test_two_sided_p=0.03125` 与 `Δ+22/+8/+19` **单位错误**：

- **独立单位是 seed**（6 格 = 3 seed × 2 座位）。按 seed 聚类：**改善 3 / 不变 5 / 退化 0（n=8）**，
  双侧符号检验 **p = 0.25**。
- `Δ+22/+8/+19` 是**我方现金增量**；三个 seed 的**真实胜负差 Δ = +13 / +3 / +11**（对手现金同样在变）。
- 结论校正为：**方向一致的小幅胜负改善**；**不足以晋级的原因是样本少、事后发现、泛化未验证**，
  而非"只赚了万分之一"——比赛按胜负计分，**稳定打破同族平局可能有价值**。
- 更该修的是方法论：**注册假说的干预位置与实际生效位置未对齐**。`_r95_replenish` 自身硬门限于
  **day 10–11**（`if not 10<=step//24<=11: return action`），故"必须改变 day 18+ 动作"这一入口
  **跑批前就可知不匹配**。早期干预完全可以改善晚期经济，此时应测**它怎样改变后续库存、产出与现金**。

**六、未做（不得据此下结论）**

- 未按真实世界频率给 64 格加权（需读回放样本 step 144 的 `town.unlocked_shops`）；
- 未对 V42 稀疏表示做逐路线还原；
- 未做任何拼接、消融、闭环或上传。

### 2026-09-15 late refresh：三锚增量定位

本轮来源索引为
`replay_catalog/references/oss-captures-2026-09-15-late.json`，
捕获时间、精确 pull 命令、来源和源码哈希以该索引为准。检索使用了
`--competition kaggriculture --search kaggriculture`；notebook 单元未执行。
14 个来源中，静态提取后 5 个产生 agent 结果，但其中
`market-smart-recovery` 与 `sunil v6` 只有与 V43 同组的 seed-0 行为指纹，
不足以建立 `CLONE_OF`；`pipe-5-terminal-boost` 的提取源码在第 696 行
语法错误，保留为 `INVALID_SOURCE`，没有人工修复或执行。

| 来源 | 静态结构观察 | 机制账本归类 | 三锚结果 | 处理 |
|---|---|---|---|---|
| `alperen5252525/market-momentum-farming-kaggriculture` | 压缩路线库、多级商店前缀路由、terminal sweep | `action_sequence` | high `0W/16L`；middle `0W/16L`；weak `2W/14L`；`BELOW_WEAK_ANCHOR` | 不进入缝合队列 |
| `ayeshasummaiyya/fields-of-fortune-strategic-farming-agent` | 状态驱动目标分配、每日物流规划、动态市场订单 | `state_function`；尚不可消融 | high/middle/weak 均 `0W/16L`；`BELOW_WEAK_ANCHOR` | 不进入缝合队列 |

三锚使用 seeds `5356–5363`、双座位；每个候选 48 局，合计 96 局，
0 crash，所有局 `DONE`。锚集是 high=`ahmed_v42`、
middle=`lynn_v4`、weak=`shop0913`。每个候选均在面板中出现负局，
所以结果是 `RESOLVED`，不是由于饱和闸门而无法分辨。这里的
`BELOW_WEAK_ANCHOR` 是当前锚集中的定位，不是对公开排行榜的永久断言；
也不等于对其方法机制的因果否定。

本轮结论遵循 `Observation -> Assumption -> falsifiable prediction ->
Solution -> controlled result -> Conclusion`：静态结构只生成待测候选，
三锚结果没有显示它们值得进入确认段，因此本卡停止，不上传、不做完整
天梯、不做机制拼接。机器可读机制行、血缘节点和证据路径见
`replay_catalog/references/oss-mechanism-inventory.json`；人类可读的
解释不替代该账本的 provenance 字段。

## 2026-09-24 全量天梯（12 批 × 2 seeds）：先审计数据，再读强度

**这次跑的规模**：12 批把分组的 120 个槽位（按内容去重后 113 个身份）两两对打，seed 带 `6408-6409`、
双座位、`12` workers。但**报告的图不是"12 批 × 2 seeds"**：缓存里还留着更早一次战役的配对，
实测 **61% 的有效局来自旧带**（`1650400-1650407`：6,750 局 / 3,257 簇；新带 4,318 局 / 2,042 簇），
且 9 个非 hub 节点的度数达 31–82（例：`e6c88449d546` 的 82 个对手里同批仅 9、**跨批 68**）。
合计 **11,068 局有效 / 1,514 对 / 113 个节点 / 5,299 个簇**（簇 = 一对 × 一个 seed，两座位取均值，即座位公平口径）。
机器可读结果 `replay_catalog/references/oss-ladder-2026-09-24-full-panel-2seed.json`，
方法注册表 `oss-methods-registry-2026-09-24.json`（119 个方法，106 个有 720 步证据）。
**⚠️ 该报告文件名里的 `-2seed` 与实际口径不符，引用时须以此段的波段数字为准。**

**这一轮先修了三个会让结果不可信的问题，再解读分数**：

1. **OOM 行被当成"已打完"**。`one()` 会把失败也落盘，而 `cmd_allpairs` 只看"缓存文件是否存在"
   判断要不要跑，于是 `MemoryError` 在后续每次运行里都伪装成已完成。24 workers 时机器
   （15.7 GB）只剩 1.8 GB 可用，批 7–9 整批崩溃、批 1 有 22 行 OOM，全库共 **260 行**。
   处置：降到 12 workers，把可重试行移出缓存（`.workbuddy/_oom_resume.py`，隔离目录
   `ladder_quarantine_retryable/`），再补跑。**不修这个，面板会被静默截断且不报错。**
2. **退役锚点又变成重复节点**。`node_identity` 只查 `ANCHORS`，而 `pipe16` 已 retired ⇒ 它退回成
   字面名字，于是 `pipe16` 与逐字节相同的载荷 `827ddf2997fa` 在同一份报告里算成两个选手。
   改为也查 `ALL_ANCHORS`；节点 114 → 113。**退役应该停止"被跑"，不该停止"被识别"。**
3. **多文件包被压成单文件**。`35b87db520d1` 是 top-2 参考包（`crystalbaby/god-s-mode-hacked-stores`）
   的 370 字节 shim，真身在 `base_agent.py` 与 `shop_overlay.py`；盘上的"目录版"只搬了 2 个文件。
   从源目录补齐 6 个文件后该包 52 局全部有数据。（`payloads/0daff10fde40/` 同样不完整，但它不在分组里。）

**已知的确定性缺口（不是噪声，是本轮放弃的）**：`eff2b7d671e3` 是原作者的绘图 notebook 单元、
`4aa771451850` 缺 `mirror_plan`（全盘无该模块）⇒ 两者已从分组摘除；`60161fe85f8e` 只有在特定局面
才会 exec 出错（14 个对手里 2 局），留 2 局缺口；`d93baf1ffb6d` 对局中途崩溃（36 个簇带 `bad` 状态）；
`a1b420143cf7` 是 9 KB 空壳，跑完但现金 84，产生"合法但无意义"的行，**应视为非 agent 并剔除**。

**结果**：

- 图 `nodes=113, edges=1,514, density=0.2393, median_opponents=20` ⇒ 工具自己判
  `INSUFFICIENT_GRAPH_DENSITY_NOT_A_RANKING`（阈值 0.25）。**这不是排名。**
- 工具报告的 BT 列**不可直接用**：榜首 106.5、第二名 1.35 —— 30 个节点"要么全赢要么全输"，
  无先验的 MM 拟合在这些人身上发散。加 0.5 伪计数后拟合才有限。
- 平滑后：`pipe18` 第 8、`v53` 第 29、`v45` 第 62（共 113）。榜首块是
  `nihilisticneuralnet/kaggriculture-population-robust-economy@98df1455ad92`、`80b97ae30c0f`、
  `harveyel/kaggriculture-v15-market-stack@d6565929be52`、`goodpjw2008/melon-threshold-squeeze@a46d3f67db60`、
  `haideptry/the-2965-master-hybrid-engine@661d35ff8512`；末位块是
  `datascikhan/farmpilot-ai`、`datascikhan/cropsense`、`xuantianfengwu/terminal-logistics`、
  `capacity-release`、`adaptive-land-allocator-r10`。
- **两条独立统计互相印证**（这是本轮唯一敢下的结论）：逐对边际差额说 v45 领先
  `farmpilot-ai` 146k、`cropsense` 132k，而这两家在 BT 里正是末两名；领先 v45 的
  `d6565929be52`/`pipe18`/`661d35ff8512` 正是 BT 第 3/8/5 名。方向一致，符号不再可疑。

**必须一起读的边界**：① 每对的簇数不齐（2 / 4 / 8 / 10）——所有对都有新带 2 个 seed，
另有相当一部分带旧带（`1650400+`）的 2–8 个 seed，所以"按簇计权"与"按对计权"会给出不同均值
（胜负方向一致时数值仍可能差一个量级）。② 分组是"每批 10 个候选共打 5 个 hub"，
叶子之间只在同批内相遇 ⇒ **叶子的分数与其所在批的平均强度混淆**，这正是密度闸门不过的原因。
③ 边际差额不跨对手可加（工具自带 caveat）。④ **98.0% 的簇非零**（5,299 里仅 136 个零差额）、非零中位 4,820
⇒ 面板有分辨力，问题不在分辨率，在**图的形状与证据来源混杂**。

## 2026-09-25 环形跨批补齐后：门禁首次通过，第一名与被提交包对上

**补齐**：12 座环形桥（相邻两批全交叉），4,400 局、0 errors。把两个视图都推过工具自己的门禁：

| 视图 | 节点 | 边 | 密度 | 中位对手数 | 判定 |
|---|---|---|---|---|---|
| 全波段 | 112 → 118 | 2,395 | 0.2405 → **0.3853** | 37 | **USABLE** |
| 新带 6408-6409 | 112 | 1,989 | 0.2016 → **0.3200** | 32 | **USABLE** |

⇒ **本轮设计自身就能过闸**，旧波段（那 61%）从"支柱"降为"稳健性对照"；分离选手 7 → 4。
机器可读：`oss-ladder-2026-09-25-all-bands.json`（此前那份 `...-full-panel-2seed.json` 文件名与实际口径不符，
已改名为 `...-SUPERSEDED.json`）。

**第一名：`haideptry/the-shepherds-ledger-herd-safe-sovereign@80b97ae30c0f`** —— 新带 29 个对手
**53 胜 5 负 0 平**、平均差额 +4,663；全带 43 个对手 114 簇、**108 胜 6 负**、+6,469。
**（这段先前写的"29 个对手、56W/2D/0L、平均差额 +5,064"是第 2 名 `98df1455ad92` 的战绩**，在 09-25
那次第 1／第 2 互换中被抄到了换名的节点上；同段"对三个锚点全胜（v45 +4,653 / v53 +2,223 / pipe18 +756）"
三个数在任何一份落盘视图里都不存在——实测全带是 v45 +4,817、v53 +2,196、pipe18 **+982 且 9 胜 1 负**，
新带是 +3,098 / +1,849 / +278。）
**边界（这台面板的分辨率地板实测 ≈500 金币）**：把缓存自带的两个独立波段当作 split-half，逐对比"谁赢"的
符号——差额 250–500 金币那一段同意率 **53%**（等于猜），<250 是 62%，**≥500 是 100%（753 对）**。
第一名头顶的边全在地板以下：对 #2 **−386**、对 #3 **−386**、对 #4 **+10**、对 #8 −110
⇒ **"第一 vs 第二 vs 第四"三者互相不可判定**（原文只说了前两家）。可以引用的是：
**可分辨（≥地板）的 32 条边 32 胜 0 负**，删掉全部不可分辨的边重拟合仍是第 1。
另：第 2 名与第 3 名 `d6565929be52` 经实测是**同一个行为**（4/4 局现金差精确为 0，38 个共同对手 100% 同向），
按行为折叠后第一名对它们的两败＝一败记两次。仪器与榜单更正在 `exp/win/oss-ladder-behaviour-collapse`。

**★ 与线上槽位对上**：该包**已于 2026-09-24 00:20 UTC（北京 08:20）提交**，
提交 ID `56506970`（`sub-nb1-shepherds-ledger-isolated.tar.gz`，COMPLETE，publicScore **2172.7**）；
同一动作提交的第 4 名 `haideptry/the-2965-master-hybrid-engine@661d35ff8512` 为 `56506987`（**2162.0**）。
两者归档里的 `main.py` 与天梯载荷**逐字节相同**（sha256 前缀 `80b97ae30c0f` / `661d35ff8512`）。
⇒ 天梯（全 118 包两两对打）独立地把这两个已经提交的包排到 **#1 与 #4**，与先前的人工选择一致。

**增量更新协议（后向兼容）**：身份＝内容哈希 + 行为指纹（新到 8 个真 agent 里 **2 个行为重复 ⇒ 0 局成本**）；
放置＝只打冻结锚核 13 个 = **52 局/节点，成本与面板规模解耦**；兼容＝`report --drift-from` 实测
**112 个旧选手最大名次变化 7、中位 3，且大移动者全是"插入 6 个节点"的机械位移** ⇒ 本增量对旧榜基本无损；
时序＝每轮增量用**使用前登记**的新 seed 带，让"哪一轮进来"可从对局 seed 带读出。纪律见
`.workbuddy/ladder_config.json` 的 `incremental_update_protocol`，命令见 `memory/OPERATIONS.md §12`。

**本轮修掉的三个真缺陷**（都会静默失真）：① OOM 行被当成"已完成"（260 行，批 7–9 整批崩）；
② 退役锚点 `pipe16` 与逐字节相同的载荷算成两个选手（114 → 113 节点）；③ **已抽取但无登记行的包拿不到出处**
（39 行回填，含第一名；且 `owner__slug` 形态没被拆开，全部落到 `unresolved/`）。



---

## 2026-09-30 操作者点名八个仓库的入库登记（第 29 条：按「作者＋版本」，身份＝内容哈希）

抓取时刻 2026-09-30T03:1xZ（UTC）。克隆位置 `D:/project/kaggriculture/.research/oss_arrivals_20260930/<owner>_<slug>/`，
**含全部分支**（`git branch -r` 逐条枚举，不是只读默认分支）。
查重＝对每个 `.py` 取 `sha256[:12]` 与自家 345 个已持载荷（`.research/oss_reproduce_20260921/payloads/`）求交，
**171 个入口形状的身份里 0 个已持**；再对 ladder 缓存逐哈希 `ls | grep`，**0 命中** ⇒ 全部是真新品。
入口一律按"最后一个顶层可调用对象"取（第 30 条），不按 `def agent` 找。

| 仓库（owner/slug） | 分支 | 版本（HEAD） | 提交时刻 | 这个仓库是什么 | 我方入库的可加载字节（入口＝末位可调用） |
|---|---|---|---|---|---|
| `Hidenori24/Kaggle_kaggriculture` | 40 条含 `baseline/score-1263/1503/1882/2161`、`submission`、`claude/*`、`codex/*` | `344107d`（main） | 2026-08-20 | 工程化最重的一个：`src/kaggriculture_agent/` 41 个策略模块、CI 提交流水线、按分数命名的基线分支 | `8f895bc539af` replay_policy（入口 `_kaggle_submission_entrypoint`）、`ab538cf523b6` frontier_strategy（`agent`） |
| `gytdrop/KaggricultureAgent` | main | `f0127de` | 2026-08-13 | 自述"ELO focused"的多版本启发式，带 `build_submission.py`/`eval_seeds.py` | `76de10fab2f8` heuristic_policy、`909873f3000f` policy、`088cb6cab4e7` main.py、`d06705ef1300` heuristic_v7、`9b65b0035531` heuristic_v5_submitted、`0db73a3b9d9d` Phase2_v1、`f32555db6765` downloads/anotherversion/heuristic（入口均 `agent`） |
| `bravefe/Kaggriculture` | main、`pai`、`pai_rl_agent` | `3a38e9c` | 2026-08-17 | RL 笔记本＋`observation/`＋示例提交包 | `78318d747dcd` submission_example2（入口 `melon_maxxer`） |
| `GrigoriiIurev/Kaggriculture` | main | `62b05dc` | 2026-08-26 | 教师数据集/回放仓库/league 评估的 RL 管线，无根级 main.py | 无可整包加载入口（`src/kaggriculture/agent.py` 是工厂 `build_production_agent`，`get_last_callable` 直接拒绝） |
| `debmalyaroy/kaggriculture-simulation` | main | `953ac86` | 2026-09-24 | **模拟器**（src-python＋src-rust），HEAD 提交正是"按官方 runner 取末位可调用当入口" | 无提交型 agent；`kaggsim/policies.py make_policy` 是模拟侧策略库 |
| `destbreso/kaggriculture-cppsim` | main | `f0084b9` | 2026-09-14 | **C++ 模拟器**，注释按"哪个动作没被引擎执行"记账 | 无提交型 agent |
| `diffmap/kaggicultureRL` | `refactor-policy-modes` | `ef8bb3a` | 2026-08-19 | RL＋rust 环境，`src/kag/engine/parity.py` 做引擎对齐 | 无根级提交入口 |
| `rooklift/krobus` | main、两条 codex | `21a368e` | 2026-08-15 | **不是本赛的 agent**：JS 回放查看器（`main.js`/`renderer.html`），"Update for 1.32.7" 指 kaggle_environments 版本 | 无（已排除，不占槽不占簇） |

**测量状态**：`gytdrop` 七支＋`bravefe` 一支＋`Hidenori24` 一支已在带次 **38000-38023** 对 `36812d632b18`（v9-3）
过第 1(a) 条闸门（九条全 `GATE OPEN`、`cache rows 0`）后跑候选筛选，逐边结果与判定写在
`docs/RESEARCH.md` §4.82；**没写在这里的边不许引用**。

**这条线最值钱的一格（同一仓库里翻到的、按内容哈希确认我方没有的字节）**：
`Hidenori24@baseline/score-2161:src/kaggriculture_agent/_vendor/public_v11_main.py.txt`
＝ `868e095cc2c4`（327,813 B，539 行，入口按末位可调用取＝`agent`），文件第一行自称
**"Fixed public Subin An policy from episode 89945750, seat 1"** ⇒ 它是**一整条第三方真实赛季的逐拍动作磁带**
（`TRACE_ACTIONS` 720 步），不是策略代码。我方 345 个已持载荷里 **0 个匹配**，ladder 缓存 **0 命中**，
第 1(a) 条闸门 `GATE OPEN`。它已经作为第 10 个字节进本轮候选筛选（带次 38000-38023 对 `36812d632b18`）。

| `arsgorynich/herd-safe-v3` | `4f8637a3e333` | Kaggle kernel（榜上第 333／2260.2，读数 2026-09-30T03:4xZ） | **已整包打包为可上传候选**：`dist/candidate-herdsafe-v3-4f8637a3e333.tar.gz`（616.9 KiB，1 成员，入口 `herdsafe_forecast_agent/2`，冒烟 ok，行为指纹 `fingerprint_v1:8ff1f8d230d96523:93c8f446551f1742` 对 CRLF/LF 两版一致），`submission_guard.py` 判 `allowed:true`；三条边：+758.8/簇 vs 在槽 e9f4、+37.3 vs valve-off（未分辨）、−968 对它输给 v9-3（3W/21L）| `RESEARCH §4.90` |

## 2026-09-30 冻结后作者仍在更新的 notebook 挖出的整包入库（第 29 条：按「作者＋版本」，身份＝内容哈希）

抓取与登记时刻：2026-09-30T05:5xZ。列举证据 `git show main:.scratch/kernel_moves_20260930.json`（工作区外，
本次登记以本表为准）；判定证据 `docs/RESEARCH.md` 4.92。**去重规则本轮升级**：哈希相同＝同一字节；
**行为相同＝同一对象**（同一对手、同一种子、同座位下 cash 数组逐位相同即判同一对象，不再单独成行）。

| 作者／版本 | 内容哈希 | 来源 notebook 与重跑时刻（票数） | 字节／入口（按末位可调用取） | 行为去重判定 | 测量状态 |
| --- | --- | --- | --- | --- | --- |
| `flexonafft/kaggriculture-multi-route-farming-agent` ＝ `guruprasaathas111/game-theoretic-master-discrete-optimization`（两位作者同一份字节） | `03165654e70b` | 120 票（09-29 重跑）／33 票（09-29 重跑） | 1,148,715 B／9,263 行／`step1010_step1009_fixed_point_agent` | 与 `63dde9e4f73e` **128/128 行 cash 逐位相同**⇒ 同一行为体；step1010 相对 step1009 惰性 | **对 v9-3 64 簇 −529.0/簇（v9-3 负）**，带次 38564-38627；复现与第二边进行中 |
| `haideptry/the-2965-master-hybrid-engine` | `63dde9e4f73e` | 72 票（09-28 重跑） | 1,196,118 B／10,137 行／`step1009_step1008_fortyfirst_final_fixedsell_closure_agent` | 与上一行同一行为体，登记合并、不重复计为两个候选 | 同上（同一对象的第二个字节名） |
| `dmitriigluzdov/kaggriculture-more-wheat-smarter-sales` | `7ac1a2545ea2` | 37 票（09-22 重跑） | 1,040,401 B／7,035 行／`rescue_agent` | 与 `d5a192fac67f` 128/128 行相同；且 margin 与基座 `80b97ae30c0f` 的 +946.5/簇 相容 ⇒ **基座那一族**，非新候选 | 对 v9-3 64 簇 +930.8（v9-3 胜），带次 38500-38563 |
| `arsgorynich/kaggriculture-v40-challenger` | `d5a192fac67f` | 10 票（09-23 重跑） | 1,043,090 B／7,088 行／`agent` | 与上一行同一行为体（`_MWB` 空闲步建栏执行器在这 128 局里没留下后果） | 对 v9-3 64 簇 +930.8（v9-3 胜） |

**非 agent 的解包结果（登记但不作为可提交件）**：`219fa8e7267d` 27,082 B 入口 `tb_seats`
（georgymamarin/what-2600-farms-do-differently，榜分析脚本）；`389fe2687ac7` 11,918 B 入口 `show_motion`
（tetsutani/demand-preserving-turn-sale-timing）；`b54f638e4e7c` 11,591 B 入口 `validate_archive`
（ashok205/top10-replay-dataset-archive）；`1cf8ee8639a3` 8,009 B 入口 `med`（destbreso/x-ray-your-agent）。

**仪器缺口，按"不许装作扫完"登记**：`leoprovorov/god-s-mode-hacked-stores`（91 票，09-29 重跑）、
`guruprasaathas111/kaggriculture-top-2-master-engine-v4`（80 票，09-27）、`lynnsakurai/farmer-john-and-the-idle-seller`（50 票，09-27）、
`kunaldesale2408/kaggriculture-2026-v1`（25 票，**09-30 仍在重跑**）四份含 b85 载荷但
`tools/kernel_payload_unpack.py` 仍取不出 agent。本轮修好的两种形状之外还有未覆盖形状，尚未定位。

### 2026-09-30 本地 1,082 个 notebook 全量解包入库（作者+版本，按第 29 条回写；0 份胜出）

解包器 `tools/kernel_payload_unpack.py`；去重仪器 `tools/payload_near_duplicate_census.py`（行多重集对称差，行尾与行序不算差）。
产物：`.research/corpus_unpack_20260930/`（157 个不同字节）、`.scratch/near_duplicate_census_20260930.json`。
≥100 kB 的 80 份分类：**27 已持有 / 14 旋钮变体 / 5 近变体 / 12 中等 / 22 DISTINCT**。以下 12 份 DISTINCT 大件全部入库并对 `03165654e70b` 各量了一条 16 簇边，**全部更弱**（`RESEARCH §4.97`）：

| 作者/包（notebook） | sha256[:12] | 行数 | 入口 | margin/簇 vs `03165654e70b` | 判读 |
|---|---|---|---|---|---|
| leoprovorov/god-s-mode-hacked-stores 系 farmer-john-and-the-wheat-sell | `a91efdd0fb1c` | 7,596 | `guarded_agent` | −895.0（2W/14L） | 更弱 |
| haideptry/the-2965-master-hybrid-engine（09-28 重跑，72 票） | `cda529cb6b35` | 7,374 | `kaggle_submission_agent` | −1,107.4（0W/16L） | 更弱 |
| 同上第二入口 | `93831c18a43c` | 7,216 | `_33_knock_agent` | −1,070.4（0W/16L） | 更弱 |
| pipe19-sale-advance-overflow | `111863bd708c` | 7,118 | `agent` | −1,079.5（0W/16L） | 更弱 |
| dmitriigluzdov/more-wheat-smarter-sales（09-22，37 票） | `3ad1863592a8` | 6,957 | `e410_agent` | −714.5（1W/15L） | 更弱 |
| 同上第二入口 | `853d6df99682` | 6,900 | `agent` | −968.2（0W/16L） | 更弱 |
| arsgorynich?/autonomous-ai-farming-agent（09-24，18 票） | `2993cf9241b4` | 6,852 | `_cxd_agent` | −750.5（0W/16L） | 更弱 |
| lynnsakurai/farmer-john-and-the-idle-seller（09-27，50 票） | `1cb133e934e3` | 6,850 | `agent` | −769.6（0W/16L） | 更弱 |
| autonomous-ai-farming-agent 第二入口 | `a701d59e5d53` | 6,759 | `_cxd_agent` | −929.4（0W/16L） | 更弱 |
| pipe15-two-layers | `ce9ec069d8c7` | 6,001 | `agent` | −1,553.9（0W/16L） | 更弱 |
| a-wonderful-life | `caf490d38273` | 5,997 | `agent` | −1,545.9（0W/16L） | 更弱 |
| kaggriculture-yummers | `2f96c7337019` | 5,824 | `agent` | −1,900.8（0W/16L） | 更弱 |

同一轮从他人包里读出的、我们没有的机制名（不是强度证据，是待议清单）：开局护栏 `_ig_guard_opening`/`_gi_guard_opening`、延迟周期门 `_gc_gate_delayed_cycle`/`_gc_repair_opening`、订单垫资与溢出修补 `_r148_atomic`/`_r148_overflow`/`_r148_same_stock`/`_r148_seed_prefund`、按日城镇需求 `_or3_demand_per_day`。其中前三组正面撞上 `RESEARCH §4.62`／`CLOSED_AXES` §四 277／§二 95 三条已判负行。
仍未取到 agent 字节的 notebook（解包器缺口，没装作扫完）：`god-s-mode-hacked-stores`、`top-2-master-engine-v4`、`multi-route-farming-agent`、`game-theoretic-master-discrete-optimization`、`the-2965-master-hybrid-engine` 载荷分支、`x-ray-your-agent`、`what-2600-farms-do-differently`。

## 2026-09-30 第69卡第二段九个 DISTINCT 磁带载体的入库回写（第 29 条：按「作者＋版本」，身份＝内容哈希）

登记时刻 2026-09-30T07:4xZ。对照与统计量同 §4.100：**margin＝到达件−`03165654e70b`，金币／簇，16 簇，带次 38708-38723，镜像双座已平均**；判定证据 `.scratch/stage2_edges_20260930.json`，跑局日志 `.scratch/ladder_card69b_20260930.log`，行数字节取自 `.scratch/near_duplicate_census_20260930b.json`（`read_lines` 计数，含尾部空行）。作者按 `.research/open_source/*.csv` 与 `.scratch/kernel_moves_20260930.json` 的 ref 反查，一个字节对应多个 notebook 时并写（同一对象不重复计为两个候选）。

| 作者／版本（notebook） | 内容哈希 | 行数 | 实际执行的入口 | margin／簇（16 簇） | 判定 |
| --- | --- | --- | --- | --- | --- |
| `blacklions/kaggriculture-v1` | `e4e1b9518b77` | 824 | `agent` | −135,091.3（0W/16L） | 更弱（该件自身现金只有 3,467–25,043，确实开了火但产量极低） |
| `kaitofukami/40-40-early-floor-39-46-top-10-v48-fast-routes` | `dadee25a9840` | 1,222 | `_kaggle_submission_entrypoint` | −30,372.7（0W/16L） | 更弱 |
| `alperen5252525/v62-metabalance-kaggriculture` ＝ 作者未从清单解析的 `market-momentum-farming-kaggriculture`（同一字节） | `5fd73afd3c53` | 120 | `agent` | −18,800.5（0W/16L） | 更弱 |
| `hosen42/kaggriculture-v11-hc1-vs-h5-validation`（＝同作者 `kaggriculture-v11-hc1-full-panel-validation`） | `c05f702b2b97` | 2,768 | `agent` | −6,156.6（1W/15L） | 更弱 |
| `uninhibitedscholar/kaggriculture-beyond-48-order-sequencing`（＝`beyond-48-0-128-128-worlds-with-95-cis`、`2780-...`） | `4757f3f5b28d` | 316 | `agent` | −5,231.5（0W/16L） | 更弱；其旋钮变体 `944aa64c5ae1`（行距 2）跑局前已撤出库 |
| `alperen5252525/kaggriculture-market-rhythm-sale-policy` | `f3be63926716` | 4,135 | `agent` | −4,875.0（1W/15L） | 更弱 |
| `zihengedie/best-version` | `54d028786322` | 173 | `agent` | −4,504.9（1W/15L） | 更弱 |
| `crystalbaby/market-smart-farming-kaggriculture` | `5557204731a1` | 3,446 | **`_mirror_reorder`**（不是 `agent`） | −170,122.9 **不计入判定** | **未量**：32／32 局现金恒为 3,000 ⇒ 执行到两参数助手上、整季空转。它的 `agent`（3436 行，包 `_MIRROR_PARENT` ＋卖单顺序搜索层）从未被跑过，也不许用整包替换的名义去规整入口（第 9 条）。这层"落后 500 金币以内才重排卖单"是本轮唯一看着像机制的东西，状态＝**未量** |
| `tetsutani/adaptive-farming-strategy-for-kaggriculture` | `ee390840db7b` | 130 | `show_farm_motion` | 无边（32／32 行只有 error 键） | **不是 agent**：IPython 动画 cell，`ModuleNotFoundError: No module named 'IPython'`，本不该进 DISTINCT 池 |

**这一轮暴露的入库缺口（写在这里以免下次再犯）**：解包清单 `.scratch/corpus_unpack_20260930.log` 当时给 `5557204731a1` 写的就是 `entry=agent`（按源码最后一个 def 算），而天梯执行的是 `_mirror_reorder`（按 `get_last_callable` 的**名字首次绑定**顺序算）——同一个文件、两处入口推导不一致，且这条不一致在跑局前就躺在日志里没人对齐。 ⇒ 入库声明的入口必须由与天梯同一个函数算出，并加一条"现金必须离开起始值 3,000"的活性检查；本仓已把它写成一次性探针 `.scratch/edge_liveness_scan.py`，常驻化待后续（不是本卡的判定条件）。


## 2026-09-30 第70卡：把藏在 base85＋lzma 压缩块里的公开提交按「作者＋版本」回写（第 29 条）

此前解包器只认明文 `def agent`，于是这两本被登记成"抽不出 agent"（`NO AGENT RECOVERED`）而从未入库。
本表按第 30 条报**实际执行的入口**（不是包里的名字），margin＝到达件−冻结对照 `03165654e70b`，金币／簇，16 簇、镜像双座平均。

| 作者／版本（notebook） | 解出的载荷 | 实际执行的入口 | margin／簇 | 判定 |
| --- | --- | --- | --- | --- |
| `leoprovorov/god-s-mode-hacked-stores`（92 票，09-29 19:05Z 仍在更新） | 整包：`main.py` 358 B＋`base_agent.py` `177d78bdf00a`（860,103 B）＋`shop_overlay.py` `f4a5d2ecae74`＋`shop_predictor.py` `900b30017b3c`＋2 个 html 资产 | `agent` | −1,332.5（0W/16L） | **更弱**（sd 671.3、se 167.8、2se 335.7；p25 −1,798.0／p75 −966.5；负簇 16/16；活臂门已过） |
| 同上包的主体单文件（`base_agent.py`，从未持有过的字节） | `177d78bdf00a` | 顶层末位首次绑定是 helper `_eq_close`，不是 `agent` | 未量 | **跑局前撤出**：按 Kaggle loader 语义单独跑它必落到 helper 上（§4.100 那一类空转），第 9 条不许为它规整入口，所以只测作者本人的整包 |
| `guruprasaathas111/kaggriculture-top-2-master-engine-v4`（80 票） | `main.py`＝`63dde9e4f73e`（1,196,118 B）＋`LICENSE.txt`＋`NOTICE.txt` | `step1009_step1008_fortyfirst_final_fixedsell_closure_agent` | 无边 | **不是新对手**：与 `03165654e70b` 128/128 逐位同现金（§4.92），零局结掉 |

**这一节改了什么、没改什么**：改的是"入库人口"——两件此前根本不在表上的外部产物现在有了作者＋版本＋哈希＋入口，
第 29 条问的"还漏了几个"因此第一次有了可答的形式。没改的是强弱结论：现役最强字节仍是 `03165654e70b`，
它对在槽 `e9f4024bd018` +1,238.8／簇、对 v9-3 +639.2／簇（§4.101，128 簇）。
**覆盖边界**：语料 1,082 本里解包器报 537 本 `NO AGENT RECOVERED`；上面两本证明"报 NO-AGENT"≠"这本没有提交"，
所以"公开语料没有更强字节"目前只覆盖**能解出明文 agent 的那一半**，另一半正按同一 recipes 全扫。

## 2026-09-30 第71卡：从压缩块里解出的 11 份整包按「作者＋版本＋捕获时刻」回写（第 29 条）

登记时刻 2026-09-30T09:4xZ。**身份来源改了**：观察器把部分捕获存在 `objects/<content-id>/` 下、路径里没有作者，
所以本表按 `.research/competition-observer/state.json` 的 item 键 `kernel:<owner>/<slug>:<captured_at>` 反查，
"版本"就是该 kernel 的捕获时刻；反查不到才写 `UNRESOLVED`。margin＝到达件−冻结对照 `03165654e70b`，金币／簇，
16 簇、带次 38740-38755、镜像双座平均。判定细节与原始凭证在 `docs/RESEARCH.md` §4.107。

| 作者／版本（notebook＋捕获时刻） | 载荷 sha256[:12] | 实际执行的入口 | margin／簇 | 判定 |
| --- | --- | --- | --- | --- |
| `haodou092/kaggriculture-harvest-ledger`<br>版本 2026-09-28 02:23 | `531a423a4318` | `step1009_step1008_fortyfirst_final_fixedsell` | +87.0 | 正号，已补两条边＋新带次复现，见下段 |
| `haodou092/kaggriculture-harvest-ledger`<br>版本 2026-09-29 08:26 | `01ee3976f97a` | `gated_fixed_sell_agent` | +0.0 | 与出货字节行为等价，不是 challenger |
| `haodou092/kaggriculture-harvest-ledger`<br>版本 2026-09-28 12:01 | `8cffc452c302` | `v85_fail_closed_interface_agent` | +0.0 | 与出货字节行为等价，不是 challenger |
| `haodou092/kaggriculture-harvest-ledger`<br>版本 version in pull dir name | `bdb821178ca7` | `pet_any_demand_agent` | -16.0 | 未分辨（2se 大于效应，不写成已排除） |
| `haodou092/kaggriculture-harvest-ledger`<br>版本 2026-09-24 02:41 | `37d284d4d4d9` | `_final_sell_block_reorder_entrypoint` | -749.5 | 判负（预登记停止条件命中，不补第二条边） |
| `haodou092/kaggriculture-harvest-ledger`<br>版本 version in pull dir name | `a5c54a28f873` | `agent` | -855.2 | 判负（预登记停止条件命中，不补第二条边） |
| `haodou092/kaggriculture-harvest-ledger`<br>版本 2026-09-23 12:45 | `df06cc9fb345` | `agent` | -855.5 | 判负（预登记停止条件命中，不补第二条边） |
| `haodou092/kaggriculture-harvest-ledger`<br>版本 2026-09-26 12:28 | `b55ff467ed0f` | `_final_sell_block_reorder_entrypoint` | -1005.4 | 判负（预登记停止条件命中，不补第二条边） |
| `leoprovorov/a-song-of-ice-and-fire-fixed-flexible`<br>版本 version in pull dir name | `0a502ea62d10` | `_kaggle_step_safe_agent` | -1290.8 | 判负（预登记停止条件命中，不补第二条边） |
| `leoprovorov/a-song-of-ice-and-fire-fixed-vs-flexible`<br>版本 2026-09-21 13:04 | `853472b44579` | `install_water_repair_local_patch` | -161915.6 | 空转臂，按活臂门排除（这 32 局是浪费） |
| `leoprovorov/a-song-of-ice-and-fire-fixed-flexible`<br>版本 2026-09-28 07:11 | `12ad317ecac6` | `install_water_repair_local_patch` | -161915.6 | 空转臂，按活臂门排除（这 32 局是浪费） |

**人口账（第 29 条问的"还漏了几个"）**：全量补扫（三种编码族 × 三种压缩 × zip/pickle/marshal）在
1085 个 notebook 文件里解出 450 个成员、去重 91 个载荷，其中 76 个在
2026-09-30T00:00Z 之前不在载荷库；本表登记的是已量的 11 件，**未测 65 件**已按
kernel 归并排队（下一卡先按作者去重再派单）。报 `NO AGENT` 的 122 个不同标题里，
22 个其实藏着可读载荷（已入本表人口），其余 100 个换遍全部 recipes 仍解不出——
这是"公开语料没有更强整包"这句话目前的边界，且它不等于"那些 notebook 里没有提交"。


## 2026-09-30 第73卡：补扫后按 kernel 归并的 12 件整包，按「作者＋版本」回写（第 29 条）

捕获时刻：载荷来自 `.research/embedded_blobs_20260930/`（本轮全量补扫解出），kernel 身份取自观察器
`state.json` 的 `kernel:<owner>/<slug>:<captured_at>`；下表"边1/边2"是 2026-09-30 本地梯（`kaggle_environments` 钉版本、
720 步、带次 38788-38803 与 38805-38820）。方向＝**件减对照**，正号表示该件赚得更多。

| 字节（＝内容哈希） | 作者／kernel | 去重档（行距） | 边1 对出货字节 `03165654e70b` | 边2 对 `pipe18` |
|---|---|---|---|---|
| `2d7227833871` | hanifnoerrofiq/pioneers-of-kaggle-town-candidate-2 | DISTINCT 2,115 | −621.6／簇 判负 | +253.6 未分辨 |
| `1d8c562280d9` | hanifnoerrofiq/pioneers-of-kaggle-town | DISTINCT 2,070 | −631.6／簇 判负 | +237.0 未分辨 |
| `565b416c4e43` | prvsiyan/kaggriculture-frontier-the-moon-counts-melons | DISTINCT 89 | −869.1／簇 判负 | −13.4 未分辨 |
| `489f5d197527` | flexonafft/kaggriculture-multi-route-farming-agent | DISTINCT 1,023 | −37,393.4／簇 判负 | −31,678.9／簇 判负 |
| `69f06a802b62` | kaitofukami/103-128-fresh-public-v43-sparse-shop-hybrid | DISTINCT 757 | −23,405.0／簇 判负 | −28,065.9／簇 判负 |
| `d760ace37153` | sunyuxiang136/kaggriculture-opening-stock-v8-frozen-baseline | MODERATE 67 | −1,080.6／簇 判负 | −4.1 未分辨 |
| `178ae0f72764` | prvsiyan/kaggriculture-frontier-the-soil-remembers-rain | MODERATE 9 | −832.4／簇 判负 | **+951.0／簇 判好** |
| `bc8f84641d8e` | haideptry/the-2965-master-hybrid-engine | MODERATE 45 | −686.3／簇 判负 | +432.3 未分辨 |
| `a16e0e9b40c4` | shiiin9/your-market-list-is-an-order-book | MODERATE 40 | −870.1／簇 判负 | +28.8 未分辨 |
| `bdebd4ea8aaf` | nathanjacob/kaggriculture-pipe-8-clean-opening | MODERATE 20 | −4,058.2／簇 判负 | −4,690.6／簇 判负 |
| `7a37397fdb29` | nathanjacob/beyond-v43-what-the-top-clusters-do-on-turn-1 | MODERATE 15 | −4,178.7／簇 判负 | −4,935.4／簇 判负 |
| `a5cb643b0516` | nathanjacob/kaggriculture-pipe-5-terminal-boost | MODERATE 19 | −4,167.6／簇 判负 | −5,048.4／簇 判负 |

三件 `nathanjacob/*` 的"仓库内最近持有件"就是锚点 **v45（`2536d41ed5a0`）**，行距 15-20；`178ae0f72764` 的最近持有件是
`37d284d4d4d9`（对出货字节已有 32 行读数），`bc8f84641d8e` 的是 `661d35ff8512`，`a16e0e9b40c4` 的是 `3ad1863592a8`。
⇒ 这批"新到件"里相当一部分是**已持有字节改几行**，不是新策略；第 30 条附加条款只禁"差异全为常量／阈值／布尔"的那档，
这几件都含语句级改动，所以照常量，但读结果时要记住它们与自家件的距离。

**人口账更正**：上一节写"未测 65 件"，那是"2026-09-30T00:00Z 前不在载荷库"的原始计数。过普查字节地板的是 **69 件**，
其中 **15 件**属可测档（MODERATE 8／DISTINCT 7），本卡量掉 12 件，**只剩 3 件**（同一 kernel 的第二件，见 §4.112）；
其余 **54 件**是 BYTE_IDENTICAL 30／KNOB_VARIANT 13／NEAR_VARIANT 6／SAME_SOURCE_DIFFERENT_BYTES 5，按第 30 条附加条款不花局。
"公开语料里没有更强的整包"这句话现在的支撑是：第71卡 11 件（5 件判负、2 件与出货字节**行为等价**、1 件未分辨、2 件空转臂、
1 件正号 +74.3／簇但因行为等价被发布链挡住）＋本卡 12 件×2 边＝**23 件、35 条边**，其中
**没有任何一件"既真的赢对照、又不是行为等价件"**；它的边界仍是 122 个报 `NO AGENT` 的标题里那 **100 个换遍编码配方解不出**的。

2026-09-30 第74卡补量（同 kernel 第二件，3 件、单边、16 簇、带次 38821-38836，对照 `03165654e70b`）：

| 字节（＝内容哈希） | 作者／kernel | 去重档（行距） | 边1 对出货字节 |
|---|---|---|---|
| `24d87aa0194d` | hanifnoerrofiq/pioneers-of-kaggle-town-candidate-2（第二件） | DISTINCT 2,580 | −508.4／簇 判负 |
| `bc80b476d9f3` | prvsiyan/kaggriculture-frontier-the-soil-remembers-rain（第二件） | MODERATE 53 | −1,020.9／簇 判负 |
| `ecbc06f5cc70` | prvsiyan/kaggriculture-frontier-the-moon-counts-melons（第二件） | DISTINCT 348 | −744.9／簇 判负 |

**标题不等于身份（第 29/30 条，写在第73卡那张表旁边）**：现役 `56700358` 的本体 `03165654e70b`
（入口 `step1010_step1009_fixed_point_agent`）与第73卡量到 −37,393.4／簇 的 `489f5d197527`
（入口 `c94_submission_agent`）**同属标题 `flexonafft/kaggriculture-multi-route-farming-agent`**
（台账 `SUBMISSIONS.md:455` 记的是 120 票／33 票那份重跑）。同一标题两份字节、差 3.7 万／簇 ⇒
任何人按 kernel 标题读那张表都会把"这一家"读成"这一件"。**身份只有内容哈希，标题只出现在作者栏与路径里。**
