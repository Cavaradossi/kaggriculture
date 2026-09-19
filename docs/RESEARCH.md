# Kaggriculture Research Portfolio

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

## 组合判断：这张卡之后没有自动登记新卡（2026-09-19 12:25Z）

四条通道现在都因同一个原因关闭：补丁级旋钮（前 11 项，见负知识账）、磁带内选项重排
（完美选择只值 3,701 ± 1,944 现金）、整本磁带移植（−19,731，0/78）、逐回合动作模仿编译成查表
（+3.7 点，本卡）。它们的共同点是**都试图从别人已经产出的动作序列里拿增量**。本卡多给出了一层机制：
能拿到的只有"干活类"决策（约一半正确率，且比粗基线只高 1.5 点），拿不到的是"计划"——走路与队列
才是差距的来源。

按这个证据，唯一还没被试过、且方向相反的路是**自己生成那份队列**：一个在线计算的分配层，决定每个工人
下一步去完成哪件事，替换磁带里逐回合照抄的部分，保留已验证的安全外壳（除草顶替、粮仓投影、卖单推进、
订单上限、终局清算）。它不是旋钮，是一个新政策层，需要多日实施，因此这里**不自动登记**，理由是两件
前置证据不在我手里：

1. 我们没有一条"从零自研"的完整政策能与继承磁带做配对比较，先要有能跑的同格式基线，这是工作量的主体；
2. 任何候选的 promotion control 取决于父包选择——Git 里这条 224/257 行继承自 `yhay81/shop-router-0909`
   的入口，还是线上那条只存在于 gitignored `dist/`、许可审查未定的 V49。这是操作员的决定。

需要操作员点头的就这一件事：**要不要投入多日工时建队列/分配层**；若点头，下一张卡按
`PRODUCTION_CANDIDATE` 预注册，父包默认取 Git 入口（唯一可复现可重建的一条），线上槽位不动。

## 磁带编译层卡与一处结构性更正（2026-09-19 08:40Z，`CARD-TAPE-COMPILER-LAYER-20260919`）

操作员批准两件事之后登记本卡：**允许从公开 replay 挖现成轨迹**、**允许自研方法线上查表**。
卡只有一个问题：**入口那个编译查找，是自研层能加值的地方吗，还是它已经饱和？** 三个阶段 + 一次
发布工程，全部按预注册判据收口（分支 `exp/win/tape-compiler-layer`，`prereg 3c11a36` →
`experiment ad38fbb` → `record 43bfb4a`）。

**先记一处必须更正的结构性事实，它同时否定本文件上面一节的一条归因**：

- 根 `main.py`（257 行）**只有 22 行是我们写的**（`_online_pass_fallback` 加 3 行 try 包装），
  其余 **224 行与 `yhay81/shop-router-0909` 逐字节相同**（Apache-2.0，作者 Yusuke Hayashi）；
  `actions.json` 是 2026-09-10 从外部采纳的 blob（`ccd1dbf`→`add829c`，sha256 `978925b8f2e1…`），
  **仓库里没有生成它的工具**，其目标函数与来源对局至今未还原。
- 它**不加载 `src/agent/`**（只 import 标准库），打包 sidecar 只有 `actions.json`/`LICENSE.txt`
  ⇒ 归档里没有 `src/agent`。所以"上面一节说 production 每局施肥 60.9 次是因为
  `src/agent/constants.py:158` 限定了作物集"**这句归因是错的**：60.9 是磁带里录好的动作，
  `constants.py` 根本不参与线上行为。数字有效，机制解释无效。
- 而且**线上最高分不是这个入口**：V49（`56344682`）是另一个 4,137 行单文件、内嵌编码载荷、
  不带磁带，只存在于 gitignored `dist/`，`license_review=UNVERIFIED`、`source_tag=null`。
  两条血统的自研率分别约 8.6% 与 0.5%。

**阶段名对照（原先用了 S0/S1/S2/S3/Stage R 这类代号，现按内容改名，代号只留在提交号与文件名里）**：
换带可行性 = 原 S0；挑带子 = 原 S1；换料 = 原 S2；卖量 = 原 S3；发布前检查 = 原 Stage R。

**测量结论（数字都来自 `src/agent/experiments/results/tape_compiler_layer_20260919/`）**：

- **换带可行性**：磁带隐含一条雇工轨迹，而**换磁带在这上面很贵**——与所走磁带不同的其它磁带，
  只有约 **51.5%** 的步骤其假定雇工与实测雇工相符。本节初稿曾报"所有磁带雇工一致、切换免费"，
  那是我自己统计口径的错（取 per-tape 最大值，被一条与所走磁带雇工剖面完全相同的孪生磁带翻盘），
  已连同更正一起存进 `s0_validity.json`。噪声带同时量出：终局现金均值 90,176、sd 26,622。
- **挑带子：停在仪器阶段，不交付选择器。** 在这 13 条磁带里用后见之明挑最好一条，
  相对默认路线只多 **3,701 现金（se 1,944，8 seed）**，而默认路线在 8 个种子里有 5 个本身就是最优。
  也就是说：磁带确实是策略本身（走错一条损失约五分之一的季度现金，17,469 对门槛 3,012），
  但**在这一套磁带内部已无选择空间**。按预注册停止条件（不足 1,500 就不花验证带），两条带未动用。
- **换料：整局移植不可用，但这是对已知边界的复核，不是新结论。** 从 140 局公开对局挖出 **248 条不同磁带**，取现金最高
  13 条盲播：最好一条比继承磁带的最好一条**差 19,731 现金**，对同一考官 **0/78 胜**，
  而继承磁带是 10/104 胜。这是 MODELING 里"磁带拼接破坏下游假设"那条边界第一次被**量出来**而不是断言。
**样本池取错已更正**：这一档最初只读到 140 个文件，且因文件名排序全部来自同一个池子，并非当前最top那 48 局；用整个公开语料（603 局，来源对局终局 151,209 至 179,406 现金，我们入口平均 90,176）重测的 78 局已主动停止——**因为移植整局动作序列本来就不是"用复盘"，测出来也只是复核 `MODELING` 里早就写下的拼接边界**。这条不作为成果计入。真正没做过的是复盘的第二步：从录像里提取规律当先验，训练一个策略，再把训好的东西编译成线上查表（或线上跑一个很小的策略）；编译器仍留作工具。
- **卖量：机制在，但方向不可用。** 把我们肥料卖单减半，我们自己的报价抬升 **+8.04%**
  ⇒ 价格对我们流量非外生（同一窗口内控制组肥料价在 8 个种子上完全相同，本身就是这个机制的证据）。
  但四个档位全部亏钱：削 1/10 卖量 −6,135、削 1/5 −7,181、削 1/4 −7,617、削 1/2 −19,317，
  且每次都是同一个种子获益。**结论：不加冲击感知 overlay**；剩下的方向是"场内卖得更值"，
  而那与先前两次卖前移失败一起把这条通道两面都夹住了。
- **发布前检查：`tools/tape_panel.py`，本卡唯一新增的常驻层。** 入口在磁带数不符时 raise，
  而 `agent()` 把任何异常吞成 PASS fallback ⇒ **一个违反自身形状契约的包会平稳跑完 719 回合、什么都不做**，
  现有的崩溃与非法动作检查看不见它。对照实验证实：12 磁带包被判 FAIL（并录到 100% PASS、终局 3,000），
  13 磁带正常包判 PASS，两者行为指纹不同。动作词表从引擎 dispatcher 解析而非说明文本
  （文本漏了 `DROP`，否则正常包被误判）。

**因此下一张卡的方向被测量限定死了**：`CARD-OFFLINE-TAPE-FACTORY` 早已把生成器
`connected_schedule_factory` 与 Stage 1（在具名分叉事件上做引擎 rollout 束搜索、保留 production
continuation、接不上就淘汰）写进合同，并明令本卡不得执行；**那个 Stage 1 至今一次没跑**。本卡的
挑带子/换料两步恰好说明下一步不该再在既有录像上打转：选择空间不在既有磁带里，而移植整局
只是复核旧边界。未检验的是**从公开对局提取状态到动作的先验、训练一个策略、再把训好的策略
编译成线上查表**。这是下一张 `PRODUCTION_CANDIDATE` 的候选，需新分支新预注册。

**门禁语义的既有记录（不是本卡结论，是本卡引用）**：`docs/SUBMISSIONS.md` 有 18 行同时记着本地
门禁结果与线上观测，其中 `ART-MELON12-PREREG`（holdout 16/16、另两对照 14/16 `STRICTLY_BETTER`）
→ 公开 37 局 19W/18L；`ART-P3-LOOKUP`（96 局 `STRICTLY_BETTER`）→ 940.9 后回落 902.9；
`ART-DISTILLED-V1`（17W/7L、Wilson 下界 0.508）→ 未稳定超过 incumbent。故本仓本地配对门禁按
**反回退过滤器 + 情境效应量**使用，不得当作候选排序器。

## 正式组合评审与下一张卡（2026-09-19，施肥产量预算：把我们已经在浪费的工时换成小麦）

连续四张非生产卡收口后做的正式评审。结论：**登记 `CARD-FERTILISER-YIELD-BUDGET-20260919`
（class PRODUCTION_CANDIDATE，分支 `exp/win/fertiliser-yield-budget`）为唯一 PLAN_READY 卡**，
预注册先于任何测量与实现。评审过程与判据写在预注册文件的
`portfolio_synthesis_that_selected_this` 里，本节只记结论。

**评审必须先解决的一处自相矛盾**：`CARD-TOP-TIER-CASH-PROVENANCE` 说"施肥大家同档"，
`CARD-WHEAT-OUTPUT-SOURCE` 说"他们用肥料我们从来不用"。两句都对，但量的不是同一个范围：
前者的画像对象是当前占住榜位的开源 V49 整包（每局施肥 106.6 次），后者按作物过滤，只对小麦成立。
本卡 Stage A 把自己那条前提**证伪了**：我们自研的 production 每局施肥 60.9 次、另买 39.6 单位，
只是 `src/agent/constants.py:158` 把 `FERTILIZE_CROPS` 限定成 `{STRAWBERRY}`，从不给小麦上覆盖。
**（2026-09-19 08:40Z 再更正：数字 60.9 成立，这句归因不成立。那 60.9 次来自 `actions.json` 里
录好的动作，`constants.py` 不在打包归档里、根本不参与线上行为。见本节第一篇的结构性更正。）**
评审最初写的"我们自研底盘从来不施肥"是错的（我当时只查了 257 行入口 `main.py`，没查它加载的管线），
这条更正记在 `decision.json` 的 `correction_to_this_cards_own_premise`，预注册原文不改。

**为什么这张卡停在 Stage A**：登记要测的机制，仓库里已经实现、接线、配对消融并否决过了。
`src/agent/constants.py:67-158` 记着整条链：引擎对一次作物是"浇水动作本身按天付 1 或 2 单位"
（`kaggriculture.py:442`），小麦每株可 +2 单位、按已实现价 46.2 算合 +92，小麦占 125 格里的 93 格；
`tools/fertilizer_ablation.py` 的 CONTROL={STRAWBERRY} 对 CANDIDATE={STRAWBERRY,WHEAT} 五seed
给 -938 / +5242 / +7428 / -10601 / -12520，2/5 改善、均值 -2278 ⇒ REJECT，
原因是三项系统成本：那 72 次施肥从浇水劳力里扣、肥料本身占营收 13.8%、粮仓 100 格上限且日末溢出丢弃。

**Stage A 量到的两件事，其一没用、其二有用**：
① 预写的"浪费浇水"门禁数值上过了（每局 638.7 次浇水不产出，门槛 100.2），
但对手同样浪费 645.8 次 —— 一天一格的规则加上顺路就浇的巡回，使两边都过这条线，
**一个比较双方都过不了的门禁不是关于我们的证据**（这正是功效那条备忘讲的"不能失败的指标不算门禁"）。
② 真正干净的不对称只有一个：对手每局有 79.9 次浇水拿到 2 单位，我们 0 次，
因为覆盖都花在草莓上。这恰好就是上面那个已被否决的实验。

**唯一还开着的口子（记录，不追）**：constants 注释本身写明，小麦被否的是"按每株算术就改作物集合"，
要重试需要一个"知道粮仓是否吃紧、知道劳力从哪来"的触发器，并说那是一笔带自己门禁的改动。
本卡不实现它：那已经不是作物开关，而是调度器改动，值得独立预注册，且要直面 -12520 的最坏配对结果。

**同时纠正一处时间口径（重要）**：`docs/COMPETITION_OVERVIEW.md` §3.3 写明最终截止后不再允许新提交，
但**已有提交会继续跑约两周**，之后官方统一做一次 Bradley–Terry 终评，且 Kaggle Staff 明确说这是
为了压低短期 hot streak 的影响；同时只有最近两次提交进入终评 ⇒ 真正卡死的是 09-30 截止日本身，
不是"要留出 5 天读公开分"。此前卡片里写的"候选必须在约 09-21 前过门"只适用于想用公开分做判据的
场合，不适用于本目标。代价要说清楚：越晚上传，能攒的公开对局越少，晚传是拿读数换时间，不是免费选项。

**组合结论（第五张连续收口的卡）**：`STOP_AND_REPORT`（上传线）。截至 05:57Z 我们与榜首差约 660 分且
与那批队零对局；自研增量最近一次在槽控制上是 16 局 0 胜；此后每条被探的机制轴要么与顶级同档、
要么已在仓库里被测过并否掉。不能达标就宣布达标是禁止的，因此研究线转为观察，
重开需要上面那个调度器触发器，或我们的提交真的被排给上部池并对上产生可测对局。
在槽状态未变：latest-two = {56344682 V49 2608.5, 56289850 V46 2360.0}，
`current_incumbent_artifact_id` 仍 `null` ⇒ restore 冻结、槽位不轮转、读数不判优。
目标（官方最终榜第一）未达成。

## 当前研究卡状态（2026-09-19，close game decider：势均力敌的局到底输在哪）

`CARD-CLOSE-GAME-DECIDER-20260919`，分支 `exp/win/close-game-decider`，判
`DECIDED_NO_CLOSE_GAME_LEVER`。机器可读证据见
`src/agent/experiments/results/close_game_decider_20260919/{close_games,secondary_read,decision}.json`，
仪器为 `tools/close_game_curve.py`（自带 13 项 fixture 自检，全绿）与
`tools/close_game_secondary_read.py`（分项报告与跨卡复现校验）。

问题只换一个：以前所有卡都在比较两副底盘的平均现金，这张卡比较同一局里两个座位彼此，
种子、天气、共享价格路径、对手都被同一局消掉。语料是手上三个已保留目录共 177 局，
其中 65 局终局分差不超过胜方现金的 3%，来自 55 支不同队伍；覆盖门（≥25 局、≥12 队）通过。

预注册的两个故事都没成立。读法 A（早强晚缩：day 20 已经领先 1% 以上）实测 21/65 = 32.3%，
读法 B（末段反超：败方最后五天日均增速高出胜方 20% 以上）实测 4/65 = 6.2%。真实图形是第三种：
胜方大部分时间只是名义上在前面，中位分差 day 15 为 0.06%、day 20 为 0.30%、day 25 为 0.32%，
直到 day 29 才跳到 1.31%，终局中位 1.63%。也就是说，接近局最后那点亮眼的分差，
有大约三分之二是最后一天才挣到的，而且不是靠败方加速挣来的。

我们自己的三场可归为接近的败局单独报（样本量写在行上）：三局终局双方持有完全相同的州、
工人、空仓和剩余种子，其中两局连已种作物都一模一样，第三局我们比对手多留一块小麦田；
三局最后五天唯一不同的市场行为是卖单笔数（我们 104/113/116，对手 186/195/104），
并且其中两局我们最后五天的日均现金增速反而高于对手却仍然落后。所以亏掉的不是产能，
也不是没卖掉的存货。但这笔现金差到底来自卖价还是买价，记录数据分不开：同一格里既买又卖
的现金只能落进一个混合桶，这正是上一张卡撞到的同一道边界。

三条纪律记录：① 读法 A 的门槛是 day 20 领先 1%，若放宽成"任何领先"则有 76.9% 的局成立，
但这属于看过结果之后改判据，本卡拒绝这样读，只承认两条预注册故事不是穷尽的；
② 主要判据失败之后仍按 25 个量做了探索性对照，最强的"胜方最后五天 PASS 更少"
（方向一致 30/43 = 69.8%，连 70% 的门本身都没过；11 位胜方；符号检验 p=0.014）
在 25 次检验下是随机可得的量级，
且 PASS 是工人没有任务可派时的剩余量，不是任何一方做的决定，只作描述；
③ 我们自己的局被并进了总表，因此按卡里自己的报告规则又在不含我们的 34 局上重算一遍，结论不变。

仪器交叉校验（卡的外部参照要求）：本卡用独立实现对同一批 54 局 V49 回放重算整局市场单量，
与 `CARD-TOP-TIER-CASH-PROVENANCE-20260919` 已落盘的 1,829 项数值逐一比对，零差异。
两处可疑读数查过原始回放后确认是真实数据，不是座位读混。

对组合的意义：连续三张卡从不同方向给出同一句话——我们追平了对方的物理终态，输的是同一批
实物换回的一点现金，而这笔现金在现有记录里分不清买卖两侧。本卡不提名任何可控杠杆，
不能开启候选、保护集或上传；下一步动作是按纪律做正式组合评审，
同时槽内在槽包的观察窗已经到期，需要现查而不是沿用旧读数。

## 当前研究卡状态（2026-09-19，purchase feasibility census：没有任何采购被现金挡下）

`CARD-PURCHASE-FEASIBILITY-CENSUS-20260919`（PRODUCTION_CANDIDATE）判为
`DECIDED_STOP_AT_STAGE_D_NO_CASH_BLOCKED_PURCHASE_EXISTS_ON_THIS_PANEL`。预注册 `bbd7908` 先于工具与任何一局；
设计时普查 32 局、0 失败、0 非 DONE、228 秒，**每一局现金恒等式残差仍为 0**（沿用上一张卡的穷尽式仪表）。
没有实现候选、没有读门禁 seed（6816–6879、6912–7043 仍未读）、没有上传。

这张卡承接穷尽式归因的结论：父包每局多买约 242 件投入、多多卖约 358 件产出，收入优势的 85% 是数量。
引擎在一回合内按槽位逐单位结算，因此「排在卖出之前的买入」可能只是当下钱不够而被静默拒绝；如果这是差额来源，
那么把同一回合里已计划好的卖出挪到买入之前就能解锁它。门禁写的是：父包被现金挡下的采购额 ≥ 自身现金 1.0%。

实测（8 簇 × 4 底盘，seat 0，同一考官）：

| 底盘 | 平均终局现金 | 被现金挡下的采购 | 挡下额占自身现金 | 有挡下的簇 |
|---|---|---|---|---|
| production | 89,156 | **0 件 / 0** | 0.000% | 0/8 |
| pipe7 repaired（父包） | 93,270 | **0 件 / 0** | 0.000% | 0/8 |
| v46 isolated | 93,090 | 0 件 / 0 | 0.000% | 0/8 |
| v49 isolated（当前最强公开谱系） | 92,542 | 0 件 / 0 | 0.000% | 0/8 |

只有开源三台各 0.25 件/局的 `WHEAT` 采购因仓满被拒。⇒ 门禁不过，卡停在这里。

**这条空结果能说什么、不能说什么（必须照原样引用）**：它排除了「静默的现金拒绝让我们丢掉采购」这条损失通道。
但它**看不见**一个先做可负担性筛子的规则——那样一个 agent 从来不会发出买不起的订单，于是拒绝计数天然为 0。
因此本结果不得被引为「V49 的 funded-sale 机制没有价值」；要测那条机制，只能在新鲜面板上对 V49 自身做消融，
那是另一个 unique change、另一张卡。

**顺带被数出来的新东西**：对着空仓发 `SELL` 的无效尝试每局 production 150.2、pipe7 195.1、v46 201.2、
**v49 56.1**。也就是说 V49 把这类空转降到了 V46 的约四分之一。注意这与
`CARD-TAPE-ORDER-REPAIR-20260919` 的既有边界并不矛盾：那条说的是「单位动作静默无效计数」（三方 29–41 次）
不能用来给底盘排强弱；而这里的计数是另一个口径（卖出对空仓），而且这次它的排序与已知强弱同向。
同向不等于因果，要当机制用必须再做一次消融；本卡只登记观察，不据此晋级任何东西。

**发现一处身份口径不一致**：V49 抓取记录登记的是原始字节哈希 `7d577797...7058b960`，而本仓库的身份钉法先做
换行归一化（该文件有 4,103 处 CRLF），归一化后是 `c5a4f28c...2f63b59a`。两者指同一份字节；普查按归一化值钉，
并把差异写在 decision 里，没有去改操作者的抓取记录。

**下一步**：现金可负担性这条可见损失已关闭。剩下的具名成分仍然是「父包的小麦仓该开多大」与「肥料买入价」。
由于 V49 现在是线上最强谱系且已进 latest-two，下一张卡优先做 V49/父包自身的仓位与 funded-sale 消融，
先把参照系测准，再谈我们自己要写哪条规则。

## 当前研究卡状态（2026-09-19，wheat book profitability：缺口不在市场倒手，在实物产出）

`CARD-WHEAT-BOOK-PROFITABILITY-20260919`（PRODUCTION_CANDIDATE）判为
`DECIDED_STOP_AT_STAGE_A_THE_CHURN_CHANNEL_IS_ALREADY_EQUAL_IN_CASH`，没有写任何候选代码，没有上传。

上一张归因卡把净差定位到「小麦做多大仓」：参照底盘每局多卖约 358 单位、多买约 242 单位。本卡只问一个前置
问题：那笔更大的仓，按引擎真实成交价逐笔配对之后，到底赚不赚钱；如果赚钱，我们能不能用只读在线状态的
一条规则补上。42 局、14 个新簇（7046-7059）、每个参照底盘坐 0 号位与 production 坐 1 号位同局对打，
现金恒等式 84/84 残差恰好为 0，用时 100.5 秒。

按字面预注册读数是通过的：把每笔卖出与其进货逐笔 FIFO 配对，pipe7 每单位已实现毛利 +3.31、v46/v49
+2.73，簇 bootstrap 区间都不含 0，71% 的回合确实留着空订单槽和闲钱。但通过门禁不等于假设成立，因为
现金是按局算的：

| 每局 | 倒手单位数 | 倒手净现金 | 自产卖出单位数 |
|---|---|---|---|
| pipe7 / v46 / v49 | 382 / 408 / 408 | +502 / +504 / +505 | 277.5 / 277.6 / 278.0 |
| production | 154 | +480 / +476 / +475 | 150.0 |

参照底盘把小麦仓倒手倒得多了 2.5 倍，换到的钱和我们几乎一样。也就是说「市场倒手」这条通道我们并不欠缺，
照抄他们的量只值约 22 现金（一局 0.02%）。真正差的是约 128 单位**自己种出来并卖掉**的小麦，约值 5,000
现金——这才是归因卡看到的差额。所以 Stage B 原本要写的「用空槽闲钱追加小麦买卖单」规则被这张卡否掉，
卡片停在 Stage A。

顺带钉住两条口径教训（已同步进 `MODELING.md`）：

- 同一批数据里，「每单位毛利的平均」是 +3.31，而「毛利合计 ÷ 单位合计」是 +1.32。现金问题要看后者；
  两个数都已留在 artifact 里，别再拿平均的比值当收益。
- 可复用资源上的「宽松上界」是空的：允许每局每回合都花掉全部现金、卖出还不压价的上界给两边都算出
  33% 现金，等于没有信息。任何 ceiling 都必须受跨期预算约束，否则不能立项。

下一个问题因此是生产侧而不是市场侧：同样到 day 18 的地、工、作物、畜群画像下（chassis gap 卡已量过），
参照底盘多出的那 128 单位小麦是从哪来的——同一块地的作物配比、肥料、收获用工的分配，还是 day 18 之后
才解锁的地块。

证据：`src/agent/experiments/results/wheat_book_profitability_20260919/stage_a.json`、
`src/agent/experiments/prereg/wheat_book_profitability_20260919.json`（含 smoke test 记录与被它消耗的
7044-7045 两簇）。

## 当前研究卡状态（2026-09-19，wheat output source：整段产量差是「每株产量」，而他们用肥料我们从来不用）

`CARD-WHEAT-OUTPUT-SOURCE-20260919`（PRODUCTION_CANDIDATE）判为
`DECIDED_STOP_AT_STAGE_A_WHOLE_GAP_IS_YIELD_PER_PLANTING_AND_THEY_RUN_MORE_CREW`，没有写候选代码，没有上传。
预注册 `8128d2b` 先于仪器与任何一局。

上一张卡（wheat book profitability）否掉了「照抄订单量」：参照底盘把小麦倒手多 2.5 倍，换到的钱却和我们一样。
它把差额指到「自产小麦」，本卡就问这 128 单位究竟怎么来。48 局、16 个新簇（7060-7075）、参照坐 0 号位与我方
production 坐 1 号位同局对打，96 个座位-局现金恒等式残差全为 0，104.3 秒。仪器不改引擎、不插引擎函数，
只读 `env.steps` 里前后两帧的地块字典（PLANT/HARVEST/WATER/FERTILIZE 归因到工人脚下那块地）。

| 每局（我方 → 参照） | 种植 | 收获 | 割下单位 | 每株单位 | 浇水 | 施肥料 | 卖出单位 | 没卖出的流量 |
|---|---|---|---|---|---|---|---|---|
| production | 160.4 | 160.4 | 511.4 | 3.19 | 500.0 | **0.0** | 303.3 | 361.1 |
| pipe7 / v46 / v49 | 160.3 | 160.3 | 593.1 | 3.70 | 494.4 | **41.2** | 315–373 | 317–346 |

拆解按预注册两项闭合（代数恒等，残差 0.000）：种植项 −0.2 单位，产量项 81.9 单位，占 81.6 单位差的 100%。
也就是说**我们种的、收的、浇的和他们一样多**，差的全在每株多约 0.5 单位；而引擎规则正好给出机制解释：
成熟期内一次浇水给 +1 单位，若该株当日被肥料覆盖则 +2 ——参照每局施肥 41.2 次，我方 16 个簇全为 0。

预注册的可行性界卡住了本卡：参照最大达到 15 个劳力、4 块地，我方 13 个劳力、3 块地（差 +2 劳力 > 容许 1）。
按卡面规则「若他们的产出靠更多资源，则本卡停止」，停在 Stage A。肥料动作要花劳力，而我们正是劳力少的一方，
这不是借口而是先写下的停止条件生效。

顺带记录但**不在本卡追用**的一条：每局「割下+买进−卖出」我方 361 单位，参照 317–346，16 簇全部如此，
方向稳定。它混了参照的转卖（上一卡已证现金中性）与日末粮仓溢出丢弃（本仪器分不开），所以只能当下一个问题的入口。

下一问（需新卡、新 seed、新唯一改动）：施肥所需的劳力能否从我们磁带**已经花在别处**的工时里省出来——
量清楚一次 FERTILIZE 会顶掉哪个工人原本的一次 WATER 或 PASS，以及 +1 单位/株在顶掉之后还剩多少。

证据：`src/agent/experiments/results/wheat_output_source_20260919/stage_a.json`、
`tools/wheat_output_source.py`（28 条合成不变量全过）、本卡预注册文件。

## 当前研究卡状态（2026-09-19，top tier cash provenance：榜首那一档并没有比我们多做什么）

`CARD-TOP-TIER-CASH-PROVENANCE-20260919`（class `FOUNDATION`、`submission_capable=false`）判为
`DECIDED_STOP_AND_REPORT_NO_MECHANISM_DIFFERENCE_AND_NO_LADDER_OVERLAP`。预注册 `26acf7f`
（`preregistered_at_utc` 2026-09-19T04:05Z）先于任何工具与任何一次解析；本卡不实现候选、不读门禁
seed、不上传。

立项理由是把参照类换掉：前四张卡（cash conversion attribution、purchase feasibility census、
wheat book profitability、wheat output source）全部量在同一支开源家族内部（Pipe7/V46/V49 血缘重叠，
V46 与 Pipe7 给出的小麦差额四位小数相同，等于一次测量不是三次）。而 2026-09-19T04:03Z 榜单快照
（`replay_catalog/references/leaderboard-2026-09-19.json`，9484 行）显示 OnlyFarms 排名 658、
score **2555.9**，榜首 Majkel1337 **3252.7**，第 13 名 3015.1——要追的是约 **697** 分，
比此前任何一张卡量到的差额大一到两个数量级。

测量口径：现役 top-15 全部队伍各自最近公开局（48 局）加我们 V49 `56344682` 自己的 53 局公开局，
排除 1 局自对弈，共 202 个座位-局；工具 `tools/replay_seat_provenance.py` 与
`tools/top_tier_census_report.py` 只读 `steps` 里记录下来的观测与动作。结果：

- **同一档位**：末局象数 3–4、当日雇工 9–15、施肥动作 61–210、播种 137–315、浇水 752–1470、
  收割 276–530、HIRE 订单 259–320、BUY_LAND 订单 2–10。我们 V49 的均值落在中段
  （象数 3.28、雇工 12.57、施肥 106.2、HIRE 279.4）。
- **没有缺类别**：top-15 里出现的每一个动作动词、作物、采购类别和市场订单类型，我们的 trace 里都有。
- **没有规模领先**：末局现金合并均值 98,981（中位 98,651），我们 101,770；被采样的 top-15 均值区间
  93,030–109,205。预注册里「缺口主要来自资源规模」那一半**被否证**。
- **阶梯看不见**：我们这 53 局里对上现役 top-15 的次数是 **0**。他们的代码不公开，本地也没法配对。
  因此本卡既不能给 top tier 的反事实估值，也不能说我们比他们弱多少——只能说当前窗口内没有证据。

仪器自身的缺陷按原样记录，不做追认：预注册写的「六处花钱恒等式闭合」门在回放侧**无法作为门禁**，
因为每一步的交易桶就是由那一步自己的现金差定义的，残差恒为 0、不可能失败——该门记为
`DESIGN_INVALID`，排序只使用直接记录的量（现金、订单、动作、末局状态）。另外，象数增长通常
不与同一步的 BUY_LAND 订单同时出现（每局 2 次增长中仅 0–1 次同步），手口增长约半数不同步，
且动作流里出现 `INVALID` 动词，所以雇工/买地/卖出/采购的分桶只能作参考，且单局最多 290 步现金
变动无法与订单对齐。

