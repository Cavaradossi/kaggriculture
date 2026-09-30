# 已判负轴总表（开新卡之前先查这里）

> **owner**：本文件（`docs/CLOSED_AXES.md`），单一职责＝"哪些改动已经被量过并且判负，带数字"。
> **更新触发**：任何一张卡写下 `DECIDED_*` 判定，或一条旧依据被撤回时，追加/修订一行。
> **生命周期**：长期。终评后并入 `docs/EXPERIMENT_HISTORY.md`，本文件保留为"重测黑名单"。
> **它不是什么**：不是研究状态索引（那是 `docs/RESEARCH.md`），不是过程记录（那是预注册与产物），
> 也不构成对未列出的轴的许可——没在表里只意味着"没量过"。

## 怎么用这张表

1. 想开新卡：先在表里按"轴"列找同一件事。**找到带数字的判负行 ⇒ 这条轴要重新开卡，必须说明
   它与被测量的差异在哪一层，并且该差异能改变结论**（例："当年测的是 legacy 政策层，我改的是磁带入口"）。
2. 数字口径：**金币/簇**＝同种子、双座位配对后每簇终局现金差的中位；判定门＝
   `|中位| > 500 金币/簇 且 > 2×标准误`（500 金币是本仓库实测分辨率地板）；资助线 **＋700 金币/簇**
   （操作者 2026-09-28 从 +2,000 下调，同时明确"不降门槛"仅指这条；>500 与 >2×SE 两条判定门不变。
   本文件内仍有按旧值 +2,000 写成的历史行，见"六、口径冲突"，引用前先按现值复算）。
   **零引擎局**＝只用公开回放或位精确快筛算出的上界，未跑钉死引擎，因此不得用于晋级。
3. 一条轴有多臂时给**最好臂与最差臂**；只给一臂是因为原文只留一臂。
4. `出处` 列：`R#`＝`docs/RESEARCH.md` 第 # 行；`分支`＝该判定**只在未合并分支上**，
   main 上看不到，引用前先决定"合入还是放弃"（这类行共 21 行，见第八节）。
5. 第四节的三类条目**不是实验结论**：`禁引`＝这句话曾被写进文档并被证明无效力；
   `未判定`＝从没量过；`问不出问题`＝仪器表达不了这条轴，既不是胜也不是负。
6. 范围：只覆盖**出货入口这条线**（根 `main.py` 磁带路由器＋开源底盘）自 2026-09-19 起的判定。
   更早的 legacy 政策层（`src/agent/`，由 `legacy_main.py` 选用）判负留在
   `docs/history/{planning,foundation,market,selector,learning,oss}.md`，本表只在它会被误当成
   出货入口的证据时列一行。

## 一、生产量与建造（买地／雇工／肥料／畜群／田块）

| 轴 | 判定 | 实测数 | 卡号 | 证据 | 出处 |
|---|---|---|---|---|---|
| 把买地单往前挪 | `STOPPED_AT_G1_ROUTE_A_CLOSED_FOR_THIS_PARENT_PACKAGE` | 12 条重写 11 条静默丢单；提前 2 步当时现金差 **24 金币**即拒单，那块地整季再没买过，终局 67,439 比父包少 **46,515**；地＋钱一起挪一步：三种子 **+13,454 / −13,683 / −36,441**；两步以上 **−46,681 / −44,918 / −69,526** | `CARD-PRODUCTION-CHAIN-GENERATION-20260921` | `results/production_chain_generation_20260921/{g1_engine_feasibility_of_earlier_purchases,posthoc_joint_forward_edit}.json` | `RESEARCH §4.1` |
| 读"每步百金币"级配对应得 | 效应量÷判定成本关闭（不是被一次亏损关闭） | 一块地从第 151 步到终局值 **44,918–69,526** 金币 ⇒ 摊到 567 步约 **100 金币/步**；同 seed 配对三 seed 标准差已是 **24,980** ⇒ 读出它要 **6.2 万对(1σ)/39 万对(80% 功效)** ≈ 钉死引擎 **57/360 核时** | `CARD-PRODUCTION-CHAIN-GENERATION-20260921`（同表上一行的卡，同一次运行的另一臂） | `.../decision.json` | `RESEARCH §4.1` |
| 多雇的手有没有活可干 | 已被证据消掉，不开卡 | 父包整季 **260 笔 `HIRE` 全部成交、零拒单**，共花 **3,630** 金币；引擎侧无日薪无维护费（pin 1.32.7 `kaggriculture.py:702-710,880-882`）；86,808 个工人回合普查：干活 48.7%、走路且在缩短 43.7%、等待但后面有活 5.8%、白走 1.3%、**干等 0.5%** | `CARD-PRODUCTION-CHAIN-GENERATION-20260921`（同表上一行的卡，同一次运行的另一臂） | — | `RESEARCH §4.1` |
| 同一批活换顺序做（走路合并） | `P0 不过线、不建造` | 省 **10.89%** 工人回合，门 **25%** | `CARD-JOB-ORDER-RESEQUENCING-20260919` | `docs/history/planning.md:555`（决定段 `:539`） | `RESEARCH §4.1` |
| 保留录音活序、只改去哪块地 | `P0 不过线、不建造` | 可回收 **1.26%** 工人回合（预注册线 8.0%，逐条 1.12%–1.96%） | `CARD-TAPE-SEQUENCE-EXECUTOR-20260919` | `docs/history/planning.md:633,672` | `RESEARCH §4.1` |
| 离线日程→磁带这个抽象 | G1 判负；"永久关闭"已就地更正为**只覆盖被测的那套计划/执行组合** | **−97,334**、**0/16 正簇** | `CARD-DRAIN-ORIENTED-LIVESTOCK-PLAN-20260920` | `docs/history/planning.md:1389` | `RESEARCH §4.0` |
| 有积压才抬 `hire_count` | 出货 false；且**打在 legacy 政策层，不构成对出货入口的否定** | seeds 120..127 双座位 **2胜0平6负**、Wilson95 **[0.071, 0.591]** | `CARD-DRAIN-ORIENTED-LIVESTOCK-PLAN-20260920`（同表上一行的卡，同一次运行的另一臂） | `docs/history/foundation.md:393` | `RESEARCH §4.0` |
| 计划编译跑畜牧执行 | 判负（只否被测组合，不得永久关闭计划编译） | 零引擎局：第19卡在缺关键畜牧执行动作时失败 | 第19卡 | — | `RESEARCH §2.1` |
| 改父包工人站位 | 大负 | 动工人的 M1 对两个考官都是 **−11~−13%** | 第31卡 | `results/program_overlay_mutation_20260921/` | `RESEARCH §2.4` |
| 移植 V54 闲置工人开局 | 不可移植（实测不是假设：田块动词作用于脚下格，磁带动词重锚到错误地块） | 零引擎局 | 第31卡 | 同上 | `RESEARCH §2.4` |
| 整程序覆写变异小批筛选 | `DECIDED_SMALL_BATCH_NO_GAIN` | 4 个注册覆写变异；S1 可行率 **2/4**；S2 32 fresh 簇双考官配对；**6.2 s/局/worker**；无候选、不动生产默认 | 第31卡 | 同上 | `RESEARCH §2.4` |
| 少买小麦种子 | 件数净减 | `buy_wheat_seed_half` **−1,436.3 件** | 第42卡 | `results/quadrant_plan_regeneration_20260921/layer_capacity_probe.json` | `RESEARCH §4.0` |
| 少雇两个人 | 件数净减 | `hire_minus_2` **−1,394.2 件** | 第42卡 | 同上 | `RESEARCH §4.0` |
| 日 11–18 加买第三块付费地 | 件数与现金双负（**确实成交**） | `land_add_days11-18` **−221.2 件**且 **−13,250 金币**；quadrants **+1.0** | 第42卡 | 同上 | `RESEARCH §4.0` |
| 日 1–10 化肥翻倍 | 一都没多长 | `buy_fertilizer_x2_days1-10` **+3.1 件/seed 而 d_produced 恰为 0**；+323 收入 对 +459 支出 ⇒ **−124 金币** | 第42卡 | 同上 | `RESEARCH §4.0` |
| "多买投入不会挤占劳力" | 同一面墙 | **16 条臂里 15 条把已售件数净减少**（16 seeds、恒等对照逐位精确） | 第42卡 | 同上 | `RESEARCH §4.0` |
| 把第三象限纳入计划再生成 | `CLOSED_FOR_THE_ROW_EDIT_VOCABULARY_REGENERATION_NEEDS_A_LAYOUT_BUILD` | **13,328 局**联合筛：小麦种子 ×1.5/×2/×3 ＝ **−52/−114/−1,369 件**，减半 **−1,705 件**；胡萝卜种子加倍件数不变而多花 **616**；唯一正通道是 **+1,135 金币/局** 的价格微调，低于 +2,000 | `CARD-QUADRANT-PLAN-REGENERATION-20260921` | `.../decision.json` | `产物目录 quadrant_plan_regeneration_20260921` |
| 削减磁带多买的种子 | `DECIDED_NO_SEED_PURCHASE_HEADROOM` | 零引擎局（买到 0 场，4 场确认局因 OOM 从未启动，带 1900100-103 未消耗）：13 份录像剩余种子合计 **7,280 金币＝560 金币/录像**；保证不饿死自身种植的安全释放 `buffer_2` **2,150＝165/录像**、`buffer_5` 900＝69、`buffer_10` 180＝14、`buffer_20` **0** | `CARD-SEED-PURCHASE-CEILING-20260924` | `results/seed_purchase_ceiling_20260924/decision.json` | main |
| 自采化肥施到作物而不是卖掉 | `DECIDED_FERTILIZER_DELIVERY_UNREACHABLE_BY_A_WRAPPER`（轴因"够不着"关闭） | 上界真实：G0 净 **5,021.7 金币/季**（中位 4,980.5、p05 3,836.0）＞资金线 2,000；可达性判死：每季看见可施作物 **194.4 次**只被允许开火 **3.2 次（1.65%）**，G2 最好臂 **−67.1 金币/簇**、最差 **−50,706.9**，`cells_at_or_over_the_funding_line` **0**；704＋154 局、超预算 602 | `CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927` | `results/fertilizer_spend_versus_sell_20260927/decision.json` | `RESEARCH §4.15` |
| 畜群服务覆盖率（补喂补照护） | `DECIDED_HERD_ROUTE_BELOW_LINE` | arm A 配对差 **[−337.0, −480.0]**、均值 **−128.5 金币/簇**、2 簇；出货磁带已每天喂 17 头里的 **16 头** | `CARD-HERD-STOCKING-PLAN-20260927` | `results/herd_stocking_plan_20260927/decision.json` | `RESEARCH §4.14` |
| 把余下小麦留作饲料不买 | `DECIDED_HERD_ROUTE_BELOW_LINE` | arm B **32 簇**池化：中位 **+5.0 金币/簇**、均值 125.0、sd 233.0、se 41.0、26/32 为正、0 error ⇒ +5 对 500 地板与 2,000 线即**测量上的零** | `CARD-HERD-STOCKING-PLAN-20260927`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.14` |
| 仓里没有牛时补栏奶牛 | `DECIDED_HERD_ROUTE_BELOW_LINE` | arm C 4 簇 **[−11,979, −30,698, −10,850, −14,575]**、中位 **−21,338**、se 4,624、**4/4 为负**；买了 8 头、只放下 7 头、**130 拍困在仓内**、174 拍因钱不够被挡 | `CARD-HERD-STOCKING-PLAN-20260927`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.14` |
| 把磁带里的买羊改成买牛 | `DECIDED_HERD_ROUTE_BELOW_LINE` | arm D 两个 seed 绝对现金 [107,051→138,450]、[46,864→79,759] 金币，约 **−31,000 金币/季**；每头牛回报：奶牛 **5,919**（对手 12 头）到 **6,778**（我方 8 头）、鹅 1,462、羊 **911** | `CARD-HERD-STOCKING-PLAN-20260927`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.14` |
| 提前建圈舍买牲畜并用闲置拍喂照护 | `DECIDED_HERD_CHAIN_NOT_REACHABLE_BY_ACTION_EDIT` | 每局差额 **[−12,999, −8,851, −6,321, −6,985, −11,004, −12,567]**、0/6 为正；每局买 12 头花 **4,800** 金币而 `PLACE` 仅开火 **0–1 次**；绑约束是"踩在空圈舍上带兽那一步"：阻挡 **1,326–1,389 次**检查，对钱下限 227 次、仓满 4–24 次 | `CARD-EPISODE-CAPACITY-HANDLES-20260926` | `results/episode_capacity_handles_20260926/herd_chain.json` | `RESEARCH §4.10` |
| 在空余劳动上补一条番茄线 | `DECIDED_TOMATO_LANE_NOT_EXTRACTABLE_ON_SPARE_LABOUR` | 缺口真实：G0a **3,285.6 金币/季**（se 2,000.7）复现两带公布值 4,506.0（se 1,576.0）；番茄商品线 **3,641.0 金币/季**；G2 8 簇最好臂 **−4,425.5 金币/簇**（se 3,524.9，中位 0.0，**0/8 正**），最差 **−7,970.4**；约束：全季只有 **23 拍**同时存在番茄活与单元闲置（118 拍有番茄状态），出货计划每拍只剩约 **0.57 次**空闲手动作 | `CARD-NB-GAP-ATTRIBUTION-20260927` | `results/nb_gap_attribution_20260927/decision.json` | `RESEARCH §4.17` |
| 把顶端席位"同样的卖入只付六到七成"这条采购差搬进我们的包 | `DECIDED_NOT_TRANSPLANTABLE_OUR_OWN_SUBSTITUTION_ARM_ALREADY_MEASURED_ZERO` | 同局配对现读（129 场 `tier_vs_field`，榜面捕获 2026-09-28T18:26:34Z）：现金差 **+4,562**（se 517）＝卖入差 **−470**（se 2,843，量出来的零）−付出差 **−5,032**（se 2,738），逐笔集中在 `BUY_PRODUCT:FERTILIZER −2,727`（se 1,035＝2.6 个 se）与 `BUY_PRODUCT:WHEAT −3,021`（se 2,074），而 `BUY_ANIMAL` 件数 **18.6 对 18.6**、`BUY_SEED` 件数 **274.2 对 259.8**；不可迁移的理由有两条实测：同一条替换在我们的包里是第60卡 arm B **中位 +5.0 金币/簇**（均值 125.0、se 41.0），且我方 175 场里我们比对手**少付 1,692** 金币小麦采购却**少卖 2,818** ⇒ 边际 1 金币采购陪着 **1.37** 金币卖入，**符号与顶端那一档相反** | 路线第 27 条（本卡不另发 CARD id） | `results/top-tier-cash-decomposition/decomposition_aggregate_{top10rest,ours}.json` | `RESEARCH §4.44` |
| 肥料采购差当作我方手柄 | `NOT_A_HANDLE_IN_OUR_CLASS` | 我方 175 场 `BUY_PRODUCT:FERTILIZER` 差 **−75 金币/场**（se 138）＝与对手在肥料采购上没有差；顶端档那条 −2,727 是**场外席位过度购买**造成的，不是我们的可编辑行 | 路线第 27 条 | 同上 | `RESEARCH §4.44` |
| 在闲置拍补 Coop 照护节奏 | `DECIDED_COOP_CADENCE_NO_GAIN` | 最好臂 **+1.5 金币/簇**（sd 1,344.3、12 簇 se 388、7 领先 5 落后），逐考官 +516.3 对 −513.3，钩每簇开火 10–38 次；最差臂 **−76,524.8 金币/簇**（0 领先 12 落后）、−72,490.6。**可复用读数：在本家族上挪/延一个磁带动词约 160 次/季 就付 72,000–76,500 金币/簇，即每个被 displaced 的步约 450 金币** | `CARD-TOP-TEAM-FARM-STRUCTURE-DIFF-20260925` | `results/top_team_farm_structure_diff_20260925/G2_decision.json` | 分支（未合入） |
| 按坐标布局重建田块 | **未判定**（`DRAFT_AWAITING_PORTFOLIO_APPROVAL`，且仪器自判无效） | 13 条磁带 walking 松弛池化 **0.0126** 对预注册 **0.08** 门（逐带 0.0112–0.0196）；走路占工人回合 **43.5–46.5%** 而其中只有 **1.2%** 是松弛 ⇒ 缩短路线已枯竭；静态布局上界仪器**自判失效**：相邻作业最短路合计 3,652 对同局实测走路 2,782，紧凑布局跳数反而大 **41%** | `CARD-TILE-LAYOUT-CONSTRUCTION-20260923` | `results/tile_layout_construction_20260923/walking_census.json` | 分支（未合入） |
| 逐拍改派工（单步偏离上界） | `DECIDED_NEGATIVE_FOR_THE_DISPATCH_LAYER_TAIL_IS_WORLD_DIVERGENCE` | 弱底盘 21,270 臂：不偷看中位 **−384.0**、p01 −30,458、p99 +9,931、**22.4% 步亏损超 2,000**、处处施加净 **−803,483**；强底盘 pipe18 21,561 臂：中位 **−251.0**、净 −633,829；偷看也只 +42.0/+25.5 中位；八大臂全是 item 0 的 `WATER` 而成交件数反少 **7–71 件**；**8/8 在钉死引擎上逐金币复现**（尾部长的是世界发散，不是端口误差） | `CARD-TILE-DISPATCH-VALUE-20260922` | `results/tile_dispatch_value_20260922/decision.json` | `产物目录 tile_dispatch_value_20260922` |
| 把背包货在日界删除前调度走 | 判否（未成卡的上界测量，按"上界不到 2,000/簇 不开卡"就地关闭；按仓库规矩属 `UNREGISTERED_POSTHOC`） | 30 局尾部分层、30/30 逐金币复现：我方每局被删中位 **9 件／996.0 金币**上界（均值 1,065.6、sd 1,135.2、最大 5,502），仅 **3/30** 达 2,000；败尾 10 局中位 811.0、**0/10 达线**；对手中位 **0 件**；被删的主要不是奶：草莓 60 件 11,453、甜瓜 103 件 8,599、小麦 85 件 4,422、奶 15 件 2,625（30 局合计） | 无卡号 | `results/shed_discard_ceiling_20260926/ceiling.json` | 分支（未合入） |
| 被引擎静默吞掉的动作当作一条钱的通道 | `DECIDED_SILENT_NOOP_CHANNEL_TOO_SMALL_TO_FUND_THE_LEDGER` | 零引擎局（只读 259 场录像）：**每个非 PASS 单元动作**比较它在 `obs[i-1]` 与 `obs[i]` 的本地三元组（位置／自己背包／脚下格），我方 190 席 **6,244.0 次动作里 41.6 次看不出任何本地效果（0.666%）**，顶层池 138 席 6,703.9 次里 12.7 次（0.189%）；**没有任何动词落进"≥10% 且 ≥200 次/季"**（最高比例 `DIG` 8.1% 但只 3.0 次/季，最高绝对量 `CARE` 9.4 次/季）。按近镜像标定"每分歧一拍 中位 34／均值 70 金币"折算，把我方比顶层多出的 29 次空拍全部修成有效动作值 **≈1,000…2,000 金币/季（高于 +700 资助线）**，但这条折算带两个未证乘数：空拍的替代本来就是 `PASS` 时浪费为 0，且 34 金币/拍是在"同一策略两席之间"量的、不能搬到"多发一条指令"上；**判定只靠预登记的那条门（≥10% 且 ≥200 次/季），它没开** ⇒ **"逐拍有序 ledger（源码函数→执行→资源→现金）"这张卡不被资助**。已知答案对照通过：`FERTILIZE` 无效果 1.0 次/季，与条件普查 113.2 尝试−112.2 执行＝1.0 逐位相同 | `CARD-VERB-EXECUTION-SCREEN-20260929`（§4.52 简报） | `results/verb-execution-screen/screen_{ours,top}.json` | `RESEARCH §4.52` |

## 二、市场与卖法（价带／卖单／价格预测／收尾变现）

| 轴 | 判定 | 实测数 | 卡号 | 证据 | 出处 |
|---|---|---|---|---|---|
| 注册"城镇抽取速率/价格路径"先验 | `DECIDED_PRIOR_NOT_USABLE_NO_GAIN_OVER_PERSISTENCE` | 零引擎局：7 个 reference 队列各 28 局＝**142 局、102,240 观测、0 解析失败**；九种商品在 **51,840** 个 train 观测上"观测价 − `market_price(可见库存)`"残差**精确 0**、双座位读市场字典 **0 次不一致** ⇒ 报价充分，只剩预测；而 day-ahead 绝对误差对"沿用上一拍"的比值最好只有 CARROT **0.65**、TOMATO **0.73**、MELON **0.85**，其余 ≥1.0（小麦 1.10、羊毛 1.39、草莓 1.42、奶 1.84）⇒ **注册的两倍门 0/9 通过** | `CARD-TOWN-DRAIN-PRICE-PATH-20260921` | `results/town_drain_price_path_20260921/{decision.json,census.json}` | `RESEARCH §4.2` |
| 用"买方池容量"解释压价 | 判否（口径要改） | 实测中位抽取＝单品店 **2 件**、多品店 **1 件**、镇中心**每 24 步每种 1 件**；肥料从未低于 10,000；**1,195 个观测停在 $1 地板**；羊毛 5,494/51,840（**10.6%**）；库存只在 `I0=10,000` 上下 745 内浮动（小麦 9,255–10,501） | `CARD-TOWN-DRAIN-PRICE-PATH-20260921`（同表上一行的卡，同一次运行的另一臂） | `.../census.json` | `RESEARCH §4.2` |
| 重开"卖时点"族 | 字面触发了重开条件，**结论是不重开**，卖时点族仍关闭 | 小麦/胡萝卜/蛋/番茄/甜瓜/肥料全季 **0**；奶 0→**22.5% 基准/天**、草莓 0→20–25%、羊毛 0→6–21% | `CARD-TOWN-DRAIN-PRICE-PATH-20260921`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.2` |
| 靠"薄商品日内带幅"赚钱 | 判否（对本底盘不可收集，方向甚至是反的：**带幅属于不卖的人**） | seed 6296 我方收尾把奶卖成均价 **2.9**，而它更早的最高价是 **201**；羊毛 10.6% 的观测停在 $1 地板 | `CARD-TOWN-DRAIN-PRICE-PATH-20260921`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.2` |
| 晚卖量前移（收尾上界） | 实测判负 | 上界 **+11,232**、实测判负 | `CARD-TOWN-DRAIN-PRICE-PATH-20260921`（同表上一行的卡，同一次运行的另一臂） | `results/oss_melon_chassis_public_late_takeover_20260926/takeover_paired.json` | `RESEARCH §4.2` |
| 把公开局的差额归到挂单执行 | `DECIDED`（G1＝**市场执行是量出来的零**） | **169 局全部逐金币复现、0 抛错**：margin 中位 **+0**、均值 +2,092、最差 −24,154、最好 +104,682，82 胜 79 负；units 项中位 −94、price 项中位 +153、交互 −1（units 更大只 **74/169**）；卖单首件被拒数双方对称（化肥 14.7 对 13.7、奶 12.0 对 11.1 每局）；**7 场大败尾部 MILK 合计差额 59,006 金币里 units 占 59,774、price 只 −555**（我方 814 件 对 对手 1,171 件，单价 221.1 对 220.7）；全样本平摊奶仅 **+563 金币/局**，在 +2,000 线之下 | `CARD-EPISODE-COIN-LEDGER-20260926` | `results/episode_coin_ledger_20260926/census_report.txt` | 分支（未合入） |
| 改写卖单积压（限次或补重试队列） | `DECIDED_SELL_QUEUE_INERT_OR_NEGATIVE` | 4 簇/臂：cap 配对差 **[−8,211, −5,371, −4,842.5, −7,320]**、中位 **−6,345.5 金币/簇**；retry **[−4,466.5, −12,130, −17,397, −10,270]**、中位 **−11,200**；no_early 中位 −11,200；被继承的 **5,043–20,289 上限作废**，因为记账字段数的是**被拒的尝试次数不是件数** | `CARD-SELL-ORDER-BACKLOG-20260927` | `results/sell_order_backlog_20260927/decision.json` | `RESEARCH §4.13` |
| 整体接手更强对手的 market 通道 | `DECIDED_ADOPTION_BELOW_LINE_AND_NEGATIVE` | 6 局：`adopt_opponent_market_lane` 中位 **−26,526 金币/局**（sd 40,335、最差 −95,367、**0/6 达 +2,000**、2/6 为正、比对照少成交 **3,804 件**）；最好臂 `adopt_on_top_of_ours` 中位 **−24,173**、少 1,062 件；唯一改善是触发本卡的那一局 +1,817 | `CARD-OPPONENT-MARKET-LANE-SWAP-20260926` | `results/opponent_market_lane_swap_20260926/six_episode_ceiling.json` | 分支（未合入） |
| 把溢价件削进可成交价带 | `DECIDED_CEILING_NO_HEADROOM` | 24 季中位（金币/季）：**−8,530**（额外仓容需求 0…90 格），登记臂**没有任何一根在 24 季里有 1 季过线** | `CARD-PREMIUM-GLUT-CLIFF-20260927` | `results/premium_glut_cliff_20260927/decision.json` | `RESEARCH §4.12` |
| 削价带外＋季末倒掉／有空位就放行／阈值挪到锚点／锚点件整季不卖 | `DECIDED_CEILING_NO_HEADROOM` | 中位分别 **−8,470 / −8,775 / −7,874 / −29,238 金币/季**（需 71…336 格） | `CARD-PREMIUM-GLUT-CLIFF-20260927`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.12` |
| 留货到期末一次性倒／只在最好一拍倒 | 判负（物理不可行） | 收益 **+21,862**（22/24 季为正）与 **+30,237**（23/24），但要 **奶 191 格＋草莓 251 格** 额外仓容，而**共仓只有 100 格且这些赛季已用满** | `CARD-PREMIUM-GLUT-CLIFF-20260927`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.12` |
| 按住奶件等放行 | 判负 | 按住 96 件奶＝**−66,060 金币/局**（胜尾 −99,175）、少成交 **7,074 件**；可负担档里最大正数是奶 **＋2,741**（占 32 格），成本比收益大一个数量级 | 同上（含第57卡） | `results/episode_rule_intervention_20260926/interventions.json` | `RESEARCH §4.10` |
| 靠价带上方余量消化溢价款 | 判负（结构性） | 价带在锚点之上只有 **58 格（羊毛）/75（奶）/61（草莓）/157（甜瓜）**，而那些赛季每件要卖 **132–450 件** ⇒ 超订一到两个数量级 | `CARD-PREMIUM-GLUT-CLIFF-20260927` | 同上 | `RESEARCH §4.12` |
| 用别人赛季的"留货到田里"抄进我方 | 判负 | 同一仪器跑 7 局别人的赛季（14 个座位）读 **+1,610** 中位，**我方座位读 −4,393**；对照 44 个第三方座位在同一门读 **+9,172（29/44 过线）** 对我方 **−844（9/24）** | `CARD-PREMIUM-GLUT-CLIFF-20260927`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.12` |
| 拿日末仓容删货解释我方亏损 | **判否（假设撤回）** | 双方每个日末被删掉的件数**都是 0**，收工时没人还背着货（仓容确实天天顶到 100） | `CARD-PREMIUM-GLUT-CLIFF-20260927`（同表上一行的卡，同一次运行的另一臂） | `results/premium_glut_cliff_20260927/reports/` | `RESEARCH §4.12` |
| 改卖法与排序来找强度差 | 判否 | 零引擎局＋天花板门 `DECIDED_CEILING_NO_HEADROOM` ⇒ "**输的不是卖法**" | `CARD-PREMIUM-GLUT-CLIFF-20260927`（同表上一行的卡，同一次运行的另一臂） | — | `RESEARCH §4.12` |
| 闲置步换成田间/采收动词 | `DECIDED_INTERVENTION_ARMS_ALL_BELOW_LINE` | 最好臂 `care_on_pass` **精确 0 金币/局**（10/10 局，尽管替换了 8–58 步）；`harvest_animals_on_pass` 败尾 −59（sd 228）、胜尾 −284；`field_verb_on_pass` −218/−1,031；`harvest_on_pass_crops_and_animals` −1,211/−8,983；最差 `sell_shed_every_step` 败尾 **−131,238**、胜尾 −123,306 | `CARD-EPISODE-RULE-INTERVENTION-20260926` | `results/episode_rule_intervention_20260926/interventions.json` | `RESEARCH §4.12` |
| 拿着奶当场清仓卖 | `DECIDED_INTERVENTION_ARMS_ALL_BELOW_LINE` | `hold_milk_back_then_sell_it` 败尾 **−3,068 金币/局**（sd 2,587）、胜尾 −7,482、**0 of 10 为正**，成交价 221.1→218.7 而卖出件数同为 96 | `CARD-EPISODE-RULE-INTERVENTION-20260926`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.12` |
| 把磁带里买货量按输出抑制门控 | `DECIDED_NOT_THE_PURCHASE_MECHANISM_AND_LEAK_LOCATED` | 8 簇配对 margin：对 v53 **−23,200 金币/簇**、对 shepherds_ledger −26,347、对 population **精确 0**（8 簇里 7 簇门根本没绑定）；抑窗内双方买入 37,381 对 37,398 金币（任一天差不超 46）；卖单价上界只有 **992 金币/簇**（把 melon 每件价抬到 v53 水平，8 局值 7,933），低于 1,000 入门线且不足 3,378 缺口的三分之一；被废卖单 **1,220 次 对 v53 的 266 次**，成交件数几乎相等 1,222.6 对 1,234.8 ⇒ 缺口在 **days 20–28 少卖 4,083 金币** | `CARD-OSS-MELON-CONTESTED-BOOK-SPEND-20260926` | `prereg/oss_melon_contested_book_spend_20260926.json` | 分支（未合入） |
| 跨拍买入再卖出的季内套利纪律 | `DECIDED_CEILING_BELOW_RESOLUTION_FLOOR_AND_MECHANISM_SIGN_INVERTED` | G0 普查 32 季：WHEAT 每季买 **104.6 件**、**99.6% 之后卖掉**（中位 105 拍后），付 35.19、成交 38.38，中位净 **+2.75 金币/件** ⇒ 整条流 **+277 金币/季**；FERTILIZER 47.2 件全不转卖。反向杠杆上界（故意宽松）：中位 **1,386 金币/季@105 件**、2,771@300、**饱和 2,828@700** ⇒ 到 +2,000 需约 **730 件＝父包规模七倍**；门 0 局 | `CARD-OSS-SEASON-PURCHASE-DISCIPLINE-20260925` | `results/oss_season_purchase_discipline_20260925/G0_reachability.md` | 分支（未合入） |
| 调 day-0 小麦对冲的剂量 | `DECIDED_NOT_IDENTIFIED`（同拍买卖对冲按引擎恒等式判惰） | 384 局、0 error：`_SQ_UNITS` 90/45/25 在 **24/24 簇给出逐字节相同现金**；整层删掉对 v53 只移动 **−171 ± 364 金币/簇**（7/24 正），对 population 动不了；注册门（位移 ≥1,500 且 SE <750）**无一臂通过** | `CARD-OSS-CYCLE-ACCOUNTING-20260925` | `results/oss_cycle_accounting_20260925/churn_power.md` | 分支（未合入） |
| 砍掉踩 1 金币地板价的产品线 | `DECIDED_NO_FLOOR_CONCENTRATION` | band 1900140-147：最接近门的是 WOOL 地板件占比 **0.4935 对 50% 门**（差半个百分点），第二高 STRAWBERRY **12.3%**；`products_at_or_over_bar` **0**；EGG 摊满共仓小麦回购池后转负（盈亏平衡份额 0.3699，摊满 **−104,754**，宽松规则下 +61,502）；G3 亏损线判 **0 个产品** | `CARD-PRODUCTION-MIX-REALIZED-PRICE-20260924` | `results/production_mix_realized_price_20260924/decision.json` | main |
| 季末最后两天集中变现（末段窗口） | `DECIDED_LATE_WINDOW_CLOSED_FERTILIZER_USE_OPEN_AS_A_LEAD` | **1,933 份录像、2,232 行、0 不可读**；含我方座位 1,617 场（957W 536L 124D）；我方末日变现差 **2,117.9 金币（se 162.1）** 对顶级层 **1,537.2（se 990.6，比值 1.6）**，只占 day26 领先差的 **0.08**；累计变现份额 day 11/19/26/29：我方胜 [.145,.496,.786,1.0]、我方负 [.149,.514,.793,1.0]、顶级胜者 [.114,.503,.802,1.0]、顶级败者 [.124,.514,.808,1.0] ⇒ **变现节奏与胜者几乎相同**；536 场败局中 63 场 day26 领先却平均只输 1,455、96 场落后却赢 2,806；G3 `NOTHING_FUNDED_BY_THIS_CARD`。**留下的未判上界**：`FERTILIZE` 我方胜 96.3/负 91.5 对顶级 **169.2**，`COLLECT_FERTILIZER` 373.8/372.0 对 390.8 | `CARD-ONLINE-LOSS-REPLAY-SCALE-20260927` | `results/online_loss_replay_scale_20260927/decision.json` | `RESEARCH §4.15` |
| 照对手订单日程补我们静默的类别 | `NO_ORDER_SCHEDULE_GAP` | 47 份第三方录像 ＋ 冻结入口 64 季（seeds 6800-6815）：注册条款（≥ +2,000 金币/季 且我方 ≤0.5 单/季）`qualifying_classes` **为空**；我方静默类别里最大金币量 **699.4**；最大五条绝对差全是**我们已在用的类别**（`SELL:MELON:day10` 他们 14,105.2 对我方 480.2、`SELL:STRAWBERRY:day10` 11,947.9 对 2,749.4、`SELL:MILK:day10` 9,326.4 对 487.2…）；总收益 121,622.8 对 107,645.6 金币/季 | `CARD-TOP-TEAM-ORDER-SCHEDULE-GAP-20260925` | `results/top_team_order_schedule_gap_20260925/G0_decision.json` | 分支（未合入） |
| 给被引擎废掉的卖单重新报价 | **问不出问题**（`NOT EXPRESSIBLE`） | 零引擎局：回放里每条 `SELL` 都是 `[SELL, item, count]`，**没有任何动作携带价格**，市场动作里其余只有 `HIRE/BUY_SEED/BUY_PRODUCT/BUY_ANIMAL/BUY_LAND` | `CARD-EPISODE-CAPACITY-HANDLES-20260926` | `prereg/episode_capacity_handles_20260926.json` | `RESEARCH §4.10` |
| 出厂关着的 `clamp_sells`（按预测仓容裁剪卖单）在这份字节上打开 | `DECIDED_CLAMP_SELLS_DOES_NOT_PAY_ON_THIS_CHASSIS`（操作者 2026-09-29 批准重开） | 128 簇 × 镜像双座直读配对：**中位 +13.5 金币/簇**（资助线 +700 的 1/52）、均值 +56.8、se 10.2、101 正／22 负／5 平；**直读胜率 0.789 [0.710,0.851]**。对同一中性基座的两条**独立**边（禁止相减）：本臂 +727.5（se 110.3）对现役 +943.0（657 簇，se 62.4）⇒ **不晋升**：0.789 是对自家字节打的、顶层实测是环、13 金币的优势无对别的池保持的证据。**同时记一条口径冲突**：本仓晋升门读"每簇中位金币"，官方评分只读"胜／负／平"，这一臂两把尺子反向指 | 无卡号（§4.57） | `src/agent/experiments/results/guard-layer-firing-gate/gate_clamps_room.json` | `RESEARCH §4.57` |
| 卖出量在拍与订单槽位之间的分配：把同商品卖单挪到不与对手同槽（`SALES-ALLOC-01`） | `DECIDED_SLOT_ORDER_NOT_REACHABLE`（0 引擎局，因"够不着"关闭） | 92 场我方在槽包公开局逐件重放（92/92 逐金币复现）：毛下界 **+2,068.13/季**（sd 1,109.4、se 115.66、2se 231.32、84/92 场 > +700）拆成 **可达 +49.29**（sd 60.06、se 6.26、2se 12.52、**0/92** 过线）＋ **碰撞在 0 号槽 +2,017.11** ＋ 残项 +1.73（三者相加逐位等于毛值）；窄口径换头件 +124.46；上界 +3,606.78。⇒ 可达部分距 +700 有 **52 个 se**；机制：`_process_market` 按槽位下标逐槽锁步，只有同下标的同商品单互相压价，而**没有比 0 更前的槽**。**信息边界**：碰撞可由 `inv(t)−inv(t−1)` 与我方投放量测到，对手的槽位下标在观测里不可得 | 无卡号（§4.61 立过候选，§4.62 就地更正并关闭） | `src/agent/experiments/results/sales-alloc-slot-order/{bound.json,reachable.json}`；仪器 `tools/sell_slot_order_bound.py` ＋ 契约测 25 项 | `RESEARCH §4.61→§4.62` |
| 出厂关着的 `room_guard`（23 点前压公共仓 ≤99）在这份字节上打开 | `DECIDED_ROOM_GUARD_MEASURED_ZERO_ON_THIS_CHASSIS`（同一批批准） | 128 簇：**中位精确 0.0**、se 16.0、**65/128 簇终局差为精确 0**、胜率 0.289；可达性侧证：8 种子仅 2 个有任何动作差异、最多 4 步 | 无卡号（§4.57） | 同上 | `RESEARCH §4.57` |

## 三、学习件、选带器与蒸馏

| 轴 | 判定 | 实测数 | 卡号 | 证据 | 出处 |
|---|---|---|---|---|---|
| 挑"最强选手的录像"来播 | **方向是反的（外部大样本独立复现本仓结论）** | 外部：16 条取自评分 **2970-3074**（含当天第 1 名）的磁带，编进同一公开 C++ 底盘、对同一基座磁带各打 **4,000 局** ⇒ **14/16 为负**；**第 1 名的磁带 −22,714**、最差一条 −85,932；唯二为正的来自集合里分数最低的 **2982／2977**；评分与磁带表现 **Spearman −0.476**（n=16，置换 p=0.065 ⇒ 相关性只算提示，**符号分布才是硬证据**）。两条会把人带偏的选择指标：**录像那局的终局现金**（12 条高现金带对基座全部落在 **82,685±50**，不同文件、同一盘玩法）与**看得见的评分**。机制：强 agent 是闭环的，录下来的是它对某一对手某一 seed 的**输出**，换局就不对。本仓同方向独立读数：`docs/RESEARCH.md` §4.15/第64卡"回放学不出接管拍"、13 带几乎同一布局 | 无卡号（读方法文，零引擎局） | `docs/OPEN_SOURCE_COMPARISON.md` 的"2026-09-28 开源覆盖面普查与四篇方法文"一节 | `RESEARCH §2.6` |
| 用当拍可见特征挑高收益节点 | 不过 0.65 门（**且第一次过线是仪器假象**） | 门槛 0.65 的 AUC 被 `alternatives_at_node` 以 **0.7582** 跨过——查下来是**我自己仪器的假象**；分层零假设后落到 **0.5004**；最高 `winner_stands_on_plant` **0.6108**（日历类最高 0.5745） | `CARD-SINGLE-STEP-DEVIATION-CEILING-20260927` | `results/single_step_deviation_ceiling_20260927/control_artefact_check.py` | `RESEARCH §4.0` |
| 把一拍超额归因于"决定变好" | 不可归因（**这是这条线的真实结论**） | 24 局引擎配对里 **12 条最大赢流逐条与模拟器终局现金差 0.0**、参照流 12/12 逐位复现录像 ⇒ 数字不是仿真器 bug；但 **12/12 全部改写了小镇解锁的商店集合**（＝重洗世界）；`unit5:PASS` 与 `unit5:DIG` 给出**完全相同的 75,059** | `CARD-SINGLE-STEP-DEVIATION-CEILING-20260927`（同表上一行的卡，同一次运行的另一臂） | `.../decision.json` | `RESEARCH §4.0` |
| 只在日 0 附近找高收益节点 | 到此为止 | 12 季全量下**过线节点只有 37.6% 落在日 0–2**，且 12 条最大赢流里 **11 条来自同一季 8808**、8810 一季过线节点为 **0** | `CARD-SINGLE-STEP-DEVIATION-CEILING-20260927`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.0` |
| 单拍替换做"节点接管"件的上界 | `DECIDED_CEILING_NOT_OBSERVABLE`（天花板存在但不可观察，判决只否证可观察性） | raw 最优中位数 **30,264 金币/季**；用本季自身扰动零假设校正后仍 **22,413 金币/季＝+2,000 资金线的 11 倍**；全季中位节点 **−11,623**；12 季合计 639 个节点校后过线；模拟器内 **1,348,757 次替换** | `CARD-SINGLE-STEP-DEVIATION-CEILING-20260927`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.0` |
| 4,094 参数学生学磁带 | `DECIDED_CHASSIS_NOT_STATE_REPRESENTABLE`（标签措辞已被本卡 P1 否证，见第四节） | 查表 **0.9997**（16 个未见种子、**107,318** 个位置，地板 0.1653）；学生 **0.3054**，**在自己的训练带上也只有 0.3060**（所以不是过拟合），注册线 **0.70** | `CARD-CLONE-PLAN-IDENTITY-20260922` | `results/clone_plan_identity_20260922/identity_ceiling.json` | `RESEARCH §4.0` |
| 加脚下地块与背包特征 | 无额外信息（不是通路坏） | P1 三件键 **0.9997** → P2 读数二只到 **0.9998** | `CARD-CLONE-PLAN-IDENTITY-20260922`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.0` |
| 把步整数粗化 | 塌掉（注册外读数） | 精确 **0.9997** → 8 步一格 **0.1886** → 抹掉步 **0.1906** | `CARD-CLONE-PLAN-IDENTITY-20260922`（同表上一行的卡，同一次运行的另一臂） | `.../craft_probe.json` | `RESEARCH §4.0` |
| 多训轮次与调 lr 救学生 | 不是主因 | **0.3054 → 0.3316**（同架构 600 轮、lr 1e-3），训练不足只值 **+0.027** | `CARD-CLONE-PLAN-IDENTITY-20260922`（同表上一行的卡，同一次运行的另一臂） | `.../craft_probe.json` | `RESEARCH §4.0` |
| 大网络＋步 one-hot＋非线性混合 | **超预算**，判决标签不改 | 11,284 参数 → **0.371**；13,532 → **0.3782**；74,844 → **0.7436**（训练带 0.7345）；而**步 one-hot 本身（7,190 参数）就已超 4,096 预算** | `CARD-CLONE-PLAN-IDENTITY-20260922`（同表上一行的卡，同一次运行的另一臂） | `.../craft_probe_fix_arms.json` | `RESEARCH §4.0` |
| 注册的加性每槽工人头 | 连取阈值都表达不出来 | 正对照 512 行：加性每槽路径 **0.754**，改非线性混合 **0.901** | `CARD-CLONE-PLAN-IDENTITY-20260922`（同表上一行的卡，同一次运行的另一臂） | `.../craft_probe.json` | `RESEARCH §4.0` |
| 把 0.3054 读作"不可被网络表示" | **越界（已收回）** | 0.3054 → **0.7436**；查表上限 0.9997 ⇒ 未否证更大/带整数寻址的学生，也未否证端到端 RL 本身 | `CARD-CLONE-PLAN-IDENTITY-20260922`（同表上一行的卡，同一次运行的另一臂） | — | `RESEARCH §4.0` |
| 在 4,096 出货预算内做对架构 | 注册门仍判负 | 2×2 四格全落在 **0.3162–0.3320**；合成分位通路对照只有 0.7217；订单六个头 2,250 参数占 3,476 的 **65%**，工人侧只剩约 **1.2k** | `CARD-CLONE-PLAN-IDENTITY-20260922`（同表上一行的卡，同一次运行的另一臂） | `.../craft_probe_budget_a.json` | `RESEARCH §4.0` |
| 原子粒度克隆出货入口再模拟器内精调 | `DECIDED_CLONE_CANNOT_REPRODUCE_TEACHER` | 引擎现金：克隆臂 **[780, 630, 580, 850] 金币** 对同座位教师 **[82,105, 82,083, 135,105, 128,946]**，比值 **0.0066**；加权一致率 **0.6208**（最好 `order_verb` **0.8923**、最差 `unit_verb` **0.2992**）；参数 **3,824/上限 4,096**；容量对照 `unit_verb` 按 trunk 10:0.269→128:0.3162（参数 3,824→45,596）⇒ 市场动作类型可学、工人动作类型不可学 | `CARD-BC-PPO-ATOMIC-SIM-20260922` | `results/bc_ppo_atomic_sim_20260922/decision.json` | `产物目录 bc_ppo_atomic_sim_20260922` |
| BC 学生跑磁带执行器 | 判负 | 引擎内 32 局闭环对照（0 crash、每回合 p99 **4.629 ms**）：学生均值现金 **669** 对教师 **81,762**；work-verb 一致率 0.8972（线 0.90）、逐步 0.7636；按停止条件未跑 PPO | `CARD-BC-PPO-TAPE-EQUIVALENT-EXECUTOR-20260921` | `results/bc_ppo_tape_executor_20260921/decision.json` | `产物目录 bc_ppo_atomic_sim_20260922` |
| 从 BC 初始化跑 PPO | 候选失败（训练对手协议缺陷须随结果披露） | 引擎内采集 **9,600** 局＋评估 **236** 局（墙钟 2.3 h，登记上限 12,000 局）；判定 `DECIDED_PPO_NO_GAIN_OVER_SHIPPED_WORKER_DECISIONS` | `CARD-PPO-FROM-BC-TAPE-EXECUTOR-20260921` | `results/ppo_from_bc_executor_20260921/decision.json` | `产物目录 bc_ppo_atomic_sim_20260922` |
| 加视界 shaping 的 PPO | 未修复长程生产 | 引擎内采集 **9,600** 局＋评估 **208** 局（墙钟 2.2 h）；判定 `DECIDED_SHAPED_HORIZON_NO_GAIN` | `CARD-SHAPED-DAY-POTENTIAL-PPO-20260921` | `results/shaped_horizon_ppo_20260921/decision.json` | `产物目录 bc_ppo_atomic_sim_20260922` |
| 在学生状态执行 DAgger 聚合 | 止于聚合前（教师在学生状态可标域不足） | 引擎内 32 局普查、共 48 局（墙钟 6 分钟）：教师在学生状态可标率 BC **0.5268**、PPO ckpt150 **0.5969**（线 0.75），均值现金 1,428.7 对 799.8 | `CARD-ONPOLICY-DISTILLATION-20260921` | `results/onpolicy_distillation_20260921/decision.json` | `RESEARCH §2.1` |
| 有限尾段库选路 selector | 止于资助门（仅三条独特尾段，未训练学习器） | 零引擎局 | 第28卡 | `results/final_route_selector_20260921/decision.json` | `RESEARCH §2.1` |
| 真实交互 PPO 训这版空间-记忆表示 | `NO_LEARNING_SIGNAL` | 池化 **64 簇**：训练臂减自己的克隆初始化 ＝ **−2,712.4 金币/簇**（簇 sd 343.8、se 43.0、单侧 95% 下界 −2,783.0、**0/64 为正**；256 季，band 7416-7431，四考官均值 −2,695.2…−2,758.9）；每条臂 **719/719 拍由网络出招、0 回退拍**；试点曲线熵 0.639→0.843 而策略损失只 0.0941→0.0803；**密封带 7432-7447 未读** | `CARD-REAL-INTERACTION-RL-20260925` | `results/real_interaction_rl_20260925/g1_validation.json` | 分支（未合入） |
| 把学习到的执行器打包上线 | `DECIDED_DELIVERY_VERIFIED_WEAKER_THAN_PARENT`（**交付管线不是卡点，缺的是更强的学习件**） | 128 局＝16 簇×2 座位×2 考官：对 `oss-countering-big3` 均值 **−167,379.6 金币/簇**（sd 23,970.5、单边上界 −177,237.5、**0/16 正**）；对 `oss-v53-opening-signature` **−161,843.8**（sd 18,250.1、0/16）；候选终局现金 **0–3,030（中位 53）** 对父包 **57,998–147,306（中位 92,795）**；同字节对照精确 **0.0** | `CARD-EXPORTABLE-TAPE-EXECUTOR-DELIVERY-20260924` | `results/exportable_tape_executor_delivery_20260924/gate.json` | main |
| 96 簇在库选带价值模型 | `DECIDED_REJECT_NO_SIGNAL_AT_THIS_LABEL_VOLUME` | 24 个留出簇、逐簇 out-of-fold、step 143 ⇒ 均值 **−666.2 金币/簇**（簇 sd 2,357.7、SE 481.3、单边 95% 下界 −1,457.8），正簇 **2/24＝0.083**，中位 0.0，触发率 0.5 | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926` | `results/large_label_tape_value_model_20260926/stage1.json` | `RESEARCH §4.6` |
| "+1,000 只是没测够"这条解释 | 判否（**+1,000 是被排除的，不是没测够；这不是低功效判负**） | 单边 95% 上界只有 **+125.5** | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../linear_control.json` | `RESEARCH §4.6` |
| ridge 控制臂 | 判负（同向） | ridge 控制 **−137.2**（正簇 0.083、触发 0.167） | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.6` |
| step 69 计划形状 | 不触发 | step 69 模型根本不触发（触发 0.0、均值 0.0） | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../stage1.json` | `RESEARCH §4.6` |
| 后见天花板可追程度 | 判否（**天花板一直在那儿，我方份额为负**） | 同一批留出格的后见天花板 **+4,344.3/簇** ⇒ 收集到的份额 **−15.3%** | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.6` |
| 十三条冻结延续带换正余量 | 全部输给父包自己的路由器 | 最好的 plan0 也只有 **−1,690.5/格**（全体范围 **−12,934.9…−1,690.5**、sd 2,801.6） | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../transfer_check.json` | `RESEARCH §4.6` |
| 以拟合带排名第一定选带 | 判否（拟合第一外推仍为负） | 拟合 **−1,579.8** ⇒ 乐观度只有 **+110.7** | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../model.json` | `RESEARCH §4.6` |
| 13 路 argmax 挑最大者 | 判否（这就是输家诅咒那一项） | 13 路 argmax 取噪声最大者，把"什么都不改"的 0.0 拉成 **−666.2** | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../stage1.json` | `RESEARCH §4.6` |
| 换更强估计器／加字段／加倍带次 | 判否（**在锐化一个无物可预测的预测**） | 零引擎局＋缺的不是信号，是能被信号装进去的正余量。同时保留：预测确实有信号（主模型 7,345.5 对 ridge 7,793.1 对地板 10,660.2，比地板低 **31%**；臂序跨带迁移 ρ＝**0.955**） | `CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../model.json` | `RESEARCH §4.6` |
| 按对手身份条件化选包 | `DECIDED_SELECTOR_NO_HEADROOM` | 零引擎局（all-bands 阶梯表重算）：神谕选择器均值增益 **980 金币/回合**，低于 +2,000/簇 资金线；固定最佳包 `pipe18`（共同对手平均 margin 22,126）；最大单对手摆动 **+19,087**（神谕 42,342 对最佳 23,255）、另一格 **+14,812**（7,060 对 −7,752）；覆盖 78 个有 ≥2 候选的对手、取 72 个 | `CARD-OPPONENT-WEAKNESS-CENSUS-20260925` | `results/opponent_weakness_census_20260925/selector_gain.json` | 分支（未合入） |
| 知道对手是谁再选包（零局重算） | `DECIDED_CEILING_BELOW_BAR_ON_A_ZERO_GAME_REANALYSIS` | 零引擎局、零带消耗（重读 7 payload×21 配对×8 簇完整循环赛）：melon 六对手合计 **61,582**（10,264/配对）对神谕选择器 **66,996**（11,166）⇒ 通道值 **+902 金币/配对**，低于 +1,000 入门线与 +2,000 资金线；**全部 +902 来自一格**（遇 v53 时池内最佳 population +868 而 melon −4,546，5,414 摆动摊到六配对）；G2 识别 `NOT_RUN` | `CARD-OSS-PAIRING-SELECTOR-CEILING-20260926` | `prereg/oss_pairing_selector_ceiling_20260926.json` | 分支（未合入） |
| 在出货库内换延续带 | 默认带不输给任何替代 | 15 个键每一个都含 `YARN_STORE`，8 局里 7 局无 `YARN_STORE`；48 局钉死引擎；tape 2 为 **+212 / −161 / −10 / +20**；tape 10 **+4,850 对 −16,172 / −15,196 / −15,923**；未过自设 +5,000 线与 +2,000 现金资助线 | `CARD-TAPE-ROUTING-COVERAGE-20260921` | `results/tape_routing_coverage_20260921/substitution.json` | `RESEARCH §4.0` |
| 在库选带（旧口径） | `DECIDED_IN_LIBRARY_SELECTOR_BELOW_FUNDING_LINE` | 零引擎局＋本节未印实测数；本卡在"无键格"复现了同一天花板 | 第20卡 | `docs/EXPERIMENT_HISTORY.md:42` | `RESEARCH §4.0` |
| 用价值学习器替路由器 | 不敌路由器 | 零引擎局＋本节未印实测数 | 第21卡 | — | `RESEARCH §2.1` |
| 浅树搜索选动作／粗粒度策略梯度选择 | 判负 | 零引擎局＋本节未印实测数（第21卡浅树失败、粗粒度选择＋论坛宏层负例） | 第21卡 | — | `RESEARCH §2.1` |
| 大模板吞吐上量 | 不过线（**只约束该模板/机器/预算**） | 约 **603 ms** 的纯 Python Transformer 与假定 2M 局的预算外推。保留：后续小网络 p99 约 **4.6–5.4 ms**，已反驳"所有网络不可部署" | 第22卡 | — | `RESEARCH §2.1` |
| 无条件随机混合策略群体 | 不能超过最佳纯策略（硬上界定理） | 零引擎局＋固定对手分布下的期望收益论证 | `CARD-TAPE-ROUTING-COVERAGE-20260921`（同表上一行的卡，同一次运行的另一臂） | — | `RESEARCH §4.0` |
| 四族自研机制的上界普查 | `DECIDED_SCREEN_TWO_OPEN_DOORS` | 零引擎局（设计上不跑引擎局，只聚合既有判决）：OR 收尾羊毛/牛奶前移上界 **+11,232/局** 已判负；ML 旧表示标签可得率 **0.53/0.60 < 0.75** 前置失败、同批查表 0.9997 而 4,096 参数学生 0.3054、修对架构同一教师 0.7436（74,844 参数）仍判负；组合族无条件混合上界 **~0**；RL/C 标 `UNQUANTIFIED` ⇒ **没有任何一族有已测且 ≥ +2,000/簇 的上界** | `CARD-MECHANISM-CEILING-SCREEN-20260925` | `results/mechanism_ceiling_screen_20260925/ceiling_screen.json` | 分支（未合入） |
| 把 C++ 端口当 RL 采样器 | `DECIDED_PORT_USABLE_AS_RL_SAMPLER`（**判为可用，不是判负**） | 40 局（seed 1740000-039）、**28,760** 个动作步比对、**86,280** 行现金与库存比对、**0 验证失败、0 缺动词**；**684.37 局/核·秒**；随机出招 80 局中位终局 **0.0 金币**、80/80 不高于起始 3,000 | `CARD-SIM-SAMPLER-FIDELITY-AUDIT-20260922` | `results/sim_sampler_fidelity_20260922/decision.json` | `产物目录 sim_sampler_fidelity_20260922` |
| 在已验证的 C++ 端口里搜索"改哪几笔卖单的量" | `DECIDED_SECOND_EXAMINER_NOT_CONFIRMED_STOP_CONDITION_3`（**搜索跑通了，赢家是正的，但太小且过不了第二考官**） | 赢家＝三条 `scale_sell`：草莓日 0-4 ×2.0、羊毛日 19-29 ×0.75、羊毛日 0-29 ×2.0。训练带 32 seed 均值 **+960**（28/32 为正）；验证带均值 **+1,118、sd 731**（29/32 为正）；G2 对 `tschinkel` 16 簇／64 局 **+159.0**（簇 sd 192.4、se 48.1、单侧 95% 下界 **+79.9**、12/16 为正、0 崩溃、70.6 s）；G3 对 `tschinkel` 32 簇／128 局 **+324.8**（sd 356.4、se 63.0、下界 **+221.1**、27/32 为正、132.8 s）；**同一批种子**（带次 1200216-1200247）对 `pipe16` 只剩 **+112.5**（sd 479.2、se 84.7、下界 **−26.8**、21/32 为正、154.7 s）⇒ 过第一考官、不过第二考官。绝对余量另算：候选对 `pipe16` **−10,876**、当年那份父包控制 **−10,988** ⇒ 这条正边只是"比 2026-09-21 自己的控制好"，不是"接近场上最强" | `CARD-FASTSIM-ROLLOUT-SEARCH-20260921` | `results/fastsim_rollout_search_20260921/{decision.json,g2_screen.json,g3_tschinkel.json,g3_pipe16.json}` | `RESEARCH §4.78` |
| 用官方 `clone()` 做后缀加速 | **未判定** | 零引擎局＋官方 `clone()` 未复制 `info`、策略模块状态也不随环境自动快照 ⇒ 先证明环境与双方策略同轨 | `CARD-SIM-SAMPLER-FIDELITY-AUDIT-20260922`（同表上一行的卡，同一次运行的另一臂） | — | `产物目录 sim_sampler_fidelity_20260922` |