一次不对称交叉表记下来但不要误读：6 局里一方 3 象限、另一方 4 象限，3 象限一方赢 5 局、平均
+10,114；而 V49 自己 4 场败局中恰有一场对手是 4 象限并以 4,479 取胜。方向不一致且 n=6，
**不足以**立项「第四象限」候选，只能作为待观察信号。

由此本卡的下一问不是再找机制，而是：剩下 697 分是否只能在被排进 top 池之后才有可测量的证据。
仓库内可观测的搜索到此结束；此后依赖公开配对，那是观察不是实验。完整数字见
`src/agent/experiments/results/top_tier_cash_provenance_20260919/{top_tier_census,v49_census,report,decision}.json`。
当前没有 `PLAN_READY` 卡；自研路线状态为 `STOP_AND_REPORT`。

## 当前研究卡状态（2026-09-19，rating schedule fit：榜分比我们的战绩低约 320 分，但只在自己池子里可测）

`CARD-RATING-SCHEDULE-FIT-20260919`（class `FOUNDATION`、`submission_capable=false`）判为
`DECIDED_LAG_SIDE_SUPPORTED_WITHIN_OWN_POOL_CROSS_TIER_STILL_UNIDENTIFIED`。预注册 `9df3775`
先于工具与任何一次解析；本卡不跑对局、不读门禁 seed、不上传。

它要检验上一张卡留下的假设：697 分差距到底是「榜单滞后」还是「实力不足」。做法是把已保留的公开局
（top-15 的 48 局 + 我们 V49 的 54 局，去掉自对弈后 101 条可解析边、79 支队）连成结果图，
用榜单快照 2026-09-19T04:03Z 的分数做锚，先极大似然估出榜单自己的 logit 尺度，再拟合 Bradley-Terry。
工具 `tools/rating_schedule_fit.py`（14 项合成断言全过）与结果见
`src/agent/experiments/results/rating_schedule_fit_20260919/{fit,decision}.json`。

- **榜单尺度：161.4 分 / 自然 logit**（约 372 分/十倍）。按这个尺度，榜分 2555.9 对 3015/3110/3253
  的预测胜率只有 5.5%/3.1%/1.3%。
- **预注册写的那个检验没能按原样评估**：结果图分成两块，我们这块里 top-15 的数量是 **0**，
  跨块的相对位置在数学上是任意的，所以「与 top-15 差多少」依旧不可识别（识别门如实记为未通过）。
- **在我们自己池子里，有一个可识别且不小的结果**：对手的榜分预测我们该赢 38.9 局，我们实际赢 49 局；
  把战绩反推成榜分是 **2875.8**（episode 自助 p10-p90：2773.0-3014.2），比当前显示分高约 **320**。
  方向支持「榜还没跟上战绩」，但对手榜分本身可能被高估，这一点写在仪器缺陷里而不是修掉。
- **越到满分越陡**：在 49/53 的位置上，多赢 1 局约值 +58 分，再多 1 局约 +78 分，再多 1 局约 +124 分；
  53 局全胜在该模型里没有有限反推值（到 52/53 为止）。也就是说，我们那 4 场分差 15–4,479 的败局，
  是当前位置上不需要碰 top 池就能拿的最大的分。
- **本卡不给候选、不开门禁**：它只把「一场险胜值多少分」标出来。下一步是一个新的问题、新的分支：
  那 4 场险败里现金曲线在哪里分开——是终局没转化，还是更早的产出落后。在此之前不得登记机制候选。

组合状态：`STOP_AND_REPORT`；没有 `PLAN_READY` 卡。V49 `56344682` 仍在槽内且榜分随局数继续漂移
（2026-09-19T04:03Z 读数 2555.9，rank 658）。

## 模块可移植性三步法收口（2026-09-19）

`CARD-MODULE-PORTABILITY-TRIAGE-20260919` 已完成“兼容矩阵 → 单模块迁移 → 组合消融”
闸门收口。机器可读证据见
`src/agent/experiments/results/module_portability_20260919/{compatibility_matrix,closeout}.json`，
审计工具为 `tools/module_portability.py` 与 `tools/module_portability_closeout.py`。

结论为 `DECIDED_STOP_NO_CROSS_CHASSIS_SURVIVOR`：Pipe7 与 V46 都已经含有同一类
`START=712..FINAL=718` 终局规划器、`dominates()`、`plan_terminal()` 和
`terminal_action()`，这只能证明共同存在/血缘重叠，不能证明独立迁移后无退化。
没有候选通过两次独立的 parent-continuation migration pass，因此第三步组合消融按
预注册规则记为 `NOT_AUTHORIZED`，实际组合数为 0。生产、incumbent 与上传状态未变。

## 当前研究卡状态（2026-09-19，功效审计：小效应未检出不等于无效）

本次审计修正自研路线的判读口径。历史 `n=8/16/24` 的闭环门主要能识别
支配级效应；按单动作变异的实测配对标准差约 18,837、终局现金约 180,000
估算，80% 功效下检出 2%/1%/0.2% 现金效应约需 74/296/7,400 个独立
seed cluster。故旧预算下的 `INCONCLUSIVE` 只能表示分辨率不足，不能改写成
“机制无效”；但明确负方向、硬失败、机制未触发或在足够功效下失败仍然是有效
的关闭证据。

分类规则：

| 类别 | 含义 | 后续动作 |
|---|---|---|
| `NEGATIVE_CONFIRMED` | 同底座、同协议下明确负方向，或 crash/illegal/尾部硬退化 | 关闭已测机制范围 |
| `INCONCLUSIVE_LOW_POWER` | 点估计未定、样本不足或 Wilson 未过，但没有明确退化 | 保留为候选信号，不授权上传；仅在有价值且可买到功效时复测 |
| `DESIGN_INVALID` | 对照错位、hash/order/进程泄漏、触发率为零或指标与假设不匹配 | 修复设计后重测，不把原结果当效应 |
| `UNMEASURED` | 没有真正测到声明的机制或没有可解释的结果 | 不作正负结论 |

`hire_d6_n1` 说明为什么不能把所有历史拒绝都归入低功效：4-cluster
异构考官的绝对点估计曾为 +349.25，但在同一父包、32-cluster 的配对位移中为
0W/0D/32L、−23.875。这里既有现金噪声，也有对照错位；后者的严格配对结果
是负证据，不是“再多跑一点就可能为正”。相反，`macro_mix`、`market_priority`、
`third_land_option`、`yarn` 等历史记录中存在 `INCONCLUSIVE` 或点估计未退化但
功效不足的情况，不能统一写成无效。

今后每张自研卡必须先声明预期效应量、样本独立单位和可检出差异；同时产生
“发现报告”和“晋级报告”。发现报告可使用 paired cash delta、触发状态条件
效应、action-change rate、teacher advantage 或库存/现金前缀等低方差指标；
晋级报告仍必须满足完整闭环 W/D/L、现金量级、尾部、硬失败和发布门。不得为了
挽救一个小正信号而事后扩大样本、改换对照或把不同指标混为一谈。

## 当前研究卡状态（2026-09-19，cash conversion attribution：缺口是「做多大仓」而不是「怎么排单」）

`CARD-CASH-CONVERSION-ATTRIBUTION-20260919`（PRODUCTION_CANDIDATE）判为
`DECIDED_STOP_AT_STAGE_D_THE_GAP_IS_THROUGHPUT_SCALE_AND_NOT_INSIDE_ANY_FROZEN_CANDIDATE_FAMILY`。
预注册 `0ea4663` 先于任何工具与任何一局；设计时属性表 72 局、0 失败、0 非 DONE、637 秒，
**每一局的现金恒等式残差都是 0**。没有实现候选，没有读任何门禁 seed（6816-6879、6912-7043 仍未读），
没有上传。

这张卡的前提是：pin 住的引擎只在**六处**改钱，所以一局终局现金可以被**穷尽**拆开，而不是再猜一个机制——

`终局现金 = 开局 + 市场卖出 − 采购(货/种/畜) − 雇工 − 买地`

24 个 seed 簇、同一考官、seat 0 的每局均值：production 102,504、Pipe7 106,270、V46 106,206
（本簇块给出 +3.67%/+3.61%，与校准卡 48 簇的 5.57%±1.30 相容）。四类分解：

| 类别 | 现金差（Pipe7 − production） | 占我方现金 | 占净缺口 |
|---|---|---|---|
| 市场卖出 | **+18,028** | +17.6% | +479% |
| 采购 | −12,098 | −11.8% | −321% |
| 雇工 | −1,498 | −1.5% | −40% |
| 买地 | −667 | −0.7% | −18% |
| 合计 = 净差 | **+3,766** | +3.67% | 100% |

**必须写清的三点：**

1. **这张表把卡自己的门禁读法打死了。** 收入 +18,028 是净差的 4.8 倍，采购 −12,098 抵消它。预注册写的是
   「某一类别占净缺口 ≥50% 且 ≥1% 现金」——照字面读收入项轻松通过，照意图读没有哪一项「拥有」缺口。
   一个正反都能满足的门不是门，所以本卡在此停下并把表公布，不挑对自己方便的那种读法。
2. **差额是数量，不是价格。** 收入差里数量项 15,362、价格项 2,666（占 15%）；采购差同样以数量为主。
   品目级：小麦卖 +358 件（我方 40.0 元 vs 它 41.8）、买 +242 件（我方买入均价 21.9，它 32.4，
   即**它买得更贵**）；肥料它多买 45 件且均价 29.8 对我们 40.1；我们完全不卖的番茄/胡萝卜/蛋共约 +4,197；
   草莓我方在相同件数上反而贵 2,599。
3. **它集中在少数世界里。** Pipe7 在 21/24 簇现金更高、22/24 簇卖得更多，但只有 12/24 簇采购更多：
   均值被 4 个簇拉起（6891、6882、6897、6881 的买卖流水 churn 达 4.3 万–15.5 万），其中 3 个也正是它买
   第四块地（4,000）的簇。反向证据同样存在：seed 6887 我方领先 25,566。所以差额是**仓位大小的方差**，
   不是每个世界上的系统性优势。

**本卡关掉的**：① 不是「运营更省」——雇工和买地它都花得比我们多；② 不是「同样的货卖更好的价」——
价格项只占 15%，且草莓同件数我们价更高；③ 不是「漏卖了某个品目」——那些小量品目本身也挂在这同一个
小麦为中心的仓位上。

**为什么不实现候选**：卡里冻结的四类改动（按名品目的卖出步、固定总量下的买入步、固定上限下的雇工步、
固定块数下的买地步）**全是总量不变的时间改动**，而实测差额是数量。换数量就是换 unique change，
属于越出本卡预注册，所以停。

**下一个问题（需要新卡）**：剩下唯一没被关掉的机制是「到底扛多大小麦仓」。它必须先做**父包自身仓位消融**
（把 Pipe7 的额外买/卖小麦仓撤掉，看净差是否塌陷、以及在 4 个大仓簇与 20 个普通簇上分别怎么变），
因为在知道父包的仓位大小是否已接近局部最优之前，写一个「把仓做对」的规则没有依据。注意这张表也修正了
`CARD-CHASSIS-GAP-ATTRIBUTION` 的一条读法：day 18 资源画像相同**不等于**小麦仓位相同。

**portfolio 位置**：连上本卡，共 9 条轴已被测量关闭，其中全部「排单/时序/卫生/漏卖」类轴的量级都 <0.5% 现金，
而缺口量级是 3.7–5.6%。距最终官方榜第一的目标仍有实质差距，剩余时间约 9 天。是否把剩下的力气投给
「仓位/承诺」这一条尚未被我们自研实现过的轴，属于需要操作者确认的取舍，见当日交接记录。
## 当前研究卡状态（2026-09-19，OSS V49 refresh and method harvest）

`CARD-OSS-20260919-V49-SCREEN` 已完成公开代码刷新、入库去重、V46
快速筛选与确认。Ahmed V49 的解码源码 SHA-256 为
`7d5777978465a2dd18b85fbef9d354d3cc9e008c279630e7655e5a517058b960`，
不是 V46/V47/V48 的同一源码或 seed-0 行为摘要。对 source-locked V46
（线上 latest-two 强对照 `56289850`）在 seeds `5–20`、双座位共 32 局为
`16W/0D/0L`，Wilson seed-cluster 下界 `0.8064`，0 crash；V49 已于
**2026-09-19T01:07:14.877000+00:00 UTC** 作为 challenger 上传为
`56344682`，当前状态 `PENDING`。这证明候选通过本地 promotion gate，
不证明线上 publicScore 已收敛或 V49 机制的独立因果价值。

Tetsutani `demand-preserving-turn-sale-timing` 也是独立源码，在 seeds
`1–16` 对 V46 为 `16W/0D/0L`、Wilson 下界 `0.8064`，本轮不重复上传；
保留为独立方法候选。Thomas 方案为 `4W/0D/1L`，不晋级。Alperen
`first-in-line-stock-into-income` 已抓取但没有可运行 agent 提取，登记为
`NO_AGENT_EXTRACTED`，不能当作弱方案结论。

博弈论 notebook 整包在 seed-0 对 V46 为 `1W/1D`，不构成晋级，但方法信号
保留：它正确抓住了共享市场、订单交错、shed overflow 和有限规划的研究对象；
“SELL 全部前置严格支配”只能作为带固定可行订单多重集、库存、价格和槽位约束的
窄合同假设，不能当全局定理。账本已登记可证伪预测：在该窄合同内用引擎微状态
验证 SELL-before-BUY_PRODUCT 不降低终局现金，合同外主动寻找反例。

## 当前研究卡状态（2026-09-19，固定面板校准：把量尺本身先校准）

`CARD-FIXED-PANEL-CALIBRATION-20260919`（FOUNDATION）判为
`DECIDED_PANEL_CALIBRATED_HEAD_TO_HEAD_DEFICIT_CONFIRMED_PREDICTION_MISSED_NARROWLY`。
预注册 `7b20ae6` 与 runner `a87c464` 都先于本轮任何一次对局；312 局、0 失败、0 非 DONE、607 秒
（4 并发，实测每局每 worker 约 3.9 秒）。不产候选、不上传、不改生产。seed 簇 6736–6783、镜像检查
6800–6811 已消费并登记；6816–6879 **一字未读**，留给下一张候选的门禁。

按操作者指示（"先加宽面板再决定"），这张卡不研究任何策略机制，只回答两件事：量尺有多宽，以及
我方在槽包到底比开源参照差多少、差在哪一侧。

**座位镜像结案**：12 个 seed 的两端座位跑出**逐字节相同**的双方现金。⇒ 同一 seed 的对岸座位是重复
观测，不是第二个样本；单元只能是 seed 簇。凡此前按"双座位 cell"算出的标准误都乐观约 1.41 倍；例如
已关闭的 front-loaded 卡报的 −0.345%、se 179 现金，按 seed 去重后是 se ≈254。该卡结论（远低于 2%
可测地板）不因此改变，但读数口径要改。

**直接对打（48 簇，seat 0）**：

| 对局 | 平均终局现金 | 相对差 | 逐簇胜负 |
|---|---|---|---|
| production vs pipe7 repaired | 93,404 vs 102,059 | pipe7 +10.11%（se 1.18） | pipe7 48 胜 0 平 0 负 |
| production vs v46 isolated | 93,303 vs 101,761 | v46 +9.90%（se 1.18） | v46 48 胜 0 平 0 负 |
| pipe7 vs v46 | 98,790 vs 99,449 | v46 +0.76%（se 0.16） | v46 46 胜 0 平 2 负 |

`CARD-CHASSIS-GAP-ATTRIBUTION-20260919` 在 4 簇上读到的"约 7.5%"因此**上修**为约 10%，
且不存在任何一簇我方赢过。两个开源参照只差 0.76%，属同一强度档 ⇒ 我方低一整档。

**同一批底盘对第三方考官（tschinkel router，48 簇）的分数面板**：production 97,488、v46 101,931、
pipe7 102,141；三者对该考官都是 48W/0L，所以它只能当下限与公共标尺，永远不能当 promotion control。
把两两现金按 seed 配对后（这才是配对统计，而不是两个均值的比）：pipe7 比 production 多 **5.57%**
（se 1.30）、v46 多 **5.35%**（se 1.31）、pipe7 比 v46 多 0.21%（se 0.04）。

**因此 10.1% 的直接对打差距可以拆成两段**：约 5.6% 是"同一块地产能换成现金"的自身效率差，约 4.5%
是"与对手共用一个市场"时被抢掉的份额。第二段是两种面板之差，不是独立配对测得的量，只能当上界来
论证，不能当门禁来通过。

**可证伪预测的结果**：预注册写的是"48 簇上直接对打的配对标准误 ≤1.0%"。实测 **1.18%**，按不
四舍五入的纪律记为**未达成**。加宽是买得起的：直接对打的簇间标准差 8.15%，要把标准误压到 0.71%
（从而能分辨 2% 的效应）需要约 132 簇，按上面的速度每对底盘约多花 5 分钟。宽度不是瓶颈。

**交给下一张候选的门禁面板（冻结定义）**：①候选 vs 冻结 repaired Pipe7 直接对打；②候选 vs isolated
V46 直接对打；③候选 vs tschinkel 分数面板；④未改动的 production 在同样三个配对、同样 seed 上作配对
对照。单元=seed 簇、只用 seat 0（双座位可另跑作崩溃覆盖，绝不重复计入均值/标准误/Wilson 区间）。
期望效应≈2% 时至少 132 簇，≥3.3% 时 48 簇。任何百分比必须写明是"直接对打"还是"分数面板"，同一
底盘两个口径差两倍以上。可用 seed：6816–6879。

**据此选定的下一个问题**：剩余瓶颈是我方那约 5.6% 的自身换现效率（直接对打里的另一段要靠对手共用
市场才显现，公开榜上是多方混合，不能只按磁带对打优化）。下一张卡应是 PRODUCTION_CANDIDATE，针对
"同一地块、同一承诺、换现更少"这一机制，并按上面冻结的面板和簇数判定。

## 当前研究卡状态（2026-09-19，chassis gap attribution：两条已命名机制都被否）

`CARD-CHASSIS-GAP-ATTRIBUTION-20260919`（FOUNDATION）判为
`DECIDED_H3_NEITHER_NAMED_MECHANISM_ACCOUNTS_FOR_HALF_THE_GAP`。预注册 `56f759c` 先于仪表；64 局
（4 seed × 双座位 × 三对底盘互打 + 对 tschinkel）、0 失败、0 非 DONE。不产候选、不上传、不改生产。

配对只在**同一局**内比较（同 seed、两台底盘坐在对面座位），且现金绝不算进「画像」。三组直接对打：

| 对局 | 平均终局现金 | 相对差 |
|---|---|---|
| production vs v46 | 89,936 vs 96,724 | v46 +7.55% |
| production vs pipe7 | 90,214 vs 96,976 | pipe7 +7.50% |
| pipe7 vs v46 | 95,810 vs 96,483 | +0.70%（本样本量下视为平） |

即：两个开源同族底盘彼此打平，我方在槽包对二者都落后约 7.5%。

**H1 世界覆盖：否。** fallback 世界占 75% 配对局、占总差 71.3%（对 v46）/72.9%（对 pipe7），
份额等于episode权重，不构成集中；唯一被路由器命名的那个世界反而是差距最小的一档（+5.59%）。

**H2 承诺轨迹：作为「原因」被否。** 三个底盘日界画像到第 15 天完全相同（地块 1,2,2,3,3；雇工
5,7,8.25,9,10.25；作物格 19,30,37,57,58；畜 5,8,13,17,17）。第 18 天起只有 1 个 seed 簇里参照族扩到
4 地块/14 工/68 格，我方停在 3/12/58。关键反证：

| seed | 世界 | 日 18 资源画像是否与参照相同 | 我方落后 |
|---|---|---|---|
| 6640 | named | 否（参照扩张） | +5.59% / +5.95% |
| 6641 | fallback | 相同 | +2.71% / +2.29% |
| 6642 | fallback | 相同 | +12.85% / +13.09% |
| 6643 | fallback | 相同 | +13.00% / +12.94% |

画像相同的三簇均值 +9.5%/+9.4%，反而大于唯一扩张簇的 +5.6%/+6.0%。承诺相同而亏损更大 ⇒
扩张不是缺口的来源；剩下的是**同样一块地在共享市场里换现的效率**，且它在画像相同的 fallback 世界
里从 2.3% 摆到 13.1%，说明还剩一个未命名的因子（4 簇只能提示方向，不能定案）。

**仪表自纠两次**：① 日界采样读雇工数永远为 0（引擎每天解散雇工），改为「当日内最大值」，卡内
`amendment_1_sampling_clock` 记录；② 第一版配对表跨对局取行、并把 money 当画像字段，得出「8 对里
若干画像相同」的错判，已由 `matched_pairs_day18.json` 取代，decision.json 的 `correction_note`
写明被推翻的是什么。

**面板不稳定性必须被引用**：同一批底盘，对第三方考官时 v46 比 production/pipe7 高 14–16%、且
pipe7≈production；直接对打时 v46 与 pipe7 打平、二者都比 production 高 7.5%。⇒ 本家族任何百分比
都要注明面板；4 个 seed 簇分不清「对手机制」与「自身效率」。这现在是选候选的真正瓶颈。

**下一步交给操作者的组合判断**：剩下的未解释亏损在共享市场换现层。要把它变成可上传的候选，需要先
定一条固定面板并把 seed 簇加宽（同时留出直接对打 Pipe7 硬门禁的样本），这与剩余 11 天里「继续攻
自研」还是「保住线上槽位」是同一个资源抉择，属于操作者决定，不再由单卡自行猜机制。

证据：`src/agent/experiments/results/chassis_gap_attribution_20260919/{attribution.json,matched_pairs_day18.json,decision.json}`。

## 当前研究卡状态（2026-09-19，tape order repair stopped at Stage D）

`CARD-TAPE-ORDER-REPAIR-20260919`（PRODUCTION_CANDIDATE）在预注册的 Stage D 设计时普查后判为
`DECIDED_STOP_AT_STAGE_D_PREMISE_FALSIFIED`。没有写候选，没有读任何门禁 seed，没有上传；
预注册 `113a336` 先于普查工具，决定作为下一个里程碑提交。

普查在 4 个 seed、双座位、两个活考官上跑三个底盘，共 48 局、0 失败、108.7 秒
（`tools/tape_order_noop_census.py`，结果
`src/agent/experiments/results/tape_order_repair_20260919/stage_D_census.json`）。卡片假设
「有一类被引擎静默丢弃的单位订单，在我方底盘里的频率至少是开源参照的 5 倍且可薄修复」。实测相反：

| 底盘 | 平均终局现金 | 每局静默无效订单 | 占其订单比 |
|---|---|---|---|
| production（我方在槽磁带） | 108,332 | 29.0 | 0.66% |
| v46 isolated capture | 125,768 | 34.6 | 0.75% |
| pipe7 repaired（硬门禁父包） | 109,076 | 40.5 | 0.87% |

我方底盘是三者里**最好**的，冻结选择规则返回空集 ⇒ 按停止条件收卡。第二个通道（旧仪表故意跳过的
仓库侧）同向：48 局内日内 `DROP` 从未撞上满仓（0 次）；日末自动入仓的截断损失，我方每局 7.25 件，
V46 为 72.75 件、Pipe7 为 83.62 件。

**必须同时修正一条已登记结论的读法**：`CARD-0909-LOSS-MECHANISMS` 记录过「execution_noop 标志
在我方 82/82 败局出现、顶级获胜席位只有 9/69」。本普查显示同族三个磁带底盘每局都有 29–41 次无效订单，
即 `unit_noops_ge_10` 这个阈值对它们全部成立，所以**不得**再把该标志读成「我方比头部更浪费劳力」。
旧卡决定按原样保留；被改的只是这一个标志的解释边界。

**仪表纪律**：破坏量的第一版算法用「随身背包减少量 − 仓库增加量」推断，得到每局 410–481 件、
按当步报价折算 4.0–5.9 万现金，等于所有底盘都把三分之一的终局现金白白烧掉——算术自查不通。
原因是 `FEED` 本来就会从背包合法扣除小麦，日末转换同样扣。改为只依赖步前状态的精确截断式后，
日内钳位为 0。已知近似：日末损失按品目分摊用了整除，品目明细低于件数总量，件数与步数是精确的。
9 条伪造状态不变量全过（含精确钳位算术、未雇单位的订单、日界排除、逐单位因由码）。

**据此选定的下一个问题**：同一面板、同样 4 seed 双座位下，V46 比我们多赚 16.1%，却在上面两项执行卫生
指标上都更差、日末损失是我们的十倍 ⇒ 差距不在微观卫生，而在**两边把产能承诺到了什么上**。
下一张卡先做承诺普查：从公开状态逐日比对双方解锁地块、雇工数、作物格数与畜群，命名出可观测的差异，
再决定改哪一个承诺；不得跳过普查直接实现候选。

## 当前研究卡状态（2026-09-19，front-loaded sale release Stage 0）

`CARD-FRONT-LOADED-SALE-RELEASE-20260919`（PRODUCTION_CANDIDATE，父包 Pipe7 repaired
`ART-OSS-PIPE7-REPAIRED-ISOLATED`）在 Stage 0 判为
`DECIDED_REJECT_STAGE0_NO_MEASURABLE_GAIN`，本轮没有上传。

预注册预测是「把在售库存提前到报价仍处本季高位时释放，平均己方现金 ≥ +2.0%」。实测 24 格
（seeds 6500-6503、双座位、三个活考官）为 **−0.345%**，三个考官全为负（tschinkel −0.197、
v46 −0.799、king −0.038）；己方现金差均值 −417.7、sd 878.7、标准误 179.4，即本轴的分辨力足以
检出 ≥0.35% 的均值效应，失败不是测不出，而是没有可拿的钱。硬失败 0、非 DONE 0、终局泄漏 0、
动物损失不增加、商店世界 0 改变。配对保证金变化 −53.1（sd 157.8），同样无信息。

**仪表发现（这条轴的关闭理由）**：规则每局只触发 3–13 步（窗口有 432 步）、平均只提前释放
34.8 件，且 24 格里累计 108 次因十条订单槽上限而放弃。冻结父包在自己卖出的那些步里已经基本
清空仓内现货，所以「报价还在高位却没有卖出的库存」只剩几十件量级。这与前面三个 null 同因：
整窗单调重排 112 个可执行计划零增益、延迟释放规则 −0.096%、本卡提前释放 −0.345%。
⇒ **在本底盘上，卖出时间轴两个方向都关闭**；引用时必须带底座（Pipe7 repaired）、范围（市场单
仅改 SELL 数量/步）、样本（24 格）与效应量（−0.345%，se 0.176%）。

**设计时观测更正**：卡片初稿写「价格近似单调下滑」。探针在本分支重跑并入库
（`src/agent/experiments/results/front_loaded_sale_release_20260919/design_time_price_path_parent.txt`），
实测只有 WOOL（212→1）、MILK（175→1）、FERTILIZER（97→7）如此；TOMATO 60→63、CARROT 35→31、
WHEAT 30→38 平稳或上行，MELON 第 3 天 262 之后回到 76–118。规则、常量、合格品列表、窗口、门禁
与 seed 段均未改（见卡内 `amendment_1_design_time_correction_before_any_gate_seed`）：在看过探针后
删减品类等于用观察结果调参，因此保留原列表。

**组合判断（本卡收口时重估）**：市场卖出侧的三条可编辑通道（终局重排、窗内重排、提前/延迟释放）
已由测量关闭，继续在 MARKET-01 上做局部扰动不会再产出可部署收益。剩余能承载 ≥1% 效应的只有
产出与执行本身：SCHED-01 的空闲劳力与吞吐（每步是否在做有效工作、仓容 100 与拾取/掉落是否阻塞）、
ECON-01 的产能承诺（土地、畜、作物 cohort 与最晚承诺日）。下一张卡先做**设计时上界普查**：
量化父包每局浪费的劳力步与被阻塞的拾取/产出，并按父包己方实现均价折算成现金上界；上界不足 1%
的类别直接关闭，不再投入实现。理由与纪律相同：先量钱有多大，再决定要不要花钱做规则。

证据：`src/agent/experiments/results/front_loaded_sale_release_20260919/stage0.json` 与
`decision.json`。seeds 6508-6547 保持未读并已登记为 closed，不视为已消费。

## 当前研究卡状态（2026-09-18，OSS method-preserving rescan）

`CARD-OSS-METHOD-RESCAN-20260918` 已完成当前公开代码的 promotion screen 与 method
harvest 双轨扫描，结论为 `DECIDED_NO_UPLOAD_METHODS_RECORDED`。本轮没有上传。

新增扫描项包括 `lynnsakurai/farming-score-v2-a-better-approach`、
`anhadmahajan06/kaggriculture-autonomous-ai-farming-agent`、
`alperen5252525/kaggriculture-before-dawn-stock-cash-sales` 和
`sunil123kumar/kaggriculture-v8`。Lynn 在 seed-0 双座位对 V46 为 1W/1L、0 crash，
只能判定为 `INCONCLUSIVE`；Anhad 为 0W/2L、0 crash，关闭上传路径。Sunil 的解码载荷
与已筛过的 Ahmed V48 相同，关闭上传路径但保留“死订单槽清理/重复 SELL 合并”的方法信号。

Alperen 的 notebook 原先被标为 `no_agent_extracted`，复核发现是提取器漏掉了
`SOURCE_B85 -> gzip -> main.py`。现已加入通用的显式编码源码提取路径，恢复源码 SHA-256
`87142c0e6576d5ca40935a6e51d28818766e424f7173da2f50b558dbe4843b39`；seed-0 双座位对 V46
为 `2W/0L`、0 crash。该结果只是便宜定位信号，尚未满足确认门，也不能替代作者自述的
`78W/2L/0T`（仍为 `UNVERIFIED_CLAIM`）。因此 Alperen 从“提取失败”升级为“待确认候选”，
但本轮仍不上传。Lynn 的市场微观结构、终局规划与恢复层，以及 Anhad 的自主策略，均作为
方法假设记录，不把整包弱结果外推为方法必然无效。

完整证据见 `replay_catalog/references/oss-captures-2026-09-18-method-rescan.json` 和
`src/agent/experiments/results/oss_method_rescan_20260918/decision.json`。

## 当前研究卡状态（2026-09-18，OSS dependency false-negative audit）

`CARD-OSS-DEPENDENCY-AUDIT-20260918` 已完成对既往 `no_agent_extracted` / `CRASH`
开源捕获的依赖复查，状态为 `DECIDED_ACCEPT_DIAGNOSTIC_NO_UPLOAD`。本轮没有上传。