## 四、开源件、移植与槽位读数

| 轴 | 判定 | 实测数 | 卡号 | 证据 | 出处 |
|---|---|---|---|---|---|
| 补"入口把某层的异常吞掉、于是那一拍被清零"这个洞（让抛异常的输入不再进入该层） | **判否：量到 0 次开火，没有可修对象**（零引擎局） | 现役最强出货件 `36812d632b18`（v9-3，member `main.py` 494,061 B）自己**已经带出来的层错误计数器**，喂进**我们自己上传包 `56662072` 的 92 场公开录像**逐拍回放 ⇒ **93 个"我方赛季"**（含 1 场自打双席，每场 720 行）：一致率**中位 1.000／最低 0.9986**、`seasons_refused` 0、入口名 93/93 ＝ `ig_agent`；读到的 **146** 个点分计数器**开火数 >0 的为 0 个**；"返回整拍 PASS"类上界 **0.000 拍/季** ⇒ 折算 **0.0 金币/季**（§4.52 可外推价：中位 8.68／Q3 24.2 金币每分歧拍；越过 +700 需 **80.6／28.9 拍/季**）。第二条**不依赖计数器**的量法同向：录像里"三通道全空（`farmer==['PASS']` 且 `hands==[]` 且 `market==[]`）"的拍，跳过第 0 行写入器占位后＝**均值 0.0／单季最大 0／93 季 0 季出现**，回放侧同为 0。静态底座：`except Exception` **83** 处（`no_return_fallthrough` 50／`parent_action` 20／`whole_turn_pass` 9／`call:*` 4），9 处 PASS 里 **7 处顶具名计数器、2 处不顶**（`main.py` 第 932、989 行）⇒ 那 2 处由第二条量法覆盖。**读数器非空转的三条对照已写进产物**：未喂观测时 56 个报表字典全 0；故意删 `market`／删 `private` 确实让 `_FX_REPORT.fx_errors` 动；`farms=None` 不动。原样单拍出现的 11 个 `*_REPORT.sale_errors` 是**冷启动假象**（新模块无前 299 拍状态），产物 `cold_start_caveat` 明写它只证明读数器工作。**限定**：3 个点分名解析不到（`_R46_REPORT.sheep_overlay_errors`、`chassis.diagnostics.entry_fallbacks`、`self.diagnostics.layer_fallbacks`），如实标 `UNRESOLVED.` 不当 0；本卡**不引用 500 金币地板**（计数不是配对差，无 2se）；结论是"这 93 场里没有开火"，**不是**"这个洞永不存在" | 无卡号（§4.67，sprint 简报） | `src/agent/experiments/results/swallowed_layer_error_census/census.json` ＋ `resume_check.json`（续跑第二次逐字段相等） | `RESEARCH §4.67` |
| 整包后程接管这一格里"把我们最强字节放进任一半"（step 480，v9-3↔基座双向） | `DECIDED_LATE_WINDOW_ACTOR_NO_GAIN` | 带次 **9800-9815**、**16 簇**、镜像双座已按簇平均，统计量＝每簇"对照减候选"中位（正＝候选更差）：`c37c3e515131` 对 v9-3 **+2,853.2**（sd 5,066.5／se 1,266.6／2se 2,533.2，同号 16/0，**过门判负**）、对 v53 +1,239.5（2se 2,838.6，13/3，**未分辨**）；`a7cf2d2f321e` 对 v9-3 **+3,895.5**（2se 2,577.0，16/0，**过门判负**）、对 v53 **+2,568.5**（2se 2,560.6，16/0，**过门判负**）。四条边 p75 全负 ⇒ 金币与胜率同向。两条对照（**`UNREGISTERED_POSTHOC`：跑前未过 `pair_provenance_gate.py`，只作诊断**）：① 惰性包装壳 `08ace5868d1c`（同模板同 blob，缝推到 719）对纯 v9-3 **8 簇逐簇 0.0、sd 0.0** ⇒ 代价不在打包壳；② 同带次双亲复现 v9-3 对基座 **−612.5**（sd 1,901.7／2se 950.8／+5−11，**未分辨**）⇒ 本卡预登记引的"|975| 上界"来自带次 `30000-30512`，**换带不转移**，不得再用来约束本带读数。未证：两混合体是否低于基座（对基座两条边均未分辨）⇒ **不得写"已排除"** | 无卡号（§4.66） | `产物目录 late_window_actor_20260929` | `RESEARCH §4.66` |
| 靠"再扫一批公开件"找到能夺冠的包 | **判否：覆盖面已经量到底，缺的不是扫描** | 普查 `captured_at` 2026-09-28T18:26:34Z：Code 页 **608 条去重内核／251 个作者**，三种排序 `reached_end` **全 true** ⇒ 页面**没有漏扫**。排在我们前面（名次 <2248）的发布者 **92 个作者**，我们 registry 里有其字节的 **26 个**（registry 236 行／36 owner），未取的 **66 个**。发布者的名次分布＝**1-50 名只有 1 个作者**／51-250:1／251-500:11／501-1000:27／1001+:195；名次最高的发布者＝第 **34** 名（2735.3，6 个内核）；`ahmedberatozer` 第 **284**、我们的基座作者 `haideptry` 第 **1109** | 零引擎局普查，无卡号（`AGENTS.md` 三条简报制度不适用于只读普查） | `replay_catalog/references/kernel-coverage-census-2026-09-28T1825Z.json` ＋ `leaderboard-2026-09-28T1825Z.json` | `RESEARCH §2.6` |
| 把"作者名次高"当作"他公开的那份包也强" | **判否（外部独立量出机制，改变先验、不关闭轴）** | 外部：作者当天第 90 名，其**公开的包**对参照 agent **192 局 0 胜**（均现金 **74,419 对 91,239**，z=−13.9，0 crash／0 非法）；逐拍对账：公开代码对该作者自己的录像 **719 拍里 697 拍不同、拍 0 就分歧** ⇒ **公开的包 ≠ 在场的包**。**限定**：`UNVERIFIED_COMMUNITY_CLAIM`，未我方复跑；它解释本仓四次"新到公开件全负"（见下方 09-25／09-26 三行），但**不能**当作"某支公开件弱"的判决 | 无卡号（读方法文，零引擎局） | `docs/OPEN_SOURCE_COMPARISON.md` 的"2026-09-28 开源覆盖面普查与四篇方法文"一节 | `RESEARCH §2.6` |
| 在顶层找唯一最强件 | **不存在唯一最强（非传递）** | 三代 **6,336 局，0 错误 0 非法**；可分辨边 **31/66**，且 31 条在三代里同号（**0 条翻向**）；`melon` 对另 11 支赢 9 场、每场 **10,274–12,022/轮**、46–48/48 簇为正，却 0/48 输给 `shepherds-ledger` **−3,762** 与 `ahmed v53` **−3,378** | `CARD-OSS-STRENGTH-RANKING-20260925` | `results/oss_strength_ranking_20260925/decision.json` | `产物目录 oss_strength_ranking_20260925` |
| 用传递闭包覆盖全体排序 | **这条判据是空的** | 环让 12 支里有 **9 支**都满足 | `CARD-OSS-STRENGTH-RANKING-20260925`（同表上一行的卡，同一次运行的另一臂） | `.../strength_ranking_48clusters.json` | `产物目录 oss_strength_ranking_20260925` |
| 按单代可分辨边定头部 | 含假阳性（**加簇买到的是撤销**） | 16→32→48 簇：可引边 **39→35→31，新增 0 条**；被撤 8 条：+504→+341、+540→+447、+532/+541/+561→+448/+478/+478、+524→+482 | `CARD-OSS-STRENGTH-RANKING-20260925`（同表上一行的卡，同一次运行的另一臂） | `.../decision.json` | `产物目录 oss_strength_ranking_20260925` |
| 把三考官称作"最强" | 是错的（他们只是低/中/高考官） | `v45` 对 `v53` **−3,304**、对 `pipe18` **−5,959** | `CARD-OSS-ARRIVAL-SCREEN-20260925` | — | `产物目录 oss_arrival_screen_20260925` |
| 用本地天梯答"谁最强" | 答不了 | 零新增判据＋考官梯度只到 pipe18、头部互测跨代＋离群敏感、与线上反号 | `CARD-OSS-ARRIVAL-SCREEN-20260925`（同表上一行的卡，同一次运行的另一臂） | — | `产物目录 oss_arrival_screen_20260925` |
| 换 boatlee/v16-rc5 上槽 | 三锚点全 **0/8 簇**、显著更弱 | 对 `v45` **−31,304**、对 `v53` **−28,103**、对 `pipe18` **−30,062**（自报 84–88% 胜率不可信） | `CARD-OSS-ARRIVAL-SCREEN-20260925`（同表上一行的卡，同一次运行的另一臂） | `results/oss_arrival_screen_20260925/arrivals_vs_anchors.json` | `产物目录 oss_arrival_screen_20260925` |
| 换 ahmedberatozer/v38 上槽 | 三锚点全 **0/8 簇**、显著更弱 | 对 `v45` **−8,187**、对 `v53` **−6,710**、对 `pipe18` **−6,664** | `CARD-OSS-ARRIVAL-SCREEN-20260925`（同表上一行的卡，同一次运行的另一臂） | 同上 | `产物目录 oss_arrival_screen_20260925` |
| 换 three-day-shop-router 上槽 | 0/8~0/9 簇为正 ⇒ 更弱 | 对 `v45` **−22,280**、对 `v53` **−23,340**、对 `pipe18` **−23,496** | `CARD-OSS-ARRIVAL-SCREEN-20260925`（同表上一行的卡，同一次运行的另一臂） | 同上 | `产物目录 oss_arrival_screen_20260925` |
| 换 structured-economic-policy 上槽 | 0/8~0/9 簇为正 ⇒ 更弱 | 对 `v45` **−11,512**、对 `v53` **−9,303**、对 `pipe18` **−8,490** | `CARD-OSS-ARRIVAL-SCREEN-20260925`（同表上一行的卡，同一次运行的另一臂） | 同上 | `产物目录 oss_arrival_screen_20260925` |
| 从 500 分段榜吸新包 | `DECIDED_BAND_500_OFFERS_NOTHING_ABOVE_REFERENCE` | `biohack-kaggriculture` 对 `oss-countering-big3` **−79,849.8 金币/簇**（8 簇、分辨地板 2,561.9、**0 领先 8 落后**），对 `oss-two-coins-lb-2650` **−86,333.6/簇**（sd 8,659.4、单侧下界 −91,369.5、簇胜率差 −1.0）；参照本身每簇取 1,781.2 与 8,421.8；确认带 2400408-439 **未读** | `CARD-RELEASED-BAND-500-RECRUITMENT-20260923` | `results/released_band_500_recruitment_20260923/decision.json` | main |
| 把当日刷新进来的榜位包配对 | `DECIDED_FRESH_BATCH_ADDS_NO_UPGRADE` | 80 局、零 error、零非法：最好臂 `wzhengbiao hybu` **+362 金币/簇**（7/8 正，对 pipe16），其次 `yasutakababa` +231（6/8）、`statma sale-window` +48（5/8）、`statma tetsutani` −259（3/8）、`aurax7 reactive-router` **−11,734**（0/8）；**8 簇在此类配对的可分辨下限约 ±930 金币** ⇒ 前几名与参照不可区分（**不得写成非劣**） | `CARD-RELEASED-BAND-REFRESH-INTAKE-20260923` | `results/released_band_refresh_intake_20260923/intake-refresh-20260923.json` | main |
| 把昨晚新到的公开件压过手里三支 | `DECIDED_ARRIVAL_NOT_STRONGER` | 单带 8 簇：对 `nb1-shepherds-ledger` **−4,279**（se 630、0/8）、对 `v15-market-stack` **−4,277**（se 598、0/8）、对 `v53-opening-signature` **−4,136**（se 727、0/8）；对**在槽件 `56575557` 未判定**：−2,638（se 4,856、3/8） | `CARD-OSS-NIGHT-ARRIVAL-SCREEN-20260927` | — | `RESEARCH §4.11` |
| 本地池里有"全胜者"可上传 | `DECIDED_NO_VERIFIED_PACKAGE_BEATS_ALL` | 8 簇：10 条边只有 **1 条**同时过 500 地板与两倍 se（`v53` 对 `pipe18` 上传字节 median **−581**，2W6L，sd 589、se 208）；表内最大幅度 683；**两个在槽包 median −8 金币/簇（sd 17）＝两槽同一份强度**；stage-0 十格最大簇 sd 1,087 | `CARD-OSS-VERIFIED-ANCHOR-MATRIX-20260926` | `results/oss_verified_anchor_matrix_20260926/matrix.json` | 分支（未合入） |
| 把"打赢本地池"当作覆盖榜上 | 判否（有反面证据，且不覆盖榜上打赢我们的那份） | 本地池内不存在全胜者且存在实证的环；打赢我们的那份**不在 109 个本地候选里** | 同上（含第58卡） | `replay_catalog/references/oss-pool-cycle-2026-09-26.json` | `RESEARCH §4.7` |
| 把 melon 上线当作"取到最强" | 不授权上传 | `pipe18` 对 melon **−10,390/轮**（2/48 簇为正）；melon 被 `shepherds-ledger` −3,762、`ahmed v53` −3,378 各 **0/48** 击败 | `CARD-OSS-STRENGTH-RANKING-20260925` | `results/oss_strength_ranking_20260925/decision.json` | `产物目录 oss_strength_ranking_20260925` |
| 在最强父包上叠两层的买货控制 | `DECIDED_COMPOSITION_NOT_CLEARED` | 组合臂对 `20fe549dd457` 中位 **−15.0 金币/簇**、均值 12.1（sd 131.3、se 23.2、单侧下界 −26.1、**4/32 正**）；对 `98df1455ad92` 中位 −4.5、均值 180.0（se 106.2、下界 +5.2、6/32 正）；单臂 `wheat_purchase_cap` 中位 −15.0（se 2.4、下界 −23.7、168 次改动入账）；mirror 臂 `INERT_NEVER_FIRED`。判决语："**每簇移动 −4 到 −15 金币，落在 500 金币分辨地板内，比资金线低两个数量级**" | `CARD-OSS-COMPOSE-PURCHASE-CONTROL-20260925` | `results/oss_compose_purchase_control_20260925/G2_stack.verdict.json` | 分支（未合入） |
| 第50卡那条买入上限通道 | 判负（结算为几十金币） | **32 簇、单侧上界最高 +355** | 同上 | 同上 | `RESEARCH §4.5` |
| v53 的"可分离克制层"嫁到 melon 底盘 | `DECIDED_FAIL_NO_SEPARABLE_COUNTER_AND_COMPOSITION_GATE_NOT_CLEARED` | **76 个单层消融里 11 个**推动 ≥500，但消掉最狠的一层（v53 L20，**−2,124**）后 v53 仍领先 melon **＋2,694**；**六层一起消**才把 +3,084 打反成 **−5,812**；22 个"载体×受害者"比较里副作用规则路径 **0 条**；组合门 `accepted_arms: []`（两臂都输给 melon 自己 −301、−872） | `CARD-MELON-COUNTER-STACK-20260925` | `results/melon_counter_stack_20260925/{G1_layer_ablation,G2_side_effect,G3_composition}.json` | `RESEARCH §4.4` |
| 按 `def agent` 数层来取层 | 判否（**原先那把仪器是错的**） | 89 个同名顶层对象里 **83 个逐字节相同**；真入口不叫 `agent`（v53＝`_e363_agent`、population＝`v15_submission_entry`）；改后 v53 47 / melon 29 / population 57 / pipe18 53 层 | `CARD-MELON-COUNTER-STACK-20260925`（同表上一行的卡，同一次运行的另一臂） | `.../G0_variants.json` | `RESEARCH §4.4` |
| 现金校验层（V49）嫁到 v53 的提前卖放行点 | `DECIDED_FIRED_NOT_FUNDED` | **64 簇配对差：中位 +9.5、均值 +20.5、簇间 sd 124.7、se 15.6**；门槛是 +2,000/簇 的单侧下界 ⇒ **差 2,005 金币**，而 se 只有 15.6 ⇒ 真效应若为 +2,000 会在 **127 个标准误**外被看到 ⇒ **这是量出来的零，不是功效不足**（单侧 95% 区间 [−5.1, +46.2]，36 正／21 负／7 恰好为 0） | `CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926` | `results/oss_base_single_layer_transplant_20260926/g2_funding.json` | `RESEARCH §4.5` |
| 逐考官分层找嫁件的正效应 | 判负（无一过线） | pipe18 −6.7／+20／−91.6（被单簇 −732 拖住）、melon +27.1／+4、v45 +45.8／+29（下界 +6.1）、v50 +15.8／+3.5 | `CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.5` |
| "嫁件没开火"这条质疑 | 判否（机制确实满负荷开火） | 128 局/臂里留 6 局计数器：这 6 局放行 **188–261 单**、拒 **290–363 单**，约 **2/3 被拦** | `CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.5` |
| 称该层为"新机制" | 不得这样称（作者弃用是负先验） | 扫 12 支 Ahmed v5x 包，`_e346_funded` 在 **v50–v57 全部 0 个定义** | `CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../adoption_scan.json` | `RESEARCH §4.5` |
| registry 再收该层入队 | 终态 `NO_MEASURED_GAIN`；`queueable: false`；`reason: measured_without_gain_at_the_bar` | 契约测试 2 条新增（9 passed） | `CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926`（同表上一行的卡，同一次运行的另一臂） | 同上 | `RESEARCH §4.5` |
| 用 `oss_layer_algebra` 做辅助函数移植 | 判否（既做不出也测不出来） | `layers()` 只把名叫 `agent` 的包装层算作层（V49 **32 个 / 共 144 个**模块级 `def`） | `CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926`（同表上一行的卡，同一次运行的另一臂） | `tools/oss_layer_algebra.py` | `RESEARCH §4.5` |
| "移植臂与基座逐位相同＝惰性"这条判负 | **收回**（机械成因在此，不在机制） | 零引擎局＋`graft()` 只把块追加到文件末尾、不改调用点 | `CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926`（同表上一行的卡，同一次运行的另一臂） | `tools/oss_layer_graft.py` | `RESEARCH §4.5` |
| 其余三层跨底盘移植宿主 | **未判定**（无候选臂，在场矩阵 0 局） | 4 层 × 5 母包＝20 组 ⇒ 缺失 0、已带且已调用 15、部分带 5，而那 5 组是同一个缺口 `_e346_funded`（v53/v45/v50/pipe18/melon 各 **0 次**出现） | `CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../presence_matrix.json` | `RESEARCH §4.5` |
| 换成 pipe18 底盘再挂自家模块 | 底盘切换本身是**大项**、模块挂不上 | 入口切换 **+7,315 金币/回合**（完全复现）；模块侧 `advance-sell` **+68 金币/回合 < 500 地板**；planner 是自家架构上的叠层而非这个单体底盘的 drop-in；硬化后入口复现 6472-6479 带全部 32 张现金行（0 不匹配）、smoke720 奖励 204,419.0 与原底盘相同、per-turn 最差 72.83 ms、包 795,046 字节 | `CARD-PIPE18-BASE-WITH-OWN-MODULES-20260925` | `results/pipe18_base_with_own_modules_20260925/G0_entry.json` | 分支（未合入） |
| 把移植段升为独立槽位 | `DECIDED_PORT_NOT_CONFIRMED_ON_FRESH_PANEL` | 384 局（＋166 作废）：对 `v53` **+13 金币/簇**、对 two-coins **+147**、对 countering **+281**，单侧下界 −201/+64/+6 ⇒ 两个注册子句都不满足；**方法学**：同考官同 seed 双臂配对的噪声 **285–947 金币/簇**，32 簇只分辨 **82–273** ⇒ 推翻上传时"13/0/3 簇、下界 0.570 过门"的读数 | `CARD-SLOT-INCREMENT-PROMOTION-PANEL-20260923` | `prereg/slot_increment_promotion_panel_20260923.json` | main |
| 把提前卖单位重跑一遍求晋级 | `DECIDED_POINT_UNIT_CANDIDATE_FOUND` 但**判负于资金线** | `advance_sell_1` 池化 32 簇：均值 **+68.19 金币/簇**、簇 sd 87.29、单侧 95% **+42.81**、胜率 **+5.82 点**（下界 +3.73），`clears_the_2000_coin_bar: false`；rollout 臂判负为对手池效应：countering-big3 +13.25（下界 −145.47）、v53 +109.66（下界 −61.88），而其记录值对 tschinkel 是 +324.77（27/32 正） | `CARD-POINT-UNIT-PROMOTION-RERUN-20260924` | `results/point_unit_promotion_rerun_20260924/decision.json` | 分支（未合入） |
| 用本地面板给槽位排强弱 | `DECIDED_PANEL_CANNOT_SEPARATE_THE_RECOVERABLE_TOP_FOUR` | 5 包×3 考官×32 簇×2 座位＝**960 局、0 error 行**：配对簇胜率 sd 0.1768、观测差 **0.0312**、32 簇分辨地板 0.0514 ⇒ 80% 功效要 **198 簇＝单考官 792 局、双考官 1,584 局**；`king-buy30-sell25` 考官 `SATURATED_NO_RESOLUTION`（五包簇胜率全 1.0）；四强互相最多差 **0.031**，对 two-coins 全部 0.969 且逐对差精确零；**换统计量即翻向**：v15 包在该考官平均现金 margin 最高 +1,943 而簇胜率是四强最低 0.938 | `CARD-TRACKED-SLOT-STRENGTH-RANKING-20260923` | `results/tracked_slot_strength_ranking_20260923/decision.json` | `RESEARCH §1` |
| 把在槽包换回可恢复的父包 | `DECIDED_IN_SLOT_PACKAGE_NOT_WEAKER_THAN_HELD_PARENT` | 8 簇 16 局：候选均值配对 margin **+513.8 金币/簇**、配对 sd 1,386.1、单侧 95% 下界 −414.9、此簇数分辨地板 **928.7**；6 簇领先 2 落后 0 平 ⇒ 只能写"不比父包弱" | `CARD-LIVE-SLOT-VERSUS-HELD-PARENT-20260923` | `results/live_slot_versus_held_parent_20260923/decision.json` | `产物目录 live_slot_versus_held_parent_20260923` |
| 以"引用天梯第一"这个序数下判断 | `DECIDED_BOARD_ORDINAL_NOT_REPRODUCIBLE_ON_SEEN_BAND`（此后不得引用） | 我们的出货入口落后公开层约 **1.3 万金币/簇**；对折叠第 2 名 **3 胜 5 负、−937/簇**（937 > 地板）；旧带 −386、新带 −937；对兄弟包只赢 **+13 金币**（地板以下） | `CARD-OSS-LADDER-IMPLEMENTATION-AUDIT-20260925` | `replay_catalog/references/oss-ladder-2026-09-25-{collapsed-all-bands,band6456}.json` | `RESEARCH §4.3（第39卡：天梯仪器复核与按行为折叠重发榜）` |
| 把公布榜第2名与第3名当作两支队 | 判否（**是同一个行为**） | 折叠 13.761；只用可分辨边 13.019，地板以上 **32 胜 0 负**；`98df1455ad92` 与 `d6565929be52` 在 8 簇上终局差**逐簇精确为 0**（字节不同、行为同一） | 同上 | 同上＋`replay_catalog/references/oss-behaviour-dedupe-2026-09-21.json` | `产物 oss-behaviour-dedupe-2026-09-21.json（在 main）` |
| 差额跨对手相加当强度 | 判否（**差额不跨对手可加**；2026-09-28 在同带次 513 簇功效下复判，仍判否并量出大小） | 原读数：`melon` 包输第一名 5,188 却赢折叠第二名 **14,103**。新读数：同带次同 seed 的配对残差 `T1 关阀／基座／nb3 @12260-12772` **−660.0 金币/簇（se 41.2＝16.0 个 se）**、`T2 关阀／基座／v53 @15000-15512` **−406.0（se 63.7）**；普查 973 个三边同带次（≥16 簇）三角形里 **335 个（34.4%）残差 >2 se**，显著残差中位幅度 **3,101 金币/簇**（偶然误标按 2 se 只该 ≈5%） | 同上 ＋ `CARD-EDGE-ADDITIVITY-CHECK-20260928`（只加功效与机制分解，不改判定线） | `.../collapsed-all-bands.json` ＋ `src/agent/experiments/results/edge-additivity-check/{additivity_band_513clusters.json,interaction_term_census.json}` | `RESEARCH §4.3` 与 `§4.41` |
| 500 金币以下的差值拿去分辨 | 等于猜（**地板未下调**） | 实测分辨率地板 **500 金币**：250–500 段跨波段同意率 **53%（等于猜）**，≥500 为 **100%（753 对）**；低于地板但离零 ≥2 se 的 9 对（+330~+356、48W0L、se 41）"有序"这一事实保留、**不可引用于名次** | 同上 | 同上 | `RESEARCH §4.3（第39卡：天梯仪器复核与按行为折叠重发榜）` |
| production 原样进榜能不能打 | 每对 **0 胜 8 负** | 对四个公开行为每对 0 胜 8 负，**−12,059 ~ −14,323/簇** | 同上 | `.../band6456.json` | `RESEARCH §4.3（按本行唯一数字 12,059 定位）` |
| 折叠后重发榜当排名引用 | `INSUFFICIENT_GRAPH_DENSITY_NOT_A_RANKING` | 6 个节点对手数 **< 20%**，最少 16 个 | 同上 | `results/oss_ladder_behaviour_collapse_20260925/decision.json` | `RESEARCH §4.3（第39卡：天梯仪器复核与按行为折叠重发榜）` |
| 认出打赢我们的座位是抄谁 | `DECIDED_NOT_A_COPY_OF_ANYTHING_WE_HOLD` | 零引擎局、0 条注册带：扫 **108 个不同 payload**，100 个载入并答满 719 步，**0 个复现 episode 113645812 seat 1**；最接近 `haideptry/the-2965-master-hybrid-engine` 差 **66 步且第 0 步就不同**；已知答案：我方自己包对我方座位 **0/719**、`v53` 对同座位 212/719、改一行动作的变异 155/719 | `CARD-REPLAY-SEAT-IDENTIFICATION-20260926` | `results/replay_seat_identification_20260926/seat1_against_local_library.json` | `产物目录 replay_seat_identification_20260926` |
| 换作者今天这版字节 | **不是强度动作** | 新旧直接对打 中位 **−258/簇**（0 胜 7 负簇，未过 500 地板）＝量不出增益；终态 `UPDATED_VERSION_OF_SHIPPED` | 同上（第58卡 C） | `results/oss_arrivals_refresh_20260926/captures.json` | `RESEARCH §4.7` |
| 把 A 阶段"干净扫过三考官"当作稳定结论 | 没有复现（**换带次买到的仍然是撤销**） | 同一条 `sovereign vs pipe18` 边：A 阶段 **+1,188（se 394，7/1）过门**，B 阶段新带次只有 **+359（se 290，6/2）＝未分辨** | `CARD-REPLAY-SEAT-IDENTIFICATION-20260926`（同表上一行的卡，同一次运行的另一臂） | `src/agent/experiments/results/oss_arrivals_refresh_20260926/stage_b_edge_statistics.json` ＋ `src/agent/experiments/results/replay_seat_identification_20260926/seat1_against_local_library.json` | `产物目录 oss_arrivals_refresh_20260926` |
| 单带次 500 金币以上的单边证据可以直接用 | **不可用**（必须在第二条带次上重跑） | 8 支对象两两配对＝28 边、448 局、0 错 0 非法；再开第四张单带卡"不该"：把 500 金币增益钉到 2 se 需约 **9 个带次（≈144 簇、每次比较约 4,600 局）**，2,000 金币约需 **2 个带次** | 同上（含第47卡） | `replay_catalog/references/oss-pool-cycle-2026-09-26.json` | `RESEARCH §1` |
| 用 `oss_ladder report` 过门 | 判否 | 它只给均值，门槛要的是逐簇中位＋簇 sd＋SE（7 支两两＝21 条边、336 局、0 报错 0 非法） | `CARD-OSS-ARRIVALS-REFRESH-20260926` | `tools/oss_panel_edge_statistics.py` | `RESEARCH §4.7` |
| 为离群边挪门槛 | 本次不为此挪门槛 | `v45` 对 `v53` 中位 **−3,822 且 8 簇全负**，却因一簇 −27,131 把 sd 顶到 8,542、se 3,020 ⇒ 判"未分辨"。门槛取中位与 2×SE 的交集是保守方向 | `CARD-OSS-ARRIVALS-REFRESH-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../edge_statistics.json` | `RESEARCH §4.7` |
| 把 DAG"无匹配"即判新件 | 判否（"跟谁都不一样"仅指跟这 21 个不一样） | 10 个抓取节点里 1 个匹配、9 个无匹配；**188 个节点只有 21 个带主包哈希、6 个带行为摘要** | `CARD-OSS-ARRIVALS-REFRESH-20260926`（同表上一行的卡，同一次运行的另一臂） | `replay_catalog/references/oss-lineage-dag.json` | `RESEARCH §4.7` |
| ingest 只在本批内按哈希分组去重 | 判否（**从来没有和已上线/已在库比**） | `dedup.main_sha256` 只列 `len>1` 的组；09-21 那批没把 `98df1455ad92`/`d6565929be52` 归组 | `CARD-OSS-ARRIVALS-REFRESH-20260926`（同表上一行的卡，同一次运行的另一臂） | `tools/open_source_lineage_ingest.py` | `RESEARCH §4.7` |
| 按登记表做自家上线查重 | 判否（**对最近三次上线是瞎的**） | `submission_artifacts.json` 里没有 `56506970`／`56506987`／`56575557` 三行（原 29 行最后一条登记到 09-23 的 v15） | `CARD-OSS-ARRIVALS-REFRESH-20260926`（同表上一行的卡，同一次运行的另一臂） | `replay_catalog/submission_artifacts.json` | `RESEARCH §4.7` |
| 把"抽不出 agent"记 0 分 | 不当 0 分（记为"没解出东西"） | 10 次抓取里 4 次能解出可加载的 `agent`；其余 6 次是 `no_agent_extracted`／`no_single_notebook` | `CARD-OSS-ARRIVALS-REFRESH-20260926`（同表上一行的卡，同一次运行的另一臂） | `.../captures.json` | `RESEARCH §4.7` |
| 把在槽包换成别的在库强包（v15／nb1／v53） | 见第二节；16 簇两带合并后全部判负 | 边"在槽件 − v15"＝均值 **+11,475**、中位 **+12,368**（两带 +13,804/+9,146）；"在槽件 − nb1"＝均值 **−4,506**、**中位 −1,098**（尾巴撑起 4.1 倍）；"在槽件 − v53"＝均值 −4,427、中位 −1,594（**两带合并后从未判定变判负**）；`nb1 − v15`＝−614、se 315 ⇒ **未判定** | 同上（第58卡 C/夜间卡） | `pooled_two_band.json` | `RESEARCH §4.7` |
| 按剩余储备分级关部件来省时间 | `DECIDED_NOTHING_TO_DROP` | 入口稳定回合工作 **0.045 ms**（中位重复），除首回合外没有回合超 **0.26 ms** ⇒ 分级表无可关对象 | `CARD-OVERAGE-AWARE-DEGRADE-20260921` | — | `RESEARCH §6` |
| 关掉首次磁带解析省时 | 判否（不可关） | 5.1 MB 磁带解析在 `main.py:196` 首次调用、**42.6 ms、一次性**，它就是策略本身 | `CARD-OVERAGE-AWARE-DEGRADE-20260921`（同表上一行的卡，同一次运行的另一臂） | — | `RESEARCH §6` |
| 补坏输入的兜底漏洞 | 判否（无洞可补） | 坏 `actions.json`、缺 `town` 块、缺 `remainingOverageTime`、空观测、负储备五种输入都返回 schema 合法动作，**800 次强制调用逐条验证** | `CARD-OVERAGE-AWARE-DEGRADE-20260921`（同表上一行的卡，同一次运行的另一臂） | `fallback_probe.json` | `RESEARCH §6` |
| 用日 20 可见标量预测关阀输簇再条件开阀 | `NO_FEATURE_SEPARATES`（不造切换字节） | 513 簇、1,026 局、0 现金错配、0 缺快照；选择 256／确认 257；九特征确认半 BA 全 < 0.60（最近 **`money_gap` 0.593**；`glut_count`／`opp_quads`／`opp_animals`＝`INERT`） | 路线 §4.37（无卡号；sprint 简报） | `results/valve-off-examiners/valve_state_judge_v53.json` | `RESEARCH §4.37` |

| 第 34 名公开作者的 5 份可加载字节，整包换 | `DECIDED_TOP_PUBLISHING_AUTHOR_BYTES_LOSE_TO_ALL_CONTROLS` | 带次 `16000-16031`、576 局、0 error／0 非法。15 条边**全部判负**（每簇中位，负＝该公开字节输）：对基座 `80b97ae30c0f` −2,660…−8,325、对在槽 v53 本体 `20fe549dd457` −2,919…−8,280、对在槽关阀 `75fa1c89dde4` −2,820…−6,863，se 408-1,368、逐簇 0/16 或 1/15；同字节自检臂逐簇**精确 0.0** | `CARD-TOP-PUBLIC-CODE-SCREEN-20260928` | `src/agent/experiments/results/top-public-code-screen/`（`decision.json`／`edge_statistics_band16000.json`／`hash_join_rank500.json`） | `产物目录 top-public-code-screen` |
| 第 1–500 名公开作者里"内容哈希判明确实没握"的 18 份自足字节，整包换 | `DECIDED_UNHELD_TOP_AUTHOR_PAYLOADS_NOT_STRONGER` | 带次 `16102-16117`、576 局、0 error／0 非法。18 条边对在槽关阀：17 条判负（我方领先 864…158,021 每簇中位、se 171-6,343、逐簇 16/0 一致），1 条未分辨（`8045c8872406` 我方仅领先 265.0、se 170.8、10/6）。改正入口规则后在带次 `16200-16215` 重打那条边：我方领先 131.5（se 131.0、11/5）仍未分辨 | `CARD-UNHELD-AGENT-PAYLOAD-SCREEN-20260928` | `src/agent/experiments/results/unheld-agent-payload-screen/` | `RESEARCH §4.39` |
| 天梯按 `module.agent` 取被测算的函数 | 仪器缺陷，本轮已修（判负方向一条没改） | 18 份里只有 `arsgorynich/order-book-v3`（`8045c8872406`）真入口不是 `agent` 而是 `orderbook_response_agent`；其余 17 份在两个座位上按两种规则逐局现金**逐位相同**，自检臂修后仍读精确 0.0。Kaggle 按位置取最后一个 callable（SUB-001） | `CARD-UNHELD-AGENT-PAYLOAD-SCREEN-20260928` | `.../entry_fixed_rerun_band16200.json` ＋ `tests/t0_contract/test_oss_ladder_entry.py` | `RESEARCH §4.39` |
| 带旁挂文件的公开目录包（整包换，不改它一个常数） | `DECIDED_SIDECAR_PACKAGES_NOT_STRONGER_TEN_NOT_MEASURABLE` | 5 份能跑的对在槽关阀 `75fa1c89dde4`（每簇中位，正＝我方赢，带次 `16302-16317`、160 局、0 error／0 非法）：`yhay81/shop-router-0908` **+9,132.5**（se 2,508.5、16/0）、`aurax7/shop-router-reactive-v2`（第 34 名作者唯一没入的那版）**+7,884.5**（se 2,523.7、16/0）、`yhay81/shop-router-0909`（与我们现役入口同名）**+7,601.0**（se 2,512.2、16/0）；另两份 368 名的 `dmitriigluzdov` 是 **+428.5**（se 207.1、13/16）与 **−46.5**（se 128.0、6/10）＝未分辨（在 500 地板下，既没赢也不等于我们，不追加带次赌它）。**没有一条边是外部包赢** | `CARD-SIDECAR-PACKAGE-INTAKE-20260928` | `src/agent/experiments/results/sidecar-package-intake/` | `RESEARCH §4.40` |
| 抽取器把 notebook 声明的相对路径**压平成文件名** | 仪器缺陷，成因钉死、本轮**故意未修** | `tools/opponent_shelf.py:482` 用 `Path(match.group(1)).name` 落盘 ⇒ `blacklions` 十个目录包里 `main.py` 要的 `kaggriculture.agents.scenario_agent` 变成顶层 `scenario_agent.py`，交付探 44 条错误行里 **40 条 `ModuleNotFoundError: No module named 'kaggriculture'`**。该改的是"每个作者的归档根怎么摆"（他 `manifest.json` 写 `source: src/kaggriculture`＝公开的是源码树不是归档根），这是共享仪器的设计选择，不在一张卡里半改。**随行一条未修的潜在静默错误**：不同目录里的同名文件在压平时互相覆盖，一个公开包可以在我们库里少一个模块而不报任何错。另 1 份 `dmitriigluzdov/two-coins-one-sheep` 是**作者自己没公开 `actions.json`**（4 条 `FileNotFoundError`），不是我们入库的问题 | `CARD-SIDECAR-PACKAGE-INTAKE-20260928` | `.../delivery_probe_summary.json` | `RESEARCH §4.40` |