结论：此前确实还有一条类似 mzcao7 的误判：`premaananda108/rule-agent-ecobot-v7-arena-analytics`
notebook 本身未提取到 agent，但其 attached Dataset `premaananda108/kaggricult-eco7lite`
包含多文件 agent `bots/eco7Lite/main.py`。修复 `tools/isolated_file_agent.py` 的真实模块加载后，
EcoBot v7 可运行；seed 0 双座位对 V46 为 0W/0D/2L，0 crash，因此不进入 release gate。
其他带 Dataset 的 `no_agent_extracted` 条目经复查更像分析/遥测/可视化资产，不是漏掉的提交包。
证据见 `src/agent/experiments/results/oss_dependency_audit_20260918/decision.json`。

## 当前研究卡状态（2026-09-18，latest OSS refresh vs V46）

`CARD-OSS-20260918-LATEST-V46-SCREEN` 已完成最新公开代码刷新、入库去重和 V46
准入筛选，状态为 `DECIDED_NO_UPLOAD_NO_CANDIDATE_BEATS_V46`。本轮没有上传。

新增/更新来源：`mzcao7/kaggriculture-2476-8-peak-lightgbm-xgboost`、
`yeshawang/kaggriculture-agent-evolution-public-notebook`、`degnonguidi/best-agent-ranking`
和 `georgymamarin/kaggriculture-what-2600-farms-do-differently`。`degnonguidi` decoded
`main.py` SHA 与上一轮已筛的 Ahmed V48 相同；`yeshawang` 与上一轮 Evgen 相同；`georgymamarin`
未提取到 loadable agent。`mzcao7` 的 notebook-only 提取缺少 Kaggle Dataset 资产
（`router_base.py` / `ensemble.json` / `actions.json` 等），因此 isolated seed-0 fingerprint
出现 `RuntimeError isolated agent pipe failed`。随后抓取公开 Dataset
`mzcao7/kaggriculture-lightgbm-xgboost-agent` 后，完整资产版可运行，但 seed 0 双座位对 V46
为 0W/0D/2L，不进入 release gate。它没有上传价值，但其 late-game route selector 结构已记录为
`MODELING.md §D.3` 的方法线索。
证据见 `replay_catalog/references/oss-captures-2026-09-18-latest.json` 和
`src/agent/experiments/results/oss_20260918_latest_v46_screen/decision.json`。

## 当前研究卡状态（2026-09-18，Stable top-50 high-quality replay census）

`CARD-STABLE-TOP50-HQ-REPLAY-CENSUS` 已决定为 `DIAGNOSTIC_ACCEPT_DATA`，class=`DIAGNOSTIC`，
`submission_capable=false`。观察：`Majkel1337` 已在榜首停留多日，且不像短时藏分包；
这启发我们不要只看某个榜首名字，而应重点关注 **top-50 且持续在榜至少 2 天** 的稳定高位队列。
这些队伍长期暴露在 public pool 中，回放更丰富、对局分布更接近真实强者生态，比一次性高分截图或
刚公开的 clone 包更适合作 reference cohort。假设：稳定高位队列的优势不是单一开局旋钮，而是
经济骨架、市场时序、尾部风险控制和对复制人 field 的适应；其弱点更可能出现在 top cohort 互打、
大分差败局或重复尾部状态，而不是随机小分差、同族镜像或坏种子。

本卡只做数据与诊断，不改 production、不上传、不训练模型。目标是建立两份高质量 replay 样本：
1. 稳定 top-50 cohort：用至少两个相隔 ≥2 天的 `leaderboard-*.json` 快照，经
   `tools/stable_leaderboard_cohort.py --top 50 --min-days 2` 生成候选队列；Majkel1337
   只是该 cohort 的一个高优先级成员。
2. cohort 聚焦样本：扫描稳定队伍当前 leaderboard-active submission 的最近 public episodes，
   保留多场败局，优先大分差；若败局稀少，记录 wins/draws/losses-in-scan 和未满足原因。
3. cohort 互打/高质量败局样本：稳定 cohort 或当前 top-10 中 top 席位大分差落败，且赢家也属于
   stable/top cohort 时优先保留；如果 cohort-vs-cohort 败局不足，降级为“top seat 大分差败局”，
   但必须在 catalog 里标明降级。

完整 preregistration 见 `src/agent/experiments/prereg/stable_top50_hq_replay_census.json`。
采样规则必须带 `captured_at/source/kind`，并使用
`tools/sync_top_replays.py --losses-per-team ... --min-loss-margin ... --require-winner-top`
或同等命令。新增工具过滤条件已支持 `loss_margin`、winner-in-top、repeatable
`--team-id` 与 repeatable `--team-name-contains`；旧 `--focus-team` 仅作后向兼容别名，
新命令不得依赖它。
所有 replay raw 必须通过 `tools/replay_catalog.py audit` 或等价 manifest/hash 检查后才能分析。

验收指标：至少输出一个冻结 reference manifest、一个 phase/action profile、一个 weakness/opportunity
摘要；摘要只能写 observation 和 falsifiable prediction，不能写成“打赢 Majkel”或上传授权。
若扫描预算内 stable cohort 大分差败局或 cohort/top-10 互打败局不足，卡仍可
`DIAGNOSTIC_ACCEPT_DATA_GAP`：这本身说明需要扩大 scan_limit、放宽 winner-in-cohort 过滤，
或改用稳定高位队伍的胜局/近败局做优势画像，而不是编造弱点。

### 诊断执行结果（2026-09-18）

两份冻结榜单生成 7 个 stable top-50 队伍，时间跨度 4.64 天；当前只读查询中 6 个仍在
top-21，`THIRD FARM CLUB` 已离开该边界，按预注册没有扩大扫描。6 队共扫描 37 场 public
episode，保留 12 场分差至少 500 且赢家也在当前查询边界内的 top-seat 败局，分差范围
`1580..14372`。原始 35 局已生成 reference catalog，并通过
`REPLAY CATALOG OK: 35 episodes`。

profile 的描述性结果是：12 条败局座位均在 day 6 到达 `CREW_8/HERD_10/LAND_2`，
`CREW_10` 中位 day 8.5，`CROPS_40/LAND_3` 中位 day 9，清算中位 day 27；
day4→day10 的宏动作两两中位相似度为 0。它只证明样本有可分析的阶段/动作差异，
不证明任何分支的因果价值，也不是活对手闭环。

证据：`replay_catalog/references/stable-top50-hq-2026-09-18.json`、
`stable-top50-hq-selection-2026-09-18.json`、两个 profile 和
`src/agent/experiments/results/stable_top50_hq_replay_census/`。

卡级决定为 `DIAGNOSTIC_ACCEPT_DATA`。这张卡建立了可审计 reference panel，但连续诊断卡
之后不自动登记下一张非生产 `PLAN_READY`；下一步必须先做 portfolio synthesis，唯一候选问题是：
能否在 day6→day9 或 day27 liquidation 的可观测分歧中定义一个单一 option family，
保留父包 continuation，并用新鲜活对手 H2H 证明非劣/增益。当前不授权 production、上传或 restore。

## 当前研究卡状态（2026-09-18，OSS V46 successor screen）

`CARD-OSS-20260918-V46-SCREEN` 已完成最新公开代码刷新、入库去重和 source-locked V46
直接筛选，状态为 `DECIDED_NO_UPLOAD_NO_CANDIDATE_BEATS_V46`。本轮没有上传。

Kaggle code 列表使用 `--search kaggriculture` / `dateRun`。本轮 12 个来源写入
`replay_catalog/references/oss-captures-2026-09-18.json`，其中 7 个提取到 loadable
agent：Ahmed V48、Ahmed V47、Salem 2900、Aurax7 v7、Evgen、Anhad、Lynn v2。
Xman auto top1、tetsutani shop-aware、Alperen earlier-sales、Chaimaa competition 和 haodou
notebook 未提取到 loadable agent 或更像分析/方法 notebook。

由于 V46-family 代码已证实受 Python hash/order 和模块级状态影响，本轮 H2H 使用
`tools/oss_reload_h2h.py`：固定 `PYTHONHASHSEED=0`，并对 `IsolatedFileAgent` 使用
`reload_on_reset=True`。4-seed smoke 对 V46：V48/V47/Evgen 均 `0W/4D/0L` seed clusters；
Salem 2900 为 `0W/0D/4L`；Aurax7 v7、Anhad、Lynn v2 均为 `1W/0D/3L`。考虑 V47/V48
是同作者后继，又各自扩到 16 个新 seed：V48 vs V46 `6404–6419` 为 `0W/16D/0L`
seed clusters，game 层 `3W/26D/3L`；V47 vs V46 `6420–6435` 同为 `0W/16D/0L`
seed clusters，game 层 `3W/26D/3L`。两者都没有严格优于 V46，上传门未触发。

完整结果见 `src/agent/experiments/results/oss_20260918_v46_screen/decision.json`。

## 自研搜索重启：累积式群体搜索（2026-09-17 夜，脚手架 + gen1）

**正确性修复（跨所有 H2H 评测，已固化进 `tools/pop_search.py`）**：实测 V46 是
**非确定**的——逻辑用 set/dict 迭代序、字符串 hash 每进程随机，同 seed 自对弈跨进程
结果翻转（seed 6299 三种结果）。修复＝评估前 `os.environ['PYTHONHASHSEED']='0'`
（子进程启动前）+ `IsolatedFileAgent(reload_on_reset=True)`（V46 无 `reset_sessions`，
复用解释器会跨局泄漏 `_RACE_STATE` 等）。历史 H2H 都没钉 hash ⇒ 支配级结论稳健、
**边际结论（~0.2% 效应）存疑**。

**方向（对治"变量空间错 / 信号稀疏 / 不累积"三条病灶）**：以 V46 为源锁定底盘，
变异器在 day6-9 扩张窗口改宏决策，对冻结考官取逐局 reward delta，保留最优载体迭代。
正确性已验证：no-op≡base（delta 0.0）、负控 drop_market −168501、多进程 4 workers 跑通。

**gen1 首代（对 V45，4 seeds，未确认）**：`hire_d6_n1`（day6 多雇 1 人）= **+349.25
（4W/0D/0L）**、`hire_d7_n1`=+223.5；`hire_d6_n2`=−417.5、`hire_d8_n1`=−1757.75。
land 维度全崩（买地"现金一够就买"，无免费空间；`land_shift` 变异语义待改成"按原
step 平移"）。⇒ 当时记为候选方向，但**已被 32-seed 确认否决**（见下）。

**gen1 确认（对 V45，32 seeds，含 noop 基线 + 配对位移）——+349 是假信号**：
`noop`（base V46）vs V45 = +670.47；`hire_d6_n1` vs V45 = +646.59；**配对位移
hire_d6_n1 − base = −23.875（0W/0D/32L，32/32 seed 全负）**。`hire_d6_n2`=−747、
`hire_d7_n1`=−29.125。⇒ **V46 的 day6 雇工日程已是最优，单参数雇工/买地扰动 0/N
（符合历史 0/N 模式）**。教训：任何"vs 异构考官"的绝对 delta 都不能当增益，必须与
base 同 seed 配对取位移。harness 本身正确（配对位移揪出了假信号）。

**Next**：单参数 hire/land 方向关闭。要累积搜索出增益必须往**联合扰动 / 新动作类别 /
新维度（作物配比、动物配比）**走；或回到吸收 OSS。本方向尚未正式预注册，无合格
`PLAN_READY`。

## 当前研究卡状态（2026-09-17，Expansion option extraction DIAGNOSTIC）

`CARD-EXPANSION-OPTION-EXTRACTION` 已决定为 `DIAGNOSTIC_REJECT`，class=`DIAGNOSTIC`，`submission_capable=false`。
预注册时 `status=PLAN_READY`，distance_to_upload：至少两张卡，本卡只设计 option 空间，下一张卡若接受则
需先过 Stage P 非劣才考虑上传。

承接 `CARD-EXPANSION-RECONNECT-CONTRACT`（class=`FOUNDATION`，
`DECIDED_ACCEPT_FOUNDATION_CONTRACT_ONLY`，fail-closed 接口 `start_step=144` day6、
`candidate_end_step=216` day9、`reconnect_check_step=216`，父包 continuation 默认
`216..719`）。当前合成已确认：V46 recent-5 / top-live refresh 在 day 6 都到达
`LAND_2`/`HERD_10`，缺口只在 day6→day9 的 `CREW_8`/`LAND_3`/`CROPS_40` 转换。
`base_main_commit=4c73e097`，在独立 worktree `D:/project/Kaggriculture.opt-ext` 的
`exp/win/expansion-option-extraction` 分支执行，不抢占共享 main 目录。

本卡唯一问题：是否存在至少一个 day6 start_state（从已审计 V46 recent-5 5 条，id
[109930087, 109935614, 109935956, 109938194, 109938804] 提取）映射到一个
top-live-compatible 144..216 前缀（从已审计 top-live refresh 5 条提取，共 5×5=25 组合），
使得该 prefix 替换后在 day9 216 步同时通过：
(a) reconnect_gate_per_candidate（missing_fields=0，required_fields_present，
parent_continuation_compatible：无负 shed/seed、无未知位置工人、作物 planted_day 不超过 step、
畜群喂食断档不超过 1 day、市场订单前缀不破坏 V46 原生 step216 连续性）；
(b) delta_proxy_gate_per_candidate：在 ENGINE-1.32.7 冻结 BASE 价格表（WHEAT 25、CARROT 35、
TOMATO 60、STRAWBERRY 120、MELON 250、EGG 50、MILK 160、WOOL 200、FERTILIZER 100）
下的 lower-bound proxy（projected_delta - v46_control_delta >= +1000 coins）。
proxy = money + shed*BASE + carried*BASE + seeds*BASE；刻意不含市价、作物肥效、畜群喂养红利、
后续镇店解锁等动态，不构成胜率或公开榜收益。

卡级决策规则：input_audit_gate AND extraction_gate AND candidate_count_both_gates_pass>=1
才接受为 `DIAGNOSTIC ACCEPT`，否则 `DIAGNOSTIC REJECT`。
接受=下一步可以预注册 PRODUCTION_CANDIDATE（冻结该具体 prefix 为唯一变化，过新鲜 seeds 的
Stage P→Stage S，promotion_control 至少为 ART-OSS-PIPE7-REPAIRED-ISOLATED=56280528 加当时槽内最强）。
拒绝=早扩张相位差证明不能局部化，必须改 portfolio 去其他相位差（终清算、镇店解锁、
羊/毛持有时序、肥一次性投入），不能把 144..216 整段 rewrite 直接登记为 PRODUCTION_CANDIDATE。

**硬禁：** 不准上传；不准改 production/main.py/actions.json/strategy 参数；
不准跑闭环新对局/消耗 fresh seeds；不准用终局 final_money 选候选项；
不准把 delta_proxy_gate_pass 声称成胜率/公开榜收益；不准断言相位差被"解释"或"填平"。

完整预注册见 `src/agent/experiments/prereg/expansion_option_extraction.json`。
实验目录 worktree：`D:/project/Kaggriculture.opt-ext`（分支 `exp/win/expansion-option-extraction`）。
预算：0 新 episodes、25 组合诊断枚举、单进程、≤30 分钟、≤4 GiB。
交付：`tools/expansion_option_extraction.py` +
`src/agent/experiments/results/expansion_option_extraction/summary.json` + `decision.json`。

---


### 诊断执行结果（2026-09-17）

`tools/expansion_option_extraction.py` 执行完毕。输入审计：
`input_audit_gate_pass=True`（完整 replay catalog 审计通过：V46 `REPLAY CATALOG OK: 86 episodes`，
top-live `REPLAY CATALOG OK: 160 episodes`；raw root 见 summary.json）；
抽取门 `extraction_gate_pass=True`（V46 day6 start 5/5，top-live 前缀 5/5 抽取成功，
episode 列表见 summary.json）。候选枚举 `25=5×5` 组合。

候选门统计：
reconnect_accept_n=0,
delta_gate_pass_n=0,
both_gates_pass_n=0.
Fail-closed 主要拒因：negative_money=20, SELL=5。

**卡级决策：`DIAGNOSTIC_REJECT`。**
DIAGNOSTIC_REJECT = `input_audit_extraction_gates` 与 `both_gates_pass>=1` 的合取不成立：top-live 144..216 verbatim 前缀套到 V46 day6 start state
在 fail-closed 规则下全部违反：
- 20/25 `negative_money`：top-live 前缀现金成本画像显著高于 V46 day6 start reserve，保守核算（BUY 上限价/SELL 基价地板）中途现金 < 0。
- 5/25 `SELL short`：top-live 前缀假设的 shed 商品在 V46 start shed+carried 总量中不足以覆盖卖出量。

这明确证明：**不存在一条整段 verbatim top-live 144..216 action-window 能以 fail-closed 方式替换到 V46 最近 5 条 day6 start state 上同时满足 reconnect 合同和 ≥+1000 coins 的 lower-bound 代理增益。**

硬禁继续有效：不准上传；不准改 production/strategy；不准跑闭环新对局/消耗 fresh seeds；不准声称早扩张相位差已被“解释”。

**Next：`STOP_AND_REPORT_PORTFOLIO_SHIFT_NO_LOCAL_EXPANSION_OPTION`。**
早扩张相位差不可局部化为“整段 top-live 前缀 verbatim 替换”。下一张 PRODUCTION_CANDIDATE 不能登记为 144..216 整段 rewrite。
Portfolio 必须转去其他相位差候选方向：
1. 终局清算 liquidation（endgame shed/未熟作物/肥 one-shot delta）
2. 镇店 unlock 调度（3 号/4 号 town 解锁与高价值商品价差时间窗）
3. 羊/毛持有时序（WOOL/MUTTON 路径 vs 早购畜群与饲料压力）
4. 化肥一次性投入 delta（FERTILIZER 集中投入 vs 分段投入的净收益代理）
先做 portfolio synthesis，不急于登记下一张 PLAN_READY。

随后把 `src/agent/experiments/results/expansion_option_extraction/` 全部内容、
`tools/expansion_option_extraction.py`、本 RESEARCH.md 更新、
`src/agent/experiments/prereg/expansion_option_extraction.json` 一并
提交为 `experiment(...)` 提交；不推送到 main，不改动共享主目录。


## 当前研究卡状态（2026-09-17，V46 deep tail refresh）

`CARD-V46-DEEP-TAIL-REFRESH` 已决定为
`DECIDED_CONFIRM_PREVIOUS_REJECT_COARSE_ONLY`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。触发证据是 episode listing 快照
`replay_catalog/references/v46-pipe7-episode-snapshot-2026-09-17T0535Z.json`
（captured_at **2026-09-17T05:35:17.513231+00:00**）相对 05:03 快照新增三场
V46 public loss：`109928242=-482`、`109930087=-939`、`109935956=-1880`。
其中 `-1880` 比此前已分析的 `109915729=-1208` 更深，足以打开一次预注册复核；
这仍只是 replay-window 证据，不是 publicScore 收敛、V46 强弱或路线成败结论。

本卡唯一问题：这三场 fresh loss 是否共享同方向、局部、现金尺度足够且可接回 V46
父包 continuation 的机制家族，从而推翻旧的无局部重复家族结论。完整合同见
`src/agent/experiments/prereg/v46_deep_tail_refresh.json`。同步当前 API 窗口后，
`replay_catalog/submissions/56289850.json` audit 通过：`REPLAY CATALOG OK: 86 episodes`。
分析工具见 `tools/v46_deep_tail_refresh.py`，summary/decision 分别见
`src/agent/experiments/results/v46_deep_tail_refresh/summary.json` 与
`src/agent/experiments/results/v46_deep_tail_refresh/decision.json`。

结果：fresh-only 有 13 个重复粗信号，其中 4 个可见价格/request 粗门命中：
WHEAT buy cash `ours_more`、WOOL sell cash `ours_more`、STRAWBERRY sell cash
`ours_more`、WHEAT sell cash `ours_more`。但它们都是整局聚合相关，不是局部
continuation-preserving intervention；主要方向是“我方买/卖得更多但仍输”，三场均无
pre-final shed/inventory leftover delta，两个 final market order list 完全相同，第三个
只是同一批 final orders 顺序不同。最大败局 `109935956=-1880` 在 step 288 已经落后
`-1732`，更像非局部轨迹分歧而不是终局市场小补丁。结论：深尾部窗口确认旧的
no-local-family reject，不登记生产候选、不改 production、不上传。

同步过程中 API 又出现两个额外 loss：`109935614=-1023`、`109938804=-240`；它们在
预注册之后才进入当前 catalog，已在 decision 中标为 `non_decision_extra_loss_episodes`，
不得用于追认本卡阈值。由于它们没有超过本卡的 `-1880` 深尾部，也未形成已知同状态族重复，
当前仍为 `STOP_AND_REPORT_NO_PLAN_READY`。继续等待更多公开局或新的定性失败；
不得因 V46 publicScore 波动提前宣称收敛、最终强弱或自研成果。

等待复核：`replay_catalog/references/v46-pipe7-episode-snapshot-2026-09-17T0556Z.json`
（captured_at **2026-09-17T05:56:29.667035+00:00**）相对 05:35 快照只新增
V46 `109935614=-1023`、`109938194=+1031`、`109938804=-240`；两场新增 loss
均未超过 `109935956=-1880`，且正是上一段已标记的 post-prereg non-decision extras。
Pipe7 同窗新增 `109937024=-535`、`109940268=-504`。本次复核不满足开新 V46
loss-attribution 卡或上传条件，状态保持 `STOP_AND_REPORT_NO_PLAN_READY`。

Top-live 刷新：`replay_catalog/references/top-live-refresh-2026-09-17T0600Z.json`
（captured_at **2026-09-17T05:59:40.672116+00:00**）同步 top 5、每队最近 1 条
public replay，catalog audit 通过：`REPLAY CATALOG OK: 160 episodes`。阶段侧写见
`replay_catalog/references/top-live-phase-profile-2026-09-17T0600Z.json`，派生 synthesis
见 `src/agent/experiments/results/top_live_20260917_refresh_synthesis/summary.json`。
相对 05:17 小样本，稳定信号仍是 top-live seat 全部在 median day 6 达到
`CREW_8`/`LAND_2`/`HERD_10`，并在 day 8-9 左右达到 `LAND_3`/`CREW_10`/`CROPS_40`；
06:00 样本中 `CROPS_20` 与部分 `CROPS_60` 更早，但这仍是描述性小样本。结论：
该线索是早扩张 trajectory bundle，不是单一 continuation-preserving 变量；下一步若要推进，
必须先隔离一个具体 trigger/action/reconnect 合同（资金、库存、位置、雇工、任务、后续市场订单），
否则不登记 `PLAN_READY`，不上传。

同口径 V46 对照已正式化，替代早先本地 scratch：selection 见
`replay_catalog/references/v46-recent5-phase-selection-2026-09-17T0608Z.json`，profile 见
`replay_catalog/references/v46-recent5-phase-profile-2026-09-17T0608Z.json`，synthesis 见
`src/agent/experiments/results/top_live_v46_reconnect_synthesis_20260917/summary.json`。
这份对照显示：V46 recent-5 和 top-live 都在 day 6 达到 `LAND_2`/`HERD_10`，因此缺口不是
“更早第二块地/初始畜群”单点；稳定差异集中在 day 6 到 day 9 的
`CREW_8`/`LAND_3`/`CROPS_40` 转换，V46 recent-5 median 为 `CREW_8` day 8、
`LAND_3`/`CROPS_40` day 11，而 top-live refresh 为 `CREW_8` day 6、
`LAND_3`/`CROPS_40` day 8-9。该转换同时改变 hire、种植密度、第三块地时机、
路径、现金 reserve 与后续市场订单，仍未隔离成单一可回接变量。当前最窄的未来问题只能是
“day6→day9 expansion reconnect checker / option extraction”诊断设计；尚无合格
`PLAN_READY`，更无上传权限。

源码静态复核见
`src/agent/experiments/results/top_live_v46_reconnect_synthesis_20260917/source_static_probe.json`：
V46/Pipe7 isolated package 都以 `_ROUTES` 磁带为扩张行为主体，`_router` 只在
day6/day27 边界选择 route；显式 wrapper 覆盖 budget、opening、race、sale advance、
terminal、grain/feed/planting 和局部 route repair，但没有命名的
`CREW_8`/`LAND_3`/`CROPS_40` 或 day6→day9 expansion policy hook。因此不能把当前差异
简化成改一个阈值或常量；若继续，必须先做 reconnect checker/option extraction 的基础诊断，
而不是直接实现生产候选。

## 当前研究卡状态（2026-09-17，Pipe7 opening microstructure）

`CARD-PIPE7-OPENING-MICROSTRUCTURE` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_STEP0_TRANSFORM`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。正式 portfolio synthesis：最近 V46 loss
refresh / tail refresh 连续确认“无局部重复可部署机制家族”，继续扩大该诊断 lane 只会消费已看过
公开败局；Pipe7 race mirror 与 race-lost 两张自研生产候选均在 instrumentation 面板无行为差异；
sale advance 在 V46 module attribution 中不是下一条强信号。当前最有价值的问题转为 V46/Pipe7
opening wrapper 的最小可审计差异：能否在冻结 Pipe7 repaired 父包上，用自研、fail-closed 的
三步 WHEAT opening microstructure 取得可部署增量。

本卡唯一变化：标准配置下，若父包 step 0 正好输出
`BUY WHEAT 5 / BUY WHEAT 10 / SELL WHEAT 60`，候选改为 `BUY WHEAT 7 / SELL WHEAT 2`；
step 1 仅在父包 market 前缀正好为 `SELL WHEAT 13 / BUY WHEAT 5` 时删除此前缀，并在
现金 `>=2860` 时 prepend `BUY WHEAT 30`；step 2 仅在本 wrapper 自己于 step 1 安排 pressure buy
后 prepend `SELL WHEAT 30`。除此之外不改 race、sale advance、route、terminal planner、
product scope、horizon、parent fallback 或后续 market rule。完整合同见
`src/agent/experiments/prereg/pipe7_opening_microstructure.json`。

预注册 splits：instrumentation `6252–6255`，Stage P train `6256–6263`，Stage P validation
`6264–6271`，Stage S holdout `6272–6279`，Pipe7 promotion `6280–6295`，双座位。Stage P
判据为显式非劣；Stage S 和 Pipe7 promotion 才要求严格增益。任何门失败即
`STOP_AND_REPORT`，不上传；全部门和 release checklist 通过后才允许自主上传。

结果：候选构建通过，父包 SHA-256 匹配 `5f558cd3...8b95d0`；instrumentation
`6252–6255` 对 Tschinkel、King、Two Coins 双座位共 24 局全部 `DONE/DONE`，hard failures
0，`opening_errors=0`。候选在 step 1/2 有行为差异（4/4 seed clusters，48 个同协议动作差异），
但预注册硬门要求的 step 0 exact opening transform 为 0/4 seed clusters；说明当前 Pipe7 父包到达
本 wrapper 时已经是 post-transform action shape，本卡没有实现声明的单一三步 opening microstructure。
因此停止在 instrumentation，Stage P/validation/Stage S/Pipe7 promotion 全部未读并关闭；不改 production，
不打包，不上传。证据见
`src/agent/experiments/results/pipe7_opening_microstructure/decision.json`。
当前 `STOP_AND_REPORT`，没有新的 `PLAN_READY`。

## 当前研究卡状态（2026-09-17，V46 tail loss attribution）

`CARD-V46-TAIL-LOSS-ATTRIBUTION` 已决定为 `DECIDED_CONFIRM_PREVIOUS_REJECT`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。Portfolio 判断：V46 public 窗口新增两个定性更强的尾部败局
（`109915262=-178`、`109915729=-1208`），其中 `-1208` 已超过此前最差 `-710`；
这是真正新证据，足以打开一次有界复核，但仍不能用 publicScore 当收敛或强弱证明。可复用资产是
审计通过的 `replay_catalog/submissions/56289850.json`、旧两张 V46 loss attribution 负结论、
raw replay、现有 replay action 归因工具，以及 Problem Map 的 `MARKET-01` / `SCHED-01` /
`VALUE-01` / `EVAL-01` 合同。

本卡不改 production、不上传、不消耗新 seed。唯一问题：新增两个尾部败局是否共享同方向、局部、
现金尺度足够且可接回父包 continuation 的机制家族，并因此推翻旧的
`DECIDED_REJECT_NO_LOCAL_REPEATED_FAMILY` / `DECIDED_CONFIRM_PREVIOUS_REJECT`。若没有，记录
`CONFIRM_PREVIOUS_REJECT`，`STOP_AND_REPORT`，不登记新的 `PLAN_READY`。完整合同见
`src/agent/experiments/prereg/v46_tail_loss_attribution.json`。

结果：catalog audit 通过；工具见 `tools/v46_tail_loss_attribution.py`，summary 见
`src/agent/experiments/results/v46_tail_loss_attribution/summary.json`，decision 见
`src/agent/experiments/results/v46_tail_loss_attribution/decision.json`。tail-only 有 3 个重复信号；
唯一粗门命中是 WHEAT visible sell cash `ours_less`，在 `109915262` 为 `-859`、在
`109915729` 为 `-257`。该信号能覆盖 `-178`，但不能覆盖真正打开本卡的 `-1208` 尾部 margin；
两场 final market order list 均与对手完全相同，且没有 pre-final shed/inventory leftover delta。
结论：新增尾部败局没有推翻旧的无局部重复机制家族结论，当前 `STOP_AND_REPORT`，
没有新的 `PLAN_READY`。

## 当前研究卡状态（2026-09-17，V46 loss refresh attribution）

`CARD-V46-LOSS-REFRESH-ATTRIBUTION` 已决定为
`DECIDED_CONFIRM_PREVIOUS_REJECT`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。Portfolio 判断：V46 public 窗口新增 7 场公开局，其中 3 场新小负
（`109888341=-68`、`109889419=-615`、`109890106=-482`）。这是真正新增证据，但旧五场
败局已经被 `CARD-V46-PUBLIC-LOSS-ATTRIBUTION` 消费，不能重命名为 fresh。可复用资产是审计通过的
45 局 V46 catalog、旧归因工具/结论和当前 raw replay。备选方向是继续等待或采样 top/live；
由于新增败局已经存在，优先做一次严格的 refresh attribution 来判断旧的“无局部重复家族”
结论是否被推翻。

本卡不改 production、不上传、不消耗新 seed。唯一问题：新增三场败局里是否至少两场共享同方向、
局部、现金尺度足够的机制家族，并在合并旧五场后形成比旧结论更干净的 production-candidate
入口。若没有，记录 `CONFIRM_PREVIOUS_REJECT`，`STOP_AND_REPORT`，不登记新的 `PLAN_READY`。
完整合同见 `src/agent/experiments/prereg/v46_loss_refresh_attribution.json`。

结果：catalog audit 通过；工具见 `tools/v46_loss_refresh_attribution.py`，summary 见
`src/agent/experiments/results/v46_loss_refresh_attribution/summary.json`。新增三场败局确实产生
若干重复 sell/buy request 与可见价格 delta，但不满足 refresh gate：三场均无终局前
shed/inventory leftover delta，且每场本方 final market order list 与对手相同。尤其
`109888341` 显示大量正向 sell delta 却最终仍输 `68`，说明该工具层指标是 replay 相关、
不是可实现现金机会。结论：旧卡 `DECIDED_REJECT_NO_LOCAL_REPEATED_FAMILY` 被新增样本确认，
当前 `STOP_AND_REPORT`，没有新的 `PLAN_READY`；除非后续出现定性不同的败局，不再扩大
V46 loss-attribution 诊断。

## 当前组合判断（2026-09-17，no PLAN_READY）

当前 `STOP_AND_REPORT`，没有合格 `PLAN_READY`。最新线上只读观察：
Kaggle CLI 于 **2026-09-17T05:03:18.897539+00:00** 显示 latest-two 仍为
V46 `56289850` 与 Pipe7 `56280528`，publicScore 分别为 `2809.8` / `2675.5`，
今日剩余 4 次提交；证据见
`replay_catalog/references/submissions-2026-09-17T0503Z.json`。这是动态观察，不是收敛、
失败或 promotion gate；早期 V46 低分属于未收敛、对局不足的 publicScore 观察，不得提前
用作 V46 弱于 Pipe7 或路线失败的结论。V46 replay catalog 已增量同步并审计通过，当前覆盖
80 局（79 public + 1 validation self-play），公开窗口为 `62W/2D/15L`，win rate
`0.7975`。本轮新增 API 窗口缺失 raw 9 局并已下载，新增 public 败局为
`109918367=-123`、`109920675=-588`；它们没有超过已分析的 `109915729=-1208`
尾部败局，也没有单独构成比旧 tail refresh 更强的新证据。继续等待更多公开局或新的定性失败；
不得因当前 V46 publicScore 高于 Pipe7 就宣称收敛、最终强弱或自研成果。

新鲜外部参照：完整 leaderboard 快照 **2026-09-17T05:16:44.236388+00:00**
显示榜首 Majkel1337 `3180.9`，OnlyFarms rank `167`、score `2800.7`；证据见
`replay_catalog/references/leaderboard-2026-09-17.json`。随后同步当前 top 5 每队最近 1 场
public replay，`top-live` 捕获 **2026-09-17T05:17:41.541433+00:00**，当前选择集为
Majkel1337/DSM/SpaTaro/Unknown Mother-Goose/Sida Zuo，证据见
`replay_catalog/references/top-live-2026-09-17.json`；catalog audit 通过，累计 raw catalog
156 局，当前 phase profile sequences=5，见
`replay_catalog/references/top-live-phase-profile-2026-09-17.json`。该 top-live 小样本只生成
机制假设和异构参照，不是胜率 oracle、不是 leaderboard leader 闭环，也不授权上传。
派生 synthesis 见
`src/agent/experiments/results/top_live_20260917_portfolio_synthesis/summary.json`：
top-live 5 条在 `CREW_8` 上均为 day 6、`LAND_3` median day 9；V46 recent-5 对照为
`CREW_8` median day 8、`LAND_3` median day 11。这是有价值的早扩地/早雇工假设，但它是
整段 expansion tape schedule 差异，尚未隔离成单一、可回接、可闭环测试的行为增量。

Portfolio synthesis：最大瓶颈仍是没有可部署的自研单变量入口。已审计线索中，race mirror
与 race lost-window 两个 PRODUCTION_CANDIDATE 在 instrumentation 零触发；tape F1-F4 census
没有可部署分叉；V46 五场公开小负局归因没有重复、局部、现金尺度足够的机制家族；R95/R97
bounded carry 过 Stage P 非劣但 Stage S Wilson 失败；V46/V46-family 整包或公开包导入不属于
本目标自研成果。可复用资产是当前 latest-two 包身份、V46 public catalog、Pipe7 repaired
控制、Tschinkel/King/Two Coins 异构面板、tape/replay/file-agent 工具和已关闭的负结果。

最有价值的下一问题必须来自新的证据来源，而不是继续微调已关闭 lane：V46 公开窗新增
`-123/-588` 两场小负，但旧卡已用更强的 `-1208` 败局确认“无局部重复家族”。因此当前
不登记新的 loss-attribution 诊断卡；除非后续出现更差尾部、同一对手/同一状态族重复、
或新公开源码给出可隔离机制，不再扩展 V46 loss lane。下一步优先从
`top-live-2026-09-17` 的可解释差异里做有界 portfolio synthesis：只在能提出单一、可回接、
可闭环测试的自研行为增量时，才从最新 `origin/main` 新建一张 PRODUCTION_CANDIDATE；
否则继续等待。当前 synthesis 结论为 `STOP_AND_REPORT_NO_PLAN_READY`：早扩地/早雇工不能
直接登记为 PLAN_READY，因为强行提前 `BUY_LAND`/`HIRE` 会同时改变资金、库存、位置、雇工、
任务队列和后续市场订单，未满足父包 continuation 接回合同。当前不上传，不因 V46
publicScore 波动轮换。

## 当前研究卡状态（2026-09-17，V46 public loss attribution）

`CARD-V46-PUBLIC-LOSS-ATTRIBUTION` 已决定为
`DECIDED_REJECT_NO_LOCAL_REPEATED_FAMILY`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。正式 portfolio synthesis：最大瓶颈已从“V46 是否低分失败”
转为“V46/Pipe7 级别近镜像小分差能否被自研单变量拿回”。可复用资产是审计通过的
`replay_catalog/submissions/56289850.json`、V46 五场公开小负局 raw、V46/Pipe7 包身份、
此前 race/tape 负结果和 Problem Map 的 `MARKET-01` / `SCHED-01` / `VALUE-01` / `EVAL-01`。
备选方向中，继续 race trigger 已在两个 production-candidate instrumentation 面板零触发；
tape F1-F4 census 没有可部署分叉；直接上传或复制 V46 不属于自研成果。因此优先做这张有界
public-loss attribution：只问五场小分差败局里是否存在重复、局部、可实现为未来自研
PRODUCTION_CANDIDATE 的机制家族。

本卡不改 production、不上传、不读取新的随机 seed。输入固定为 V46 `56289850` 当前已审计
public loss episodes `109879815/109881854/109885085/109886164/109887244`。可证伪预测是：
若至少两场败局共享同方向的局部差异，且估计现金尺度能覆盖对应小负 margin，则登记一个未来
PRODUCTION_CANDIDATE 问题；若只得到 one-off replay 相关或非局部整包差异，则
`STOP_AND_REPORT` 且不留 `PLAN_READY`。完整合同见
`src/agent/experiments/prereg/v46_public_loss_attribution.json`。

结果：catalog audit 通过；工具见 `tools/v46_public_loss_attribution.py`，summary 见
`src/agent/experiments/results/v46_public_loss_attribution/summary.json`。五场 public loss
均为小分差（`-166/-57/-112/-710/-83`），但没有满足 gate 的局部重复机制家族：
每场本方与对手的 final market order list 相同，终局前 shed/inventory 无 leftover delta；
MILK/STRAWBERRY/WHEAT/WOOL 的 sell/buy 数量差异虽有重复，但方向和按可见价格估算的现金含义
混杂，且多场出现“我方估算卖得更多但仍输”的情形。结论是这些差异只支持 replay 相关诊断，
不支持反事实价值或未来 production candidate。当前 `STOP_AND_REPORT`，没有新的 `PLAN_READY`。

## 当前研究卡状态（2026-09-17，Tape fork trigger census）

`CARD-TAPE-FORK-TRIGGER-CENSUS` 已决定为 `DECIDED_ACCEPT_DIAGNOSTIC_NO_STAGE1_ENTRY`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。Portfolio 判断：最大瓶颈已经从 race-family 单点机制转为自研分叉选择本身。
两个 race 生产候选均在异构 instrumentation 面板零触发，继续调同类 trigger 不会降低不确定性；`STRATEGY.md`
要求 Stage 1 tape 搜索前先测 F1–F4 的触发率与价值代理。可复用资产是
`CARD-OFFLINE-TAPE-FACTORY` 录回放、`tools/tape_factory.py`、`tape_ood.py`、IsolatedFileAgent
和 Tschinkel/King/Two Coins 异构面板。

本卡不实现候选、不跑 Stage 1 beam、不改 production、不上传。唯一工作是用 root `main.py` 生产行为，
fresh seeds `6248–6251`、三异构对手、双座位共 24 局，记录 submitted-action tape 的 F1 首两店、
F2 yarn flag、F3 终局 plan、F4 后续 shop unlock 次数、route/OOD 标签、reward 和 margin dispersion。
若某个 fork family 覆盖至少 4 个 seed cluster 且 margin dispersion 非零，则只登记为下一张
PRODUCTION_CANDIDATE 的优先入口；否则 `STOP_AND_REPORT`。完整合同见
`src/agent/experiments/prereg/tape_fork_trigger_census.json`。

结果：survey `6248–6251` 对 Tschinkel/King/Two Coins 双座位共 24 局全部 DONE/DONE，
hard failures 0、`unknown_plan0=0`。Exact F1 shop-pair family 每个只覆盖 1 个 seed cluster；
F2/F3/F4 聚合虽然覆盖 4 个 seed cluster 且 margin dispersion 非零，但本批分别是常量
`yarn=False`、`final=True`、`F4 count=6`，不能作为可部署分叉选择。诊断接受为有效普查，
但不打开 Stage 1，不登记新的 `PLAN_READY`。证据见
`src/agent/experiments/results/tape_fork_trigger_census/survey.json`。

## 当前研究卡状态（2026-09-17，Pipe7 race lost planned-window）

`CARD-PIPE7-RACE-LOST-PLAN` 已决定为 `DECIDED_REJECT_INSTRUMENTATION_NO_LOST_RACE_OR_BEHAVIOR`，class 为 `PRODUCTION_CANDIDATE`、
`submission_capable=true`。Portfolio 判断：最大瓶颈是 V46 race-family 诊断只定位到整段 race layer，
而 `CARD-PIPE7-RACE-MIRROR` 的 step-1 mirror 单变量候选在 instrumentation 完全不触发；剩余最小可审计变量
是 Pipe7 与 V46 的 `_race_lost` 语义差异。可复用资产是 Pipe7 repaired 冻结父包、
V46/Pipe7 race diff、race-mirror 负结果、同观察 file-agent paired 工具和异构 Tschinkel/King/Two Coins 面板。

本卡只问一个问题：把 Pipe7 broad lost-race trigger 换成 planned-window preemption trigger，是否能避免
误触发 horizon 24，同时保留真正被对手抢在计划销售前的 sale race 反应。唯一变化是覆盖 `_race_lost`：
候选仍先计算 Pipe7 原有 public-state broad evidence，但只有当 same/near-window `step-1..step+4`
没有计划销售、且 `step+5..step+23` 有计划销售时才返回 true。不改变 mirror、opening、sale advance、
clone predicate、horizon 值、race state、reserve 实现、route、terminal planner、product set 或 parent fallback。

预注册使用 fresh seeds `6204–6247`：instrumentation `6204–6207`、Stage P train
`6208–6215`、validation `6216–6223`、Stage S `6224–6231`、Pipe7 promotion `6232–6247`，
双座位；validation/holdout/promotion 在前序门通过前保持未读。Instrumentation 必须看到 lost-race evidence
和同协议行为差异；Stage P 是显式非劣，Stage S 和 Pipe7 promotion 是严格 Wilson 门。完整合同见
`src/agent/experiments/prereg/pipe7_race_lost_plan.json`。

结果：instrumentation `6204–6207` 对 Tschinkel/King/Two Coins 双座位共 24 局全部 DONE/DONE，
hard failures 0、`rlp_errors=0`，但 `broad_evidence_seed_clusters=0`、
`strict_planned_seed_clusters=0`、同协议行为差异 0。门禁失败，未读取 Stage P、validation、
Stage S 或 Pipe7 promotion seeds；production、package、上传均未改变。证据见
`src/agent/experiments/results/pipe7_race_lost_plan/instrumentation.json`。当前 `STOP_AND_REPORT`，
没有新的 `PLAN_READY`；race-family 的两个最小可见变量在异构 instrumentation 面板均不触发，下一步应重新做
portfolio synthesis，而不是继续在相同面板上微调 race 触发。

## 当前研究卡状态（2026-09-17，Pipe7 race mirror）

`CARD-PIPE7-RACE-MIRROR` 已决定为 `DECIDED_REJECT_INSTRUMENTATION_NO_MIRROR_OR_BEHAVIOR`，
class 为 `PRODUCTION_CANDIDATE`、`submission_capable=true`。Portfolio 判断：最大瓶颈是 Pipe7 仍为当前发布硬门，而 V46 尚未产生已收敛的公开窗结论：
本地 direct H2H 强，但 2026-09-17T01:12:16.1088270Z 公开分只是未收敛动态快照，不能据此判定 V46 弱于 Pipe7，
也不能替代 Pipe7 发布硬门或把 V46 整包当候选。可复用资产是 Pipe7 repaired 冻结父包、`CARD-V46-MODULE-ATTRIBUTION` 的 race-family 诊断、
同观察 file-agent paired 工具和异构 Tschinkel/King/Two Coins 面板。

本卡只问一个问题：在 Pipe7 repaired 上加入自研、fail-closed 的 step-1 money-mirror gate，是否能在
clone-race 场景中把既有 horizon 从 8 提前 latch 到 24，并形成可部署收益。唯一变化是：
standard config 下 `step==1` 且 `abs(own_money-rival_money)<0.5` 时，把该 player 的
`_RACE_STATE['level']` 提到既有 `_RACE_HORIZON_ESCALATED`；不改变 opening、route、sale advance、
`_race_lost`、product scope、clone predicate、reserve 实现或 horizon 数值。精确 diff 显示 V46 还改变
了 `_race_lost`，但这是另一变量，本卡不触碰。

预注册使用 fresh seeds `6160–6203`：instrumentation `6160–6163`、Stage P train
`6164–6171`、validation `6172–6179`、Stage S `6180–6187`、Pipe7 promotion
`6188–6203`，双座位；validation/holdout/promotion 在前序门通过前保持未读。Instrumentation 必须
看到至少一个 mirror-positive seed cluster 和至少一个同协议行为差异；Stage P 是显式非劣，Stage S 和
Pipe7 promotion 是严格 Wilson 门。完整合同见
`src/agent/experiments/prereg/pipe7_race_mirror.json`。

结果：instrumentation `6160–6163` 对 Tschinkel/King/Two Coins 双座位共 24 局全部 DONE/DONE，
hard failures 0、`mirror_errors=0`，但 `mirror_positive_seed_clusters=0`、同协议行为差异 0。
门禁失败，未读取 Stage P、validation、Stage S 或 Pipe7 promotion seeds；production、package、上传均未改变。
证据见 `src/agent/experiments/results/pipe7_race_mirror/instrumentation.json`。当前 `STOP_AND_REPORT`，
没有新的 `PLAN_READY`；下一步若继续 race-family，应优先把 V46/Pipe7 `_race_lost` 语义差异作为单独卡，
或先找能触发 step-1 mirror 的已审计 opponent/source panel，而不能用本卡追认。

## 当前研究卡状态（2026-09-17，V46 module attribution）

`CARD-V46-MODULE-ATTRIBUTION` 已决定为 `DECIDED_ACCEPT_DIAGNOSTIC_RACE_FAMILY_SIGNAL`，class 为 `DIAGNOSTIC`、
`submission_capable=false`。Portfolio 判断：最大瓶颈是 V46 的证据边界——本地 direct H2H
对 Pipe7 为 `16W/0D/0L`，但 2026-09-17T01:12:16Z 的公开观察仍是未收敛动态窗口，
不能据当时 V46 `1675.5`、Pipe7 `2690.1` 提前判断 V46 线上弱于 Pipe7。
这也不能把整包 H2H 直接升级为下一张自研 production card 的机制授权；后续仍需单变量、
可复现、直接过当前发布硬门的自研候选。可复用资产是冻结 V46 source `735c3703...acedb6`、Pipe7 repaired 控制、
V46/Pipe7 public completion 观察和现有 file-agent paired 工具。

本卡只做模块归因，不上传、不改 production。冻结 V46 后构造四个同源 variant：`v46_full`、
`v46_no_open`（`_ADV_PARENT=agent -> _ADV_PARENT=_OPEN_PARENT`，绕过 opening wrapper）、
`v46_no_race`（`_OPEN_PARENT=agent -> _OPEN_PARENT=_RACE_PARENT`，绕过 race wrapper）、
`v46_no_advance`（`_ADV_FROM=9999` 且 `_ADV_FRONT=False`，关闭 sale advance/frontload），
并加入 Pipe7 repaired 作为诊断锚。Fresh diagnostic seeds 为 `6152–6159`，对手为
Pipe7 direct、Tschinkel、King、Two Coins，双座位。完整合同见
`src/agent/experiments/prereg/v46_module_attribution.json`；执行工具见
`tools/v46_module_attribution.py`。

结果：320/320 diagnostic cells 完成，零 crash。对 Pipe7 direct，`v46_full` 为 `7W/0D/1L`，
`v46_no_open` 仍为 `7W/0D/1L` 但 mean margin 下降约 2.9k，`v46_no_race` 降为
`1W/0D/7L`，`v46_no_advance` 为 `8W/0D/0L`。对 Tschinkel、King、Two Coins，本小面板
均为饱和胜场，不能排名。aligned shift 相对 full V46：`no_race` 有 6 个 seed-cluster
regression；`no_advance` 没有 regression 且有 1 个 improvement；`no_open` WDL 不变但 margin
显著下降。诊断结论：承载 V46-vs-Pipe7 direct advantage 的主要是 race 家族，而不是 sale advance；
opening 对 margin 有贡献但不是当前 WDL 分辨力来源。完整证据见
`src/agent/experiments/results/v46_module_attribution/decision.json`。

解释边界：`no_race` 关闭的是整段 race layer，不是只关闭 V46 的 mirror gate，因此本卡不能授权
复制 V46 race 或上传。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`：下一步若继续，应从最新
`origin/main` 开 `PRODUCTION_CANDIDATE`，先精确 diff Pipe7/V46 race/mirror 语义，再写一个
self-developed Pipe7-based 单变量候选，用 fresh seeds、直接 Pipe7 gate 和当前 release 规则重新预注册。

## 当前研究卡状态（2026-09-17，Ahmed V46 isolated OSS challenger）

`CARD-OSS-V46-ISOLATED` 已完成 2026-09-17 最新公开代码刷新、入库去重、对 Pipe7
repaired 的直接闭环筛选、发布检查并上传，状态为 `UPLOADED_WAITING_PUBLIC`，class 事后登记为
`PRODUCTION_CANDIDATE`。本卡由操作者明确要求“线上有新代码则入库去重，能打赢 pipe-7 就上线”
触发；执行时无独立 `PLAN_READY`，因此 seed 与结论必须按本节和
`src/agent/experiments/results/oss_20260917_pipe7_screen/decision.json` 的 caveat 阅读。

Kaggle code 列表使用 `--search kaggriculture` / `dateRun` 抓取到 2026-09-17 最新批次。
`sunil123kumar/kaggriculture-wheat-microstructure` 与
`uninhibitedscholar/kaggriculture-pipe-7-market-microstructure` decoded `main.py` SHA-256
同为 Pipe7 原始不可运行 payload `3ee672a4...0d64a3`，判为 Pipe7 clone；`aasim2003`
可加载但 smoke 对 Pipe7 为 `0W/0D/4L` seed clusters；Nathan Pipe-8 原始提取仍在 line 696
`SyntaxError`；`jaxa623`、`seyitkaangunes` 和 beyond-48 notebook 未提取到 loadable agent。

唯一过门候选为
`ahmedberatozer/kaggriculture-v46-first-turn-microstructure-and-s`，decoded `main.py`
SHA-256 `735c3703...acedb6`，capture 见
`replay_catalog/references/oss-captures-2026-09-17.json`，license 仍 `UNVERIFIED`。
快速 smoke `6064–6067` 对 Pipe7 为 `4W/0D/0L` seed clusters；fresh promotion H2H
`6068–6083`、双座位、控制为 Pipe7 repaired `56280528`，结果为 `16W/0D/0L`
seed clusters、`32W/0D/0L` games、Wilson95 下界 `0.806`、0 crash。

发布检查：package `dist/sub-v46-isolated.tar.gz`，canonical v3
`4ea7b77354b051462534fd488d952b86e93502645a6341e272024d84c0915275`；
empty-dir seed-0 PASS fingerprint `2d397e9a531bf95f7be6aa084561c3c0ade20d4ce0bab0592f7666cc3065c72d`；
`boundary_scan` OK；root `smoke720` OK；`run_episode` seed `6068` 对 Pipe7 为
`DONE/DONE` 且 `101461` vs `101037`；全量 pytest `926 passed, 93 deselected`；
`submission_guard` allowed。过程中修正了
`pipe7_r95_r97_event_attribution.json` 中 Pipe7 parent `raw_sha256` 的记录错误，使其与当前
tracked source 和 canonical SHA 一致；对应契约测试 `7 passed`。

上传：`56289850`，上传时间 **2026-09-17T00:23:26.957000+00:00**。Kaggle CLI
`submissions --csv` 于 **2026-09-17T01:12:16.1088270Z** 显示 latest-two 为
`{56289850, 56280528}`、今日剩余 4 次提交，V46 已 `COMPLETE` 且 publicScore `1675.5`；
同拍 Pipe7 `56280528` 为 `2690.1`。这是未收敛动态公开榜观察，不是机制证明，
也不是 V46 线上强弱结论；不得用它提前判定 V46 弱于 Pipe7，或停止 V46 观察。
同时，V46-vs-Pipe7 本地 H2H 也不能替代当前发布硬门或证明单个 V46 机制的因果价值。
后续自研候选仍必须直接过当前有效 promotion control，并按新的预注册重新验证。
复查：Kaggle CLI 于 **2026-09-17T02:29:45.328586+00:00** 显示 V46 `56289850`
publicScore 已变为 `2687.9`、Pipe7 `56280528` 为 `2696.7`，latest-two 不变、今日剩余 4。
这直接说明 01:12Z 的 V46 低分不能作为收敛、失败或停止观察依据；02:29Z 仍只是动态公开观察，
不能替代最终收敛判断或发布门禁。证据见
`replay_catalog/references/submissions-2026-09-17T0229Z.json`。
Replay 复核：`tools/sync_submission_replays.py 56289850` 于本轮同步当前 API 窗口，
`tools/replay_catalog.py audit replay_catalog/submissions/56289850.json --raw-root replay/submissions/56289850/episodes`
通过，catalog 最初覆盖 38 局（37 public + 1 validation self-play）。公开窗口为 `31W/1D/5L`、
win rate `0.838`、我方 mean/median reward `107035/103447`、margin mean/median `14938/3092`、
最差 margin `-710`；5 场败局 margin 分别为 `-166/-57/-112/-710/-83`。后续增量同步于
**2026-09-17T02:56Z** 将 catalog 扩为 45 局（44 public + 1 validation），公开窗口
`35W/1D/8L`，新增三场败局 `-68/-615/-482`，最差 margin 仍为 `-710`。这支持
`READY_FOR_REVIEW_NOT_CONVERGENCE`：足以推翻“01:12Z 低分失败”的解释，但仍不是最终收敛、
官方排名或自研机制因果证明。

## 当前研究卡状态（2026-09-17，Pipe7 R95→R97 bounded carry）

`CARD-PIPE7-R95-R97-CARRY` 已决定为 `DECIDED_REJECT_STAGE_S_WILSON`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；
下一张卡必须从最新 `origin/main` 重新做 portfolio synthesis，不得追加同类样本追认本候选。
上一张行为中性诊断在已消费数据上确认：118 个 parent-minus-ablation R97
正差 paired games 全部先有实际 R95 trim，四块差为 `+12/+46/+70/+30`，但 full ablation 为避免
158 个后续 R97 units 共恢复了 1,638 units，范围过宽。

本卡不加固定 buffer、天数或 `+1`。只有 Pipe7 R95 已实际 trim 后，才从原 48h 窗口末端开始，
fail-closed 模拟冻结路线中仍可精确证明的己方单位位置。主 farmer 可依据 pinned engine 的移动和每日
固定 shed spawn 跨日精确延续；hand 只有在同日、身份和位置均未变成 unknown 时才计入。首个至少
含一名 certified actor、满足 R97 access 语义的 WHEAT pickup 形成一次性 commitment；未来计划 BUY
不证明会执行或存续，因此不作为截断或加减项。candidate 在后续 R95 calls 中累计恢复的单位不得
超过 certified demand，也不得超过原 parent BUY；R97 及所有后续 Pipe7 层冻结。账本只证明
own-position/pickup demand，不模拟 shared price 或完整未来库存。

全新 instrumentation `6020–6023` 必须先证明 certificate、行为差异、R95-only attribution、
`restored<=commitment`，且 candidate R97 BUY 不高于 shadow Pipe7；Stage P train `6024–6031`、
validation `6032–6039` 要求非劣，Stage S `6040–6047` 要求严格增益，Pipe7 direct promotion
`6048–6063` 必须严格通过。完整合同见
`src/agent/experiments/prereg/pipe7_r95_r97_carry.json`。

Stage P train `6024–6031` 与 validation `6032–6039` 均满足非劣门：分别为 `6W/2D/0L`
和 `6W/2D/0L` seed clusters，validation paired score `0.875`、Wilson 下界 `0.5291`、
mean margin delta `+5.875`、CVaR10 `0`、零 hard failure。Stage S holdout `6040–6047`
完成且零 hard failure，但结果为 `5W/2D/1L`，paired score `0.75`、Wilson95 下界
`0.4093`、mean margin delta `+4.0`、CVaR10 `-3.0`。由于本卡要求 Wilson95 lower `>0.5`
且每个异构考官均通过严格保护门，Stage S 决定为
`DECIDED_REJECT_STAGE_S_WILSON`。Pipe7 promotion seeds `6048–6063` 保持未读，候选不具备
上传资格；production、incumbent 与 latest-two 不变。结果证据为
`src/agent/experiments/results/pipe7_r95_r97_carry/stage_p_train.json`、
`stage_p_validation.json` 与 `stage_s_holdout.json`。

## 当前研究卡状态（2026-09-17，Pipe7 R95→R97 event attribution）

`CARD-PIPE7-R95-R97-EVENT-ATTRIBUTION` 已决定为
`DECIDED_ACCEPT_DIAGNOSTIC_EVENT_LINK`，class 为 `DIAGNOSTIC`、`submission_capable=false`。连续三张
R95 生产候选已经把不确定性收窄：完整 R95 消融的正向效应
远大于 market-only round-trip，但 replenishment-cycle 在新 instrumentation 上虽扩大 reserve 却没有
动作差异。现有 train/validation/Stage-S artifact 又只有每局累计 telemetry：R95 消融让 R97
`supply_buy_units` 分别减少 46、70、30，却无法证明更早被删的粮就是更晚补买的粮。

本卡重放 `CARD-PIPE7-R95-ABLATION` 已消费的 `5888–5915`，不把它们重命名为新鲜数据，也不保存
reward。Pipe7 与完整 R95-ablation 两条冻结 lineage 都加行为中性的事件 wrapper，并分别在同观察上
与未插桩源逐动作核对；只记录 R95 trim、R97 supply、时间顺序和单位差。只有 train、validation、
Stage S 三块都出现 parent-minus-ablation R97 正差、正差局都有更早 parent R95 trim、且覆盖至少两个
考官家族，才记为 `SUPPORTS_EVENT_LINK`；这也只允许设计一张使用新 seed 的生产候选，不授权采用或
上传。

运行结果为 336/336 lineage games DONE、0 crash/error、0 instrumented-vs-frozen action difference、
168/168 pair 完整。Pipe7 parent 实际 R95 共删 1,638 units，之后 R97 增购 183；ablation R97 只增购
25。四块 parent-minus-ablation R97 差为 `+12/+46/+70/+30`，三个考官为 `+50/+54/+54`，20 个
seed clusters 支持；118 个正差 paired games 全部有更早的实际 parent R95 trim，且早期删量均覆盖
后续差额。112 局的最后 trim→首次额外 R97 BUY 为 step `256→343`、差额 1；另 6 局为
`256→314`，随后还有 step 318 需求，差额 7/8。结论是 R95→R97 物理补购链成立于这批已见轨迹，
但数据不独立、没有 reward，不能给阈值或晋级结论。

Portfolio 选择下一问题为：能否只为冻结路线中首个超出 R95 48h 窗口、且会触发 R97 的物理
WHEAT pickup 保留最小可执行 carry，而不是恢复完整 BUY 或扫描 horizon。该问题必须在最新
`origin/main` 的新分支注册为 `PRODUCTION_CANDIDATE`，使用全新 seeds 并最终直接过 Pipe7；本诊断
分支到此停止，当前暂不留下跨分支 `PLAN_READY`。完整合同与证据见
`src/agent/experiments/prereg/pipe7_r95_r97_event_attribution.json` 和
`src/agent/experiments/results/pipe7_r95_r97_event_attribution/event_attribution.json`。

## 当前研究卡状态（2026-09-17，Pipe7 R95 replenishment cycle）