## 五、证据治理（禁引、撤回、口径）——这些不是实验结论，但违反它们会产出假结论

| 条目 | 状态 | 依据（原文数字） | `RESEARCH §6` |
|---|---|---|---|
| 把"本地池胜率"当成包的属性 | **禁作排序读数**（我们与外部各自独立量到它会排反） | 外部：15 个对手的池里 **9 个恰好 0.0%、3 个恰好 100.0%** ⇒ 一个"总胜率"基本是**池构成的读数**；其作者自己的 v9 本地自打比 v8 高 **8 个百分点**，榜上**反而落后**。我方：两个在槽包配对差 **8 金币/簇** 而榜分差 **311**（第52卡）；同一分钟窗两包 held 胜率 **0.725 与 0.300**（09-25 面板）；09-28 面板四包 held 0.338-0.575 而榜分 1452.9-1923.0 互不排序 ⇒ **胜率是相对分布量，报它必须同时报对手池与捕获时刻** | `RESEARCH §6` |
| 同种子双臂的胜率比较用 Wilson／两比例 | **口径缺陷，2026-09-28 已补为并列报告项**（判据未动，不是撤回旧读数） | 设计是**两臂同种子、镜像双座、对同一考官** ⇒ 该用的检验是 **McNemar 的 discordant pairs**；`tools/winrate_gate.py` 一直只对簇数取 Wilson 区间（把配对当独立抽样）。外部给出偏差不固定方向的两例：一个比较非配对读 **+1.49** 对配对读 **+2.89**（低估），另一个非配对 **z=2.69** 而配对后效应**消失**（高估）。补法见 `tests/t0_contract/test_winrate_gate_policy.py` 的手算已知答案测与 `docs/TESTING.md` 对应条目；**历史判定仍按原判据读，新字段只并列上报** | `RESEARCH §6` |
| "25 个候选里 20 个买不起地" | **禁引**（那道检查从未具有定价能力） | 价目缺 `PLANT`(239 次)/`BUILD_PASTURE`(14)/`BUILD_COOP`(5)，未知动词记 **999,999** 金币；跑在父包未改磁带上第 3 步报 **−998,109**、终局 **−250,159,857**，而引擎里同一串动作全程不为负、终局 **84,958–113,954** | `RESEARCH §6` |
| 单带 8 簇的**数值** | **只有符号可引用**，数值不可引用；且槽位矩阵那张表列名写"中位"、里面的数其实是**均值** | 同一批边在两带合并后从"未判定"变"判负"（v53 边），或从过门变未分辨（sovereign 边） | `RESEARCH §6` |
| 按"标签晚一行"的下标做逐件归因 | **方法撤回并修好**；未先对回"该回合看到的棋盘"的按步归因一律不可引用（每天最后一拍会被记到次日） | 按原假设下标复算：单季 3,289 件里**错掉 2,030 件**；对齐后 25 局 **17,969 个 (回合·件) 全部命中**、第三方 22 局 19,193 个也 0 个不对；81,668 件里 78,658 命中、3,010 差一格（引擎 lockstep 固有）、**0 件无法解释** | `RESEARCH §6` |
| 把线上 held 胜率的**行序**当强弱排序 | **不可引用**（面板现在把判定随行给出） | 40 场窗口的 2se ≈ **0.22** 个胜率：六支包 held 从 0.625 排到 0.275，而榜首与第五名只差 **0.175 < 0.22** ⇒ 前五支两两 `undifferentiated`，只有 v53 那份（0.275）与榜首可分；同时对手池中位现金 **88,360–100,346**（se 3,893–4,929）两两 `comparable` ⇒ 排不开是**场次**造成的、不是池子造成的（要分辨 0.10 的差需每支约 200 场）。**同一快照只换窗口长度行序就重排**：`--held-window` 从 40 改成"该支全部公开局"后 `56682503` 从第 2（0.550）掉到第 4（0.561）、`56632891` 从第 3 升到第 2（0.643），且六支的全记录读数一律高于其最后 40 场 **+0.011…+0.210** ⇒ 行序是窗口长度的函数，宽窗口只是把早期被抬高的局算进来 | `RESEARCH §4.64-4.65` |
| 用公开榜分数差归因机制 | 未判定：有噪声地板且**不存在金币→分数的换算公式** | 同一 sha 的两份提交实测 **2857 对 2786**（捕获 2026-09-21）⇒ 噪声下限约 **90 分** | `RESEARCH §6` |
| BT 高分＝高胜率 | 否证：把 0.2% 级效应交给公开榜读，会被噪声吃掉 | pipe18 榜分 **2533.1** 而逐局胜率 **0.4861**（180 局）；`56575557` 榜分 **1438.9** 而 held 胜率 **0.725**（40 场） | `RESEARCH §6` |
| 跨时刻读数相减比强弱 | 不可比；同刻 cohort 是唯一可信比较 | 2.45 小时内只有 in-slot 两包动：+10 局 −12.5 分（held 0.325→0.275）、+8 局 −14.5 分（0.225→0.2375）；**其余 43 个包一分未动** | `RESEARCH §6` |
| 终身/早期胜率当强度 | 偏差已知：新包头几小时被打得容易 | 我方 6 包每个包第一段胜率 **0.77–0.95**、最后一段 **0.28–0.71**，中位差同步塌到 ≈0 | `RESEARCH §6` |
| "更早的 V53/V50 可恢复" | **09-26 的理由撤回**：这两行其实四件齐全、可校验 ⇒ 该轴现在由**测量到的强度**关闭，不是由"字节不在了"关闭 | 09-30 普查（注册表 `37195ca` 共 36 行）：**23 行可校验**（含 `ART-OSS-V53-OPENING-SIGNATURE-20260921`、`ART-OSS-V50-EARLY-YARN-20260920`）、13 行缺 `package_sha256`（**7 行只差这一项**、6 行连档案都没了）、0 行卡在 canonical／指纹文法／档案上；36 行里 `restore_eligible: true` ＝ **0** 且 incumbent 未指名 ⇒ 上闩前任何 restore 都不过 guard；而 v9-3 对 v53 那条边是 **+1,214/簇（513 簇，过门）** ⇒ 换它是放一支量出来更弱的字节 | `RESEARCH §4.72` |
| 称"历史提交全是开源挑出的" | 不准确 | 自研 `h5`（`56277621`）曾实际上线，对 `V45` H2H **0W/16L** | `RESEARCH §6` |
| "移植臂与基座逐位相同 ⇒ 机制天花板" | **收回**：机械成因（`graft()` 只把块追加到文件末尾、不改调用点） | 零引擎局 | `RESEARCH §6` |
| `DECIDED_CHASSIS_NOT_STATE_REPRESENTABLE` 的字面措辞 | 已被该卡自己的 P1 否证；真实陈述是"**状态可表示，但给定预算的编码器不可压缩**" | 查表 0.9997、学生 0.3054、74,844 参数学生 0.7436 | `RESEARCH §6` |
| "四次复现一致" | 撤回为"**一致的只有符号**" | +3,482/+3,166/+4,938/+4,818；单带 sd **754**、极差 **2,149**、六带合并 SE 308 | `RESEARCH §6` |
| 冒烟 seed 写进正式带 | 仪器污染（已修流程） | seed 7000 混进正式带，一度把 yhay81/pilkwang 读成 **9 簇** | `RESEARCH §6` |
| 峰值内存读成 `unknown` | 作废并修好（**仪器错，不是数据缺**）：`GetCurrentProcess` 未声明 `restype=HANDLE` | **2,688 格**全部记成 unknown；修好后 4 worker 下 max 174.4 MB／中位 154.7 MB | `RESEARCH §6` |
| 预算超支要如实报 | 已如实报 | 实际 **3,005 局** 对注册"约 2,984"（超 21 局＝0.7%）；192 局特征捕获未被注册预算列到；叠加件接线证明跑了三次（73 局，对约 40 的额度） | `RESEARCH §6` |
| 外部自报名次/收益 | 不可引用为收益，只能当假设来源 | 外部自报 **103/128、+23,441、CVaR −8,854**；`kaitofukami` 自报"8 负转胜、0 胜转负"＝`UNVERIFIED_CLAIM`、零引擎局；"TOP 大多用 RL"**不是本仓已验证的群体统计** | `RESEARCH §6` |
| 打赢旧包（King/Tschinkel/0909）当上传依据 | 不足以支持当前上传，只作旧机制回归 | 零引擎局 | `RESEARCH §6` |
| 论坛自述训练法当证据 | 不是复现，也不是 TOP 方法占比 | 作者自述 BC warm-up＋宏层 PPO＋终局胜负奖励，均未建证 | `RESEARCH §6` |
| 引"只有 nb1 赢在槽件" | 作废（两带合并后 v53 也判负，且 nb1 那条由尾巴撑起） | 中位 −1,098 而均值 −4,506（4.1 倍） | `RESEARCH §6` |
| "与预算基线相差 40 倍"这条旧读数 | **判否（就地撤回）** | 真因是两把仪器测的不是同一个 agent（预算支那条集成线的根 `main.py` 是 **38 行 legacy 包装器**）；同字节互指后部署件读作 **0.030–0.045 ms** 中位，仍未归因的只有该仪器在固定步 226/443 的尖峰 | `RESEARCH §6` |