`CARD-PIPE7-R95-REPLENISHMENT-CYCLE` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE`。本卡以 Pipe7 为机制与晋级对照，尝试把
R95 的固定 48 小时 reserve 延伸到冻结路线的下一次正数 WHEAT BUY；账本仅计 own-state 冻结路线
需求，不预测 shared price，也不择优。

Instrumentation `5976–5979` 的 attempt 1 暴露 route 只有 719 个动作而工具固定扫描到 720 的实现
错误：24/24 DONE，但 18 次 fail-closed error、0 extension。修复为实际 route 长度后原样重跑同一
seeds/opponents，得到 24/24 DONE、0 hard/error，18 次 reserve extension、覆盖 3/4 seed clusters，
但同观察动作差异仍为 0，R97 `supply_buy_units` 与 shadow Pipe7 完全相同（84 vs 84）。累计
`rc_extended_units=335388` 还说明没有后续计划 BUY 时扫到 route 末端会形成极松的 reserve；虽受
原 parent BUY `Q` 封顶，却没有提供窄而有效的触发。

因此 instrumentation gate 未通过；Stage P `5980–5995`、Stage S `5996–6003` 和 Pipe7 direct
promotion `6004–6019` 全部保持未读并关闭。production、submission 与 latest-two 未改变。当前
`STOP_AND_REPORT`，没有 `PLAN_READY`：下一张卡必须从最新 `origin/main` 重新做 portfolio
synthesis，并先用事件级证据连接 R95 被删单位与后续 R97 紧急采购，不能继续扩大 horizon 或换
seed 追认本候选。完整合同与证据见
`src/agent/experiments/prereg/pipe7_r95_replenishment_cycle.json` 和
`src/agent/experiments/results/pipe7_r95_replenishment_cycle/`。

## 当前研究卡状态（2026-09-17，Pipe7 R95-neutral round-trip）

`CARD-PIPE7-R95-NEUTRAL-ROUNDTRIP` 已决定为 `DECIDED_REJECT_STAGE_S_WILSON`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一张完整 R95 消融在 train、validation、
Stage S 均有正向 point estimate，但 Stage S Wilson 门失败，不能补样本追认。新的瓶颈是区分收益
来自额外 WHEAT 物理持有，还是 R95 删除的共享 market quote path。

本卡只在 R95 把 parent WHEAT BUY 从 `Q` 削到 `q` 时，恢复 `BUY Q` 并追加
`SELL WHEAT (Q−q)`。pinned engine 明确按逐件 post-buy inventory 报价，因此无 opponent interleave
时同库存 BUY/SELL round-trip 净现金为零。候选必须先由完整订单队列 own-state simulator 证明：
相对 Pipe7 的无对手最终 cash、完整 shed vector 和 market inventory 全相等，且真实对局下个
observation 再做完整 shed parity；否则返回 Pipe7。真实 cash 会受 opponent interleave 影响，只作
诊断，不与无对手证书强行比较。该证书明确不模拟 opponent shared prices，账本不参与价值排序。

先过不读 seed 的 engine microcertificate，再用 instrumentation `5932–5935` 证明触发、行为差异和
next-step parity；Stage P train `5936–5943`、validation `5944–5951` 要求非劣；Stage S
`5952–5959` 要求严格增益；Pipe7 direct promotion `5960–5975` 必须严格通过。完整合同见
`src/agent/experiments/prereg/pipe7_r95_neutral_roundtrip.json`。

第一次 instrumentation 因 suffix 误用未导入的 `deepcopy` 而 72 次 fail-closed；第二次已产生正确
行为，但把 48 次正常证书拒绝误标为 errors。两次原始产物均保留。冻结修复版最终为 24/24
`DONE/DONE`，72 次 eligible、24 次 accepted、120 round-trip units，4/4 seed clusters 行为不同，
24/24 next-step complete-shed parity，0 hard/certificate/parity/runtime error；48 次不适用状态正常
返回 Pipe7。

Stage P train `5936–5943` 为 4W/4D/0L、mean `+0.708`、CVaR10 `0`；validation
`5944–5951` 为 3W/5D/0L，三个考官均 score `0.6875`，mean `+1.083`、CVaR10 `0`。
独立 Stage S `5952–5959` 为 3W/5D/0L、score `0.6042`、mean `+0.625`、CVaR10 `0`、
0 hard failure，但 Wilson95 lower bound 仅 `0.2898`，严格 `>0.5` 门失败；Tschinkel 为
0W/8D。Pipe7 promotion `5960–5975` 未读并关闭。

可迁移结论是：经 own-state 等价证书隔离出的共享 quote-path effect 在三层均非负，但量级只有
约 `+0.6` 至 `+1.1` mean margin，证据不足以晋级；完整 R95 消融的 `+12.9` 至 `+16.3`
量级主要不能由该 market-only effect 解释，更可能来自额外 WHEAT 的后续物理 continuation。
不得扩大 round-trip 数量或补样本追认。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；production、
package 与上传均未改变。

## 当前研究卡状态（2026-09-17，Pipe7 R95 ablation）

`CARD-PIPE7-R95-ABLATION` 已决定为 `DECIDED_REJECT_STAGE_S_WILSON`，class 为 `PRODUCTION_CANDIDATE`、
`submission_capable=true`。正式 portfolio synthesis 没有沿上一卡的 R148/overflow 邻域继续：
overflow quote order 在 24 局中虽有 32 次 R148 recovery，却没有 multi-product release，消费者
不可达。相比之下，R95 replenishment 在最近三组异构 instrumentation 中每组 24 局都改动 36
turns，并削去约 154–156 WHEAT units；历史 V43 aligned-cell 消融曾有 6 个 draw→win、0 regression，
但当时因预注册的 day-18-plus 条件不成立而停止，且没有族外独立闭环或 Pipe7 direct gate。

本卡冻结 Pipe7，只把 R95 wrapper 改为 identity pass-through：完整 pre-R95 parent action 与之后所有
Pipe7 wrappers 不变，不添加 buffer、阈值、数量、产品、日期或 opponent gate。账本只诊断被削去的
BUY 数量与 own-state reserve context，不用于择优、不作 live reward，也不声称模拟 shared prices。

Instrumentation `5888–5891` 先用 same-observation shadow Pipe7 证明身份、可达行为差异与 R95-only
归因；Stage P train `5892–5899`、validation `5900–5907` 要求显式非劣；Stage S
`5908–5915` 要求独立严格增益；Pipe7 direct promotion `5916–5931` 必须严格通过。完整合同见
`src/agent/experiments/prereg/pipe7_r95_ablation.json`。

Instrumentation `5888–5891` 为 24/24 `DONE/DONE`、0 hard/candidate/attribution failure；2/4
seed clusters 有行为差异，共 72 个 same-observation action differences，首次差异全部只保留被 R95
削去的 WHEAT BUY。Stage P train 为 8W/0D/0L，三个考官分别 7W/0D/1L、8W/0D/0L、
8W/0D/0L，mean delta `+16.25`、CVaR10 `+1.0`；validation 为 5W/3D/0L，三个考官
score 分别 `0.8125 / 0.5625 / 0.8125`，mean `+12.92`、CVaR10 `−6.4`。两层非劣门均通过。

独立 Stage S `5908–5915` 为 6W/2D/0L、score `0.7917`、mean `+14.92`、CVaR10
`−5.2`、0 hard failure，但 overall Wilson95 lower bound 只有 `0.4471`，低于预注册的严格
`>0.5`。正向点估计不能替代置信门，因此 Pipe7 promotion `5916–5931` 未读并关闭；不得靠补样本、
改 Wilson 口径或按 King 事后门控追认。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；production、
package 与上传均未改变。证据见 `src/agent/experiments/results/pipe7_r95_ablation/`。

## 当前研究卡状态（2026-09-17，Pipe7 overflow quote order）

`CARD-PIPE7-OVERFLOW-QUOTE-ORDER` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_MULTI_PRODUCT_TRIGGER`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。近期三组 Pipe7 instrumentation 显示
R148 dawn-overflow recovery 每 24 局触发 3–33 次，回收 11–89 units，当前价 quote exposure
约 489–3695。R148 已用 pinned own-state 证明：新增 SELL 只能释放否则会被 dawn cargo 覆盖销毁
的库存，且次日完整 warehouse vector 与原 funded parent 精确相同。

结构缺口在订单顺序：多产品 release 的 appended SELL 顺序来自 worker inventory discarded-suffix
插入顺序，且 R148 位于继承的 quote reorder 之后，所以新订单不会再排序。本卡只在 R148 已证明
释放至少两个产品时，按当前 public inventory 下 pinned engine 的逐件即时收入降序排列新增订单；
原 market prefix 不跨越，产品与数量、field commands、warehouse certificate、债务和完整 parent
continuation 全不变。不预测 opponent hidden orders，不声称模拟 shared prices，也不扫产品子集、
权重或阈值。

Instrumentation `5844–5847` 用 same-observation shadow Pipe7 验证触发、行为差异、order multiset/
quantity/original-prefix/warehouse parity；Stage P train `5848–5855`、validation `5856–5863`
要求显式非劣；Stage S `5864–5871` 要求独立严格增益；Pipe7 direct promotion `5872–5887`
必须严格通过。

Instrumentation `5844–5847` 对三个考官双座位共 24 局，24/24 `DONE/DONE`，0 hard failure、
0 candidate error、0 parity failure、0 warehouse-contract error。R148 在这组状态中没有一次释放
至少两个产品，因此 multi-product trigger、reorder 和 same-observation action difference 均为 0。
这否定的是当前窄排序消费者在该分布上的可达性，不否定 R148 的单产品 overflow recovery；扩大
eligibility、改数量或跨越原 prefix 都是另一机制，不能在本卡追认。

Stage P train `5848–5855`、validation `5856–5863`、Stage S `5864–5871`、Pipe7 promotion
`5872–5887` 均未读并关闭。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`。完整合同与证据见
`src/agent/experiments/prereg/pipe7_overflow_quote_order.json`、
`src/agent/experiments/results/pipe7_overflow_quote_order/instrumentation.json`。

## 当前研究卡状态（2026-09-17，Pipe7 product-scoped sale race）

`CARD-PIPE7-PRODUCT-RACE-SCOPE` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_BEHAVIOR_DIFFERENCE`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一张 bounded terminal swap 已解决
表示与 runtime 问题，却在 114 次 exact simulation 中得到 0 dominance，因而不继续扩大终局
候选。Portfolio 转向 Pipe7 已有、且历史包级证据显示高杠杆的 EXP283 sale-race 机制。

静态实现显示：EXP283 用公开 market inventory、town consumption、own shed 与 own previous
orders 检测某一个产品的 lost race，但一旦命中，就把单一全局 horizon 从 8 永久 latch 到 24；
随后 `_r36_reserve` 对 CARROT/TOMATO/STRAWBERRY/MELON/EGG/MILK/WOOL 全部使用 24。
本卡唯一变化是把已有证据按产品归属：命中产品 P 仍继承 horizon 24，其他产品保持 clone
horizon 8。clone gate、lost-race 条件、8/24 数值、债务抑制、block boundary、order slots、
opening、route 与 terminal planner 全部不变；这不是 horizon 搜索。

Instrumentation `5800–5803` 同协议运行 candidate 与 Pipe7，必须看到 parent lost-race、行为差异，
且所有差异只能出现在无证据产品，证据产品订单必须与 parent 相同。Stage P train `5804–5811`、
validation `5812–5819` 要求显式非劣；Stage S `5820–5827` 要求独立严格增益；Pipe7 direct
promotion `5828–5843` 必须严格通过。若晋级时 latest-two 存在更强或行为不同的可恢复包，再
预注册 fresh block。

Instrumentation `5800–5803` 同协议运行 candidate 与 same-observation shadow Pipe7；三个考官
双座位共 24 局全部 `DONE/DONE`，0 hard failure、0 candidate error。产品级 detector 共记录
65 次 evidence，4/4 seed clusters 有信号；进入 clone-gated product scope 的事件只有 2 次。
关键结果是 candidate 与 shadow Pipe7 在全部局、全部步骤上 **0 action differences**，证据产品
parity 虽无失败，但没有任何可部署行为增量。内部状态表示更细不等于策略变强，instrumentation
的“必须行为不同”硬门失败。

Stage P train `5804–5811`、validation `5812–5819`、Stage S `5820–5827`、Pipe7 promotion
`5828–5843` 均未读并关闭；不得在本卡扩大 clone gate、改 evidence 条件或调整 horizon 来制造
差异。当前 `STOP_AND_REPORT`，没有 `PLAN_READY`。完整合同与证据见
`src/agent/experiments/prereg/pipe7_product_race_scope.json`、
`src/agent/experiments/results/pipe7_product_race_scope/instrumentation.json`。

## 当前研究卡状态（2026-09-17，Pipe7 critical-bundle swap）

`CARD-PIPE7-CRITICAL-BUNDLE-SWAP` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_DOMINANCE`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。正式 portfolio synthesis 比较了三条路：
step-1 signal 已因 train/validation 全部 `SELL` 而没有分类分支；继续扫 opening Q 或 terminal
horizon 是已关闭旋钮；重新做宽泛 planner 又会重复候选爆炸。当前最高价值缺口来自已测的
Pipe7 joint-terminal 失败：4/4 instrumentation seed clusters 都有合法联合候选，但实现先物化
86,420 个 worker-pair × bundle-pair schedules，再截成 96，导致 80 ms 内 0 次 exact simulation。
这否定无界表示，不否定完整 parent 上的联合交换。

本卡只改 step 712：Pipe7 先生成完整 wrapper-composed terminal schedule，作为 candidate zero。
每名 worker 从可观察 mature bundle 中只取一个由“最小未用 action slack、较高当前价诊断价值、
坐标、操作”唯一确定的 critical bundle；每对 worker 只尝试互换这两个 bundle，且两条 cross-route
都必须在 7 步内回 shed。候选数在构造前即界为 `C(n,2)`，不再生成 bundle cross-product；不扫
K、不调 horizon、不提高 80 ms cap、不改变 market orders 或 712 前动作。只有完整候选对完整
Pipe7 parent 的 pinned-engine own-state simulation 证明逐产品 sold units 不降且至少一项增加、
overflow 不增、非参与者 acquisition 不变时才接管；明确 **No claim to simulate shared prices**。

新鲜互斥 blocks：instrumentation `5756–5759`、Stage P train `5760–5767`、validation
`5768–5775`、Stage S holdout `5776–5783`、Pipe7 direct promotion `5784–5799`，均双座位。
Stage P 要求显式非劣，Stage S 要求独立严格增益，promotion 必须直接严格击败 submission
`56280528` 对应的冻结 Pipe7；若晋级时 latest-two 另有更强或行为不同的可恢复包，再预注册新块
追加同等直接门。

Instrumentation `5756–5759` 对三个异构考官双座位共 24 局，全部 `DONE/DONE`，0 hard
failure。14 次 step-712 parent-plan 调用均接受完整 Pipe7 plan；bounded generator 共构造
114 个 swap，单次最多 9，0 次越过 `C(n,2)`，114/114 均进入 exact simulation，0 timeout，
最大规划 `63.84 ms`。但 114 次模拟均未得到逐产品 sold-unit dominance certificate，0
acceptance。由此可分离两层结论：候选爆炸和 runtime 瓶颈已解决，但“每 worker 唯一 critical
bundle 的互换”没有支配完整 Pipe7 continuation。Instrumentation 硬门失败，Stage P train
`5760–5767`、validation `5768–5775`、Stage S `5776–5783`、Pipe7 promotion
`5784–5799` 均未读并关闭；不得在本卡放宽证书、加入第二个 bundle 或改 slack/value 排序。

当前 `STOP_AND_REPORT`，没有 `PLAN_READY`；下一张卡必须重新 portfolio synthesis，不能沿
terminal pair-swap 惯性扩大候选。完整合同与证据见
`src/agent/experiments/prereg/pipe7_critical_bundle_swap.json`、
`src/agent/experiments/results/pipe7_critical_bundle_swap/instrumentation.json`。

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


## 当前研究卡状态（2026-09-16，Pipe7 step-1 wheat netting）

`CARD-PIPE7-STEP1-WHEAT-NETTING` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_PROVABLE_TRANSFORM`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一张 joint-terminal 卡失败在候选表示
爆炸；portfolio 因而退出终局邻域，比较了继续压缩终局任务、固定开局 Q、宽泛 market learner
和一个高触发的结构事务。固定 Q 已关闭；宽泛 learner 尚无 teacher gap；终局压缩会沿失败惯性。
当前优先问题来自 Pipe7 每局执行的 step-1 父动作：`SELL WHEAT 13` 后再
`BUY_PRODUCT WHEAT 5`，净库存效果是卖 8，却把第二笔反向单暴露给对手第二个 lockstep order。

本卡只有一个代数推导候选：在标准 step 1、父动作精确匹配、己方可观察库存满足且 pinned-engine
完成性上界证明两笔父单都会完成时，把该前缀规范化为单笔 `SELL WHEAT 8`，保留后续 `HIRE`
及全部 Pipe7 continuation。任何 unknown、异常、身份漂移或不能证明完成都返回 live Pipe7。
它不扫描数量，不改变 step-0 `_OPEN_UNITS=5`，不预测 shared prices，也不以账本收益择优；
shared intraturn 报价变化是待闭环验证的因果通道，而非证书结论。

冻结父包、机制对照和硬晋级考官均为 Pipe7 repaired source SHA-256
`5f558cd3...8b95d0`；若晋级时存在更强或不同的可恢复在槽包，还必须追加直接 H2H。互斥 seeds：
instrumentation `5688–5691`、Stage P train `5692–5699`、validation `5700–5707`、
Stage S holdout `5708–5715`、Pipe7 promotion `5716–5731`，均双座位；后块在前门通过前
保持未读。Instrumentation 只看触发、行为差异、官方引擎 own-state parity 和运行时，不看奖励
择优。结果为 24/24 `DONE/DONE`、0 hard failure；24/24 父动作形状 eligible，但 fail-closed
parent-completion proof 全部返回 `unknown`，因此 0 transform、0 behavior-different seed cluster。
请求的 `SELL 13` 不能在没有完成性证明时当作实际成交 13，再与 `BUY 5` 代数相消；放宽证明或
直接净成 8 都会破坏本卡的唯一安全前提。Instrumentation 硬门失败，Stage P train
`5692–5699`、validation `5700–5707`、Stage S `5708–5715` 和 Pipe7 promotion
`5716–5731` 全部保持未读并关闭；没有 production、package 或上传变化。完整合同和证据见
`src/agent/experiments/prereg/pipe7_step1_wheat_netting.json` 与
`src/agent/experiments/results/pipe7_step1_wheat_netting/instrumentation.json`。当前重新进入
`STOP_AND_REPORT`，没有 `PLAN_READY`；不得在本分支改成数量搜索或按已见 opponent action
补齐证明。

## 当前研究卡状态（2026-09-16，Pipe7 joint terminal assignment）

`CARD-PIPE7-JOINT-TERMINAL-ASSIGNMENT` 已决定为
`DECIDED_REJECT_INSTRUMENTATION_NO_CERTIFICATE_AND_RUNTIME`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一卡已经证明：相对 chassis shadow
的支配证书不能替代完整 Pipe7 continuation。本次 portfolio 因而不修早触发、不筛资源类型，
也不搜索 `_OPEN_UNITS`、固定 horizon 或相邻阈值；它选择 Pipe7 terminal planner 内一个结构
缺口：现有规划逐 worker 改进，并保护其他 worker 已取得的资源，因此无法评估两名 worker 的
联合任务交换。

候选只在 step 712、且 Pipe7 已先生成完整 wrapper-composed 终局计划后运行。完整 Pipe7
schedule 是 candidate zero；新算法只联合重分配两名 worker 的可观察成熟资源/随身货物任务，
保留非参与 worker 和 712..717 market orders。只有 pinned-engine exact own-state 模拟证明
逐产品售出量全不降、至少一项严格增加、无额外 overflow 且非参与 worker acquisition 不变时
才接管；任何 unknown、超时或偏差均回到 live Pipe7/recovery。共享价格不在证书内，最终价值
仍由活对手闭环判断。

冻结父包与机制对照均为 Pipe7 repaired source SHA-256 `5f558cd3...8b95d0`；上传硬门仍须
直接击败 Pipe7，若届时另有更强或不同的可恢复在槽包则追加直接 H2H。互斥 seeds 为
instrumentation `5644–5647`、Stage P train `5648–5655`、validation `5656–5663`、
Stage S holdout `5664–5671`、Pipe7 promotion `5672–5687`，均双座位；后块在前门通过前
保持未读。完整预注册见
`src/agent/experiments/prereg/pipe7_joint_terminal_assignment.json`。

Instrumentation `5644–5647` 对三个考官双座位共 24 局，24/24 `DONE/DONE`、0 hard
failure；22 次 step-712 调用都捕获到 Pipe7 已接受的完整 parent plan，4/4 seed clusters
存在联合候选。但朴素二 worker × 二 target 交叉积生成 86,420 个 legal schedules，构造与排序
已越过预注册 80 ms cap，22/22 调用均在首次 exact simulation 前 timeout；因此 0 simulation、
0 certificate、0 acceptance，最大 planning 约 665.0 ms。Instrumentation 硬门未过，卡在
train 前停止；`5648–5687` 全部保持未读并关闭。这只否定本卡的无界交叉积候选表示，不证明
联合终局指派没有价值；但剪枝、任务压缩或调高 cap 都是新算法，禁止在本分支 post-hoc 修补。
完整证据见 `src/agent/experiments/results/pipe7_joint_terminal_assignment/decision.json`。当前
`STOP_AND_REPORT`，没有新的 `PLAN_READY`；下一步须从最新 `origin/main` 重新 portfolio
synthesis，不沿 terminal planner 惯性继续。

## 当前研究卡状态（2026-09-16，Pipe7 critical-path rescue）

`CARD-PIPE7-CRITICAL-PATH-RESCUE` 已决定为
`DECIDED_REJECT_INVALID_PARENT_SHADOW_AND_STAGE_P_WORSE`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。Portfolio synthesis 排除了两个近邻：
Pipe7 对 V45 的现有强证据只隔离 `_OPEN_UNITS: 70 → 5`，继续扫开局数量仍是旋钮；把固定
终局 horizon 从 7 改为相邻整数则重复 h5 的失败形态，且没有状态含义。

本卡改问结构问题：Pipe7 的固定 step-712 planner 之前，是否存在“再等一步就无法完成”的
可观察自有资源交付。候选只在最终日 `696..711` 首次出现零松弛路径、精确父影子确认 Pipe7
不会交付同一资源、且 pinned-engine 支配证书通过时，替换一次 unit schedule；否则完整返回
Pipe7。共享价格和对手隐藏订单不在证书范围内，仍由活对手闭环判断价值。机制对照和冻结父包
都是 Pipe7 repaired source SHA-256 `5f558cd3...8b95d0`；上传硬门必须直接击败 Pipe7，若届时
另有更强或不同的可恢复在槽包还要追加新鲜直接 H2H。

预注册位于
`src/agent/experiments/prereg/pipe7_critical_path_rescue.json`。数据依次为 instrumentation
`5600–5603`、Stage P train `5604–5611`、validation `5612–5619`、Stage S holdout
`5620–5627`、Pipe7 promotion H2H `5628–5643`，均双座位；后块在前门通过前保持未读。
instrumentation `5600–5603` 共 24 局，0 failure，4/4 seed clusters 有证书接受，触发在
step 701/702/711；但这个“shadow valid”后来被 Stage P 反证为不满足卡的完整父包语义：实现
只预测了 chassis continuation，没有包含 Pipe7 自身会在 step 712 运行的更强 terminal planner。

Stage P train `5604–5611` 对三个考官分别运行 candidate 和 Pipe7，各 48 局。按正确的
paired game-margin delta 聚类后为 `2W/0D/6L`、paired score `0.2083`、Wilson95
`[0.0530,0.5529]`；King/Tschinkel/Two Coins 分层 score 为 `0.125/0.25/0.25`，mean
game-margin delta `−756.7`、CVaR10 `−4808.6`，0 hard failure。主要损失来自己方现金回退，
不是对手现金单独上升；step-701 CARROT rescue 最差达到 `−5377`。证书支配了较弱 chassis
baseline，却覆盖并替代了原 Pipe7 在 712 才会生成的更好计划，因此“证书正确”仍不能推出
“相对完整父包不退化”。

本卡在 train 硬停；validation `5612–5619`、holdout `5620–5627`、Pipe7 promotion
`5628–5643` 均保持未读并关闭。不得在本分支修 shadow、删资源类型、调触发步或重跑邻域；
没有 production、package 或上传变化。完整证据见
`src/agent/experiments/results/pipe7_critical_path_rescue/decision.json`。当前
`STOP_AND_REPORT`，没有新的 `PLAN_READY`；下一张卡必须重新 portfolio synthesis，并把
“完整 wrapper-composed parent continuation”作为任何支配证书的基线，而不是底层 chassis。

## 当前研究卡状态（2026-09-16，OSS Pipe7 repaired challenger）

`CARD-OSS-PIPE7-REPAIRED-ISOLATED` 已完成最新公开代码刷新、去重、V45 直接
H2H、发布检查并上传，状态为 `UPLOADED_WAITING_PUBLIC`，class 事后登记为
`PRODUCTION_CANDIDATE`。本卡由操作者明确要求“线上有新开源代码则入库去重，能打赢
V45 就上线”触发；执行时无独立 `PLAN_READY`，因此所有 seed 与结论必须按本节和
`src/agent/experiments/results/oss_late_v45_screen/decision.json` 的 caveat 阅读。

Kaggle code 列表使用 `--search kaggriculture` / `dateRun`。V45 后的新来源中，
`flexonafft/kaggriculture-multi-route-farming-agent`、
`ayodejiibrahimlateef/kaggriculture-cloning-v45-open-78-experiment`、
`kunaldesale2408/kaggriculture-2026-v1` 与 Ahmed V45 的 decoded `main.py`
SHA-256 同为 `2536d41e...f210d94`，判为 V45 克隆；`evgendvorkin/kaggriculture`
源码不同，但 2 个 seed 双座位对 V45 为 `0W/2D/0L` clusters；
`hesoponyo/pure-rl-agent-bc-ppo-self-play` 单 seed smoke 超出 intake 时间预算后中断。

唯一显示增益的新增包来自
`xuanzhang001/kaggriculture-pipe7-public-top1` 与
`nathanjacob/kaggriculture-pipe-7-wheat-microstructure`，二者 decoded `main.py`
SHA-256 相同：`3ee672a4...0d64a3`。原始提取文件不可运行：第 696 行因反斜杠续行后
空行触发 `SyntaxError: expected ':'`。本卡只做一处机械修复：删除该续行空行，
得到 tracked repaired source
`src/agent/experiments/results/oss_late_v45_screen/pipe7_repaired_main.py`，
SHA-256 `5f558cd3...8b95d0`。因此该候选是 **repaired-source reproduction**，
不是 byte-exact upstream capture；license 仍 `UNVERIFIED`。

注意一次执行偏差：初始 smoke/confirmation 误用了 V45 commitment-finance 已封存的
`5522–5532` 区间，已标为 `CONTAMINATED_DO_NOT_USE_FOR_AUTHORIZATION`，不得作为上传门。
真正授权来自 fresh promotion H2H：seeds `5554–5569`、双座位、控制为在槽最强 V45
`56266203`，结果为 `15W/1D/0L` seed clusters、`31W/0D/1L` games、
Wilson95 下界 `0.759`、0 crash。seed `5566` 双座位一胜一负，因此按 seed 聚类为平。

发布检查：package `dist/sub-pipe7-repaired-isolated.tar.gz`，canonical v3
`37fed1c1b83d1f9351fb0b7ff0202276f678d96696bfbf35d6631ecb4fcdb23a`；
empty-dir package smoke 选择 `agent/2`、无外部模块、step-0 非空；`boundary_scan`
OK；root `smoke720` OK；`run_episode` seed `5532` 对 V45 为 `DONE/DONE`
且 `120279` vs `120043`；全量 pytest `794 passed, 93 deselected`；
`submission_guard` allowed，fresh behavior fingerprint
`ac809203026a28eb6ee1e2ab9aae33c94ee4c8ff9fa3fae6e9f2c81dd2886cbf`。

对后续自研的可迁移结论必须保持边界：忽略空白和行尾空格后，Pipe7 与 V45 的已定位行为
差分只有开局往返量 `_OPEN_UNITS: 70 → 5`。因此 fresh H2H 证明的是该近镜像比较中固定
`Q=5` 显著优于 `Q=70`，说明开局市场事务是高杠杆脆弱点；它不证明 `Q=5` 对异构 field
普遍最优，也不证明 Pipe7 有新架构。后续不得把固定 Q 网格当作自研主线。更有价值的可证伪
问题是：以 Pipe7 为冻结父包，是否能只使用当时可观察状态，在明确的市场情境选择结构动作，
同时用精确自子模型/支配证书保护库存、shed、worker 入库前缀和 parent continuation，再在
族外活对手上取得独立严格增益。共享价格、对手隐藏订单及整局耦合不在证书覆盖范围内，仍须
闭环验证。

操作者已把 Pipe7 指定为下一次上传的硬晋级考官。每张后续 `PRODUCTION_CANDIDATE` 仍须分列
`mechanism_control` 与 `promotion_control`；上传前必须核验 Pipe7 repaired source SHA-256
`5f558cd3...8b95d0`、canonical-v3 package SHA-256 `37fed1c1...db23a` 和行为指纹
`ac809203...86cbf`，并直接通过对 Pipe7 的严格配对门。若届时最强可恢复在槽包强于或不同于
Pipe7，则两者都要过，不能用 Pipe7 替代动态最强包。该要求不把 Pipe7 转化为自研成果。

上传：`56280528`，上传时间 **2026-09-16T14:13:57.300000+00:00**，
Kaggle CLI 上传后状态 `PENDING`，latest-two 为 `{56280528, 56277621}`，
今日剩余 2 次提交。V45 `56266203` 已被挤出 latest-two；这正是本卡最大的线上风险，
因此至少等到 **2026-09-16T16:13:57.300000+00:00** 且有足够 public episodes 后再
判断，不按 PENDING 或早期 publicScore 轮换。
## 当前研究卡状态（2026-09-16，V45 robust opening transaction）

`CARD-V45-ROBUST-OPENING-TRANSACTION` 已决定为
`DECIDED_REJECT_TEACHER_GATE`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。上一张 commitment-finance 卡在 train
无触发后，portfolio 没有扩大那个 trigger，而是比较了宽泛 planner、继续 late-market 旋钮、
整局 RL 与开局事务四条路线。开局事务优先，因为 V45 的 `EXP284` 每局必触发、尚未因果拆分，
且父包前两回合之后可完整接回；它允许用精确引擎处理共享报价与资金义务，不依赖不完整 P&L。

本卡不手调 WHEAT `Q`。它冻结 V45 catalog SHA-256 `c3038ac0…81632` 中前 40 个已见、
非自对弈、raw hash 可核的 episode 作为 teacher-train 情景；portfolio 检查已看到 17 种对手
首回合市场家族。数量字母表只从这些动作与 V45 自身义务推导，枚举 single-neutral、
split-neutral、carry-feed 和 legacy-obligation 四种结构语法；精确官方引擎两回合后，候选必须在
每个情景上与 V45 own physical state 完全相同且 worst own-cash delta `>0`，最多编译 4 个。
Replay 只生成 stress teacher，不作胜率或晋级证据。

teacher 对 40/40 hash-verified raw、17 个对手首回合家族和由其导出的 17 个数量枚举了
63 个结构候选。所有 single/split neutral 候选在第一个情景均为 physical/reconnect 等价且
逐单位成功，但 cash delta 恰为 `0`；全部 carry-feed 候选 cash delta `+145`，却破坏 physical
equivalence；legacy obligation 又存在订单未完全执行。因此没有候选满足 worst-scenario cash
delta `>0` 与完整接回的联合硬门，卡在 teacher gate 停止。本卡没有读取任何闭环 seed；但并行
Pipe7 卡随后消费了 `5554–5569`，与原预留 Stage P/validation 的 `5560–5569` 重叠，因此该段
对本卡标为外部消费/污染，不能再称 sealed unread。`5570–5599` 仍未读但对本卡关闭；没有上传或
production 变化。证据见
`src/agent/experiments/results/v45_robust_opening_transaction/teacher.json`。

执行前的父包/replay 身份检查另发现 `tools/obs_codec.py` 的 player-1 初始 observation 会因
`Struct.toDict()` 漏 `step` 而退化为 PASS；修复为从 `day/hour/turnsPerDay` 恢复缺失 step，
并用两座位 replay 精确身份门和固定引擎回归覆盖。h5 vs V45 随后用相同源码哈希、seeds
`5500–5507` 和双座位重跑影响审计，16/16 行的双方现金与 W/D/L 均与旧结果一致，故原
`0W/0D/16L` 否决不受影响；证据见
`src/agent/experiments/results/h5_vs_v45_promotion_control/codec_impact_audit.json`。其它依赖旧
codec 且会手动读取 player-1 初始 state 的证据仍需按用途审计，不能泛化本次无影响结论。
晋级对照在预注册时为 V45
`56266203`；上传前必须重新现查并直接击败当时在槽最强可恢复包。现查证据
`replay_catalog/references/own-submission-state-2026-09-16T1400Z.json` 同时记录额度 3 和
latest-two `{h5,V45}`；h5 仍是 `UPLOADED_FAILED_PROMOTION_CONTROL`。完整合同见
`src/agent/experiments/prereg/v45_robust_opening_transaction.json`。

本卡已经决定且没有后继 `PLAN_READY`；不得在本分支放宽 `>0` 门或继续搜索开局数量。仓库当前
优先状态由上方 Pipe7 上传观察窗管理；自研线恢复时须从 codec 影响审计和当前负证据重新做
portfolio synthesis。

## 当前研究卡状态（2026-09-16，V45 commitment-finance macro）

`CARD-V45-COMMITMENT-FINANCE-MACRO` 已决定为
`DECIDED_REJECT_STAGE_P_NO_TRIGGER`，class 为
`PRODUCTION_CANDIDATE`、`submission_capable=true`。正式 portfolio synthesis 比较了继续
day 23-27 SELL/HIRE 旋钮、端到端整局 RL、宽泛 coupled planner 与承诺驱动事务四条路线：
前三者分别被已决负证据、本机约 9 单核日/`1e8` steps 的预算、以及缺少单一可证伪变化所阻断；
本卡优先，因为 V45 已有可观测的下一回合 PLANT 缺种事件、精确父包 continuation 和有限交易面，
能直接回答“联合处理生产承诺、库存、feed、融资和 market timing 是否超过 V45”。

冻结父包、机制对照和预注册时晋级对照均为 source-locked V45，源码 SHA-256
`2536d41ed5a00c75204b6350f1c76c54259c774cb065ba2a3a0072eedf210d94`；晋级时仍须重新现查
latest-two，若在槽最强可恢复包发生变化，还必须补测新对照。唯一行为变化是：仅当当前状态可证明
下一回合父包 PLANT 因种子不足而失败时，才允许提前父包未来 24 回合本来就会执行的销售，融资
精确的 BUY_SEED 缺口；未来 5 回合 wheat/PICKUP/FEED、当前购买、订单槽、shed 和所有单位命令
均受保护，任何 unknown 返回未改 V45。账本只可 fail-open 检查可行性，不得择优。

候选在预注册时固定为 parent、cash-only prefund 和三种 financed-prefund 排序，共最多 5 个。
instrumentation `5510-5513` 只看触发；train `5514-5521` 只能冻结一个策略；validation
`5522-5529`、Stage S holdout `5530-5537`、V45 直接 H2H `5538-5553` 依次封存。
Stage P 必须证明非劣与接回安全；Stage S 必须在异构活对手上取得独立严格增益；上传前还必须
在 16 个新 seed、双座位的直接 H2H 中以 Wilson95 下界 `>0.5` 击败当时 promotion control，
然后通过完整 release 与 submission guard。任一门失败即 `STOP_AND_REPORT`，不上传。
完整合同见 `src/agent/experiments/prereg/v45_commitment_finance_macro.json`。

instrumentation `5510–5513` 通过最低支持门：24 局中累计 24 个潜在缺种事件、6 个需融资事件，
覆盖 2/4 trigger seed clusters 与 1/4 financing seed clusters，0 failure。随后 Stage P train
`5514–5521` 给 parent 与四个非父 option 各跑 48 局；四个 option 均为
`changed_seed_clusters=0/8`、paired score `0.5`、hard errors `0`。这些 0.5 全由逐局完全相同
产生，不是活动候选的非劣证据，且违反预注册的“至少改变两个 seed cluster”门，因此本卡在
Stage P 立即停止。后来并行 Pipe7 卡误读 `5522–5532`，故 commitment-finance 的 validation
及 holdout 前缀已污染；`5533–5553` 仍未读但对本卡关闭。不得事后放宽触发器或复用任何原封存块。证据见
`src/agent/experiments/results/v45_commitment_finance_macro/`。没有上传、production 改动或
晋级结论；当前 `STOP_AND_REPORT`，没有 `PLAN_READY`。

## 当前研究卡状态（2026-09-16，V45 short-window teacher search）

`CARD-V45-SHORT-WINDOW-TEACHER-SEARCH` 已决定为
`DECIDED_REJECT_TEACHER_GATE_WITH_IMPLEMENTATION_LIMIT`，class 为
`DIAGNOSTIC`、`submission_capable=false`、`distance_to_upload` 至少还隔一张独立
`PRODUCTION_CANDIDATE`。观察是：V45 已见败局上的简单 extra-sell 与 late-buy deletion
固定对手反事实均回退，说明销售、采购、feed reserve 与 parent continuation 耦合；下一步
不是再调单旋钮，而是先证伪一个七选项、day 23-27 的联合 market macro teacher 是否存在
正 oracle gap。

五个 episode `109517592/109516485/109541973/109526467/109516779` 及其负控结果均已看过，
明确作为 teacher-train inputs；本卡没有 validation/holdout，也不作胜率结论。source V45
永远保留，LEDGER-FEAS 只允许 fail-open 剪除不可行或破坏 feed reserve 的 option，不参与
择优。预注册接受门为同一 option 在 5 个窗口 mean delta `>=500`、至少 `4/5` 为正、
minimum delta `>=-2500`、至少 3 个窗口真实改动作、0 failure 且窗口后成功接回 V45。
固定 replay opponent 只给 teacher counterfactual label；即使通过，本卡也必须
`STOP_AND_REPORT`，后续另开生产候选卡完成可观测编译、活对手闭环和在槽最强包直接晋级门。
完整合同见 `src/agent/experiments/prereg/v45_short_window_teacher_search.json`。

预注册后执行 5 个已见窗口 × 7 options = 35 局，0 failure。没有 option 过
teacher gate：`high_value_first` 最接近 parent，但 mean delta `-1.2`、仅 2/5 为正且
最大增益只有 `+3`；`feed_reserve_first`、`sell_advance_24h`、`sell_delay_24h`、
`defer_discretionary_buy_24h` 均为 0/5 正，mean delta 分别 `-4699.6/-6708.0/
-11287.2/-26239.2`。`coupled_advance_and_defer` 的实现审计发现只执行了 advance、
遗漏 defer，因此该行不能证明预注册 coupled option 的价值；它也为 0/5 正。由于所有
正确实现 option 已失败，本卡不事后修补 coupled 变体、不重跑同一 teacher inputs。
结论只否定这些已测 day 23-27 market transforms，不否定更广的联合生产/路线/库存规划族。
证据见 `src/agent/experiments/results/v45_short_window_teacher_search/`。本卡
`STOP_AND_REPORT`，没有上传、production 改动、闭环或晋级结论；当前无 `PLAN_READY`。

## 当前研究卡状态（2026-09-16，自研 h5 release confirmation）

`CARD-H5-SALE-RACE-RELEASE-CONFIRMATION` 已决定，class
为 `PRODUCTION_CANDIDATE`、`submission_capable=true`。它不再搜索策略：候选固定为
h5 source SHA-256
`bb352cc94f6ea1966b5efd00b506d775dc937b875ae8f767042fd718d71585b3`，
控制固定为 V44 SHA-256
`797d9bca309d481e18cdbb675ce6d6de9967d266cbafb4c2352c68fb10264e2f`。
唯一问题是：前卡没有上传授权且 Tschinkel 保护仅为 0.5，fresh confirmation
能否独立复现总体严格优势并保持逐考官保护。

确认块为未读 seeds `5472–5479` × 双座位 × Lynn V5 / Tschinkel / Two Coins；
按 opponent×seed 聚类。必须总体 Wilson95 下界 `>0.5`、每考官 paired score
`>=0.5`、0 runtime failure、非触发轨迹 action-equivalent，且候选 bytes 不变。
只有该门、完整 release、实时 Kaggle limits/latest-two、新颖性和
`submission_guard` 全通过才授权一次 challenger 上传；不命名、不恢复 incumbent。
任一门失败即 `STOP_AND_REPORT`。完整预注册见
`src/agent/experiments/prereg/h5_sale_race_release_confirmation.json`。

Fresh confirmation 已按冻结协议完成：`5472–5479` 的 24 个 opponent×seed
clusters 为 `13W/10D/1L`，paired score `0.75`，Wilson95 下界 `0.551002`；
Lynn/Tschinkel/Two Coins 分别 `1.0/0.5625/0.6875`，mean margin
`+237.583`，CVaR10 `-2`，38 条触发 trajectory，非触发 mismatch `0`，
0 failure。当前 release 复核为 default `777 passed`、release `67 passed`、
boundary/package smoke 通过。Kaggle CLI 在 **2026-09-16T11:35:53.7655047Z**
现查 `numAllowedNow=4`，latest-two 为 V45 `56266203` 与 V44 `56258575`，
两包本地 canonical hash 均与 registry 匹配且可恢复；h5 submission guard
allowed。h5 随后仅上传一次为 challenger `56277621`，Kaggle 时间
**2026-09-16T11:37:48.727000+00:00**。CLI 在
**2026-09-16T11:46:09.299720+00:00** 观测到 `COMPLETE`、publicScore `600.0`、
latest-two `{56277621, 56266203}`，但 episode listing 只有 1 局 validation、
**0 局 public**，该分数不能作为强度证据。上传后独立诊断用登记 tar 的逐字节校验源码，
在 seeds `5500–5507` 双座位直测在槽最强 V45，结果为 `0W/0D/16L`、8/8 seed 全负、
mean margin `-2497.2`、0 crash。该比较是 `UNREGISTERED_POSTHOC`，不能追认上传前授权，
但足以否定 h5 继续占槽的竞争力。当前决定更新为
`UPLOADED_FAILED_PROMOTION_CONTROL`；不再等待 publicScore 来推翻闭环结果。证据见
`src/agent/experiments/results/h5_vs_v45_promotion_control/`。codec 修复后用同一 16 个 cell
重跑，双方现金与 outcome 逐行 `16/16` 一致，确认该否决不受 player-1 初始 `step` 修复影响。

## 当前研究卡状态（2026-09-16，自研 ledger-pruned continuation）

`CARD-LEDGER-PRUNED-SALE-RACE-CONTINUATION` 已决定为
`DECIDED_ACCEPT_INTERNAL_NO_UPLOAD_AUTHORIZATION`，
class 为 `PRODUCTION_CANDIDATE`，`submission_capable=true`，当前位于
**Stage P（parity）**。它不复活 legacy Hungarian 策略，而是把
`src/agent/ledger/` 限定为离线 rollout 前的可行性剪枝、逐件价格前缀和
binding-constraint 诊断。引擎完整 continuation 是唯一 teacher；
`score_candidate` 不作 plan 择优、胜率代理或 production consumer。稳定合同见
`PROBLEM_MAP.md` 的 `LEDGER-FEAS`。

本卡只处理已登记的 `_EXP283_SAME_TURN_SALE_RACE`：以 source-locked
V43 为父包、V44 为 parity target，先量触发率并验证可消融性，再在
该可观测窗口枚举最多 16 个 hold/sell 时序与数量前缀。账本只能删除
已证明不可行的 option；若它剪掉任一 engine-best option，立即停卡。
Stage P 判据是对 V44 **非劣**，不是 `STRICTLY_BETTER`；只有 parity 通过后
才允许 Stage S 在封闭 holdout 上要求更优。非触发状态必须与 V43 逐步等价，
任何接回失败、静默 no-op、crash/illegal 均停止。

预注册见
`src/agent/experiments/prereg/ledger_pruned_sale_race_continuation.json`。本里程碑只授权
仪器化、账本微场景和已冻结 split 的阶段门；不授权上传，不修改根
`main.py` / `actions.json` / `LICENSE.txt`。

仪器化块 `5444–5447` 已完成（4 seeds × 3 异构考官 × 双座位，24 个游戏）。
Lynn V5 和 Two Coins 各 4/4 seed clusters 触发 clone-gated horizon 8 并产生动作差异；
Tschinkel 0/4 触发且与 V43 动作等价。合计 8 个触发 cluster、`5038`
clone turns、`778` 个后续动作差异，0 crash，0 telemetry error。本块没有观察到
lost-race escalation；step 696 之后的 8 个差异是早期 reserve 改变后的状态传播，
不是 wrapper 在窗口外直接触发。已看 instrumentation 中 V44 相对 V43 的描述性
reward delta 为负，因此不得把 V44 option 预设为 teacher 最优；后续候选必须保留
parent continuation，且本块不作 Stage S 价值证据。决定为
`CONTINUE_STAGE_P_LEDGER_CALIBRATION`。

账本微场景随后通过：`ledger_calibration.json` 在固定
`kaggle-environments==1.32.7` / source hash
`bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e`
上覆盖 `held=0..4 × 双座位 × 对手 hold/sell-1` 的 20 个场景、140 个
option。三态 fail-open 过滤器只删除与已保留 option 具有相同成功 trace 和
下一状态的候选，保留 parent；共剪去 80 个（57.1429%），官方解释器复核
`false_prunes=0`、engine-best cash retention `=1.0`。同一机器实测未剪枝
rollout `2.039713s`，账本加保留项 rollout `0.889750s`，节省 `1.149963s`
（56.3787%；微基准仅说明本候选网格，不外推完整局墙钟）。决定为
`CONTINUE_STAGE_P_IMPLEMENTATION`。

随后按冻结顺序完成全部阶段。Stage P train（`5448–5455`）在五个
clone-gated horizon `{4,5,6,7,8}` 中保留 h4 parent，并按预注册的配对分、
margin、较小干预次序冻结 h5：h5 相对 V44 总分 `0.770833`，Lynn/Tschinkel/
Two Coins 分别 `1.0/0.5625/0.75`，0 failure。冻结 validation
（`5456–5463`）总分 `0.604167`，分层 `0.625/0.5625/0.625`，mean paired
margin `+34`，通过非劣门。Stage S holdout（`5464–5471`）为
`14W/7D/3L` seed clusters，总分 `0.729167`，Wilson95 下界 `0.529473`，
分层 `0.875/0.5/0.8125`，mean paired margin `+144.792`，0 failure；按卡内
门槛通过，但 Tschinkel 仅压线，不得扩大解释。

同一 48-probe submitted-action 协议下，h5 fingerprint
`656d078f6d6e92f568c461daa9dd6d8d78747d57daa948cfbe4cdb93941f54e3`
同时不同于 h4 parent 和 V44。所有 `lp_horizon_turns=0` 行 action mismatch
均为 0。隔离包只含根 `main.py`，canonical v3
`8873d224ed6510435799b2cd63ae7cd3ec691ebee7bf40016823272f09357152`，
空目录 `-S` smoke 通过；release tests `67 passed`。本卡预注册明确
`upload: not authorized`，因此没有上传、没有修改根 production。下一步必须
从最新 `origin/main` 新开 release-confirmation 卡，不能在本分支追加授权。

## 当前研究卡状态（2026-09-16，自研 cashflow）

`CARD-LATE-PRODUCTION-CASHFLOW-DIAGNOSTIC` 已收为
`DECIDED_ACCEPT_DIAGNOSTIC`。该诊断最初基于 V44 `56258575` 的 107 局
catalog，因为当时 V45 公开样本过小，不适合作败局诊断。2026-09-16 后续
catalog 同步后，V44 为 140 局（139 public + 1 validation self-play），V45
为 107 局（106 public + 1 validation self-play）。`replay_phase_compare.py`
已修正为跳过 validation self-play，并重算
`src/agent/experiments/results/late_economy_replay_planner/phase_compare.json`：
V44 public rows 139，V45 public rows 106。诊断显示：V44 胜负局的
terminal liquidation SELL 量接近，差异更像 day 12-27 生产期现金流、销售
节奏和产品周转，而不是单纯开局或终局清仓。
Top-tier loss sample 中击败 top 席位的赢家也表现出更强的生产期 SELL 活动和更广
产品组合；但该样本是每队最多 1 场近期败局，可能混入同族磁带对打、坏种子或小分差
偶然性，只能生成假设。真正要刻画 top 弱点，需重采多场败局，并优先选择大比分、
非镜像、非同源、跨 seed 重复出现的失分形态。

基于该诊断开启的 `CARD-V44-PRODUCTION-CASHFLOW-HEAD` 已在 train screen
提前停止，状态为 `DECIDED_REJECT_TRAIN_SCREEN`。本卡没有读取 validation 或
holdout，没有修改 root `main.py`、`actions.json`、`LICENSE.txt`，没有打包或上传。
证据见 `src/agent/experiments/prereg/v44_production_cashflow_head.json` 与
`src/agent/experiments/results/v44_production_cashflow_head/`。

训练块使用 seeds `5420-5423`、三名族外/半族外对手、双座位。两个保留变体均为
0 crash 且 100% 触发，但结果明显为负：`v44_cashflow_tomato_priority`
为 `3W/0D/9L` seed/opponent clusters，mean_delta `-934.08`；
`v44_cashflow_value4` 为 `3W/0D/9L`，mean_delta `-1185.58`。seed 5420
的正信号没有跨 seed 稳定复现，因此不能继续 validation。该结果只否定“在生产期
把未用市场槽填上当前 shed 额外 SELL”的具体做法；它不否定 continuation-aware
规划头或离线生成后烧录的路线。

下一步自研方向应收窄为：先建一个能解释父包未来销售/库存约束的有限规划头，
只在明确窗口中输出可部署宏动作或条件分支；若不能证明 teacher advantage 能保留到
编译版本，就停止。不要再跑盲目的 sell-more wrapper，也不要把 replay 中的
“卖得更多”当作可直接移植机制。

当前自研线没有新的 `PLAN_READY`。下一张卡必须从最新 `origin/main` 新开
`exp/win/...` 分支，并先预注册 continuation-aware planner 的状态边界、
保护集、teacher advantage 判据、编译保真判据和未用 seed；不得在本分支继续追加
第二个改动型生产候选。

## 当前研究卡状态（2026-09-16，V45）

`CARD-OSS-V45-REPRODUCTION` 已完成预注册验证并上传，状态为
`UPLOADED_WAITING_PUBLIC` / `WAITING_FOR_CONVERGENCE`，class 为
`PRODUCTION_CANDIDATE`。捕获来源为
`ahmedberatozer/kaggriculture-v45-first-turn-wheat-round-trip`，解码源码
SHA-256 为 `2536d41ed5a00c75204b6350f1c76c54259c774cb065ba2a3a0072eedf210d94`，
固定 seed-0 探针为 `DONE` / `204781.0`。该探针只用于身份和可运行性检查。

V45 相对 V44 的直接闭环验证使用双座位、16 个独立 seed：
train `5404–5411` 为 `8W/0D/0L` seed clusters，confirmation `5412–5419`
为 `8W/0D/0L` seed clusters、`16W/0D/0L` games，Wilson 95% 下界
`0.676`，0 crash。V45 的隔离包通过空目录 smoke、包结构审计、
`boundary_scan`、`smoke720`、`run_episode` 和全量测试
`753 passed, 93 deselected`；`submission_guard` 允许其作为新 challenger。

V45 于 **2026-09-16T01:27:43.820000+00:00** 上传为 `56266203`。CLI 在
**2026-09-16T01:46:58.6976309Z** 观测其状态为 `COMPLETE`、publicScore
`873.8`；后续 CLI 在 **2026-09-16T08:36:33+00:00** 观测 publicScore
`2720.5`，latest-two 为 `{56266203, 56258575}`。这些都是动态公开榜观察，
必须带时间戳引用；早期低分不得称为 V45 收敛分数、最终强弱或停止观察依据。
包 canonical v3 为
`c6cd3dd6fcd4736847caa3792e648ae04414c72ffb3ada4a201dfa0d56a7c1a1`，
行为指纹为 `73f9d929a786a414daa962c2f5d95cbc35f751ccbcf38c3799913b2d6bf47770`。
当前只记录线上观察，不据动态分数轮换，也不命名 incumbent。

静态差异中作者明确标注新增 `EXP284` first-turn WHEAT round trip。
机制账本已将其登记为 `action_sequence`，但 V45 整包的闭环胜负不能证明
`EXP284` 的单独因果价值；尚未进行该机制消融。V45 confirmation 是
8 个 seed clusters / 16 mirrored games；16 seed clusters / 32 games 是
train+confirmation 合并口径。

## 当前研究卡状态（2026-09-15，V44）

`CARD-OSS-V44-REPRODUCTION` 已完成并上传，状态为
`UPLOADED_WAITING_PUBLIC` / `WAITING_FOR_CONVERGENCE`，class 为
`PRODUCTION_CANDIDATE`。它承接 Ahmed V44 的直接来源捕获：
`ahmedberatozer/kaggriculture-v44-winning-the-same-turn-sale-race`。
V44 的源码 SHA-256 为 `797d9bca...10264e2f`，seed-0 探针为
`DONE` / `204781.0`，但探针只作身份检查，不能替代闭环比较。

本卡的观察是 V44 新增 `EXP283` 同回合销售竞争保护：在检测到路线和
销售前缀形成抢售时，将 `_R37` 销售保留窗口从 8 延长到 24。假设该
状态条件在闭环中可触发且改善胜负，而非只改善终局现金。三锚定位使用
新种子 `5364–5371`，对 V42、Lynn V4、shop0913 均为 `ABOVE`，但整体
仍是 `SATURATED_NO_RESOLUTION`，只作继续门，不作排序或上传授权。
确认段使用 `5372–5387`：V44 对 V43 为 `16W/0D/0L` seed clusters、
`32W/0D/0L` games，Wilson lower `0.806`；对 V42 同为
`16W/0D/0L` seed clusters、`32W/0D/0L` games，Wilson lower `0.806`；
0 crash。`5388–5403` 保持封存未读。

证据 caveat：预注册文件的 `registered_at` 为
**2026-09-15T16:10:00+00:00**，晚于 `decided_at`
**2026-09-15T16:06:57.149302+00:00** 与上传时间
**2026-09-15T16:07:13.717000+00:00**；因此不能用该时间戳证明“先预注册
后运行”。此外，预注册确认文字写的是 V42 加两个独立参考对手，实际确认记录为
V43 与 V42；独立参考只出现在三锚 continuation screen。该上传决策因此应表述为：
同族直接 H2H package gate + 发布验证支持 challenger 上传，但不证明 `_EXP283`
的独立因果价值。

发布验证通过：`753 passed, 93 deselected`，JSON 解析 552 个文件 OK，
机制账本校验 OK，`boundary_scan` OK，`smoke720` OK，`run_episode`
seed `5399` 为 `DONE/DONE`，production package check OK，V44 隔离包
smoke OK，`submission_guard` allowed。V44 上传为 `56258575`，上传时间
**2026-09-15T16:07:13.717000+00:00**，同刻 `PENDING`。至少
**2026-09-15T18:07:13.717000+00:00** 后再观察，不按早期分数轮换。
CLI 在 **2026-09-16T08:36:33+00:00** 观测其状态为 `COMPLETE`、
publicScore `2680.7`，latest-two 为 `{56266203, 56258575}`。
包级结果不证明 `_EXP283` 的因果价值；机制账本中保留为可复核候选。

## 当前研究卡状态（2026-09-15，最新）

`CARD-OSS-LATE-REFRESH` 已完成三锚定位，状态为
`DECIDED_NO_UPLOAD` / `STOP_AND_REPORT`，class 为
`PRODUCTION_CANDIDATE`，submission_capable 为 `true`。本卡承接最新
`--search kaggriculture` 入库，但三锚定位未达到确认门，因此没有读取后续
验证段、没有修改 production、没有上传。

**Observation**：2026-09-15 的公开代码刷新出现 14 个新来源。静态提取后
只有 5 个可运行 agent；其中 `market-smart-recovery` 与 `sunil v6` 的
`g0_pass_digest` 相同，且与已登记 V43 行为指纹同组；`pipe-5-terminal-boost`
在已提取源码第 696 行语法损坏。剩余两个非重复候选为
`market-momentum-farming` 与 `fields-of-fortune`。

**Assumption**：至少一个非重复候选在当前公开候选集合中位于 V42 高锚之上，
或能提供值得进入闭环确认的不同强度区间。

**Falsifiable prediction**：在同一批新种子和双座位下，候选若高于 V42，
应在高锚配对中出现可复核的胜负差；若只高于中锚或弱锚，则只进入相应的
定位区间；三锚全部无负局时标为 `SATURATED_NO_RESOLUTION`，不输出排序。

**Solution / controlled result**：先对两个候选分别与
`ahmed_v42`（high）、`lynn_v4`（middle）、`shop0913`（weak）做三锚定位，
使用 seeds `5356–5363`、双座位、每候选 48 局。源码必须与本次捕获的
SHA-256 完全一致；候选重复、探针失败或状态非 `DONE` 的来源不进入对局。

**Continue gate**：零 crash、所有局 `DONE`，且至少一个候选在高锚配对中
不低于预注册的确认门；否则本卡 `STOP_AND_REPORT`。三锚只决定是否值得
进入确认或完整天梯，不直接授权上传。

**Controlled result**：两个候选的 96 局均为 `DONE`、0 crash。
`market_momentum` 对 high `ahmed_v42` 为 `0W/16L`，对 middle `lynn_v4`
为 `0W/16L`，对 weak `shop0913` 为 `2W/14L`；其三锚定位为
`BELOW_WEAK_ANCHOR`。`fields_of_fortune` 对 high、middle、weak 均为
`0W/16L`，定位同为 `BELOW_WEAK_ANCHOR`。面板有负局，属于
`RESOLVED`，不是饱和误判。

**Conclusion**：本批新来源没有显示能打败 V42，也没有候选值得进入确认。
`market_momentum` 的两个弱锚胜局不足以抵消对高锚和中锚的全败；不能因其
源码非克隆就进入缝合或上传。后续若有更新版本，应重新捕获并核对源码哈希，
不得沿用本卡结果。

**Confirmation / upload gate**：只有定位通过后，才另取未使用种子建立
闭环确认；必须同时满足 V42 高锚与至少两个独立族外考官的配对门、运行时和
打包门，之后才允许进入上传流程。不得以 seed-0 reward、作者自述或公开分
替代该门。

**Source evidence**：

- `replay_catalog/references/oss-captures-2026-09-15-late.json`
- `nathanjacob/kaggriculture-pipe-5-terminal-boost`：可提取但 `PROBE_ERROR`
  （源码语法错误）
- `alperen5252525/market-momentum-farming-kaggriculture`：
  `main.py` SHA-256 `931a5e47bb3c43ac8c1f738368a804e52c0b7d1d2317a7f779b439bf44a02b00`
- `ayeshasummaiyya/fields-of-fortune-strategic-farming-agent`：
  `main.py` SHA-256 `fe5412ed2ae1030c13579d8a602d548716d557755355ed1d2551a867e4fd4aa7`

**Forbidden**：修改根 `main.py`、`actions.json` 或 `LICENSE.txt`；读取验证或
holdout；使用作者 notebook 输出作为强度证据；在确认门前上传。

## 当前研究卡状态（2026-09-15）

此前的 `CARD-V43-LATE-ECONOMY-CANDIDATE` 已完成 train screen，状态为
`DECIDED_INCONCLUSIVE_TRAIN_GATE` / `STOP_AND_REPORT`，当前没有
新的 `PLAN_READY` 卡。预注册、完整 train 结果和决定记录分别见
`src/agent/experiments/prereg/v43_late_economy_candidate.json` 与
`src/agent/experiments/results/v43_late_economy_candidate/`。

本卡的 240 局 train screen 全部 `DONE`、0 crash，但目标闸门要求至少一个
消融在 day 18+ 改变动作路径；R51 没有观察到差异，R95 的差异只在
steps 252/254/256/343，R97 只在 steps 343/362，均早于 step 432。
因此没有读取 validation 或 holdout，也没有上传授权。R97 关闭在 V42
对照上退化为 2W/6D/8L，而 source-locked V43 为 4W/12D/0L（16 局）；
这只能说明该关闭方向有害，不能反推原 R97 的全局机制价值。

同时，`v43_without_r95_replenishment` 在同一批 V42 cells 上是明确正向的
候选发现信号：相对 source-locked V43，它把 6 格 `D->W`、0 格退化、
10 格不变；但独立统计单位是 seed 聚类（改善 3、不变 5、退化 0，
双侧 sign test `p=0.25`），不是 6 个座位格。该信号来自同族近亲
V42 对照，不构成上传或晋级授权；若后续重开生产候选卡，必须用族外考官
和新 seed 复核。`v43_without_r95_r97` 与
`v43_without_r95_replenishment` 的 train 汇总完全相同，说明本 slice
中 R95 缺席时未观察到 R97 的额外效应。

`train_summary.json` 中 R51、R95 及 R95+R97 组合等面板含有无负局的
`SATURATED_NO_RESOLUTION`，不据此按 margin 排序；但 summary 已保留
`paired_shifts_vs_first_candidate`，用于报告同格离散位移。下一步须重新进行
portfolio review，不能在本分支继续相邻 guard 消融。

## User-requested observer maintenance (2026-09-13)