| "**公开件已经扫全了**"这句话 | 禁引（口径本身不成立，除非同时给三份集合的数） | 现测（2026-09-28T18:57Z–19:01Z）：`--search kaggriculture` 与 `--competition kaggriculture` **互不包含**（690 对 608；`hosen42/kaggriculture-m4a-metav4-sr18-2690-1` 只在标签那份、`--search` 那份多出的 85 条里含别项竞赛的件）；且按词那份**页宽都不稳**（页宽 20 得 665、页宽 100 得 690，两种都"到了空页"）。"我们握不握这份代码"按 kernel slug 猜也一样错：普查对 `aurax7` 六个 kernel 给了六个 `false`，而其中五份按内容哈希早在 2026-09-24 13:55 就在载荷库 | 第 68 卡支线 | 现跑 `.venv/Scripts/python.exe tools/held_kernel_hash_join.py --census <件> --max-rank 500 --out <新件>`；本轮那两份在 `src/agent/experiments/results/top-public-code-screen/`（见上表第五节该行）与 `RESEARCH §4.39` 的 `src/agent/experiments/results/unheld-agent-payload-screen/` ＋ `src/agent/experiments/results/sidecar-package-intake/` ＋ `src/agent/experiments/results/aurax7-v7-direct-edge/` | `产物目录 unheld-agent-payload-screen` |