Observer maintenance is integrated into main. The implementation originated at
`52f63e0` and adds a bounded observation cache and optional native scheduler; no
strategy research, new evaluation seeds, upload, production change, automatic
DAG inference or convergence decision. Current strategy card authorizations are
not changed. Contracts and commands: BLUEPRINT / REPLAY_GOVERNANCE observer sections.
Validation: 14 focused tests passed, PowerShell parser passed, diff check passed.
Online smoke run started 2026-09-13T02:00:46Z and completed 02:01:38Z; collected
3 complete replays plus 1 notebook with no errors after the CSV-footer fix.
Exact command history and hashes are in the local observer latest.json/state.json.
This smoke test does not measure strategy quality or create a replay research pool.

## 1. 当前状态

> **战略指针（2026-09-16 起）**：双线（开源线 / 自研线）战略全文见 **`docs/STRATEGY.md`**
> （owner 与边界见 `docs/BLUEPRINT.md §18`）。任何新卡开工前先看它的两条硬约束：
> ① **上传槽是稀缺资源**，最后一笔"来得及读分"的上传约在 **09-25**，研究可延续到截止但发布窗口在 09-25 前后关闭；
> ② **自研采用"先复现，再超越"**：**Stage P（能力复现/POC）判据是「非劣」**，
> **Stage S（增量超越）才要求「更优」**，两级不得混用。
> 首阶段自研的具体形态：**只复现一个开源机制**，并把**该机制消融得到的效应量 Δ 当标尺**
> （Δ 由消融免费给出，因此不必预设 MDE）；另须预注册**触发率普查**与**接回成功率**。

2026-09-15：`CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE` 已收为
`DECIDED_ACCEPT_FOUNDATION`，`STOP_AND_REPORT`，没有 `PLAN_READY`。新增结构化机制账本
`replay_catalog/references/oss-mechanism-inventory.json`，owner 见
`OPEN_SOURCE_COMPARISON.md` / `BLUEPRINT.md`：账本把 OSS 血缘节点与机制行分开，
保留 `DERIVED_FROM` / `FORK_OF` / `CLONE_OF` / `BORROWS_MECHANISM` 边型、作者层名、
可证伪测试、`composable`、`ablatable` 和 `measured` 状态；未测作者说法保持
`UNVERIFIED_CLAIM` 或 `STATIC_CONFIRMED`，不当作缝合证据。

同卡按规定用 `--search kaggriculture` 刷新当前公开代码（列表 `captured_at`
**2026-09-15T03:37:03.623175+00:00**；pull/probe 索引 **2026-09-15T03:38:24.185067+00:00**）。
V43 初次提取器漏识别 `SOURCE_BYTES`，随后已修复并由独立捕获重新登记：
`replay_catalog/references/oss-captures-2026-09-15-v43.json`，notebook SHA-256
`8bd567ed…becd90`，解码 `main.py` SHA-256 `919fc1d6…a08ed`，seed-0 PASS
探针 `DONE` / `204781.0`。三锚旧结果仍只作历史诊断，不能回填为 V43 的强弱结论。
V43/V42 新卡 `CARD-OSS-V43-REPRODUCTION` 使用 seeds `5212–5275`、双座位、128 局：
`73W/54D/1L`，seed clusters `36W/28D/0L`，0 crash，paired score `0.78125`，
Wilson 下界 `0.6657`。该结果满足本卡直接发布门，但 seed-cluster 面板无负簇，
按契约标为 `SATURATED_NO_RESOLUTION`，不输出总榜排序或因果归因。
隔离包已于 **2026-09-15T05:21:59.153000+00:00** 上传为 challenger
`56246289`，状态 `PENDING`；未改 root `main.py`，未命名 incumbent，未执行 restore。
发布记录、包哈希和 latest-two 观察见 `docs/SUBMISSIONS.md`、
`replay_catalog/submission_artifacts.json` 和
`src/agent/experiments/results/oss_v43_reproduction/decision.json`。
该卡当前状态为 `UPLOADED_WAITING_PUBLIC`；至少 **2026-09-15T07:21:59.153000+00:00**
后再读线上状态，不按早期分数轮换。机制账本新增 `ahmed_v43` 与
`_R51_WAREHOUSE_CLOSE`，但只记录为包级 H2H 伴随证据，尚未完成机制消融。

2026-09-15：`CARD-OSS-ANCHOR-TRIAGE` 已收为 `DECIDED_ACCEPT_FOUNDATION`
（不可上传）。本卡把新开源代码入库后的便宜定位流程落成工具：
检索命令必须带 `--search kaggriculture`，先按源码哈希和身份探针去重，再用
高 / 中 / 弱三锚双座位小样本定位。该卡承认非传递性：三锚定位只判断候选是否值得
进入完整天梯或闭环生产候选门，不给最终线上排序、不授权上传。若候选对三锚均无负局
或同族面板饱和，标 `SATURATED_NO_RESOLUTION`，保留原始摘要但不输出 accept/promotion。
证据见 `src/agent/experiments/results/oss_anchor_triage/decision.json`；
`tools/oss_anchor_triage.py` 与 T0 契约测试已交付。当前不改变根 `main.py`、`actions.json`
或线上 latest-two；不消耗 Wilson seed；没有 `PLAN_READY`，下一次 outcome-bearing
开源代码定位必须另起新卡并写明候选、三锚和未用 seed。

2026-09-15 公开刷新卡（`CARD-PUBLIC-REFRESH-VICTORY`）在
`exp/win/public-refresh-victory` 收为 `DECIDED_NO_UPLOAD` / `STOP_AND_REPORT`。
本卡没有修改根 `main.py`、`actions.json` 或上传。CLI 快照显示 V43 `56246289`
在本卡期间 publicScore 仍上升，不能按当前分数判定收敛弱；episode listing
快照（`captured_at` **2026-09-15T07:11:20.766972+00:00**）显示 V43
公开局 **29W/0D/2L**，中位 margin **+19900**。两场败局 raw replay
已选择性下载并做派生诊断：均为近镜像/疑似同源小分差局（动作 JSON 差异分别为
7 step 与 34 step），只支持 mirror fragility 观察，不支持“V43 已弱收敛”结论。
后续 follow-up 快照（`captured_at` **2026-09-15T07:28:25.659098+00:00**）
显示 V43 公开局 **32W/1D/5L**，mean margin **+20833.5**、median margin
**+12935**；CLI submission list 近同窗口观测 publicScore **2567.8**，仍不得视作
收敛。5 场败局派生诊断分为 **3** 场近镜像小分差、**1** 场发散小分差、
**1** 场发散后段经济缺口；`c0nrad` 局是当前最有用的非镜像线索，表现为 V43
早中期领先后在后段资产/经济结构上被反超。

同拍用 `--search kaggriculture` 拉取 9 个最新公开 notebook，2 个可提取并通过 seed-0
PASS 探针：`lynnsakurai/farming-score-v5-timing-optimized` 与
`kenanzhang9/notebook6cc8bf1c92`。三锚定位 seeds `5276–5279`、48 局、0 crash：
`lynn_v5` 位于 high `ahmed_v42` 与 middle `lynn_v4` 之间；
`kenan_2026_v1` 位于 middle 与 weak `shop0913` 之间。确认段 `5280–5295`
未读，上传门未达成，下一次上传仍需先证明能超过当前高锚 V42。机制账本新增
`lynn_v5_timing` / `kenan_2026_v1`，其中 `_R37_HORIZON_5_STREAK` 仅为
静态+探针级线索，未消融，不进缝合队列。证据：
`replay_catalog/references/oss-captures-2026-09-15-public-refresh-victory.json`、
`src/agent/experiments/results/public_refresh_victory/anchor_triage_summary.json`、
`src/agent/experiments/results/public_refresh_victory/v43_loss_replay_diagnosis.json`、
`src/agent/experiments/results/public_refresh_victory/v43_loss_replay_diagnosis_followup.json`。

2026-09-15 Thomas Tschinkel 当前公开回放诊断（分支
`exp/win/tschinkel-live-lineage-probe`）：榜单页 `captured_at`
**2026-09-15T08:00:33.745356+00:00** 观测到 `Thomas Tschinkel`
teamId `16719123` 在 page rank 45、score **2895.8**；这是动态外部观察，
不是收敛或机制证明。随后记录其当前两条提交与 6 局公开 raw replay
（catalog `captured_at` **2026-09-15T08:02:55.801193+00:00**，
episodes `109205566/109208220/109211714/109212761/109213819/109214376`）。
对我方 frozen `56079695` fixture 以及 Thomas 公开 74.5 / 93.8 / 95.5
三版源码，在这些 recorded states 下逐步调用并比较 action：四组均为
6/6 行 `match_rate=0.0`，step `226/360/433` 三个旧路由切换观察点匹配数
均为 0。结论只到这里：当前 Thomas 私有包不再是这些旧公开包的同一动作轨迹；
不能据此否定共享思想或重建其源码。

同一批 6 局画像（5W/0D/1L，margin mean **+3849.3**，min **-6219**，
max **+9363**）显示一个可测但未消融的机制线索：6/6 在 step 2 前完成
早期 WHEAT 买卖融资、5 次雇工、`2 COW + 2 SHEEP` 开局，6/6 于 step
151 和 266 解锁第 2/3 象限，1/6 于 step 434 解锁第 4 象限；峰值组合覆盖
WHEAT/CARROT/STRAWBERRY/MELON 与 COW/SHEEP/GOOSE。机制登记为
`UNVERIFIED_REPLAY_OBSERVATION` 或 `SPECULATIVE`，不是上传授权。证据见
`src/agent/experiments/results/tschinkel_live_lineage_probe/{decision.json,current_tschinkel_replay_profile.json,current_*_probe.json}`；
新增工具 `tools/tschinkel_lineage_probe.py` 与 `tools/reference_replay_profile.py`。

2026-09-15 `CARD-EARLY-ANIMAL-OPENING-PROBE`（分支
`exp/win/early-animal-opening-probe`）：基于已推送的 Thomas 当前回放诊断
`origin/exp/win/tschinkel-live-lineage-probe` `22e6d5f`，只比较 V42/V43
file agent 对 PASS 的 8 个固定 seed 开局画像（`captured_at`
**2026-09-15T08:20:02.265592+00:00**），不改源码、不上传、不读
validation/holdout。V42 与 V43 在所有采样行共享同一开局：step 1
`BUY_PRODUCT WHEAT 5 + 10`、`SELL WHEAT 60`；step 2 `SELL WHEAT 13`、
`BUY_PRODUCT WHEAT 5`、5 次 `HIRE`、`BUY_ANIMAL COW 2`、
`BUY_ANIMAL SHEEP 2`；并同样接上 step 151 / 266 扩地曲线。结论：Thomas
当前回放里的早动物融资开局是对 Ahmed 系已有机制的旁证，不是 V43 缺失模块；
本方向停止，不实施缝合。下一步更有信息的是 V43 `c0nrad` 败局的 day 18
以后后段经济结构差距。证据见
`src/agent/experiments/results/early_animal_opening_probe/{opening_profile.json,decision.json}`。

2026-09-15 `CARD-V43-LATE-ECONOMY-PROBE` 已收为
`DECIDED_INCONCLUSIVE_OPEN_LOOP_NOT_REPRODUCIBLE` / `STOP_AND_REPORT`。
它从 V43 线上动态窗口的非镜像败局出发，而不是从未收敛 publicScore 出发：
`109205382` 对 `c0nrad` 显示 V43 早中期曾领先，后段被资产/经济结构反超。
开环 raw replay probe 对三个新增败局均 `DONE/DONE`，但原始 margin
`-3433/-729/-6344` 被复跑为 `+72315/+96699/+136659`；说明 recorded opponent
actions 脱离原局状态后不能复现该压力，不适合作为 V43 调参 oracle。本卡没有读取
train seeds `5300–5315` 或 validation seeds `5316–5331`，没有改根 `main.py` /
`actions.json`，没有上传。后续应改走真实闭环 H2H 与源码 diff 机制，而不是开环败局复跑。

2026-09-14 v5 静态复扫（`captured_at` **2026-09-14T11:42:50.008657+00:00** pull，
索引 **2026-09-14T11:42:56.822083+00:00**）：Aurax v5 已重新捕获并登记为
`tape-shoprouter-first2shops144-plan648-13` 家族的 `repair` 后继，notebook SHA-256
`95766a...2ece1`，提取 `main.py` SHA-256 `7c821b...1e3ea`，engine pin
`kaggle-environments==1.32.7`，seed-0 PASS 探针 `DONE` / `204781.0`。相对 v4
的静态差异包括资金化开局、care horizon、wheat reserve、输入保护和动物存活保护；
这些是代码血缘事实，不是强度排序或晋级证据。Ahmed 当前列表没有 v42+；最新仍为
v41（列表观测时间 **2026-09-14**，命令输出受 Windows 编码修复后确认）。v5
尚未进入实验卡、production 或线上提交。

2026-09-14 评估仪器修复：`tools/public_candidate_screen.py` 现对“对每个考官均无负局”的
候选标记 `SATURATED_NO_RESOLUTION`，并在该面板存在饱和候选时清空 `ranking`；原始逐局、
逐考官摘要仍保留。该变更只修复可分辨性契约，不改变 production、latest-two、策略代码或
任何线上提交。契约测试 `tests/t0_contract/test_public_candidate_screen.py` 5 项通过；
当前仍没有 `PLAN_READY` 卡，也未因此启动新实验。

2026-09-14 收口审计更正：当前 **STOP_AND_REPORT，没有 PLAN_READY**。
V41 整包筛查与 V39 模块移植是两个历史阶段/卡号，不将它们改名合并或补造预注册。
`closeout_audit.json` 已逐项重算 240 局，唯一键、源码清单哈希及汇总均吻合。
但是原 B 组缺少声称装入的 `_r124`；开局替换范围过宽，B/E 重复插入了父包
已有 wrapper（顶层 agent 定义 A=22、B=44、E=47）。因此 B/E 的
`18W/0D/30L` 只说明错误装配物退化，**不能否定正确的 funded opening**。
C/D 与 A 的 48 局终局奖励和胜负相同，未采动作轨迹、触发率和被吞合同错误，
不能声称行为等价、未触发或机制无效；DONE/0 crash 不等于 0 illegal。

原 `DECIDED_REJECT_TRAIN_SCREEN` 只保留在 `status_history`；当前登记状态改为
`INVALIDATED_INVALID_ASSEMBLY_AND_INCOMPLETE_MEASUREMENT`，机制结论为
`INCONCLUSIVE_INVALID_ASSEMBLY_AND_INCOMPLETE_MEASUREMENT`。
144 局 V41 整包筛查中 V39/V41/aurax_v5 均扫过三个考官，但完整面板缺少原注册
的 production control，不能宣称通过其严格改善门；现金排序只是描述性筛选。
V39 模块卡仅找到可变 Markdown 规格，没有独立、可核验时序的 prereg JSON，
登记 `UNREGISTERED_POSTHOC` 的证据边界，不补写伪预注册。
详见 `src/agent/experiments/results/oss_v41_composition/closeout_audit.json`；
历史细节见 `EXPERIMENT_HISTORY.md` 对应收口条目。

装配器已修正边界和 B 缺层，并拒绝覆盖已有产物；本次仅做合成/静态工程验证，
没有生成新对局结果。原 240 局、原生成物/清单保留，已见 train
`5000–5007`、`5100–5107` 禁止作为新验证样本，validation/holdout 保持未读。
新 OSS ingest 刷新使用独立捕获目录，失败或未提取时不得执行旧缓存 agent。
7 份晚批 capture 的已列文件全部通过哈希审计。arsgorynich 仅在 seed-0 PASS
探针中未被区分，继续暂缓实验；不据单探针建立全行为等价 DAG 边或永久排除。

CLI `captured_at` **2026-09-14T11:08:53.897647+00:00**（北京 19:08:53）：
V41 `56227059` **2681.3**、`56207479` **2494.7**，均 COMPLETE，仍为 latest-two。
此前 **2026-09-14T10:10:23Z** 的 2187.8 / 2487.8 是较早观测，已被新快照覆盖；
分数变化不能单独归因为 Bradley–Terry，也不构成收敛或晋级结论。
上传台账、包哈希及两槽索引已补记，见 `SUBMISSIONS.md` 和
`replay_catalog/references/onlyfarms-submission-closeout-2026-09-14.json`。
本次没有上传/轮换/生产修改，没有指定命名 incumbent。

2026-09-14 开源复扫（`captured_at` **2026-09-14T03:16:36Z** list / **03:20:47Z** pull）：生产 git 根仍是 shop-router-0909。CLI submissions `--csv`（`captured_at` **2026-09-14T03:19:52Z**）latest-two 为隔离包 `56207479` aurax7 reactive-v4 **2534.1** 与 `56207467` Ahmed v40 **1814.8**（均 COMPLETE；满 2h 已过；相对 00:12Z 的 2559.5 / 1770.0 仍在动，不轮换）。v40 公开 notebook 本拍 `403 Forbidden`，不在 `kernels list --user ahmedberatozer`；线上隔离包是仅存副本。公开新核里**最强可执行层**是 `ahmedberatozer/kaggriculture-v41-review-candidate`：13 盘 0909 家族 + v39 修补 + 资金化原子开局模块（`_r124/_r127/_r128`，改编自 Rayk）。同拍 IsolatedFileAgent seed 0 vs PASS：V41 **204781**、v39 **204784**、aurax7 v4 **204431**、生产 0909 **195736**、`yhay81/shop-router-0913` **162963**。seed 0 双座位草图 V41 两座位胜过 v4 与 0913；这是 `UNREGISTERED_POSTHOC`，不是 STRICTLY_BETTER，也不是作者自称的 128/128。0913 是新家族（29 盘 / 64 世界，与 0909 的 13 盘零哈希重叠），但是薄查表、无修补，本草图弱于 V41。Guru v53 与 Renji best-agent 的 `main.py` 与 v39 逐字节相同，不是新家族。热度榜第一的 `kaggriculture_utils_v1` 是评测本，不是对手。license 仍 UNVERIFIED；不改根包、不上传、不自动 restore。没有 `PLAN_READY` 卡。

操作者诊断（累积失败，不是新搜盘卡）：① 全量 `STRICTLY_BETTER` 适合选最终包，不适合增量施工；公开作者用「针对情境改善 + 不破坏其它」叠层（Ahmed v25→v41）。我们约 20 张卡全量拒绝、从对照重开，零累积层。② 对已收敛 13 盘做边缘扰动的期望收益≈0；公开进展是加状态函数式模块（市场模型 / 终局规划 / 探针 / 开局资金），不是旋钮。③ 考官只有饱和的 Tschinkel 或同族 2700，好想法和坏想法看起来一样。禁止序列拼接仍然成立；模块级添加（读状态、返回调整）才是公开生态的组合方式，header 互相 attribution。本诊断不自动开下一张 `FOUNDATION`/`DIAGNOSTIC`。

公开局复盘（catalog `submission_snapshot.captured_at` **2026-09-14T03:40:34Z**）：aurax7 v4 `56207479` 本地 135 局（含 1 场 VALIDATION 自对弈），公开 **74W/7D/53L**，胜率 0.552；己方现金均值 99876、中位 96362、最小 45555；扩地 3 象限 101 / 4 象限 33。败局对手分散（无单一克星），最大分差 `feel the agi` 10259。v40 `56207467` 只编了 API 窗口 93 局里最近 32 局（`local_raw_only`，snapshot **2026-09-14T03:44:59Z**），**29W/1D/2L**，不能拿 0.91 去比 v4 的 0.55，也不能当成 BT 已收敛；两场负是 `kimuraaa`（分差 25702）和 `Junliang Ye`（1068）。Hungarian 时代 raw 已从 `replay/submissions/` 删除，catalog 仍在。Herd-Safe 2700 的 102 局已 gzip。不轮换、不上传 V41。

2026-09-14 早：生产 git 根仍是 shop-router-0909。CLI submissions `--csv`（`captured_at` **2026-09-14T00:12:36Z**）latest-two 为隔离包 `56207479` aurax7 reactive-v4 **2559.5** 与 `56207467` Ahmed v40 **1770.0**（均 COMPLETE；满 2h 已过；分数仍可动，不轮换）。同拍 `numTotal=47` `numAllowedNow=5`。两包 license UNVERIFIED，不是 git 根生产。操作者预测 v40 最终会靠近 aurax7，**不是**已测收敛。没有 `PLAN_READY` 卡。不搜盘、不改根包、不自动 restore。

2026-09-13 阶段收口（`CARD-PORTFOLIO-STAGE-RESET`，`STOP_AND_REPORT`）：近期 root-0909 的 route remap、孤立 feed、terminal fertilizer、sales-first、wheat top-up 等小修补没有形成可晋级的跨考官闭环改善；它们不再构成可继续搜索的旋钮族。**当前线上安全锚是 latest-two，不是根 0909**：Herd-Safe 2700 `56178485` 与 Two Coins `56176853`。上一次有界观察 `.research/competition-observer/latest.json` 的 `captured_at` **2026-09-13T02:01:38.899647Z** 只各抽到一局（2700 为 1L、Two Coins 为 1W），两者均 `WAITING_FOR_OBSERVATIONS`，不得据此轮换、宣称优劣或写成收敛。Herd-Safe 相对根 0909 的旧 file-mode 探针虽为 6/6（`src/agent/experiments/results/herdsafe_vs_root_probe.json`），但该反向结果只说明完整包值得作为参考，不证明任何组成部分，也不授权复制。Two Coins 的外部许可证结论仍为 UNVERIFIED，不能作为生产来源；但其已上传包的完整夹具现由 `main.py`、`actions.json` 哈希和 seed-0 行为指纹冻结，可作为 latest-two 的审计考官。

本阶段不再开 `PLAN_READY`。下一张生产卡的准入前提是：在 latest-two 的同一机制层找出一个可审计、可观察、能接回原日程的分歧，并给出跨至少两个独立考官的预注册闭环设计。每张卡结束先回答最大不确定性是否下降；连续两张未改善 latest-two-control 的闭环胜率后，必须再次 `STOP_AND_REPORT`，不得自动继续相邻旋钮。上传后的 challenger 至少满足 2 小时、完整对局量、约 8 场败局或预注册样本条件、无错误及 latest-two 安全检查前，一律 `WAITING_FOR_CONVERGENCE`。

latest-two 夹具审计随后确认：Two Coins 与 Herd-Safe 2700 的 `main.py`、`policy.py`、`router.py` 逐规范化字节相同，`actions.json` 解析值相同；唯一行为配置差为 `settings.json` 的 `sale_horizon: 2` 对 `3`。因此不得把 Herd-Safe 的差异归因于番茄、饲料、肥料、牲畜或订单重排——这些层已同时存在于两个包。此结论由 `tests/t0_contract/test_latest_two_fixture_integrity.py` 固定；它是代码血缘/行为身份事实，不是 horizon 3 相对 2 的新闭环价值证据。

已归档的 `CARD-OSS-SALE-WINDOW-H2H` 则给出该唯一差异的**同族诊断**价值证据：`captured_at` **2026-09-12T03:45:19Z / 03:48:40Z / 03:51:56Z**，隔离双座位 H2H 的 train、validation、holdout 三个互斥 8-seed 块中，Herd-Safe 2700（horizon 3）均相对 Two Coins（horizon 2）为 `8W/0D/0L`，Wilson 下界各为 `0.676`，零 crash；原始 JSONL 与预注册现存于 `src/agent/experiments/{prereg,results}/oss_sale_window_h2h/`。该卡 class 为 `DIAGNOSTIC`、明确禁止上传，故只解释为何 2700 已在 latest-two，**不**证明相对外部考官或线上场的提升，也不授权重跑 horizon 邻域。

2026-09-12：生产 git 根仍是 shop-router-0909。`CARD-OSS-LINEAGE-ARENA` 已在分支 `exp/win/oss-lineage-arena` 收为 `DECIDED_ACCEPT_DIAGNOSTIC`（包装循环赛 `captured_at` **2026-09-11T16:14:51Z**：`two_coins_repair` 1.0，`guru_economic` / `soil_livestock` 并列 0.786；交叉板 **2026-09-11T16:19:42Z**：0911 Simple 对 0909 与 Tschinkel 8–0，对 `two_coins_repair` 3–5）。该分支当时未合入 `origin/main`；本次收口已将其中可审计的 OSS DAG 与契约测试选择性并入当前 `main`，arena 结果和临时工作文件仍不作为主线策略授权。Codex 收口时工厂卡仍标 `DRAFT`，线上 CLI **2026-09-12T06:38:58Z** 为 Two Coins `56176853` **2364.4**、Herd-Safe 2700 `56178485` **2484.8**（均 COMPLETE；2700 的 2h 最早 06:29:45Z，分数仍可动，不轮换）。其后本仓从 `origin/main` `52f63e0` 开 `exp/win/0909-loss-mechanisms`：选择性移植工厂为 `DECIDED_ACCEPT_FOUNDATION`，`CARD-0909-LOSS-MECHANISMS` 为 `DECIDED_ACCEPT_DIAGNOSTIC` 并 **STOP_AND_REPORT**。没有 `PLAN_READY` 卡。不搜盘、不改根包、不上传。Kaggle 稳定身份见 `replay_catalog/references/operator-identity.json`（`captured_at` **2026-09-12T05:42:14Z**）：username `hoowoo`，TeamId `16658365`；展示名 `CavaradØssi`，队名 `OnlyFarms`；旧 `TeamNames` `Hoo Woo` 是同一队，不是另一支。榜单/top-tier/普查有效窗现为 **2 天**（截止前 14 天 1 天）。`top-tape-census-2026-09-08.json`（`captured_at` **2026-09-08T23:14:26Z**）为 `STALE:4d`。新鲜榜单 `leaderboard-2026-09-12.json`（`captured_at` **2026-09-12T13:57:40Z**）：榜首 Majkel1337 **3234.6**。本卡 CLI submissions `--csv`（`captured_at` **2026-09-12T13:03:33Z**）：Herd-Safe 2700 `56178485` **2411.2**，Two Coins `56176853` **2355.3**；0909 `56146840` **2064.8** 已出槽，仍作 warm 族谱。分数相对 Codex 那一拍已变，只说明 BT 在动，不轮换。

2026-09-12 早些时候：生产源码仍是根 `main.py` 的 shop-router-0909（侧车 `actions.json` + Apache `LICENSE.txt`）。当时执行 `CARD-0909-LOSS-MECHANISMS`。

2026-09-10：生产源码是根 `main.py` 的 shop-router-0909（侧车 `actions.json` + Apache `LICENSE.txt`）。被替换的买 30 King 冻结在 `tests/fixtures/opponents/king-buy30-sell25/main.py`。`CARD-OSS-0909-ISOLATED-ADOPT` 为 `DECIDED_ACCEPT`，挑战包已上传为 `56146840`。研究下一主方向是自研离线动作表（`CARD-OFFLINE-TAPE-FACTORY`，`DRAFT`），不是再调 King 外壳或开局买麦。2026-09-11 源码核验修正了公开包分类（同 13 盘库不是同策略），未改生产、未开工生成器、未上传。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`，
`captured_at` **2026-09-10T15:07:28Z**）：`56146840` shop-router-0909 PENDING；
`56120209` 买 16/留 0 **1250.5**。King restore `56114315` 已被挤出（操作者授权）。
上传时刻 `2026-09-10 15:07:24` UTC；满 2h 最早 **17:07:24Z**（北京 09-11 01:07）。
禁止按分钟轮换。单场公开败局不锁定该分上限：操作者观察（2026-09-10）`56114304` 早期输给 Kobe BRYANT 后靠后续胜局把分拉回。

种子 `3982–4205`、`4206–4397`、`4400–4411`、`4412–4603` 不重用。`origin/main` 登记的下一未用曾是 `4604`。工厂卡 Stage 0 锁定 `4964–4971`，并跳过 `4604–4963`（操作者本机未合入的 OSS/lineage 工作已跑过该段；写入 `do_not_reuse` 前须另做 seed scan，败局机制卡不重用）。Wilson `4612–4803` 仍未读，本卡不占用。

`CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` 仍为 `DECIDED_REJECT`：开局买麦邻域关闭。
`CARD-KING-SHELF-ARENA` 仍为 `DECIDED_ACCEPT_DIAGNOSTIC`。

## 2. 路线组合看板

| 卡 | class | 状态 |
|---|---|---|
| `CARD-OPPONENT-SHELF` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-EVAL-GATE-PROD-CONTRACT` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL` | `PRODUCTION_CANDIDATE` | `DECIDED_REJECT` |
| `CARD-KING-SHELF-ARENA` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OSS-0909-ISOLATED-ADOPT` | `PRODUCTION_CANDIDATE` | `DECIDED_ACCEPT` |
| `CARD-OSS-LINEAGE-ARENA` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC`（证据在 `exp/win/oss-lineage-arena`，未合入本分支基线） |
| `CARD-OFFLINE-TAPE-FACTORY` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-0909-LOSS-MECHANISMS` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-OSS-ANCHOR-TRIAGE` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |
| `CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE` | `FOUNDATION` | `DECIDED_ACCEPT_FOUNDATION` |

`STOP_AND_REPORT`（行为线）：买 32 / 留 5 相对买 30 未能在 Tschinkel + shop-router-0909 上过门。
对照仍为源码买 30。不得把买 32 / 留 5 写入生产。开局买麦邻域关闭。

竞技场完成了生产 King 的货架筛查。商店动作表路线在本样本上明显压过 King，Tschinkel
原版及同指纹行被 King 小幅击败；自己的买 32、买 16 夹具也能击败 King，因此不能把
“打赢 King”当族外晋级门。完整结果与身份补充见 `src/agent/experiments/results/king_shelf_arena/`。
`UNVERIFIED` 行仍只作对手；结果里的许可证审查名单不是采用许可，本卡不开展许可证审查。

`CARD-OSS-0909-ISOLATED-ADOPT` 已过闭环门、替换根包，并以上传 `56146840` 进入公开窗。`CARD-OSS-LINEAGE-ARENA` 已决：包装层第一不是全维冠军；Two Coins 与 Herd-Safe 2700 是两个独立样本，不合成一条策略。Codex 写进 `exp/win/oss-lineage-arena` 的耐久机制（保留可执行骨架、只修销售/库存/订单槽/现金义务/牲畜安全的联动断点）尚未合入本分支的 `MODELING.md` §8.5。研究下一主方向仍是自研离线动作表。`CARD-OFFLINE-TAPE-FACTORY` 已 `DECIDED_ACCEPT_FOUNDATION`（覆盖 Codex 收口时的 `DRAFT`）。`CARD-0909-LOSS-MECHANISMS` 已 `DECIDED_ACCEPT_DIAGNOSTIC` 并停止。开源 `actions.json` 不是训练集。不得在 `exp/win/offline-tape-factory` 或 `exp/win/oss-lineage-arena` 上续做。不得自动再开诊断或 Stage 1。

开源核血缘在 `replay_catalog/references/oss-families.json`，不是研究卡。2026-09-10 已追加 13 盘家族 `tape-shoprouter-first2shops144-plan648-13`，与 4 盘 shopforge 分行。2026-09-14 再追加 Ahmed v39/v41 与 aurax7 reactive-v4 为该 13 盘家族的 `repair` 成员，以及新家族 `tape-shoprouter-0913-first2shops144-plan648-29`。现榜走路普查见
`top-tape-census-*.json`，引用须带 `captured_at`，禁止把名次写进本节当当前状态。
固定 seeds 0–7 是整理回归探针，不是未见样本，不用于 Wilson 推断或策略选择。

## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态特征选择市场订单。它不是统一最优规划器。
公开 notebook 的作者胜率不是公开 BT，也不是本卡指标。可加载 `main.py` 的身份探针是
seed 0 对 PASS 的动作指纹（字段 `g0_pass_digest`）。配对门禁为逐局现金 W/D/L（`>` / `=` / `<`，
无 margin 阈值），再按 seed 取均值。族外面板再把候选与对照的 seed 得分做成 1/0.5/0 配对：
配对平局表示「该 seed 上两边对对手的得分相同」，不是两局现金打平。
历史 `STRICTLY_BETTER` 仍按当时口径阅读。全量配对 `STRICTLY_BETTER` 用来**选最终包**；增量施工的门是「在针对的情境里改善，且不破坏其它已过的情境」。对已收敛磁带做边缘扰动不是加模块。开放环拼接动作序列（任意切点接上下游磁带）不是状态函数式模块组合。饱和考官（Tschinkel 12/12、同族 2700）没有分辨率，不能单独迭代。

## 4. 当前研究卡片

### CARD-OSS-MECHANISM-INVENTORY-AND-ANCHOR-TRIAGE

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；
  **状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`、`POLICY-01`。