## 六、口径冲突（引用前先解，别把不可比的数当同一道门）

1. **资助线的单位不一致**：同一个 "+2,000" 在索引里出现过 **每局**、**每簇**、**每季** 三种写法；
   `docs/RESEARCH.md` §4.0 那句 "22,413 金币/季＝资金线的 11 倍" 用的就是每季。⇒ 本表照原文抄、不做换算；
   要引用就先统一到"同种子双座位**簇**"这一档，换算表不存在。
2. **单带次的数值既被拿去判负又被禁止引用**：`docs/RESEARCH.md` §4.11 那三行夜间到货用单带 8 簇的均值与
   SE 下了"判负"，后来同一条线又被修正为"单带只读符号"。⇒ 那三行只支持符号，四千元级的量不可当效应量引用。
3. **第58卡内部顶牛**：`docs/RESEARCH.md` §4.7 称"池里已测得最强的公开件不再是 v53，后续必测边要加
   `9352d53d4a37`"，§4.8 又称同一件"7 边 1 胜 0 负 **6 未分辨**"。先判池内最强、后判未分辨 ⇒
   以 §4.8 为准，§4.7 那句按"符号证据"读。
4. **第38卡的两处自相矛盾**：`docs/RESEARCH.md` §1 一处称城镇抽取普查"已收口"、另一处称产量结构"需要那台
   还没合线的逐金币记账器"；而该记账器 `tools/market_cash_recorder.py` 现在已在 main 上，普查判定本身在 §4.2。
   ⇒ 以 §4.2 与 `tools/` 现状为准；早期那两句是被后续改写覆盖的旧稿，冲突事实以本条为准。