- **Observation**：天梯只给横向强弱；缝合需要知道版本链新增了哪些状态函数机制，
  以及哪些只是 clone、动作序列或作者自述。
- **Assumption**：把 OSS 方案拆成 lineage DAG 节点和机制行，并为每个 inferred
  assumption 绑定可证伪测试，可以把“看起来合理”的故事压成可验证候选队列。
- **Solution**：新增 `oss-mechanism-inventory.json` 与 `tools/oss_mechanism_inventory.py`；
  `mechanism_diff(ahmed_v39, ahmed_v41)` 可列出 `_R124/_R127/_R128` 等新增机制；
  `stitch_queue` 只允许 `state_function`、`ablatable`、有测试且达到最低证据层的行。
- **Refresh / triage**：`oss-kernel-list-2026-09-15-search.json` 与
  `oss-captures-2026-09-15-search.json` 记录了当前 `--search kaggriculture` 刷新。
  v43 未提取 agent；`guru_dynamic` 三锚定位在 high/middle 之间；两个 alperen
  候选不进入下一层。
- **Conclusion boundary**：本卡不上传、不改 `main.py` / `actions.json` / latest-two。
  `guru_dynamic` 只获得“值得另开更大天梯或机制分类卡”的资格；v43 只获得“需要 extractor/static review”
  的待办，不得据标题或作者声称评强弱。
- **证据**：`src/agent/experiments/results/oss_mechanism_inventory_and_anchor_triage/decision.json`。
- **下一步**：`STOP_AND_REPORT`，没有 `PLAN_READY`。后续若要提分，应另起新卡：
  要么对高先验 `state_function` 做探针/消融，要么对 `guru_dynamic` 做更大天梯与机制分类。

### CARD-OSS-ANCHOR-TRIAGE

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；
  **状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`。
- **Observation**：标准考官面板已在 v4 / v5 / V41 层饱和；只打一个强锚又会被非传递性
  和同族局部优势误导。
- **Assumption**：高 / 中 / 弱三锚比单对手更能定位新开源代码所处区间，同时仍足够便宜，
  可作为完整天梯或闭环生产候选门之前的 intake filter。
- **Solution**：`tools/oss_anchor_triage.py` 强制 `kaggle kernels list --competition kaggriculture
  --search kaggriculture` 检索口径、候选源码 SHA-256 guard、重复源码拒绝、恰好三锚角色、
  双座位 seed-cluster 摘要、`SATURATED_NO_RESOLUTION` 标记和 Bradley-Terry-ready 记录。
- **Conclusion boundary**：该卡只修仪器与流程，未跑新开源 outcome-bearing 实验，未分配
  Wilson seed，不上传，不改 production。未来某个候选若通过定位，只能进入完整天梯或
  另起 `PRODUCTION_CANDIDATE`；三锚定位本身不是最终裁判。
- **预算**：未来运行时 `workers` 表示 candidate-anchor pair 并发，上限为 pair 数；
  Windows 默认 1，内存观察稳定后再到 2。每个未来 outcome-bearing run 必须另行预注册
  未用 seed。
- **证据 / 交付**：`src/agent/experiments/prereg/oss_anchor_triage.json`、
  `src/agent/experiments/results/oss_anchor_triage/decision.json`、
  `tools/oss_anchor_triage.py`、`tests/t0_contract/test_oss_anchor_triage.py`。
- **下一步**：`STOP_AND_REPORT`，没有 `PLAN_READY`。下一次实际入库/定位需从最新
  `origin/main` 新开卡，使用当前 Kaggle `--search kaggriculture` 结果、完整 provenance、
  去重后的候选和预注册未用 seed。

### CARD-OSS-V39-MODULE-COMPOSITION

- **class**：原登记 `PRODUCTION_CANDIDATE`；**submission_capable**：当前 `no`；
  **distance_to_upload**：`none`；**状态**：已停止，`STOP_AND_REPORT`。
- **Problem**：`POLICY-01`、`EVAL-01`。历史原结论 `DECIDED_REJECT_TRAIN_SCREEN`
  仅保留在 `status_history`；当前状态为
  `INVALIDATED_INVALID_ASSEMBLY_AND_INCOMPLETE_MEASUREMENT`，不能据此关闭原版模块机制。
- **身份**：前阶段 `CARD-OSS-V41-COMPOSITION` 是完整来源筛查；本阶段是 V39
  上的模块移植。两卡曾在同一分支执行，作为历史执行偏移记录，不再沿此分支开卡。
  找不到本阶段独立且事前可核验的注册文件，标为 `UNREGISTERED_POSTHOC`；不补写。
- **实际候选**：A 为 V39；B 是开局改动 + 重复父层且漏掉 `_r124`；C 是 `_r127`；
  D 是 `_r127+_r128`（依赖组合，非纯 `_r128`）；E 含三层但混入重复父层。
- **证据**：`src/agent/experiments/results/oss_v41_composition/`
  下 `module_composition_decision.json`、`v39_module_train_summary.json`、
  `v39_module_train_screen.jsonl`、`module_manifest.json`、`closeout_audit.json`。
- **边界**：240 局数值有效，B/E 的模块归因无效；C/D 仅终局结果相同。
  validation `5108–5115`、holdout `5116–5123` 均未读，无上传授权。
- **下一优先级**：先在合成状态和 seed-0 工程探针上核验装入层、动作差异和合同错误
  计数，再决定是否另从最新 origin/main 注册一次有界复测。当前只完成静态修复，
  不立即重跑 240 局，不扩组合空间，不因饱和考官宣称最强底盘。

### CARD-OPPONENT-SHELF

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`（可扫描可执行对照）、`OPP-01`（公开买麦标签 ≠ 可执行对手）。
- **假设**：hash 钉死的 IsolatedFileAgent catalog 足以让后续生产卡 `scan` 到 King / Tschinkel / 买 32 / 留 5 / 公开 canonical 家族并真的 spawn。**成立。**
- **唯一变化**：`replay_catalog/opponent_shelf.json`、`tools/isolated_file_agent.py`、`tools/opponent_shelf.py`、git 跟踪 `tests/fixtures/opponents/{q32-buy32-hold5,buy16-hold0}`（引用已有 king/tschinkel 路径，不复制第二份字节）。UNVERIFIED 提取物只在 gitignored `.research/open_source/extracted_agents/`。
- **划分**：seed 0 vs PASS 身份探针；无 Wilson 块。
- **指标**：`python tools/opponent_shelf.py audit` 与 `--include-untracked` 均为 `ok 21 rows`；git 四条 seed 0 vs PASS 指纹互异；默认 `pytest -q` **632 passed, 92 deselected**；根 `main.py` 未改。
- **预算**：离线 720 步身份局；无在线搜索。
- **停止 / 决策**：解不出独立 `main.py` 的记 `not_loadable`，未假装登记。不上传。
- **证据**：`replay_catalog/opponent_shelf.json`；指纹 `src/agent/experiments/results/opponent_shelf/fingerprint.json`；结项 `src/agent/experiments/results/opponent_shelf/decision.json`。seed 0 vs PASS 上 `oss-king-v4e-rc4-public` 与 `king-buy30` digest 相同；`oss-farming-score` / `oss-y3uanm-v4-impact` / `oss-tetsutani-shape-the-shop` 与 `tschinkel-router` 相同；`oss-ahmed-v25` 与 `oss-aurax7-reactive-router` 相同。解不出：`oss-prvsiyan-soil-remembers`、`oss-gluzdov-cow-placement`。
- **下一卡**：无。不得在本分支开消费者。

### CARD-EVAL-GATE-PROD-CONTRACT

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`EVAL-01`（配对门禁口径）、生产验收对象（根 King）。
- **假设**：把 `seed_cluster_summary` 改成逐局胜负再按 seed 聚类、把生产指纹/打包扫描对准根 `main.py`、并给 King 最外层 ONLINE PASS，能使验收对象与门禁口径和实际提交包一致。**成立。**
- **唯一变化**：`tools/winrate_gate.py` 聚类规则与懒加载；`tests/t6_stress/test_production_fingerprint.py` 锚点 149105；打包扫描默认包 `main.py`；根 `agent()` 外层 try/except PASS。不改开局买 30 / 卖 25，不上传，不重算历史实验。
- **划分**：无 Wilson 块；seed 0 vs PASS 仅指纹。
- **指标**：默认 `pytest -q` **638 passed, 92 deselected**；指纹/打包/King baseline/winrate_gate 单测；`boundary_scan` / `smoke720` / `package`；King vs PASS seed 0 仍为 **149105.0**。
- **停止 / 决策**：契约修复成立；不授权挑战者。
- **证据**：`src/agent/experiments/prereg/eval_gate_prod_contract.json`；`src/agent/experiments/results/eval_gate_prod_contract/decision.json`。
- **下一卡**：无。

### CARD-BUY32-HOLD5-OUT-OF-FAMILY-PANEL

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`（train 未过，未进入打包/上传）。
- **状态**：`DECIDED_REJECT`。
- **Problem**：`EVAL-01`。
- **假设**：相对生产买 30，买 32 / 留 5 在锁定的族外面板上对每个对手都 `STRICTLY_BETTER`。**不成立。**
- **唯一变化**：候选开局买 32 / 留 5（夹具 `tests/fixtures/opponents/q32-buy32-hold5/main.py`，提交 `56114304`）；对照为根 `main.py` 买 30 / 卖 25，两侧 IsolatedFileAgent。
- **划分**：train `4206–4269`（64 seed，双座位）。validation `4270–4333` 未读。holdout `4334–4397` 封印未读。
- **面板**：`tschinkel-router` + `oss-shop-router-0909`。seed 0 对 PASS 指纹互异。
- **指标（train）**：Tschinkel 配对 0W/33D/31L，得分 0.258，Wilson `[0.167, 0.377]`，`WORSE`。shop-router-0909 配对 0W/60D/4L，得分 0.469，Wilson `[0.352, 0.589]`，`INCONCLUSIVE`。0 crash。诊断项（不进门）：候选对 Tschinkel 绝对得分 0.453，对照 0.938；候选对 0909 绝对得分 0.000，对照 0.063。
- **W/D/L 口径核对（2026-09-10，train JSONL 重算）**：无 margin 阈值；平局当且仅当现金相等。0909 与 Tschinkel 上 **0 局现金打平**。0909 逐局：买 32 为 0W/0D/128L（最小分差 5204）；买 30 为 8W/0D/120L（seeds `4233, 4248, 4256, 4264` 双座位全胜）。配对 60 平 = 60 个 seed 上两边都输给 0909；配对 4 负 = 上述 4 个 seed 上买 30 赢、买 32 输。Tschinkel 逐局：买 32 为 58W/0D/70L；买 30 为 120W/0D/8L。配对 33 平 = 27 双赢 + 2 双输 + 4 相同中间 seed 均值。口径无误；0909 的 60 平不是评分假象。
- **常设做法**：King 家族变体上传前必须过族外 IsolatedFileAgent 面板；族内镜像 H2H 不能授权上传。开局买麦冻结为买 30 / 卖 25。
- **许可证**：`oss-shop-router-0909` 为 `UNVERIFIED`。诊断显示它对买 30 与买 32 都几乎全胜，但这不授权进包、不授权上传、不授权整包采用。
- **预算**：512 局，约 2915 s。无在线搜索。
- **停止 / 决策**：面板未全过 → `DECIDED_REJECT`。生产保持买 30。不拷贝、不打包、不上传。本出族假设关闭。开局买麦局部扰动关闭。
- **证据**：`src/agent/experiments/prereg/buy32_hold5_out_of_family_panel.json`；`src/agent/experiments/results/buy32_hold5_out_of_family_panel/`。
- **下一卡**：`CARD-KING-SHELF-ARENA`。不得在本分支执行。

### CARD-KING-SHELF-ARENA

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`EVAL-01`（生产 King 对可执行货架行的绝对 W/D/L 摸底）。
- **假设**：根 `main.py` 买 30 对 `replay_catalog/opponent_shelf.json` 每一家可加载 IsolatedFileAgent 行，用未见种子双座位打绝对 seed 聚类 W/D/L，足以排出谁压过生产 King，并标出与 King / Tschinkel 指纹碰撞的同族行。不假设任何一行可进包。
- **唯一变化**：离线竞技场 harness（生产 King 文件代理 vs 货架行）。不改根 `main.py`，不改开局买麦，不上传。
- **输入 / 输出**：货架 catalog + 可加载 `main.py` 路径 → 每行 seed 聚类 W/D/L、Wilson、mean / median margin、`|gap|<100` 占比、指纹家族标签、许可证状态。缺文件记 `not_loadable`，不假装对局。
- **划分**：survey `4400–4411`（12 seed，双座位）。seed 0 vs PASS 只做身份，不是 Wilson 分配。不读 `3982–4205` 与 `4206–4397`。无 holdout；本卡不是晋级门。
- **指标**：逐局现金 `>`/`=`/`<` → 1/0.5/0，再按 seed 取均值；Wilson n = seed 数。主表按绝对 seed 得分排序，**不用**候选相对另一 King 的 `paired_cluster_value`。指纹与 King 或 Tschinkel 相同的行标 `same-fingerprint`，不得算成额外族外胜。median margin 与 `|gap|<100` 只防误读，不宣布领先。
- **门**：0 crash。缺路径跳过。`UNVERIFIED` 可当对手打，**不得**拷进 `src/agent`、根 `main.py` 或 `tests/fixtures/opponents/`。压过 King 的行只进许可证审查名单。CI 缺 gitignored 提取物不得红灯。
- **预算**：约 12 seed × 2 座位 × 可加载行数；断点 JSONL；无在线搜索、无 MCTS。
- **结果**：432 局 = 18 行 × 12 seed × 双座位，全部 DONE；汇总与逐局 JSONL 重算一致。两份缺失源码如实跳过；跳过 King 自身。公开 King 的 seed 聚类 0W/12D/0L 对应逐局 1W/22D/1L，seed 4411 两座位分差 +457 / -457，并非逐局全平。现成聚焦测试 28 passed。货架默认 audit 通过；包含本地提取物的 audit 仅报计划内两份缺失文件，已参赛文件无哈希漂移。完整结果、跳过项、验证范围见 `decision.json`。
- **身份边界**：0909 / seven-turn / tetsutani-market-smart 的整局动作指纹不同，在该 survey 中使 King 获得相同现金，不等于程序相同。另有 30 局 seed 0 互打作为 `UNREGISTERED_POSTHOC` 身份补充，原预注册只列 seed 0 对 PASS；不纳入 432 局筛查、Wilson 排名或晋级证据，不补写预注册。身份原文件没有运行时间字段，结项只记录审计时间，不伪造采集时刻。
- **停止 / 决策**：筛查及候选名单已交付，`DECIDED_ACCEPT_DIAGNOSTIC`。不是实力定级，不授权整包采用、上传或开局买麦调整；本卡不启动许可证审查。
- **环境与判定依据**：引擎 pin `kaggle-environments==1.32.7` 下 IsolatedFileAgent 满 720 局现金。
- **依赖**：`replay_catalog/opponent_shelf.json`、`tools/isolated_file_agent.py`、`tools/winrate_gate.py` 的 `run_game` / `seed_cluster_summary`。
- **未授权**：upload、package、submission_guard、拷贝 UNVERIFIED、开局买麦搜索、把竞技场胜者直接写入生产。
- **证据**：`src/agent/experiments/results/king_shelf_arena/decision.json`、`survey.json`、`survey_games.jsonl`、`cluster_identity.json`；完成细节归档到 `docs/EXPERIMENT_HISTORY.md` 的本卡条目。
- **下一步**：已点名自研离线动作表为下一研究主方向；本卡仍不启动工厂或互打。

### CARD-OSS-0909-ISOLATED-ADOPT

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`（已上传 `56146840`）。
- **状态**：`DECIDED_ACCEPT`。
- **Problem**：`EVAL-01`、`POLICY-01`（跨家族选择器明确不做进本卡）。
- **假设**：隔离的 shop-router-0909 相对当时生产买 30 King，直接 H2H 为 `STRICTLY_BETTER`；双方打 Tschinkel 不是 `WORSE`；双方打 aurax7 为 `STRICTLY_BETTER`。**成立。**
- **唯一变化**：0909 底盘（`main.py` + `actions.json`）加上既有 ONLINE PASS 外壳。不合并 seven-turn / aurax7 / 0908，不调开局买麦。
- **许可证**：`src/agent/experiments/results/oss_0909_isolated_adopt/license_review.json`。页面字段 Apache 2.0（`https://www.kaggle.com/code/yhay81/shop-router-0909`，检查 `2026-09-10T11:42:00Z`）。不覆盖其他 slug。
- **划分**：train `4412–4475`；validation `4476–4539`；holdout `4540–4603`。三门全过，0 crash。
- **对照**：面板锁定时的根买 30 King，现冻结为 `tests/fixtures/opponents/king-buy30-sell25/main.py`。
- **生产**：根 `main.py` + `actions.json` + `LICENSE.txt`。seed 0 vs PASS 奖励 **195736.0**。
- **证据**：`src/agent/experiments/results/oss_0909_isolated_adopt/decision.json`。holdout H2H `STRICTLY_BETTER` 60W/2D/2L，Wilson `[0.871, 0.984]`；vs Tschinkel `INCONCLUSIVE`（`not_WORSE` 过）；vs aurax7 `STRICTLY_BETTER`。
- **下一卡**：`CARD-OFFLINE-TAPE-FACTORY` 已决。禁止按分钟轮换。不在 adopt 分支续做。

### CARD-OFFLINE-TAPE-FACTORY

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_FOUNDATION`。
- **Problem**：`TAPE-01`（录回放与命名分叉搜索合同）、`POLICY-01`（过门后的查表播放器，本卡不改生产）、`EVAL-01`（后续采用卡的考官是 Tschinkel 与商店磁带；本卡不跑闭环门）。
- **假设（Stage 0，可证伪）**：可以把生产 0909 在冻结 seed/seat/对手上的 **submitted** 动作（修补之后）录成 719 步磁带，再用无状态播放器回放，逐步 action JSON 与终局现金都相等。过门只证明工厂管道存在，不证明自研盘强于 0909，不授权上传。**成立。**
- **长期方向（本卡不检验）**：从明确的失败机制出发，离线生成我们自己的经济计划和可执行日程（资金、库存、单位位置、雇工、未完成任务都要接得上），再按经济条件切路线，用独立对手检验新增胜利。生产 `SHOP_PLANS` 给 **15** 个含纱店有序对起了名，其余 **49** 个无纱组合共用默认 plan 0；默认不是缺失。新增路线应回答「哪类公开条件下现有安排反复造成可挽回的失败」，不是把表堆到 64。现金、空闲劳动、损耗用于诊断和搜索辅助；是否采用仍由逐局现金 W/D/L 及其跨对手稳定性决定。同一种子不保证同商店：日终杂草与商店抽取共用随机流，空地数量变了后续商店可能变，分析必须记录实际 `town.unlocked_shops`。公开 notebook 共用 13 盘库，但同盘库不是同策略，也没有公开的整季盘库搜索流程；局部规划、搜索代码和动态执行器已经公开，不能统称为「只有查表」。「复制恢复约 88% 评级」和「榜首玩家的盘最差」都不能关闭本方向。
- **生成器名称**：`connected_schedule_factory`。
- **目标函数（分两层，不得混用）**：
  - **搜索（Stage 1，本卡禁止跑）**：最大化录制对手下的己方终局现金（引擎 `reward`）。
  - **诊断**：空闲劳动、损耗、shed 峰值、`tape_ood` execution no-op。不进采用判定。
  - **采用（更后的卡）**：逐局现金 W/D/L、seed 均值、Wilson n = seed 数。本卡 **不发明** Wilson 阈值，也不对 0909 宣称 `STRICTLY_BETTER`。
- **分叉事件集**：
  - **始终记录**：F1 步 144 前两家商店有序对；F2 该对是否含纱（点名 15 vs plan 0）；F3 步 648 终局切盘；F4 第三家及以后每次商店解锁（记录，Stage 0 不搜索）。
  - **禁止当分叉旋钮**：seed 号、`first_land_day`、`elbow_day`、把 49 个 plan 0 世界补满、假定磁带骨架从不买第四块地、SKU/开局买麦邻域。
- **搜索算法（Stage 1 规格，本卡禁止执行）**：`engine_rollout_beam_at_named_fork`。冻结生产前缀到一个已记录的 F1–F4 事件；展开**预注册**离散 option 集（有限列表，禁止笛卡尔积填夜）；每条 option 用官方引擎打完 719 步；保留 production continuation；按己方终局现金选。衔接失败（现金穿仓、单位动作被静默 no-op 且无法 DIG 修补、雇工/任务接不上）淘汰该 option，不降级乱播。
- **第一张门（Stage 0，本卡唯一授权实现）**：「能录并能回放」，不是「自研盘对 0909 过闭环门」。
- **代码范围（Stage 0）**：新增离线 `tools/tape_factory.py`（record / replay / identity）；T0 `tests/t0_contract/test_tape_factory_record_replay.py`；结果写入 `src/agent/experiments/results/offline_tape_factory/`。加载用 `IsolatedFileAgent`，不 import 根 `main.py` 进工具进程。不改根 `main.py`、`actions.json`、生产修补。
- **OOD 合同**：`tools/tape_ood.py` 已落地。录制产物必须带实际 `unlocked_shops`、plan_id、route_kind；plan 0 不得标 unknown；vs-PASS 标 `builtin_not_eval01`。
- **已锁定的边界**：
  - 线上 1 秒不搜。离线录整局。修补是磁带与观测的胶水。Market-Smart 步 712 最多 256 次候选模拟不是已证明的 1s 预算，不授权抄进生产。
  - 开源 `actions.json`（含 UNVERIFIED，也不把生产 0909 磁带当模仿训练集）不得当训练集；0909 只作生产对照/录制源。
  - 后续采用卡的考官：Tschinkel + 商店磁带族。打赢 King 或族内镜像不够。Stage 0 对手只有 builtin PASS。
  - 本卡不做 C++ 迁移，不做夜间互打排座次，不调开局买麦，不上传，不跑 Stage 1 beam。
- **划分**：
  - 身份：seed 0 vs PASS（不写入 `do_not_reuse`）。锚点奖励 **195736.0**，行为指纹 `f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9`。
  - Stage 0 录回放：`4964–4971`（8 seed × 双座位 × PASS × record+replay）。无 validation/holdout。不重用 `3982–4603`。不占用未读 Wilson `4612–4803`。`4604–4963` 本卡跳过，不重用。
- **指标**：逐步 submitted action JSON 相等；终局现金差 `=0`；`DONE/DONE`；0 crash / 0 illegal；seed 0 vs PASS 指纹与奖励匹配。不报配对胜率。
- **墙钟 / 进程 / 断点**：`CARD-OSS-0909-ISOLATED-ADOPT` 三门约 1920 局 / 约 3 小时 → 约 **5.6 秒/局**。Stage 0：8×2×1×2 = **32** 局；单进程约 32×5.6s ≈ 3.0 min，按两倍留量 **≤10 min**。1 个 worker 起步；Windows `spawn`；JSONL 按局追加；心跳写进程、当前局、开始时刻。RSS 达物理内存 75% 则停止扩并发。禁止用搜索 option 积填满剩余墙钟。
- **结果（Stage 0）**：`python tools/tape_factory.py stage0`，`captured_at` **2026-09-12T11:47:35Z**。身份 seed 0 vs PASS：digest `f86af8b59b64e1a3d70b6e4d5f0ab1967eafaed4fdff027ecbc06d283c4da6d9`，奖励 **195736.0**，719 步，`named_yarn` plan 8。录回放 `4964–4971` 双座位 vs PASS：**16/16** 逐步 action 与终局现金相等，0 crash / 0 illegal，全部 `DONE/DONE`。墙钟 **91.841 s**（限额 10 min）。这 16 局路线均为 in-support `default_plan_0`；含纱路径由身份探针覆盖，不把 Stage 0 块写成「未见纱店」。seed 4970 两座位现金不同（199809 vs 202148），座位不是冗余。根 `main.py` 未改；Stage 1 未跑。
- **停止 / 决策**：Stage 0 过门 → `DECIDED_ACCEPT_FOUNDATION`。**本分支停止。** 不是对 0909 的策略胜利，不授权上传。
- **交付**：预注册 `src/agent/experiments/prereg/offline_tape_factory.json`；录回放 JSONL + 16 盘磁带 + `decision.json`；T0。不交付新 `actions.json`、不交付 beam 日志。
- **未授权**：Stage 1 搜索、拷贝公开磁带当训练、C++、夜间互打、改根包、上传、把 Stage 0 绿灯当成对 0909 的策略胜利。
- **证据**：`src/agent/experiments/results/offline_tape_factory/{decision.json,identity.json,games.jsonl,heartbeat.json,tapes/}`。
- **下一卡**：`CARD-0909-LOSS-MECHANISMS` 已决。不得在 `exp/win/offline-tape-factory` 续做。

### CARD-0909-LOSS-MECHANISMS

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`TAPE-01`（为后续搜索准备有限 option 草稿）、`EVAL-01`（败局须来自考官或公开对局，不是 PASS）。
- **假设**：0909 的可恢复失败集中在少数命名公开状态机制，而不是 seed 身份。分层计数足以写出 ≤8 条 option 草稿。**部分成立**：公开败局足够写出草稿，但多数命名旗标在全部 82 局 0909 败局里都亮，不是败局特有；真正分得开的是番茄（我方败局 0）和 execution no-op（我方败局 82/82）。
- **唯一变化**：离线诊断工具 `tools/loss_mechanisms.py`。用 IsolatedFileAgent 加载根 0909。不改根包。
- **划分**：不占新 Wilson 种子。闭环层只复录已消耗 `4412–4603` 上 JSONL 已有的绝对败局（Tschinkel 2、King 26，28/28 奖励吻合，墙钟 149.047 s）。
- **证据层**：公开 0909 `56146840` 败局 82 局为主层（开放环；TeamNames 仍为旧名 `Hoo Woo`）。latest-two `56178485` / `56176853` 另 87 局只加注。top-10 最近 3 局作现玩对照（`top-live-2026-09-12.json`，`captured_at` **2026-09-12T13:57:40Z**）。另采 top-10 现金败局 69 局（每队最多 8，扫描最近 20 场公开局；榜首 Majkel1337 20 场里只有 1 负）。King 闭环只加注。Stage 0 vs-PASS 不是主层。
- **指标 / 草稿**：准入规则未改。8 条草稿：`production_continuation`，然后 F1 / F3 / F4 / `cow_sheep_swap` / `execution_noop` / `feed_gap` / `labor_schedule`（各 82 公开败局）。`tomato_invest` 与 `idle_labor` 在 0909 公开败局里为 0，**不得进草稿**。top-10 败局的**胜者**座位 `tomato_invest` 51/69、`execution_noop` 仅 9/69：这是「别人怎么赢现榜」的开放环对照，不是模仿训练集，也不是 EVAL-01。
- **身份**：匹配队名 `OnlyFarms` / 旧名 `Hoo Woo`；禁止把展示名 `CavaradØssi` 当 `TeamNames`。
- **停止 / 决策**：`DECIDED_ACCEPT_DIAGNOSTIC`。**STOP_AND_REPORT**。根包未改。Stage 1 未跑。不得自动开下一张 `FOUNDATION`。
- **未授权**：beam、改根包、上传、把开放环写成配对门、拷贝开源盘或 top-10 磁带。
- **证据**：`src/agent/experiments/results/0909_loss_mechanisms/{decision.json,option_draft.json,public_losses.json,top_tier_losses.json,closed_loop_rerecord.json}`；`replay_catalog/references/{top-live-2026-09-12.json,leaderboard-2026-09-12.json,top-live-losses-2026-09-12.json,operator-identity.json}`。

## 5. 滚动目标与计划模式

公开可执行父底盘上的本轮**模块级组合**已在 train screen 失败收口；
V43 late-economy 候选也因未发生注册的 day 18+ 动作变化而收口为
`DECIDED_INCONCLUSIVE_TRAIN_GATE`；当前没有 `PLAN_READY` 卡。下一步须重新进行 portfolio review，不能自动
继续 opening、grain 或 service 邻域。V39/V41 均不因此进入 production 或上传。
工厂 FOUNDATION + 败局 DIAGNOSTIC 的结果仍只作输入，不在旧分支续做。买 32 /
留 5 与开局买麦邻域关闭。
两文件互打必须用 IsolatedFileAgent。seed 0 对 PASS 指纹等于 Tschinkel 或 King 的开源行
不得拿来凑族外对照。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