5. **注册预算与预注册文本冲突**：`docs/RESEARCH.md` §4.0 里同一预注册的 `compute_budget` 写"不跑训练"，而
   P2 的读数三按定义即训练；§3 另记第28卡存在"下界 >0"与"均值 +2,000"两种资助口径，至今未解。

## 七、"未判定／问不出问题"——别把这些当关闭

| 条目 | 状态 | 缺口 | `RESEARCH §6` |
|---|---|---|---|
| 净买入／产能扩张类 | **仪器不适用**，从未判负 | 固定对手动作流的反事实重放不能诚实定价"改变世界状态"的臂 ⇒ 只能上活对手配对门；`harvest_animal_on_pass` −59/局、`care_on_pass` 精确 0 是这条限制的旁证 | `RESEARCH §6` |
| 建造这条线 | **一局引擎都没跑过** | 番茄产线（对方 2 株、那季卖 80 件番茄、每件 193 金币＝**15,443 金币**）与小麦件数每季约少 **100 件**；`CARD-PRODUCTION-VOLUME-CONSTRUCTION` 收口时未测这条产线 | `RESEARCH §4.12` |
| 双方农场结构差 | 普查**有效**，未被否证 | 163 对 158 小麦、31 对 36 胡萝卜、33 对 33 草莓、12 对 12 甜瓜、雇 265 对 275 手、都买 7 牛 8 羊 2 鹅，**唯一结构差是番茄** | `RESEARCH §4.12` |
| 放宽 v53 内置番茄守卫（价格门＋商店门） | `DECIDED_TOMATO_GATE_LOOSENING_NEGATIVE`（**判负，轴关闭**） | 守卫插桩 4 局：`_v219_qualifies` 只被调用 **4 次（每局 1 次）**、**0 次通过**；拦截构成＝番茄价格门 **3**、商店门 **1**，现金/象限/持有门均 0。仅去价格门 ⇒ 番茄动作仍 **0**、终局现金**逐位不变**；再放宽商店门 3→1 ⇒ 番茄动作 **82 次**（PLANT 30／SELL 22／PLACE 27／BUY_SEED 3），但 4 局里 3 局变差：**−857→−4,506、−210→−4,730、+4,758→+3,755**，1 局不变 ⇒ 番茄占地占工挤掉更高价值作物。**横截面「顶级选手种番茄」再次 0/N；原作者把守卫设严是有意的，不是遗漏** | 无卡号（2026-09-28 sprint 简报） | `.scratch/tomato_trigger_census.py`、`tomato_gate_probe.py` | `RESEARCH §4.12` |
| 把最后一天的量前挪到日 25–28 低谷 | **这一形状仍未测**；只是首次零局上界作废 | 要做须逐件数成交，工具已合线，达不到千金币级就不开卡 | `RESEARCH §4.12` |
| 其余三层跨底盘移植 | 未判定（无候选臂） | 在场矩阵 0 局；那 5 组缺口都是 `_e346_funded` | `RESEARCH §4.12` |
| 到货件 vs 在槽件 `56575557` | 未判定 | −2,638、se 4,856、3/8 | `RESEARCH §4.12` |
| `nb1 − v15` 定序 | 未判定 | −614、se 315（过 500 线但不到 2×SE） | `RESEARCH §4.12` |
| 换 pipe18 底盘挂自家模块 | 判"挂不上"，但**模块臂未组装** ⇒ 该轴实际未判定 | `G0_entry.json` 给了 verdict，main 上预注册仍是 `PLAN_READY` | `RESEARCH §4.12` |
| 预算尖峰 | **未归因** | 固定步 226/443 的 **82–107 ms** 尖峰；同字节仪器上看不到 ⇒ 不属入口成本 | `RESEARCH §4.12` |
| 第42卡那类"件数为目标"的多因子有界枚举 | 无法确认或否证 | 13,328 局按现金排序，行里只有聚合 `d_sold`；要先补逐产品记账与按分量筛选的枚举器 | `RESEARCH §4.0` |
| `sovereign` 是否全池第一 | 未判定 | 没测 melon／population-v15／我们自己出货的线 | `RESEARCH §4.12` |
| 扩大"对手指纹→整条 719 步计划"这张表（`_V93_ROUTE_BY_RIVAL`） | `STOPPED_AT_KEY_HAS_NO_RESOLVING_POWER` | 91 个缓存局（自家互打那局剔除）：现成条目 `(229.0, 9989)` **命中 0/91**；16 个不同 step-2 指纹里 **68/91 是同一个 `(1042.0, 9989)`**，粗化后最大簇 78 局＝"所有人"而非一个对手；该簇我方 W31/L28/D19（份额 0.525）与全体 91 局 W40/L32/D19（0.556，Wilson95 [0.441,0.665]）同量级 ⇒ 键在决策时刻无鉴别力。**关的是特征，不是"按对手换计划"这个想法**；YARN 季占 23/91＝25.3%，分支前提本身有场合 | `§4.86` | `src/agent/experiments/results/rival-fingerprint-census/` | `RESEARCH §4.86` |
| 从公开可观测里**认出对手**再换计划（前 144 拍动作签名做身份检索） | `STOPPED_AT_SIGNATURE_NOT_PERSON_SPECIFIC` | 91 个缓存局（剔自家互打 1 局）：检索@1 **0/91**，因为 **5 组逐字节相同的签名覆盖 68/91 局**（对手的开场就是同一条带子），且样本里 **89 个不同对手名/91 局**、只有 2 人出现 ≥2 次 ⇒ 按第 6 条无重复个体，对手层机制结论无从建立；已知答案对照：自比余弦 1.000000，上一版探针把动作 dict 当 list 读曾静默产出 91 个空签名，已被对照抓出 | `§4.87` | `src/agent/experiments/results/rival-fingerprint-census/` | `RESEARCH §4.87` |
| 市场订单槽位紧凑化（删掉不可能成交的卖单以腾出 10 槽） | `STOPPED_AT_NO_EXTRA_SELLABLE_VOLUME` | 到货件与 v9-3 同种子互换双座 16 局：被拒卖单 **71.5 对 81.0 次/局**、卖单尝试 3,305.2 对 3,299.0、逐件成交量差 <1%；"想卖却没卖"的上界＝死货上界 552 局中位 **0**／均值 **64**／最大 2,871 金币/局 ⇒ 紧凑化多卖不出任何一件货。第 8 条第三问现算时我先用「签发件数 − 成交件数」得中位 100,320/局，是**每步重贴同一张卖单**造成的重复计数，已撤回 | CARD-OSS-POSTFREEZE-ARRIVALS-20260930 | `.scratch/arrival_vs_v93_divergence.json` | `RESEARCH §4.93` |

## 八、只在未合并分支上的判定与仪器（main 上看不见，引用前先决定"合入还是放弃"）

**判负行共 21 行只在未合并分支上**（第一至四节）。2026-09-27 已把七支卡片分支合进 main
（`fertilizer-spend-versus-sell`、`herd-stocking-plan`、`sell-order-backlog`、`nb-gap-attribution`、
`online-loss-replay-scale`、`premium-glut-cliff`、`intake-fail-closed-indexes`），
所以有 15 行的证据现在能按 `git ls-files` 查到；其余仍按分支算。
本节的"分支"判定用 `git ls-files` 逐行核过，不是按卡片标题猜的。

**上面按"行"数，卡片级的账要按"卡"数，两者不可混**：现查
`python tools/decided_card_landing_audit.py --integration main --include all` 给的是
**已判定卡 155 张，其中 110 张的预注册与产物都在 main、45 张不在**；
`python tools/unlanded_evidence_index.py` 再把那 45 张逐条写成可取回的命令
（产物 `replay_catalog/references/unlanded-evidence-index.json`，每条给 `git show <ref>:<path>`），
实测**这 45 张里 0 张的产物在任何 ref 上都找不到**——也就是说结论没有丢，只是没进主线。
所以接手方的正确动作不是重做实验，而是：先按本文件第一节到第四节查这条轴判没判过，
要用到逐臂原始数字时按索引 `git show` 取回，取回后再决定值不值得合进 main。此外这一轮实测出：

- **可复用仪器只在分支上**（每条注明能用 `git show <分支>:<路径>` 取到的分支；这份清单由
  `tools/handover_pointer_check.py` 逐条核过，它把"只存在于别的 ref"单独成一类）：
  `tools/market_absorption_census.py`（分支 `exp/win/fastsim-item-revenue-instrument`；闭合
  `final_inventory − I0 = sold − town − bought − sold_at_the_floor`，带 9 条契约测试与"地板项缺失即拒收"守卫）、
  `tools/closed_channel_check.py`（`exp/win/oss-season-purchase-discipline`；开卡前查某通道是否已被任一支预注册关掉；
  缺它时曾有 **384 场引擎局** 花在 2026-09-19 已判 22 金币/局的回道上）、
  `tools/real_interaction_g0.py` 与 `tools/real_interaction_g1.py`（`exp/win/real-interaction-rl`；RL 卡的吞吐读数
  **6.34 秒/局、1,096.7 局/小时** 由此产生）、`tools/strategy_module_compose.py` 与
  `tools/strategy_module_screen.py`（`exp/win/oss-compose-purchase-control`）、
  `tools/point_unit_promotion_rerun.py`（`exp/win/point-unit-promotion-rerun`）、
  `tools/shed_discard_ceiling.py`（`exp/win/shed-discard-ceiling`）、
  `tools/_selector_gain.py`（`archive/win/20260926-competing-entries`）。
- **本轮已合进 main、以前记为"只在分支上"的四件**（09-27 早上的七支合并带进来的，引用前别再按分支找）：
  `tools/recorded_episode_ledger.py`（把逐单位现金记账器指向公开录像并强制逐金币复现——第56/57/60卡的入口）、
  `src/agent/experiments/results/premium_glut_cliff_20260927/window_ceiling.py`（在引擎 commit 内部读库存，
  无需排期模型即可给每件货定基准价，第61卡全部上界由它产生）、
  `src/agent/experiments/results/fertilizer_spend_versus_sell_20260927/bound_cycle_cap.py` 与
  `src/agent/experiments/results/fertilizer_spend_versus_sell_20260927/fertilizer_rule.py`、
  `src/agent/experiments/results/herd_stocking_plan_20260927/replay_arm_strictly.py`
  （去掉 all-PASS 吞异常后再放录像，防"坏臂读成便宜季"——正文记为**同一隐患第四次复发**）。
  订正两处旧路径：该目录实名是 `fertilizer_spend_versus_sell_20260927`（本文件曾写 `..._vs_sell_...`），
  `replay_arm_strictly.py` 住在 `herd_stocking_plan_20260927`（曾写 `nb_gap_attribution_20260927`）。
- 18 个分支上找不到该卡自己的 `decision.json`（判决写在 `prereg` 的 `status`、或 `results/*.md`、或别处）。
  ⇒ **别把"没有 decision.json"读成"这张卡没结论"**；`tools/replay_catalog.py` 类清点会因此漏判。
