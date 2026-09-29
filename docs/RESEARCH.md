# Kaggriculture Research Portfolio

> Owner：当前研究状态与组合决策的唯一索引。本页最后一次改动时刻现查 `git log -1 --format=%cI -- docs/RESEARCH.md`。
> 完整旧卡按路线保存在 [EXPERIMENT_HISTORY](EXPERIMENT_HISTORY.md)；旧状态不构成当前授权。

## 1. 当前状态

**当前组合（2026-09-28T22:49Z，第24卡收口；上一段 20:56Z 的外部代码筛查结论仍成立，本段取代其"下一步"与所有强弱表述）**：
两张本地决策表用的边**被证明不可相加**，并且其中一条"过门"边是**仪器错入口**造出来的：
- **不可加（§4.41）**：同一带次、同一批 513 个 seed 的配对残差 `关阀／基座／nb3`＝**−660.0±41.2（16 个 se）**、
  `关阀／基座／v53`＝**−299.0±41.4（7.2 个 se）**；普查 **973 个三边同带次三角形里 335 个（34.4%）残差 >2 se**，
  显著残差中位 **3,101 金币/簇**。机制分解（恒等式逐簇精确成立）显示最大项是 **nb3 自己碰关阀比碰基座少赚 673（se 37.6）**
  ⇒ **金币差额量的是同池竞争的生态位，不是内在强弱**。
  ⇒ **禁止再用两条边推第三条边**；§4.38／§4.39 里两处跨配对拼接已就地撤回。
  带次本身：**带内对半切只差 0.35-0.7 个 se，跨带次差到 3.25 个 se** ⇒ **`>500` 地板与 `+700` 资助线只允许用在 ≥64 簇的边上**。
- **错入口（§4.41 追加判定）**：天梯旧版按名字取 `module.agent`，Kaggle 跑的是**最后一个可调用体**。
  18 份载荷里只有 3 份不同：v53＝`_e363_agent`（**另一套逻辑**）、population·v15＝`v15_submission_entry`
  （**委托壳，两局逐位相同 ⇒ 相关边不撤回**）。用正确入口同种子重打 2,052 局（0 error／0 非法）：
  关阀−v53 **+966→+886（se 49.0，仍过门）**；**nb3−v53 +664→+255（se 78.1，位移 −210±58.7＝3.6 个 se）⇒ 不再过门**。
  ⇒ **`nb3` 的"过门"条数由五条降为四条**（population·v15／pipe18／melon 薄底盘／在槽那支），
  且今后**含 v53 的边只能用 22:4xZ 之后重打的行**，不得与旧行混在同一三角形里。
- **线上这一路（捕获 2026-09-28T21:43:54Z，四支持包 516 场公开局）**：自家末拍现金
  **nb3 110,434（n=84）** > v53 101,356 ≈ 关阀 99,195 ≈ 基座 99,028，nb3 对另外三支 **+9,078…+11,406**
  （Welch p=0.018/0.006/0.0001，两个对手层内同向），另外三支两两不可分（p 0.45-0.96）；
  终身胜率 nb3 0.643／关阀 0.625／v53 0.565／基座 0.405。
  ⇒ **基座在局内与关阀打平（−17／−78）而线上 291 局只有 0.405**，两套证据方向相反且都是真的，
  因为局内互打是生态位、终评 BT 打的是全场。**这是组合层面的事实，不是又一条待量的边。**
- **榜面现实（捕获 21:25:51Z）**：队分 **1614.9／第 2237 名**（10,138 队），第 1 名 3039.6；
  本地 1,024 局索引 join 榜面给出现算标尺：**rank 1-10 中位末拍现金 106,221、rank 1001-5000 98,022、我方 97,854**
  ⇒ **登顶需要的量级是一季 +8,000 金币**，而内部资助线是 +700/簇、最大的可引直读边是 +966。
  截止 **2026-09-30 23:59 UTC**（现算剩余 **50.6 h**）。这条标尺目前是未登记的规划读数，要当结论用须另开 DIAGNOSTIC 卡。
- **下一步（制度的三选一）**：**`STOP_AND_REPORT` ＋ 请求操作者重排组合**。
  09-29 05:3xZ／05:5xZ 又交了两张 DIAGNOSTIC（§4.49 BUYDIP 同拍收回＝真缺陷但不是损失来源；
  §4.50 自家局按对手名次分桶＝奖牌区 0.302 且中位只差 −299），**两张都没有候选资格**，
  所以制度上第三张只能是 `PRODUCTION_CANDIDATE`／本条报告／重排请求，而**手上没有任何一条过门的边能凑成候选**。
  仍开着的两件事都归操作者：
  ①**"自家现金水平当选择统计量"那张卡**——nb3 102,216（se 253，n=8,592，7 个考官）＞关阀 97,807／基座 97,041／
    v53 96,340，4 份接管复合格读到 104,474…105,021（se 1,588-3,114，n=64-192，只覆盖 2-6 个考官）
    ⇒ 比 nb3 高 +2,258…+2,805 但只差 0.7-1.8 个 se 且对手覆盖不平衡 ⇒ **是线索不是结果**，批准与否归你；
  ②**§4.50 文末两条**：要不要让观测器自家下载配额指向"在槽两支＋最近两天"（只下载、不动引擎，
    用来补"现役两支的奖牌区胜率"这条空缺），以及要不要把 §1 那条未登记的现金标尺正式并进 §4.50 报结论。
  我这边不重开任何 `CLOSED_AXES.md` 已关的轴，也不给"再扫一批公开件"排期（§4.48 已在平台真入口上判负）。
现查在槽两支（**2026-09-29T06:04:17Z 面板**，`replay_catalog/references/live_slot_strength_panel_2026-09-29T060414Z.json`，
前一次同批读数 `..._2026-09-29T060107Z.json`；本段**取代** 04:26:53Z 那一段的"槽里是哪两支／强弱／剩余窗口／名次"，
旧段的本地边与窗口敏感性分析仍成立）：

- **`56662072` 满 2 小时了，但仍不够 40 场 ⇒ 依旧不能判好坏**：06:04:17Z 现读 **16 场公开局**（＋1 场验证局），
  13 胜 1 平 2 负、胜率 0.844、中位胜差 **+7,708**、均值 +18,170；**前 8 场 8 胜、后 8 场 5 胜 1 平 2 负**
  （`first_half`/`second_half` 是快照自己算的），两场败局号 **115106761、115093583**。
  攒局速率 ≈8 场/时 ⇒ **到 40 场大约还要 3 小时（≈09:00Z）**；按 09-25 那条包龄规律，
  这个速率之后还会掉，所以**别指望它很快进面板**。
  这两场败局是**唯一已知的、可下的现役包败局** ⇒ 操作者要的"看最新回放"里，最该下的就是这两场。
  **体积现算**：观测器索引里 1,069 个回放文件合计 35,717,823,139 字节 ⇒ **每条解压后 ≈33.4 MB**
  （缓存目录 7.99 GB 是压缩存放的体积，别拿 7.99/1412 当一条回放的大小；我上一条写法就是这么算错的，已改）。
  其中 **`115093583` 已在缓存里**：对手 `Nadeem Kilani`（05:39:58Z 榜面第 **2707**，比我们 2090 低），
  终局 **159,959 对 158,507 ⇒ 输 1,452 金币**，两侧状态都是 DONE ⇒ **榜面低于我们的一支，靠 1,452 金币赢走了这一场**；
  按 §4.50 的翻场表，+700 翻不了它（需要 +1,453），+1,400 也差一点 ⇒ **它落在"必须两季叠加才够"的那一档，
  而不是资助线单季能覆盖的那一档**。对手名次是 05:39:58Z 现读，不是比赛当时的名次。
  另一场 `115106761` 未缓存（下它＝一次 33 MB 下载，磁盘剩 71.3 GB）。
- **同刻其余三支的现读**（同一面板文件，逐字段）：
  `56642868` 关阀 **82 场、现握 0.550（se 0.079）、终身 0.598、中位差 +142、榜分 1607.2、5.8 场/时、窗口对窗口 level、仍在打**；
  `56632891` nb3 **84 场、0.525（se 0.079）、终身 0.643、中位差 +248、榜分 1726.5、窗口对窗口 level、已停**（不占槽）；
  `56646184` v53 **80 场、0.400（se 0.077）、终身 0.537、中位差 −188、榜分 1501.7、窗口对窗口 declining、仍在打**。
  ⇒ **在槽两支里唯一攒够局的那支（v53）是这三支里最弱且方向朝下的**；
  这与 §1 上一段、与 §4.50 的桶级读数是同一件事的两个面。
- **榜面与时间（现查，不心算）**：05:39:58Z 全量榜面解包 **OnlyFarms 第 2090／1646.3**（10,145 行，
  `replay_catalog/references/leaderboard-full-2026-09-29T0539Z.json`）；06:02:31Z `competitions list -s kaggriculture --csv`
  给 **deadline `2026-09-30 23:59:00` UTC、teamCount 10,147、userRank 2118**，脚本算差 **还剩 41.9 小时（1.75 天）**。
  06:02:31Z `competitions submission-limits`：**今日已用 1、今日剩 4、终身 73**。
  两次队分/名次读数相差 22 分钟且不同接口（榜面 zip 1646.3 对 list 的 userRank 2118），**不要混用**。
- **现役包的归档本轮从"只活在研究工作树里"救回来了（06:47Z 做并逐位验证）**：
  `candidate-v9-3-36812d632b18.tar.gz` **原先只在** `D:/project/kaggriculture-wt/v9-3-release-readiness/dist/`
  （`dist/` 不被跟踪），主检出 `dist/` 里**没有** ⇒ 那棵工作树一旦被裁掉（09-27 那轮治理就删过 5 棵），
  队分最高那支就只能靠重建才能再传。已 `cp -p` 到 `D:/project/kaggriculture/dist/`（**原文件留在原地未删**），
  并验证四件事：**tar sha256 `c98a1792fbb7a107806c…` ＝ registry `package_sha256`**；
  包内成员只有 `main.py`，其 sha256 `36812d632b18` ＝ registry `member_main_sha256` ＝ Git 里钉住的
  `src/agent/experiments/fixtures/shipped_bytes/v9_3_layer_stack_main.py`；
  按平台位置入口现算 `fingerprint_v1:8617f4b3df5e207d:71fa93bea5af8d6f` ＝ registry 那一枚
  （选中入口 `ig_agent`，种子 424242/777001）。
  ⇒ **现在再传这支不需要任何构建步骤**（命令归操作者执行）：
  `python tools/kaggle_cli.py competitions submit kaggriculture -f D:/project/kaggriculture/dist/candidate-v9-3-36812d632b18.tar.gz -m "v9/3 36812d632b18 resubmit"`。
  这是**同字节重传** ⇒ 本轮实测 `--role challenger` 返回
  `allowed: false`、`reason: "exact package was already submitted"`、`duplicate_artifact_ids: [ART-SELF-V9-3-…]`；
  要走 `--role incumbent_restore` 得先把 registry 的 `current_incumbent_artifact_id` 指到
  `ART-SELF-V9-3-IG-AGENT-ONTO-V39-20260929` 并把该行 `restore_eligible` 翻真（现读 `null`／`false`），
  门是这条（现算 `--incumbent-sha256` 要用 **canonical v3 全长值**
  `5aba3cf0e37b945b70ee8319b4ffc5a848b52ed5ec978aec880aa39b6afb93cb`，不是 `package_sha256`）：
  `python tools/submission_guard.py D:/project/kaggriculture/dist/candidate-v9-3-36812d632b18.tar.gz
  --role incumbent_restore --artifact-id ART-SELF-V9-3-IG-AGENT-ONTO-V39-20260929
  --latest-two <现查两条> --incumbent-id ART-SELF-V9-3-IG-AGENT-ONTO-V39-20260929
  --incumbent-sha256 5aba3cf0e37b945b70ee8319b4ffc5a848b52ed5ec978aec880aa39b6afb93cb
  --incumbent-sha256-version v3 --behavior-fingerprint fingerprint_v1:8617f4b3df5e207d:71fa93bea5af8d6f
  --num-allowed-now <现查剩余> --confirm-restore`。
  **本轮没动 registry、没翻任何旗、没上传任何东西**。
- **奖牌区读数已入库（§4.50，0 引擎局）**：自家 715 场按对手名次分桶 ⇒
  **打奖牌区 0.302（212 场）对区外 0.430（470 场）**，且**对奖牌区中位只差 −299、11 场逐位平**，
  而奖牌区互打 257 场中位差 **4,071、0 平** ⇒ **现役包在强手带里是"硬币负的输法"**。
  **但按自家提交号拆开，`56662072` 在缓存里奖牌区 0 场、`56646184` 只有 2 场 ⇒ 在槽两支的奖牌区胜率目前读不出**，
  这条空缺要补需要操作者点头动用观测器下载配额（不动引擎）。

上一段现读（**已被上一条取代，留档**；`2026-09-29T04:26:53Z 面板`，
`replay_catalog/references/live_slot_strength_panel_2026-09-29T042712Z.json`；
本段**取代** 02:29:30Z 那一段的"槽里是哪两支／强弱／剩余窗口／名次"，旧段的本地边仍成立）：

- **latest-two 已换人**：`competitions submissions -c kaggriculture --csv`（同刻现查）按 `date` 排最新的两条＝
  **`56662072`（v9/3 字节 `36812d632b18`，上传 `2026-09-29 04:03:58Z`，publicScore 703.6）**＋
  `56646184`（v53 本体，1507.4，74→77 场，现握胜率 **0.400**、se 0.077、中位差 **−188**、窗口对窗口 declining）。
  ⇒ **`56642868`（关阀 `75fa1c89dde4`）被这次上传挤出了 latest-two**，它 04:26:53Z 的现读仍是
  **80 场、现握 0.550、se 0.079、中位差 +206、窗口对窗口 level、榜分 1607.1**；
  `56632891`（nb3 `e9f4024bd018`）84 场 0.525、中位差 +248、**榜分 1726.5**、窗口对窗口 level，同样不在槽。
  **我此前在 §4.46 写的"`36812d632b18` 从未上线"已被这次上传作废**，那句话就地更正；§4.46 准备好的那条命令显然已被人执行。
- **代价是可算的，不是猜测**：榜面队分取 latest-two 里较好的那一支——
  04:26:53Z 的 `competitions leaderboard -d` 解包现读 **OnlyFarms 榜分 1507.4／第 2502 名**（10,144 队），
  即 max(703.6, 1507.4)；02:29:30Z 那次读到的是 1622.9（＝关阀）／userRank 2170。
  ⇒ **换进去的这一支把展示分从 1622.9 压到 1507.4（−115.5）**；名次 2170→2502 里有别人移动的成分，不作单一归因。
  **但 `56662072` 只有 23 分钟龄、未进面板 40 场下限**，按 AGENTS.md"上传后至少 2 小时＋足够公开局"，
  **现在不能判它好坏**，只能说它把更强的两支挤了出去。
- **还剩 43.6 小时**（现查 `python tools/kaggle_cli.py competitions list -s kaggriculture -v` 的 `deadline`
  ＝`2026-09-30 23:59:00` UTC，脚本算差 `(dt-now)/3600 = 43.6 h`；**不许心算**；
  注意这条 CSV 的 `reward` 字段含逗号，naive `split(',')` 会错列，用 `csv` 模块）。
- **窗口敏感性（2026-09-29T04:55:43Z 从同一份 04:26:53Z 快照离线重算，无新下载、无新局，
  `replay_catalog/references/live_slot_strength_panel_2026-09-29T045543Z.json`）**：
  面板以前有个字段叫 `on_leaderboard_trajectory`，实体是"现握胜率对 0.5 比大小"——**把水平读数标成了方向**。
  本轮改成真的窗口对窗口趋势（held 与前一窗之差是否超过它自己的 2×SE）。现读（逐字段取自该文件）：
  **关阀 held 0.550 对前一窗 0.650（差 −0.10，se 0.109＝0.9 SE）⇒ level**；
  **nb3 held 0.525 对前一窗 0.725（差 −0.20，se 0.106＝1.9 SE）⇒ level**；
  **v53 held 0.400 对前一窗 0.703（n=37，差 −0.303，se 0.108＝2.8 SE）⇒ declining**。
  按窗口长度扫 20/40/60/全体 Wilson 区间：v53 **0.300／0.400／0.483／0.545**（单调变差，每个窗口都比另两支低），
  关阀 0.500／0.550／0.550／0.600，nb3 0.450／0.525／0.567／0.643。
  ⇒ 三支持仓窗口**都在往下走**（只有 v53 过 2SE），所以"level"不等于"稳"；
  **"v53 弱于关阀与 nb3"在四个窗口里同号**（这是能说的最强说法，两两区间仍重叠，不算分辨），
  而**关阀与 nb3 谁强随窗口翻转**（n=60 时 nb3 略高，n=20/40 时关阀略高）⇒ **这两支之间的选择不能靠这个面板定**，
  两支都放回去比放任何一支＋v53 好。顺带：`56662072` 此刻只有 **1 场**公开局（1 胜），仍不可判。

- **额度不是拦路的那一项（本轮首次现查，命令 `python tools/kaggle_cli.py competitions submission-limits kaggriculture`，
  04:44:25Z 现读）**：Submissions today **1**／Remaining today **4**／Lifetime **73** ⇒ 今天还够两次重传；
  台账里那条"本轮未读 submission-limits"的欠账就此结清，任何在线动作前仍须按原文重查一次。
- **唯一还能动榜分的动作，以及它的形状**：终评只看截止前**最后两次上传**在截止后产生的公开局，
  所以要把现读最强的两支（关阀 0.550／nb3 0.525，两支的窗口对窗口都还没掉出 2SE）放回窗口，唯一办法是让**这两支成为最后两次上传**。
  两支都是**已在册字节的确切重传**（盘上有包：`dist/candidate-valve-off-75fa1c89dde4.tar.gz`、
  `dist/candidate-e9f4024bd018.tar.gz`，`package_on_disk` 两项在面板里都是 `true`），
  **本轮现算过这两个 tar 的 sha256 与 registry 行逐位相同**（`e127282ac23d0c9b…`／`ac0f20858fb184ea…`），
  且两支的 member 字节现在都钉在 `src/agent/experiments/fixtures/shipped_bytes/`
  （`valve_off_base_main.py`＝`75fa1c89dde4`、`melon_chassis_population_step192_takeover_main.py`＝`e9f4024bd018`，
  后者本轮补钉，之前只有本机 `dist/` 里的那一份，一次清理就会把可重传性清掉）
  ⇒ **重传这两支不需要任何构建步骤，也不依赖未被跟踪的目录**。
  因此要先解 `submission_guard` 的"exact package was already submitted"，而这需要操作者点名
  `current_incumbent_artifact_id` 并把这两行的 `restore_eligible` 翻 true（**现在都是 false**，
  `replay_catalog/submission_artifacts.json` 现查 `grep -c '"restore_eligible": true'`）。
- **给操作者的命令（我不执行任何上传／翻旗／push；本轮已在临时 registry 副本上干跑过两道门，两条都 `"allowed": true`，
  真 registry 与 Kaggle 一律未动）**：
  1. 先现查状态与额度（**额度要现查，别抄这里的 4**）：
     `python tools/kaggle_cli.py competitions submission-limits kaggriculture`
     ＋ `python tools/kaggle_cli.py competitions submissions -c kaggriculture --csv > .scratch/subs.csv`，
     `--latest-two` 两个值就取这份 csv 里 `date` 最新的那两条（现读是 `56662072` 与 `56646184`）。
  2. 把 `replay_catalog/submission_artifacts.json` 的 `current_incumbent_artifact_id` 写成关阀那行的 id，
     并把**该行的 `restore_eligible` 翻 true**，然后跑门（**`--incumbent-sha256` 必须是 canonical v3，
     不是 `package_sha256`——本轮干跑就是这样先被"restore package does not match the frozen incumbent"挡下过一次**）：
     `python tools/submission_guard.py D:/project/kaggriculture/dist/candidate-valve-off-75fa1c89dde4.tar.gz --role incumbent_restore --artifact-id ART-OSS-SHEPHERDS-BASE-VALVE-CLOSED-20260928 --latest-two <现查两条> --incumbent-id ART-OSS-SHEPHERDS-BASE-VALVE-CLOSED-20260928 --incumbent-sha256 f52d6f4482f63a18f17fd0448ac9245737e99d59ea93acc6147eccb46a6c05d2 --incumbent-sha256-version v3 --behavior-fingerprint fingerprint_v1:0b835113c3742e42:e96dcfcf73712276 --num-allowed-now <现查剩余> --confirm-restore`
     门过之后再上传：`python tools/kaggle_cli.py competitions submit kaggriculture -f D:/project/kaggriculture/dist/candidate-valve-off-75fa1c89dde4.tar.gz -m "valve restore to latest-two"`。
  3. **第二支必须先把 incumbent 指针改过去**——guard 的 restore 有一条"artifact 必须等于 registry 的
     `current_incumbent_artifact_id`"，所以一次只能恢复一支（本轮实测：指针没改就恢复 nb3，报
     `restore artifact is not the registry current incumbent`）。改指针＋翻 nb3 的旗之后：
     `python tools/submission_guard.py D:/project/kaggriculture/dist/candidate-e9f4024bd018.tar.gz --role incumbent_restore --artifact-id ART-OSS-MELON-CHASSIS-POPULATION-STEP-192-TAKEOVER-20260928 --latest-two <第 2 步之后的现查两条> --incumbent-id ART-OSS-MELON-CHASSIS-POPULATION-STEP-192-TAKEOVER-20260928 --incumbent-sha256 59c38bcb951d431e57a2a0b3139dfb24b6ade2885a3c9c090caf9e201576a8bb --incumbent-sha256-version v3 --behavior-fingerprint fingerprint_v1:fd965d2bbe8f2917:56283d19a3ec5de6 --num-allowed-now <现查剩余> --confirm-restore`
     然后 `competitions submit … -f …/candidate-e9f4024bd018.tar.gz -m "nb3 restore to latest-two"`，
     **顺序＝先关阀、后 nb3**，让最后两次落在想要的两支上。
  4. **指纹口径这一条本轮现查后是安全的（我上一版写错了，就地改）**：`entry_audit.json` 里
     `75fa1c89dde4` 与 `e9f4024bd018` **两行都是 `differs_from_agent: false`、status ok**
     ⇒ 两支的"名字入口"就是"位置入口"，上面那两枚 `--behavior-fingerprint` 就是在平台会跑的 callable 上算的，
     **不需要为重算而卡住这次恢复**。§4.46 留下的"34 行要不要按位置入口重算"仍然只影响那 88 件
     （v53 `20fe549dd457`、population/v15 `98df1455ad92`/`d6565929be52` 等），与本命令无关。
  5. 时间上留够观察窗：`56662072` 至少等到 06:04Z 之后再用它的读数判断要不要保留它；
     若它的现握胜率爬不上来，第 2–3 步就是净收益；若它爬上来，第 2–3 步只是把展示分从 1507.4 抬回 1607-1726 档。

**槽内是哪两支、传不传、push、带次登记、`restore_eligible` 归操作者。**
本节下面 20:56Z／09-27／09-26 的段落是当时的授权与观察；"唯一就绪项＝§4.18""基座候选…melon 线 `3a6f9948ab10` 备选"
两句已被 `docs/ROUTE.md` §1 的身份纠正取代。§4.36 与 §4.37 的正文在并行支 `exp/win/valve-state-switch` 上，尚未合进 main。

**组合裁定（2026-09-27T11:55Z，操作者点名，优先级高于本文件此前所有组合判断）**：冲刺期只剩一条主路线
——**开源基座 ＋ TOP 选手回放训练的后段决策头**，其余方法/手段/路线为它让路。路线规格（15 个形式化要素、
门链 G0-G3、数据合同、预算、停止条件、未定项）住在 **`docs/ROUTE.md`**，不再住在带日期的预注册 JSON 里；
合同＝`docs/PROBLEM_MAP.md` 的 `BASE-RL-01`，制度＝`AGENTS.md` 的 **Sprint regime**（三条任务简报取代卡片手续，
门禁一条不降）。唯一就绪项＝**§4.18**（class `PRODUCTION_CANDIDATE`，分支 `exp/win/oss-base-top-replay-rl`）。
基座候选 `80b97ae30c0f`（今日 16 簇面板唯一过门不输）优先、melon 线 `3a6f9948ab10` 备选；
数据面今天实测：每日档案头部即最高评分配对，抽样 120 局 100% 复现（DONE/DONE、720 步、reward＝引擎末拍现金）。
仍归操作者的：槽位内容、上传执行、带次登记、`restore_eligible`、push。现查读数见 `docs/HANDOVER.md` §2。

**组合状态（2026-09-26 21:2xZ，夜间到货筛查之后）**：21:05Z 再扫公开内核页（`dateCreated` 60 条与 `dateRun` 25 条，全部 ref 都已在跟踪台账里），今晚唯一一份手里没有的字节是两份发布同源的 `main.py`（`1cb28df50353`）。配对量完：它对 `nb1-shepherds-ledger`、`v15-market-stack`、`v53-opening-signature` **三条判负**（−4,136…−4,279 金币/簇，各 0/8 同向簇），对现役在槽件未判定，判决 `DECIDED_ARRIVAL_NOT_STRONGER`（见 §4.11），按"只有新的最强代码才上传"今晚无可上传对象。

同一轮把第47卡欠的多带次设计补上了：带 8700-8707 与带 8720-8727 覆盖了同样的四条自家边，16 簇合并后有两处必须就地订正——槽位矩阵那张表的列名写的是"中位"，里面的数其实是**均值**；而 `v53-opening-signature` 对现役在槽件的那条边，单带读作未判定、两带合并后是**过门判负**（−4,427±1,926），所以"只有 `nb1` 一族赢在槽件"这句作废。在槽件对 `nb1` 的差是中位 −1,098 而均值 −4,506，尾巴撑起 4.1 倍，尺寸不可当水平引用。

结论没有变：内部没有一条手柄的上界过 +2,000/簇（第56、57、59、62卡与对手市场道卡都量过），外部今晚没有新件，还能动官方分数的只剩截止时 latest-two 里放哪两支，归操作者。**本支没有 `PLAN_READY`，`STOP_AND_REPORT` 继续成立。**

**2026-09-27 03:4xZ 再更正本节的最后一句（第65卡收口）**：第64卡（§4.13）读完 1,933 份线上录制之后找出的那条**从未被量过**的轴——自产肥料"施到地里"还是"卖掉"——已经跑完它的四道门（§4.14，分支 `exp/win/fertilizer-spend-versus-sell`）。G0 上界**过线**：每季净值均值 5,396／中位 5,343，把我方增量销量打回钉住的价格曲线后仍有 5,022／4,981，1,634 季 100% 在 +2,000 之上。G1 通过：规则以叠加层写到上线那份日历拼接包上，关掉之后 64 格动作流与终局现金逐位等于基座，11 例畸形观测与 10 季损坏观测全部合法收工。G2 **三条臂全部判负**：改一拍被选中的动作 −4.0万…−5.1万/簇；只用磁带留空的单位就地施 −67…−199/簇（量出来的零）；再允许空闲单位走一步 −0.8k…−3.2k/簇。真正的读数是**可达性普查**：规则逐拍记账，每季看见 194.4 次"脚下这株值得施"，其中那个单位当拍是空的只有 **3.2 次（1.65%）**；允许走位也只到 9%。⇒ **这条轴不是不值钱关掉的，是任何不碰磁带选择的包裹层都够不着关掉的**；要把 5,022 拿到手，必须由计划决定"产出那天哪个单位站在哪株作物上、肥料哪天买"。本卡实跑 858 局、超 G2 的 256 局上限 602 局，超支原因逐条写在 `decision.json`，教训是预算要按门禁清单算。因此本支**没有已登记待跑的生产候选**，`STOP_AND_REPORT` 继续成立；那条"让计划拥有单位站位"的下一步要不要开卡归操作者。动官方分数的仍然只剩截止时 latest-two 里放哪两支。

**此前状态（2026-09-26 12:5xZ 本支）**
此前状态（2026-09-25 更新）：第39卡（开源天梯仪器复核）已判定收口，见 §4.3；它不改判任何策略轴，但把"天梯第一"这个序数从可引用清单里划掉了，并第一次量出 production 与公开层的差距。本支没有 `PLAN_READY`。此前状态：**组合状态**：操作者批准的四批计划已跑到最后一批——天梯收尾、订单索引干扰（第36卡判负）、长视界卖单前拉（第37卡判负）、城镇抽取与价格路径普查（第38卡，见 §4.2）都已收口；"逐回合时限实测与离线 torch 能力"与"分析件洞见摘要"两项在登记这批计划时未开工，其当前状态以 §3 索引里那条 current-state 分支为准（本支不把它读作 main 能力）。第36–38卡连续三张非生产判定，按 `AGENTS.md` 的组合规则，**下一步是 STOP_AND_REPORT 加一次组合批准**，不再自动登记第四张诊断卡。第38卡把卖时点这条通道钉得更死：场上确有带幅，但**带幅属于不卖的人**——薄商品里我们自己就是砸价的一方，所以推迟与前移两个方向都已实测判负；剩下的问题变成产量结构，而它需要那台还没合线的逐金币记账器，优先级归操作者。
此前状态为 `STOP_AND_REPORT`。
**组合状态**：`STOP_AND_REPORT`。2026-09-21 操作者批准的四批计划已结题：其中最后一条待执行项"订单索引落位"
就是第36卡，`2026-09-21T14:38Z` 判 `DECIDED_ORDER_INDEX_PLACEMENT_BELOW_FUNDING_LINE`，证据与决定已随
`ea43db9` 合入 main（`src/agent/experiments/results/market_order_index_compaction_20260921/decision.json`）。
本节此前把它写成"下一张可执行卡"，等于把一张已判负的卡留在当前态索引里；这里只更正索引，不改该卡结论。
"城镇抽取速率普查"的下落问题**本节此前写过两次，第一次写错了**：当时 `git grep` 找不到它的卡或决定，
只有本机一个目录 `src/agent/experiments/results/town_drain_price_path_20260921/`；该件后来随分支合入，
预注册 `src/agent/experiments/prereg/town_drain_price_path_20260921.json` 与产物
`src/agent/experiments/results/town_drain_price_path_20260921/{census.json,decision.json}` 现在都在 main 上，
判定就是 §4.2 那条。留在索引里的正确结论是"四批计划里曾有一批在索引中失联"，不是"它没有下落"。
下一张卡要由操作者从 §2 的路线结论里重新选；连续否定之后不自动登记第三张非生产卡。
目标仍是最终官方第一名；现有证据没有证明近期自研候选取得可稳定晋级的收益。
近期线上主力来自开源整包复现，但“历史所有提交都是开源”不准确：自研 h5 `56277621` 曾实际上传，
见 [上传台账](SUBMISSIONS.md)。上传、局部现金增益和最终竞争优势是不同事实。

**本轮约束（2026-09-21 13:5xZ 更新）**：独立参赛；同时比较本机和额外 GPU/服务器；允许开源、自研及组合，分别归属。
授权静态研究、外部证据采集、文档维护、**在实验分支上本地提交、运行钉死引擎的配对对打、以及在 `.venv` 装离线训练依赖**；
仍禁止推送、合并进 main、打 tag、任何线上上传或槽位动作，禁止读封存 holdout。`.venv` 内新增的
训练框架只能用于离线拟合与开源件分析：提交包内不得 import，线上热路径仍禁搜索、拟合与大模型推理。

| 对象 | 已核实状态 | 真源 / 限制 |
|---|---|---|
| Git production | 根 `main.py` 仍是 shop-router-0909；默认包依赖 `actions.json`、Apache `LICENSE.txt` | `src/agent/params/strategy.json` 只控制 legacy；线上 V53 不等于根入口已更新 |
| latest-two | 在槽两包现读 `56575557`（card54 melon 底盘＋population 后程接管，上传 `2026-09-26T09:23:24Z`）**1,433.5**、`56506987`（nb2 2965-hybrid，上传 `2026-09-24T00:21:16Z`）**1,766.2**；`2026-09-27T06:42Z` 现读 teamCount 10,063、**userRank 1,967**，deadline `2026-09-30 23:59:00`。同一分钟窗按「最近 40 场胜率」排序两包是 **0.725 与 0.300**，后者在我们自己 44 支包里排 **37/44**；盘上仍在、未占槽的最强近程表现是 `sub-v40-isolated`（`56207467`）**0.900**、中位胜差 **+26,608**、冻结读数 1,895.7，另有 V53 0.688（2,306.6）、v15 市场层 0.550（2,347.6） | `replay_catalog/references/live_score_and_rank_2026-09-27T0642Z.json` ＋ `live_slot_strength_panel_2026-09-27T0645Z.json`。榜分只剩「截止前槽里放哪两支」这一个杠杆，但跨包胜率不可直接排序（各包最近 40 场落在不同日期与配对带），换槽前须先跑逐边配对门；本轮**未读** `competitions submission-limits`，任何在线动作前额度必须现查 |
| 在槽与封存（`2026-09-25T12:02Z` 捕获） | 45 个有 ≥40 场公开局的包按「最近 40 场胜率」排序：在槽两包 **0.325 与 0.225**，即两者输多赢少、榜分仍在往下走；出槽封存包里 V53 `56401279` **0.688**（冻结读数 2306.6）、Countering `56380573` 0.575（2352.3）、v15 市场层 `56480046` 0.550（2347.6）出局时赢多输少、读数还在往上爬；pipe18 `56445007` 0.287（2533.1）出局前已输多赢少 | `replay_catalog/references/live_slot_strength_panel_2026-09-25T1202Z.json`（`tools/live_slot_strength_panel.py` 加 6 条 known-answer 契约测）。**这条量的是「当前读数离该池接受的实力还差多远」的方向，不是绝对实力排序**：各包的最近 40 场落在不同日期、不同配对带；而本地配对夹具与线上榜对不上这件事，`CARD-TRACKED-SLOT-STRENGTH-RANKING-20260923`（未合入 main，分支 `exp/win/tracked-slot-strength-ranking`）已经量出过——那四个可恢复强包在 964 局本地面板里彼此差 ≤0.031 簇胜率，榜面却差 368 分。两套证据不能互相换算。 |
| 同包漂移（两次读数 `12:02Z` → `14:29Z`，相隔 2.45 小时） | 45 个包在两次读数里都出现：**只有 in-slot 那两个还在攒局**——`56506987` +10 局、读数 −12.5、最近 40 场胜率 0.325→0.275；`56506970` +8 局、−14.5、0.225→0.2375。**其余 43 个已停的包读数一分未动**（`idle_packages_that_moved` 为空） | `replay_catalog/references/live_slot_panel_drift_2026-09-25T1202Z_to_1429Z.json`（`tools/live_slot_panel_drift.py` ＋ 5 条契约测，其中一条判别测就是"没攒局却动了必须报出来"）。⇒ 这把"停止攒局的包读数会自己掉"收窄成可核对的一句：**在 2.45 小时这个尺度上出局包的读数是冻结的，掉分只发生在还在打局的时候**；"跨时刻读数相减不可当强弱比较"这条规矩不变 |
| incumbent | registry `current_incumbent_artifact_id` 仍为 `null`；`anchor_submission_ids` 本轮已改指当前在槽两包 | 政策未变：没有命名 incumbent ⇒ `submission_guard` 拒绝一切 restore；anchor 是观测，不是上传指令。56426854/56426863 两包无处登记已记在 `unregistered_uploads` |
| 冻结件可恢复性（2026-09-23 现查） | 27 行 artifact 里 23 行 `source` 指向 `dist/`，其中 **21 行既不在工作树也未提交**；版本库里的两件正是**当前在槽那一对**，且字节与 `package_sha256`、canonical v3 逐位相符；没有任何行标 `restore_eligible` | `tests/t0_contract/test_artifact_recoverability.py` 逐行重算哈希并核对 `git ls-files`，再用已知答案测跑 guard 判决：现在拦 restore 的只有 `artifact is not restore-eligible` 一条。⇒ 缺的是治理动作（命名 + 翻旗），不是重建；"更早的 V53/V50 也可恢复"不得再引用。由谁当 incumbent 归操作者 |
| V53 恢复与登记 | 本机 `dist/oss-v53-opening-signature-20260921.tar.gz` 实存；canonical v3 `690e61d5...c3f5f`；registry 行与 `sub/2026-09-20-oss-v53-opening-signature-56401279` 现在都在 | 只缺"能从 fresh clone 独立重建"的冻结源码。本节此前写"尚缺 registry 行、submission tag"，`git tag -l` 与 registry 现查（2026-09-22）都推翻它 |
| 代码/载荷血缘 | V53 正确来源 `ahmedberatozer/kaggriculture-v53-opening-signature`，kernel `135112273`；新抓取解码源码与本地及上传包内 `main.py` 相同 | 捕获 `2026-09-21T09:59:56+08:00`，SHA `20fe549d...e0a9d0e`；详见 §2.3 OSS 清单。旧索引的 `no_agent_extracted` 已过时 |
| main 与分支 | 本轮三张支已合进 `main`（第66卡单拍天花板、第67卡公开语料分层、槽位面板支），验证在干净 worktree 上跑：**1,438 passed / 0 failed**，`boundary_scan OK`，provenance 门在补登 10 条 live-slot 引用件后转绿。仍不是 `main` 祖先的本地分支有 **53** 条：其中 **16** 条远端尖与本地相同、**3** 条远端在别的提交、**34 条只存在本机**（无远端 ref、无 tag 覆盖，149 个 tag 一个都不含这些尖）。判定文字 53 条里 52 条已在 main 的 RESEARCH/EXPERIMENT_HISTORY 里出现，**但仪器与产物只在分支上**——删支即失联 | `git ls-remote` 与 `git merge-base --is-ancestor` 逐条核过（2026-09-27 07:5xZ）；失联清单见 `.workbuddy/memory/2026-09-27.md` 的交班段 |

**线上观察（`2026-09-27T06:42Z` 重新读）**：`competitions list -s kaggriculture --csv` 现读 deadline `2026-09-30 23:59:00`、teamCount 10,063、**userRank 1,967**；`competitions submissions --competition=kaggriculture --csv` 前五行依次 `56575557` 1,433.5（在槽，09-26 09:23 上传）、`56506987` 1,766.2（在槽）、`56506970` 1,923.0、`56480046` 2,347.6、`56470272` 2,221.7，我方最高冻结读数为 `56426854` 2,535.0 与 `56445007` 2,533.1，**两者都不在槽**。证据 `replay_catalog/references/live_score_and_rank_2026-09-27T0642Z.json`。

**线上观察（历史读数，保留是为了那条额度计数教训不被覆盖）**：最近一次读取 `captured_at=2026-09-23T01:18:40Z`，之前依次 `22:34:27Z`、`21:45:19Z`、`15:13:51Z`，
`kind=kaggle_cli_submission_list`；调用 `tools.kaggle_cli.run_kaggle("competitions", "submissions", "kaggriculture", "--csv")`，
底层命令 `kaggle competitions submissions kaggriculture --csv`。当前在槽两包分别上传于
`2026-09-21T22:54:56.927000+00:00`（pipe18 `56445007`）与 `2026-09-22T17:11:14.837000+00:00`
（自研市场微观结构移植 `56470272`，它把 farmer-wheat 挤出计分窗）；额度 01:18Z 现读 `numTotal=65`、
`numAllowedNow=5`（`competitions submission-limits kaggriculture --json`），而 15:13Z 同一命令读的是 64——
列表里最新行仍是 17:11:14Z 那笔，没有新上传能解释这个 +1，所以它记为"未证的计数变化"，
下一次在线动作前额度仍必须现查、不得复用本次读数。
本表此前两小时把在槽两包写成 `{56445007, 56445003}`：**占分槽的是一次自研上传，而注册表与台账都没有它的行**，
这就是同一小时内把它补上的原因（行的补记滞后四小时，事实与证据路径见 `docs/SUBMISSIONS.md` 的 21:02Z 一节）。
此处只记录身份和状态，不据列表推导 W/D/L 或收敛。下一次在线动作前必须重新查询——09-23 01:18Z 那次现读距截止还剩 7 天，到 09-27 06:42Z 只剩 3.7 天，
快照有效窗口已是 1 天（`REPLAY_GOVERNANCE.md`）。
本轮仅审计 V53 的近期有限样本（§2.3），没有发布 V50/V53 的全量公开胜率或收敛结论。
最新 CLI 行与时间来源保存在 [自身证据](../replay_catalog/references/insight-own-replays-2026-09-21.json)；observer 累计缓存计数不是完整 submission 统计。

**发布验证跑（合并态 `cebbd3b`，09-23 01:42Z）**：`SUBMIT_CHECKLIST.md` 的六条发布命令在 `integration/win/gates-plus-restores`
（= `fix/win/gates-and-defects` ＋ 本支 ＋ `exp/win/chassis-slack-census` 三支合一，零冲突）上全绿，用时一并量出：
默认快集 1225 过 / 4 skip（2 m 50 s）、release 标记集 68 过（1 m 04 s）、`boundary_scan.py` OK、
`smoke720.py` 双方 DONE、719 步非空动作、2.55 s 一局、`print_build_id.py` 给 `oss0909+cebbd3b.sha256:118f1ca6…`
（前缀与 0909 入口一致）、`package.py` PACKAGE OK 且包 canonical `f63d529e…`、无逃逸成员、无 pycache、空目录 smoke 通过。
同时合并态全量 t0 892 过 / 4 skip / 0 红。⇒ **发布管线本身不是当前卡点**；卡点是还没有可发布的自研候选，
而下一张卡由操作者从 §2 路线结论里选（本文件第 14 行）。这些数不是晋级证据，只说明"能安全发布"这件事今天可复现。

**自身分布读数（`56470272` 整个当前窗口，09-23 01:56Z）**：把这支包的公开录像全量拉下来建目——命令
`python tools/sync_submission_replays.py 56470272`，99 局 / 3.26 GB / 约 12 分钟，产物
`replay_catalog/submissions/56470272.json`（逐局带 sha256、两队、奖励、状态，捕获时间与命令行在其
`submission_snapshot` 里）。**self-play 这一半不再是问号**：两席都落在我方别名下的只有 **1 局**，而它的 API
类型正是 `EPISODE_TYPE_VALIDATION`，即 Kaggle 每个包固定跑的那局自打，建目时已按定义排除在计分局之外。
剩下 **98** 局计分明细是 **58 胜 / 4 平 / 36 负**，胜率 0.5918，95% 区间 **[0.495, 0.689]** ⇒ 按区间下界它
还没和五五开分开；奖励差中位 **+105**、p10 −1,339、p90 +7,266、最差 −8,354、最好 +83,253 ⇒ 胜局多为窄胜、
右尾很长。这只回答我们自己的分布长什么样，不是对手池对照、也不是晋级证据。父包 `56445007` 没有拉
（再 160 局约 4 GB，本机只剩 31 GB 空闲），所以它的 self-play 仍未排除——这一句必须跟着数字一起引用。

参赛身份只读 `replay_catalog/references/operator-identity.json`。display name 不用于 `TeamNames` 匹配。
原 V53 未提交备注已[逐字保留](history/oss.md#rs-074)，包括上传瞬间的 PENDING 状态和包来源；
上传台账原记录也保留。瞬时状态不覆盖本节的较新观察。

本轮 Git 交接核查（`2026-09-22T16:05Z`；命令 `git rev-parse --short main`、`git rev-parse --short origin/main`、
`git worktree list | wc -l`，读者复跑这三条即知本段是否已过期）：修复链 P0+P1 已合入本地 `main`（合并提交
`7abe833`），`origin/main` 仍是 `fa19efc` 等操作者推送；共 67 个 worktree。主检出停在 `exp/win/clone-plan-identity`，
有 1 个跟踪改动（`replay_catalog/references/oss-ladder-2026-09-21.json`，是操作者在飞的刷新，
按"别人在飞的未提交项不删不代提交"处理）与约 200 个未跟踪项（含 160 MB 决策语料）。
`.gitignore` 的语料与二进制规则已在 main 上，但主检出所在分支尚未含该规则，所以在主目录里这些项仍然可见——
该计数随并行会话浮动，不作为任何判据。
`v46-mix-diff` 仍是无提交 HEAD 且大量暂存新增。以上均未触碰，不自动清理、不切换，也不当作 main 已合入能力。
历史迁移清单保留原文哈希，不重写旧决定。

## 2. 当前组合判断

自研已积累可复用的录制、合法动作、执行、训练和评测资产，也积累了大量失败实现；
仍没有完成从这些能力到当前在槽强包竞争增益的证据链。停止某张卡不等于其方法族不可能。

| 路线 | 目前可保留的结论 | 后续探索需要先改变什么 |
|---|---|---|
| [规划与执行](EXPERIMENT_HISTORY.md#route-planning) | 已测计划/执行器常不能把账面产能转成真实产出、入库和销售；局部重排空间有限 | 明确任务意图、库存/资金/劳力衔接与执行覆盖，不把同一失败实现调参当新路线 |
| [选择器](EXPERIMENT_HISTORY.md#route-selector) | 已测有限库、时间点与特征未形成可晋级策略；部分现金增益低于资助线 | 说明新选项/状态表示增加了什么可辨认价值，不能外推成“可见状态没有信息” |
| [BC / RL / 蒸馏](EXPERIMENT_HISTORY.md#route-learning) | 大型模板吞吐不过线，小网络部署已可行；现有学生闭环表现差。**第39/40卡把原因量清了**：出货入口是播磁带的，磁带身份+步可把其工人动作类型查到 0.9997，但 4,094 参数学生 0.305、在其训练带上也 0.306 ⇒ 这是逐步查表，不是可压缩策略 | 复现这盘磁带只剩"换个地方存表"，无净增能力；要学生路线必须换成能表达田块动词布局/带整数寻址的新对象，且作为新机制卡由操作者选 |
| [市场与经济修补](EXPERIMENT_HISTORY.md#route-market) | 小额现金正效应与局部机制资产存在，未证明对应 W/D/L 或榜分增益 | 按预注册功效与胜负指标判断；资助阈值不等于统计零效应 |
| [开源复现](EXPERIMENT_HISTORY.md#route-oss) | 当前线上主力来源；同载荷不同修补可能有不同策略行为 | 补全来源/包恢复与登记，不以新版本号、单探针或动态榜分认定最强 |
| [基础与审计](EXPERIMENT_HISTORY.md#route-foundation) | 引擎与审计工具可复用；旧考官/对手池不能代表当前竞争 | 新卡冻结当前控制和多样考官；协议缺陷与结果适用域一起保留 |

### 2.1 历史结论的适用范围

- 第19卡仍缺关键畜牧执行动作时失败，只能否定被测计划/执行组合，不能永久关闭计划编译。
- 第21卡浅树和粗粒度策略梯度失败，不能证明所有可见状态都缺少有效特征。
- 第22卡约 603 ms 的纯 Python Transformer 与假定 2M 局的预算外推，只约束该模板/机器/预算；后续小网络 p99 约 4.6–5.4 ms，已反驳“所有网络不可部署”。
- 第25/26卡训练 `bc_mirror` 路径存在缺失 `WorkerState` 导入的缺陷；第27卡披露并修复。候选独立评测的失败仍成立，但不能宣称完整预注册训练混合已经检验。旧“退化为 plain tape”说法没有源码支持；必须检查逐步 status/异常日志与实际对手调用，而非只信“0 crashes”或最终 DONE/DONE。
- 第27卡止于学生状态教师可标率不足，没有执行 DAgger 聚合；第28卡止于有限尾段库资助门，没有训练新学习器。

原 decision 与叙述不改写；以上是适用范围的维护更正，来源见历史索引和 §3。
“TOP 选手大多使用 RL”目前不是本仓已验证的群体统计：推理源码、作者训练说明、
可复现训练流程和当时 top-tier 身份须分别建证。建模已将策略学习纳入核心，不以该群体推断作为前提。

### 2.2 考官更新准备

后续新卡采用 [PROBLEM_MAP 的 EVAL-01](PROBLEM_MAP.md) 与 [TESTING](TESTING.md) 的四类对照：
冻结父包用于机制归因，当前在槽包用于晋级，异构可执行家族用于保护，旧包用于回归。
promotion control 已由第32卡定为 V53（`src/agent/experiments/results/currentgen_pairwise_matrix_20260921/decision.json`，
`2026-09-21T07:25Z`）：对 V50 在 16 个 seed 簇中 14 簇占优（注册线 ≥12）、平均边距 +509。本节此前仍写"两包都要覆盖"，
是那条决定没有回填到这里。两条边界要一起记：该读数是本地配对矩阵，不能当作"当前在槽最强"的证明；而且 latest-two 现在
已是 pipe18 与 farmer-wheat，V50/V53 都已出槽，所以任何新的晋级门必须先现查 latest-two 再选控制包。
Peak Farm 等来源只能作异构考官待核候选，先核来源、载荷/行为家族、环境与可运行性。
King/Tschinkel/0909 可作旧机制回归，单独打赢它们不足以支持当前上传。

**本次更新合同和准备清单，没有修改 opponent shelf、重跑旧卡或启动新面板。**
更换须在新卡预注册前冻结；不能用新面板重命名旧结果，也不能在卡片中途更换控制。

### 2.3 本轮突破线索与反证

**2026-09-21 证据综合：尚未发现已验证自研突破；早中期经济承诺仅是候选，路线比较见 §2.4。**
用户授权本轮文档、代码、论坛和回放调研；以下为事后描述与待证伪假说，不是预注册实验或 `PLAN_READY`。

| 证据类别 | 捕获时间 / 范围 | 可保留结论与限制 |
|---|---|---|
| [开源方法](../replay_catalog/references/insight-oss-2026-09-21.json) | STALE:1d；09-21 01:41–02:00 UTC；dateRun 前 3 页 300 行，静态读取 13 本及 EcoBot 数据集 | 有真实任务束执行器及分阶段 RL 训练源码；不是全目录普查，未执行外部代码，也没有其独立强度证明 |
| [论坛](../replay_catalog/references/insight-forum-2026-09-21.json) | STALE:1d；09-21 01:41–01:45 UTC；recent 前 2 页、active 第 1 页，深入 9 主题 | Snorlax 明确自述 BC warm-up、宏层 PPO、后加终局胜负奖励；新负例披露任务链和训练对手污染问题。作者自述不是复现或 TOP 方法占比 |
| [top-tier 回放](../replay_catalog/references/insight-top-replays-2026-09-21.json) | STALE:1d；09-21 01:49–01:51 UTC；当时前 5 队各 2 个 seat 样本，9 个唯一 episode | 10 个 seat 均在结果行 198–222 达到第三块地；day10 午间有 24–37 格草莓。动态身份、submission、模块、原始哈希与审计分别留存；不是配对因果比较 |
| [自身回放](../replay_catalog/references/insight-own-replays-2026-09-21.json) | STALE:1d；09-21 01:43–01:45 UTC；V53 最近 16 局，结束时间 09-20 21:48 至 09-21 01:32 UTC | 审计 PASS，12W/4L；4 次败差 239/955/306/1820。覆盖 15 种有序前两商店，但不是独立随机抽样；所有第三块地均结果行 266，day10 午间草莓均 20 格 |

上表的 `STALE:<n>d` 是 AGENTS.md 要求的过期标注：`n` 为"距 `captured_at` 的整天数"（向下取整），
有效窗口由 `REPLAY_GOVERNANCE.md` 决定——距最终截止不足 14 天时收敛到 **1 天**（本轮现查为 09-22，截止 09-30）。
标注只是声明"这份比较集已过期"，不取消其中已记录的事实；每行结论里凡依赖该快照的部分，都已在同一格写明其不依赖
快照也成立到什么程度。引擎与代码事实不受窗口影响，不按这里标注。

上述回放均 `module_version=1.32.7`、DONE/DONE；V53 样本另核逐步未见 ERROR/INVALID/TIMEOUT，不能排除内部捕获的异常。
raw 留在 ignored observer 缓存，引用 episode ID 已受保护，但尚非独立永久档案；正式研究须冻结数据与恢复链。
时间对齐统一为 `steps[i-1].observation -> steps[i].action -> steps[i].observation`；结果行不是决策步，卖单请求不是成交。

**候选假说：更早兑现资本的完整生产链。** 前两商店相同的 4 组描述性对照（仅涉及 3 局 V53）仍有
44–68 回合的第三块地时差；同一 day10 午间双方均 11 hands 时，top 样本有 29–37 格草莓，V53 为 20。
本批 top 首棵草莓出现于结果行 44–90，V53 均为 134；差异早于第三块地，不能倒推为早扩地造成早播种。
这提示研究融资、扩地、定植、维护和首产的联合承诺，映射 `ECON-01/SCHED-01/LEARN-01`。
V53 在参考买地时点只有 891–2036 现金，不能拿它晚买地时的约 1.7–1.8 万倒推早期资金充裕。
最小后续判别应比较完整可执行承诺、只早买闲置土地和原策略 continuation，并检验喂养/劳力挤占、实际兑现及终局胜负。
若可行链不能提前兑现，或收益被挤占成本抵消，就放弃该候选。前两店相同不控制 seed、对手、第三店和既往状态，不能宣称观察时差就是收益。

**学习接口的改变要具体。** Pipe16 的有限生产链、EcoBot 的共享资源预占和 Staged Frozen RL 的持续经济选择，
为“任务可行后选择承诺”提供接口参考；V53 已含 V219/V233、CARROT2、PREDICT，照搬不是新增能力。
本仓原子 BC/PPO 的 target 缺少当前任务意图，第27卡教师不能在学生状态重规划；这不同于学完整经济任务。
第21卡粗粒度选择和论坛宏层负例也未成功。选项选择器须先有可辨别价值的可执行选项；
直接策略学习不以选项库或规划成功为前置，其表示、实际对手、完整任务和预算要独立验证。
Staged Frozen RL 的估计净资产胜负奖不可照搬；EcoBot 的不确认完成就弹出队列也不能当合格执行器。

**降级两条初始猜测。** [weedlag 诊断](../replay_catalog/references/v53-weedlag-replay-diagnostic-20260921.json)
在 4 场 V53 败局中触发 0 次、失败动物 PLACE 0 次，不能解释这批失败。
开局销售流 gate 在 3 场败局已放行新流；另 1 场排除，但没有已验证可行动预测错误。
事后销售前提扫描不穷尽，也未重建预测器/成交/收益；两条均降为低优先级，不能据此关闭整个修复或供给预测家族。

**2026-09-25 外部分析件调研（tier-3/5 自报证据，非本仓复现、不作名次或机制证明）**。来源：`kernels list --search kaggriculture --sort dateCreated`（经 `tools/kaggle_cli.run_kaggle`，捕获 2026-09-25）；正文读自 `.research/open_source/pulls_20260925_incremental/*/<slug>.ipynb`。今天 19 个线上 kernel 对 ingest 清单去重后**真新 agent 载荷 4 个**，其余为数据/分析本（无可加载 `agent()`）。

- **评测方法（可作 `TESTING`/选择器写法的外部佐证，不是结论）**：`kaitofukami` 用**创建时间切分**——174 局按时间排序，旧 70% 选 medoid 轨迹、新 30% 作**未触碰的 route-source holdout**；并明说"**离线回放动作只当标签、从不进运行时特征**"。这与我仓已登记的"磁带回声/回放标签泄漏"是同一坑的外部印证。
- **机制线索（并入机制清单，标 `UNVERIFIED_CLAIM`，未跑任何局）**：`boatlee V14`＝近克隆门（双手/解锁象限/地块距离 ≤6 才触发）＋下一步 `SELL` 抢占（仅 STRAWBERRY/MELON/MILK/WOOL，step 120–680，≤30 件，按预测粮仓）＋step 716 起动态清算；`kaitofukami v20`＝可见 WEED 时单 actor 精确恢复、不惊扰市场单（作者自报"8 负转胜、0 胜转负"）；`indarkarhana`＝单个 demand-aligned 羊毛守恒量，不改路线几何/畜数/卖槽。
- **一条反向确认（帮我们省预算，非新收益）**：`boatlee` 自述"生产计划一旦收敛，**共享市场里动作顺序比边际产量更重要**"——与 §4 我仓实测（出货入口与 V53 前 25 天几乎同作、差额只在第 25–29 天打开）同向 ⇒ 外部再次把"增益"指向市场收尾顺序，而非早产能。
- **纪律**：上述 `103/128`、`+23,441`、`CVaR -8,854` 等全是**动态榜分/作者自报对局**，只作量级参照；名次不可引用（见 §4.3 天梯仪器复核），任何一条要成为候选都须**我仓预注册＋真对手配对**重测。

**2026-09-25 新到达开源件实测（不是自报数）：没有一支打赢我们的最强层。**
把 4 个真新载荷按内容哈希注册后，对配置锚点 `v45/v53/pipe18` 各跑 8 簇×双座
（`tools/oss_ladder.py a`；产物 `src/agent/experiments/results/oss_arrival_screen_20260925/arrivals_vs_anchors.json`）。
**方法自检**：同一脚本对现出货入口 `118f1ca60b4d` vs `pipe18` 复算得 **−7,315/簇（0/8）**，与本会话早前预注册读数逐字相同 ⇒ 口径可信。

| 新到达件 | 对 v45 | 对 v53 | 对 pipe18 | 判定 |
|---|---:|---:|---:|---|
| `boatlee/v16-rc5`（自报"高分 84–88%、premium 市场领先"） | −31,304 | −28,103 | −30,062 | **三锚点全 0/8 簇、显著更弱**（比现出货入口还差一个量级） |
| `ahmedberatozer/v38` | −8,187 | −6,710 | −6,664 | 三锚点全 0/8 簇、显著更弱 |
| `yhay81/three-day-shop-router` | −22,280 | −23,340 | −23,496 | 0/8~0/9 簇为正 ⇒ 更弱（**先前"48/48 非法"是我按单文件入库的复现缺陷，非其策略**：它是 ctypes 原生件，须用 g++ 从 `policy.cpp/submission_bridge.cpp` 编 `agent.so` 再整目录入库）|
| `pilkwang/structured-economic-policy` | −11,512 | −9,303 | −8,490 | 0/8~0/9 簇为正 ⇒ 更弱（先前"未测"同为入库缺陷：多文件包，须整目录载入）|

> **复现修订（2026-09-25）**：yhay81/pilkwang 最初记为"非法/未测"，实为**我按单文件 `.py` 入库**造成的复现失败
> （96 条破损缓存已隔离到 `ladder_quarantine_stagingfix_20260925`，可回取）。改目录包入库＋为 yhay81 本地编 `agent.so`
> 后，二者 720 步 DONE、0 非法、经 ladder 复现通过；重跑 96 局 0 错误 0 非法 ⇒ 得上表实测差。
> **环境限定**：yhay81 的 `agent.so` 按本机（win32 g++）编译；Kaggle 上该 notebook 会为 Linux 重编，**原生件行为仅本地验证过**。

⇒ **修正（同日，操作者质疑后自核）：上面这张表只说明"新到达件比考官弱"，不能回答"谁最强"。**
- `v45 / v53 / pipe18` 是**低/中/高考官**（实测梯度 v45 最低：对 v53 −3,304、对 pipe18 −5,959；pipe18 最高），**把它们称作"最强"是错的**。
- 新到达件这一条是稳的：**均值≈中位、单一 seed 带（1650400-407）、8/8 全负**（boatlee −30,062、yhay81 −24,064、pilkwang −9,028、v38 −6,664 对 pipe18）。
- 反过来，我先前引用 `shepherds-ledger` 对 pipe18 "**+693、15/18 簇**"当"更强"，**同样不成立**：那是**均值**，
  **中位只有 +210（低于 500 金币地板）**，且 +693 由单簇 +8,000 撑起（去掉离群簇→+263），**18 簇还跨三代拼成**
  （6408/6409、6472-6479、1650400-407）⇒ 应判**打平**。而 `shepherds-ledger` 正是**我们自己上传的 `56506970`**，
  线上现读只有 **2109.6**（`pipe18` 冻结 2533.1）⇒ 本地这个"+693"与线上方向相反，**不可当强度用**。
- 另记一处我自己的仪器污染：做复现冒烟用的 **seed 7000 被写进正式带**，一度让 yhay81/pilkwang 变成 9 簇；探针须避开登记带。
- ⇒ **结论：本地天梯答不了"最强是谁"**（考官梯度只到 pipe18；头部互测跨代＋离群敏感；与线上反号）。要答这一问，
  必须在**单一登记带**上把候选对头部**直接重打**，且**以中位数对比 500 金币地板**判可否分辨。名次序数仍不可引用（§4.3）。
名次序数仍不可引用（§4.3）；本表是逐对镜像座位簇均值差，不是排名。

**2026-09-25 三代 48 簇头部直接互打（已执行，答上面那句）：顶层不存在唯一最强，非传递是实测出来的。**
顶层 12 支（第 1 代 6600-6615 里排在 `ahmed v45` 之上的全部 12 个内容哈希）逐对全打，3 个独立登记代各 16 簇×双座
＝**6,336 局，0 错误 0 非法**（本轮新增 4,224 局；代 2/3 的带次与"登记冲突"处置见
`src/agent/experiments/prereg/seed_registry.json:consumed_allocations.oss_strength_ranking_top_tier_multigen_20260925`）。
产物 `src/agent/experiments/results/oss_strength_ranking_20260925/{strength_tiers_48clusters.txt,strength_ranking_48clusters.json,decision.json}`。

- **可分辨边 31/66，且 31 条在三代里同号**（0 条翻向）⇒ 结构可复现，不是单代运气。
- **`melon`（`a46d3f67db60`）对另外 11 支赢 9 场，每场 10,274–12,022/轮、46–48/48 簇为正**；它只输两场，且两场都是 0/48：
  **`shepherds-ledger` −3,762**、**`ahmed v53` −3,378**。而 `ahmed v53` 被 `population/v15`(+766)、`2965`(+926)、
  `v57`(+734)、`pipe18`(+706)、`clone-race`(674) 各自碾过——**这三条边合起来就是环**：
  `melon > population` > `ahmed v53` > `melon`（另有 5 条同族环，见产物 `cycles`）。⇒ **不存在能把 12 支排成一条线的"强度"**。
- **按不同判据分别答**（`decision.json:answer_by_criterion`）：最多最大直接胜＝`melon`（9 胜）；无可分辨败绩＝
  `shepherds-ledger`（0 负，但它 11 条边里 9 条低于地板，"没输"多半是地板不是统治）；两支判据互斥，因为
  `shepherds-ledger` 恰好直接赢 `melon`。**"传递闭包覆盖全体"这条判据是空的**：环让 12 支里有 9 支都满足 ⇒ 不能用来排序。
- **加代买到的不是分辨力，是撤销**：可分辨边 16→32→48 簇为 **39→35→31，新增 0 条**。那 8 条被撤的边（`population/v15` 对
  `v57` +504→+341、对 `pipe18` +540→+447；`shepherds-ledger` 对三支未解析 +532/+541/+561→+448/+478/+478；`2965` 对 `8873`
  +524→+482）在第 1 代刚好越过 500，三代合起来收敛到地板以下 ⇒ **单一代给出的"可分辨头部"含假阳性，顶层实际比第 1 代看起来更平**。
- 另有 9 对**低于地板但离零 ≥2 个标准误、至多 2 个负簇**（如 `v57` 对三支未解析 +330~+356、48W0L、se 41）⇒ 有序，
  但差值小于预注册的 500 金币实用地板，**地板未下调**，故仍记"不可引用于名次"。
- **查重缺口**：`population-robust` 与 `v15-market-stack` 在 48 簇上逐簇差值 **sd 恰为 0**（字节不同、行为同一），
  而 `replay_catalog/references/oss-behaviour-dedupe-2026-09-21.json` 没把它们归进任何组（那件的 seeds/examiner 从未对比过这一对）。
- **与本卡出货侧的关系（只到这一句）**：我方 `pipe18` 对 `melon` **−10,390/轮（2/48 簇为正）**，与第 45 卡"换入口是大项"同向；
  但 `melon` 同时被 `shepherds-ledger`/`ahmed v53` 0/48 击败，**所以上线 `melon` 不是"取到最强"**。任何上线动作仍需预注册＋真对手配对，本卡不授权上传。

### 2.6 2026-09-28 开源覆盖面普查（零引擎局，读数带时刻）

普查 `captured_at` 2026-09-28T18:26:34Z（证据 `replay_catalog/references/kernel-coverage-census-2026-09-28T1825Z.json`
＋ `leaderboard-2026-09-28T1825Z.json`；当时我方 **2248／1605.3**，榜 10,135 队）。三条结论：

1. **页面没漏扫，漏的是取码。** Code 页 608 条去重内核／251 作者，三排序 `reached_end` 全 true。
   排在我们前面的发布者 **92 个作者**，registry 里有其字节的 **26 个**（registry 236 行／36 owner）⇒ 未取 66 个。
2. **"再扫一批公开件"不是路径。** 发布者名次分布 1-50:**1**／51-250:1／251-500:11／501-1000:27／1001+:195；
   最高名次发布者＝第 34 名（2735.3）；`ahmedberatozer` 第 **284**、我方基座作者 `haideptry` 第 **1109**。
   外部独立量到**公开的包≠在场的包**（第 90 名作者的公开包 192 局 0 胜；逐拍 697/719 不同）
   ⇒ 本仓四次"新到公开件全负"有机制解释，不是筛得松。明细与局限：`docs/OPEN_SOURCE_COMPARISON.md`
   的"2026-09-28 开源覆盖面普查与四篇方法文"一节；持久边界：`docs/MODELING.md` §8.5。
3. **抓出并修掉一个会产出假结论的仪器错。** 本仓文档指使人去用的"有没有新代码"命令
   （`audit_open_source.py --discover`）此前固定 `--page-size 1000` 且无翻页，而该 API **单次只回 100 行**
   ⇒ 它把"看到 608 条里的 100 条"报成全量，且工具零测试。同日修好：翻到尽头＋`reached_end` 打印＋不穷举即报错，
   现报 `kernel listing exhausted: 7 pages, 608 unique refs`；`observe_competition.py` 日常 lane 同样修
   （此前只读两排序各一页）。`top_tier_kernel_census.py` 连 12 条测从 `exp/win/released-band-500-recruitment` 落到主线。
   另把 **McNemar 配对检验补成 `winrate_gate` 的并列报告字段**（判据一位未动，diff 纯新增 56 行），
   因为我们的设计是两臂同种子镜像双座，而胜率判据此前用 Wilson-on-簇数。

**本节没做的**：未取那 66 个作者的代码（操作者 2026-09-28 裁定"先只读方法、不取码"）；未跑任何引擎局。
**下一步归操作者**：是否取那 66 个作者、是否让 McNemar 从报告项升级为判据的一半（后者＝改门禁）。

### 2.4 跳出旧路线的候选比较
本节依据 [静态可行性证据](../replay_catalog/references/insight-route-feasibility-2026-09-21.json)：
保存代码/旧 decision 的哈希、原 OSS/论坛/回放捕获时间和独立来源、硬件清单及限制。
**2.4 一节所依据的 [静态可行性证据](../replay_catalog/references/insight-route-feasibility-2026-09-21.json)
现标 `STALE:1d`**（标注含义与窗口见 §2.3 表前说明）。该文件保存代码/旧 decision 的哈希、原 OSS/论坛/回放捕获时间和独立来源、硬件清单及限制。
以下均为 **DRAFT 方向，没有收益证明、预注册阈值或执行授权**；不是把旧失败改名，也不声称找到必胜方法。
本轮组合变更：将 §2.3 的早扩地从优先假说降为 A 的一个提案族，原因是其证据仅为有限回放相关性，
且本轮源码复核发现了其他尚未被旧实验覆盖的程序/表示空间。原捕获文件和旧实验决定保持不变；
新增可行性文件记录此轮候选范围与否定条件，不回填为旧卡成果。

**A．从强父包出发，累积生成新的完整策略程序（本机优先候选）。**
冻结 V53 的工作策略，以整份可执行程序为个体；每次修改一个依赖闭合的生产链，联动资金保留、
种子/动物、地块、路线、维护、收获、入库和销售，保留有效后代继续生成。先沿用可工作的执行能力，
不预设重写执行器。早扩地、先改变早期产出、保持扩地时间而改变生产组合都可竞争，不能只搜索第一项。
事实基础：`tools/pop_search.py` 只有固定首代旋钮；`method_suite_arms.py` 的 22 个固定非对照选项
**已有六种联合编辑**，但没有持续生成全季工作链与反应程序。旧负例不能关闭这个更大的程序空间。
首个产物是一条改变后仍能完整兑现的生产链及冻结程序。零变异必须逐步等价；
若小批变异只改采购、破坏后续、无法重连或接管余程，先停止该表示；可执行后，在冻结发现预算内
仍无可复现收益则停止该搜索。收益归属为“开源父包 + 自研生成/搜索 + 经验证增量”，不是全策略原创。
合同：`TAPE-01/SCHED-01/ECON-01/POLICY-01/EVAL-01`。

**第31卡已执行 A 的第一小步并收口（2026-09-21 06:47Z，分支 `exp/win/program-overlay-mutation`，prereg `617528c`）**：以整份可执行程序为个体，在冻结父包（根 `main.py`，sha `118f1ca6…`）上做 4 个注册覆写变异的小批筛选（S0 身份等值 PASS、6.2 s/局/worker；S1 可行率 2/4；S2 32 fresh 簇双考官配对）。读数：动工人的 M1 对两个考官都是 **-11~13% 大负**——田块动词作用于脚下格，挪动闲置工人会把该工人后续所有磁带动词重锚到错误地块；社区闲置工人开局（V54 家族）对磁带播放器不可移植，此为实测不是假设。只加市场单的 M4 位置中性但残余 +0.08%（pipe16 22/32 正、king -0.54% 7/32），复现第30卡的排水竞争不对称。现金门槛类 M2/M3 触发计数 0——父包在注册窗口内从未留出那样多的未commit现金；任何早兑现卡必须先出父包逐步触发普查再注册阈值。裁决 `DECIDED_SMALL_BATCH_NO_GAIN`（停止条件2）：无候选、不动生产默认；A 的更大主张（持续生成依赖闭合全季程序）需要自持站位的执行层表示，与第30卡后继评审的表达力结论在数字上汇合。证据：`src/agent/experiments/results/program_overlay_mutation_20260921/`。

**B．去重策略群体上的最佳回应，必要时再做条件选择。**
共享市场使“我方赚得多”与“打得赢特定对手”不同；当前源码已有反应接口。
2026-09-20 03:37:48 UTC 保存的 V49 筛查中，Peak 与 Countering 分别为 6W/2L、5W/3L seed clusters，
均 `INCONCLUSIVE`；这只支持保留不同可执行候选，不证明当前专长或非传递循环。
先用有限、去重的当前家族矩阵比较最佳纯策略、逐对手 W/D/L 和不确定性；若确有稳定弱项，
用 A 的程序搜索或学习生成新回应。只有合法早期观测能辨别适用方案，才编译条件选择器；
切换必须有共同前缀或完整重连证明，不能中盘任意拼包。
固定对手分布下，无条件随机混合不能超过成员中最佳纯策略的期望收益；鲁棒混合与条件选择是不同目标。
若纯策略已支配、面板饱和或条件信号无独立价值，停止选择器，不把矩阵包装成提分成果。
开源包归原作者，自研贡献是新回应/选择与其验证。合同：`OPP-01/LEARN-01/POLICY-01/EVAL-01`。

**C．带空间表示和记忆的小型策略，BC 初始化后用真实交互改进（服务器档重点候选）。**
直接输出单位动作与顺序化市场动作；共享空间/unit 编码器、recurrent history、资源冲突 mask，
actor 只用合法观测，训练期 critic 才可显式使用全状态。不要求宏层规划先成功。
旧24–27卡的局部特征、上次工作位置、学生状态教师覆盖和训练对手缺陷，不等于检验过这一表示；
论坛 2026-09-21 01:42 UTC 捕获的 Snorlax 自述 BC warm-up/PPO 仅提供方法线索，不证明样本需求或强度。
第一交付物是可部署的采样—训练—memory—导出纵向切片与完整经济轨迹；检查实际对手调用，
训练目标保留真实终局现金/WDL。BC 高准确率、奖励上涨或 self-play 自升阶都不算通过。
有教师覆盖才考虑 DAgger；没有恢复教师时 RL 可独立探索，但不能许诺 DAgger 自动补齐。
若任务闭环持续坍塌，先否定当前表示/采样协议；预算到期对冻结外部考官无收益就停本配置。
公开数据/教师与新模型、训练流程、增量分别归属。合同：`LEARN-01/POLICY-01/EVAL-01`。

**D．最终市场出口的统一约束优化（低预算局部候选）。**
V53 已有镜像现金差排序、对手库存暴露排序和双方供给影响估计；泛泛“考虑对手”并非新增能力。
新问题限于最终出口：不同的双方库存/订单情景、购买屏障、现金前缀、仓容和后层覆盖一起处理；
初版保留田间动作与商品数量，离线求解后只部署固定规则/表。第一步应是固定对手订单的一回合
乐观改善上界，而非先写预测器；上界很小、可观测信号不能识别机会或收益来自漏算后处理就停止。
跨回合上界不能直接相加当可实现利润。这尚不能解释 §2.3 的四败，也不足以担当夺冠主线。
开源底盘上的自研市场增量单独记账。合同：`MECH-01/OPP-01/POLICY-01/EVAL-01`。

### 2.5 两档资源与选择依据

本轮硬件清单（确切时间/命令见可行性证据）确认 Ryzen 9 7945HX、16 核/32 线程，
约 16GB RAM、RTX 4060 Laptop 8188MiB；项目 venv 未安装 torch，未验证 GPU 训练链或安全并发。
**本机档**：当前考官/家族矩阵先解决比较对象问题，随后优先 A 的小批可执行变异；D 只给有限诊断预算。
**额外 GPU/服务器档**：A 与 C 可比较收益/成本，B 为它们提供对手分布；CPU 采样、RAM 和 GPU 更新要分别测。
不要求先造完整高速引擎，也不能把多 GPU 自动换算成更多 Python 环境对局。

预算公式为 `完整局数 × 实测单 worker 耗时 / 有效并发 + 更新 + 独立确认 + 导出`。
2026-09-19 已保存旧面板约 5–7.78 秒/局/worker；用 5–8 秒作算例，6000 局为 8.3–13.3 worker 小时，
理想 4 并发为 2.1–3.3 小时；10 万局为 139–222 worker 小时，尚未计训练/确认。
这不是 V53 实测或样本量建议；16GB RAM 下不能按 32 线程承诺 32 worker。
V53 内嵌末七拍模拟器不支持完整赛季；公开 C++ 高速引擎仍未独立审计。
官方 `clone()` 未复制 `info`、策略模块状态也不随环境自动快照；后缀加速须先证明环境与双方策略同轨。

选择依据是可执行新策略的产出率、独立增量和总代价，不是算法名、负案例数量或先前投入。
当前仍需补恢复链、冻结控制和每张卡的效应/预算门；仅审视矩阵不自动授权连续基础卡。

## 3. 已决定但未合入的后续证据

以下均为本机独立 Git commit 上的已决定卡，不新增执行权限。复查用 `git show <commit>:<path>`；
路径前缀为 `src/agent/experiments/results/`，表中列后缀。

| 卡 / 分支 | 固定 commit | decision 路径 | 结果适用范围 |
|---|---|---|---|
| 23 / `exp/win/market-order-policy-layer` | `422e80d` | `market_order_policy_layer_20260921/decision.json` | 小额现金正增益未过注册资助线；未证明胜率增益 |
| 24 / `exp/win/bc-ppo-tape-executor` | `d6f3450` | `bc_ppo_tape_executor_20260921/decision.json` | BC 学生严重偏离教师闭环产出；本卡未跑 PPO |
| 25 / `exp/win/ppo-executor-paired-gain` | `c656662` | `ppo_from_bc_executor_20260921/decision.json` | 被测 PPO 候选失败；训练对手协议缺陷须随结果披露 |
| 26 / `exp/win/shaped-horizon-ppo` | `ecbb1ad` | `shaped_horizon_ppo_20260921/decision.json` | 被测 shaping 未修复长程生产；同一训练对手缺陷 |
| 27 / `exp/win/onpolicy-distillation` | `58dce02` | `onpolicy_distillation_20260921/decision.json` | 教师在学生状态可标域不足；止于聚合前 |
| 28 / `exp/win/final-route-selector` | `f54c793` | `final_route_selector_20260921/decision.json` | 仅三条独特尾段，小额收益未过资助线；未训练学习器 |
| 38 / `exp/win/idle-feed-capacity-census` | `c4b51cc` | `idle_feed_capacity_census_20260921/decision.json` | 入口在第 12–29 天连续持现金 >5000 而日支出 <500，但小麦/肥料取货几乎不缺货（787.25 单位尝试、仅 0.75 短缺）、FEED/FERTILIZE 从不因缺料失败、零牲畜逃逸 ⇒ 闲置资本不是可买输入的缺口，无候选 |
| 序号待定（并行分支已占 38–41）/ `exp/win/town-drain-price-path` | `de8019f` | `town_drain_price_path_20260921/decision.json` | 142 场实景录像：报价=可见库存代入曲线的读数 9/9 精确，但"用城镇抽取外推价格"对日内预测零项胜出 ⇒ 价格桶先验不注册；副产品是抽取速率与逐日带幅表，带幅集中在奶/草莓/羊毛的季尾且**属于不卖的人**（同一批录像里我方奶收尾均价 2.9 对更早最高 201） |
| 待定 / `exp/win/bc-ppo-atomic-sim` | `8a3b544` | `bc_ppo_atomic_sim_20260922/decision.json` | 无记忆原子克隆：市场订单动作类型 0.892（地板 0.42）可学、工人动作类型 0.299（地板 0.165）不可学；trunk ×12 仅 +0.05 ⇒ 缺的是状态里的计划，不是宽度；S2 起不跑 |
| 待定 / `exp/win/clone-plan-identity` | `a6989f5` | `clone_plan_identity_20260922/identity_ceiling.json` | 把磁带身份与位置装进观测后：**查表**在 16 局未见种子上把工人动作类型做到 0.9997（地板 0.1653），注册口径的学生只有 0.3054 ⇒ 注册门判负；04:25Z 探针更正：换架构（每槽非线性混合 + 步 one-hot，74,844 参数）同一教师到 **0.7436**，所以 0.3054 只是"这套架构 + 120 轮"的读数，不可读作表达力上限；见 §4 |

序号说明：本表止于第28卡，第29–37卡已决定或已合入但未在此登记；第38卡按注册顺序暂计，
`exp/win/bc-ppo-atomic-sim` 与 `exp/win/clone-plan-identity` 两张 RL 线卡按注册顺序暂计为第39、40卡，合入时由本文件统一重排。

跨分支资产只在选择性集成并复核协议后才能成为 main 依赖。第28卡注册文本存在
“下界 >0”与“均值 +2000”资助口径差异，后续比较必须先解释，不能改旧阈值追认结果。

## 4. 当前卡与阻塞项

### 4.0 第66卡登记（卡号暂定，并行会话会重排）：一拍只改一个动作，理论上最多能挣多少（`CARD-SINGLE-STEP-DEVIATION-CEILING-20260927`，lane `learning`，分支 `exp/win/single-step-deviation-ceiling`）

| 卡 | 状态 | class | method_family | decision_scope | deployment_form | 预算 |
|---|---|---|---|---|---|---|
| CARD-SINGLE-STEP-DEVIATION-CEILING-20260927 | 已判定收口 `DECIDED_CEILING_NOT_OBSERVABLE` | FOUNDATION | SEARCH | CRITICAL_NODE | COMPILED_RULES | 12 季实录 + 模拟器内 1,348,757 次替换；引擎配对 24 局 |

**为什么现在问这个**：操作者定的下一自研形状是"扎实磁带 baseline ＋ 关键时刻小而快的决策件"。但连着三张卡都死在同一件事上——**够得着的机会太少**：肥料每季看见 194.4 次可施局面只有 3.2 次那个单位是空的（1.65%）、番茄 719 步里只有 23 步"有活又有空人"、畜群与卖法七条臂最好一条 +5/簇。这三条都是**在磁带留白的地方加规则**。本卡问的是另一侧：**如果不留白、直接把磁带某一拍换成别的合法动作，理论上最多值多少钱**。这个数决定最后三天投给"节点决策件"还是投给槽位与交接。

**量法（G0 先自证仪器）**：① 用上线那份 `56575557` 行为体（重建哈希 `d84bb60b0547`）在带次 8800-8811 录 12 季完整动作流（现有 `tools/fastsim/refs/` 已被 gitignore 清空且钉的是旧"Git 入口"策略，必须重录）；② 每季先证 `rollout.exe` 把**未编辑**的原流跑到引擎自报的双方终局现金**逐位相同**，不过的种子剔除并报告；③ 对第 t 拍的每个工位/订单槽，从当拍真实观测生成合法备选（18 个单位动词里状态允许的、四个方向、背包里的取放、市场上"删一单/改量/挂一件仓里有的卖单"、以及整拍删成 PASS），前缀与后缀原样保留、对手那半不动，只换这一拍，取终局金币最优。④ **同位置随机合法备选的最优值同时算**：三万个候选取最大本身就是正偏的，只有"择优最大 − 随机最大"才是可归因于选得对的部分。

**判据（钉死，不看结果再改）**：以"**受控超额**"的每季中位数比 **+2,000 金币/季**；不到就记 `DECIDED_SINGLE_NODE_CEILING_BELOW_FUNDING_LINE`，节点接管这一族**不建就关**；过了还要看**可观察性**（只用线上代码当拍看得见的字段能否把高收益节点与普通节点分开，AUC 报每个特征与特征集），分不开则 `DECIDED_CEILING_NOT_OBSERVABLE`，同样不授权建造。种子活下来不足 6 个 ⇒ `NOT MEASURABLE`，不报数。

**边界**：不训练、不建模、不改任何门槛与生产默认值、不读封存带、不打包不上传；替换只发生在模拟回放里，真实引擎只用于录参照与抽查 3 条赢流（24 局配对）。**一拍的天花板不代表多拍接管**（那是另一个对象、另一个界），报告里必须写明这一条。合并、tag、槽位归操作者。

**2026-09-27 06:3xZ 判定收口 `DECIDED_CEILING_NOT_OBSERVABLE`**（产物 `src/agent/experiments/results/single_step_deviation_ceiling_20260927/{ceiling_report 的等价物 ceiling_summary.json, decision.json, echo.json, channel_check.json, control_artefact_check.json}`）：
- **G0 PASS，12/12**：`rollout.exe` 把 12 季未编辑原流跑到引擎自报双方终局现金**逐位相同**；`as_recorded`（同一条拼接路径、动作原样）在**每一季 719 个节点上增益恰为 0**，共 8,628 个对照，零违例。
- **G1 天花板大得离谱**：一季里挑**一拍**换成别的合法动作，raw 最优中位数 **30,264 金币/季**；用本季自身扰动零假设（同季、同备选数的期望最大）校正后仍 **22,413 金币/季**，是 +2,000 资金线的 11 倍。全季中位节点是 **−11,623** ⇒ 盲改一拍平均亏 1.2 万，择优才赚。12 季合计 639 个节点校后仍过线。
- **但这条线判的不是"有没有上限"而是"可不可观察"**：门槛 0.65 的 AUC 在**登记的那套零假设**下被 `alternatives_at_node` 以 0.7582 跨过——查下来这是**我自己仪器的假象**：该特征同时出现在统计量与其基线里（校正减的是"抽 k 次的期望最大"，k 就是它本身），于是它预测的是自己的校正。改用**按备选数分层**的同款零假设后，该特征落到 **0.5004**，全体可见特征最高只有 `winner_stands_on_plant` **0.6108**（日历类最高 0.5745）⇒ 不过 0.65。仪器已就地修：`write_report.py` 现在两套对照并列输出，判决只读分层那一套，`control_artefact_check.py` 留作复现。门槛、择优比例、"可行动特征"定义一字未动。
- **机制证据（这才是真实结论）**：24 局引擎配对里 **12 条最大赢流逐条与模拟器终局现金差 0.0**、参照流 12/12 逐位复现录像 ⇒ 数字不是仿真器 bug；但 **12/12 全部改写了小镇解锁的商店集合**，且 `unit5:PASS` 与 `unit5:DIG` 给出**完全相同**的 75,059 ⇒ 这一拍之后世界换了轨迹。结合已钉住的引擎口径（杂草与商店共用 (seed, day) 随机流、除草按空格子逐格抽样），**一拍早段改动的钱主要来自"世界被重洗"而不是"决定变好"**。
- **另一条被改掉的预期**：原以为超额集中在日 0（5 季部分读数里前两名都在日 0）。12 季全量下 **过线节点只有 37.6% 落在日 0-2**，且 12 条最大赢流里 11 条来自**同一季 8808**、8810 一季过线节点为 **0** ⇒ 天花板是**跨季重尾**的，不是"早拍"单一形状。任何"日 0 有宝藏"的叙述都到此为止。
- **这张卡没有说的**：没有训练、没有建模、没有打包与上传、没有读封存带；一拍的界不代表多拍接管的界；`SATURATED_NO_RESOLUTION` 类推断不存在，本卡全部是同种子配对的对照内比较。
- **对组合的结论**：学习线"关键节点接管"这一族**在本卡的界下仍不授权建造**——不是因为没上限，而是因为**上限无法从当拍可见状态指出**，且其量级里混着一条不可归因的世界重构通道。下一步必须是新对象（多拍／意图层接管＋按分层对照重测），而不是在本卡上继续挖。合并、tag、槽位、incumbent 归操作者；同步命令 `git push origin exp/win/single-step-deviation-ceiling`。

**2026-09-22 03:05Z `CARD-CLONE-PLAN-IDENTITY-20260922`（class `FOUNDATION`，lane `learning`，分支 `exp/win/clone-plan-identity`，预注册 `src/agent/experiments/prereg/clone_plan_identity_20260922.json`）判定 `DECIDED_CHASSIS_NOT_STATE_REPRESENTABLE`，产物 `src/agent/experiments/results/clone_plan_identity_20260922/identity_ceiling.json`**：
- **这张卡问什么**：上一卡（第39卡）的原子克隆把工人动作类型做到 0.299，诊断是"观测里没有教师正在播的那盘磁带"。本卡只回答一个问题——把磁带身份和位置装进观测之后，教师行为到底能不能从公开状态里读出来。
- **P0 PASS**：加宽后的特征器在 8 个走查局的 5,744 个决策拍上零缺键（每局 718 拍），纯 Python 前向仍是 4,094 参数、p99 0.66 ms、单局 0.289 s；由观测推得的磁带身份与入口实际所播计划在每一拍一致，唯一偏差就是注册的 648 步收尾换带。
- **P1 PASS，而且不是"够"是"几乎全中"**：只用（磁带身份，步，工位）三件做键的条件频次表，在 16 个未见种子、107,318 个位置上把工人动作类型做到 **0.9997**（多数类地板 0.1653）。P2 读数二再加脚下地块与背包，只到 **0.9998**——脚下地块与背包在磁带内容之上没有额外信息。
- **P3 解释了为什么**：入口发出的工人动作类型与它所播那盘磁带的原始行 **0.9995** 相同（逐计划 0.9975–1.0），也就是说那几处局部修补几乎没有改写磁带内容。
- **P2 读数三 FAIL，这才是这条路线的判决**：同一套加宽字段上训练出的 4,094 参数学生只有 **0.3054**，而注册线是 0.70。它**在自己的训练带上也只有 0.3060**，所以不是过拟合、是表达不出来；把步整数粗化立刻塌掉（精确 0.9997 → 8 步一格 0.1886 → 抹掉步 0.1906）。学生拿到的步只有 4 个平滑相位量，无法寻址 718 行。
- **因此结论是**：这盘教师的行为就是**逐步查表**，而查表内容与包里的 `actions.json` 是同一件东西——克隆它没有净增能力，只是把磁带换个地方存。按注册的标签写 `DECIDED_CHASSIS_NOT_STATE_REPRESENTABLE`，同时必须记明：**这个标签的措辞已被本卡 P1 自己否证**，真实陈述是"状态可表示、给定预算的编码器不可压缩"，二者对下一步的含义完全不同。
- **这张卡没有说的**：没有跑模拟器、没有配对引擎门、没读封存带（1760112–1760127 未动）；不否证"更大/带整数寻址的学生"，也不否证端到端 RL 本身——它只说**以复现这盘磁带为目标的克隆路线**在参数预算内没有可得的增益。
- **注册缺陷（修订 A1 已记在预注册里）**：同一份预注册里 `compute_budget` 写了"不跑训练"，而 P2 读数三按定义就是训练出的学生；执行取了更具体的那句（阈值在看到任何数字之前已钉死），实测代价 27 秒（torch 2.14 cuda，68,928 行 ×120 轮）。两个"看到结果之后才加"的读数（步粗化、用出货前向重算学生）只作解释，不开不合不移动任何门。
- **RL 线现在的处境**：见下面的 04:25Z 更正条 ——"学生表达不出来"这句已被本分支自己的探针推翻了一半，注册门（0.70）仍按原样判负。第39/40卡合起来留下的可复用结论是：查表上限 0.9997 与"未排除架构缺陷的学生 0.3054"是两个不同事实，后者不能当上限用。合并、tag、槽位仍归操作者；本分支未合未推，同步命令 `git push origin exp/win/clone-plan-identity`。

**2026-09-22 04:25Z 对本卡结论的更正（`tools/atomic_clone_craft_probe.py` 六臂探针，产物 `src/agent/experiments/results/clone_plan_identity_20260922/craft_probe.json` 与 `craft_probe_fix_arms.json`；UNREGISTERED_PROBE，不开不合不移动任何门）**：
操作者问"是不是炼丹功夫不到位"，量下来**一半是**。同一教师、同一批字段，只改架构与训练配置：
- 出货前那一步（4,094 参数、120 轮、lr 3e-4）0.3054；同架构 600 轮、lr 1e-3 → **0.3316**（训练不足只值 +0.027，不是主因）。
- 加"步 one-hot"（11,284 参数）→ 0.371；把每槽特征改成**非线性混合**、trunk 32（13,532）→ 0.3782；两者叠到 trunk 64 并把步 one-hot 与混合都给上（74,844）→ **0.7436**，且训练带 0.7345 ≈ 打分带（仍不是过拟合饱和）。查表上限仍是 0.9997。
- **架构正对照**（把标签换成"工位下标是否 <6"这种只看输入的合成分位标签，512 行）：登记的加性每槽路径只有 **0.754**，改成非线性混合后 0.901。也就是说**我方注册的工人动作头连"按工位取一个阈值"都表达不出来**，此前把 0.3054 读成"这盘磁带不可被网络表示"是越界的。
- 探针自己的第一版判读规则也是错的（把"记住 512 行"当作通路自检）：真实标签下的 512 行是"最多 718 步 × 13 工位过一道 10 维瓶颈"，不是 512 个自由标签，低分分不清通路坏了还是函数不可表达。已按"正对照才做通路判据"改写，旧规则连同错因留在脚本 docstring 与预注册修订里，不静默替换。
- **仍然成立的**：注册门是"可出货的 4,096 预算学生必须 ≥0.70"，所有过线臂都在 13k–75k 参数、且步 one-hot 本身（7,190 参数）就已超预算 ⇒ 判决标签不改；被改掉的只是我加的那句"不是没训好，是表达不出来"。
- **06:12Z 这个未答问题已经量掉（`craft_probe_budget_a.json`、`craft_probe_budget_b.json`）**：在 4,096 出货预算内做 2×2（每槽非线性混合 有/无 × 步分箱 86 档/无，trunk 8，600 轮、lr 1e-3，真教师标签）——四格全落在 **0.3162–0.3320**，步分箱不帮忙还略降；同一预算架构的合成分位通路对照也只有 **0.7217**（1.3 万参数混合版 0.901，7.5 万参数才到 0.7436）。原因在预算分配：trunk 8 下订单六个头就要 2,250 参数，占 3,476 的 65%，工人侧只剩约 1.2k。**所以注册门在"预算内把架构做对"之后仍然判负，并且现在有了机制解释：一个 4,096 预算装不下"能寻址磁带的设计网络 + 两个决策层"。**
- **剩下的未答问题**（不作授权）：把预算按决策层拆开（学生只接管工人侧、市场侧仍走规则）能到多少；或者放弃 dense 层、改用编译期查表对象——这两条都要新卡与新预算，不自动开工。


**2026-09-21 20:20Z 现役生产入口与在位线 V53 的差，被两次设计不同的测量夹住了（诊断，不留仪器，命令可复现）**：
- **对打**（同一局互为对手，seed 6296/6297/6298 × 两种座位顺序＝6 次观测）：我方 `main.py` 每次都比 V53 少 **6,199–13,237 金币**（6/6 同号）。
- **同一考官、同 seed 各自独立跑**（king-buy30-sell25 坐 1 号位，读 `farms[0]` 逐日现金）：符号**翻转**——seed 6296 我方 **多** 10,018（103,417 对 93,399）、6297 少 19,573、6298 少 4,726。
- **两把尺子合起来读**：把每日差额排出来，seed 6296 全天最大差额只有 **−532 金币**（第 6 天），第 0–7 天差额都在几百以内；而 6297/6298 的差额**只在第 25–29 天打开**（−16k 至 −23k）。⇒ 两支部队在前 25 天几乎做同一件事（这与其源码自述同源谱系一致），差值不是产能差，**而是收尾几天在同一市场里的互相挤压**：同局对打时我方被 V53 的收尾出货打到价格上，独立跑时方向随世界而变。
- **因此不能把这条差额当成"V53 有我们没有的机制"**：verb 逐日计数没有给出稳定指纹（6297 第 26 天他们多买 3 件产品、多卖 10 单；第 28 天我方 37 单他们 24 单；第 29 天我方 78 单他们 30 单——同一天里双方谁卖得多并不固定）。而"收尾少卖一点"这个方向已被两条旧测量压住：**终局出口卡**把超量卖单钳到可见库存 ⇒ 8 簇 0/8 为正、均值 −837/簇（丢预订权），**第37卡**长视界卖单前拉 ⇒ 为负。
- **留下的可查问题**（不自动开工）：如果还要在收尾上找收益，未测过的**只剩"把最后一天的量往前挪到第 25–28 天的低谷时段"**这一个形状。**它的首次零局上界作废并记因**：按提交动作里 `market` 的 SELL 报价量累加，得到"最后两天 78,189 件、值 412 万–538 万金币"，而同一局终局现金只有 10.0–10.6 万 ⇒ 磁带里的卖出数量是**请求**、绝大多数没成交（仓里没有、市场吸收不动），三 seed 数字完全相同正是因为入口播同一条带、请求量本就与 seed 无关（**跨 seed 一模一样的读数是仪器在读磁带回声**）。要做这个上界必须逐件数成交，工具是 `tools/market_cash_recorder.py`——它已合入 main（本节此前写"尚未合线"不成立）。
合线这一步因此不再挡路，次序判断本身不变：**先算这个反事实门，达不到千金币级就不开卡**。


**2026-09-21 20:10Z 两条"也许还能自研"的入口也被量掉了（诊断，非卡，无仪器留存，命令可复现）**：
- **终局没卖掉的货**：出货父包在最后一拍自己清算粮仓之后，步 715–718 的 `private.shed` 在 6296/6297/6298/6299 四局**全为空**，只有背包里来不及入仓的 9–58 件（按当拍公开价最多几百金币）。⇒ 出货侧不是"有货没卖"，第35卡指的差额在**产量**本身，这与第36/37卡把卖单放置与销售视界定价为"已在最优侧/为负"一致。
- **把自家 legacy 规划器录成带**：`legacy_main.py`（我们自己的 34 层规划器）与出货入口在同 seed 双座位镜像对打，seed 6296 为 **113,934 对 53,369**、seed 6297 为 **101,292 对 54,041**，两种座位顺序给出的数字一致（4.5 秒/局）。⇒ 磁带底盘在现金上是自家规划器的 **2.1 倍**，"规划器只是被时限压住、录成带就解放"这个想法是反的；仓库里**没有**比磁带更强的自研行为可以录制。复现命令：`make('kaggriculture').run([legacy_main.py, main.py])` 与镜像一次，读 `steps[-1][i].reward`。
- **一条读数陷阱，别再踩**：`observation["farms"]` 是**按座位下标**排列、不随视角旋转（`main.py:56` 用 `farms[observation["player"]]` 即为此故）。我第一版按 `farms[0]` 取"自己"，于是两座位打印出同一个农场的钱，看着像镜像恒等；恒等的其实是**全局第 0 号农场**。终局现金/胜负一律读 `steps[-1][i].reward` 或显式按座位取。


**2026-09-21 19:58Z 选择器补一张普查（`CARD-TAPE-ROUTING-COVERAGE-20260921`，DIAGNOSTIC，分支 `exp/win/tape-routing-coverage`，已判定并停）**：出货入口在第 144 步只查一次表选延续带，而那张表 15 个键**每一个都含 YARN_STORE**；实测 8 局里 **7 局**的第一两家商店里没有 YARN_STORE，于是整季落在从未为它挑过的默认带 plan 0 上（此前文档记的 63.3% 是同一条事实的另一副面孔）。既然默认带承担了大多数局，就必须问它比不在表上的另 12 条带差多少：4 个"无键局"×12 次替换（把候选带写进入口真正读的那个槽，路由决定不变）＝**48 局钉死引擎、双座位全 DONE**。结论是**默认带在四个局上全部不输给任何替代**：最接近的 tape 2 只有 +212 / −161 / −10 / +20 金币（视作打平），唯一的较正读数 tape 10 在 seed 6298 上 +4,850，在另三个局却是 −16,172 / −15,196 / −15,923 ⇒ 按"跨 seed 变号即噪声"判为世界特例。本卡自设 +5,000 线与选择器线既有 **+2,000 现金资助线**（`docs/EXPERIMENT_HISTORY.md:42`）都未过。
**与第20/21/28卡的关系要说清楚**：这三张已经把"在出货库内换带"估过（第20卡 `DECIDED_IN_LIBRARY_SELECTOR_BELOW_FUNDING_LINE`、第21卡价值学习器不敌路由器、第28卡在另一固定尾段库止于资助门），本卡不是新问一个问题，而是按该线"重开须指明新增状态"的规矩补上**那一格状态**——路由表根本没有键的世界；结果是在这一格里复现了第20卡的天花板。
**这张卡没有说的**：没到现金资助线**不等于**对胜率无影响（这条正是选择器自己留下的告诫）；也没有给"不存在的库"定过价——要更多产量只剩"生成新延续"，而那条路 CARD-DRAIN-ORIENTED-LIVESTOCK-PLAN-20260920 量到 −97,334，需要的是新机制，不是新的一行表。产物：`src/agent/experiments/results/tape_routing_coverage_20260921/coverage.json`、`substitution.json`；仪器 `tools/tape_routing_coverage_probe.py`（4 条契约测试，含"表若不再有盲点就要求重述问题"的守卫）；种子用已登记的 6296-6303，**不开新带、不作未见数据声称**。


**没有创建研究卡。** 2026-09-23 02:5xZ 的组合复评是静态证据综合：未运行新策略实验、未读封存 holdout、未切分支、未上传。
`STOP_AND_REPORT` 仍然成立，没有 `PLAN_READY` 的原因写在下面三条的结算里。

**待决问题 1（恢复链）已用现查结掉，并且推翻了我自己 02:49Z 的说法的一半**。
`tests/t0_contract/test_artifact_recoverability.py` 逐行重算：当前在槽两件
（`ART-OSS-PIPE18-20260922` / `ART-OSS-FARMER-WHEAT-20260922`）的归档**已在版本库里**，
且 `package_sha256` 与磁盘字节**逐位相同**、canonical v3 也重算相符 ⇒ 它们是**新克隆可逐字节重建的**。
另有一条已知答案测把 guard 的判决函数跑在真实行上：现在拒绝 restore 的唯一理由是
`artifact is not restore-eligible`，把那一行的 `restore_eligible` 在内存里翻成 true 就放行。
⇒ 缺的是一次治理动作（命名 incumbent + 翻那一面旗），不是一次重建。
其余 21 行指向 `dist/` 的历史归档既不在树也未提交 ⇒ 只有**在槽这一对**具备可恢复性，
"更早的 V53/V50 可恢复"这类旧说法不得再引用。命名与旗标归操作者。

**待决问题 2 的一条真实更新：附录 D.4「支配证书」的账要重记一半。**
D.4 并非从未消费：`CARD-PIPE7-CRITICAL-BUNDLE-SWAP`（2026-09-16）注册并跑了它，
有界生成 114 条日程、全部在 80 ms 帽内完成精确模拟，**零条通过整父已售件数支配证书**，
判 `DECIDED_REJECT_INSTRUMENTATION_NO_DOMINANCE`。但那次的父包是历史设计参考 **Pipe7**，
而且在 fastsim（对编辑流与生成流都逐步位精确、约 1,600 局/秒/核）与逐件收入仪器出现之前。
⇒ 仍然没答的问题精确成一句：**在我们自己的出货入口上，以"逐产品已售件数 ≥ 父包且至少一项 >"
为目标做有界枚举，是否存在这样的日程**；现有第30卡的 fastsim 产物只存了现金、没存逐件数
（本目录 `fastsim_rollout_search_20260921/*.json` 里 `sold/items/delivered` 键为零），
所以这一问要重跑一遍筛选并带上逐件记账，其工具在**未合并的**
`exp/win/fastsim-item-revenue-instrument` 上且 `stats.cpp` 至今是未提交改动。
我不把它登记成卡：第一道门需要先把那条工具支落地，那是建造而非本会话可承诺的预算。

**待决问题 2 的那一格，用第42卡已落盘的读数结掉了大半，没有新跑一局**：
`src/agent/experiments/results/quadrant_plan_regeneration_20260921/layer_capacity_probe.json`
（16 seeds、恒等对照逐位精确）本来就记着每条臂对父包的 `d_produced / d_sold / d_spend / d_revenue / d_money`。
重读：**16 条臂里 15 条把已售件数净减少**（`buy_wheat_seed_half` −1,436.3 件、`hire_minus_2` −1,394.2 件、
`land_add_days11-18` −221.2 件且 −13,250 金币），唯一件数为正的 `buy_fertilizer_x2_days1-10`
是 **+3.1 件/seed 而 `d_produced` 恰为 0** —— 多买的化肥**一都没多长**，只是把已有存货早卖一点
（+323 收入 对 +459 支出 ⇒ −124 金币）。支配证书要求逐产品不退化且至少一项严格更多，
而"总件数严格更大"是它的初等必要条件 ⇒ 那 15 条已被判掉，唯一剩下的候选点自身是负的。
机制与十一/十二/十四~十九卡同一面墙：**固定船员与固定田字顺序下，多买投入会挤掉收割与送仓的活**。
真正还没答的只剩：**以件数（不是现金）为目标做多因子枚举**是否存在支配日程 —— 第42卡那 13,328 局按现金排序、
行里只有聚合 `d_sold`，证书无法据此确认或否证。我不登记成卡：它要先补逐产品记账与按分量筛选的枚举器
（建造），且上面的单因子读数已把先验压得很低。复现命令：读上面那个 JSON 的 `probes[*].mean`/`probes[*].rows`，不需引擎。

**待决问题的其余部分未变**：§2.4 的 A/B/C 已被第30/31/42/43卡与生成线（十四~十九）
分别定价，候选与旧负例的差异见 `docs/EXPERIMENT_HISTORY.md` 各条决定；
已有失败不自动授权下一张相邻试验。新卡须引用 `PROBLEM_MAP.md`，声明 `class`、`submission_capable`、
`distance_to_upload`、输入/输出、代码范围、机制/晋级控制、划分、指标、预算、停止条件和产物；
已消费数据不重新包装成未见验证。

### 4.1 已判定收口的卡（过程细节留在预注册与产物里）

`CARD-PRODUCTION-CHAIN-GENERATION-20260921`（class `PRODUCTION_CANDIDATE`，lane `planning`，
分支 `exp/win/production-chain-generation`，预注册 `src/agent/experiments/prereg/production_chain_generation_20260921.json`，
状态 **`STOPPED_AT_G1_ROUTE_A_CLOSED_FOR_THIS_PARENT_PACKAGE`**（判定见下，产物 `results/production_chain_generation_20260921/decision.json`）。

**G0 结果（18:12Z）**：父包原样对 `king-buy30-sell25` 打 2 个 seed × 双座位＝4 局，
**逐日现金恒等式 4/4 全精确**（每局 60 座位-日、约 4,700 条引擎内金币事件）；
入口终局现金 84,958 / 84,958 / 101,217 / 111,759；**父包自己最紧的一天盘中只留 25 金币**——
这条就是"更早买"必须活下来的余量，也是后面任何现金预测要对齐的标尺。
证据：`results/production_chain_generation_20260921/g0_parent_cash_prefix.json`（含 seed 走查登记与磁带字节哈希口径说明：
Windows 工作副本是 CRLF 的 `978925b8…`，提交内 blob 是 `17d503f2…`，比之前先看清比的是哪一份）。
**G1 第一手测量（18:26Z）**：把关的那两样东西都不是现金模型。
① `tools/method_suite_arms.py:535` 那句关于「BUY_LAND 早于父包、现金付不起」的规则**根本没触发**——
它实现的是「窗口内首笔买地不得早于第 150 步、不得重复」这条顺序规则；对我画的 6 条重写，它报的全是包形状与槽位理由
（「only tape 0 may change」「more than one BUY_LAND inside the window」）。
② 真正写下「25 个候选里 20 个死于保守负现金检查」的是 `tools/expansion_option_extraction.py` 的成本模型。
把它跑在**父包自己那条未改的磁带**上：它在**第 3 步**就报现金 −998,109、终局 **−250,159,857 金币**，
而同一串动作在引擎里 30 天全程不为负、终局 84,958–113,954。原因不是算术保守，是**词表缺项**：
`PLANT`（239 次）、`BUILD_PASTURE`（14）、`BUILD_COOP`（5）不在它的价目里，而它遇未知动词**记 999,999 金币**。
**结论**：那 20 次否决不能当「买不起」的证据，被它关掉的那条路**从未被引擎定过价**；
G1 下一步改用引擎作为唯一现金真源直接跑那 6 条重写。
证据 `results/production_chain_generation_20260921/g1_checker_calibration_on_the_parent.json`。

**G1 第二手（18:37Z，步级重测）**：把同批重写按**处理步**读，答案翻转成"是钱，但只在**那一瞬间**"。
父包在步 151 用 1,114 金币买下一块地；**提前 1 步**仍买得到（当时现金 1,261，终局与父包一模一样 113,954）；
**提前 2 步以上**当时现金只有 976，差 **24 金币**，`_do_buy_land`（pin 1.32.7 引擎第 712 行）**静默拒单**，
那块地整季再没买过 ⇒ 终局 67,439，比父包少 **46,515**。12 条重写里 **11 条丢单**，
但**没有一条**出现过负现金——所以本卡原先按"日终现金是否为负"设的可行性判据是**错的观察者**：
按日读，12/12 全部"可行"。另一个早期猜测（目标行被十单上限挤掉）也被测掉：那些行本来就是空的。
⇒ **钱确实是墙，但墙是按瞬间算的**；要把承诺往前挪，必须同时把**收入**往前挪，这不是估值精度问题，是重排问题。
证据 `results/production_chain_generation_20260921/g1_engine_feasibility_of_earlier_purchases.json`。

常驻仪器：`tools/cash_prefix_audit.py`（+ 4 条契约测试），移植 `tools/market_cash_recorder.py`（+ 2 条），
`tools/joint_forward_edit.py`（+ 5 条契约测试）。

**G1 判定与收口（19:05Z）**：按预注册的停止条件 1，**路线 A 对这个父包关闭，生成器一行都不写**。三层理由：
① 被审的那道检查不是现金模型（词表缺项，见 18:26Z 那手），所以它当年拒掉的 20 条不能当"买不起"；
② 换上引擎当唯一真源后，12 条重写里只有 1 条真把那一笔买到了手，其余 11 条静默丢单——**不足 3 条**，判据落在关闭那一侧；
③ 顺手把这条判据补严（第 3 条修订）：本卡的"可行"必须包含**被挪的那笔订单真的成交**。
原写法（双座位 DONE ＋ 每日现金不为负）会被拒单直接满足——引擎把拒单吞掉，现金反而全程为正。

**判定之后的一次事后探针（`19:0xZ`，不算任何门，也不改判定）**：
`tools/joint_forward_edit.py` 问的是"把地和付它的钱一起往前挪，能不能绕过那堵墙"。
答案是**能挪到，但要付别的东西**：一步（行 149）三颗种子全部在第 150 步买到地，代价是同排原本靠这笔羊毛钱的
小麦／奶牛／肥料采购各掉 1–3 件，终局现金 **+13,454 / −13,683 / −36,441**；两步以上钱还没到手，
三颗种子全部丢地，终局 **−46,681 / −44,918 / −69,526**（行 144–148 三个数字一模一样）。
两种"提前一步"要分清：18:37Z 那手只挪地，命中的路由磁带在第 149 行本来就有羊毛可卖，所以终局不变；
这一手连钱一起挪，反而把同排别的采购饿掉。
另外量到一条**入口静态事实**：`main.py` 在第 144 步按前两家商店选磁带、第 648 步再改一次，
所以 144 行之前的行**所有对局都播 0 号磁带**——探针第一版按 0 号磁带的行号去改全部 13 条，
结果 11 条磁带根本不会播到那些行，这一版已改成"每条磁带按自己的行改"（`tests/t0_contract/test_joint_forward_edit.py` 钉住"移动不增不减订单"）。
**为什么就此停手**：一块地从第 151 步到终局值 44,918–69,526 金币，摊到 567 步是**每步约 100 金币**；
而这把尺子在同 seed 配对下三颗种子的标准差已经是 **24,980 金币**（其中一部分还是被挤掉的采购，不是抽样噪声）。
一步的量级比这把尺子低两个数量级，要读它就是 6.2 万对（1σ）到 39 万对（80% 功效）＝钉死引擎上约 57/360 核时，
位精确快筛档跑得动但按合同只筛不升——所以"把已有订单往前挪几步"这条通道是**被效应量与判定成本关掉的**，
不是被一次亏损关掉的。
证据 `results/production_chain_generation_20260921/posthoc_joint_forward_edit.json` 与 `decision.json`。

**这张卡留下的组合判断**（合同、门链、修订全在 `src/agent/experiments/prereg/production_chain_generation_20260921.json`）：
- 当年关掉路线 A 的那道"保守负现金"检查**从未具有定价能力**——它不认 `PLANT`/`BUILD_PASTURE`/`BUILD_COOP`，
  遇未知动词记 999,999 金币。所以"25 个候选里 20 个买不起"这句话不是证据，任何后续卡都不得再引它作依据。
- 用引擎重测"把一笔采购往前挪"：可行性是按**瞬间**的现金决定的，出货磁带里买地的钱来自**同一行的、索引更靠前的卖单**，
  所以"挪地"和"挪钱"是同一个动作的两半，做全了会挤掉同排别的采购。
- 可达收益上界：一块地从买入到终局值 4.5万–7万金币，摊到每步约 100 金币，
  而本仓库同 seed 配对终局现金三 seed 标准差已经是 24,980 金币 ⇒ 读出百金币级均值要 6.2 万个两座位簇（1σ）
  或 39 万个（80% 功效），在判定门要求的钉死引擎上约 57 与 360 核时。
  位精确快筛档能便宜跑到这个数量，但它按合同只筛选、不授权晋级。
  **这条通道是按"效应量 ÷ 判定成本"关掉的，不是被一次配对亏损关掉的。**
- 由此剩下的问题不再是"有没有被误禁的链条"，而是"能长出更多产量的父包在哪儿"——那属于组合层决定，归操作者。

**收口后给操作者的组合判断（19:22Z，不是新卡，不是授权）**：非 RL 这条线里，能用"不新增产量、只重排既有工作"表达的通道已全部定价完毕。仍未被任何一张卡**联合**量过的那一条是：**雇工规模与分给它的工作同时决定**。它的邻居（逐条核对过原文）：
- `CARD-JOB-ORDER-RESEQUENCING-20260919`：同一批活换顺序做，走路合并省 **10.89%**，对 25% 门，**P0 不过线、不建造**（`docs/history/planning.md:555`，决定段 `:539`）。
- `CARD-TAPE-SEQUENCE-EXECUTOR-20260919`：保留录音活序、只把"去哪块地"交给活状态，可回收 **1.26%** 工人回合（预注册线 8.0%，逐条 1.12%–1.96%），**P0 不过线、不建造**（`planning.md:633`、`:672`）。
- `CARD-DRAIN-ORIENTED-LIVESTOCK-PLAN-20260920`：修好的派发＋标定过的收入线，G1 实测 **−97,334、0/16 正簇**，原文把死因写成"离线日程→磁带这个抽象本身"（`planning.md:1389`）；该"永久关闭"后经维护更正为**只覆盖被测的那套计划/执行组合**（本页 §1 与 `docs/EXPERIMENT_HISTORY.md:32`）。
- 雇工规模单边只出现过一次 `backlog_crew`（2026-08-15，day 5..24 有维护积压才抬 `hire_count`）：train seeds 120..127 双座位 **2 胜 0 平 6 负**、Wilson95 [0.071, 0.591]，出货为 false（`docs/history/foundation.md:393`）。**注意这条打在 legacy 政策层上，配置的正是 `src/agent/params/*.json`，与出货磁带入口不是同一个 agent** ⇒ 它既不构成对部署入口的否定，也不构成对雇工通道的定价。

**这条通道在本轮被已有的量死，不需要开卡（19:38Z 追加）**。"多雇的手有没有活可干"拆成两个具体机制，都是空的：
1. **雇工从来没被钱拦住**：父包整季 260 笔 `HIRE`（seed 1700003 那局 276 笔）**全部成交、零拒单**，整季雇工共花 3,630 金币；引擎侧也没有日薪或维护费——`kaggle_environments/envs/kaggriculture/kaggriculture.py:702-710` 只有 Fibonacci 一次性扣款，`:880-882` 每天日终清空 `hands` 并把 `hires_today` 归零。所以"给雇工提前留钱"这条路不存在，**我约两小时前的猜想（雇工被静默拒单 ⇒ 排好的活没人干）当场作废**。
2. **磁带里没有多余的工作可派**：普查把 86,808 个工人回合分了类（`docs/history/planning.md:618-633`）：干活 48.7%、走路且在缩短距离 43.7%、原地等待但后面还有活 5.8%、白走 1.3%、**干等（后面已无活）只有 0.5%**、被挡/不可达约 0.0%。⇒ 现有船员几乎被排好的活填满，多雇的手没有已录好的工作可接；"给它们造新工作"正是第19卡实测 −97,334 的那个"离线日程→磁带"抽象。
3. 顺带核对了一件形式：磁带每行的 `hands` 条数与现场船员**逐步相同**（41 步短局里 5,5,…,0,3,3… 两边对齐）⇒ 我第一次那把尺子报出的"249 个没有工人的手位"是**读错了一行**（`steps[t].action` 记的是上一行提交的动作），不是丢掉的活；按"两把仪器不一致时先证明它们在测同一件东西"的规矩收回。

⇒ 上面两个可选项里 **① 已被证据消掉**：非 RL 这条线不需要"雇工规模＋派工"卡，剩下的只有 ②——把增量交给 RL 线，或换一个能长产量的父包。**这一步仍需要操作者决定，我不自动开工，也不自行换基。**

`CARD-EPISODE-CORPUS-TIERING-20260927`（class `FOUNDATION`，lane `learning`，分支
`exp/win/episode-corpus-tiering`，预注册 `src/agent/experiments/prereg/episode_corpus_tiering_20260927.json`，
状态 **`DECIDED_CORPUS_SIZE_IS_BOUNDED_AND_INFORMATION_IS_THE_CONSTRAINT`**，
产物 `src/agent/experiments/results/episode_corpus_tiering_20260927/{inventory.json,decision.json}`
＋ `.research/episode_corpus_tiering_20260927/{crawl.json,scan.jsonl,probe.json}`）：
- **这张卡回答什么**（操作者四条指令里的第一条与第三条）：公开回放**能不能按时间/质量分层**、
  以及"要不要把训练数据扩到 30 万局"这句话在算术后还成不成立。零引擎局、不训练、不建模。
- **仪器是新的**：仓库此前**没有任何一件被跟踪的产物带 episode 日期**（旧语料清单 90 局 `created_at` 全为空串）。
  官方每日数据集的文件清单带 `name/size/creationDate`，且 episode id 随日期单调 ⇒ 59 次只读列表调用拿到
  每日最小 id 括号，**实测 59 天严格递增、零重叠** ⇒ 2,473 个本地载荷里 2,470 个定到具体日期（99.9%），
  覆盖 **17 个日历日**（08-05 与 09-05/07/10…09-26）。
- **G0 全绿（判"能不能信"用）**：1,101 个载荷 sha256 与 `replay_catalog` 已登记值**零不匹配**；
  每局 rewards 与引擎末步现金逐位相等、步数等于文件自报 `episodeSteps`；
  720 步 × 2 席全部落进三类（返回动作／裸默认／非活动）且**分类和等于位置数**；两席命名率 100%。
- **规模事实（这条直接否掉"扩到 30 万局"）**：官方档案到 09-26 共 **40,306 局 / 1,258 GB / 58.0 M 个 (观测,动作) 位**，
  截止前还能再出约 **2,200 局**（≈596 局/日）。⇒ **30 万局是全部存在的公开局的 7.4 倍**。
- **但"第三方教师比例"要看从哪儿取**：我们货架上 2,437 局里只有 **30.1%** 两席都不是我们自己——
  这是**我们收集方式**的产物（按自家提交去收局）。机械抽样（某日清单里 id 最小的 35 局）给出
  **35/35＝100% 第三方** ⇒ 按下载预算算，每一局都是外部教师：
  **每局 1,436 个可学位、每 GB（清单口径）约 44,300 个可学位** ⇒ 1M/5M/20M 个可学位分别只要
  **696/3,482/13,929 局＝23/113/451 GB＝1.2/5.8/23.4 天量级的公开 feed**。
  ⇒ 结论不是"数据不够"：**档案天花板 ≈5,788 万个第三方可学位，我们手上有 350 万个位置（其中第三方约 105 万）**；
  瓶颈在"哪些局能教会学生它没学的东西"，与 `docs/history/learning.md:136`"缺的是信息不是样本"同向，
  但现在这条**带价目表**。
- **H1（越晚越强）判否**：16 个日历日上的日梯——赢家现金 **+72/日（se 347，t=0.21 平）**，
  局内胜负差 **−284/日（se 164，t=−1.73 方向为负）**；且 08-05 中位赢家现金 **117,048** 高于 09-05 的 **101,524**。
  ⇒ **越晚的局并不是打得越好**：官方索引里 670→2,967 的上升是**选手评分标度**在动
  （论坛 731215 staff 口径：每日集按双方平均评分排序后截断 20 GiB；本卡另用索引自验 58/59 天 ≥19.9 GiB、
  单局体积 15.8→37.2 MB ⇒ 每日局数下降纯粹由体积涨造成）。
- **两个"质量轴"排的不是同一件事**：raw 现金 vs 同日相对位次 Spearman **0.984**（同一天内归一化几乎不改变次序），
  但 raw 现金 vs 局内胜负差只有 **0.183** ⇒ 钱多不等于赢得多，**选教师必须先声明要哪一轴**。
- **H3（奖励稀疏）判否且方向相反**：日 5/10/15/20/25 时现金与终局现金的秩相关
  **−0.048 / 0.165 / 0.347 / 0.611 / 0.834**；日 5 之后还要走的钱中位 **98,769**，而终局现金四分位距只有 **33,017**。
  ⇒ **这一季是"后段定胜负"**：早放的日级价值标签与回报几乎不相关（日 10 只有 0.165），
  任何"日 10 之前定价"的形状都缺依据；RL/蒸馏的价值标签必须放在 **日 20+**，或直接把分段做在后半程。
  这与第66卡（一拍最优超额里 12/12 改写商店集合＝世界重洗）与外部论坛 738619 独立卡点
  （"critic EV 高但转不成前半程 rollout"）三件事同向。
- **本卡没有说的**：没有跑引擎、没有训练、没有排名任何两支队伍；日期梯只覆盖 16 天且带标准误，
  "平"不等于"没有变化"；探针样本是**部分的**（早段日 24 局完成、晚段日 11 局，1.04 GB／注册上限 1.5 GB，
  停机决定与理由写在预注册修订 A2 与 `probe.json`）。合并/tag/槽位归操作者。

### 4.2 第38卡收口：城镇抽取速率与价格路径普查（2026-09-21 23:3xZ，零引擎局）

`CARD-TOWN-DRAIN-PRICE-PATH-20260921`（class `DIAGNOSTIC`，`submission_capable=false`，lane `market`，
分支 `exp/win/town-drain-price-path`：prereg `7f5c924` → experiment `de8019f`；预注册
`src/agent/experiments/prereg/town_drain_price_path_20260921.json`，产物
`results/town_drain_price_path_20260921/{census.json, decision.json}`）
判 **`DECIDED_PRIOR_NOT_USABLE_NO_GAIN_OVER_PERSISTENCE`**：无候选代码、不授权上传、价格桶先验不注册为消费者。

覆盖：本机存好的 7 个 reference 队列各取 28 局（按 `EpisodeId` 从小到大），共 **142 局、102,240 个观测**，
零解析失败，全部 `module_version=1.32.7`（全库 610 局也逐局扫过版本，都是 1.32.7 ⇒ 版本过滤没有悄悄丢东西）。
train/validation/holdout 按 `sha256(EpisodeId) mod 4` 划分（72/32/38 局），阈只在 train 上读，holdout 只读一次。

- **报价的充分性成立**：九种商品在 51,840 个 train 观测上，"观测价 − `market_price(商品, 可见库存)`"的残差**精确为 0**，
  两个座位读到的市场字典**零次不一致**。⇒ 线上不需要价格模型，需要的是价格**预测**——而预测这条路是空的。
- **抽取速率是固定的、不是买方池**：无单的镇上拍，实测中位抽取 = 单品店 2 件、多品店 1 件、镇中心每 24 步每种 1 件，
  与源码 `kaggriculture.py:736-747` 逐条对上。全场库存只在 `I0=10000` 上下 745 以内浮动（小麦 9,255–10,501），
  **肥料从未低于 10,000**（没有任何商店买它），并有 1,195 个观测停在 $1 地板；羊毛有 **5,494/51,840（10.6%）** 个观测在 $1 地板。
  ⇒ "市场吸收不动"这个说法要改口径：真正的压价来自自己那批单的逐单位锁步，不是买方池容量。
- **日内价格预测打不过"沿用上一拍报价"**：day-ahead 平均绝对误差与沿用上一拍的比值最好也只有 CARROT 0.65、TOMATO 0.73、
  MELON 0.85，其余 ≥1.0（小麦 1.10、羊毛 1.39、草莓 1.42、奶 1.84）⇒ 注册的两倍门 0/9 通过。
- **但带幅不是零，而且高度分商品、分季段**（每拍中位价差 ×6 拍/天，下表为**六个日桶里的最大值**，比季均值偏乐观，逐桶表在 `census.json`）：
  小麦/胡萝卜/蛋/番茄/甜瓜/肥料全季 **0**；**奶 0→22.5% 基准/天、草莓 0→20–25%、羊毛 0→6–21%**，且奶与草莓是单调上行（全场产量低于城镇抽取，库存一路往下）。
  ⇒ 预注册的"三样以上 ≥5% 就重开卖时点族"这条**按字面触发了，但结论是不重开**，理由见下一条。
- **这条带幅对我们的底盘不可收集，方向甚至是反的**：同一批录像里，seed 6296 我方**收尾把奶卖成均价 2.9，而它更早的最高价是 201**（草莓/羊毛同理，羊毛有 10.6% 的观测停在 $1 地板）——
  在那几种薄商品里**我们自己就是边际卖家**，场上那条"城镇抽取把价格顶上去"的斜率是我们的出货把它砸下来的。
  已登记的收尾卖单上界卡（`endgame_sell_ceiling_20260921`，20:3xZ）算出"把晚卖的量前移"的上界 +11,232/局，**它自己写明假设零市场冲击，因此只是上界不是预测**；
  随后 `exp/win/endgame-clip-release` 把这个前移真打配对，判负。⇒ 两个方向都测过了：推迟（本卡的场带幅 + 第37卡前拉判负）与前移（上界 +11,232、实测判负）都不给钱。
  **卖时点族仍然关闭**，本卡把"为什么关"从"我们没测到带幅"改成了更准的一句：**带幅存在，但它属于不卖的人**。
- **仪器上的两个真缺陷（已原地修）**：一、录像里 `steps[i].action` 与观测行的配对——最初按"第 i 行动作驱动第 i 拍到 i+1 拍"读，
  结果每局有 58–91 个"双方都没下单"的拍次市场库存**上涨**，而源码里只有成交卖单会加供给（`:660`）；正确配对是第 i 行动作驱动
  `obs[i-1]→obs[i]`，改后 142 局**零次违反**（本仓 §4 里 19:38Z 那段已经撞见过同一件事，这次是把它数死并钉进测试）。
  二、第一次实现把抽取直方图的嵌套层写丢了，被 t0 测试抓住。契约测试：`tests/t0_contract/test_town_drain_price_census.py`（9 项，含配对、节拍、恒等门）。
- **预注册的两处改写作废说明**：改写在读过任何一局之前——① 把预测器写成公式并加入"按可见店铺表外推抽取"这一支；② 把门禁视界定为日级。
  均记录在预注册文件 `amended_at` / `amendment_reason` 字段里。

**留给组合的问题（不自行动工）**：卖时点两个方向都关之后，`endgame_sell_ceiling` 那条"奶收尾均价 2.9、更早最高 201"的读数剩下的含义是**产量结构**：值不值得为最后那几十件奶/草莓保留投入，取决于这些商品的**边际成交均价**，不是它们的最高价。要回答它需要把逐 item 的"成交件数 × 成交均价"按商品排出来（第35卡那台 `market_cash_recorder.py` 在 `exp/win/parent-chassis-day-verb-attribution` 上，尚未合线）——**先由操作者定合线与优先级，我不自动开工。**

### 4.3 第39卡收口：开源天梯仪器复核与按行为折叠重发榜（2026-09-25，G0/G1 零新局、G2 160 局）

**问题**：操作者怀疑"所有开源代码天梯赛第一"这条读法的真实性与正确性。复核结论：**仪器诚实，读法不诚实**。
- 真实性（已证）：第一名载荷与公开 notebook 抽取体只差 CRLF→LF 与末尾 3 行 `agent.__name__`；
  缓存 4/4 局重跑现金逐位相同；独立重算与落盘报表 2456/2468 对完全一致；引擎两 venv 都是 1.32.7 且字节相同。
- 一个前置事实：`tools/oss_ladder.py` 与它的两份守卫测试**在任何 ref 上都不存在**，是主工作树的未提交工作副本；
  `origin/main` 上那份只有 209 行。本卡第一动作就是把它落到分支上。

**六处仪器修改**（每处先写失败测试）：`behaviour_classes` ＋ `behaviour_class_fidelity`（以互零差入门、
以共同第三方定级，未过级的类不折叠）、`resolution_floor`（**逐段同意率而不是尾段同意率**）、`coverage_flags`、
`select_seed_band`、`independent_measurements`（镜像座位相同只算一次）、`payload_source`（目录包过去无法被选中）。

**重发榜（G1，零新局）**：14 个行为等价类全部过级 ⇒ 面板 118 → **89**；公布的第一名仍是第一
（折叠 13.761；只用可分辨边 13.019，地板以上 **32 胜 0 负**）；但**公布榜的第 2 名与第 3 名是同一个行为**，
折叠后头部顺序变成：shepherds-ledger、melon-threshold-squeeze、population-robust-economy（＝旧 2、3 名合并）、
2965-master-hybrid；面板 90 个节点（含首次入库的 production）。逐节点覆盖一进闸门，这张榜就自我判为
`INSUFFICIENT_GRAPH_DENSITY_NOT_A_RANKING`（6 个节点对手数 < 20%，最少 16 个）——这是诚实状态，不是修好的榜。
**实测分辨率地板 500 金币**：250–500 段跨波段同意率 53%（等于猜），≥500 为 100%（753 对）。

**未见带（G2，6456-6463，160 局＝81 次独立测量）**：公布的第一名**没有复现**——它对该折叠第 2 名
**3 胜 5 负、−937/簇**（937 > 地板，是方向不是噪声）。这条方向在两个波段里是一致的（旧带 −386、新带 −937），
所以准确说法是：**第一名的第 1 不是赢第 2 名赢来的，而是靠它把其余场子赢得更多**；对兄弟包只赢 **+13 金币**（地板以下 ⇒ 同一水平）；
melon 包输第一名 5,188 却赢折叠第二名 14,103 ⇒ 再次证明差额不跨对手可加。
**production 首次进榜**（`118f1ca60b4d`）：对四个公开行为**每对 0 胜 8 负，−12,059 ~ −14,323/簇**。

**判决**：`DECIDED_BOARD_ORDINAL_NOT_REPRODUCIBLE_ON_SEEN_BAND`。"天梯第一"这个序数此后不得引用；
可引用的是"该家族在地板以上无败绩"与"我们的出货入口落后公开层约 1.3 万金币/簇"。
证据：`replay_catalog/references/oss-ladder-2026-09-25-collapsed-all-bands.json`、
`...-band6456.json`、`src/agent/experiments/results/oss_ladder_behaviour_collapse_20260925/decision.json`。
**留下的口子**：单波段报表没有内部第二半 ⇒ 地板读作 None，需要一条"把已登记地板带进本次报告"的接口；
`unresolved/<sha>` 的出处解析未动。
**不自行动工**：是否据此换槽、是否把公开层并入我们的入口，归操作者。

### 4.4 第47卡收口：melon 克制层归因与叠层组合门（2026-09-25，G0-G3 全跑完，判负）

`CARD-MELON-COUNTER-STACK-20260925`（class `PRODUCTION_CANDIDATE`，`submission_capable=true`，
`distance_to_upload=` 两道门（组合过 500 地板 + 严格配对发布门），lane `oss`，支 `exp/win/melon-counter-stack`，
预注册 `src/agent/experiments/prereg/melon_counter_stack_20260925.json`，带次 7216-7231 / 7232-7247 / 7248-7263）。

**问题**：三代 48 簇面板量到 `melon > population > v53 > melon` 的环之后，操作者要求检验的假设是
"v53 里存在一个专门克制 melon 的模块，消融能挑出来、叠到别的底盘上就能同时赢三家"。
**判定 `DECIDED_FAIL_NO_SEPARABLE_COUNTER_AND_COMPOSITION_GATE_NOT_CLEARED`**（产物
`src/agent/experiments/results/melon_counter_stack_20260925/{G0_variants,G1_layer_ablation,G2_side_effect,G3_composition,decision}.json`，
3,936 局、0 错误 0 非法）。

1. **底盘结构先量清**：v53 与 melon 有 89 个同名顶层对象，其中 **83 个逐字节相同**；v53 真入口是 `_e363_agent`（不是 `agent`），population 是 `v15_submission_entry`，melon 才是 `agent`。⇒ 我原先"按 `def agent` 数层"的仪器是错的（把 37/38 臂报成"入口变了"的假缺陷），已改成按入口形状取层（v53 47 / melon 29 / population 57 / pipe18 53 层），G0 对 186 个单层消融变体全部通过"编译＋导入＋入口 callable 不变"。
2. **没有载体层**：76 个单层消融里 11 个推动 ≥500，但**消掉最狠的一层（v53 L20，−2,124）后 v53 仍领先 melon ＋2,694**；**六层一起消**才把 +3,084 打反成 **−5,812**。
3. **副作用规则没触发，但不需要它来否证**：22 个"载体 × 受害者"比较里"消掉后对 population/pipe18 反而涨 ≥500"= **0 条**；那六层是 v53 的**通用承重件**（同一次移除对 population −2,762、对 pipe18 −2,416），而 melon 早就在跑同名对象 ⇒ **"把克制件叠到 melon 上"没有指称对象**。
4. **组合门直接不过**：以 melon 为底盘、去掉它对 v53 自伤的末端层构造两臂，结果两臂**都输给 melon 自己（−301、−872）**，且比 melon 输得更远（对 v53 −3,512、−3,900，基线 −2,669）。`accepted_arms: []`。
5. **本卡最有用的副产品是仪器精度自检（阶段 0 该做而此前没做的事）**：同一对逐字节相同的包在六个独立 16 簇带上读作
   **−3,018 / −3,154 / −3,378 / −4,818 / −3,084 / −2,669** ⇒ 极差 2,149、**单带 sd 754**、六带合并 SE 308。
   ⇒ **500 金币地板比一把带次自身的散布还小**；本卡 500-1,500 量级的"载体"名单在方向上可信、在数值上不可信，
   要把 500 金币的增益钉到 2 个标准误需要约 **9 个带次（≈144 簇、每次比较约 4,600 局）**，2,000 金币约需 2 个带次。
   同时**撤回**本会话内一句表述：把 +3,482/+3,166/+4,938/+4,818 说成"四次复现一致"是错的——**一致的只有符号**。
6. **对"叠加增益模块"这条路的含义**：这一对的强弱不由可移植模块承载，而由"同一套共享底盘 + 各自 2-3 个末端层怎么互咬"承载。
   还剩的层级杠杆只有 melon 自己的末端层，而要给它定价必须换成**多带次设计**，不该再开第四张单带卡。

**仪器与纪律沉淀**：`tools/oss_layer_algebra.py`（enumerate/ablate/ablate_many/graft，graft 对"读供体私有状态"的块直接拒绝出文件）
＋ 9 条契约测；`tools/oss_ladder.py` 新增 `cluster_margins()`（唯一权威的"每簇差值"读取，含 swapped-sides 与 mirrored-seat 两条判别测）
——本卡两次读数丢失都源于驱动脚本自己重写这段逻辑，已收回到一处。**不改任何他人分支、不上传、不动槽位与 incumbent，
6480-6487 与全部封存块仍未读。**

### 4.5 第49卡已判定收口 `DECIDED_FIRED_NOT_FUNDED`：把 V49 的现金校验嫁到 v53 的提前卖放行点（`CARD-OSS-BASE-SINGLE-LAYER-TRANSPLANT-20260926`，2026-09-26 登记）

- **为什么是这张卡**：操作者 09-26 裁定"在开源基座上改动就算自研、出路是微调不是另起"。对象不是新想的，
  是 09-25 普查欠的账（`oss_mechanism_portability_20260925/portability_matrix.json`：4 层"有≥1个合法宿主、
  跨底盘移植证据 0 条"）。合同 `src/agent/experiments/prereg/oss_base_single_layer_transplant_20260926.json`。
- **在场矩阵先于任何引擎局**（`presence_matrix.json`，0 局）：4 层 × 5 母包 = 20 组 ⇒ 缺失 0、**已带且已调用 15**、
  部分带 5，而那 5 组是同一个缺口 `_e346_funded`（v53/v45/v50/pipe18/melon 各 0 次出现）。
  依赖可达性再砍掉 v45 与 pipe18（没有 `_adv_future`，去那儿＝动两层）⇒ **唯一臂 = `_e346_funded` → v53**（母包字节 `20fe549dd457`）。
- **候选件**：`grafted_v53_main.py`（`1b53ca4184d3`，6502→6538 行，只加 30 行）。语义照抄供体调用点：
  v53 第 3548-3568 行把第一笔计划卖单 protect 住、**不做任何现金校验**；嫁件加上"手里的钱是否覆盖未来几拍计划支出"，
  覆盖则放行。母包其余字节不动。
- **G0(a) 已知答案已过（按登记的宽度补跑）**：母包 vs 逐字节副本 → **4 考官 × 3 簇 × 双座 = 48 局，12 簇配对差全部恰好 0.0、
  sd 0.0、719 拍、0 异常拍**（`g0_known_answer.json`；登记时先跑的 1 簇烟测记在 `.research/probe/known_answer_smoke.json`，
  宽度不足是当时的问题，已在同一张卡内补齐）。
- **G1 形状门已过（只等于"没回退"）**：4 簇（7464-7467）对 pipe18 均值 **−42.8 金币/簇**、sd 145.4、se 72.7、
  单侧 95% 下界 **−162.4**、2 正 2 负；触发计数一局 **放行 271／拒 280**，母包提前卖 11 拍 32 件 → **15 拍 40 件**。
- **跑 G2 之前先写的算术天花板**（不是事后解释）：这层每局至多多挪 8 件、且只在 3 拍窗口内挪 ⇒ 要 +2,000/簇
  需每件 ≈+250 金币的"早卖 3 拍"价差，而这些商品单价是几十金币量级 ⇒ **预期 G2 读近零**。
- **G2 一次性判定（已过，判负）**：7480-7495 × 4 个字节钉住的考官（pipe18、melon、v45、v50）× 双座 × 两臂 = 256 局，
  产物 `g2_funding.json`（0 异常拍、全部 719 拍跑满）。**64 簇配对差：中位 +9.5、均值 +20.5、簇间 sd 124.7、se 15.6，
  单侧 95% 区间 [−5.1, +46.2]，36 正／21 负／7 恰好为 0**。逐考官（均值／中位／单侧下界）：pipe18 −6.7／+20／−91.6
  （被单簇 −732 拖住，故中位仍为正）、melon +27.1／+4、v45 +45.8／+29（下界 +6.1）、v50 +15.8／+3.5。
  **门槛是 +2,000/簇的单侧下界 ⇒ 判负，差 2,005 金币；se 只有 15.6 ⇒ 真效应若为 +2,000 会在 127 个标准误外被看到——
  这是量出来的零，不是功效不足。**
- **判定 `DECIDED_FIRED_NOT_FUNDED`**：机制确实满负荷开火（仪器保留 128 局/臂中的 6 局计数器，这 6 局放行 188-261 单、
  拒 290-363 单，即被问到的卖单里约 2/3 被拦；对照臂的计数器里根本没有 `_E346_REPORT` 这个键 ⇒ 报告只可能来自嫁件。
  64 簇里只有 7 簇逐位相同 ⇒ 动作流真的变了），
  但它改的是"同一件货早卖三拍"的**净流**，结算只有几十金币。这与跑 G2 前写死的算术天花板一致，也与第47/48卡
  "强弱由六层共同承重、没有可移植的克制件"从移植这一侧独立复现。**本卡不产生上传候选，G3 未触及。**
- **registry 已回写**（`strategy-module-registry.json`）：新增父包 `V53`、新增状态 `NO_MEASURED_GAIN`（装配队列与组合池都
  不再收它，`queueable: false`、`reason: measured_without_gain_at_the_bar`），并落 `funded_forward_sale_release` 一行，
  数字全部由 `g2_funding.json` 机械读出。契约测试 2 条新增（9 passed）。
- **这张卡没有说的话**：它没有说"v53 上没有能挣钱的改动"，只说"这一层在 v53 上不挣钱"；没有测多周窗口的预算化
  （`_e346_funded` 在商店揭示步 144..648 处截断，跨窗口不记账）；封存块 7496-7527 一字未读。
- **血统查证（在任何金钱结论之前）**：`adoption_scan.json` 扫 12 支 Ahmed v5x 包，`_e346_funded` **在 v50-v57 全部 0 个定义**，
  包括标题就叫 funding-order 的 v54/v55/v56/v57 ⇒ 我们嫁接的是**该作者 V49 之后就停止发布的实验**。
  按操作者裁定这仍算"开源基座上的改动"，但**不得称其为新机制**；作者弃用它本身是一条负先验，与上面的算术天花板并列。
- **仪器结论（会影响别的 lane 的读法）**：`tools/oss_layer_algebra.py` 的 `layers()` 只把名叫 `agent` 的包装层算作层
  （V49 32 个 / 共 144 个模块级 def），`graft()` 只把块**追加到文件末尾**、不改调用点 ⇒ **辅助函数级移植用那台仪器
  既做不出也测不出来**，"移植臂与基座逐位相同＝惰性"那次判负的机械成因在此，不在机制。
  补出来的能力是 `tools/oss_layer_graft.py`（锚点唯一＋宿主必须已定义被调用名＋AST 可达性＋编译自检），
  9 条契约测试；配对仪器 `tools/oss_graft_paired_play.py`（每局重新 import、缺座位即拒、逐拍查 error），4 条契约测试。

- **预算**：本卡共 320 引擎局（G0 48 + G1 16 + G2 256），上限 1,600；带次只用 7464-7467 与 7480-7495，
  **封存块 7496-7527 一字未读**。
- **组合判断（本支没有 `PLAN_READY`）**：两条"开源基座＋单点微调"的通道现在都有配对数字——本卡的"窗口内放行闸门"
  与第50卡的"买入上限／对手反应"（`exp/win/oss-compose-purchase-control`，32 簇、单侧上界最高 +355）都结算为几十金币。
  按 `AGENTS.md` 的组合规则，下一动作是 **STOP_AND_REPORT 加一次组合批准**，不再自动登记第三张非生产卡。
  剩下唯一没被量过的把手是**整季净买入水平**（不是每回合动作面），它需要新合同与新带次，选择权归操作者。
### 4.6 第55卡收口：把在库选带这条问句问到尽头（2026-09-26，2,960+ 局，判负）

`CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926`（class `PRODUCTION_CANDIDATE`，`submission_capable=true`，
`distance_to_upload=` G1 信号门 → G2 资助门 → G3 发布集，lane `learning`，支 `exp/win/large-label-tape-value-model`，
预注册 `src/agent/experiments/prereg/large_label_tape_value_model_20260926.json`，
标签带 960048-960143／新带 960208-960271〔**一分未花**〕）。

**问题**（沿用第20/21卡关闭时留下的那句"重开须指明新增状态"）：把标签量从 32 簇提到 **96 簇**（14 臂 × 双座 = 2,688 局）、
估计器从 ridge 换成深度 3 的梯度提升树，能否在**只改 step 143 一个计划下标**的形状下，
从"哪盘带比父包自己的路由多挣"这一格里取出 ≥ +1,000/簇 的样本外信号。

**判定 `DECIDED_REJECT_NO_SIGNAL_AT_THIS_LABEL_VOLUME`**（产物
`src/agent/experiments/results/large_label_tape_value_model_20260926/{labels.jsonl,features.jsonl,stage1.json,model.json,linear_control.json,transfer_check.json,overlay/,stage0_memory_probe.json}`）。

1. **G1 读数**：24 个留出簇、逐簇 out-of-fold、step 143 ⇒ 均值 **−666.2** 金币/簇（簇 sd 2,357.7、SE 481.3、单边 95% 下界 −1,457.8），
   正簇 **2/24 = 0.083**，中位 0.0，触发率 0.5；门槛要求均值 ≥ +1,000 且正簇占比 ≥ 0.25。
   **单边 95% 上界只有 +125.5** ⇒ +1,000 是被排除的，不是"没测够"；这不是低功效判负。
2. **两条控制同时读**：ridge 控制 −137.2（正簇 0.083、触发 0.167）；**step 69 模型根本不触发**（触发 0.0、均值 0.0）。
   同一批留出格的**后见天花板 +4,344.3/簇** ⇒ 收集到的份额 **−15.3%**：天花板一直在那儿，不是没东西可追。
3. **注册标签要就地打折（同第43卡那条教训的用法）**：判决名写的是"没信号"，实测**有信号**——
   逐 (格, 臂) 预测误差主模型 **7,345.5** 对 ridge **7,793.1** 对"一律预测零"地板 **10,660.2**（624 对，比地板低 31%），
   且**十三条臂的优劣排序跨带迁移 ρ = 0.955**。缺的不是信号，是**能被信号装进去的正余量**：
   十三条冻结延续带在留出带上**全部输给父包自己的路由器**，最好的 `plan0` 也只有 **−1,690.5/格**（全体范围 −12,934.9…−1,690.5、sd 2,801.6），
   而它在拟合带上的排名就是第一（拟合 −1,579.8 ⇒ 乐观度只有 +110.7）。
   ⇒ 换更强的估计器、加字段、把 96 簇再加一倍，都是在锐化一个**无物可预测**的预测；
   而 13 路 argmax 取噪声最大者，把"什么都不改"的 0.0 拉成 −666.2（这就是输家诅咒那一项）。
4. **交付形态不因判负而欠账**（这一条是本卡真正的产出）：`tools/tape_value_overlay.py` 把拟合表编译进**出货形状**目录
   （`main.py` + 父包字节 `actions.json` + `LICENSE.txt`，只有 3 个文件、只用标准库），
   并在钉死考官下**双向**证明：守卫关闭时 8/8 格动作流与父包**逐字节相同**；强制开火时**恰好**在父包本会另走路线的 8/8 格偏离
   （期望集合由该世界商店对 + `SHOP_PLANS` 反推，不是"差不多"）；随包字段提取器与采集库在真观测上逐字段相等。
   整季只多一次表调用 **0.045 ms**（对 1,000 ms/回合），残缺观测回落父路由。
5. **G0(d) 那格欠账当场补齐并留下根因**：2,688 格全部把峰值内存记成 unknown，A/B 证明是
   `GetCurrentProcess` 未声明 `restype=HANDLE` ⇒ ctypes 把 (HANDLE)-1 截成 32 位、API 回"句柄无效"（`ok=0`）。
   修好后同一 harness 在 4 worker 下实测**每 worker 峰值 max 174.4 MB／中位 154.7 MB**（低于 400 MB 加 worker 规则），
   且探针 8/8 格**复现了已存标签**（顺带成为整张网格的确定性旁证）。
6. **预算要如实报超**：实际 **3,005 局** 对注册"约 2,984"（超 21 局 = 0.7%）。两个原因都写进产物：192 局的特征捕获没被注册那行预算列到，
   叠加件的接线证明跑了三次（73 局，对约 40 的额度）——因为第一次发在预注册承诺不读的带次上，第二次挪回标签带，
   第三次是为了让产物里的"这批种子属于哪一类带"由带次**推导**而不是我手写。**新带 960208-960271 的 256 局一分未花**，全部封存块未读。

**对组合的含义**：2026-09-20 重开的 RL 专项至此**四条入口全部带数字关闭**（第27卡＝标签在自己走到的状态上饿死；
09-22 两卡＝教师本身就是逐步查表；09-25 真交互＝−2,712/簇、0/64；09-25 公开头部克隆＝闭环只到教师的 2.8%；
本卡＝在库选带没有正余量）。"**在 13 盘已出货磁带里挑一盘**"这个问题不再是 HELD，它是关闭的。
仍**没有**证据说"这个环境学不出东西"——被否的是这几种具体形状，而 +4,344/簇 的后见余量至今没被任何状态可达的选带器拿走。
按组合规则（连续判负之后不得自动标 `PLAN_READY`），本文件当前**没有** `PLAN_READY` 卡；
下一步只能是 `STOP_AND_REPORT` 或操作者点名的换对象入口（"能表达田块动词布局／带整数寻址的策略对象"那张新机制卡仍未批）。

**2026-09-27 更正本段的时效**：上面两句只描述第55卡收口当时的那一刻。现在组合层的唯一就绪卡是
**§4.18 的路线卡**（操作者点名，不是自动标注，因此不违反那条组合规则）；"田块动词布局／带整数寻址"
那条新机制卡仍**未批**，且已被 `docs/CLOSED_AXES.md` 的布局行与"39 个已解锁地块恒为 0"的普查限制，
要重开须由操作者裁定。

### 4.7 第58卡已判定收口 `DECIDED_STRONGEST_PUBLIC_OBJECT_IS_EXTERNAL`：把 09-26 新到的公开代码走完整入库流程并重打天梯（`CARD-OSS-ARRIVALS-REFRESH-20260926`，lane `oss`，分支 `exp/win/oss-arrivals-refresh`）

- **只问一件事**：这轮新到的公开代码里，有没有比本地已有考官更强的对象；以及榜一那半（Rairo Mukamuri）有没有抄这轮新到的件。预注册先于任何结果性运行：`src/agent/experiments/prereg/oss_arrivals_refresh_20260926.json`。
- **入库（合同管道 `discover → capture → extract → audit → probe`）**：10 次抓取里 4 次能解出可加载的 agent —— `abhinav0370/cha22-agent`（主包 `127ed3e62988`）、`statma/kaggriculture-herd-safe-sale-window-race-ca25`（`c4b72e64aced`）、`haideptry/the-shepherds-ledger-herd-safe-sovereign`（`9352d53d4a37`）、`statma/kaggriculture-tetsutani-demand-preserving`（`939c445771d8`）。其余 6 次是 `no_agent_extracted`／`no_single_notebook`，记为"没解出东西"，不当 0 分。修好这条要用的三件工具缺陷：`tools/kaggle_cli.py` 把非 ASCII 输出打成崩溃、`tools/open_source_lineage_ingest.py` 与 `tools/audit_open_source.py` 各自找 kaggle 可执行文件（见 `5014425`）。
- **查重（DAG）**：图谱 178 → 188 节点、359 条边。本轮 10 个抓取节点里 **1 个匹配**（`statma/…race-ca25` 与图内已有节点同主包字节或同行为摘要），**9 个无匹配**。这条"无匹配"的覆盖面必须一起读：图里 188 个节点只有 **21 个带主包哈希、6 个带行为摘要**，所以"跟谁都不一样"仅指"跟这 21 个不一样"。`tools/build_oss_lineage_dag.py` 新增 `classify_captures`（此前新抓取节点是孤立节点，"是新品还是抄谁"这个问题在图上根本问不出来），并把覆盖面随判决一起落盘；契约测试 3 条在 `tests/t0_contract/test_oss_lineage_dag.py`。
- **重打天梯（面板）**：登记带次 `260906110-260906117`（`tools/check_seed_band_free.py --strict` 读出 FREE 后才用），7 支两两对打 = 21 条边、336 局、0 报错 0 非法。逐边判定用新算器 `tools/oss_panel_edge_statistics.py`（`oss_ladder report` 只给均值，门槛要的是逐簇中位＋簇 sd＋SE；簇差直接取 `oss_ladder.cluster_margins`，不重写镜像座位规则），门槛照 `AGENTS.md`：|中位| > 500 金币 **且** > 2×SE。
- **量到的强弱**：`shepherds-ledger-herd-safe-sovereign` 6 边 **4 胜 0 负 2 未分辨**，且三支考官全过门 —— 对 `pipe18` **+1,188/簇**（sd 1,115、se 394、7胜1负簇）、对 `v53` **+873**（se 367、6/2）、对 `v45` **+2,614**（se 1,233、8/0）。另两支各只过一条边：`tetsutani-demand-preserving` 对 `v45` +3,999（8/0），`cha22-agent` 对 `v45` +4,269（8/0）；`race-ca25` 对 `v45` 中位 +2,302 但 se 1,282 ⇒ 未分辨，且输给同门的 sovereign −1,157。考官之间：`pipe18` 对 `v45` +5,009（8/0）过门；`v45` 对 `v53` 中位 −3,822 且 **8 簇全负**，却因一簇 −27,131 把 sd 顶到 8,542、se 3,020 ⇒ 判"未分辨"。这条要留着：门槛取中位与 2×SE 的交集是**保守方向**，单簇离群会吞掉符号一致的边；本次不为此挪门槛。
- **榜一那半抄没抄**：把 4 支新到货放进本地库重扫 `episode-113645812` 座位 1（Rairo Mukamuri 侧，109 个候选、719 步逐拍比），判决 `NO_LOCAL_PAYLOAD_REPRODUCES_THIS_SEAT` ⇒ **没有证据说它抄了这轮新到的开源件**。最接近的是同作者的 `haideptry/the-2965-master-hybrid-engine` 66/719 与新到的 sovereign 70/719，都只是"接近"，不是复现（只有 0 处不匹配才算）。扫过的 109 个里 8 个是加载失败，其 `compared_steps` 为 0，没被当成"0 处不匹配"。
- **这条读数买到什么**：G-A 那句"本地池"的定义变了——池里已测得最强的公开件不再是 `v53`，任何后续候选的必测边要加上 `9352d53d4a37`；而 G-B 对"我们自己的候选"仍未满足（我们没有候选）。同时它把"公开顶层是循环的"再证一次：过 `v45` 这条边的三支里，两支对 `v53`/`pipe18` 未分辨。
- **产物**：`src/agent/experiments/results/oss_arrivals_refresh_20260926/{captures.json,edge_statistics.json,seat1_payload_scan.json}`、`replay_catalog/references/oss-arrivals-2026-09-26b.json`（带 `captured_at`/`source`/`kind`，并在 `not_claimed` 里写清它不是排名、不是晋级、不是全池）、`replay_catalog/references/oss-lineage-dag.json`。
- **本卡没有说的**：没测 `melon`／`population-v15`／我们自己出货的线，所以 sovereign 不是"全池第一"；没做任何闭环比赛、没上传、没动槽位；对手座位那条只证否了"抄本轮新到的件"，没证否"抄了我们没有的公开件"。

### 4.8 第58卡 B 阶段（操作者追问后加登记，跑前注册）：本地池里到底有没有"全胜者"，以及环在不在

- **问题与规模**：登记带次 `260906120-260906127`（`check_seed_band_free --strict` 读出 FREE、缓存内 0 行）上 8 支对象两两配对 = 28 边、448 局、0 错 0 非法；门槛与资助线照 A 阶段不动。产物 `src/agent/experiments/results/oss_arrivals_refresh_20260926/stage_b_edge_statistics.json`，外部证据 `replay_catalog/references/oss-pool-cycle-2026-09-26.json`。
- **环被直接量出来了（一条三边全过门的环）**：`ahmedberatozer/…v53-opening-signature@20fe549dd457` 赢 `goodpjw2008/…melon-threshold-squeeze-2749@a46d3f67db60` **＋2,544/簇**（7胜1负簇）→ melon 赢 `pipe18` **＋14,582**（8/0）→ `pipe18` 赢 v53 **＋659**（8/0）。算器 `tools/oss_panel_edge_statistics.py` 里的 `find_cycles` 只认三边全过门的三角形，未分辨边不参与，所以这条不是噪声拼出来的。
- **没有任何一支打赢全部本地代码**：`9352d53d4a37`（本轮新到的 sovereign）7 边 **1 胜 0 负 6 未分辨**（唯一过门的边是赢 melon ＋2,859，8/0）；melon 4 胜 3 负；`population-robust@98df1455ad92` 与 `v15-market-stack@d6565929be52` 4 胜 1 负；v53 只有 1 胜却输 5 边。
- **A 阶段那条"干净扫过三考官"没有复现**：同一条 `sovereign vs pipe18` 边，A 阶段是 ＋1,188（se 394，7/1）过门，B 阶段新带次只有 ＋359（se 290，6/2）＝未分辨。⇒ 换带次买到的仍然是撤销，与第51-52卡的结论同向：**500 金币以上的单边证据必须在第二条带次上重跑才可用**。
- **我们已上线的那版就是同一 kernel 的旧字节**：`80b97ae30c0f` 是 nb1（提交号 `56506970`）里 `main.py` 的哈希（见 `docs/SUBMISSIONS.md` 的 upstream identity 段）。新旧直接对打 **中位 −258/簇（0胜7负簇，未过 500 地板）＝量不出增益**；反倒是旧版赢 melon ＋2,679、赢 v53 ＋709（8/0）。⇒ "把作者今天这版换上去"在本地判据下**不是强度动作**。
- **顺带抓到的两处身份卫生问题**：`98df1455ad92` 与 `d6565929be52` 在 8 簇上终局差**逐簇精确为 0**（对 melon 的边也逐位相同）⇒ 同一玩家的两个上架标签，09-21 那次查重没归组；`3a6f9948ab10` 这个上架标签指向内容哈希 `a46d3f67db60`（`name_matches_content: false`）。
- **给操作者的判断**：G-A 那句"打赢本地池"今天有了可引用的反面证据——**本地池内不存在全胜者，且存在实证的环**；同时"赢下本地池"本身也不覆盖榜上打赢我们的那份（它不在 109 个本地候选里）。

### 4.9 第58卡 C 阶段（操作者判"去重没做"后加登记并就地修）：查重以前看不见自家上线过的字节，所以一支"新公开件"其实是我们上线代码的新版本

**这一步的起因**：我把 `haideptry/the-shepherds-ledger-herd-safe-sovereign` 当成新到的公开件打包并给了上传命令。它不是新件：它就是 09-24 上线的 `56506970` 同一个 notebook 的新版本。操作者的规矩由此定死：**只有新的最强代码才上传，其余都免**。

**为什么会看漏（两条都是仪器/台账缺陷，不是判断力问题）**：
1. `replay_catalog/submission_artifacts.json` 里**没有** `56506970`／`56506987`／`56575557` 三行（原 29 行最后一条登记到 09-23 的 v15）。任何按登记表做的查重对自家最近三次上线都是瞎的。
2. `tools/open_source_lineage_ingest.py` 的"去重"只在本批内部按哈希分组（`dedup.main_sha256` 只列 len>1 的组），从来没有拿去过的东西和"已上线/已在库"比。

**已在本支修好**：
- 补齐三行登记：`ART-OSS-NB1-SHEPHERDS-LEDGER-20260924`（member `80b97ae30c0f`、上游 notebook 字节 `8ca23c1b8622`、指纹 `fingerprint_v1:070fe31bbf1c38ce:93c8f446551f1742`）、`ART-OSS-NB2-2965-HYBRID-20260924`（`661d35ff8512`…）、`ART-OSS-MELON-CHASSIS-POPULATION-LATE-TAKEOVER-20260926`（`d84bb60b0547`、指纹 `fingerprint_v1:09a9e72fbc7cb743:b9fdbf95fe5a4aba`）。每个哈希都是从 `dist/` 归档与 `.research` 里存下的 notebook 重新算出来的，不是抄文档；重算值与 §上线台账 09-24 那节引用值逐位相同。三行都写 `restore_eligible: false`（归档未提交进 Git），线上读数取 `2026-09-26T12:48Z` 只读 CLI 列表：`56506970` 1923.0、`56506987` 1900.8、`56575557` 1399.8。
- 入库工具新增"新旧判别"：读登记表＋上线台账（两个源，台账命中而登记表没有就报 `registry_gap`）与血缘图，给每份抓取一个结论：`ALREADY_SHIPPED_BYTES`／`UPDATED_VERSION_OF_SHIPPED`／`ALREADY_IN_LOCAL_LIBRARY`／`NEW_BYTES_NOT_PREVIOUSLY_HELD`／`NO_LOADABLE_AGENT`。抓取不再匹配到自己刚被并入血缘图的那个节点（这条也是实测出来的）。
- 契约测试 `tests/t0_contract/test_open_source_intake_novelty.py`（7 项）：用真登记表把这次那支复判成 `UPDATED_VERSION_OF_SHIPPED`；字节等于已上线件的要按哈希命中；只在台账命中的要报 `registry_gap`；真没见过的才算新；并把当天这张抓取表的结论逐条钉住。

**09-26 这批 10 份抓取的结论表**（`src/agent/experiments/results/oss_arrivals_refresh_20260926/captures.json` 的 `novelty` 段，重跑命令 `python tools/open_source_lineage_ingest.py --score-index src/agent/experiments/results/oss_arrivals_refresh_20260926/captures.json --out 同路径`）：

| 抓取 | 解出的 main 哈希 | 结论 |
|---|---|---|
| `haideptry/the-shepherds-ledger-herd-safe-sovereign` | `9352d53d4a37` | `UPDATED_VERSION_OF_SHIPPED`（＝已上线 `56506970` 的新版；对它 −258/簇，未过门） |
| `statma/kaggriculture-herd-safe-sale-window-race-ca25` | `c4b72e64aced` | `ALREADY_IN_LOCAL_LIBRARY`（与 `dmitriigluzdov` 那份同 G0 PASS 摘要） |
| `abhinav0370/cha22-agent` | `127ed3e62988` | `NEW_BYTES_NOT_PREVIOUSLY_HELD`；6 条边只赢 1 条（`v45`＝最弱考官），5 条未分化 |
| `statma/kaggriculture-tetsutani-demand-preserving` | `939c445771d8` | `NEW_BYTES_NOT_PREVIOUSLY_HELD`；同样只赢 `v45` |
| 其余 6 份 | — | `NO_LOADABLE_AGENT`（脚本型或抽不出 agent） |

**判定**：这批里**没有一支"既新又是最强"**。按"只有新的最强代码才上传"，今天不上传任何东西；`dist/sub-shepherds-ledger-herd-safe-sovereign-updated-isolated.tar.gz`（canonical `31c8c0b9b391…`，guard 曾放行）**作废撤回**，之前给你的那条 `kaggle competitions submit` 命令不要执行。上传、tag、合并、槽位仍归操作者。
### 4.10 第59卡（卡号暂定，并行会话会重排）已判定收口 `DECIDED_TRANSFER_HANDLE_BELOW_FUNDING_LINE`：把四场败局点出的"背包→仓搬运节拍"这条手柄在录像里改规则重放，量它值多少钱（`CARD-EPISODE-CAPACITY-HANDLES-20260926`，lane `foundation`，分支 `exp/win/episode-capacity-handles`）

**为什么做这张**：上一轮把 `56575557` 的四场败局逐金币分完账，留下三条"机制形状"的手柄。登记卡之前先按规矩问仪器："这条路你能不能表达？"——三条的答案不一样，其中一条根本问不出问题。

**三条手柄各量到什么**（`src/agent/experiments/results/episode_capacity_handles_20260926/intervention.json`）：
1. **背包→仓搬运节拍**＝新臂 `place_backpack_to_shed`（把空转的 `PASS` 改成 `PLACE <件> <数量>`，其余一律不动；邻仓判定与容量上限**直接引进挚死引擎里的 `_is_shed_adjacent`**，不自己重写，因为写错的后果是"静默零"被读成"不值钱"）。六局各改各的：**−2,412／−1,274／−2,241／−743／−1,728／−835 金币/局，中位 −1,501，0/6 为正**。自检：`control` 臂六局两座位终局现金与录像**逐金币相等**；新臂每局开火 **8–20 次**（所以这是量出来的亏，不是一条没跑的臂）。读数：**往仓里搬得早反而没钱**，而且卖的件数还少了（`113644419` 少 117 件）——录像里的卖出发生在"手上正拿着的东西"，先把产物塞进仓＝把它锁在 `shedCapacity` 那条规则后面。
2. **给被引擎废掉的卖单重新定价**＝**NOT EXPRESSIBLE**：回放里每一条 `SELL` 都是 `[SELL, 件, 数量]`，**没有价格字段**，市场动作里其余只有 `HIRE/BUY_SEED/BUY_PRODUCT/BUY_ANIMAL/BUY_LAND`。也就是说没有任何 agent（我们的或对手的）能"报个更好的价"，这条手柄问不出问题。这不是零，是"仪器不能表达"。
3. **畜群规模与喂食节拍**＝第57卡已在同一把仪器上量过：`harvest_animal_on_pass` **−59/局**、`care_on_pass` **精确 0**。买动物改变的是世界状态，固定对手动作流的反事实重放**不能**诚实定价它——那要活对手配对门，是另一类卡。

**判定与后果**：门是"+2,000/局 且 5 场败局里至少 3 场为正"，实测**符号都不对**，所以**不为这条手柄开 PRODUCTION_CANDIDATE**；+2,000 的资助线不动、不解释成"其实差不多"。**回放侧到 13:0xZ 的总结**：动作流里能被一条规则改掉的决策，已经全部量过一遍，**没有一条到线**（当场卖奶 −3,068、原地收畜产 −59、CARE 精确 0、搬进仓 −1,501、卖价与订单量方向已在前几张关闭）。要再往前走只剩两种动作：**(a) 操作者定截止前槽里放哪两支**（这不依赖新机制），**(b) 若还要机制，只能试"改变世界状态"的净买入/产能扩张类，那必须直接上活对手配对门，不能再用回放定价**。

**复跑**（只读回放、只写 `.research`；6 局 × 2 臂 ≈ 24 秒引擎时间）：
`cd D:/project/Kaggriculture.episode-capacity-handles && python tools/recorded_episode_rule_intervention.py --episode <replay.json> --arms control,place_backpack_to_shed --out .research/capacity/<episode>.json`

### 4.11 夜间到货筛查已判定收口 `DECIDED_ARRIVAL_NOT_STRONGER`：今晚唯一一份"我们手里没有的字节"打不过手里四支中的三支（`CARD-OSS-NIGHT-ARRIVAL-SCREEN-20260927`，lane `oss`，分支 `exp/win/oss-night-arrival-screen`）

**为什么做这张**：09-26 上午第58卡判过"新到的公开件没有既新又最强"。21:05Z 再扫一遍公开内核页（`kaggle kernels list --sort-by dateCreated` 60 条 + `--sort-by dateRun` 25 条），全部 ref 都已在跟踪台账里，但 `dateRun` 里有一份**字节是新的**：`evgendvorkin/kaggriculture-version-31-26-09-bronze-going-up` 与 `kunaldesale2408/kaggriculture-2026-v1` 两个发布者交出同一个 301,971 字节的 `main.py`，sha256 前缀 `1cb28df50353`，与本地 204 份载荷文件逐一比过**没有一份相同**，血缘图里也没有节点。合同管道的查重判决是 `NEW_BYTES_NOT_PREVIOUSLY_HELD`——这是"只有新的最强代码才上传"这条规矩今晚唯一可能的入口，所以跑前登记、跑后再判。

**G0 表达门**：载荷能导入、入口可调用、文件字节与文件名里的哈希逐位相符；160 局全部 719 拍、0 error、0 非法状态；同批 job 无重复局互不一致。

**G1/G2 配对结果**（带次 8720-8727，登记前 `tools/check_seed_band_free.py --strict` 判 FREE，已写入 `do_not_reuse`；一条边＝同一 seed 双座位现金差的均值，双座位不算两个样本）：

| 边（A − B，金币/簇） | 均值 | SE | 同向簇 | 判定 |
|---|---:|---:|---|---|
| 到货 − `nb1-shepherds-ledger` | −4,279 | 630 | 0/8 | 判负 |
| 到货 − `v15-market-stack` | −4,277 | 598 | 0/8 | 判负 |
| 到货 − `v53-opening-signature` | −4,136 | 727 | 0/8 | 判负 |
| 到货 − 在槽件 `56575557` | −2,638 | 4,856 | 3/8 | 未判定（两包不同底盘，散布极大） |

**判定 H2**：不是"没量出来"，是三条判负、零同向簇。按操作者规矩今晚仍然没有可上传的公开新件，不进入打包与发布核验。

**这张真正的产出是第二条：第47卡欠的多带次设计终于有了两条带**。8700-8707 与 8720-8727 两条带覆盖了同样四条自家边，16 簇合并后可与单带对照（`pooled_two_band.json`；逐带均值逐位复现已发表的台账数字，所以合池代码读的是同一批局）：

| 边（A − B） | 16 簇均值 | SE | 中位 | 带 8700 | 带 8720 | 判定 |
|---|---:|---:|---:|---:|---:|---|
| 在槽件 − `v15-market-stack` | +11,475 | 1,907 | +12,368 | +13,804 | +9,146 | 判负 v15 |
| 在槽件 − `nb1-shepherds-ledger` | −4,506 | 1,576 | **−1,098** | −6,092 | −2,919 | 判负，但均值是中位的 4.1 倍＝尾巴撑起 |
| 在槽件 − `v53-opening-signature` | −4,427 | 1,926 | −1,594 | −6,528 | −2,327 | **两带合并后从"未判定"变成判负** |
| `nb1-shepherds-ledger` − `v15-market-stack` | −614 | 315 | −520 | −12 | −1,216 | 未判定（过了 500 线但不到 2×SE） |

**由此强制修正台账两处**（写进 `docs/SUBMISSIONS.md`，不是挪门槛）：其一，槽位矩阵那张表的列名写成"中位"，里面的数其实是**均值**；其二，单带读出的"对现役在槽件只有 `nb1` 一族有过门胜边"是错的——两带合并后 `v53-opening-signature` 对现役在槽件同样是过门胜边。教训与第47卡同源：**单带 8 簇的数值不可引用，只有符号可引用**；这次是同一仪器自己第二次踩在同一条坑上，差别是这回有两条带可以核。

**组合后果**：`STOP_AND_REPORT` 继续成立。内部没有一条手柄的上界过 +2,000/簇（第56、57、59、62卡与对手市场道卡都量过），外部今晚唯一的新字节打不过手里三支。还能动官方分数的只剩"截止时 latest-two 里放哪两支"，归操作者；本卡不打包、不上传、不复原、不改根 `main.py`、不拟排序。

### 4.12 第62卡收口：溢价件 glut 价带的天花板（2026-09-27，零引擎局，判负）

`CARD-PREMIUM-GLUT-CLIFF-20260927`（class `PRODUCTION_CANDIDATE`，分支 `exp/win/premium-glut-cliff`）
在 G0 天花板门判 **`DECIDED_CEILING_NO_HEADROOM`**：没有写候选，没有跑一局引擎局，资金线 +2,000/簇 未挪。

问句是"我们是不是把溢价件卖过了价带、把能挣的钱扔在了桌上"。仪器 `window_ceiling.py` 不再猜库存：
它在引擎自己的入库调用里读出每一件货报价时真正面对的那格库存，于是两条自证是硬的——
**对齐**：按"回合看到的那一行棋盘"复算，25 局我方公开赛季 17,969 个(回合·件)全部命中，0 个不对（第三方 22 局再加 19,193 个，也 0 个不对）；
按原来假设的下标（标签晚一行）复算，单季 3,289 件里错掉 2,030 件。这条规则已写进
`docs/REPLAY_GOVERNANCE.md`：**任何按步归因都要先把成交对回它那一回合看到的棋盘**，否则每天最后一拍会被记到次日。
**曲线**：81,668 件里 78,658 件的成交价正是引擎 `market_price` 在该格库存的报价，其余 3,010 件差一格库存——
那是引擎 lockstep 的固有现象（同一轮双方按同一格库存同时报价，再按座位序入库），0 件无法解释。

天花板读数（**24** 季中位数，金币/季，全部按"对手动作与自家产量不变"的单侧反事实；登记臂没有任何一根在 24 季里有 1 季过线）：

| 排法 | 中位 | 需要的额外仓容（中位季） |
| --- | --- | --- |
| 登记臂 A（削到价带内、不放行） | −8,530 | 0…90 格 |
| 登记臂 A＋B（削＋季末倒掉） | −8,470 | 同上 |
| 登记臂 B（削＋一有空位就放行） | −8,775 | 同上 |
| 阈值挪到锚点（arm C 要问的形状） | −7,874 | 同上 |
| 完全不卖过锚点件的"克制版" | −29,238 | 71…336 格 |
| 全部留到最后一拍一起倒 | **+21,862**（24 季里 22 季为正） | 奶 191 格＋草莓 251 格 |
| 一次性倒在最好的那一拍 | **+30,237**（24 季里 23 季为正） | 同上 |

过线的两条为什么不算数：它们要"把整季的货留住"，中位季奶要 191 格、草莓 251 格额外仓容，
而仓容总共 100 格、这些赛季本身就已经用满 100 格；`CARD-EPISODE-RULE-INTERVENTION-20260926`
量过占住这个档位的代价——按住 96 件奶 = −66,060/季。 affordable 档里最大的正数是奶 +2,741（占 32 格），
成本比收益大一个数量级。结构性原因也量到了：价带在锚点之上只有 58 格（羊毛）/75（奶）/61（草莓）/157（甜瓜），
而这些赛季每件要卖 132–450 件——**价带被超订一到两个数量级**，与第38卡"挂单是城镇吸收量的 21–210 倍"是同一件事。
对照实验：同一仪器跑 7 局别人的赛季（14 个座位），"留到田里"的放行规则读 +1,610 中位，而我方座位读 −4,393
⇒ 外面那些磁带比我们的更爱往 glut 里倒，这条通道对我们比对他们关得更紧。

两张顺带跑完的普查（都在 `results/premium_glut_cliff_20260927/reports/`）：
* **回合动词普查**（6 局对 pipe18）：双方每季种 163 对 158 小麦、31 对 36 胡萝卜、33 对 33 草莓、12 对 12 甜瓜，
  雇 265 对 275 手，都买 7 牛 8 羊 2 鹅 ⇒ 农场结构与对手几乎一样。整张表里唯一的结构差是**番茄：我方 0 株，对方 2 株**，
  而对方种番茄那一季卖了 80 件番茄、每件 193 金币。
* **日末溢出普查**：双方每个日末被删掉的件数都是 **0**，且收工时没人还背着货 ⇒
  "我们的货在日末被仓容删掉了"这条解释不成立（仓容确实天天顶到 100）。

**下一步的问句因此换了对象**：输的不是卖法。稳定的大项是小麦件数（每季约少 100 件，而两边种植面积一样）
和一条我们计划里根本没排的产线（番茄：2 格地、100 金币种子、对方跑起来的那一季 15,443 金币）。
那是计划层面的建造，而 `CARD-PRODUCTION-VOLUME-CONSTRUCTION` 收口时**一局引擎局都没跑过**这条产线。
卡序提醒：第60卡（牧群补栏）与第61卡（卖单积压）的收口在它们自己的分支上，合并时逐行核卡序与数字。

### 4.13 第61卡已判定收口 `DECIDED_SELL_QUEUE_INERT_OR_NEGATIVE`：把"卖单要得比仓里多"这条改到只能交付多少要多少（`CARD-SELL-ORDER-BACKLOG-20260927`，2026-09-27 登记并跑完）

**卡号说明**：本支从 `origin/main b61c934` 起手，该处 §4 到 4.6；落地时按 main 现状重排（main 已写到 §4.11）。

1. **本卡是被第60卡的"下一问"引出来的，而那个上界是我自己读错仪器读出来的**：记账器 `_commit_unit` 每成交一件就发一行，
   于是 `sell_aborted_*` 那栏数的是**被拒的尝试次数**，不是"最终没卖掉的件数"——磁带在接下来的回合会把同一笔卖单再发一遍，绝大多数尝试后来成了。
   把这条写明并把字段改名为 `sell_refused_attempts`（同一次运行留下的证据：见下第 3 点），
   **本卡因此不再拿那个 5,043-20,289 金币当上界**，撤回写在 `decision.json` 里而不是只在话里。
2. **三臂（身份＝臂 × 条件 × 镜像双座位平均，登记带 8400-8401 对 pipe18 与 melon，4 簇）**：
   - `cap` 每笔卖单只按当拍真能交付的量要 ⇒ 配对中位 **−6,346**，四簇全负，error 0。
   - `retry` 再加上把差额记进队列、后面有货再补发 ⇒ 中位 **−11,200**，四簇全负，**比只截断更差**：
     它补记的那批货，本来就会被计划自己再要一次。
   - `no_early` 再关掉"提前一拍拉卖单"那一项 ⇒ 与 `retry` 在一簇上只差 5 金币、其余逐簇相同 ⇒ **提前拉单不是被拒尝试的来源**（这条把手是惰性的，
     而且是我把臂改完才发现的，所以建造脚本现在对每一处替换都 assert）。
3. **第一轮三臂是灾难性的 −35,348／−27,012，原因不是机制而是我把分母取错**：引擎在**同一拍先落工人动作、再走市场队列**，
   所以能交付的量是"投影后的仓"（含本拍 DROP/PLACE 进仓的部分），不是观测里那一格起始仓容。
   改用 `projected_shed` 后同一臂从 −35,348 抬到 −6,346，`retry` 的绝对现金从 −45,858 收到 −6,032。
4. **判决**：卖单排队这条路按数字关闭——**没有任何一臂在任何一个考官上为正**，资助线 +2,000 未达且未挪。
   与第56卡那条"市场执行＝量出来的零（拒单双方对称、10 单/拍从未触到）"并不矛盾：那张卡看的是**公开池上的对称性**，
   本卡量的是**把尝试次数当损失去截断的代价**；两张卡合起来说明"卖单节拍"这一层已经没有可吃的金币。
   出货入口字节未变（控制臂 `118f1ca60b4d…`），不上传、不 restore、不合并。
5. **对总目标的直接后果**：对 pipe18 的奶差额是**真少卖 78 件**，而第60卡四条臂（补喂护收、小麦留作饲料、买牛上栏、原地改畜种）
   加上本卡三条臂（截断、补队列、关提前拉单）已经证明：**在这台底盘上，这条差额不可由"多买/多养/多卖"三条路拿到**。
   ⇒ 剩下的可动榜分动作只有槽位（截止 09-30 23:59Z 前放哪两支包），归操作者；本卡把读数重采交上去。

证据：`src/agent/experiments/results/sell_order_backlog_20260927/`（`decision.json` 三臂逐簇数字、`arms/` 三臂源码、
`build_arms.py` 带 assert 的臂生成器、`reports/v2_smoke_*.json` 逐考官结果，含第一轮被分母毁掉的那组对照）。

### 4.14 第60卡已判定收口 `DECIDED_HERD_ROUTE_BELOW_LINE`：把"畜群规模"这条问句做成能走路的建造臂，四条臂全部拿到数字（`CARD-HERD-STOCKING-PLAN-20260927`，2026-09-27 登记并跑完）

**为什么这张卡必须存在**：第59卡只能在录像里改一条动作，它量到"畜群规模输在'建圈舍→从仓拎出来→放上去→每天喂'这段编排"，
但那句话当时无法验证——动作流单点编辑表达不了走路。本卡把这段编排**写进入货入口**（`main.py` 的叠层），第一次让臂真的走到空圈舍上把牛放下。

**卡号说明**：本支从 `origin/main b61c934` 起手，该处 §4 到 4.6；落地时按 main 现状重排（main 已写到 §4.11），本节内容不变。

1. **G0 仪器保真先过**：两支字节相同的出货入口在登记带 `8300-8307` 对 pipe18 跑 2 簇 × 双座位 ⇒ 逐簇差 **0.0、error 0**。
   带次先扫：`tools/check_seed_band_free.py`（带 `KAG_OSS_LADDER_ROOT`）报 7900-7915／8100-8115 **BLOCKED**（被第57/58/59卡占），
   8300-8315／9100-9115 **FREE**；确认带 9100-9115 本卡一分未花。
2. **stage-0 订正了一条被到处引用的预算**：手是"当天内雇"的，日切时 `hands=[]`、背包清空，所以动作预算必须逐拍数。
   订正后每季 **7,164 个单位拍**（此前算成 719），空闲 PASS **508**、雇工 287、FEED 329、CARE 350、畜产收 145、
   建圈舍 19、放畜 18、买畜 12、季末存栏 14、结构格 18、逃逸 3、**未喂·畜日 62**、仓内小麦峰值 37。
3. **把自家一局的差额逐金币拆开（记账器在我方自己 dumped 的局上复现到金币，60/60 日终闭合 ok）**：对 pipe18 输 16,288，
   差额项 **奶 +16,799（全是件数：单价 201-237 两家同）**、小麦 +5,122、蛋 −4,386；**两家都买 17 头畜、花的钱相近**，
   但对手买 12 牛 5 羊，我方买 8 牛 3 鹅 6 羊 ⇒ 每头买价回报 牛 **5,919-6,778**、鹅 1,462、羊 911。
   同一局里**我方卖单被废 104 次对对手 32 次**（奶 14 次）——这条此前没有任何卡量过。
4. **四条臂的判决（身份＝臂 × 条件 × 镜像双座位平均，配对中位差）**：
   - A 空闲拍补喂/补护/补收：2 簇 **−337／−480**，绝对现金 −128 ⇒ **无增益**。原因实测：我方计划本就把 17 头里 16 头每天喂到，
     stage-0 那 62 个"未喂·畜日"是**别人的赛季**。
   - B 小麦先当饲料再当商品（每天日终一次决议，季度买麦上限 240）：**32 簇中位 +5、均值 +125、簇 sd 233、se 41、26/32 为正、error 0**
     ⇒ **量出来的零**（低于 500 分辨地板，更远低于 +2,000 资助线；线不挪）。
   - C 真建造＋上栏（仓里没待放的牛才买 1 头、走到空 PASTURE 放下、每天喂护）：**4 簇全负 −11,979／−30,698／−10,850／−14,575，中位 −21,338（sd 9,248、se 4,624）**；
     计数器证明把手**确实开火**（买 8 头、真放下 7 头、喂 19 次）仍输——**174 拍卡在"钱不够"**：恰在买牛值钱的时点计划正现金短缺，
     且每头牛每天吃掉 1 份小麦，而仓内小麦峰值只有 37。
   - D 把磁带自己的买羊/放羊行原地改成牛：**两局绝对现金 −31,000／−33,000** ⇒ 判负。原因是磁带按它自己的牛数安排放置与卖单，
     原地换成牛后多出来的牛**占住 100 格共用仓容**，日终溢出被引擎删掉——第59卡那条"买了不放＝亏"在大 10 倍量上复现。
5. **本轮真正的产出是一处仪器缺陷与它的常驻检测器**：`walk_step` 以前返回"固定顺序里第一个合法方向"，而不是**朝目标**的方向，
   被重派的工人在场上绕圈——修好前所有臂的走路都是废的（此前所有读数因此作废）。
   漏检原因：单测用的目标恰好让错误轴出界，于是"碰巧对"。
   修法＝先走离目标最远那根轴、另一轴兜底，**9,900 组（起点,终点）穷举验证**每步在盘内且严格缩短距离；
   新增常驻工具 `replay_arm_strictly.py`（把已存录像的观测逐拍喂给臂、**关掉**出货入口的"抛错即全 PASS"吞异常），
   这是"坏臂伪装成便宜局"这类静默失效的**第四次复发**，现在有闸了；并补 `test_walk_step_turns_back_toward_the_target_not_toward_the_board_edge`。
   本轮 t0 契约测 **12 条全过**。
6. **判决与下一问**：畜群这条线（喂/护/收覆盖、小麦留作饲料、买牛上栏、原地改畜种）**四条臂带数字关闭，无一达到 +2,000/簇，两条明确为负**；
   资助线不动，出货字节未变（控制臂 `118f1ca60b4d…`）。
   下一件最可辨认的问句不是畜群，而是第 3 点里那条没被量过的东西：**我方卖单被废 104 次对对手 32 次（奶 14 次）值多少金币**——
   先用回放因果干预在录像里按"每条被废的卖单本来带多少件、当时单价多少"定价，够线才开新卡。

证据：`src/agent/experiments/results/herd_stocking_plan_20260927/`（`decision.json` 逐臂数字、`arms/` 四支臂源码、
`build_arm_c.py`/`build_arm_d.py` 臂生成器、`replay_arm_strictly.py`、`profile_herd_budget.py`、`dump_control_season.py`）；
预注册 `src/agent/experiments/prereg/herd_stocking_plan_20260927.json`（跑前登记，含一次"跑前修订"：stage-0 显示结构格不是瓶颈，
于是把对象从"多建圈舍"收窄为"花掉计划本来空闲的单位拍"）。

### 4.15 第64卡（卡号暂定，并行会话会重排）已判定收口 `DECIDED_LATE_WINDOW_CLOSED_FERTILIZER_USE_OPEN_AS_A_LEAD`：把 1,933 份线上录制一次读完，按输赢分组＋用"我们不在场的头部局"作对照（`CARD-ONLINE-LOSS-REPLAY-SCALE-20260927`，lane `oss`，class DIAGNOSTIC，分支 `exp/win/online-loss-replay-scale`）

**为什么做这张**：操作者 09-26 22:5xZ 给出连续两局对 `yangjian zhu`（一胜一负、动作流不同），并要求"从本地消融-因果转向更大规模的线上败局回放分析"。此前所有归因都建在 169 局以内，且全部是"我们自己改规则重放"；这张卡换成**只看录制本身说了什么**，因此一次能读到 1,933 份文件。

**G0 录制证明＝判过，但先抓到两处读数缺陷**（known-answer 用上面那两局）：① 终局现金在 **step 719**，旧夹取写到 718 会丢掉最后一拍，两局分别少算 **9,602 与 1,112 金币**，并且凭空造出 `reward_not_final_cash` 标记；② 被记成"末两日"的量其实只有最后一日（日28 黄昏→日29 黄昏）。修完四格现金与日26 领先**逐位复现**，`gain_from_dusk28_read` 那一项差值精确为 0。规模化之后 2,232 行、**0 行不可读、0 个异常标记** ⇒ "每座位 reward 恰等于其 step 719 现金"在 1,933 份录制上成立。

**G1 覆盖面**：我方 1,617 局（**957胜536负124平**、20 个提交包）＋ 现榜前 12 的第三方互打 213 局（23:11Z 重采）＋ 旧第三方池 86 局。附带把在槽包 `56575557` 的 62 局逐一 join 到 23:28Z 的前 100 名榜：**只有 2 局对手在榜内，两局全输**（−22,026／−27,291），其余 60 局 52胜8负 ⇒ 0.84 那个胜率几乎全部来自榜外池。

**G2 用头部局作对照，把"末段转化"这条假设就地否证**：

| 量（我们赢局与输局的配对差） | 我方均值 | 我方 SE | 头部局同量 | 头部 SE | 头部是否也分 |
|---|---:|---:|---:|---:|---|
| 日26 领先 | 26,326 | 1,598 | 18,447 | 3,165 | 是（比率 5.8） |
| 终局现金 | 17,842 | 971 | 13,022 | 1,285 | 是 |
| 最后一日现金增量 | 2,118 | 162 | 1,537 | 991 | **否（比率 1.6）** |
| 末两日现金增量 | 3,404 | 223 | 3,017 | 1,166 | 否（比率 2.6 边缘） |

再把现金换算成**无量纲的季内累计转化份额**（避免跨池比现金绝对值，规则八）：日11／日19／日26／日29 我方赢局 0.145／0.496／0.786／1.0，输局 0.149／0.514／0.793／1.0，头部赢家 0.114／0.503／0.802／1.0，头部输家 0.124／0.514／0.808／1.0。**我方曲线与头部曲线逐点差在 2 个百分点以内，而我方赢局与输局彼此几乎重合** ⇒ 输赢不是"最后没兑现"，领先曲线从日6-9 起就是单调失血（赢局 +105／+276／+2242…+10182，输局 −82／−56／−332…−4255）。536 场输局里日26 领先却输掉的只有 63 场（平均领先 934、终局平均 −1,455），另有 96 场日26 落后仍翻回来（平均 +2,806）。
⇒ **操作者那一对局给出的"后程窗口"不是通用机制**；小而快的在线决策若要设，设点应在日6-12 的分叉，不在日28-30。

**这张卡真正留下的东西是一个层级差，不是输赢差**（每季次数，四组同表）：

| 动作 | 我方赢局 | 我方输局 | 我们打的队 | 头部前 12 |
|---|---:|---:|---:|---:|
| `FERTILIZE` 把自产肥料施到植物上 | 96.3 | 91.5 | 91.5 | **169.2** |
| `COLLECT_FERTILIZER` 收集 | 373.8 | 372.0 | 365.1 | 390.8 |
| `PLANT` / `WATER` / `HARVEST` | 234.9／1095.4／476.5 | 232.8／1086.4／472.6 | 230.1／1085.0／462.8 | 250.7／1133.7／495.0 |
| `CARE` / `PLACE` / `DROP` | 406.7／99.7／43.1 | 405.2／98.1／41.7 | 398.6／94.1／46.2 | 344.1／76.1／78.8 |

土地与人力两边一样（解锁象限 3.2 对 3.1、收工时雇工 10.9 对 10.2、播种次数只差 7%），**差的是自产肥料的去向**：我们每季收集 374 单位只施 96 次，头部收集 391 单位施 169 次；黄昏地块普查同向（我方空置 58.4 格／杂草 1.15 格／Standing 作物 1.7 格，头部空置 48.3／杂草 7.32／Standing 5.7）。引擎口径已核到源码（pin 1.32.7 `kaggriculture.py` L475-482、L796-803）：一次施肥把 `fertilized_until_day` 设到 day+2，窗口内**每个浇水日多 +2 而非 +1**，受 `max_yield` 截断；`MODELING.md:387` 早已要求规划器把"抢卖／保价／施肥自用／对手低价回购"分成四个分支，但**"施肥自用 vs 卖"这一支从未被量过**——第56、57、59、62卡关掉的是种子买入、买地、卖单时点与 lot 形状、畜群服务、搬运节拍与产量结构，不含这条。

**判读与边界**：本卡 DIAGNOSTIC，**不资助任何机制、不打包、不上传、不改根 `main.py`**。跨池的层级差不是配对效应：头部施得多不代表我们照做就多挣钱——多出来的单位只在"当日浇过水且未到 `max_yield`"的地块上存在，而且每一次施用都是少卖一单位（其边际售价还会被共享库存和对手先卖压下去）。所以这条只是一个**待定价的手柄**，不是结论。

**组合后果（覆盖 §4.11 末尾那句 `STOP_AND_REPORT`，但只覆盖到"已量过的清单"为止）**：先前的"内部没有一条手柄的上界过 +2,000/簇"对其所量的轴仍然成立；本卡发现一条**从未被量过**的轴，因此它不在那句话的证据里。按"连续两张非生产卡后下一步必须是生产候选"的规矩，下一张以 **PRODUCTION_CANDIDATE** 登记并把**上界计算**放在 G0：用我方自己的录制逐拍数出"浇水且仍有 `max_yield` 余量"的植物-日（按作物分类），以当季实际成交的肥料边际售价扣去少卖的损失，报出每季差额；**若上界不到 2,000 金币/簇就在 G0 就地关轴**，不进实现与配对。下一张卡的名字与形状只记在这里，**不构成就绪登记**：分支 `exp/win/fertilizer-spend-versus-sell`、拟定卡名 `CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927`、lane `market`、class `PRODUCTION_CANDIDATE`，其预注册必须开在自己的分支上。本卡不代它登记，也不改变组合里当前那张已被索引为就绪的卡（`CARD-OSS-ARRIVALS-REFRESH-20260926`，另一条 lane）的状态；下一次组合复评要同时核那一条是否仍然算数。
. 证据与维护规则

### 4.16 第65卡已判定收口 `DECIDED_FERTILIZER_DELIVERY_UNREACHABLE_BY_A_WRAPPER`：自产肥料"施到地里"还是"卖掉"，上界过线、规则够不着（`CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927`，lane `market`，分支 `exp/win/fertilizer-spend-versus-sell`）

| 卡 | 状态 | class | method_family | decision_scope | deployment_form | 引擎局预算 |
|---|---|---|---|---|---|---|
| CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927 | DECIDED_FERTILIZER_DELIVERY_UNREACHABLE_BY_A_WRAPPER | PRODUCTION_CANDIDATE | HEURISTIC | CRITICAL_NODE | COMPILED_RULES | G0 零局；G2 上限 256 局，实跑 858 局（超支见下） |

**入口事实**（第64卡 §4.13，2026-09-26 23:4xZ，1,933 份录制）：每季我方收集 374 单位肥料、施 96 次；现榜前 12 收集 391 单位、施 169 次。两边解锁象限 3.2 对 3.1、收工雇工 10.9 对 10.2、播种次数只差 7%——差的不是地、不是人力、不是种多少，是**一单位自己生产的肥料的去向**。引擎口径钉在 pin 1.32.7 `kaggriculture.py` L475-482、L796-803：一次施肥把 `fertilized_until_day` 设为 day+2，窗口内**每个浇水日 +2 而非 +1**，受 `max_yield` 截断。

**为什么这张必须先算上界**：`MODELING.md:385` 早就限定"小麦/胡萝卜施肥负 ROI"只适用于**按 100 元固定买入**肥料；自产肥料的机会成本是**当期逐单位边际售价**（`MODELING.md:387`：线性曲线下前 100/200 单位平均售价约 90/80，且先卖会永久占用高价区间）。草莓基准价 120、甜瓜 250、番茄 60，一次施肥最多换 3 个额外单位 ⇒ 候选价值区间从"不到 2,000/簇"到"数倍于资金线"都有可能，**必须先量不能先猜**。

**G0（零引擎局）**：读我方自己的录制到**逐拍地块状态**，按作物数出"当日浇过水且 `yield_units < max_yield`"的植物-日，再按剩余余量把每次施肥折成实际会多出的单位数；用**当季该作物实际成交单价**计价，减去同一批单位按实际肥料成交价卖出的收入，报出每季净上界与其在包之间、在获取日之间的散布。**判据**：净上界 < 2,000 金币/簇 ⇒ 就地关轴，记 `DECIDED_FERTILIZER_BOUND_BELOW_FUNDING_LINE`，不写规则、不跑配对、不开第二张。
**G1**：把规则作为叠加层写到 56575557 那份行为体上，并证明关掉之后**动作与现金逐位等于基座**，畸形观测仍返回合法动作。
**G2**：只在 G0 过线时跑。同一 seed 双座位成簇、每条边两种装载顺序、跑前用 `tools/check_seed_band_free.py --strict` 登记带次为 FREE；验收＝均值 >500 且 >2×SE、与同字节对照一起报，镜像座位只算一个样本。
**G3**：只在 G2 过线时跑完整释放核验，**上传决定归操作者**。

**G0 已跑完（2026-09-27 02:5xZ，零引擎局，判 PASS_ON_THE_BOUND）**：读 1,847 份录制（我方 1,634 季 ＋ 前 12 的 213 季，**0 不可读**）。
按"每植物按收获切周期、只数浇水在产出窗内且 `max_yield` 余量 ≥2 且当日未被施肥"的口径，
我方每季有 **91 个可施周期、每周期最多多 2 件**；以当季中位肥料价作机会成本，
**每季净上界 均值 5,396／中位 5,343／p05 4,147，1,634 季 100% 过 +2,000 线**。
再用钉住的引擎曲线把"我们自己多卖的量"打回价格（由报价反解库存、逐件走曲线）：只损失毛值的 5%（蜜瓜 6.42M→6.14M），
净值 5,022／4,981／3,836 仍全部过线 ⇒ **并行会话那条"glut 带幅超订"的结构论不能否证这条轴**，因为一季的增量是
蜜瓜 15 件、小麦 74 件，相对一万件库存太小；粗放的"半价"交叉检验给 970（低于线），但那是引擎曲线在此量级上不会发生的塌法。
分作物净值（1,634 季合计）：蜜瓜 5.32M、小麦 1.71M、草莓 1.55M、胡萝卜 0.22M、番茄 0.02M ⇒ **规则必须按作物区分**，小麦是薄的那块。
头部对照：前 12 每季可施周期 91.1 个，却施了 **169.2 次** ⇒ 他们多买的有一部分买的是**时间**（周期缩短后多挤一茬），这条上界一分没算（只以"被季节截断的未结束周期"计数报告）。
证据：`results/fertilizer_spend_versus_sell_20260927/{fertilizer_cycle_cap_bound.jsonl.gz,fertilizer_headroom_bound.json,g0_decision.json}`；
口径自证 `tests/t0_contract/test_fertilizer_cycle_cap.py`（8 项，含"蜜瓜整窗浇水再施肥多 0 件"这条抓到我第一版虚高的用例）。当时留下的下一步是把规则叠加到 `56575557` 那份日历拼接包上（构建提交 `072d635`，支 `exp/win/melon-contested-book-capacity`），先证关掉之后与基座逐拍逐金币相同——下面 G1、G2 都已跑完。

**G1 已跑完（2026-09-27 03:4xZ，判 PASS）**：规则以叠加层写到那份行为体上，并加一个开关把规则关掉。关掉之后 **64 格（4 考官 × 8 带次 × 2 座位）动作流逐位相同、终局现金逐位相同、每季 720 步** ⇒ 包装本身是惰性的，G2 读到的差额只可能来自规则。畸形观测 11 例（缺 farms／缺 private／缺 market／缺 day／整份空观测、player 越界、地块变字符串、价格变文本、hands 与 inventories 短于单位数、全 null）全部返回合法动作；再把观测逐拍损坏后跑 10 季，全部跑满 720 步、零引擎错误、零规则错误。
**副产事实（可复用）**：只要剥掉 `private` 或 `market`，整季收在起始的 3,000 金币 ⇒ 这两个字段扛起整份上线策略，安全壳做到的只是"合法地不动"。
证据：`results/fertilizer_spend_versus_sell_20260927/{G1_noop_idle_only.json,G1_fallback_idle_only.json}`，仪器 `check_g1.py`。

**G2 已跑完（同一张支，判 FAIL_ON_EVERY_ARM）**：三条臂对同一基座 `d84bb60b0547`，带次 8740-8747（臂 A）与 8750-8757（臂 B1、B2）跑前都登记为 FREE。
"同字节地板"＝把基座原样改名再打一遍对基座本身，本夹具上量到 **0.0，且逐格现金逐位相同** ⇒ 这台夹具对"零改动"就是给 0，配对差里没有装载顺序偏置要扣。
| 臂 | 能碰什么 | 四考官每簇增益 | 过 +2,000 线 |
|---|---|---|---|
| A `replace_any` | 改一拍磁带已选中的动作 | −40,289 … −50,707（0/8 簇全负） | 否，且方向为负 |
| B1 `idle_only` | 只用磁带留空的单位、就地施 | −67 … −199（四边全负，都不过 500） | 否（量出来的零） |
| B2 `idle_move` | 同 B1，另外允许空闲单位走一步 | −759 … −3,228（其中两边过 2×SE 为负） | 否 |

**可达性普查才是本卡真正的读数**：让规则自己逐拍记账"脚下站着值得施的植物的单位有几个"。八个赛季里 **每季看见 194.4 次这种局面，但其中那个单位这一拍是空的只有 3.2 次**（190.2 次磁带已经派了活）；允许走一步也只做到就地 6.9 次＋走位 12.1 次。
⇒ **上界说每季躺着 5,022 金币，而任何不碰磁带选择的包裹层能碰到的不到 2%。这条轴不是"不值钱"关掉的，是"够不着"关掉的。**
两条代价并排量出（只作量级，8 簇）：改一拍被选中的动作 ≈ −4.1 万/簇；只动空闲单位但让它离位 ≈ B1 与 B2 之差 −0.6k…−3.0k/簇（每季约 12 次走位 ⇒ 一次走位约 −170 金币，这是比值不是系数）。

**下一步的含义**：要把这笔钱拿到手，必须由**计划**决定"产出那一天哪个单位站在哪株作物上、肥料哪一天买"，也就是计划生成层的改动，做不成别人回合表上的一个开关。本卡到此停，G3 未跑、未打包、未上传。
**预算超支自报**：预注册只给 G2 写了 256 局上限，没给 G1 的逐位相同证明（128 局）、第三条臂、以及两次仪器修复造成的缓存重跑留预算 ⇒ 本卡实跑 **858 局**（配对屏 704 局走夹具缓存 ＋ 证明与普查 154 局），超上限 **602 局**。未碰封存带、未联网、未改生产默认值、未打包。
逐包局数在 `decision.json` 的 `budget.games_per_package`。教训：**预算要按"门禁清单"算，不是按"这一屏"算**；而且叠加层的源码哈希就是它的名字，所以中途改仪器＝每次改付一遍 64 局。

**边界与不做的东西**：G0 用的是录制里已经发生的地块状态，它是**上界**，不是"照做就能赢"；跨池的层级差不是配对效应。不改根 `main.py`、不动生产参数默认值、不读封存带、不做在线搜索或模型推理。

### 4.17 第63卡已判定收口 `DECIDED_TOMATO_LANE_NOT_EXTRACTABLE_ON_SPARE_LABOUR`：在空余劳动上补一条番茄线，缺口是真的但劳力窗口够不着（`CARD-NB-GAP-ATTRIBUTION-20260927`，lane `planning`，分支 `exp/win/nb-gap-attribution`，2026-09-27 补登记进本索引）

- **这张卡补上了一条索引缺口**：合并该支时它只带了预注册与产物，没带本文件的章节 ⇒ 判定一度只在
  `results/nb_gap_attribution_20260927/decision.json` 里。教训写进 `docs/HANDOVER.md`：卡片收口必须同时落
  `decision.json` 与本索引，否则"当前状态"不完整。
- **缺口真实**：G0a 用两带合并复现了公布的在槽缺口 **3,285.6 金币/季（se 2,000.7）**，对上此前两带各自的
  4,506.0（se 1,576.0，合并 se 2,546.8）；按商品拆开番茄线 **+3,641.0 金币/季**、小麦 −3,422.0、
  `BUY_PRODUCT` 支出 2,521.0、`HIRE` −674.0。
- **但拆到劳力层就没了**：G2 八簇最好臂 **−4,425.5 金币/簇（se 3,524.9，中位 0.0，0/8 为正）**，最差臂
  **−7,970.4**；机制原因是 **全季只有 23 拍同时存在"番茄活"与"单元闲置"**（118 拍有番茄状态），
  出货计划每拍只剩约 **0.57 次**空闲手动作 ⇒ 与第65卡（肥料"每季看见 194.4 次、脚下单位空闲只 3.2 次"）
  同一种关闭方式：**不是机制不值钱，是规则够不着**。
- **一处被自己否证的第一次尝试**：G1 首跑接缝读数（`takeover_at_648` −1,164.6/季、`no_takeover_719` −10.1）
  在补上"同字节对照 16 局全 0.0"之前不可用；`replay_arm_strictly.py` 去掉 all-PASS 吞异常后重跑才作数
  （该隐患在本卡被记为第四次复发）。
- **保留项**：缺口本身与番茄这条产线的存在性没有被否证；被否的是"用现有空闲劳动补出来"这一种取法。

### 4.18 PLAN_READY 第68卡（当前主路线，操作者 2026-09-27 点名）：开源基座 ＋ TOP 选手回放训练的后段决策头（`CARD-OSS-BASE-TOP-REPLAY-RL-20260927`，lane `learning`，class `PRODUCTION_CANDIDATE`，分支 `exp/win/oss-base-top-replay-rl`，路线规格 `docs/ROUTE.md`）

- **规格的位置**：本节只留组合判断；15 个形式化要素、门链、数据合同、预算、停止条件与未定项全部在
  **`docs/ROUTE.md`**。原来的 50 字段预注册 JSON 已折进该文件（机器校验记录留在提交 `e2ecf89`），
  因为冲刺制度不把路线规格放在一个带日期的文件里。

- **操作者的组合裁定（本条的授权来源）**：冲刺期只剩这一条夺冠路线，**其余方法/手段/路线全部为它让路**。
  因此本条是组合层当前唯一 `PLAN_READY`；§4.1–§4.17 的判负结论不变，任何想重开已判负轴的做法都要先申请组合重排，
  不得自行开工。上面 §4.1–§4.16 各处"本文件没有 `PLAN_READY`"的旧表述按本条作废（那是判定当时的事实）。
- **本条只留组合判断**：假设、15 个形式化要素、门链 G0-G3、算力与停止条件、数据合同与泄漏控制、未定项清单
  全部在 `docs/ROUTE.md`；开工读那份文件，不要靠对话复述。制度口径读 `AGENTS.md` 的 **Sprint regime**：
  一条任务三条（唯一变化／冻结对照／停止条件）写在 `docs/RESEARCH.md`，先写后跑；门禁一条不降。
- **基座候选**：`80b97ae30c0f`（shepherds，今日 16 簇面板唯一过门不输：2 胜 0 负 2 未分辨）优先；
  `3a6f9948ab10`（melon 线，11 胜 2 负）为备选。二者都与在槽 `56506987` 同作者血缘 ⇒ 上槽时另一槽不得再押 haideptry。
- **本条不做的**：端到端动作模仿、在线搜索/大模型推理、"更多磁带"、把公开榜读数当晋级依据。

### 4.19 任务简报（路线第 1 条，G1 零引擎局）：基座出厂即关的"后段放行/清算"两层值多少钱

- **唯一变化**：把基座 `80b97ae30c0f` 出厂写死为 `False` 的 `dead_stock`（实现第 879 行）与
  `terminal_liquidation`（实现第 900 行）两层打开，其余字节逐位不变；调用点在 `Chassis.act` 第 496-499 行。
- **冻结对照**：同一 payload 的出厂字节 `.research/oss_reproduce_20260921/payloads/80b97ae30c0f.py`
  （第 951 行 `_SETTINGS` 里 `budget_guard`/`room_guard`/`clamp_sells`/`dead_stock`/`terminal_liquidation`/`front_run`
  六项全 `False`；这几份同族 payload 的这一行逐字相同。引用这些 sha12 前先看 `docs/ROUTE.md` §1 的身份纠正）。
- **停止条件**：本条不跑引擎局。用盘上已下载的公开回放逐局量"收工时仓内未售存货 × 当拍报价"，
  若其中位上界 < 2,000 金币/局 ⇒ 记 `DECIDED_DEAD_STOCK_CEILING_BELOW_LINE` 并停，不开 G2。
  单位口径按 `docs/ROUTE.md` §4 那条未决项读作**每局**，在操作者裁定之前不得当成每簇过线。
- **为什么这不重开黑名单**：`docs/CLOSED_AXES.md` §二 判负的是**我方磁带底盘**上的末段窗口变现
  （1,933 份录像，只占 day26 领先差的 0.08）与**跨包嫁件**（第49、50卡）；本条测的是基座自己代码里的这两个函数，
  底盘与对象都不同，且它引入的是新的动作类别（卖出磁带从未计划卖出的存货），不是调常数。
- **负先验要一起报**：作者把这两层连同 `clamp_sells`/`room_guard` 一起留在 `False` 出厂，
  按第49卡那条"作者弃用是负先验"，这只是提高怀疑等级，不构成测量前的否决。
- **判定（`captured_at` 2026-09-27T18:05Z，零引擎局、零新下载）**：`DECIDED_DEAD_STOCK_CEILING_BELOW_LINE`。
  盘上已有的第三方头部互打录像 248 局／496 个座位，收工时"仓＋背包未售件数"按**该座位本季实现单价**折算：
  **中位 0／均值 64 金币**、p95 474、p99 1,242、最大 2,871；**85.3% 座位为 0**；按件数是中位 0／均值 1.25 件、
  83.5% 为 0。≥500 金币 22/496（4.4%）、≥2,000 金币 **1/496（0.2%）**。登记口径的判定统计量是**中位**，
  中位与均值都在线下若干个数量级 ⇒ 按门链**不开 G2**。
  产物 `src/agent/experiments/results/oss_base_top_replay_rl/g1_dead_stock_ceiling.json`
  ＋ 生成它的 `g1_value_leftovers.py`（两条产生命令写在该文件的 `source` 字段里）。
- **就地更正一处仪器错（同一轮改的）**：本条第一次手算时我报的是"均值 24／最大 1,242／**无一例 ≥2,000**"。
  那句是错的：那段一次性代码把累加器按 `final_shed` 的**键**初始化成 0、之后只累加背包，**整仓被漏掉**（少算 2.6 倍）。
  落盘工具 `g1_value_leftovers.py` 已修并在 docstring 里写明成因。**判负方向不变**，但"无一例到线"这句撤回：
  实际上有 1 例到线——`M & M & P & Q` 在 episode 113848555 收工还剩 58 件／2,871 金币，且尾部 5 例里它占 2 例。
- **未测的那一半（廉价翻案路径，写在判定旁边）**：本条量的是**头部选手赛季**的残量，
  基座 `80b97ae30c0f` 自己收工时剩几件**没测**。这半是 G0 的顺带读数（末拍 `private.shed` 与 `hands` 求和，
  不额外花局）⇒ G0 跑数时一并出。**若基座自己每局剩 ≥2,000 金币，本判定就地推翻并开 G2**；否则这条轴关闭。

### 4.20 任务简报（路线第 2 条，G0 可达性与仪器自检）：季中放行阀，不是末拍清算

- **唯一变化**：在基座 `haideptry/the-shepherds-ledger-herd-safe-sovereign@80b97ae30c0f` 的**季中放行阀**上
  加 θ（配额档 × 放行商品），即 `_r36_reserve` 的运行期重绑 `:5839` → 实现 `:3987`（窗口 `192 ≤ step < 696`）；
  其余字节逐位不变。末拍清算档按 §4.19 的先验 0 处理，不进网格。
- **冻结对照**：同一 payload 的出厂字节（`_SETTINGS` 六层全 `False` 那份，即已上线 `56506970` 的本体）。
- **停止条件**：① 同字节候选（对照 vs 对照）必须**逐簇精确 0.0**，否则测的是噪声不是机制 ⇒ 先修仪器再谈数；
  ② 头在声明的局里开火次数为 0 ⇒ `DECIDED_HANDLE_UNREACHABLE` 并停（第65卡形状：194 次机会只允许开火 3.2 次）；
  ③ 网格 **32 格**（配额 4 档 × 商品 8）在 A 带次选格、B 带次认格，两带次符号不一致 ⇒ 判未分辨并停，不挪门槛、不加带次赌显著性。
- **预算**：G0 ≤64 局（含同字节自检与开火统计）；G2 若开门 32 格 × 16 簇 × 2 座 ≈ 1,000 局 ≈ 12 分钟 @14 worker；
  跑前 `check_seed_band_free.py --strict --band <LO-HI>`。class 仍是 `PRODUCTION_CANDIDATE`（同一路线卡，不重开组合）。

### 4.21 任务简报（路线第 3 条）：把 Ridge 装成头，量"基座＋头"能不能打赢基座和其它本地包

- **唯一变化**：基座 `haideptry/the-shepherds-ledger-herd-safe-sovereign@80b97ae30c0f` 出厂字节不变，
  在季中放行阀（`_r36_reserve`，运行期重绑 `:5839`→实现 `:3987`，窗口 `192 ≤ step < 696`）上追加一个**头**：
  用一个**只取该拍在线可算特征的小 Ridge** 预测"剩余 margin" Ŷ，再由 Ŷ 设定放行松紧
  （重绑模块级 `V9_RACEGATE_MARGIN`／`V9_RACEGATE_BASE`，payload `:3980`/`:3982`，
  调用点 `:3992-3993` 以 LOAD_GLOBAL 读 ⇒ 追加式重绑即生效，不需改函数体）。
  完整 191 特征 Ridge 只留作**离线上界参考**：基座每拍算不动它（要池化 100 格与单位集），所以它不上线。
  小 Ridge 的特征＝`price_i/base_i`、`inv_i/I0`、`shed_i/100`、`剩余拍数/456`、`day`、`hour`、`两席现金差/1e5`；
  标签与切分沿用 `late-value-learning` 的冻结划分（`split_hash 1f228ce9…`，train/tune/validation＝256/64/64 局），
  拟合只用 train，阈值单调性用 tune 定，**validation 一条不读**。
- **冻结对照**：基座原字节（＝已上线 `56506970`）；同字节候选必须逐簇精确 0.0。
- **停止条件**：① **交付性**——头的改动必须在"引擎实际收到的 market 列表"上可见（遥测记的是 reserve 层，
  基座有 15+ 外层在 index 0 重插 SELL 并截断到 10 单、`_cxd_reorder`/`_e334_compact` 会重排合并；
  若交付件数为 0 ⇒ `DECIDED_HEAD_NOT_DELIVERED`，先修仪器不进门）；
  ② 门＝`|每簇中位| > 500 且 > 2×SE` 对基座成立，且**第二条独立带次复现符号**；
  ③ 不过门 ⇒ 就地报"基座＋ridge 头未打赢基座"并停，不加格子、不挪门槛、不再训模型。
- **预算**：先 16 簇探交付（32 局 ≈ 半分钟），过门再 128 簇（256 局 ≈ 3 分钟，带 9500-9627 待核 FREE）；
  对基座与对在槽两支、population 各一条边；全程 ≤600 局。
- **判定（2026-09-28 04:1xZ，A 带次 9600-9615，16 簇 × 2 座）**：**不过门，按停止条件③就地报负并停。**
  - 仪器自检：同字节候选 `eb1829abe2a4` 对基座 16 簇中位 **0.0**（se 0.0、正负簇 0/0）⇒ 该带次测的是机制不是噪声。
  - 受测臂 `ridge_head_g12`（`a99426de8571`）对基座：**基座−头 = +689.0/簇**（se 152.6，
    16/16 簇全部利于基座，32 局）⇒ 头的方向是 **−689/簇**，过门线（>|500| 且 >2×SE）以**反号**成立＝判负。
  - 交付性由这两条边本身给出：同字节臂精确 0.0、带头臂 16 簇全同号且中位 689 ⇒ 头**确实改变了动作**，
    负号不是"没接上"。本臂字节增量 3,161、拟合 248,832 行、残差 sd 6,398.7（`head_build.json`）。
  - **未测部分要明说**：另两臂 `ridge_head_g-12`（`dd4afeefa324`）与 `ridge_head_g4`（`e1e7b14c2738`）**没跑门**，
    按本条停止条件"不加格子、不挪门槛、不再训模型"就地不补；因此本条关的是**这一支头的这一符号方向**，
    不是"Ridge 装进基座"的全部形状。证据：`src/agent/experiments/results/base-ridge-head-gate/`
    （`head_gate_band9600.json`、`head_build.json`）。

### 4.22 任务简报（路线第 4 条）：整包后程接管——唯一有实测支撑的"打赢每一支具名考官"形状

- **为什么是它**：本地池已三次量出非传递环（本会话 128 簇三角：基座 vs 在槽强支 +1,628 过门、
  在槽强支 vs population +12,067、基座 vs population −294.5 不过地板）⇒ **不存在能打赢全部本地代码的整包**；
  能被验收的只有"对预登记考官集每一支都过门"。而唯一量到过大正效应的构造就是第54卡的
  "melon 底盘＋第 480 拍交给 population"（那支现在在槽，held 胜率 0.675 在升）。微调基座内部阈值那条已判负（装头 −689/簇、16/16 同号）。
- **唯一变化**：`carrier 前半 ＋ donor 后半`，接管步 `T`；两半都是**冻结的整包**，不碰内部层、不移植模块。
  拼接语义（必须按这四条实现，否则产出的不是"能上线的包"）：
  ① 一个 `main.py` 内依次 exec 两半的字节，各自保留自己的模块级状态（**两套 globals 字典**，不要合并，
     同名变量会互相踩——`V9_RACEGATE_*` 与 `_SETTINGS` 在两支里都存在）；
  ② 每拍只调**当前激活**的那一支，非激活半不参与计算（时延与"两半都跑"是不同对象）；
  ③ 入口必须是模块**最后一个 callable**且 `co_argcount==2`（SUB-001；`kaggle_environments.agent.get_last_callable` 按位置取），
     所以 wrapper 定义在文件末尾、两半的 `agent` 名字要先改名保存；
  ④ `step==0` 视为新一局：两半的状态同时重建；`actions.json` 与 `LICENSE.txt` 随包，零 assert 控制流、
     任何半抛错 ⇒ 退回另一半的动作；两半都不可用 ⇒ schema 合法空动作集。
- **候选矩阵（44 格 challenger，出结果前按实际枚举订正本条）**：carrier ∈ {基座 `80b97ae30c0f`,
  在槽 melon 底盘薄版 `a46d3f67db60`} × donor ∈ {population `98df1455ad92`, v53 `20fe549dd457`,
  基座 `80b97ae30c0f`, v15 `d6565929be52`, pipe18 `a4a563c66ea8`} × T ∈ {192, 384, 480, 576, 648}
  ＝ 50 格，去掉 carrier==donor 的 5 格 ＝ 45 格，再排除"melon 底盘＋population@480"这一格
  （哈希 `d84bb60b0547` ＝已在槽包的构成，不是 challenger）⇒ 44 格。
- **冻结对照**：carrier 原字节、donor 原字节（两条都必须同跑，否则"组合优于两半"这句话没有依据）。
  考官集＝carrier ∪ donor 六支具名包，每格对六支各一条边。
- **停止条件**：① 每格先跑 16 簇交付探（组合是否真按 T 切换、切换后动作是否来自 donor），
  交付不对 ⇒ 该格作废不进门；② 门＝对**每一支**具名考官 `|每簇中位|>500 且 >2×SE`，且在**第二条独立带次**复现符号；
  ③ 没有任何格过门 ⇒ 直报"整包接管在本池也拿不到可晋级增益"并停，不加格子、不降门槛、不改考官集。
- **算力**：44 格 × 6 考官 × 16 簇 × 2 座 ＝ **8,448 局 ≈ 93 分钟 @12 worker**（实测 91 局/分 @14）；
  A 带次 `9800-9815`、B 带次 `9816-9831`（跑前 `check_seed_band_free.py --strict` 双查，且实数过缓存：
  缓存里 `9700-9715` 已有 1,876 行 ⇒ 该带次已消耗，不能当新证据，故另起 98xx）。
  变体一律按内容哈希落 `payloads/<sha256[:12]>.py` 并断言 stem==哈希（`.scratch/` 里的中间物不可引用）。
- **归操作者**：格子里凡用到 population／melon 底盘的 donor，与在槽两支存在作者血缘重叠 ⇒
  G3 的"不属在槽血缘"由你裁定；上传与换槽命令我只在最后一步给出。
- **判定（2026-09-28 06:2xZ，A 带次 `9800-9815`，44 格 × 6 考官 = 264 条边、8,448 局、0 error、0 非法回合）**：
  **没有任何格过门 ⇒ 按停止条件③就地停，不加格子、不降门槛、不改考官集。**
  - 交付探先过：44/44 格在声明的 T 切换、donor 实际动作 71–527 拍、fallback 0、两半无 load error
    （`takeover_delivery_probe.json`）。所以本条量的是机制，不是"没接上"。
  - **最好也只有 4/6**：全部 44 格里"过门的边"最多 4 条（`wins_every_edge_including_undifferentiated` 为空集）。
    四条零败边 4W/2t 的格**全是 `melon` 底盘 + T=192**，donor 是谁几乎不影响：
    `e9f4024bd018`（population）＋对 melon +3,152、对 population/v15 +15,920、对 pipe18 +19,116（均 16/16），
    对基座 **+383（se 522、10/16）**、对 v53 **+152（se 352、8/16）** ⇒ 两条都不过 500 地板；
    同形状的 `77553883a6c9`（v15）与它逐边逐位相同，`00f90e94a71d`（基座 donor）对基座 −148、对 v53 +213，
    `a449e94b172d`（pipe18 donor）同档。T 越大越差：T≥576 的格对基座／v53 出现 −3,958…−5,734 的**过门败边**。
  - **本池的结构性结论**：`基座` 与 `v53` 这两支没有任何一格能过门打赢，而 22/44 格对六支**一条败边都没有**
    ⇒ 差距是"非传递的匹配"而不是"整体强弱"。同带次自检给了量级：spare 带 `9900-9915` 上基座对 pipe18 只有
    **+258.5/簇（se 203.6、13/16）＝未分辨**，而 T=192 的格对 pipe18 是 **+19,000/簇 16/16** 同时对基座 −148/＋383
    ⇒ **金币差是按对手匹配的，不能从一个对手推到另一个对手**（也再次说明"打赢全部"在此池不是加算力能买到的）。
  - **两条必须报的短板**：① 考官集去重后只有 **5 个不同对象**——population `98df1455ad92` 与 v15 `d6565929be52`
    内容哈希不同但同一格、同 seed、同座位 **32/32 局终局金币逐位相同**，两条边的中位与 se 亦逐位相同；
    ② 本条**没有**量"候选 vs 已在槽那支 `d84bb60b0547`（melon 底盘＋population@480）"这条边——它按简报被排除在候选之外，
    而简报又禁止门后再改考官集 ⇒ **"新格比我们现在握有的那支更强"这句话没有被证明**，要证就得另开一条简报。
  - 证据：`src/agent/experiments/results/base-ridge-head-gate/takeover_gate_band9800.json`（逐边含 16 簇分布、
    `cells_clearing_every_edge: []`、`cells_with_no_loss` 22 个）、`takeover_composites.json`、
    `takeover_delivery_probe.json`。class 仍为 `PRODUCTION_CANDIDATE`，内部门未过 ⇒ 不进发布验证、不上传。

### 4.23 任务简报（路线第 5 条）：零败边格 vs 已在槽那支——换槽要赢的不是全池，是"我们手里这一支"

- **为什么是它**：§4.22 的门禁止门后改考官集，所以它**没量**"候选 vs 在槽本体 `d84bb60b0547`"这条边；
  而截止前唯一还能动榜分的动作是"最后两格里放哪两支"，要回答的恰好就是这条边。
- **唯一变化**：§4.22 里 T=192 且对六支零败边的四格——`e9f4024bd018`(donor population)、
  `77553883a6c9`(v15)、`00f90e94a71d`(基座)、`a449e94b172d`(pipe18)——各对 `d84bb60b0547` 跑 16 簇 × 镜像双座；
  四格字节沿用已落盘载荷，本条不再生成任何新格。
- **冻结对照**：`d84bb60b0547` 原字节＝已上线 `56575557` 的本体；仪器自检用同一份字节的第二个落盘名
  `d84bb60b0547_copy` 对 `d84bb60b0547`——**逐簇必须精确 0.0**，否则测的是缓存/座位而不是机制。
- **停止条件**：① 自检不为 0.0 ⇒ 先修仪器，不进门；② 门＝`|每簇中位|>500 且 >2×SE` 且在第二条独立带次复现符号；
  ③ 四格全不过门 ⇒ 直报"新格不优于在槽那支"，不给换槽命令并停；只有过门的那一格才进发布验证
  （最差回合时延、包审计、fail-closed 守卫），上传与换槽命令交操作者执行。
- **算力**：自检 1 条边 ＋ 4 条边 ＝ 5 × 32 ＝ 160 局 ≈ 3 分钟 @12 worker；
  选格带次 `9832-9847`、复现带次 `9848-9863`（两条均 `KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict`
  实数核过：registry 声明 FREE 且缓存行数 0）。
- **class**：`PRODUCTION_CANDIDATE`（它允许"过门→发布验证"这一条路；`submission_capable` 是那条格子的包，
  不是本条的判定文本）。
- **判定（2026-09-28 06:3xZ，192 局，0 error／0 非法回合）**：**四格全不过门 ⇒ 按停止条件③报并停；但状态是"未判定"，不是"判负"。**
  - 仪器自检：同一份字节以第二个落盘名 `d84bb60b0547_copy` 对 `d84bb60b0547`，16 簇中位 **精确 0.0**（se 0.0）
    ⇒ 这条边量的不是"两个代理打平"，而是缓存／座位／记账本身无损。
  - 对"已在槽那支"的四条边（带次 `9832-9847`，16 簇 × 双座）：
    `e9f4024bd018`（melon＋population@192）**+979.5/簇（se 2,130、13/16 领先）**、
    `00f90e94a71d`（melon＋基座@192）+422.0、`a449e94b172d`（melon＋pipe18@192）+211.0、
    `77553883a6c9` 与 `e9f4024bd018` 逐位相同（v15≡population，见 §4.22 去重条）⇒ **没有一条过 2×SE**。
  - 复现带次 `9848-9863`（同一格，+32 局）：**+1,790.0/簇、同样 13/16 领先**；两带合并 32 簇
    **中位 +1,292.5、se 1,994、26/32 领先** ⇒ 方向在两条独立带次上同号且同比例，量级仍在分辨率之下。
  - **为什么不停在"判负"**：该对局每簇散布 sd＝**11,280**（比天梯常见的 754 大一个数量级，因为两半几乎同一份代码、
    差异全在 192 拍之后的路径上）。按 2×SE 判：要分辨 1,000 金币需 ≈**509 簇（≈1,018 局 ≈ 18 分钟）**，
    要分辨 500 地板需 ≈**2,036 簇（≈4,072 局 ≈ 68 分钟）**。本条登记的是 16 簇，功效从一开始就不够。
  - **本条没问、也就没答的问题**：候选对"槽里另一支（提交 `56506987`，2026-09-28 04:2xZ 现算 held 胜率 0.375、
    457 场、在跌）"的边。简报把对照钉在 `d84bb60b0547` 上，所以"要不要动槽"这个操作决定**不在本条的授权范围**内。
  - 证据：`src/agent/experiments/results/takeover-versus-held-package/held_compare_band9832.json`
    （逐边、合并功效、自检）。

### 4.24 任务简报（路线第 6 条，操作者 06:45Z 点名）：候选对"槽里另一支"这条边才是换槽的算术

- **为什么是它**：§4.23 把对照钉在 `d84bb60b0547`（在槽较强那一支）上，但"再传一支"实际挤掉的是**较旧的
  `56506987`**，所以决定换槽收益的比较是"候选 vs `56506987` 的字节"，不是"候选 vs 手里最强那支"。
- **唯一变化**：候选 `e9f4024bd018`（melon 薄底盘＋population@192，§4.22 里零败边且过门边最多的一格）
  对 `56506987` 的上传字节 `661d35ff8512` 跑 16 簇 × 镜像双座。
  身份不是抄来的：`tar -xzf dist/sub-nb2-2965-hybrid-isolated.tar.gz` 内 `main.py` 1,036,486 字节，
  `sha256[:12] = 661d35ff8512`，与 `.research/.../payloads/661d35ff8512.py` 逐字节相同。
- **冻结对照**：`661d35ff8512` 原字节。同字节仪器自检不在本条重跑——§4.23 已用第二个落盘名对同一台仪器
  拿到 16 簇**精确 0.0**（se 0.0），而本条不改任何字节、只换对手；本条的对照含义是"候选对它在盘上的字节"，
  不是对某个改名副本。
- **停止条件**：① 门＝`|每簇中位|>500 且 >2×SE`，且在第二条独立带次 `9880-9895` 复现符号；
  ② 过门 ⇒ 该格进发布验证（最差回合时延、包审计、fail-closed 守卫），**上传命令交操作者**；
  ③ 不过门 ⇒ 直报"未证明候选优于槽里另一支"，不给换槽命令并停；不加格子、不挪门槛。
- **算力**：A 带次 `9864-9879` 32 局；过门再 B 带次 `9880-9895` 32 局。两条带次均
  `KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict` 实数核过（声明 FREE 且缓存行数 0）。
- **class**：`PRODUCTION_CANDIDATE`（它决定的是"要不要给上传命令"这一步，判定文本本身不可上传）。

### 4.25 任务简报（路线第 7 条）：让"打赢不了的那两支"来开前段——同一构造里唯一没测过的一维

- **为什么是它**：§4.22 判负的根因是 44 格里**没有一格打赢基座与 v53**，而那 44 格的 carrier 只有两个取值
  （基座、melon 薄底盘）；`v53` 与 `pipe18` 在整个接管家族里**只当过 donor，从没当过 carrier**。
  本条只把"谁开前 T 拍"这一维换掉，其余（拼接语义、模板、考官集、门）与 §4.22 逐字相同。
  这不是重开 `docs/CLOSED_AXES.md` 里带数字判负的轴：那条关的是我方磁带底盘的末段变现与跨包嫁件，本条动的是**整包 carrier 的选择**。
- **唯一变化**：carrier ∈ {v53 `20fe549dd457`, pipe18 `a4a563c66ea8`} × donor ∈ {基座 `80b97ae30c0f`,
  population `98df1455ad92`} × T ∈ {192, 384} ＝ **8 格**；模板与 §4.22 同一个（在槽包的拼接实现）。
- **冻结对照**：每格的 carrier 原字节与 donor 原字节都在考官集里，同带次同跑，所以"组合优于两半"这句话有依据。
  考官集仍是那六支具名包（去重后 5 个不同对象：population≡v15，§4.22 已证）。
- **停止条件**：① 每格先跑交付探（1 局真局读自己的 telemetry：按 T 切换、donor 动作 > 0、fallback = 0、两半无 load error），
  交付不对 ⇒ 该格作废不进门；② 门＝对**每一支**具名考官 `|每簇中位|>500 且 >2×SE`，且在第二条独立带次复现符号；
  ③ 有格过门 ⇒ 报出该格并进发布验证；没有任何格过门 ⇒ 直报"把强件放前段也拿不到能打赢全部本地包的字节"并停，
  **不加 carrier、不加 T、不挪门槛、不改考官集**。
- **算力**：8 格 × 6 考官 × 16 簇 × 2 座 ＝ **1,536 局 ≈ 26 分钟 @12 worker**（实测 60-90 局/分）。
  A 带次 `9944-9959`、B 带次 `9960-9975`：两条都 `KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict`
  实数核过（声明 FREE 且缓存行数 0）。**另记**：`9912-9927` 里有 8 行是别的会话写的
  `80b97ae30c0f__a4a563c66ea8`，该带次不用。
- **class**：`PRODUCTION_CANDIDATE`（过门才进发布验证；判定文本本身不可上传）。

### 4.26 任务简报（路线第 8 条）：把接管拍扫进"我方失血窗口"144-288——nb3 唯一没扫过的旋钮

- **为什么是它（不是重开 §4.22/§4.25）**：档案里三条独立实测把"分数怎么产生"钉在一起：
  ① 我方**输局从日 6-9 开始失血**，决策窗口是日 6-12 而不是日 28-30（`RESEARCH §4.15`，赢局领先 +105/+276/+2,242…+10,182
  对输局 −82/−56/−332…−4,255）；② 顶层语料里**作物结构基本相同**、分离在**具体动词吞吐**（`tools/flow_gap.py` 顶/底 20 位
  WHEAT≈136／STRAWBERRY≈36／MELON≈19，差在吞吐不是配比）；③ 要"少花钱"的那一侧赢：melon−v53 分解成
  **收入差 +31、支出差 −1,977**（`results/oss_melon_v53_mechanism_20260925/G1_price_decomposition.md`）。
  日 6-12 ＝ 第 **144-288 拍**，而 §4.22 登记的 T 网格是 {192,384,480,576,648}——**失血窗口内部从未被扫过**，
  192 只是恰好落在窗口中间的一个采样点。本条只补这一段，不新增 carrier、不新增 donor、不动门。
- **G0（机制读数，先做，2 局）**：把 melon 薄底盘 `a46d3f67db60` 与 population `98df1455ad92` 在钉住的引擎里对打，
  导出逐步动作，用 `tools/analyze_replay.py` 的日半窗动作直方图＋现金轨迹回答一个问题：
  **在第 144-288 拍这一段，两支里谁的支出更低／动词吞吐更像"赢家形状"**。
  答案决定 G1 该把窗口交给谁；若两半在该窗口不可分辨（差 <500/局且直方图无分离）⇒ **G1 不跑**，本条以
  `DECIDED_WINDOW_NOT_SEPARABLE` 收口，nb3 保持 T=192 原样。
- **G1（唯一变化）**：carrier 固定 melon 薄底盘、donor 固定 population，只改 T ∈ {144, 240, 288}（§4.22 网格外的三点）；
  每格对 5 个不同考官（基座／v53／melon 薄底盘／population／pipe18，population≡v15 已在 §4.22 证）
  ＋ 对 nb3 `e9f4024bd018` 本体 ＋ 对在槽那支 `d84bb60b0547`，各 16 簇 × 镜像双座。
- **冻结对照**：nb3（同构造 T=192，已在 `9800-9815` 量过六条边）与在槽那支；两半的原字节都在考官集里。
- **停止条件**：① 每格先过交付探（1 局读自身 telemetry：按 T 切换、donor 动作 >0、fallback=0）；
  ② 过门定义**只认那两条从未被打赢的边**：对**基座**与对 **v53** 同时 `|每簇中位|>500 且 >2×SE`，并在第二条独立带次复现符号；
  ③ 没有格同时过这两条 ⇒ 报 `DECIDED_HANDOVER_WINDOW_NO_GAIN` 并停：nb3 就以 T=192 上线或不线上，由操作者定，
  **不再加 T、不加 donor、不挪门槛**。
- **算力**：G0 ≈ 2 局；G1 ＝ 3 格 × 7 对手 × 32 局 ＝ **672 局 ≈ 12 分钟 @12 worker**。
  带次 `9976-9991`（选格）与 `9992-10007`（复现，仅在有格过门时用），均
  `KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict` 实数核过（声明 FREE 且缓存行数 0）。
- **class**：`PRODUCTION_CANDIDATE`（它改的就是要上线那个对象的旋钮）。

### 4.27 任务简报（路线第 9 条）：把"新格 vs 在槽那支"量到能判——509 簇的功效实验

- **为什么是它**：§4.23 已把这条边量成**未判定**（+1,292.5、se 1,994、26/32），并算出该对每簇散布 sd=11,280
  ⇒ 要分辨 ≈1,000 金币需 **509 簇（1,018 局）**。这不是加格子也不是挪门槛：**门不变**（`|每簇中位|>500 且 >2×SE`），
  补的是 §4.23 立项时没算的功效。现在离截止 ≈64 小时、机器空闲，1,018 局 ≈17 分钟付得起。
- **唯一变化**：只把样本量从 16+16 簇加到 **509 簇**，跑 `e9f4024bd018`（nb3）对 `d84bb60b0547`（在槽那支）；
  带次 `10000-10512`（`KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict` 实数核过：声明 FREE 且缓存行数 0）。
  两半字节都不改，考官与判定线与 §4.23 逐字相同。
- **冻结对照**：§4.23 已量的 32 簇（`9832-9847`＋`9848-9863`）作为先期读数；新带次独立，不复用其行。
- **停止条件**：① 新带次 509 簇过门（`>500 且 >2×SE`）⇒ 报 `DECIDED_NB3_AHEAD_OF_HELD`，
  并把驱逐算术一起交给操作者：**上传 nb3 使终评窗口变成 {nb3, 在槽那支}，再传第二支会把在槽那支挤出去**
  （`docs/ROUTE.md` §4）；② 不过门 ⇒ 报"509 簇仍未判定"并停，不再加样本；
  ③ 出现反向过门（在槽那支赢）⇒ 直报并停，不提上传命令。
- **class**：`DIAGNOSTIC`（它只把一个已登记的对照量到能判；不 authorize 上传，上传归操作者）。

### 4.28 任务简报（路线第 10 条）：把 `nb3` 对基座与对 v53 这两条边量到能判——"打赢全部本地包"的最后两条

- **为什么是它**：`nb3` 现在对 melon 薄底盘／population／v15／pipe18／在槽那支**五条边全部过门**（§4.22/§4.24/§4.27），
  只剩**基座**与 **v53** 两条是 16 簇下的平手（+383、se 522 与 +152、se 352）。
  先把功效说在前面：两条边的**点估计都在 500 地板之下**，所以本条的先验是"量出一个有界平手"，
  不是"再加簇数就能变赢"；本条的价值在于把"打不赢"换成**带区间的结论**，让上传决定不再靠 16 簇的噪声。
- **唯一变化**：只加样本量。`e9f4024bd018` 分别对 `80b97ae30c0f`（基座，带次 `10513-11025`）
  与对 `20fe549dd457`（v53，带次 `11026-11538`）各跑 **513 簇 × 镜像双座**（合计 2,052 局）。
  两条带次均 `KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict` 实数核过（声明 FREE 且缓存行数 0）。
  字节不改、考官不改、判定线与 §4.22 逐字相同（`|每簇中位|>500 且 >2×SE`）。
- **冻结对照**：§4.22 在 `9800-9815` 的 16 簇读数（两条边各 32 局），本条不复用其行。
- **停止条件**：① 两条边都过门 ⇒ `nb3` 是本仓第一支**对全部六支具名考官都过门**的字节（population≡v15，§4.22 已证），
  随即按 §4.24 的同一口径进发布验证并把上传命令交操作者；
  ② 任一不过门 ⇒ 如实报"该边是有界平手或负"，给出中位与 se，并停：**不再加样本、不加格子、不改判定线**。
- **class**：`PRODUCTION_CANDIDATE`（只有①发生才进发布验证）。
- **算力**：2,052 局 ≈ **20-25 分钟 @12 worker**（实测 60-108 局/分）。

### 4.29 任务简报（路线第 11 条）：基座作者自己出厂关掉的三层还剩多少——`room_guard`／`clamp_sells`／`budget_guard`

- **为什么是它**：`nb3` 现在对六支具名考官**零败边**，唯一打不赢的是基座（§4.28：−86、CI [−239,+67]）。
  基座 `80b97ae30c0f` 的实现把自己的 `DEFAULT_SETTINGS`（`:263`，九层全 `True`）**在出厂那行改回六个 `False`**
  （`:951`），§4.19 只量过其中两层（`dead_stock`／`terminal_liquidation`，收工时未售存货上界判负）。
  剩下四层里 **`front_run` 可以零局判结构惰性**：调用点是 `if cfg["front_run"] and self.opponent_plan:`（`:487-488`），
  而基座出厂没有 `opponent_plan`（`make_agent(... opponent_plan=None)`，`:986` 未传）⇒ 打不打开都不做事，
  要它做事就得先造对手计划，那属于"对手估计须先过闭环门"的未授权区。
  **另外三层从未被测**，而且各自正对着档案里量到过的绑约束：
  `room_guard`＝"hour 23 把仓容压在 ≤99"（`:235`）对**100 格共用仓容才是绑约束**（按住 96 件奶＝−66,060）；
  `clamp_sells`＝"把 SELL 数量夹到投影库存、保留市场槽位"（`:855-875`）对**输局差在卖单被废 1,220 对 266 件**；
  `budget_guard`＝"按 72 拍预算块给采购配钱"（`:234`）对**早买不成交 −12,856／加买第三块地 −13,251** 那两条采购账。
  负先验一起报：**作者把九层里的六层留在 `False` 出厂**，按第49卡口径这只提高怀疑等级，不是测前的否决。
- **唯一变化**：只把 `:951` 那行的一个开关从 `False` 改成 `True`，其余字节逐位相同；
  变体集＝{`room_guard`、`clamp_sells`、`budget_guard`、三层全开}，共 4 个。
- **冻结对照**：基座出厂字节（＝已上线 `56506970`）；**同字节自检**必须逐簇精确 0.0。
- **停止条件**：① **先证可达再测效应**（第65卡形状：194 次机会只允许开火 3.2 次）——
  每变体跑 2 局，从层函数入口/出口比对动作，计"改动了动作的拍数"与"被改动的件数"；
  改动为 0 的变体判 `DECIDED_LAYER_INERT`，**不给它上门**；
  ② 过门的定义仍是 `|每簇中位|>500 且 >2×SE`，对**基座**与对 **`nb3`** 两条边，且在第二条独立带次复现符号；
  ③ 没有变体过门 ⇒ 直报"基座出厂关掉的这三层在本池拿不到可晋级增益"，把基座标为**本池不可击败的字节**并停，
  不加层、不改判定线、不动 `front_run`（它已被结构判惰性）。
- **算力**：可达探 4 变体 × 2 局＝8 局；门 4 变体 × 2 对手 × 16 簇 × 2 座＝256 局；
  过门者在第二带次再 32 局/边 ⇒ **合计 ≤ 400 局 ≈ 6 分钟 @12 worker**。
  带次 A `11539-11554`、B `11555-11570`（跑前 `KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict` 实数核）。
- **class**：`PRODUCTION_CANDIDATE`（过门的变体才进发布验证与上传命令）。

### 4.30 任务简报（路线第 12 条，DIAGNOSTIC）：每拍十个市场单到底用满没有——回放里"卖得多"的第一性检验

- **为什么是它**：§4.26 的配对读数说顶层赢家在失血窗口**挂单卖 +4.0（0.65）、买料 −0.5（0.38）**，
  而引擎把 `max_orders` 钉成**每拍 10 个市场单**（`DEFAULT_SETTINGS`，基座 `:263`）。
  所以"卖得多"有两种成因，处置完全不同：**(a) 我们主动少挂**（策略选择，属阈值/规则层，多半已被 §4.21/§4.29 覆盖），
  **(b) 我们想挂却挂不满**（被仓容/手/可卖件数卡住的**可达性**问题，第65卡与肥料那条同形状）。
  本条先零成本区分 (a)/(b)，不然后面的钱花在错的一边。
- **唯一变化（G0，零对局门）**：只统计动作形状，不测金币。三件字节（基座 `80b97ae30c0f`、melon 薄底盘 `a46d3f67db60`、
  `nb3 e9f4024bd018`）各跑 2 局，量每拍 `len(market)` 与其中 SELL 件数；同一把尺子量顶层语料 40 局的**赢家席/输家席**
  （复用 `tools/window_profile_contrast.py` 的通道解析，市场单在 `action['market']`）。
- **停止条件**：① 若我方与顶层赢家一样**常态用满 10 单** ⇒ 判 `DECIDED_MARKET_SLOTS_NOT_THE_HANDLE`，本条到此为止，不开后续卡；
  ② 若我方**常态低于顶层赢家**（差 ≥2 单/拍且分布不重叠）⇒ 才允许开后续卡，
  且下一张必须先回答"多出来的槽位能挂什么"（可卖件数与仓容可达性），不得直接改阈值；
  ③ 中间地带 ⇒ 判未分辨并停，不加局数。
- **算力**：6 局本地对局＋40 局已录回放解析，≈2 分钟；零门预算。
- **class**：`DIAGNOSTIC`（只答成因，不 authorize 实现或上传）。

### 4.31 任务简报（路线第 13 条）：把放行阀的 θ 当常数枚举——`V9_RACEGATE_MARGIN` 十个档，含"把阀关掉"那一端

- **为什么是它（也不是重开 §4.20/§4.21）**：`docs/ROUTE.md` §3 第⓪项写的顺序是**先枚举 θ、再学 `V`**；
  §4.20 只把"这个把手可不可达"量成正（每局 216 次合格调用、944-1,032 件被填），§4.21 直接跳到"用 Ridge 动态调它"并判负
  （**只测了 `gain=+12` 一个符号方向，反号两格按当时停止条件没跑**）⇒ **θ 本身从未被枚举过**。
  实现事实（现读基座字节）：阀在 `:3987 _r36_reserve`，窗口 `192 ≤ step < 696`；
  `glutted = {i: prices[i] <= V9_RACEGATE_BASE[i] + V9_RACEGATE_MARGIN}`（`:3992-3993`），
  **`glutted` 为空时直接走 `_V9_RACEGATE_RESERVE`＝上一层原始磁带**（`:3991`）⇒
  `MARGIN` 很负＝**把阀关掉**（回到父磁带），很正＝**每拍都开阀**；出厂 `MARGIN = 0`（`:3982`）。
  所以这一档扫的是"这个阀到底该不该开、开多狠"，两端都是**结构不同的代理**，不是微调。
- **唯一变化**：在基座字节末尾**追加一行** `V9_RACEGATE_MARGIN = <c>`（调用点以 `LOAD_GLOBAL` 读 ⇒ 不改函数体即生效，
  §4.21 已证这条注入路径可用），其余字节逐位相同；档位 **c ∈ {−1000, −120, −60, −30, −15, +15, +30, +60, +120, +1000}** ＝ 10 格
  （`c=0` 就是出厂字节，不占格）。
- **冻结对照**：基座出厂字节（＝已上线 `56506970`）；**同字节自检必须逐簇精确 0.0**。
- **停止条件**：① 每格先跑交付探（1 局读 `V9_RACEGATE_MARGIN` 生效前后的动作差异，证明常数真的改了行为）；
  ② 每格对基座跑 16 簇 × 双座（A 带次 `11603-11618`），**`|每簇中位|>500 且 >2×SE` 才算开门**；
  ③ 开门的格子再对其余五支具名考官各跑 16 簇，并要求在 B 带次 `11619-11634` 复现符号；
  ④ 十格全不过门 ⇒ 直报"放行阀的 θ 在本池没有可晋级档位（含关掉阀）"并停，**不加档、不改判定线、不回去训 `V`**。
- **算力**：交付探 10 局；A 带门 10 格 × 32 局＝320 局（≈5 分钟 @12 worker）；开门者再 ≤5 格 × 5 考官 × 32 局；
  B 带次只给仍然活着的格子。**总预算 ≤ 1,200 局 ≈ 18 分钟。**
- **class**：`PRODUCTION_CANDIDATE`（过门即进发布验证；常数烧进字节，线上零模型、零依赖）。

### 4.32 任务简报（路线第 14 条，DIAGNOSTIC）：2026-09-28 新到的公开件里有没有能推翻基座的东西

- **为什么是它**：基座现在是本池唯一没被任何字节打赢过的一支（§4.28/§4.31），所以"打赢所有本地代码"只剩一条外源路：
  **公开笔记本里比 09-27 那次筛查更新的东西**。本条只筛查，不做任何晋级判断。
- **唯一变化（零门预算）**：用 `tools/open_source_lineage_ingest.py` 拉取按 `lastRunTime` 排序的**最新 6 个**公开笔记本
  （含 09-28 当天两个），抽出可加载 agent，**按内容哈希**与 `payloads/` 里已量的载荷去重（工具的 `novelty` 判词本轮实测两个方向都错，见下方缺陷条）。
- **冻结对照**：基座 `80b97ae30c0f` ＋ 零败边格 `nb3 e9f4024bd018`（对基座 −86、CI [−239,+67]，513 簇）。
- **停止条件**：① 新字节必须能加载并通过 identity probe 才进门；② 每个新 agent 对基座与对 `nb3` 各跑 16 簇 × 双座，
  **只有 `|每簇中位|>500 且 >2×SE` 打赢基座才算"外源出现更强物体"**，此时才允许开拼接/移植卡（另立简报）；
  ③ 否则直报"09-28 的公开件里没有能推翻基座的东西"并停，不加源、不降门槛。
- **算力**：抓取＋1 个新 agent × 2 对手 × 32 局 ＝ 64 局 ≈ 1 分钟。
- **class**：`DIAGNOSTIC`。
- **仪器缺陷（本轮实测、已就地修）**：`tools/open_source_lineage_ingest.py` 的去重只比 `lineage-dag` 里的 22 个库哈希＋出厂索引，
  **不扫 `.research/.../payloads/` 里已量过的 323 个载荷** ⇒ 本轮 `guruprasaathas v53e01`（`ec8851db556a`，**早已在库**）被判
  `NEW_BYTES_NOT_PREVIOUSLY_HELD`，而 `flexonafft/multi-route`（`36812d632b18`，**新字节**）被判 `ALREADY_IN_LOCAL_LIBRARY`。
  两个方向都错＝筛查会既漏掉真新品又把旧品当候选；修法是把载荷库按内容哈希并进同一份索引，并加 t0 契约测试钉住。

### 4.33 任务简报（路线第 15 条）：把 `nb3` 剩下的三条"过门"边也量到 513 簇——先怀疑自己的数

- **为什么是它**：本轮已经两次被同一件事打过：**16 簇的"过门赢"加功效后变了数**——对基座 +383 → **−86**、
  对在槽那支 +1,292（未判定）→ **+738（过门）**。`nb3` 现在对外宣称的五条过门边里，
  **melon 薄底盘 +3,152、population/v15 +15,920、pipe18 +19,116 三条仍停在 16 簇**（se 1,080-1,719）。
  上线决定要用的是能站住的数，所以这三条按同一功效重量一遍；**若哪条不再过门，就以新数改判并写进台账**，
  不是"再解释一下"。
- **唯一变化**：只加样本量。`e9f4024bd018` 分别对 `a46d3f67db60`、`98df1455ad92`、`a4a563c66ea8` 各跑 **513 簇 × 镜像双座**
  （合计 3,078 局 ≈ 51 分钟 @12 worker），带次 `11651-12163`（`KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict`
  实数核过：声明 FREE 且缓存行数 0）。考官字节、判定线（`|每簇中位|>500 且 >2×SE`）、簇定义（同 seed 双座均值）与 §4.22 逐字相同。
- **冻结对照**：§4.22 在 `9800-9815` 的 16 簇读数（同一格的三条边）。**新带次独立，不复用旧行。**
- **停止条件**：① 三条边都仍过门 ⇒ `nb3` 的"零败边＋五条过门"升级为**带 513 簇功效的结论**，写进 §4.28 收官读数；
  ② 任一条不再过门 ⇒ **就地改判并写"该边此前是 16 簇噪声"**，`nb3` 的宣称按实测收窄；
  ③ 不追加对手、不加簇数赌显著性、不挪门槛。
- **class**：`DIAGNOSTIC`（它只把已经上线的那支的既有主张量实，不产生新的晋级候选）。
- **判定（2026-09-28 10:2xZ，3,078 局、0 error／0 非法回合）**：**三条边全部仍过门 ⇒ 停止条件①成立**，
  `nb3` 的"零败边＋五条过门"升级为**带 513 簇功效的结论**。逐条（每簇中位／se／领先簇数／簇间 sd）：

  | 对手 | 16 簇读数（§4.22） | 513 簇读数 | 领先簇数 | 95% CI | 判定 |
  |---|---|---|---|---|---|
  | `98df1455ad92` population | +15,920.5（se 1,718.7、16/16） | **+15,522.5（se 262.7）** | **513/513** | [+15,008, +16,037] | 过门，且点估计没动 |
  | `d6565929be52` v15（与上一行同一份玩法） | +15,920.5（逐位相同） | **+15,522.5（逐位相同）** | 513/513 | 同上 | 同一条边的两个名字 |
  | `a4a563c66ea8` pipe18 | +19,116.5（se 1,651.2、16/16） | **+16,952.0（se 265.5）** | **513/513** | [+16,432, +17,472] | 过门；幅度比 16 簇读数低 2,165 |
  | `a46d3f67db60` melon 薄底盘 | +3,152.0（se 1,079.9、16/16） | **+2,756.0（se 143.2）** | 500/513 | [+2,475, +3,037] | 过门；**13 簇落后**＝16 簇"16/16"是运气 |

  - **本条真正买到的东西**：三条边的 se 从 1,080-1,719 收到 **143-266**，也就是宣称现在站得住；
    同时**幅度全部低于 16 簇读数**（−2,165／−397／−396），这与 §4.28 那条"16 簇的过门赢加功效后变小"同向。
    melon 薄底盘那条从 16/16 变成 500/513 ⇒ **"每簇都领先"从来不是真话，只是样本小**。
  - **仪器自检（先跑 known-answer 再读新数）**：同一台 `tools/oss_panel_edge_statistics.py` 在旧带次
    `9800-9815` 上重跑 §4.22，六条边逐位复现记录值（+383.0／+152.5／+15,920.5／+3,152.0／+19,116.5），
    ⇒ 读取路径与座位镜像规则没问题；产物 `.scratch/knownanswer_422.json`（临时件，结论已抄进本条）。
  - **合起来的收官读数（替换 §4.29 里那句"五条过门停在 16 簇"）**：`nb3` 对六支具名考官
    **零败边、五条过门**，且五条全部有 509-513 簇功效：population·v15 **+15,522**／pipe18 **+16,952**／
    melon 薄底盘 **+2,756**／v53 **+664**（§4.28）／在槽那支 **+738**（§4.27）；
    **【2026-09-28 22:4xZ 就地订正】**其中 v53 那条因**入口解析缺陷**重打为 **+255（se 78.1）＝未分辨**，
    过门条数按 §4.41 追加判定降为四条；本节其余四条不变。
    唯一没打赢的是**基座 −86.0（se 78.2、CI [−239, +67]，513 簇）＝有界平手**。
  - **仍然没有达成目标的那一句**：`nb3` 不是"打赢所有本地代码"，是"对所有本地考官没有败边、与基座打平"。
  - 证据：`src/agent/experiments/results/nb3-edges-at-power/powered_edges_band11651.json`
    （逐边中位／se／簇间 sd／error 与非法行数；带次 `11651-12163` 已登记进
    `replay_catalog/references/seed-bands-consumed-pending.json`）。

### 4.34 任务简报（路线第 16 条，DIAGNOSTIC）：上线那支在"日 23–28"崩掉的那 6 场，对手在后六天做了什么我们没做的

- **为什么是它**：`56632891` 在 10:26Z 是 52 场公开局 39 胜 13 负（0.750）。把 53 个原始录像逐拍解析、按输的形状分组后，
  **结构性失血只集中在一个窗口**：6 场大负的现金差到日 9 还只有 −24，日 21 −165、**日 25 −1,137、日 28 −2,043**；
  另外 7 场薄负全程在 ±450 以内晃（终局 −45…−651）＝硬币负。39 场胜路的差从日 7 就建立（+673）并复利到 +15,842。
  ⇒ 唯一没扫过的窗口是**日 23–28**（§4.26 扫的接管窗是日 6–12）。操作者 2026-09-28 点名的"看 TOP 选手对局找差距"
  落到具体位置就是这里：这 6 场的对手榜位 366–2,040（榜面快照 `2026-09-27T08:54`），是比我们高、且**在日 23 之后才拉开**的一批。
- **唯一变化**：**只在回放侧读数，不改任何包、不跑一场引擎局**。把 `tools/window_profile_contrast.py` 的窗口从写死的三条
  改成 `--window LO-HI`（可重复；**默认值与今天逐字相同 ⇒ 既有行为不变**，配一条契约测钉住），
  然后对"6 场崩盘局"与"39 场胜局"各跑一次逐动词配对对比（同一局内胜座−负座），窗口取日 23–28＝步 552–720。
- **冻结对照**：同一台仪器在同一份输入上今天已产出的三条窗口读数（§4.20 那 40 局的产物），
  加上 39 场胜局自己的同期对比——**先问"我们赢的时候后六天在做什么"，再问"输的时候少了什么"**。
- **停止条件**：① 只有当某条动词通道在 6 场里 **6/6 逐场同向**，且该通道换算成金币的**上界 ≥2,000/簇**，才登记下一张生产卡；
  ② 6 场不同向（各崩各的）⇒ 判"崩盘形状不唯一"并停，**不提任何机制**；
  ③ 不追加录像场次赌模式；回放相关只作归因，不当反事实价值（`AGENTS.md` 证据顺序）。
- **顺带必须上报的一处口径错位（不改判定线，归操作者裁定）**：本条同时产出一张"每局金币→胜率"的换算表——
  按这 52 场的实际差分布，`+700/局 ⇒ 0.750→0.885（+13.5pp）`、`+2,000 ⇒ 0.923`、`+5,000 ⇒ 0.981`；
  而内部资助线钉在 +2,000/簇。**金币线与榜分口径的排序不一致是第二次出现**（第65卡记过一次），
  差别是这次有具体换算表。本条不动任何门槛，只把它变成看得见的数。
- **class**：`DIAGNOSTIC`（`submission_capable: no`；它产生假设与量级，不授权实现或晋级）。
- **算力**：**0 场引擎局**；解析 45 个已在盘的本地录像（`replay/56632891/`，gitignored），秒级。
- **证据去向**：`src/agent/experiments/results/live-blowout-window-read/`。
- **判定（2026-09-28 10:4xZ，0 场引擎局，解析 52 个在盘录像）**：**没有任何一条动词通道给出可上手的差异 ⇒ 按停止条件②收口，不开生产卡**；
  但"钱在哪一步丢掉"这条是实的，逐条：
  - **崩盘确实只在后六天**：6 场大负 **6/6 场**对手在日 22→28 挣得比我们多，我方中位 **+20,331** 对 **+22,625**（差 **+2,294**）；
    同一窗口我们赢的 39 场是 **+32,062 对 +24,021**（我们多 +8,041）；7 场薄负是 **22,024 对 22,269**（差 245）＝真硬币局。
    ⇒ 与 §4.34 立项时的曲线一致：**日 21 之前不分胜负，胜负在日 22–28 定**。
  - **"季末多挂多卖"这个第一反应被 6/6 否证**：崩盘局后六天**我们挂得更多**（中位 138 单 对 110 单），
    但**挂牌中位价更低**（**4.0 对 6.0**），仍然收得更少。薄负与胜局两侧挂牌价相同（4.0 对 4.0）⇒
    价格档位在"我们输得多的那 6 场"里才分得开，而那意味着**差异不在动作数量上**。
  - **动作计数不是载体**：`SELL` 在本窗口的配对中位是 **−11 单（6 场里只有 1 场对手挂得比我们多）**，
    `PLANT/WATER/CARE/HIRE/FERTILIZE/PICKUP` 全部中位 0～+1 单、方向不一致 ⇒ 停止条件①要求的"6/6 同向通道"没有满足。
  - **后段出货件数（改完仪器才读到）**：崩盘局我方出 120 件（EGG 1／FERTILIZER 52／MILK 16／WHEAT 51），
    对手出 152 件（多 STRAWBERRY 31、WOOL 6）；**日 28 两侧仍各握约 95 件**（清仓发生在最后两天，与第57卡"季末仓空"不矛盾）。
    反向证据必须一起报：**我们赢的那 39 场里对手后段出了 56 件 MELON** ⇒ 高价值件不是"对手强弱"的判别式，
    本条不能把它升格成机制。
  - **仪器缺一次读数的记录（会复发，所以写下来）**：首版从 `farm['shed']` 取存货，正确位置是
    `observation['private']`（`shed`／`inventories`／`seeds`），于是两侧都读成 0.0。
    与 §4.20 那次"只数 `farmer`/`hands` 把所有 BUY 报成 0"是同一类错——**字段位置没核就开数**。
  - **交给操作者的那张某条口径错位的底稿**（本条不改任何门槛）：见下方 §4.35 的登记理由。
  - 证据：`src/agent/experiments/results/live-blowout-window-read/contrast_{big_loss,thin_loss,win}_day23_28.json`
    ＋三份 `_ids.txt`；日曲线与后段出货在 `.scratch/`（未登记，按 `AGENTS.md` 不得作为可引证据）。

### 4.35 任务简报（路线第 17 条）：把"量过但不恶化"的臂叠成一个字节，按操作者改的口径验收——**验收线换了，门禁一条不减**

- **换口径是操作者的决定，原文记录**：2026-09-28 操作者裁定"＋2,000 这种判法有一点粗粒度……之前的试验记录里有不少
  **加上去不恶化的模块**，我们可以拿来试试，**只要不恶化，上线不超时限不超内存**即可"。
  本条因此把资助线从 **＋2,000/簇 降到 ＋700/簇**（`>500` 与 `>2×SE` 两半原样不动）；仍要求：`AGENTS.md` 全部不可谈判运行规则、fail-closed 提交守卫、
  完整发布验证、零崩溃零非法动作、回合时限与内存实测、以及 latest-two 里留着可恢复的 incumbent。
- **为什么是它（数据不是感觉）**：§4.34 量到崩盘局的损失是**后六天 +2,294 金币/局**，而按 52 场公开局的实际差分布，
  每局金币→胜率的换算是 **+200 ⇒ +5.8pp、+700 ⇒ +13.5pp、+2,000 ⇒ +17.3pp**。
  ⇒ 榜分口径下值钱的恰恰是被旧资助线筛掉的那一档。普查主线上全部证据（`.scratch/harvest.py`，脚本未入库）读出
  **15 个对基座非负的臂**：population/v15 **+545**、6 个接管格 **+383…+476.5**、3 个放行阀档 **+101.5/+248.5/+316.5**、
  1 个 09-26 到达件 **+258**、1 格 **−0.0**。⇒ 这就是操作者说的"富矿"的完整清单。
- **唯一变化**：**只换验收口径，不改考官集、不改簇定义、不加格子**。两步——
  ① 这 15 臂此前只对**基座**量过，**没有一条对 `nb3` 量过**（普查表 `vs nb3+` 全空）；
  先逐一在 `nb3` 字节上量 16 簇 × 镜像双座（约 480 局），留下对 `nb3` 非负的臂；
  ② 把剩下机制互不相干的臂（放行阀 θ、接管步位、出厂层开关是三类不同代码）**叠成一个复合字节**，
  对 `nb3` 跑 **513 簇 × 镜像双座**（1,026 局）单侧非劣读数。判定线本身**原样上报**中位／se／CI，不折算成新门槛。
- **冻结对照**：`e9f4024bd018`（＝已上线 `56632891`，在槽）。
- **停止条件（2026-09-28 10:4xZ 按操作者裁定改写一次：资助线 +2,000/簇 ⇒ **+700/簇**，`>500` 与 `>2×SE` 两半不动，
  门禁一条不减；理由与实测换算表见 `docs/ROUTE.md` §3 末"资助线下调"条）**：
  ① **叠成的那一个字节**对 `nb3` 在 **513 簇 × 镜像双座** 上 `|每簇中位| > +700 金币` 且 `> 2×SE` ⇒ 进发布验证，
  上传命令交操作者；
  ② 单臂**允许低于 700**，但只收"对点 ≥0 且机制互不相干"的臂；**"未分辨"一律不许写成"无副作用"**——
  这 15 臂的"不恶化"绝大多数来自 16 簇（se 143–520）的未分辨，不是量出来的零，所以**判的对象是叠完的那一个字节，不是每一臂**；
  ③ 叠件不过线 ⇒ 就地拆臂回退并报告是哪一臂拖的，**不再叠第二轮**（不靠加臂赌显著性）；
  ④ 时延或内存实测不过 ⇒ **直接不上传**，这一条不在谈判范围内；
  ⑤ 不追加对手、不改簇定义、不挪 `>500`／`>2×SE` 任何一半。
- **class**：`PRODUCTION_CANDIDATE`（只有①发生才进发布验证与上传；上传本身仍归操作者）。
- **算力**：①约 480 局＋②1,026 局 ≈ **20–25 分钟 @12 worker**；带次从 `12164` 起新开，跑前逐条
  `KAG_OSS_LADDER_ROOT=… check_seed_band_free.py --strict` 实数核。
- **方法按操作者 2026-09-28 10:5xZ 的指示改成消融**（原话："建议采用消融实验来观测改进模块的有效性/非退化"）：
  判"模块值不值钱"不再单独摆着量，而是**先全叠上，再逐个拆**，边际＝`S − (S−k)`，两侧同带次同座位、共同对手都是 `nb3`。
  这与本池已四次量到的"强弱不由可分离模块承载"同口径——**单臂屏幕只能筛掉明显有害的，不能给任何臂定价**。
- **屏幕先跑，它把"替换"和"叠件"分开了（320 局，0 error／0 非法，带次 `12164-12179`）**：
  15 个对基座非负的臂里，能加载且未量过 `nb3` 的 10 个逐一 vs `nb3` 重测，结果是
  **`wins=0 losses=0 undifferentiated=10`**——逐条 `nb3 − 臂` 中位 −4.5…+566.5，**se 407-2,849**。
  ⇒ 它们对基座那些 +383…+545 的读数在直接对着 `nb3` 时**全部塌回未分辨**，"换一格"这条路不是改进，是同一档强弱换个名字。
  证据：`src/agent/experiments/results/non-degrading-stack/screen_vs_nb3_band12164.json`。
- **于是可叠的旋钮只剩一条真交叠：放行阀 θ × 接管步位**（字节事实，不是选择）：
  接管模板 `d84bb60b0547` 的语义是 **chassis 管前段、donor 从 `_TAKEOVER_STEP` 起接管**，而基座的阀只在 `192 ≤ step < 696` 生效
  ⇒ **θ 与"接管在 192"互斥**（阀还没跑到就被接管了），能叠的是 **θ × 步位∈{384, 480}**。
  面板因此是一个 2×2：`θ∈{0(出厂), −1000} × 步位∈{384, 480}`，四格对手全是 `nb3`，
  其中 θ=0 两格＝已有字节 `21480855dbd5`／`9776001c03ee`（不重建），θ=−1000 两格＝本条新建
  `e3cd6ecdab8a`／`c98580612f8f`（manifest `non-degrading-stack/theta_takeover_composites.json`，`template_hash_ok: true`）。
  边际读法：`θ@384 = e3cd6ecdab8a − 21480855dbd5`、`θ@480 = c98580612f8f − 9776001c03ee`、
  `步位@θ = c98580612f8f − e3cd6ecdab8a`。另带两格单旋钮（`75fa1c89dde4`＝只 θ、`5a770798498b`＝只接管@192）作交叉核对。
- **一条必须先过的可达性检查**：阀在 chassis 里，chassis 是被嵌进模板里执行的，`tools/base_theta_variants.py probe`
  那套"数阀改了几拍"的探针**在复合格上取不到 `_r36_reserve`**（它不是复合格模块级属性）。
  ⇒ 可达性改由**同种子两臂动作流逐拍对比**来证：若 θ 两臂在 192–步位区间动作逐拍相同，则该臂**惰性**，
  面板读到的 0 是"没接上"而不是"没效应"——这两种 0 必须分开报。
- **算力**：屏幕 320 局（跑完）＋ 2×2 面板 6 臂 × 64 簇 × 双座 ＝ **768 局 ≈ 12-15 分钟 @12 worker**
  （带次 `12196-12259`，`--strict` 实数核过 FREE 且缓存 0 行）；终判若过线再加 513 簇 1,026 局。
  选 64 簇的理由：这类近重复字节 `sd簇≈1,800-2,900` ⇒ 64 簇 se ≈ 225-360，**+700 是 2-3 个 SE，量得动**，16 簇量不动。

- **叠件的底必须是基座，不是 `nb3` 的 melon 底盘（这条是字节事实，不是选择）**：
  `_r36_reserve`／`V9_RACEGATE_MARGIN` 在基座里出现 11 次、在 `nb3` 里 **0 次** ⇒ 放行阀与出厂层这类旋钮
  在 `nb3` 的字节上**没有挂载点**。而普查里那 6 个非负接管格 `5a770798498b/21480855dbd5/9776001c03ee/ff462b22ed60/
  2534b4a1923f/c8e82c68e973` 的 carrier 恰好都是基座（`80b97ae30c0f`）、donor 是 population 或 v15、步位 192/384/480
  ⇒ **基座这条线天然容得下三个旋钮**：接管（carrier×donor×步位）、放行阀 θ、出厂层开关。
  ⇒ 本条实际要量的对象是"**基座 ⊕ 接管 ⊕ θ ⊕ 出厂层**"这一个字节及其四条消融臂。
- **算力**：屏幕 320 局（跑完）＋消融面板 6 臂 × 32 局 ≈ 200 局 ＋ 终判 1,026 局 ≈ **合计 1,550 局、25 分钟 @12 worker**；
  带次 `12164-12179`（屏幕，已跑）、`12180-12195`（消融面板），跑前逐条 `--strict` 实数核。
### 4.50 任务简报（把自家公开局的对手按榜面名次分桶：奖牌区到底是怎么输的，先量分布再谈机制）

- **登记时间**：2026-09-29T05:42Z，先于任何取数运行。操作者 05:20Z 指名"看最新回放，一方面观察我们和
  TOP 选手的差距，一方面关注次顶级的对局；根据以往提交，我们对阵奖牌区（前 1000 名）的胜率都比较低"
  ——这是一句可测的分布断言，本轮把它变成数。
- **为什么是它**：`docs/CLOSED_AXES.md` 里没有"按对手名次分桶的自家胜率"这一行。§1 那条
  "rank 1-10 中位末拍现金 106,221／rank 1001-5000 98,022／我方 97,854" 是**未登记的规划读数**，
  而且它量的是"对手挣多少"，不是"我们输给谁"。
- **唯一变化**：**给每个对手安一个名次桶**（1-100／101-500／501-1000／1001-3000／3001 以后，
  另设"榜面 join 不上"一类），名次取 05:39:58Z 全量榜面（10,145 行）。
  胜负判据、席位读法、奖励口径全部沿用观测器缓存里已有的字段（`state.json` 每条摘要含双方队名与双方奖励），
  不新增假设。自家局的**日期**用 `competitions episodes <ref> --csv` 的 `createTime`——
  缓存里的 `captured_at` 只是下载时刻，不当比赛日期用。
- **冻结对照**：① 观测器自己记的 `own_results`（提交号→局号→W/L/D），与本轮按队名算出的胜负必须逐局一致；
  ② §1 里 09-23 那次自家 71 局（胜率 0.437、中位差 −61）作形状参照。
- **停止条件**：① 对照 ① 若有不一致 ⇒ 只修仪器，不报任何桶级结论；
  ② 每个桶必须同时报 `n`、该桶内**不同对手队**的支数、胜率与 Wilson 区间、中位与均值差额；
  ③ `n<20` 或对手不足 3 支的桶只报事实、判"未分辨"，不许外推胜率；
  ④ join 不上榜面的局必须报条数与样例，不许静默丢弃（缓存里已有非 ASCII 队名被腐蚀的例子）；
  ⑤ class `DIAGNOSTIC`、`submission_capable=false`：不打引擎局、不产生候选、不授权上传、不动线上槽；
  ⑥ 在同一批已登记行上**追加一条读数**（先于计算登记于此）：把"我方末拍现金多 X 金币"直接重算胜负，
     X 取 350／700／1,400／2,000，报每桶胜率变化。这条读数的边界必须写死：
     **它假设对手行为不随我们多花钱而变**，而金币是在同一个市场里挣的，所以它是**上界方向的规划读数，
     不是反事实**；按 §4.26（回放形状不能当反事实价值）它**不授权任何轴的开启或任何候选**。
- **算力**：**0 引擎局**；读 1,069 条缓存摘要 ＋ 1 份全量榜面 ＋ 每条几十行的 `episodes` 列表调用。
- **证据去向**：`src/agent/experiments/results/medal-zone-replay-gap/`。
- **判定（2026-09-29T05:52Z；`bucketed_own_games.json`，715 场自家公开局）**：
  操作者那句"对阵奖牌区胜率比较低"**成立，并且第一次带上了分桶数**。
  1. **仪器先过恒等对照**：715 场按队名与末拍现金重算的 W/L/D，与观测器自己逐局记的字母
     **0 处不一致**（`identity_control.mismatches=0`，715 场全部有记录字母可比）。
     双座都是我们的局：0 场（若有会记为不一致，不进球）。
  2. **按对手名次的自家胜率**（名次取 05:39:58Z 全量榜面 10,145 行；我方当时第 2090、1646.3 分）：
     1-100 场 **0.294**（n=17，17 场不足 20 ⇒ 判"未分辨"）／101-500 **0.272**（n=81，Wilson 0.187-0.377）／
     501-1000 **0.325**（n=114，0.246-0.415）／1001-3000 **0.398**（n=427，0.353-0.445）／
     3001 以后 **0.744**（n=43，0.598-0.851）；榜面 join 不上 33 场（0.273，队名腐蚀或已改名，样例见产物）。
     **合并奖牌区（1-1000）＝0.302（212 场，0.244-0.367）；区外＝0.430（470 场，0.386-0.475）**。
  3. **透过现象看本质（这是本轮真正新的一条）**：**输的方式不是"被拉开"，是"差一点点"**。
     对奖牌区 212 场：我方中位末拍现金 **98,171**，对手 **100,094** ⇒ 中位差 **−299**；
     137 场败局里 **55 场（40%）在 −700 以内、35 场在 −350 以内**，另有 **11 场现金逐位相等判平**。
     同时**次顶级之间互打的 257 场**（两侧都在 1-1000）中位胜差 **4,071 金币、0 场平局**。
     ⇒ 同一个奖牌区，他们互相能拉开 4 千，我们与他们只隔 3 百——
     **我们与奖牌区的差距在我们这一侧是"末拍现金的零头"，不在他们的执行力里**。
     这条与 §1 里"nb3 的 7 场是 700 金币内硬币负"、以及 `docs/CLOSED_AXES.md` 机制线全部小 Effects 的判定**同向**，
     并且给出为什么那些 ≤700 的改动**在局内过不了门却在这条带上本该翻转胜负**：门的判据是"每簇中位差"，
     而这里的胜负恰恰绑在几百金币的符号上。
  4. **⑥ 追加读数（登记先于计算，见停止条件⑥）**：把每场"我方末拍现金多 X"直接重算胜负。
     奖牌区翻转场数：**+350 ⇒ 64→110 胜（0.302→0.519）；+700 ⇒ 130（0.613）；+1,400 ⇒ 158（0.745）；+2,000 ⇒ 174（0.821）**。
     区外 470 场同步：0.430→0.638（+350）→0.719（+700）。
     **边界写死**：这条假设对手行为不随我们多花钱而变，而金币挣自同一个市场 ⇒ **上界方向的规划读数，不是反事实**，
     不授权开任何轴、不授权上传（§4.26）。它的用途只有一个：把"资助线 700/簇"翻成**胜率语言**——
     大约 **+31 个百分点**（在奖牌区这条带上）。
  5. **不能从这张表读出来的东西（先自己点名，免得下一轮被当成证据）**：
     ① 名次是**今天**的名次，局是**当时**打的，对手会进出奖牌区；
     ② 这 715 场是观测器**按列表顺序**下载的，不是全场的随机样本；
     ③ **桶级胜率是血统层面的合计，不是现役那两支的**：按自家提交号拆开，
     `56662072` 在缓存里只有 10 场且**奖牌区 0 场**，`56646184` 30 场里奖牌区 2 场，
     样本最大的三支是 `56506987`(104)/`56289850`(72)/`56575557`(56)——**全是早先的包**；
     ④ 未配对、未控座位，胜负与对手强弱同时变。
  6. **③④⑤ 的处置**：1-100 桶按停止条件③只报事实；join 不上的 33 场按停止条件④列在产物里。
     class `DIAGNOSTIC`，**不产生候选、不授权上传**；停止条件⑤照旧不动线上槽。
- **下一步（在同一张卡里只允许一条）**：这张表把"该找什么样的机制"钉死了——
  **要找的是能稳定带来 ≥700 末拍金币、且在日 22 以后才结算的改动**；
  而"现役两支在奖牌区的胜率"目前是**读不出的**（缓存里那 10/30 场）。
  两件事里 **(a)** 本轮我已经**自己跑了一次有界下载并把它作废**：
  `KAG_OSS_LADDER_ROOT=D:/project/kaggriculture python tools/observe_competition.py run
  --workspace D:/project/kaggriculture --lanes own --own-per-submission 30 --replays 40`
  （06:28:31Z→06:32:11Z，`status=COMPLETE`、错误 0 条、实取 12 场，缓存 1,069→1,081 条回放；
  **`--workspace` 必须显式给**，否则 linked worktree 会在自己脚边另起一份平行缓存——那次 126 MB 已删，
  规矩写进 `docs/HANDOVER.md` 工具表）。跑完的结论是**这条自我修正**：
  按自家提交号拆开，现役包 `56662072` 的 22 场对手**全部**落在 1001-3000（15 场）与 3001+（7 场）、
  **奖牌区 0 场** ⇒ **再多下自己的局也补不上 ③**，因为配对按分数带来，而我们的分数（1,646.3／第 2090）
  就住在 1001-3000 这一带。**"多看奖牌区"只有两条真路**：先涨分，或直接看第三方奖牌区互打的局
  （§4.50 已下 257 场，中位胜差 4,071、0 平）。**(b)** 仍然归你：是否把 §1 那条未登记的现金标尺正式并到这张表上报结论。
- **追加观察（2026-09-29T06:17Z，`src/agent/experiments/results/live-loss-autopsy/episode_115093583.json`；
  n＝1，不构成判定、不关轴不开轴）**：把在槽那支 `56662072` 目前缓存里唯一的败局（115093583，对 `Nadeem Kilani`）
  喂进**逐金币记录器**重放。**仪器先自证**：`reproduces=true`，两席引擎终局 `[159959, 158507]` 与录像奖励逐位相同，
  720 步、双 `DONE`，日内闭合 `days_checked=60 ok=true`（拒单 90 条、4,636 行），耗时 4.05 秒。
  分解（正值＝对手多挣）：**STRAWBERRY ＋1,213（件数项 ＋935＝多卖 5 件；价格项 ＋273）**、
  **FERTILIZER ＋599（件数项 ＋739＝多卖 18 件；价格项 −133）**、CARROT ＋97、MELON ＋47、MILK ＋12、
  **WHEAT −381 与 WOOL −64（这两件我们多挣）**。七件卖出项合计 **＋1,523**，而终局差 **1,452**
  ⇒ **非卖项上我们净 ＋71**；这张表的恒等式是"逐席逐日闭合"，**不是"分项和等于终局差"**，两句要一起引。
  **对操作者 09-28 那份审计的回答（就这一场）**：这场**不是那三个缺陷输的**——
  我方卖单被拒 **27** 条、对方 **62** 条，他们被拒更多还多卖 ⇒ ①"订单合并"不是本场损失来源（与已修的 −2/−6 同向）；
  交易 WHEAT 的那一层这场我们**反而多挣 381** ⇒ ③ BUYDIP 同拍收回（§4.49 量到 ≤147）更不是；
  两席收工**仓与背包都 0 件** ⇒ ②城镇需求模型解释不了它（没有卖不掉的存量）。
  ⇒ **输的是产量件数（草莓 5 件、肥料 18 件）**，而"多养/多产/多卖"已被第 59-62 卡与第 57 卡带数字关掉；
  **本场读数与那些关闭不冲突，也不构成重开理由**。
  **限度**：n＝1、单对手、无对照臂、且该对手榜面低于我们 ⇒ 只用于"先看一眼输在哪一类"，**不用于估价**。
- **第二场验尸（2026-09-29T06:34Z，n 累到＝2；`episode_115106761.json`）**：另一场败局也下到了盘上并同样重放成功
  （`reproduces=true`，两席引擎终局 67,702／67,988 与录像逐位相同，60 个席-日闭合 ok，17,777 行）。
  **两场的恒等式都逐席位精确闭合**：起始 3,000 ＋ 卖入 ＋ 买入 ＝ 终局，四席全中 ⇒
  差额可以完整地分成"卖得少/多"与"买得多/少"两侧，不必再留"未解释残差"。
  **而两场的形状相反**：
  · `115093583`（输 1,452）＝**卖得少**：卖入 183,923 对 185,446（**−1,523**），买入侧反而省 71；
    缺口在**草莓 5 件、肥料 18 件**。
  · `115106761`（输 286，对 2200 名 `sssskilo`）＝**买得贵**：我们卖入反而多 864，
    但买入多花 **1,150**，其中 **`BUY_PRODUCT:WHEAT` 一项就差 1,202**
    ——我们买 **3,358 件花 141,130＝42.03/件**，他们买 **3,387 件花 139,928＝41.31/件**
    ⇒ **少买 29 件却多付 1,202 金币**。
    **逐条买入账（这张表里最刺眼的事实）**：`BUY_ANIMAL:COW/GOOSE/SHEEP`、`BUY_LAND`、
    `BUY_SEED:CARROT/MELON/STRAWBERRY`、`HIRE` **七条逐金币相同（差 0）**，
    `BUY_SEED:WHEAT` 我们少花 80、`BUY_PRODUCT:FERTILIZER` 我们多花 28 ⇒
    **买入侧 1,150 的差里 1,202 来自小麦买入这一条**；卖出侧我们反而多 864。
    恒等式精确闭合：卖出差 −864 ＋ 买入差 ＋1,150 ＝ 终局差 ＋286（他们对我们）。
  **这不构成新轴，也不重开旧轴**：`docs/CLOSED_AXES.md` 第 55/56 行已经在 **175 场**上量过同一类
  （顶端档 `BUY_PRODUCT:WHEAT` 差 −3,021 金币/簇、我们这边"少付 1,692 却少卖 2,818"，
  **符号与顶端相反** ⇒ `NOT_A_HANDLE_IN_OUR_CLASS`）。**本场与那 175 场反号，正是 n=1 应有的样子**；
  真要动小麦买入价，必须在**同带次做配对**（第 60 卡 arm B 的 +5.0/簇就是这么量的），不能拿单场说话。
  **两场合起来对操作者那句"看最新回放"的实际回答**：现役包目前输的两场都不是"被强队拉开"，
  一场输在**卖出件数**、一场输在**单一商品的买入均价**，且两场差额 1,452 与 286 都远小于
  奖牌区互打的中位胜差 4,071 ⇒ **我们已经在同一条分的带上，问题在零和的最后一两百金币**。
- **第三条追加读数：把那两场的外推立刻打掉（2026-09-29T06:43Z，`wheat_census.json`＋`wheat_census.py`；
  标 `UNREGISTERED_POSTHOC`，只作规划，不关轴不开轴）**：单场看见 `BUY_PRODUCT:WHEAT` 差 1,202 金币之后，
  正确动作不是改它，是**先看这方向在自家全部现役局里是不是系统性的**。
  把逐金币记录器按进程内跑过在槽两支持有的 **52 场**录像（`56662072` 22 场＋`56646184` 30 场）：
  **52 场全读成功、0 场失败；每席恒等式残差最大 0.000；已知答案对照（那两场已提交的验尸件）逐位吻合**。
  小麦**买入单价差（对手−我方，金币/件）中位 ＋0.614、均值 ＋0.411**，
  **52 场里只有 14 场我方单价更贵**（⇒ `115106761` 那场我们贵 0.72/件，落在少数派里）；
  小麦**买入金额差中位 −306**（30/52 场我们花得更多）。
  ⇒ **"我方小麦买贵了"不是系统现象**，那 1,202 是单场价格路径噪声，与
  `docs/CLOSED_AXES.md` 第 55/56 行在 175 场上量的"符号与顶端相反、`NOT_A_HANDLE_IN_OUR_CLASS`"**同向**；
  **这一条把本轮自己刚写的"最刺眼的事实"降级成噪声**，这就是它该待的位置。
  顺带量到一件结构事实（**只是描述，不是因果**）：自家小麦买入量是**双峰**的——
  中位 **149 件**、p75 260 件，但有 **7 场超过 1,000 件**（最大 3,428 件）。
  这 7 场中位差额 ＋402、6 胜 1 负；其余 45 场中位差额 0、21 胜。
  ⇒ **包里有两条不同的世界线**（买入量差 20 倍不可能是"参数抖一下"，是**整段计划被路由到不同分支**），
  要动它得先在同带次做配对，把"哪条分支、由什么条件选中"量清楚——**本轮不动，且这属于操作者重排的范畴**。

### 4.49 任务简报（BUYDIP 到期释放被同拍再拆分：先问它在真实对局里发生不发生、值多少）

- **登记时间诚实说明**：本条写于 2026-09-29T05:27Z，**晚于** G0 普查（05:12:19Z–05:14:09Z 跑完）约 15 分钟。
  按 AGENTS.md 不回填假预注册：**G0 那份读数标 `UNREGISTERED_POSTHOC`**，只用于"这值不值得开一臂"的取舍，
  **不用作任何轴的关闭**；G2 配对臂（05:21Z 起跑）的问题、唯一变化与停止条件就是下面这几行，先于该臂落盘。
- **为什么是它**：操作者 05:20Z 的源码审计给出三件事，其中两件（订单合并、城镇需求模型）已各自量过并停；
  第三件只做到"构造反例复现"，**自然发生频率与终局损失未建立**。`docs/CLOSED_AXES.md` 里没有"订单到期释放被再延期"这一行
  （§二那行判的是季末一次性倒货，不同机制），所以这是开放轴。线上那支 `56662072` 正在攒局，先离线把频次与代价量清，
  再决定要不要动它一个字节。
- **唯一变化**：**一处控制流**——释放块在 `_bd_apply` 同一拍里 append 的 `BUY_PRODUCT WHEAT` 单，
  不再被随后的拆单块认回去（`o is _bd_released_order: continue`）。其余字节逐位不变；
  改的是我们自己造的层，不动任何外部包的常数，也不是"拧旋钮"：**它测的是"到期之后又被延期"这条控制流有没有代价**。
- **冻结对照**：同一字节的原样臂（`36812d632b18`），同种子、同对手（基座 `80b97ae30c0f`）、同座位轮换。
- **带次**：`19100-19115`（G2 首条带，跑前 `check_seed_band_free.py --strict` 现查 FREE 且缓存 0 行）
  与 `19000-19015`（G0 普查用过的同一条带，配对 A/B 复用以覆盖"事件真发生"的种子）；
  **两条带的正式登记归操作者**，跑完由我追加进 `seed-bands-consumed-pending.json`。
- **停止条件**：① 仪器先过构造正例（detector 必须在合成态里看见"释放 8 件→同拍收回 4 件并重新计时"），
  看不见就不许把"真实对局里为 0"读成无效应；② 每件臂的日志必须达到每局 ≥600 拍调用，否则判"仪器不在链路上"；
  ③ 判定按本仓门：`|每簇中位|>500 且 >2×SE`（16 簇只作屏幕）；**16 簇上过不了屏幕就停，不追加带次去赌**；
  ④ 若 16 个种子的配对差全为 0，报"在这条带上不可见"，不报"修好了"也不报"没坏"；
  ⑤ class `DIAGNOSTIC`、`submission_capable=false`：不产生候选、不授权上传、不动线上那支。
- **算力**：G0 16 局＋G2 2 带 × 16 种子 × 2 臂 ＝ **80 局**，进程内直载（两臂各自 exec 一份字节），
  单进程串行，实测约 6-8 分钟。**实耗 112 局**：多出的 32 局全部来自 `19100-19115` 被打了两遍——首跑的落盘名没带带次，
  我把默认输出名改成带带次后重跑了一遍，两遍逐种子值逐位相同（`release_rehold_ab_19100_19115_pass1.json`
  对 `release_rehold_ab_19100_19115.json`）。这遍重复是**确定性对照**，不是追加样本：簇数仍是 16，
  se 不因它变小，判定也不因它变强。
- **证据去向**：`src/agent/experiments/results/buydip-release-reachability/`。
- **判定（2026-09-29T05:28Z，80 局；`release_rehold_census.json`＋`release_rehold_ab_19100_19115.json`＋`release_rehold_ab_19000_19015.json`）**：
  `DECIDED_BUYDIP_SAME_CALL_REHOLD_IS_REAL_BUT_NOT_A_RESOLVABLE_LOSS_SOURCE`。
  1. **① 仪器先自证**：合成态里 detector 读出"释放 8 件／同拍收回 4 件／其中 1 次重新计时"，
     与操作者审计的反例逐位同形 ⇒ 后面那些 0 不是"看不见"造成的。**② 每局调用数下限 600 也过**（16 局最多 719 拍全部记录在案）。
  2. **自然频率（`19000-19015`，16 局，标 `UNREGISTERED_POSTHOC`）**：释放 74 拍／555 件，
     其中**同拍被拆单块认回 15 拍／60 件**，全部集中在 **3 局**（seed 19012/19013/19014）；其余 13 局一次没有。
     到期重新计时只有 1 次（收回发生在 `since` 未清的时候，所以"重新计时"比"报多释放"更少）。
  3. **代价（G2，唯一变化＝那一处控制流；两条带各 16 种子，同对手同座位轮换）**：
     `19100-19115` 每种子差 **均值 −0.2／中位 0.0／se 0.2**，16 个种子里 1 个变局（−4 金币）；
     `19000-19015` **均值 +8.4／中位 0.0／se 9.3**，3 个变局（**+147／−2／−10**）。
     **两带各 16 簇都没有一条过 `>500 且 >2×SE` 的屏幕**，最大单局影响 147 金币＝资助线 700 的 1/4.8；
     **跨带不合并**（§4.41 判过：跨带次拼接禁止），所以按两条独立的"不过屏幕"报。
  4. **④ 与败局无关**：事件发生最多的那局（19014，收回 44 件）配对差 **−10 金币**，而同带最大正差那局（19012，+147）也是发生局
     ⇒ "发生在哪里"与"输在哪里"没有对上；原样臂在这 16 局对基座 12 正 4 负（中位 +752），与 §4.43 那条 +1,067 的边同量级。
  5. **⑤ 结论与不做的事**：这条控制流是真缺陷（它让 `bd_released` 多报、并把"到期"往后推），
     **但不值得为它换一次线上提交**；不因此宣布该层有效或无效——本卡只否证"它是当前损失来源"。
     不动 `56662072`、不产生候选、不授权上传、不重开 `CLOSED_AXES.md` 任何一行。
     **下一步归你**：你审计的三件里仍开着的只剩"自然频率已建立、代价未建立"这一件已闭合，
     另两件你已各自停；`§1` 的槽位选择现在唯一的实测依据是"关阀与 nb3 每档都不弱于 v53，且这两支互相不可分辨"。
  6. **带次**：`19000-19015` 与 `19100-19115` 已追加进 `replay_catalog/references/seed-bands-consumed-pending.json`
     （这两条带的局不写天梯缓存，所以是手工追加而非 `register_declared_bands.py` 生成）；
     现查命令 `KAG_OSS_LADDER_ROOT=D:/project/kaggriculture python tools/check_seed_band_free.py --strict --band 19000-19015`
     ——实跑结果：两条带都返回 `PENDING_CONSUMED`、退出码 1，而没消耗过的 `19200-19215` 仍返回 `FREE`、退出码 0，
     所以这条保护是"会拒绝"而不是"只会拒绝一切"。**正式登记归操作者**（`seed_registry.json`）。

### 4.48 任务简报（路线第 31 条，DIAGNOSTIC 屏幕）：把"名字入口≠位置入口"的 87 件公开载荷按平台入口重打一遍——目标路径 1 从没在正确入口上打过

- **为什么是它**：路线 1（"复现足够强的开源代码"）的全部排序都建在天梯上，而天梯在 0ac2369 之前**按 `module.agent` 取可调用体**，
  平台实际取"最后一个绑定的可调用体"。`entry_audit.json`（09-28T23:01Z）量到 **366 件里 91 件两者不同**，
  `ladder-entry-coverage`（09-29T03:12Z）进一步量到**这些载荷参与的旧缓存行 29,226 条全部入口不可核验**；
  v53 就是同一形状被翻案的先例（旧入口 −654.5 → 正确入口 +1,051.0，§4.43）。
  ⇒ **"公开件都弱"这句屏幕结论，从来没在平台会跑的那个函数上验证过**。
- **唯一变化**：**只换入口规则**（现天梯已经按 `kaggle_entry` 跑并记录 `entry` 字段），
  右臂固定 `75fa1c89dde4`（在槽关阀；审计显示它 name==positional，两臂同一函数），**新带次 `18400-18415`**
  （`check_seed_band_free.py --strict` 现查：FREE 且缓存 0 行）。不拧任何一件的任何常数。
- **冻结对照**：`75fa1c89dde4` 本身（同种子镜像双座直读边），以及该件在第52卡/§4.43 里已量的边作形状参照。
- **停止条件**：① 先 `--plan-only` 报作业数，与预算不符就停；② 屏幕判据 `|每簇中位|>500 且 >2×SE`（16 簇），
  但**16 簇只作屏幕不作结论**——`>500` 分辨率地板只允许用在 ≥64 簇的比较上（`docs/MODELING.md`）；
  ③ 过屏幕者只写"待 ≥64 簇重读＋按内容哈希入库"，**本卡不产生候选、不授权上传、不重开任何已关轴**；
  ④ error 行必须逐条落盘并计数，"看起来 0 局"不算跑过；⑤ 带次跑后交操作者登记（`seed-bands-consumed-pending.json` 由我追加，registry 归你）。
- **算力**：87 件 × 16 种子 × 双座 = **2,784 局**；10 worker ≈ 2.0 GB（现查可用 5.3 GiB／负载 65%），预计 12-18 分钟。
- **证据去向**：`src/agent/experiments/results/positional-entry-rescreen/`。
- **判定（2026-09-29T04:00Z，2,656 局；`rescreen_read.json`）**：
  `DECIDED_ENTRY_CORRECTED_SCREEN_FINDS_NOTHING_AHEAD_OF_THE_IN_SLOT_BYTE`。
  1. **覆盖**：审计的 91 行 collapse 成 **88 个 12-hex 载荷**（`f7aa35d` 已记原因：09-26 上架的四件共享前 12 字符）。
     本卡打了其中 **83 件**，未打的 5 件是 `20fe549dd457`（v53 本体）、`98df1455ad92`／`d6565929be52`
     （population/v15）、`36812d632b18`（我们自己的 v9/3 候选）与 `arrivals2026*` 那组别名——前四件已在 §4.43／§4.46
     按位置入口重测过，不是遗漏。简报里的"87 件"是按行数的说法，与 83 件载荷不矛盾。
  2. **④ 诚实性检查（读数前先做）**：83 件每件的 `entry` 字段都等于审计算出的位置入口
     （`entry_fidelity_counts = {ok: 83}`），**error 行 0**，**缺 `entry` 字段的行 0**；
     缓存里该带次的行数由 `check_seed_band_free.py` 现查＝**2,656**＝83 × 16 × 2，与作业数一致。
  3. **② 屏幕结果**：锚点 `75fa1c89dde4`（在槽关阀）。按 `|每簇中位|>500 且 >2×SE`（16 簇）分三态：
     **判负 72 件／未分辨 11 件／判胜 0 件**。最好的一件 `127ed3e62988`（`abhinav0370/cha22-agent`）
     每簇中位 **+39.0 金币**、se 196.1（0.20 SE）、10 胜 6 负——与"和锚点一样"不可分辨，不构成过屏幕。
  4. **行为去重**：83 件的 16 簇差额向量只有 **57 个不同形状**（三条精确同为 −1,256.0、两条 −1,210.5），
     带外部包身份的组 **23** 个 ⇒ 名义样本比"件数"小，按内容哈希入库时会再掉一层。
  5. **①③⑤ 停止条件逐条回答**：① 作业数与预算相符（见 2）；③ 无过屏幕者 ⇒ 不欠 ≥64 簇重读、
     **不产生候选、不授权上传**；⑤ 带次 `18400-18415` 已追加进 `seed-bands-consumed-pending.json`，
     正式登记仍归操作者（命令见本条末尾）。
  6. **这条否证买到了什么**：路线 1 的全部"公开件都弱"以前是在**线上不会被调用的那个函数**上量的，
     v53 已经演示过一次同一形状翻案（−654.5 → +1,051.0）。现在这句话在正确入口上验过 2,656 局：
     **我们手上的公开池里没有一件跑得赢在槽字节**，所以"再复现一批公开件"不再是可用的涨分动作。
     与 §4.43/§4.46 合起来，剩下的涨分动作只有两处：**槽里放哪两支**（已备好可执行命令，卡在 registry 旗标）
     与**已判负但从未上线过的那条整包后程接管形状**。
  7. **caveat**：16 簇只作屏幕；`>500` 分辨率地板不得在 16 簇上引用；本卡 class `DIAGNOSTIC`、
     `submission_capable=false`；不重开 `docs/CLOSED_AXES.md` 任何一行。
     **制度提醒（§4.47 停止条件⑤的延续）**：连续第三张非生产卡 ⇒ 下一个动作必须是
     `PRODUCTION_CANDIDATE` 或 `STOP_AND_REPORT`，不能再开第四张诊断卡。
- **给操作者的带次登记命令**（登记归你，不改 registry 我就不动）：
  `KAG_OSS_LADDER_ROOT=D:/project/kaggriculture python tools/check_seed_band_free.py --strict --band 18400-18415`
  现查应报 `SEEDS_ALREADY_PLAYED | rows already in the ladder cache: 2656`，把该带次写进
  `src/agent/experiments/prereg/seed_registry.json` 的 `do_not_reuse`。

### 4.47 任务简报（路线第 30 条，DIAGNOSTIC，纯缓存扫描）：天梯缓存里有多少行是在"线上不会被调用的那个 callable"上量的

- **为什么是它**：§4.46 现算到同一字节 `36812d632b18` 走"按名字"与"按位置"两条规则会得到**两个不同指纹**，
  而 `tools/ladder_entry_audit.py audit`（09-28T23:01Z，`entry_audit.json`）已经量到 **366 个载荷里 88 个**
  的"名字入口"与"线上会跑的位置入口"不同——**其中包括我们当锚点用的 `20fe549dd457`（v53 本体）、
  `98df1455ad92`／`d6565929be52`（population/v15）**。天梯与配对门全部建在这些缓存行上 ⇒
  在把任何一条边写进"槽里放哪两支"的决定之前，必须先知道**这些行是不是在同一个 callable 上量的**。
  这条不是又一张旋钮卡：它是给已引用的数定边界。
- **唯一变化**：**0 新局、0 新代码路径**，只按文件名过滤后读 `.research/oss_reproduce_20260921/ladder/*.json`
  的缓存行，把每行分成三类：**有 `entry` 字段且等于位置入口**／**有 `entry` 但不等于**／**没有 `entry` 字段（早于 0ac2369）**。
- **冻结对照**：`entry_audit.json` 的 88 个 differing 载荷清单（不重算入口，只做 join）＋锚点集合
  {关阀 `75fa1c89dde4`、基座 `80b97ae30c0f`、nb3 `e9f4024bd018`、v53 `20fe549dd457`、v9/3 `36812d632b18`、
  melon `a46d3f67db60`／`d84bb60b0547`、population `98df1455ad92`}。
- **停止条件**：① 按"配对 × 带次"输出三类计数与占比，并单独列出 §1／§4.41／§4.43／第52卡引用过的边落在哪一类；
  ② 任何落在"不等于"或"没有字段"两类里的**已引用边就地标注为待重读**，**不改写它的数、不撤销判定**；
  ③ 0 引擎新局；④ class **`DIAGNOSTIC`**、`submission_capable=false`，不产生候选、不授权上传。
  ⑤ 制度提醒：连续两张非生产卡（§4.44、本条）之后，下一张只能是 `PRODUCTION_CANDIDATE` 或 `STOP_AND_REPORT`
  ——本条的产出物就是给那条 STOP_AND_REPORT 划清"哪些数还能用"。
- **证据去向**：`src/agent/experiments/results/ladder-entry-coverage/`。
- **判定（2026-09-29T03:12Z，0 局；`entry_coverage.json`）**：`DECIDED_ONLY_THE_NEWEST_BAND_IS_ENTRY_VERIFIED`。
  1. **① 全缓存分类（69,743 行）**：`entry` 字段与审计位置入口**一致 4,104 行（5.9%）**、**不一致 0 行**、
     **早于 0ac2369 因而无法核验 65,391 行（93.8%）**、error 216 行、载荷未在审计内 32 行。
     ⇒ 好消息是"能查的都过"（0 行不一致），坏消息是"**能查的只占 5.9%**"。
  2. **可核验行全部落在同一带次**：`17800-18312` 就是 §4.43 那四条边的带；其余每一带
     （`9700-9715`、`9800+`、`6400s`、`1650400-15`、`other`）**100% 是无字段行**。
  3. **暴露面**：65,391 条无法核验的行里有 **29,226 条（44.7%）** 的一侧属于审计已知"名字入口≠位置入口"的 88 个载荷
     （最密的几对：nb3 对 v53 1,058、nb3 对 population 1,058、关阀对 v53 1,026、基座对 v53 1,026…）。
     ⇒ **凡引用这些配对上的旧边，都要带上"入口未核验"这条边界**；这覆盖 CLOSED_AXES 那 146 行与天梯排序里
     涉及 `20fe549dd457`／`98df1455ad92`／`d6565929be52` 的绝大多数读数。
     注意这**不等于读数是错的**：§4.42 那批重测（`9800+` 带）是靠**改写 staged 载荷**而不是靠 `entry` 字段来定入口的，
     所以它们的正确性由预注册里的暂存步骤担保，不由缓存行担保。
  4. **槽位决定自身的证据强度因此不对称**：唯一"入口经字段核验"的边集，恰好是**未上线那支** `36812d632b18`
     对四个锚点的四条（各 1,026 行，全部一致）；而"在槽两支谁更强"这类锚点之间的边**全在第 3 条的未核验集合里**。
     ⇒ 这不是"该不该传"的判决（那归操作者），是把话说准：**换槽论证里唯一入口已核验的一环，就是 challenger 对锚点的那四条。**
  5. **② 就地标注、不改写**：上述涉及未核验行的判定（含第52卡"两槽同一份强度"、§4.41/§4.42 各边、CLOSED_AXES 多行）
     一律**保留原数**，只加"入口未核验"标签；不新增"因为它们未核验所以作废"的断言。
  6. **顺带查清的一件小事**：32 条"载荷未在审计内"的行是 §4.43 的自检对（`36812d632b18` 对暂存名 `5f9b7c1a0d23`）。
     现查暂存文件的**内容**哈希 `hashlib.sha256(payloads/5f9b7c1a0d23.py)`＝`36812d632b181fee…`＝fixture 逐位相同，
     只是它在载荷库里的**文件名不是内容哈希**（09-28 普查量到 249 个载荷里 63 个名字≠内容哈希，且该文件是自检时才落库的，
     所以 23:01Z 的审计没有它）⇒ **自检确实是"同字节对同字节"**，缓存行的键名问题不影响其结论。
  7. **③④ 边界**：0 引擎新局、class `DIAGNOSTIC`、`submission_capable=false`、不产生候选、不授权上传。
     按 ⑤：**下一张只能是 `PRODUCTION_CANDIDATE` 或 `STOP_AND_REPORT`**。

### 4.46 任务简报（路线第 29 条，FOUNDATION，准备件而非晋级件）：把 `36812d632b18` 打成可上传载荷，补跑发布合同里还没跑的三项

- **为什么是它**：截止还剩 45.5 小时（现查命令见 §1 第 39 行），定榜唯一可动的旋钮是"截止时刻 latest-two 槽里放哪两支"。
  在槽那两支的现读是 **0.600（关阀）对 0.450（v53 本体；当时面板标的 "falling" 其实只是"现握低于 0.5"，真的窗口对窗口判定见 §1 04:55:43Z 那次重算）** ⇒ 弱的那一半有可替换的实测候选：
  `36812d632b18` 在 §4.43 的四条 513 簇直读边里赢基座 +1,067、赢 nb3 +1,427、赢 v53 本体 +1,214、对关阀 +47（0.67 se＝未分辨）。
  但它**从未上线、也没有一个可上传的载荷**，所以现在动槽=没有这个选项。**本卡只把"没有载荷"这一格补上。**
- **唯一变化**：**一个字节都不改**（内容哈希必须还是 `36812d632b18`）。只跑 §4.43 六条发布验证里**尚未跑的三项**：
  包审计、fail-closed guard 指纹、内存峰值。（时延与零崩溃零非法已在 §4.43 量过：mean 1.4-1.9 ms、max 127.97 ms、
  0 次调用 >1 s、4,104 局 error 0／非法 0。）
- **冻结对照**：已上线的隔离文件载荷那三行登记（`ART-OSS-NB1/NB2/MELON-...`，字段齐全：`package_sha256`／
  `member_main_sha256`／`behavior_fingerprint`），以及 §4.43 用的同一份 staged 字节。
- **停止条件**：① 归档件里 `main.py` 的 sha256 **必须等于 fixture 的 `36812d632b18…`**，且 `git checkout-index` 复算一致
  （行尾/CRLF 那条老坑）；不等就当场停并报告，不修字节。
  ② 包审计：无网络、无文件写、无凭据读取、无 dev-only 环境变量；`actions.json` 与 `LICENSE.txt` 在根。
  ③ guard 接受按载荷现算的行为指纹，且**重建一次**得到同一个 canonical sha256。
  ④ 内存峰值按 n 局实测报出并带机器现读可用内存（不装"够小"）。
  ⑤ **本卡不宣称过门、不授权上传、不重开 §4.43 停止条件③**（那条判的是"两支在槽件都过门赢"，结论未变）；
  产出物只把"操作者要不要在截止前用掉一次上传名额"变成可执行选项。class **`FOUNDATION`**、
  `submission_capable=false`、`distance_to_upload="载荷与三项验证齐；缺的是操作者的名额决定"`。
- **算力**：0 局配对评测；打包＋审计＋guard＋16 局内存探针，<10 分钟墙钟。
- **证据去向**：`src/agent/experiments/results/v9-3-release-readiness/`。
- **判定（2026-09-29T02:47Z，`readiness_record.json`；0 局配对评测）**：`DECIDED_PAYLOAD_READY_GUARD_BLOCKED_ON_REGISTRATION`。
  1. **① 字节身份过**：归档 `dist/candidate-v9-3-36812d632b18.tar.gz` 里 `main.py` 的 sha256 现算
     `36812d632b181fee…dd3582aa`＝fixture 逐位相同；同一输入两次构建归档字节一致
     （`c98a1792fbb7a107…bd24dc77`，174.1 KiB／1 成员），成员无越界、无 `__pycache__`。
  2. **② 包审计过**：pinned 装载器选中的可调用体是 `ig_agent`、`co_argcount=2`、首拍返回的不是默认 PASS 动作、
     从包外加载的模块 **0 个**。
  3. **③ guard 跑不了，而且原因是真的**：`replay_catalog/submission_artifacts.json` **34 行全部带 `submission_id`**
     ⇒ 未上传的包在这份 registry 里没有位置，而 `tools/submission_guard.py --role challenger --artifact-id …` 正是按 registry 解析的。
     这不是工具坏了，是"载荷齐、名额未定"的准确形状：guard 要在**上传那一刻**跑，跑之前先有行。
  4. **④ 内存与每局用时**：本进程 peak working set **134.4 MiB**（import 后 58.6 MiB），4 局各 133.2-134.4 MiB、
     每局 720 步、两席位 `DONE/DONE`、中位墙钟 **2.77 s/局**；本机现读可用 5.29 GiB／负载 66%。
     回合时延是 §4.43 另一把仪器量的（mean 1.4-1.9 ms、max 127.97 ms、0 次 >1 s）⇒ **两条合起来才是"线上不会超时"**。
  5. **本卡真正的产出是一处身份仪器缺陷**（顺手修掉，known-answer 同批落地）：
     `tools/fingerprint_v1.py` 通过 `IsolatedFileAgent` 的**按名字**规则选可调用体，对这份载荷会选中
     **被捕获的父包 `agent`**，而不是线上真正会跑的 `ig_agent`。同一份字节两种规则给出**两个不同指纹**：
     positional `fingerprint_v1:8617f4b3df5e207d:71fa93bea5af8d6f` 对 name `fingerprint_v1:db1c0821005283b0:4955d0d4bb22169c`。
     ⇒ 修法：`IsolatedFileAgent` 增加 `entry_rule`（**默认仍是 `name`**，天梯缓存行的语义不动），
     `fingerprint_v1` 与发布路径默认走 `positional` 并把**选中的名字一起写进记录**；两个指纹并排存着，
     **不覆盖**——registry 里那 34 行要不要按 positional 重算，是改身份输入的集体动作，归操作者。
  6. **顺带修掉发布合同里的一条不实**：`tools/package.py` 的 fail-closed 判定要求被选中的可调用体
     **名字必须是 `agent`**——而**此刻就在槽里的 v53 本体真入口是 `_e363_agent`**、榜上 population 包是
     `v15_submission_entry` ⇒ 该断言与平台行为不符（平台的规则是"最后绑定的可调用体"，见 `docs/MODELING.md` §8.5）。
     改成"必须等于**声明的**入口 `--expect-entry`"（默认 `agent`，我方生产包一字未变地照旧过），
     并且这**比旧规则更严**：旧规则下 SUB-001 那种"`agent` 被后绑定成父包"的包是**通过**的，新规则按声明入口判它 **FAIL**
     （两条 known-answer 测：`tests/t0_contract/test_package_file_agent.py`）。
  7. **⑤ 边界**：本卡不宣称过门、不授权上传、不重开 §4.43 停止条件③（那条判的是"对两支在槽件都过门赢"，
     `36812d632b18` 对关阀仍是 +47／0.67 se＝未分辨）。class `FOUNDATION`、`submission_capable=false`。
  5b. **⑥ 那条"registry 34 行要不要按位置入口重算指纹"的欠账，本轮量掉了（`registry_fingerprint_recheck.json`，
     2026-09-29T05:05Z，10 局引擎）**：与 88 件"名字入口≠位置入口"可 join 上的行只有 **5 行**
     （V49 `7d5777978465`、V50 `044a26601be2`、V53 `20fe549dd457`、v15 `d6565929be52`、v9/3 `36812d632b18`）。
     对每行按两种规则各算一次指纹：**4/5 的两种规则给出同一个摘要**（V53 的 `agent` 与 `_e363_agent`、
     v15 的 `agent` 与 `v15_submission_entry` 都是委托壳，实测同 digest），
     只有 v9/3 两种规则不同，而它登记的正是位置那一枚（`8617f4b3df5e207d`）；
     **5/5 行的可比较指纹（`behavior_fingerprint_v1`，两枚 legacy 行按 `submission_guard.comparable_fingerprint` 的口径取）
     已等于位置入口重算值** ⇒ **批量重算是一次空动作，不必再作为待裁事项占着**。
     另一件是真缺口：**35 行里有 9 行既无 `member_main_sha256` 也无 `source_sha256`**
     （`ART-SHIP-MAIN-PRODUCTION`、`ART-YARN-HERD14`、`ART-MELON12-PREREG`、`ART-OVERLAY-FORCESELL`、
     `ART-TOP1-CAP2`、`ART-FERT-PAIR`、`ART-OSS-0909-ISOLATED`、`ART-OSS-GURU-ISOLATED`、`ART-SALE-DEPTH-PRIORITY-E01`），
     这 9 行**无法参与任何身份比较**——补它们要的是盘上包与哈希，不是重新解释。
     **现在缺的只剩操作者的一句话**；若批准，命令是（上传/换槽/push 全部归操作者，我只给）：
     `python tools/submission_guard.py dist/candidate-v9-3-36812d632b18.tar.gz --role challenger --artifact-id <新行 id> --behavior-fingerprint fingerprint_v1:8617f4b3df5e207d:71fa93bea5af8d6f`
     之后 `python tools/kaggle_cli.py competitions submit kaggriculture -f dist/candidate-v9-3-36812d632b18.tar.gz -m "v9/3 ig_agent entry"`。
     **代价要写明白**：这次上传会把 `56646184`（v53 本体，现握 0.450 falling）挤出 latest-two；
     收益只有本地直读那条"赢另外三支、与最强在槽件不可分"的边，**线上没有任何一帧为它担保**。
  8. **机制探针落库（2026-09-29T04:20Z，`channel_probe.py` / `channel_probe.json`）并更正我口头报过的一个数**：
     对基座 `80b97ae30c0f` 的逐金币配对探针，种子 `17800-17803`，**8 行＝4 局**（镜像双座是同一局的对折，
     见 `docs/MODELING.md` §8.4.2 第 4 条），每局在两个座位上的读数**逐位相同**（+24/+24、+2,629/+2,629、+7,794/+7,794、+975/+975）。
     每局平均 **+2,855 金币**：按行数算 se＝**1,134**，按种子去重后 se＝**1,732**（1.65 SE＝未分辨）。
     ⇒ **更正**：我在 09-29 03:5xZ 对话里报的"mean +2,741（se 1,306）"是按行算的 se，样本量写多了 √2 倍；
     那句话没有进过任何文档，此处就地留痕。**机制方向仍然读出但强度不足**：卖出收入 +4,929/局，
     付出端 `BUY_LAND +1,000`、`HIRE +826`、`BUY_SEED +155`、`BUY_PRODUCT +93`，件数上 `TOMATO +40`（另一批种子上是 +16，
     说明这条逐带次不稳）、`WHEAT −11`。**结论不变**：这一字节与最强在槽件不可分（§4.43 对关阀 +47／0.67 se），
     机制探针只说明"钱从哪一路来"，不给它加任何强度读数。


### 4.45 登记（路线第 28 条，FOUNDATION，**只登记未开跑**）：自家现金水平能不能预测线上收益——先把这个统计量做成带对照的仪器

- **为什么是它（操作者 2026-09-28T23:56Z 指定的方向）**：线上自家现金那一组读数已在 §1（第 23-24 行）与 §4.39 记过
  （`nb3` 对另外三支同向领先，Welch 与 Mann-Whitney 都同向；产物未登记，故当时就只作依据不作可引证据），
  而局内互打给出的是另一套排序 ⇒ 我的读法：**局内互打是生态位重叠，不是强弱**（非传递性在开源分析笔记里另有记载，
  `docs/MODELING.md` §8.5 也钉了"相关性不授权动作"）。如果"同一考官下的自家现金"能预测线上收益，
  它就是一条比配对差更贴近目标量的把手。**这句现在只是假设。**
- **本卡自带的反证提醒（今晚刚量到的）**：同一份字节 `36812d632b18` 的末拍自家现金，在"对关阀"这组局里是 96,335.9（se 958.2），
  在"对 v53 本体"这组局里是 97,053.7（se 958.2）⇒ **同一字节换对手，自家现金动 +718**，与内部资助线 +700/簇 同量级
  ⇒ 横截面直接比自家现金会被对手池污染（§4.39 已记过一次），所以本卡的第一步是**把口径钉成"同一组考官"**，不是去比数。
- **唯一变化**：**只换统计量**（从"配对差"换成"固定考官集下的自家现金均值"），不改任何字节、不打新局，先只用已落盘的行。
- **冻结对照**：同一批字节的**配对差**读数（已判定量，作对照列），以及"剔除考官互打"的同/异口径两份读数。
- **停止条件**：① 线上侧的自家现金必须用**可引用产物**重算并登记（`.scratch/live_pool_held_comparison.py` 那类临时件不算证据）；
  ② 本地统计量与线上统计量的秩一致只在 **≥6 支字节 ∧ 同一 ≥8 考官集**上才判，样本不足一律写 `NOT_JUDGED`，不写"无信号"；
  ③ 不许把横截面读数当强弱排序（这条是 §4.39 的原话，仍然生效）；
  ④ 即使②通过，也只允许它当**筛选把手**，要动槽仍须另开 `PRODUCTION_CANDIDATE` 并按配对门复验。class **`FOUNDATION`**、
  `submission_capable=false`、`distance_to_upload=两步以上`（先造仪器，再谈候选）。
- **算力**：**0 新局**（重解析已落盘的 67,079 行 ＋ 按 `tools/observe_competition.py` 重取线上侧），预计 20-40 分钟墙钟。
- **证据去向**：`src/agent/experiments/results/own-cash-as-selector/`。

### 4.44 登记（路线第 27 条，DIAGNOSTIC，**只登记未开跑**）：登顶要 +8,000 金币/季而内部资助线是 +700/簇——把这 11 倍差按逐件成交分解到车道

- **为什么是它**：那把现算标尺（1,024 局索引 join 榜面，捕获 2026-09-28T21:25Z）已在 §1 记下：登顶的量级缺口是
  **+8,000 金币/季**，而内部资助线 **700/簇**，差 **11 倍**（操作者 2026-09-28T23:56Z 要求"这条单独开一张卡登记"）。
  `docs/CLOSED_AXES.md` 里带数字关掉的车道，上界都在**百到几千金币/季**量级，没有一条够到 8,000
  ⇒ 继续在已建车道里找 700，与"能不能拿第一"是两个问题；本卡只回答一个问题：**那 +8,000 住在哪些件数×价差里**。
  **【2026-09-29T01:03Z 就地订正我上面这句——它把"金币差"当成了直接要合上的量】** 官方口径是**只看胜/负/平**，
  而我方 175 场已录在线局的差分布是现成的换算表（中位 |差| **1,331**；28% 的局在 500 金币内分出胜负、44% 在 1,000 内）：
  一次"每局均匀 ＋X 金币"的改动能翻的场数是 —— **＋250 翻 19/100 场负局（＋10.9pp 胜率）、＋500 翻 30（＋17.1pp）、
  ＋750 翻 41（＋23.4pp）、＋1,000 翻 48（＋27.4pp）、＋2,000 翻 65（＋37.1pp）**；
  这 175 场里我们 **75 胜 0 平 100 负＝0.429**（48 场两席位逐位相同的镜像局已剔除）。
  ⇒ 结论反过来了：**+500…+1,000 这个量级不是" cosmetic"，它按场次换算直接决定能不能持续升档**；
  但这条换算**只对我们当前被匹配到的那一池成立**：匹配按评分，赢了就换更强的池，
  所以"+8,000 才是登顶差"与"+500 就能翻 17pp"不矛盾——**前者是终点的距离，后者是下一步的步长**。
  这也修正了本卡开头那句"11 倍差 ⇒ 内部手柄没意义"的读法：没意义的是**一次合上 8,000**，有意义的是**连续把胜率抬到 >0.5 升档**。
  同一张表的更早版本在第40卡（自家 52 场：＋200 ⇒ +5.8pp、＋700 ⇒ +13.5pp、＋2,000 ⇒ +17.3pp）；
  本处新增的是 **n 从 52 到 175、按翻场数直接给数、以及"这 175 场不含 48 场镜像局"这条口径**。
- **唯一变化**：只做**分解**，不做因果宣称、不动任何字节。对 rank 1-10 与我们的赛季，按商品逐件比"成交件数／成交均价／挂单被废数"
  （第56卡已证公开录像可逐金币复现 169/169，第57卡已给出按商品限定的改臂口径）。
- **冻结对照**：我们自己那几支的逐件成交表（同一解析器、同一口径），以及第 60-62 卡已量的带幅与仓容约束。
- **停止条件**：① 每条车道给出**可迁移上界**＝（头部件数差 × 我方可达均价），并显式扣掉跨产品重新计价（"提前放货是换价不是多卖"那条）；
  ② 上界 <2,000/簇 的车道当场写"不再开卡"，与本卡的分解结果一起进 `docs/CLOSED_AXES.md`；
  ③ 若全部车道上界之和仍 <8,000 ⇒ 直报"缺口不在已建车道的并集里"，并把目标改成"守住可得名次"交操作者裁定；
  ④ 本卡不产生候选、不授权上传。class **`DIAGNOSTIC`**、`submission_capable=false`。
- **算力**：**0 新局**（第三方录像可下：任意队伍的局都取得到）＋ 索引重取；约 30-60 分钟墙钟，禁网窗口外执行。
- **证据去向**：`src/agent/experiments/results/top-tier-cash-decomposition/`。
- **【2026-09-29T00:39Z 就地更正设计并起跑；原文保留】** 三处必须改的，都是先查现读才看到的：
  1. **比较口径换成同一局内配对**。原写法"对 rank 1-10 与我们的赛季按商品逐件比"跨局比金币水平，而 §4.43 在同一带次、
     同一批种子上直接量到**同一字节换一个对手，自家现金动 +718**（四组对局读 96,335.9／97,165.8／97,589.1／97,053.7，
     幅度 1,253）⇒ 跨局的"水平差"里混着市场/对手，量不出机制。现在只做**同局两席位之差**（共享同一条价格路径），
     每件的差再按 `margin_split` 拆成"件数项／单价项／交互项"（复用 `tools/recorded_episode_ledger.py`，不新写公式）。
  2. **语料体量按磁盘重读，不按索引**。`competition-observer/state.json` 列 1,024 个 replay 对象，**磁盘上只剩 247 个**
     （留存清理删文件不删索引条目）⇒ 之前任何"我们握着 1,024 局"的说法都虚高 4 倍。磁盘真数：**含现榜前 10 的局 63 场、
     我方局 175 场、第三方互打 64 场**。
  3. **等现金的局要剔掉，而且它不是"险胜险负"**。48 场我方席位末拍现金完全相等的局，抽查 3 场（对手名分别是
     yukiZ／cqupt_sdq／GaoKui）都是 **719/719 拍动作逐位相同** ⇒ 这类局两侧没有可分信息，留在均值里等于把同一个观测记两遍；
     第三方互打的 341 场里等现金的是 **0 场**。
- **同局配对量到的第一层分解（00:3xZ 现读，`episode_selection.json`，榜面捕获 2026-09-28T18:26:34Z）**：
  现榜前 10 那支席位在自己局里读 **106,853**（n=63），它的对手读 **105,837** ⇒ **同局内优势 +1,016**；
  我方席位读 **97,742**、我们的对手读 **98,510** ⇒ **同局内优势 −768**（胜/平/负 75/0/100）。
  ⇒ 于是"登顶要 +8,000/季"这句话**被拆成两半**：大约 **6,500 是"你在哪一批局里"（市场/对手池的水平差）**，
  真正**同局内可比的强弱差只有 ~1,000-1,800**，而我方现在是**负的 −768**。
  这条不改判定线，但它把"该找多大的把手"说清楚了：**+700/簇 这个资助线正好和可攻的那一半同量级**，
  而"再找一个 700 的把手"并不会把我们从 −768 抬进前 10——需要**两三件**叠加，或一件大的。
- **停止条件补一条**：⑤ 同局配对要**按席位对类型分开报**（`tier_vs_field` 与 `tier_vs_tier`），
  前 10 之间互打的局不许混进"前 10 打场外"的那一档（驱动第一版就用"恰好一席在层内"当规则，把语料里最有信息量的
  对局当成"歧义"全丢了——现读 3 场里有 2 场是这种，已在 `tier_seat_of` 里改成"取排名更高的一席并标注对类型"）。
- **判定（2026-09-29T01:55Z，路线第 27 条收口；0 引擎新局，纯回放；`decomposition_*.json`／`decomposition_aggregate_*.json`）**：
  `DECIDED_TOP_POOL_EDGE_IS_ON_THE_BUY_SIDE_AND_OURS_ON_THE_SELL_SIDE_NEITHER_TRANSPLANTS`。
  1. **仪器先自证（这一步的全部结论都压在这个残差上）**：把每个席位**卖出所得**与**采购付出**按 `tools/market_cash_recorder.py`
     的逐笔行直接读出（采购在录制里是"现金变化量"＝负数，本卡翻成"付出多少"的正数并注明），于是
     **恒等式 终局现金差 =（卖入差）−（付出差）在 367 个席位对上逐场残差精确 0.0**（`closure.residual_max_abs 0.0`：
     129 场 top10-vs-field ＋ 175 场我方局 ＋ 63 场含 top-vs-top 的那一档，`errors 0`）。左边取录制的两席位 reward、右边取货币行分桶，两者独立 ⇒ 这**不是**
     "由构造恒为 0 的门禁"，而是"没有漏项"的证明：五项采购（`BUY_SEED/BUY_PRODUCT/BUY_ANIMAL/BUY_LAND/HIRE`）加上卖出就是全部现金流。
  2. **两档的差住在不同的一侧**（每档都按同一恒等式拆，金币/场）：
     | 档 | n | 现金差 | 卖入差 | 付出差 | 每付出 1 金币换回卖入 |
     |---|---|---|---|---|---|
     | 现榜前 10 席位 对 场外席位 | 129 | **+4,562**（se 517） | −470（se 2,843）＝量出来的零 | **−5,032**（se 2,738） | **4.13** 对 3.60 |
     | 我方席位 对 我方对手席位 | 175 | −768（se 695＝**1.1 个 se，未分辨**） | **−2,818**（se 1,770） | −2,050（se 1,592） | 3.56 对 3.44 |
     逐笔采购（第一档，前 10 席位减对手）：`BUY_PRODUCT:WHEAT −3,021`（se 2,074）、
     `BUY_PRODUCT:FERTILIZER −2,727`（se 1,035，n 94＝**2.6 个 se，本档唯一分辨出来的采购线**）；
     其余四类全在 ±190 以内，且 `BUY_ANIMAL` 件数 **18.6 对 18.6**、`BUY_LAND` **2.2 对 2.1**、
     `BUY_SEED` 件数 **274.2 对 259.8**（顶端反而多种 14 件种子）。
     ⇒ **顶端在同一局里赢的不是"卖得多／卖得贵"，是"同样的卖入只付出六到七成"**；
     而我方这一档正相反：**卖得少、也买得少**，效率比已经和对手同档（3.56 对 3.44），所以"少买"这条不是我们的缺口所在。
  2b. **含 47 场 top-vs-top 的那 63 场档**（`tier_vs_field` 16／`tier_vs_tier` 47，按停止条件 ⑤ 单独报，不并入上面两档）：
      现金差 **+1,779**（se 660）＝卖入差 **−12,385**（se 7,807）−付出差 **−14,164**（se 7,821），
      比率 **3.74 对 2.96**，采购侧同样集中在 `BUY_PRODUCT:WHEAT −10,786`。⇒ 顶端互打的局里"少买"更大，
      但那一档的对类型不是我们的情形，只作为方向的第二条带（同一台仪器、同一个符号）。
  3. **停止条件 ①：逐车道可迁移上界**（**分母必须写明**：下表"每件"列的分母是**该件出现的场数**；换算到全部场要再乘出现率）
     - 肥料采购道（第一档）：−2,727/场（n 94）——**这条不可迁移**，理由见第 4 点。
     - 番茄件数道（我方档）：**−8,543/场（se 3,287＝2.6 个 se，分母 28 场）**，折到全部 175 场是 −1,367/场。
       第63卡量的正是这条：上界真实（+3,641/季），但 719 拍里只有 23 拍同时存在"番茄活"与"空闲手" ⇒ 够不着。
     - 羊毛 −444/场（2.09 se）、甜瓜 +192/场（3.18 se）、胡萝卜 +231、小麦 −1,453（se 1,566＝未分辨）：
       除番茄外全部 <2,000 ⇒ 按 ② 当场写"不再开卡"。
  4. **与已有的反事实对齐（这条决定本卡能不能被当成手柄）**：对手池里 5,032 金币的"少买"**不能搬进我们的包**，
     因为同一条替换已经量过——第60卡 arm B（把余下小麦留作饲料不买）32 簇**中位 +5.0 金币/簇**（均值 125.0、se 41.0）。
     而且方向相反：我方局里我们比对手少付 **1,692** 金币小麦采购（se 1,557），同时**少卖 2,818** ⇒
     **边际 1 金币采购陪着 1.37 金币卖入**，对我们这一池"多买"才是与卖入同向的那一侧。
     这是"回放相关 ≠ 反事实价值"的又一次现读：同一类量在不同池里符号相反。
  5. **停止条件 ③：全部车道上界之和 <8,000 吗？是**——但本卡把它换成了一条更硬观测：**两档的"局的紧密程度"根本不同**。
     我方 175 场：|差| 中位 **1,331**、**28% 的局在 500 金币内分出胜负**、44% 在 1,000 内；
     第一档 129 场：|差| 中位 **5,599**、在 500 内的只有 **2.3%**、1,000 内 12.4%。
     ⇒ **+700/簇 这条资助线对"我方这一池能不能翻场"是对的量纲（28% 的局够用），
     但它不是"顶端与场外之间那 5,600 金币"的量纲**。前者是下一步的步长，后者是这个池的入场费；
     本卡没有把两者合并成一句话，而是把两边都留了数。
  6. **⑤ 已按对类型分开**：本卡两档 129／175 场全是 `tier_vs_field`；63 场含 47 场 `tier_vs_tier` 的那一档
     （`decomposition_top10.json`）**未混进上面任何均值**。
  7. **仪器就地修的四处**（都属于"先审自己那行探测代码"）：一、`seat_spend` 第一版沿用录制的负号，
     残差直接读出 +10,064（＝2×5,032），翻成正数"付出"后逐场 0.0；二、旧检查点不能与新行混用
     （行形制不同，旧行会被读成"付出 0"），驱动现在遇到缺 `tier_spend` 的检查点**直接拒绝**；
     三、`tools/recorded_episode_ledger.py` 的用法行写着 `--ours OnlyFarms`，而 argparse **没有这个参数**（我方席位是按队名识别的）⇒ 已改成实际可照抄的命令并写明识别方式。
     四、**锚定席位错了 ⇒ 撤回三个已报数**：驱动第一版复用 `result["margin_split"]`，而它对第三方局默认把 **0 号席位当"我方"**，
     于是"收入差"是**按 0 号席位**算的、不是按被选出的顶端席位。本卡 00:4xZ 报过的 **收入差 +2,941（se 1,806）**、
     **EGG +4,472（2.7 se）**、**WHEAT −9,210（1.6 se）** 全部作废；同一批 63 场在正确锚定下读的是
     **卖入差 −12,385（se 7,807）**（见 2b）。⇒ 这是 `docs/MODELING.md` 那条"入口/锚定口径"缺陷的**第五次复发**，
     而且这次是在"已经知道要按席位对算"的卡里复发的：**凡按席位取数，必须显式构造 (field, tier) 这对，不得复用按"我方"猜的默认行**。
  8. **class 与授权**：`DIAGNOSTIC`、`submission_capable=false`，按 ④ 不产生候选、不授权上传。
     **下一步按制度只能是 `PRODUCTION_CANDIDATE` 或 `STOP_AND_REPORT`**（连续两张非生产卡已判定）⇒ 本卡交回的是
     **STOP_AND_REPORT ＋ 动槽命令单**：官方口径只取截止时刻 latest-two 槽里的最好一支计分，定榜前唯一还能改变名次的动作
     就是那两支的选择，而它归操作者。

### 4.43 任务简报（路线第 26 条，PRODUCTION_CANDIDATE）：`v9/3` 那支在正确入口下反超我们两支——按 513 簇把它量成可信的数

- **为什么是它**：§4.42 重测发现 **8 份里唯一被入口缺陷判错的一件自有字节** `36812d632b18`
  （文件头自述"public V39 (Apache-2.0) 加 v9 层：RACEPX 门、RACE(自 192 步预留，horizon 40／margin 12)、
  COURIER、CARROT、HERD"，真入口 `ig_agent`）：与基座同 16 个种子，旧入口 −654.5 → 正确入口 **+1,051.0**
  （配对差 +1,982.5，se 223.7＝**8.9 个 se**），对 `nb3` −950.0 → **+1,508.5**（差 +2,262.5，se 336.3＝6.7 个 se）。
  ⇒ 过去所有"它弱"的读数测的都是**父包**（`agent` 是被捕获的父实现，正是 `docs/MODELING.md` §8.5 写的那条加载器规则）。
  登记现查：`replay_catalog/submission_artifacts.json` 与血缘图里**都没有这份哈希** ⇒ 它从未上线，是真正的 challenger。
- **唯一变化**：**一个字节都不改**。只把这支既有载荷打上四条 513 簇配对边。
- **冻结对照**：`75fa1c89dde4`（在槽关阀，本池直读最强）／`80b97ae30c0f`（基座＝已上线 `56506970`，第32卡 promotion control）／
  `e9f4024bd018`（`nb3`＝已上线 `56632891`）／`20fe549dd457`（在槽 v53 本体）。四边**同一条新带次
  `17800-18312`**（`check_seed_band_free.py --strict` 现读：FREE 且缓存 0 行），簇定义、镜像双座、判定线
  `|每簇中位|>500 且 >2×SE` 与 §4.22/§4.41 逐字相同。
- **停止条件**：① **自检先行**：把这份字节**按内容原样**另存一个 staged 名（记 `selfcheck_v9_3`），与它自己打 16 簇，
  **每簇必须逐位 0.0**；不是 0.0 就先修仪器，不开第二条边。
  ② 四条边全部只读直测；**禁止用 §4.42 的 16 簇结果与本次 513 簇结果互相印证**（跨带次拼接已被 §4.41 判死）。
  ③ **只有对 `75fa1c89dde4` 与 `20fe549dd457` 两支在槽件都过门赢、且对四支都没有过门败边**，才进发布验证六条
  （包审计／时延实测／内存／零崩溃零非法／fail-closed guard／latest-two 留可恢复 incumbent），
  并把上传命令交操作者——**本卡不自行上传**。
  ④ 若 513 簇不复现 16 簇的方向 ⇒ **就地写"§4.42 那两条 +1,051／+1,508 是 16 簇噪声"**，并停；
  不加带次赌显著性、不扩对照、不拧它的任何常数（它自带的常数属于"整包换"，不是旋钮）。
  ⑤ G3 的"新字节新行为"要在包级再查一次：这支与在槽两支**是否同血缘**（`agent` 父包相同不代表整包相同），
  结论如实写，是否构成"不属于已在槽血缘"由操作者裁定。class **`PRODUCTION_CANDIDATE`**。
- **算力**：自检 32 局 ＋ 4 条边 × 513 簇 × 双座 ＝ **4,136 局 ≈ 45-50 分钟 @12 worker**
  （现读可用内存 4.1 GB、逻辑 CPU 32 ⇒ 12 worker ≈2.3 GB）。带次 `17800-18312` 跑前再 `--strict` 复核，跑后交操作者登记。
- **证据去向**：`src/agent/experiments/results/v9-3-ig-agent-challenger/`。
- **判定（2026-09-29T00:15Z，4,104 局，`errors: 0, illegal: 0`；自检 16 簇逐位 0.0 之后才开对照；带次 `17800-18312`
  跑前空的这件事不再靠那把假绿门禁证明，改用 `(pair, seed, seat)` 键**零重复**＋最早写入 23:24:46Z 两条现读佐证）**：
  四条边**全部是候选赢**，三条过门，**零条过门败边**（判定线原样 `|每簇中位|>500 且 >2×SE`，513 簇、镜像双座）：

  | 对照（都是冻结现役件） | 每簇中位 | se | 是几个 se | W/D/L（簇） | 判定 |
  |---|---|---|---|---|---|
  | `80b97ae30c0f` 基座＝已上线 `56506970` | **+1,067.0** | 72.9 | 14.6 | 439/3/71 | 过门赢 |
  | `e9f4024bd018` `nb3`＝已上线 `56632891` | **+1,427.0** | 95.8 | 14.9 | 465/2/46 | 过门赢 |
  | `20fe549dd457` 在槽 v53 本体 `56646184` | **+1,214.0** | 59.4 | 20.4 | 493/1/19 | 过门赢（本地量过的最强直读边） |
  | `75fa1c89dde4` 在槽关阀 `56642868` | **+47.0** | 69.7 | 0.67 | 275/12/226 | **未分辨** |

  - **停止条件③ 不满足 ⇒ 本卡不进发布验证、不发上传命令、就地停**（③的字面是"对两支在槽件都过门赢"，
    关阀那条未分辨；我没有挪门槛）。这条不写成"它不强"：它对我们手上另外三支都过门赢，且与最强那支不可分。
  - **停止条件④ 复现，不写"16 簇噪声"**：§4.42 的 16 簇读数在 513 簇**同向同量级**（基座 +1,051→**+1,067**；
    `nb3` +1,508→**+1,427**，差 5%）；四条边的**同带对半切**都只差 0.33-0.73 个合并标准误
    （例：v53 边前半 +1,272.5／后半 +1,186.0）⇒ 带内均匀，跨带拼接仍然禁止。
  - **停止条件⑤ 血缘答案**（按层绑定顺序机器导出，不是头字节相似，`lineage_compare.json`）：
    与基座／关阀**共享 21 条层绑定的同一前缀顺序**，多 **13 条**（`cha20` 链，末端 `ig_agent`），
    少它们的 `ALT/CL/PG/E410/E402/R2` 尾；**生效**常数只差 **3 个**（carrot 比 2.0 对 1.8、boom 4.5 对 3.5、
    racegate margin 0 对 −1000）⇒ **不是"基座拧一拧"，是同一棵树换个尾巴**；而 `nb3` 根本不同类
    （72 行、0 条层绑定，日 20 的双命名空间接管分发器）。是否构成"不属于已在槽血缘"归操作者裁定。
  - **自家现金第一次在同一带次、同一批种子上逐项读出来**：同一份候选字节的末拍自家现金在四组对局里是
    96,335.9（对关阀）／97,165.8（对基座）／97,589.1（对 `nb3`）／97,053.7（对 v53 本体）＝**幅度 1,253 金币**，
    而四支对照各自几乎同水平（95,688…96,042）⇒ `docs/MODELING.md` §8.5"金币水平不是内在属性"有了同带次的直读证据，
    并把 §4.45 那条"自家现金当选择统计量"逼成**必须固定考官集**的口径（幅度与资助线 +700 同量级，不固定就是噪声源）。
  - **时延上限已提前排掉（这不是发布验证，只是不让 45 分钟白花）**：单局 719 次调用，均值 1.4-1.9 ms、
    p95 4.3 ms、最大 128.0 ms、**超 actTimeout(1 s) 0 次**，且是在 12 worker 抢占下测的＝上界（`latency_probe.json`）。
  - **本卡顺带修掉两处不实**：① `check_seed_band_free.py --strict` **把已播带次报成 `FREE` 并退 0**
    （它打印行数却从不参与判定；`15000-15512` 有 3,078 行仍绿），已改成 strict 下"有行/看不见缓存"都拒（`76a4c4b`）；
    ② 我自己先把这支字节钉进了 `fixtures/shipped_bytes/`，而那个目录由契约测承诺"能重建成已上传包"，
    测把我拦下了 ⇒ 移出为 `fixtures/measured_bytes/` 并给它立了自己的不变量（`660fcd5`）。
- **下一步（制度的三选一）**：**`STOP_AND_REPORT` ＋ 请操作者就槽位口径裁定**。要一起看的现读与算式：
  `00:00:45Z` 在槽两支＝`56642868` 榜分 **1622.9** 与 `56646184` 榜分 **1513.3**，队分按台账观测取较大＝**1622.9**；
  本卡量到候选比在槽 v53 本体强 **+1,214**、与在槽关阀不可分（+47，0.67 se），另 §4.41 直读关阀比 v53 本体强 **+886**
  ⇒ **在"队分＝两条取较大"的口径下，把弱槽换成一支与强槽同水平的字节不涨分**；只有在"终评把两包的 episode 合池"
  的口径下它才涨。这个口径差**仓库没有钉死**（`docs/COMPETITION_OVERVIEW.md` §3.3/§3.4 说"统一进行一次 BT 锦标赛"，
  台账与 §1 的观测写"取较大"）⇒ 这是动槽前唯一还没确定的旋钮，也是本卡交回去的那个问题。
  **【2026-09-29T00:52Z 就地订正：那个旋钮已被官方原文关掉，结论按"不涨"定】** 现读 `overview/evaluation` 页面并把原文逐字抄进
  `docs/COMPETITION_OVERVIEW.md` §3.4，两条关键句是 "**On the leaderboard, only your best-scoring bot will be shown**" 与
  "**The actual coin difference in a match does not affect the rating change—only the win, loss, or tie outcome matters**"
  ⇒ ① 队分口径＝**两条里较强那条 bot**（"合池"读法只剩一句没重复该措辞的余地，行动按"不涨"处理）
  ⇒ **换槽不涨分，唯一能涨的动作是放进一支严格强于当前最强 bot 的字节**；
  ② 目标量因此从"每局多赚"改写成"**把薄负翻成胜**"，而金币→胜率的换算桥仍用实测那条（自家 52 场：+700/季 ⇒ 约 +13.5pp；n 只有 52，当数量级用）
  ⇒ 结合本卡与 §4.44 的同局读数（我方席位对自己对手 **−768 金币**、线上 held 胜率 **0.41**）：
  要翻到 0.5 只需约 **+310 金币/季** 的同局优势，**低于**资助线 700 ⇒ 一支真的比关阀强的字节应当直接抬胜率，
  而"再找一个与关阀同水平的字节"确定地抬不动名次。
  操作者 09-29 补充：线上近期表现最好的提交是 `candidate-e9f4024bd018.tar.gz`（`56632891`，16:03Z 被挤出、冻结 1726.5），
  而它在**本地**恰是四条边里被候选赢得最多的一支（**+1,427**）⇒ **本地与线上在这支上反号**，
  这正是"配对门量的是我们自己的池、线上是匹配池"的形状；在它被当成"该传哪支"的证据之前，先解决上面那个口径问题。
  **上传、换槽、push、带次登记、`restore_eligible` 翻旗一律归操作者。**

### 4.42 任务简报（路线第 25 条，DIAGNOSTIC）：入口修复会不会推翻"公开件都弱"那三张屏幕——把受影响的那 11 对重打一遍

- **为什么是它**：§4.41 追加判定量到"入口不同"不是理论问题——**一条 513 簇过门边（`nb3` 对 v53 +664）在正确入口下只剩 +255＝未分辨**。
  全库审计（`tools/ladder_entry_audit.py audit`，366 份）显示 **91 份载荷真入口不是 `module.agent`**，其中 **84 份的缓存行写在修复时刻
  2026-09-28T20:27:27Z 之前**（28,212 行，占嫌疑行的 96.4%）。⇒ §4.38／§4.39／§4.40 那三张"公开发代码的字节都不强"的屏幕里，
  **候选侧有可能测的是线上根本不会跑的函数**。本条不新增对象、不重开任何判负轴，只把**已有结论的受影响子集**用正确入口重打一遍。
- **唯一变化**：**只换入口**——同一载荷、同一控制、同一批 seed，把候选侧从 `module.agent` 换成"最后一个可调用体"
  （钉住源码 `kaggle_environments/agent.py`：`[v for v in env.values() if callable(v)][-1]`）。行写进 `.scratch/` 下的独立缓存，
  **不动共享缓存、不占新带次**（同一种子集换口径重打不是第二条独立证据）。清单是机器筛的，不是手挑的：
  `入口不匹配 ∧ 存在修复前的行 ∧ 与三支决策控制之一有 ≥8 个同种子簇` ⇒ **11 对、484 局**（见
  `.scratch/entry_recheck_plan.json`，跑时随产物登记）。
- **冻结对照**：每对**同一批 seed 的旧入口行**；控制只用三支现役决策字节 `75fa1c89dde4`（在槽关阀）／`80b97ae30c0f`（基座）／
  `e9f4024bd018`（`nb3`）。判定线原样 `|每簇中位|>500 且 >2×SE`。
- **停止条件**：① **known-answer 先过**——先把 §4.41 已重测过的那对（关阀×v53 @`15000-15512`）里取 32 个种子用同一驱动重打，
  必须与 `.scratch/entry_fixed_cache` 里那批行**逐位相同**；不同就先修驱动，本条不开第二对。
  ② 逐对算"新入口 − 旧入口"的**每簇配对差**及其 se；只有 `|中位|>500 且 >2×se` 才判该载荷**旧屏幕结论作废**。
  ③ 有作废者 ⇒ 只把它送去重上屏幕（同一判定线，且**必须打满 ≥513 簇**才谈晋级候选）；全不作废 ⇒ 直报
  "三张屏幕的结论在正确入口下不变，§4.38／§4.39／§4.40 不需改判"并停。
  ④ 不追加新候选、不扩控制集、不挪判定线、不把"未分辨"写成"无副作用"。class **`DIAGNOSTIC`**（不产生候选、不授权上传）。
- **算力**：自检 64 局 ＋ 11 对 × 平均 22 簇 × 双座 ≈ **484 局**，合计 ≈ **550 局 ≈ 8-10 分钟 @12 worker**；
  机器现读可用内存 4.1 GB／逻辑 CPU 32 ⇒ `--workers 12`（≈2.3 GB）。
- **证据去向**：`src/agent/experiments/results/entry-corrected-screen-recheck/`。
- **判定（2026-09-28 23:2xZ，484 局、0 error／0 非法；known-answer 自检 64 行逐位相同后才开对）**：
  **11 对里 8 对的配对差为 0.0…1.0 金币**（委托壳，屏幕结论不变：`2ee689fdc58f` 对基座 0.0、
  `8045c8872406` 对基座 0.0／对关阀 +1.0、`9645060ab549`/`997e6bfc5234` 对关阀 0.0、`c1e3590d02e4` 对关阀 0.0），
  **2 份载荷的旧结论作废**：
  - **`36812d632b18`（自有 v9/3 层叠件，真入口 `ig_agent`）＝判错的候选**：对基座 −654.5 → **+1,051.0**
    （配对差 +1,982.5，se 223.7＝**8.9 个 se**，16 簇）；对 `nb3` −950.0 → **+1,508.5**（差 +2,262.5，se 336.3＝6.7 个 se）。
    ⇒ 旧屏幕测的是 `agent`＝**被捕获的父实现**（正是 `docs/MODELING.md` §8.5 那条加载器规则），它的层**根本没跑**。
    后续：另开 §4.43 按 513 簇重测四边（这份哈希在 registry 与血缘图里都没有 ⇒ 从未上线）。
  - **`eb1829abe2a4`（真入口 `_head_apply`）＝反向塌掉**：旧读数对基座**恰为 0.0**（惰性签名），
    正确入口下 **−179,120/簇**（se 6,250＝28.7 个 se）；对 `nb3` 从 +39.5 → **−163,732**（31.7 个 se）。
    ⇒ §1 那条"自家现金当选择统计量"的线索里**读数最高的一份（105,021）作废**，该线索在重测前不得升格为仪器。
  - `a99426de8571` 报 `NOT_MEASURED`：它的行全是修复后打的 ⇒ 它从来不是"修复前暴露"的一部分，
    驱动拒绝拿空对照比数，这是对的行为。
  - **停止条件②的门槛没有被任何一份"公开件"越过**：作废的两份都是**我们自己的层叠件**，
    所以 §4.38／§4.39／§4.40 关于**外部公开字节**的结论**不改判**（那三份里被判负的候选不在这 11 对内，
    它们的行本就是修复后打的）。

### 4.41 任务简报（路线第 24 条）：把决策表要用的那三条边钉在同一条带次上——可加性不成立就得把拼边的结论全撤回

- **为什么是它（不是量新东西，是查我们自己给的数能不能拼）**：槽里放哪两支的算术完全建在
  `关阀 75fa1c89dde4 / nb3 e9f4024bd018 / v53 20fe549dd457 / 基座 80b97ae30c0f` 这四支的相对边上。
  但记录里的 513 簇边分属三条不同带次（关阀×nb3 与关阀×基座在 `12260-12772`、关阀×v53 在 `15000-15512`、
  nb3×基座在 `10513-11025`、nb3×v53 在 `11026-11538`），而**跨带次相减在本仓已被打过两次**
  （§4.33：三条 16 簇过门边在 513 簇上幅度全部下降；§1 我自己刚写过一句拿 +799.5 与 +966 互相印证，那正是跨带次比较）。
  现查缓存：缺的只有两条闭合边（基座×nb3 在 `12260-12772` 缓存 0 行、基座×v53 在 `15000-15512` 缓存 0 行）。
- **唯一变化**：只补这两条闭合边，同带次、同簇定义（同 seed 双座均值）、同镜像座位、同判定线；
  不新增字节、不改门槛、不把已消耗带次冒充新带次。
- **停止条件**：① **known-answer 先过**：两条已在库的边用新仪器重算，必须与记录值逐位相同，否则先修仪器；
  ② 每个三角形各自算残差 `(a-b)+(b-c)-(a-c)` 的每簇中位与其 se；**若残差中位 > 2×se（即统计上不为零）⇒ 判
  `DECIDED_CROSS_BAND_EDGES_NOT_ADDITIVE`，并当场撤回 §1／§4.38／§4.39 里所有跨带次拼边的句子**（含我这轮写的那句互相印证）；
  ③ 残差在 2×se 内 ⇒ 记录`本池 513 簇尺度上可加，残差中位 X、se Y`，决策表才允许拼；④ 残差幅度大于 500 金币地板的，
  无论符号与否都必须在结论里写明`拼表误差 ≥ 该幅度`。class DIAGNOSTIC（不产生字节，只决定决策表能不能用）。
- **算力**：闭合边**实测缺三条**（2026-09-28 21:2xZ 扫缓存，四个字节 6 条可能的边逐一数在库种子）：
  `12260-12772` 上只有 关阀×基座、关阀×nb3 两条 ⇒ 缺 基座×nb3；`15000-15512` 上只有 关阀×v53 一条 ⇒ 缺 基座×v53 与 关阀×基座。
  3 × 513 簇 × 双座 = **3,078 局**（本简报立项时写的 2,052 局是按"只缺两条"估的，扫完缓存就地订正，判定线一字未动）。
  带次复用已消耗的 `12260-12772` 与 `15000-15512`（同带次补边，不是第二条独立带次复现，登记时写明）；
  worker 数按现读可用内存定，≈ 50-100 分钟。
  仪器 `tools/edge_additivity_check.py` ＋契约测 `tests/t0_contract/test_edge_additivity_check.py`（5 条：按座位读现金、反存文件名仍取 a-b、
  可加、偏移 700 判违规、**`bad` 行必须丢弃**）。
- **known-answer（停止条件①，2026-09-28 21:2xZ，0 新局）**：新仪器的读路径与产出记录值的那台面板仪器
  在四条边上**逐位相同**（513 簇／中位／se 全等），并复现 §4.37 记录的 关阀对 v53 **+966.0（se 50.8）**。
  同一次扫描顺手量到（同带次、可直接引）：`12260-12772` 上 **关阀−基座 = −17.0（se 25.8）**、**关阀−nb3 = +853.0（se 73.1）**；
  `10513-11025` 上 基座−nb3 = **+86.0（se 78.2）**。
  **注意 −17 与 +853 在同一条带次上**，所以 T1 一旦补上 基座×nb3 就是全同带次的三角形；
  而 +86 来自另一条带次，把它跟 −17 拼起来得到的 −69/+853 差 784 金币**只是"跨带次拼表可能有几百金币误差"的提示，不是本条的判定**，
  判定只认同带次逐簇配对的残差。自检脚本 `.scratch/knownanswer_additivity_reader.py`（未入库，结论已抄进本条）。

- **三角形（每条边都钉在同一条带次上）**：`T1 = 关阀 − 基座 − nb3`（带次 `12260-12772`；关阀×基座、关阀×nb3 已在库，
  基座×nb3 是本条补的闭合边）；`T2 = 关阀 − 基座 − v53`（带次 `15000-15512`；关阀×v53 已在库，关阀×基座与基座×v53 是本条补的两条）。
- **证据去向**：`src/agent/experiments/results/edge-additivity-check/`。
- **判定（2026-09-28 22:0xZ，闭合边 3 × 1,026 局＝3,078 局、0 error／0 非法，带次 `12260-12772`＋`15000-15512`）**：
  **两个三角形在同一带次、同一批 seed 上全部不可加 ⇒ 停止条件②触发**。判定名如实改成
  **`DECIDED_EDGE_MARGINS_NOT_ADDITIVE_AT_513_CLUSTERS`**——预注册写的标签是
  `DECIDED_CROSS_BAND_EDGES_NOT_ADDITIVE`，实测比它更强：不需要跨带次，**同带次也不可加**。
  撤回条款按原文执行（见下）。
  - **配对残差（每簇中位＝`(a−b)+(b−c)−(a−c)`）**：
    `T1 关阀／基座／nb3 @12260-12772` 残差 **−660.0、se 41.2＝16.0 个 se**；
    `T2 关阀／基座／v53 @15000-15512` 残差 **−406.0、se 63.7＝6.4 个 se**。
    残差的簇间 sd（933／1,444）小于各条边自己的 sd（584-1,758 与 624-1,229）中的一部分，
    说明同 seed 三条边正相关——**配对残差才是正确的量**，拿两条边的中位相减去第三条边的中位会低估误差。
  - **六条直读边（正＝前者领先，全部同带次同簇定义）**：
    关阀−基座 **−17.0（se 25.8）@12260-12772**、**−78.0（se 27.6）@15000-15512**（两条带次差 61 金币＝1.6 se，一致）；
    基座−nb3 **+20.0（se 77.6）**；关阀−nb3 **+853.0（se 73.1）过门**；
    基座−v53 **+536.0（se 54.3）过门**；关阀−v53 **+966.0（se 50.8）过门**。
    nb3−v53 **+664** 仍在另一条带次（`11026-11538`），**不得与前五条相加减**。
  - **机制分解（恒等式逐簇精确成立，最大误差 0.0 金币）**：残差＝三个"自家现金随对手变化"之和。
    T1 里最大且最紧的一项是 **nb3 自己的现金：碰关阀比碰基座少 673（se 37.6＝17.9 个 se）**，
    加 基座碰 nb3 比碰关阀多 317（se 183.8）、关阀碰 nb3 比碰基座少 331（se 181.1）＝ −660。
    T2 三项为 −615.5／+351.0／−206.0（se 152-178）。
    ⇒ **"A 比 B 多赚 X 金币"里的 X 主要是"和谁同图"决定的，不是内在强弱**；
    这正是操作者 2026-09-28 那三条教训的第 2 条（共享市场 ⇒ 非传递 ⇒ "排序"是伪问题）的定量版本。
  - **带次可交换性（同一仪器新输出 `band_agreement`）**：
    **带内是同质的**——最大带次对半切，五条边各自的半间差都只有 **0.3-0.7 个合并 se**（18-94 金币）。
    **跨带次不是**——关阀×基座 16 簇带 `17000-17015` 读 **−416.5** 对 513 簇 **−17.0＝3.25 个合并 se**；
    基座×v53 五条 16-32 簇带读 **+693.5…+932**，而 513 簇带读 **+536**；
    基座×nb3 的 16 簇带读 −383 对两条 513/495 簇带 +86/+20。
    ⇒ **`>500` 地板与 `+700` 资助线只能用在 ≥64 簇的边上；16 簇读数带几百金币的带次偏差，只能算方向提示。**
  - **交互项普查（`tools/interaction_term_census.py`，产物 `interaction_term_census.json`）**：
    最常打的 30 个载荷、**973 个三边同带次（≥16 簇）三角形**里 **335 个（34.4%）残差 >2 se**
    （按 2 se 门槛偶然误标只该 ≈5%）；显著残差中位幅度 **3,101 金币/簇**、最大 21,166。
    ≥200 簇的三个三角形**全部违例**（−406±64、−660±41、−16,829±821）。
    ⇒ 不可加不是 nb3 一族的特例，是本池的通用性质，且**量级是资助线的 4-5 倍**。
  - **自我点名一处纪律缺陷**：这条轴**早已带数字关闭**——`docs/CLOSED_AXES.md` 第 173 行
    "差额跨对手相加当强度｜判否（差额不跨对手可加）｜melon 输第一名 5,188 却赢折叠第二名 14,103"，
    §4.8 还量过一条三边全过门的环（v53 赢 melon +2,544 → melon 赢 pipe18 +14,582 → pipe18 赢 v53 +659）。
    §4.41 立项只引了 §4.33 与本节，**没引这两条**。本卡买到的不是方向，是**大小与分布**（335/973、−660±41），
    代价 3,078 局；判定线与簇定义一字未动。
  - **已执行的撤回（停止条件②的原文后果）**：
    §4.38 里"基座对 v53 +799.5 与 §4.36 关阀对 v53 +966.0 同号同量级 ⇒ 相对次序在两条独立带次上复现"
    **整句推论作废**（两个数是不同配对，且跨带次）；
    §4.39 末"基座对 v53 在两条独立带次上都是正 800-966/簇"**改成同配对的复现表述**
    （基座×v53 在 `6600-6631`/`7200-7215`/`9700-9715`/`1650400-1650415`/`260927040-260927055` 五条带都是正的
    +693.5…+932.0，这才是同一条边的复现；原句把关阀×v53 的 +966.0 混进了区间）。
  - **决策表因此改成"只准直读"的形态**：槽里放哪两支只需**候选对被挤掉那支的直读边**，
    本池现有直读边已够：关阀 − nb3 **+853**、关阀 − v53 **+886（22:4xZ 正确入口重测；旧入口值 +966）**、
    关阀 − 基座 **−17／−78＝打平**、
    基座 − v53 **+536**、基座 − nb3 **+20＝打平**、nb3 − v53 **+664（另一带次）**。
    **禁止**再写"nb3 比基座差 833＝853−20"这类链式数——本卡刚量出这种链错 660±41。
  - **线上收益这一路（零引擎局，捕获 2026-09-28T21:43:54Z，脚本 `.scratch/field_earnings_comparison.py`，
    未登记故只作本条的依据不作可引证据）**：四支持包的**自家末拍现金**nb3 **110,434（n=84）** >
    v53 101,356（69）≈ 关阀 99,195（72）≈ 基座 99,028（291）；nb3 对另外三支 +9,078…+11,406 金币，
    Welch p=0.018/0.006/0.0001，Mann-Whitney p=0.022/0.004/0.0002，**且在两个对手层内同向**；
    另外三支两两不可分（p 0.45-0.96）。终身胜率 nb3 0.643／关阀 0.625／v53 0.565／基座 0.405。
    ⇒ **基座在局内与关阀打平、线上 291 局却只有 0.405**，与"nb3 在局内输关阀 853、线上自家现金最高"
    一起说明：局内互打是**生态位**读数，终评 BT 打的是**全场**，两者不可互换。
    本条不下"该换哪两支"的结论（那是操作者的槽位决定），只把两套证据各自摆清。
  - **下一步（按制度的三选一）**：本卡与 §4.39／§4.40 已连续三张 DIAGNOSTIC/判决收口，
    ⇒ 下一动作是 **`STOP_AND_REPORT` ＋ 请求组合批准**：报告＝上面的"只准直读"决策表＋两套证据摆清；
    请求批准的是一张新卡——**把"自家现金水平"当选择统计量**（本地缓存里每个载荷对同一考官池的自家现金均值，
    nb3 102,347／v53 100,115／关阀 99,984／基座 99,755，n=5,278-10,712 局、se 229-363，
    与线上四支的排序在"全部缓存对局"口径下 4/4 一致，池内限制口径下不一致），
    **先说明它可能被 `MEMORY` 里那条"横截面胜率被对手池强度污染"否掉，验证集只有同日 4 支，样本不足以立为仪器**。
  - 证据：`src/agent/experiments/results/edge-additivity-check/{additivity_band_513clusters.json,interaction_term_census.json}`。
- **追加判定（2026-09-28 22:4xZ，合并后 main 上跑门禁时才暴露的第二处仪器缺陷：入口解析）**：
  - **缺陷**：`tools/oss_ladder.py` 的 `one()` 旧版按名字取 `module.agent`，而 Kaggle 跑的是文件里**最后一个可调用体**
    （`kaggle_environments.agent.get_last_callable`，也是 `tools/package.py` 的 SUB-001 规则）。
    修复已在 main 上（`kaggle_entry`），但**缓存里的历史行是旧入口打的**。
  - **波及面（逐载荷查 18 份）**：真入口不是 `agent` 的只有三份——
    v53 `20fe549dd457`＝`_e363_agent`、population `98df1455ad92` 与 v15 `d6565929be52`＝`v15_submission_entry`。
    基座／关阀／nb3／melon 薄底盘／pipe18／在槽 melon 包／aurax7／**八个接管复合格**全部 `agent` ⇒ **不受影响**。
  - **population 的两个入口是委托关系不是两套逻辑**（源码里 `v15_submission_entry` 直接 `return agent(...)`；
    同种子两入口各跑一局，`[75750, 76304]` 与 `[77267, 77409]` **逐位相同**）
    ⇒ **对 population·v15 的 +15,522／+15,920 那类边不作撤回**。
  - **v53 的两个入口是两套逻辑**，重测同带次同 513 个种子（2,052 局、0 error／0 非法，写进 `.scratch/entry_fixed_cache/`，
    **不动共享缓存、不占新带次**——目的是同一比较换正确入口重打）：
    | 边 | 台账值（旧入口） | 正确入口重测 | 配对位移 | 判定变化 |
    |---|---|---|---|---|
    | 关阀 − v53 @`15000-15512` | +966.0（se 50.8） | **+886.0（se 49.0，448/513 簇领先）** | −16.0（se 49.8）＝0.3 se | 仍过门 |
    | nb3 − v53 @`11026-11538` | +664.0（se 87.7） | **+255.0（se 78.1，306/513 簇领先）** | **−210.0（se 58.7）＝3.6 se** | **不再过门（低于 500 地板）⇒ 未分辨** |
    ⇒ **必须改判的那条**：`nb3` 对 v53 的"过门赢"是**错入口撑起来的**；正确入口下只剩 +255／簇＝未分辨。
    §4.28 的"五条过门"因此**降为四条**，§4.33 收官读数里 v53 那条同样就地订正（两处均已就地留痕，不删原文）。
  - **本卡判定在订正后不变**：T1 三边全部是 `agent` 载荷 ⇒ 未受影响，残差 **−660.0±41.2（16.0 se）** 照旧；
    T2 用正确入口的 a_c 边重算 ⇒ 残差 **−299.0、se 41.4＝7.2 个 se**，**仍判 NOT_ADDITIVE**。
  - **一处制度性后果**：以后任何含 v53 的边**只能用 22:4xZ 之后重打的行**；共享缓存里旧的 v53 行与新行**不可混用于同一三角形**。
    这条不是解释，是新增的运行约束。
  - **全库入口审计（2026-09-28 23:0xZ，分支 `fix/win/ladder-entry-provenance`；`captured_at` 2026-09-28T23:01:43Z，366 份载荷）**：
    前提先在**钉住的环境源码**里核实——`kaggle_environments/agent.py` 取
    `[v for v in env.values() if callable(v)][-1]`，**按插入顺序取最后一个可调用体，不看名字、不跳下划线**。
    结果：**91 份（24.9%）真入口不是 `module.agent`**，另 **16 份在本机 exec 不了**（标 `needs_human_review`，
    它们在天梯里同样会抛错）⇒ 合计 **104/366**。按行算暴露面：**65,607 行里 30,114 行（45.9%）、
    3,542 个配对里 1,587 个（44.8%）至少碰到其中一份载荷**。
    - **这不代表 45.9% 的结论都错**：入口不同分两种——委托壳（population 的 `v15_submission_entry` 就是
      `return agent(...)`）已证**同种子逐位等价、不撤回**；独立实现（v53 的 `_e363_agent`）才是错的。
      **"差多少"目前只量了这两份**，其余 89 份未定量 ⇒ 悬而未决，别当已知。
    - **决策表那三支干净**：`nb3`／`基座`／`关阀` 真入口就是 `agent` ⇒ 它们**互打**的边不受影响；
      受影响的是它们**对 v53／population／v15** 的边里对手侧被换函数的那部分。
    - **一条必须点名的连锁**：§1 那条"自家现金当选择统计量"的线索里读数最高的 `eb1829abe2a4`（105,021 金币）
      真入口是 `_head_apply` ⇒ 它的高现金**可能量的是线上不会跑的函数**，该线索在重测前**不得升格**。
    - 仪器与数据：`tools/ladder_entry_audit.py`（`audit`／`coverage` 两态）＋契约测 5 条
      （含"exec 不了的载荷不许被当成相同"），产物 `src/agent/experiments/results/ladder-entry-provenance/entry_audit.json`；
      天梯行自此带 `entry` 字段，`ladder_entry_audit.py coverage` 可机检"一条边是否混了新旧口径"。

### 4.38 任务简报（路线第 21 条，卡号按并行支已占到的最大序号续编）：公开发代码的队里名次最高那批字节，早在库里却只在历史带上打过两三个种子

- **为什么是它，以及"漏"到底在哪一层**（先说清这点，否则会被读成重开 `docs/CLOSED_AXES.md` §四"再扫一批公开件找夺冠包"那条判负行）：普查
  （`replay_catalog/references/kernel-coverage-census-2026-09-28T1825Z.json`，`captured_at` 2026-09-28T18:26:34Z，在未合支 `exp/win/kernel-coverage-instruments` 上）
  给出：公开发代码的 251 个作者里最好名次是第 **34** 名 `aurax7`（队 `Attention Is All You Seed`，榜分 2735.3，6 个 kernel）。
  **【2026-09-28T23:56Z 操作者更正，原句保留】这支的高名次来自**组队**，不是这份代码单独打出来的**
  ⇒ 本条"名次最高那批字节所以值得量"的**选题理由不成立**，它只剩一条仍然有效的理由：这几份整包在库里却从未有功效地量过（下面那句）。
  名次与代码强弱之间本来就不该画等号（`AGENTS.md` 证据顺序第 3 条：公开榜分是动态外部观察，不是机制证明）；
  这条更正不改本条任何测量，只把"为什么值得测"换成站得住的那一个。
  本轮按**内容哈希**现查（不是按名字提示）：其中 5 份 —— `a8e28686169f`／`30e1d2ccc741`／`7c821bdf746c`／`0c9efde148ce`／`527c0bee7877`
  —— **2026-09-24 13:55 就已落进载荷库**，所以"没抓到代码"不成立；成立的是**从来没量过**：
  天梯缓存里这 5 份各自只有 72–192 行、`distinct seeds` **2–4 个**（＝1–2 簇），且全部落在工具那份未登记的历史带
  `6408/6409`、`1650400+` 上（`docs/HANDOVER.md` §5 明令这种带不能当"未见带"用）。
  与判负行的差别在对象层：那条测的是"再去扫新公开件"，本条一件都不新找，只把**已在库、无功效**的整包打上配对门。
- **唯一变化**：只换被测对象。5 份 `aurax7` 整包，**不动一个字节、不拧它的任何常数**（拧常数这条已判负），
  各自对三个冻结对照跑同种子镜像双座配对。
- **冻结对照**：`75fa1c89dde4`＝在槽 `56642868` 的本体（关阀基座）、`20fe549dd457`＝在槽 `56646184` 的本体（v53）、
  `80b97ae30c0f`＝基座，同时是第32卡定下的 promotion control。读法一律是"新件对某条对照的每簇中位差"，不排名次。
- **停止条件**：① **仪器自检先跑**——把基座字节原样另存一个 staged 名（内容逐位相同）对基座打 16 簇，中位必须**逐簇精确 0.0**，
  不是 0.0 就先修仪器、本条不开第二个臂；
  ② 屏幕＝每份候选 × 每条对照 × 16 簇 × 镜像双座，判据 `|每簇中位| > 500 金币` 且 `> 2×SE`，**且方向是候选赢**；
  ③ 5 份全部不过门 ⇒ 直报"第 34 名那支公开代码在本池不强于槽内两支与基座"并停，不加带次赌显著性、不改判定线、不拧它的常数；
  ④ 有候选过门 ⇒ 只在**第二条独立带次**复现符号才写"过门"，然后才谈发布验证与上传命令（归操作者）。
- **G0 已顺带满足的部分**：`tools/open_source_lineage_ingest.py --probe` 对 9 份的 seed-0 结果：7 份可加载、全部
  `status=DONE`、`steps=720`、`error=null`、末拍现金 195,893…204,781（产物 `.scratch/top_public_code_capture.json`，
  临时件不可引用，判定前须把逐臂产物落 `src/agent/experiments/results/top-public-code-screen/`）。
- **算力**：自检 1 条边 32 局 ＋ 5 候选 × 3 对照 × 32 局 ＝ **352 局**；`--workers 4`
  （现读可用内存 4.34 GB／总 15.7 GB、负载 72%，按 `docs/BLUEPRINT.md` §4.1 的 worker 复用泄漏教训不开 16）；
  带次 `16000-16031`——`check_seed_band_free.py --strict --band 16000-16031` 退出 0（FREE）且缓存该带行数为 0，
  跑后把带次写进本次 `decision.json`，正式登记归操作者。
- **class**：`PRODUCTION_CANDIDATE`；上传、换槽、带次登记归操作者。
- **本条不测的两份**：`564132a81b71`（`aurax7` v2：`main.py` 只有 8,990 字节，同目录挂着 5,485,443 字节的 `actions.json`
  ＋ `LICENSE.txt`，是"薄路由器＋磁带"结构，按单文件入库会把磁带部分测成残件）与 `325e4144cbb0`（`hosen42` m4a，1,004,300 字节，
  作者名次第 761）。这两份要先按**目录包**入库，属另一条简报，不在本条混测。
- **判定（2026-09-28T19:31Z，带次 `16000-16031`，18 条边、576 局、0 error／0 非法回合）**：
  **`DECIDED_TOP_PUBLISHING_AUTHOR_BYTES_LOSE_TO_ALL_CONTROLS`** ⇒ 按停止条件③就地停，不拧它的任何常数、不加带次、不上传。
  - **仪器自检先过**：基座 `80b97ae30c0f` 对"内容逐位相同的另一份基座"（`selfcheck-base-copy`）
    16 簇中位 **0.0、se 0.0、正负簇 0/0** ⇒ 这条带次测的是机制不是噪声。
  - **五份候选对三条对照全部判负，且方向一致**（每簇中位，正＝左列赢）：
    `a8e28686169f`（reactive-router）对基座 **−8,325.0**（se 1,300.8、0/16）、对 v53 **−8,280.0**（se 1,055.5、0/16）、
    对在槽关阀 **−6,863.5**（se 1,367.5、0/16）；`30e1d2ccc741`（v4）对基座 −4,243.0、对关阀 −3,243.5、对 v53 −4,266.5；
    `7c821bdf746c`（v5）对基座 −4,059.0、对关阀 −2,820.5、对 v53 −3,970.5；
    `527c0bee7877`（v7）对基座 −3,325.5（1/15）、对关阀 −3,108.5（1/15）、对 v53 −3,298.5；
    `0c9efde148ce`（v6）对基座 −2,660.0、对关阀 −2,919.0、对 v53 −3,007.0。**没有一条边是候选赢**。
  - **顺带量到的一条对照内事实**（同一条带次、同一台仪器）：基座字节对 `20fe549dd457`（在槽 v53 的本体）**+799.5/簇**
    （se 325.2、12/16 利于基座）；关阀 `75fa1c89dde4` 对基座 **−54.0＝未分辨**。
    **【2026-09-28 21:4xZ 依 §4.41 判定撤回这句的推论】**原句接着写"这与 §4.36 在带次 `15000-15512` 的 513 簇读数
    （关阀对 v53 +966.0）同号同量级 ⇒ 槽内两支的相对次序在两条独立带次上复现"——**这句不成立，两处错**：
    ①两个数是**不同的配对**（基座 vs v53 与 关阀 vs v53），把它们当同一件事就是"把差额跨对手相加"，
    该做法在 `docs/CLOSED_AXES.md` 第 173 行早已带数字判负；②§4.41 实测同一带次上配对残差仍有 **−660.0±41.2（16 个 se）**，
    且 **972 个可闭合三角形里 334 个（34.4%）残差 >2 se**，跨带次拼接因此一律禁止。
    留下可引的只有**直读边**：本条 +799.5 与 −54.0 是 16 簇读数，按 §4.41 的带次偏差实测（同一条边 16 簇读 −416.5、
    513 簇读 −17.0，差 3.25 个合并 se）**只能当方向提示，不能用于 `>500`／`+700` 判据**。
  - **哈希 join 的数**（`tools/held_kernel_hash_join.py`，产物
    `src/agent/experiments/results/top-public-code-screen/hash_join_rank500.json`，`captured_at` 2026-09-28T19:38:45Z）：
    best_rank ≤ 500 的 13 个公开作者、79 个 kernel 全部判到——**29 份按内容哈希已握、34 行（去重 26 份）可加载但我们不握、
    16 份没有可加载 agent、0 份抓不下来**。其中 16 行带 sidecar（要先按目录包入库才能测），
    best_rank ≤ 300 的作者贡献 **12 份**未握的唯一字节。
    已握那 29 份里就包括本条测的 5 份 `aurax7`，而普查按 kernel 名猜"握没握"给出的是 6 个 `false`
    ⇒ **普查那一列不可引用，改由本工具按哈希判**。
    第一次跑报 5 份 PULL_ERROR，查因是**本工具自己的缺陷**：那 5 个是 `kernelType=script`，下载下来就是单个 `.py`、没有 ipynb，
    被误报成抓不下来；当场修掉并补契约测（`tests/t0_contract/test_held_kernel_hash_join.py` 四条：哈希相同算已握／抓失败退 1／
    脚本型不误报／无 provenance 的普查拒绝读）。**修好之后"抓不下来"变成 0，未握的可加载字节从 29 行涨到 34 行**——
    也就是说这五个缺陷之一正在藏代码。
  - **范围**：本条只否"第 34 名那支公开代码里有比槽内两支更强的整包"这一句；它**不**否那 26 份未握字节
    （`aurax7` v2 与 `blacklions` 那一族 124 字节 `main.py` ＋ 14 个 sidecar 都要按目录包入库才算测得到）。
    榜分与名次自始至终不进判据。上传、换槽、带次登记、`restore_eligible`、push 归操作者。
  - 证据：`src/agent/experiments/results/top-public-code-screen/{edge_statistics_band16000.json,hash_join_rank500.json,decision.json}`；
    带次 `16000-16031` 已写进 `decision.json`，正式登记归操作者。
### 4.39 任务简报（路线第 22 条，卡号接并行支已占到的 §4.38 之后）：把哈希 join 判出来的"确实没握的可加载公开字节"补齐入库并量第一次

- **为什么是它**：§4.38 的 `tools/held_kernel_hash_join.py` 在修掉自己那处"脚本型 kernel 被报成抓不下来"的缺陷之后，
  对 best_rank ≤ 500 的 13 个公开作者、79 个 kernel 给出：**29 行按内容哈希已握、34 行（去重 26 份唯一字节）可加载但我们不握、
  16 份没有可加载 agent、0 份抓不下来**（`hash_join_rank500.json`，`captured_at` 2026-09-28T19:38:45Z）。
  这 26 份里 **18 份是单文件自足**、8 份带 sidecar。此前"公开件已经扫完"这句话立在两处已被证伪的仪器上：
  单次只回 100 行且不翻页的 `kernels list`（已修在未合支 `exp/win/kernel-coverage-instruments`），
  和拿 kernel slug 去比对按 sha256 存的文件名的"握没握"判据（本轮实测：`aurax7` 六条里猜错五条）。
- **与黑名单的关系（要说明的一层差别）**：`docs/CLOSED_AXES.md` §四"再扫一批公开件找夺冠包"判负的是"**再去发现新来源**"；
  本条一个新来源都不找，只把**已经机械判定为缺失的 18 个具体字节**入库并第一次上配对门。
  操作者 2026-09-28 19:0xZ 点名怀疑漏扫并给出竞赛代码页，本条是那句怀疑的直接后果；若操作者认为这仍属重开那条轴，
  撤掉本条即可，字节入库是无损的（载荷库按内容寻址，删与留都可复原）。
- **唯一变化**：只换被测对象。18 份外部整包**一个字节都不动**（不拧常数、不改阈值——拧旋钮已判负），各自对冻结对照跑镜像双座同种子配对。
- **冻结对照**：`75fa1c89dde4`＝在槽 `56642868` 的本体（关阀基座，本池已量的最强字节）。
  开门者再补两条：`20fe549dd457`＝在槽 `56646184` 的本体、`80b97ae30c0f`＝基座＝第32卡定的 promotion control。
- **停止条件**：① **入库即自证**：每份写到 `payloads/<sha256前12>.py` 后必须重读文件核 `stem == 内容哈希前缀`，不符就删掉并报错退出；
  ② **交付探先过**：每份跑 1 局 seed-0，要求 `DONE`、720 步、0 非法；`NO_LOADABLE_AGENT` 或崩溃的不进门；
  ③ 屏幕＝每份对 `75fa1c89dde4` 一条边 × 16 簇 × 镜像双座，判据 `|每簇中位| > 500 金币` 且 `> 2×SE`，**且方向是外部字节赢**；
  ④ 开门者才补对另外两条对照的边，并在**第二条独立带次**复现符号才写"过门"；
  ⑤ 18 份全不过门 ⇒ 直报"第 1–500 名公开作者的未握字节在本池拿不到可晋级增益"并停，不加源、不挪门槛、不拧外部常数；
  ⑥ 带 sidecar 的 8 份不在本条（按目录包入库是另一件事，单文件入库会把磁带部分测成残件）。
- **算力**：入库 18 份（拉取＋抽取＋哈希核验）＋交付探 18 局＋屏幕 18 条边 × 32 局 ＝ **594 局**，`--workers 4`
  （现读可用内存约 4.3 GB／总 15.7 GB）≈ 16 分钟；带次 `16100-16131`——
  `check_seed_band_free.py --strict --band 16100-16131` 退出 0 且自带"缓存已有 0 行"的读数。跑后带次写进本次 `decision.json`，正式登记归操作者。
- **class**：`PRODUCTION_CANDIDATE`（只有过门并在第二带次复现的字节才进发布验证；上传、换槽、带次登记、`restore_eligible`、push 全归操作者）。
- **判定（2026-09-28T20:22Z，带次 `16102-16117` 屏幕＋`16200-16215` 复核，704 局，0 error／0 非法回合）**：
  **`DECIDED_UNHELD_TOP_AUTHOR_PAYLOADS_NOT_STRONGER`** ⇒ 停止条件⑤成立，就地停：不加源、不挪门槛、不拧外部字节任何常数、不上传。
  - **入库与交付**：18 份自足字节按 `payloads/<sha256前12>.py` 落库，逐个重读核过 `stem == 内容哈希前缀`；
    带 sidecar 的 8 份**故意不入**（单文件入库＝把磁带播放器测成残件）。交付探 18 份 × 2 种子 × 双座＝72 局，0 error／0 非法。
  - **屏幕（对唯一在槽对照 `75fa1c89dde4`，每簇中位，正＝我方在槽那支领先）**：
    **17 条判负**——`588757c108e1` **+158,021.5**（se 5,090.7、16/0）、`8383514a19ab` +155,651.5（se 6,343.5、16/0）、
    `9140d400eaaf` +60,151.5（se 2,703.1、16/0）、`9645060ab549` 与 `997e6bfc5234` +51,582.0（se 3,483.2、16/0）、
    `d3826c3e9af3` +34,354.5、`3ad3f0b193cc` +31,165.5、`9c64fdb6add0` +24,100.0、`2436d0c27891` +23,866.5、
    `a959170d9847` +12,763.5、`24cc628f529b` +11,817.0、`6c17477cbfd6` +9,072.0、`c21a146cd580` +8,346.0、
    `704069d432b9` +6,467.5、`46b958c24452` +3,746.5、`ed89be8cd96f` +1,790.5、`c1e3590d02e4` **+864.0**（se 335.2，唯一一条"过 500 且过 2×SE"且方向利于我方）；
    **1 条未分辨**——`8045c8872406` +265.0（se 170.8、10/6）。
  - **一处真缺陷，查到就修**：天梯的 `one()` 取的是 `module.agent`，而 Kaggle 按**位置**取最后一个 callable（SUB-001 同源）。
    18 份里只有 `8045c8872406`（`arsgorynich/order-book-v3`）的真入口是 `orderbook_response_agent` ⇒ 它那一条边测的不是会上线的函数。
    修成 `kaggle_entry()`（`tools/oss_ladder.py`）并补契约测 `tests/t0_contract/test_oss_ladder_entry.py`；
    **其余 17 份在两个座位上按新旧两种规则逐局现金逐位相同**，且修后自检臂在带次 `16200-16215` 仍读**精确 0.0** ⇒ 判负方向一条没动。
    重打那条受影响的新旧入口不同的边：`75fa1c89dde4` 领先 `8045c8872406` **+131.5/簇**（se 131.0、11/5）＝仍未分辨；
    对基座 `80b97ae30c0f` 是 −194.0（se 58.7、2/14）＝也在 500 地板下。
  - **两处"看着可疑其实有据"的读数，写明免得下次再查**：`9645060ab549`（`koushikrudra/preempt-h6`）与
    `997e6bfc5234`（`blacklions/v20`）16 簇中位、sd、se 逐位相同——不是缓存串了，是前者文件末尾那段
    "TUNED PREEMPTION (v6)"的入口 `_v6_entrypoint` 只是 `return agent(obs)`，**作者那版调优是没接上的死代码**；
    两者行为相同所以逐位相同。同类事实还有 §4.38 的五份 `aurax7` 字节，位置入口就是 `agent`，读数不受影响（5/5 逐位相同）。
  - **这条轴到什么程度算完**：第 1–500 名的 13 个公开作者、79 个 kernel 已全部判到（0 份抓不下来），
    其中"可加载且我们没握"的 26 份唯一字节里，18 份已入库并量过（全不过门），8 份要按目录包入库才谈得上测。
    榜分与名次不进判据；槽内两支的相对次序另见 §4.38，并按 §4.41 改写过——
    **同一配对** 基座×v53 在五条独立带次上都是正的（`6600-6631` +932.0／`7200-7215` +693.5／`9700-9715` +901.0／
    `1650400-1650415` +894.5／`260927040-260927055` +693.5，各 16-32 簇），**这是同一条边的复现，可以引作方向**；
    原句把另一个配对（关阀×v53 的 +966.0）混进同一个区间写成"都是正 800-966"，属于跨配对拼接，已作废。
  - 证据：`src/agent/experiments/results/unheld-agent-payload-screen/{hash_join_with_staging.json,screen_edges_band16102.json,entry_fixed_rerun_band16200.json,decision.json}`；
    带次 `16100-16131` 与 `16200-16231` 已写进本次 `decision.json`，正式登记归操作者。
### 4.40 任务简报（路线第 23 条，卡号接并行支已占到的 §4.39 之后）：剩下 8 份"带旁挂文件的包"按目录入库，其中一份与我们现役出货入口同名

- **为什么是它**：§4.39（支 `exp/win/unheld-agent-payload-screen`）把哈希 join 判出的 18 份单文件字节入库并全判负，
  剩 **8 份唯一字节带 sidecar**，按单文件入库会把它们测成残件（这条当时就写明不在那条里）。
  这 8 份里最该看的两份：`f7acb3fbab05` ＝ `yhay81/shop-router-0909`（作者最好名次 **253**，`main.py` 只 9,598 字节 ＋ 2 个旁挂件）
  —— 我们的根 `main.py` 就叫 **shop-router-0909**、也是"薄路由器 ＋ 大 `actions.json`"这个形状，
  所以这份公开件是整份未握清单里唯一可能**直接对应现役入口那一层**的对象；
  另一份 `564132a81b71` ＝ 第 34 名 `aurax7` 唯一还没入的那版（`main.py` 8,990 字节 ＋ `actions.json` 5,485,443 字节）。
  其余：`dmitriigluzdov` 两份 1.0 MB 级 ＋2 件、`e61ca270c3b4` 1,112 字节 ＋3 件、`blacklions` 一族 124 字节 `main.py` ＋ 14 件。
- **仪器能力这一层是新的**：目录包的身份不是 `main.py` 的哈希——现证 `payloads/0daff10fde40/main.py` 内容哈希是 `ceff28069fb3`，
  也就是说目录名从来不是按 `main.py` 取的；而 `blacklions` 九个不同版本共用同一份 124 字节 `main.py`、只差旁挂数据，
  按 `main.py` 命名会把九个不同的包塞进同一个目录名。所以本次身份取**整包内容哈希**（按文件名排序的 `name:sha256` 串联再哈希），
  写完重读目录逐文件核哈希。
- **唯一变化**：只换入库方式与被测对象。8 份**整包**入 `payloads/<package_sha12>/`，各自对在槽关阀跑镜像双座同种子配对；
  外部字节一个都不动（不拧常数）、不改判定线、不改簇定义。
- **冻结对照**：`75fa1c89dde4`＝在槽 `56642868` 的本体。开门者再补 `20fe549dd457`（在槽 `56646184` 的本体）与
  `80b97ae30c0f`（基座＝第32卡定的 promotion control），并在第二条独立带次复现符号。
- **停止条件**：① 入库自证：写完后重读目录，每个文件的 sha256 必须等于登记值，且目录名等于整包哈希前 12 位；
  ② 交付探每份 2 种子 × 双座，要求 `DONE`、720 步、0 非法；**跑不起来的报成"入库方式仍不足以复现"，不得当成它弱**
  （第 49/50 卡量到过：多文件包与原生件按单文件入库会得出假缺陷）；
  ③ 屏幕＝每份对 `75fa1c89dde4` 一条边 × 16 簇 × 双座，`|每簇中位| > 500` 且 `> 2×SE` 且**方向是外部包赢**才算开门；
  ④ 全不开门 ⇒ 直报"带旁挂文件这一批也拿不到可晋级增益，未握集合到此量尽"并停；
  ⑤ 一律不上传。带次 `16300-16331`：`check_seed_band_free.py --strict` 退出 0 且自带"缓存已有 0 行"。
- **算力**：入库 8 份（拉取＋抽取＋整包哈希核验）＋交付探 32 局＋屏幕 ≤8 条边 × 32 局 ＝ **≤288 局**，`--workers 4`
  （现读可用内存 4.27 GB／15.7 GB）≈ 10 分钟。class `PRODUCTION_CANDIDATE`；
  上传、换槽、带次登记、`restore_eligible`、push 归操作者。
- **契约测**：`tests/t0_contract/test_held_kernel_hash_join.py` 新增一条——同一份 124 字节 `main.py` ＋不同旁挂件必须落到**两个不同目录**，
  且第二次跑同一批字节不得报错（幂等复用）。
- **判定（2026-09-28T20:50Z，带次 `16300-16301` 交付探＋`16302-16317` 屏幕，224 局）**：
  **`DECIDED_SIDECAR_PACKAGES_NOT_STRONGER_TEN_NOT_MEASURABLE`** ⇒ 停止条件④成立：能跑的都不比在槽那支强，
  跑不起来的如实报成入库能力不足，**不上传、不拧外部常数、不加带次**。
  - **入库对象数被仪器纠正了一次**：简报按 `main.py` 哈希写"8 份"，整包哈希实际分出 **16 个目录包**
    （`blacklions` 十个版本共用一份 124 字节 `main.py`、只差旁挂数据 ⇒ 按 `main.py` 命名会把十个包压成一个）。
    这条不是修辞：`payloads/0daff10fde40/main.py` 的内容哈希是 `ceff28069fb3`，证明目录名从来不是 `main.py` 哈希。
  - **能跑的 5 份（每簇中位，正＝在槽关阀 `75fa1c89dde4` 领先）**：
    `f23c4b0e3d25` ＝ `yhay81/shop-router-0908`（作者名次 253）**+9,132.5**（se 2,508.5、16/0）；
    `4a75e9b41711` ＝ `aurax7/shop-router-reactive-v2`（第 34 名唯一没入的那版）**+7,884.5**（se 2,523.7、16/0）；
    `d763ba1cbf72` ＝ `yhay81/shop-router-0909`（与我们现役入口同名）**+7,601.0**（se 2,512.2、16/0）；
    `234bb1697857` ＝ `dmitriigluzdov/one-more-wheat`（368）+428.5（se 207.1、13/16）＝**未分辨**（在 500 地板下）；
    `e0fffa20aa79` ＝ `dmitriigluzdov/more-wheat-smarter-sales`（368）−46.5（se 128.0、6/10）＝**未分辨**。
    三条过门边方向都是**我方赢**，所以"外部包更强"一句不成立。那两条未分辨要说清含义：
    这两份 368 名的公开件与在槽那支**在同一档**（±430/簇），既没打赢也不弱一个数量级——
    但它们离资助线 `+700/簇` 的差距是负的，而且 500 以下按本仓实测就是硬币（250-500 段跨带同意率 53%），
    所以不加带次、不写"它等于我们"。
  - **跑不起来的 11 份，成因逐条钉死（这就是"入库能力不足"，不是包弱）**：
    ① 10 份 `blacklions/*`：`main.py` 写的是 `from kaggriculture.agents.scenario_agent import agent`，
      而我们的抽取器 `tools/opponent_shelf.py:482` 是 `name = Path(match.group(1)).name`——**它把 notebook 声明的相对路径压平成文件名**，
      于是 `kaggriculture/agents/scenario_agent.py` 变成 `scenario_agent.py`，包自己引不到自己。
      44 条错误行里 40 条是 `ModuleNotFoundError: No module named 'kaggriculture'`。
      按该作者 `manifest.json` 写的 `source: "src/kaggriculture"`，他公开的是**源码树**而不是 Kaggle 归档根，
      要测它得先决定归档根怎么摆（作者各不相同），这属改共享仪器的设计选择，**本轮不半改**，只把成因钉在这里。
      随行记一条潜在缺陷（未修，因为它会改所有消费方的产物身份）：压平同名文件会**静默覆盖**——
      两个目录里同名的件在我们库里只剩一份。
    ② 1 份 `dmitriigluzdov/two-coins-one-sheep`（`7ab6fe12e44c`）：`main.py` 读同目录 `actions.json`，
      而作者的 notebook 根本没公开那个文件 ⇒ 4 条 `FileNotFoundError`。这一份是**作者自己没法单包跑**。
  - **合起来对"漏扫"这句的最终回答**：第 1–500 名公开作者、79 个 kernel 已全部判到并尽量量到——
    29 行已握、16 行未握且没有可加载 agent、16 份自足字节全判负（§4.39）、5 份能跑的目录包不过门（本条）、
    11 份因入库/作者缺件跑不起来（成因如上）。**没有任何一份公开字节在配对门上赢过槽内那支。**
    榜分与名次不进判据；上传、换槽、带次登记、`restore_eligible`、push 归操作者。
  - 证据：`src/agent/experiments/results/sidecar-package-intake/{hash_join_packs_staged.json,pack_screen_edges_band16302.json,delivery_probe_summary.json,decision.json}`；
    带次 `16300-16331` 写进本次 `decision.json`，正式登记归操作者。


## 5. 证据与维护规则
/代码事实以 pin 和确定性测试为准；开源来源、top-tier 回放、自身回放分别记录，不混用因果与相关。
- 外部证据缺 `captured_at`、精确 `source` 或 `kind` 时不可引用；时效窗口只查 [REPLAY_GOVERNANCE](REPLAY_GOVERNANCE.md)。
- 本页不维护动态榜分排行；上传事实归 [SUBMISSIONS](SUBMISSIONS.md)，长期方法归 [MODELING](MODELING.md)，实施合同归 [BLUEPRINT](BLUEPRINT.md)。
- 研究卡的方法族、决策范围和部署形态按 `BLUEPRINT.md` 的制度登记；已完成历史卡的回填索引见 `replay_catalog/references/research-method-classification.json`。回填不改变历史 verdict，也不把方法分类当作晋级证据。
- 卡片决定后，本页只留组合判断必要摘要；完整过程追加路线档案并更新历史索引。不再把已决定卡的“当前状态”叠加到文首。
- 失败结论必须带实现、状态/动作空间、对手、划分和预算范围；重开须指出新证据或合同改变。
- 维护不等于实验或晋级授权；复核后至多保留一个可执行 `PLAN_READY`，或明确记录没有就绪卡的原因。
- **公开榜分数差的噪声下限约 90 分**（同一 sha 的两份提交实测 2857 对 2786，捕获 2026-09-21）：任何"分数差 ⇒ 机制差"的说法必须先过这道门，且不存在把金币差换算成分数的公式；要论证机制，用钉死引擎的配对局，不用榜分。

## 6. 已决定卡登记：储备感知降级

`CARD-OVERAGE-AWARE-DEGRADE-20260921`（class `PRODUCTION_CANDIDATE`，`submission_capable=false`，
分支 `exp/win/overage-aware-degrade`：record `192dc5e` → fix `1fa8ec2`）判 **`DECIDED_NOTHING_TO_DROP`**：
要造一张"按剩余储备分级关掉部件"的表，前提是入口里有可关的部件，实测没有。

- 入口稳定回合工作 **0.045 ms**（中位重复），除首回合外没有回合超 0.26 ms；
  整局里唯一的成笔开销是 5.1 MB 磁带解析，发生在 `main.py:196` 的**首次调用**、42.6 ms、一次性，
  而且它就是策略本身（关掉它等于没有动作）⇒ 分级表无可关对象。
- 韧性侧也没有洞：坏 `actions.json`、缺 town 块、缺 `remainingOverageTime`、空观测、负储备五种输入
  都返回 schema 合法动作（证据 `fallback_probe.json`，800 次强制调用另一仪器逐条验证）。
- 更正一条：本卡曾把"与预算基线相差 40 倍"记为未解决分歧。真因是**两把仪器测的不是同一个 agent**
  （预算支那条集成线的根 `main.py` 是 38 行 legacy 包装器）。用同一份字节、同一对手、同一 seed 互指后，
  部署件在两侧读作 0.030–0.045 ms 中位 ⇒ 相差 0.014 ms。仍未归因的只有预算仪器在固定步 226/443 的
  82–107 ms 尖峰，本仪器在同字节上完全看不到，故不属入口成本。
- 本卡的意义：这是部署路径内**最后一处"不新增也不重排工作就能改"的具名通道**。它与第35/38卡合起来
  说明：强度差不在运行时、不在输入供给、不在卖法与排序，而在冻结磁带没有排进去的生产量。
- 常驻仪器：`tools/overage_profile.py`（实录局内逐回合计时＋关掉收集器重跑＋代际计数），
  `--fallback-probe` 模式给出坏载荷韧性表。
- **判定（2026-09-28 06:5xZ）**：**过门。** 候选 `e9f4024bd018` 对 `56506987` 的上传字节 `661d35ff8512`：
  A 带次 `9864-9879` **每簇中位 +14,925.0（se 1,253.8、16/16 领先）**，B 带次 `9880-9895` **+17,944.0（se 1,256.4、16/16）**，
  合并 32 簇 **+15,863.0（se 926.1、32/32）** ⇒ 两条独立带次都过 `>500 且 >2×SE`。0 error、0 非法回合，共 64 局。
- **必须一起报的不一致性**：同一台仪器在同一晚量到 **基座对该候选 +383.0（se 522.4，不过门）** 且
  **基座对 `661d35ff8512` 只有 −7.0（se 351.5，5/16）**——按传递性本该是 ≈+376，实测 **+15,863＝离传递预言约 17 个标准误**。
  这不是记账错：三对都同 seed 同座位、终局金币都在 6.9–10 万区间。**结论是这条边不能外推成线上收益**；
  线上侧唯一可比读数（04:2xZ 现算）是 `56506987` held 0.375/457 场与基座 0.338/291 场——差约 1 个 se，
  即线上也认为这两支同强，于是"候选 ≫ 对手"只能靠真上线一次才知道。
- **发布验证（§4.24 停止条件②授权的那一步）已跑**：
  包 `dist/candidate-e9f4024bd018.tar.gz`（743.5 KiB、1 member、根 `main.py`、无越界成员、无 `__pycache__`），
  archive sha256 `ac0f20858fb1…`，canonical v1/v2/v3 `2939b35a… / 9bb445ed… / 59c38bcb…`，
  行为指纹 `fingerprint_v1:fd965d2bbe8f2917:56283d19a3ec5de6`，
  `submission_guard --role challenger` 回 **`allowed: true`（reason：new challenger package and behavior fingerprint）**，
  另报 6 个无 v1 指纹的历史盲区行。时延（`overage_profile`，719 拍，对手＝基座，seed 9912）：
  均值 **1.65 ms/拍**、p50 0.81、p99 5.48、最差 **180.4 ms＝actTimeout 1 s 的 18%**，整局累计 **1.18 s**；
  三个 50 ms 以上的尖峰关掉垃圾回收后掉到 1.7–53 ms ⇒ 尖峰是 GC 不是决策代码；接管那拍（192）45.0 ms。
- **打包审计缺陷已就地修**：`tools/package.py` 的"从包外加载模块"检查把拼接模板 exec 出来的两个内存模块
  （`__file__` 是合成相对名 `takeover_chassis.py`/`takeover_donor.py`）报成包外加载，
  **对在槽那支 `d84bb60b0547` 同样 FAIL**——即门禁否的是已在跑的字节，不是候选。改成"只有磁盘上真存在、
  且解析后落在解包目录外的模块文件才算"，并补两条 t0 契约测试：内存 exec 的包不再被报，
  真从包外 import 一个存在的 helper 仍被报。候选的包字节因此**没有任何变化**（archive sha 前后一致），
  所以上面的测量与将要上传的是同一个对象。
- **仍未证明**：候选 **不劣于在槽那支** 只有 §4.23 的未判定 +1,292.5（se 1,994、26/32）。
  所以"换槽"的算术是：挤掉 `56506987`（本地被候选 32/32 打赢、线上 0.375 在跌），换进一个对本地最强两支
  只是打平的新字节。上传与换槽仍归操作者。
- **判定（2026-09-28 07:2xZ，A 带次 `9944-9959`，8 格 × 6 考官 = 48 条边、1,536 局、0 error／0 非法回合）**：
  **没有任何格打赢全部六支 ⇒ 按停止条件③停，不加 carrier、不加 T、不挪门槛、不改考官集。**
  - 交付探 8/8 全绿（按 T 切换、donor 527/335 拍、fallback 0、两半无 load error）。
  - **v53 开前段的四格全部零败边**：`3fbaeb617ff8`（v53 开＋population 接管@192）对 melon **+5,088（W）**、
    对 v53 **+832（W，即打赢自己当整包时的字节）**、对基座 +294（未分辨）、对 population/v15 −87（未分辨）、对 pipe18 −14；
    `e2e581a8cef8`（v53＋基座@192）对 melon +4,795、对 v53 +539、对基座 −104、对 population −455、对 pipe18 +126。
  - **pipe18 开前段的四格全部带败边**：对 melon **−14,386…−15,875（16/16 全负，过门判负）**，
    其余四支未分辨 ⇒ pipe18 的开前段在这个池里是被证的弱，不是没测。
  - **合成两次门的总结**：52 格里最多只有 4/6 过门。melon 薄底盘开的格能打赢 population／v15／pipe18／melon
    但打不赢基座与 v53；v53 开的格反过来能打赢 v53 与 melon 却打不赢 population 与基座。
    ⇒ **"打赢全部本地包"在这两条构造维度上都不成立**，而且不是功效不够：赢家边的绝对值都到了 +4,795…+5,088 的量级，
    输给基座／population 的那几档都是几十到几百金币的**平手**，加簇数只会把平手量得更精确，不会把它变成过门赢。
- **判定（2026-09-28 07:5xZ）**：**`DECIDED_WINDOW_NOT_SEPARABLE`，G0 就停，G1 的 672 局没花。**
  - 顶层语料的"赢家形状"（同一局内配对相减，40 对，赢家领先中位 4,256 金币）在**第 144-288 拍窗口**是：
    挂单卖 **＋4.0（0.65）**、雇工 **＋1.5（0.57）**、拾取 **＋3.0（0.57）**、浇水 **＋2.5（0.55）**、
    市场买料 **−0.5（0.38）**、总买入/雇工 ＋**不**更高（`SPEND_ALL −1.0`）；最大单项分离在**末段 FERTILIZE ＋11.5（0.68）**，
    而那条已被 `DECIDED_FERTILIZER_DELIVERY_UNREACHABLE_BY_A_WRAPPER` 关死（194 次机会只有 3.2 次手空闲）。
  - **同一把尺子量我们自己的两半，它选了输的那一半**：melon 薄底盘 vs population，seed 9976-9979
    形状分 **melon +320/+326/+326/+326 对 population +329/+329/+329/+329**（4/4 都偏向 population），
    而**局是 melon 4/4 赢**（+11,312/+17,283/+21,083/+11,365）。两半分差的绝对值中位 **3.0 个动作**，
    只有顶层赢家−输家同窗分差（**11.5 个动作**）的 **26%**，而且**方向相反**。
  - ⇒ **"把接管拍挪进失血窗口"这个想法没有机制依据**：两半在第 6-12 天几乎同形，nb3 与在槽那支在该窗口的
    形状分也只有 +327 对 +324。所以 T 不能靠这个读数来选，G1 三格（144/240/288）不跑。
  - 顺带量到一条以前没量的考官间边（同一引擎、同 seed 配对，4 局）：**melon 薄底盘 ≫ population**，
    每局 +11,312…+21,083 ⇒ 与档案里"melon 打赢池内 9 支各约 10k、只输给 v53 与基座"一致，不是新反例。
  - 证据：`src/agent/experiments/results/takeover-handover-window-sweep/`
    （`top_live_window_contrast.json` 40 对逐动词；`handover_window_separability.json` 4 局形状分与判定）。
    仪器：`tools/window_profile_contrast.py` ＋ `tests/t0_contract/test_window_profile_contrast.py`
    （首版只数 `farmer`/`hands` 把 BUY_*/SELL/HIRE 全报成 0.0，市场单在 `action.market` 里——这个假零被测试钉住）。
- **判定（2026-09-28 08:0xZ，带次 `10000-10512`，513 簇 × 镜像双座＝1,026 局，0 error／0 非法回合）**：
  **过门（停止条件①）——`nb3` 打在槽那支前面。** 每簇中位 **+738.0**、sd 8,201、**se 362.1（2SE＝724.2）**、
  **404/513 簇领先（0.788）**、p10 −248／p25 +58／p50 +738／p75 +4,806／p90 +14,736。
  ⇒ §4.23 的"未判定"被这条功效实验改判为**过门赢**，但要说清三件事：
  ① **过得很薄**：中位只比 2SE 线高 13.8 金币（738.0 对 724.2），换个种子子集就可能翻；
  ② **是右偏带来的**：21% 的簇为负、p10 只有 −248，赢面来自 p75/p90 的大胜尾；对 Bradley-Terry 终评来说
     "少输＋偶然大胜"正是有用的形状，但这不是"每局都稳赢"；
  ③ **仍是池内边**，不是线上读数；顶层池已四次量到非传递（§4.22/§4.24 与本次），本地赢不等于榜分涨。
- **与驱逐算术合起来给操作者的完整一句**：上传 `nb3` 使终评窗口变成 {`nb3`, 在槽那支}，
  两支现在**都被量过强于槽里另一支**（`nb3` 对 `661d35ff8512` +15,863／32-32，对 `d84bb60b0547` +738／513 簇过门），
  而**再传第三支会把在槽那支挤出窗口**（`docs/ROUTE.md` §4）。
- 证据：`src/agent/experiments/results/nb3-versus-held-powered/powered_edge.json`（含先期 32 簇读数的引用）。
- **判定（2026-09-28 08:4xZ，两条边各 513 簇＝2,052 局，0 error／0 非法回合）**：**按停止条件②收——一边过门、一边有界平手，停止加样本。**
  - **对 v53：过门赢。** 每簇中位 **+664.0**、se 87.7（2SE＝175）、**95% CI [+492, +836]**、370/513 簇领先；
    分位 p10 −1,409／p25 −161／p75 +1,181／p90 +1,857。⇒ §4.22 那次 16 簇的 +152（se 352）是**噪声低估**，
    这条边现在有功效支撑：**本仓第一次有字节量到"打赢 v53"**。
    **【2026-09-28 22:4xZ 就地订正，原文保留】**这条边是**用错入口打的**：Kaggle 跑 v53 的最后可调用体
    `_e363_agent`，旧版天梯取的是 `module.agent`。同带次同 513 个种子用正确入口重打后
    **中位 +255.0、se 78.1、306/513 簇领先 ⇒ 低于 500 分辨地板，判未分辨**（配对位移 −210.0±58.7＝3.6 个 se）。
    "本仓第一次量到打赢 v53"这句**作废**；详见 §4.41 追加判定。
  - **对基座：有界平手，不是赢。** 中位 **−86.0**、se 78.2、**95% CI [−239.3, +67.3]**、231/513 领先；
    p10 −2,245／p25 −776／p75 +557／p90 +1,549。⇒ §4.22 的 16 簇 +383（se 522）是**噪声高估**（本简报把先验写在跑之前正是为了这一眼）；
    `nb3` 与基座**在 ±240 金币内不可区分**，且点估计略负。**判定线不变、不再加样本。**
  - **把 `nb3` 的六条边合起来读（population≡v15，§4.22 已证 ⇒ 六个名字是 5 个对象）：**

    | 考官 | 每簇中位 | se | 簇数 | 门 |
    |---|---|---|---|---|
    | pipe18 `a4a563c66ea8` | **+19,116** | 1,651 | 16 | 过 |
    | population／v15 | **+15,920** | 1,719 | 16 | 过 |
    | melon 薄底盘 `a46d3f67db60` | **+3,152** | 1,080 | 16 | 过 |
    | 在槽那支 `d84bb60b0547` | **+738** | 362 | 513 | 过（薄） |
    | v53 `20fe549dd457` | ~~**+664**~~ **＋255（22:4xZ 用正确入口重打，判未分辨）** | 88 → 78 | 513 | ~~过~~ **未过门** |
    | 基座 `80b97ae30c0f`（＝已上线 `56506970`） | **−86** | 78 | 513 | **平手** |

    ⇒ **"打赢全部本地包"仍未达成**，但达成的部分是实的：**`nb3` 对全部六支没有一条败边**，
    唯一打不赢的基座与它相差在 ±240 金币内（而基座本身就是我们已经上传过的那支）。
  - **一致性核对（顺手）**：独立量到的两条边基座>在槽那支 +1,628 与 `nb3`≈基座（−86）预测 `nb3`>在槽那支约 +1,542，
    实测 +738（se 362）——差在同一个量级但超出 CI，正是本池已四次量到的**非传递**，不是记账错。
- **判定（2026-09-28 09:0xZ，128 局门＋8 局可达探，0 error／0 非法回合）**：**没有变体过门 ⇒ 按停止条件③停，基座是本池未被任何字节打赢过的包。**
  - 可达探（每变体 2 局、层函数每局被调 720×2 次）：`clamp_sells` **1,440 次调用、0 次改动动作** ⇒ `DECIDED_LAYER_INERT`，不上门；
    `room_guard` 改动 **5 拍**（涉及 SELL 通道，数量改动合计 1 件）、`budget_guard` 改动 **2 拍** ⇒ 只有这两格进门。
    **首版探数错过一次，必须记着**：这三层是**原地改 `action` 并返回 `None`**，我第一版拿返回值比对，于是三格全报"0 改动"；
    改成"调用前 vs 调用后同一个对象"才看到真实开火数（`reachability.json` 里 `first_pass_defect` 一行）。
  - 门（A 带次 `11539-11554`，16 簇 × 双座）：
    `room_guard` 对基座 **+3.5**（se 31.1、11/16）＝同一支；对 `nb3` −48.0（se 145.0）。
    `budget_guard` 对基座 **−82.0**（se **10.7**、**0/16** 领先）＝**每簇都略差**，配对极紧所以量得很准；对 `nb3` −141.0（se 155.2）。
    ⇒ 作者关掉的这三层里，两层根本不动作、动了的两层是**中性到略微更差**，"打开作者的保险"这条路在本池没有货。
  - **和 §4.28 合起来的收官读数**：`nb3` 对基座 **−86.0（se 78.2、CI [−239,+67]，513 簇）**＝平手；
    六支具名考官里 `nb3` **零败边、五条过门**（pipe18 +19,116／population·v15 +15,920／melon 薄底盘 +3,152／v53 +664／在槽那支 +738）。
    **【2026-09-28 22:4xZ 就地订正】**v53 那条 +664 是**错入口**打出来的，正确入口重打为 **+255（se 78.1）＝未分辨**
    ⇒ **过门条数从五条降为四条**，population·v15 那条**经证等价于委托壳、不作撤回**；详见 §4.41 追加判定。
    **⇒ 目标"打赢所有本地代码"未达成**：唯一打不赢的是基座本身，而基座＝已上线的 `56506970`；
    同时它也是本仓所有构造族（RL／价值头、跨包嫁件、阈值头、52 格整包拼接、本次 4 格出厂层）都没能推翻的那一支。
  - 证据：`src/agent/experiments/results/base-shipped-layers-off/`
    （`variants.json` 四格字节、`reachability.json` 开火数与首版探数缺陷、门数见本条上方命令）。
- **判定（2026-09-28 09:1xZ，6 局本地对局＋40 局回放解析，零门预算）**：**落进中间地带 ⇒ 按停止条件③判未分辨并停，不开后续卡。**
  - 顶层语料 40 局（每个"有市场单的拍"计一次）：**赢家 3.15 单/拍、其中卖 1.54 单、用满 10 单的拍占 11.2%、有卖的拍占 72.0%；
     输家 3.45 单／1.48 单／10.7%／72.3%** ⇒ **输家挂得比赢家还多 0.3 单/拍**，方向与"多挂就赢"相反且量级很小。
  - 我方三件字节：基座 2.31 单（卖 0.77、上限拍 4.2%）、melon 薄底盘 2.48（1.15、4.9%）、`nb3` 2.31（0.77、4.5%）。
    ⇒ **确实比顶层少挂约 0.8 单/拍、少用一半的上限拍**，但**差 <2 单/拍**（②的门槛），
    而且同一轴在顶层内部**不区分输赢** ⇒ "把槽位挂满"不是本池的胜因把手，是**我们与他们风格的差**，不是成绩差。
  - 这条否定省掉的是一整张后续卡：若在这里去做"每拍多塞卖单"，就是把风格差当成绩差改，第65卡与肥料那条已经付过学费。
  - 证据：`src/agent/experiments/results/market-slot-utilisation/census.json`。
- **判定（2026-09-28 09:2xZ，交付探 10 局＋A 带次门 320 局，0 error／0 非法）**：**十格全不过门 ⇒ 按停止条件④停。**
  对基座每簇中位（16 簇 × 双座）：`−120 → +316.5`（se 167.8，最好的一格，**在 500 地板之下**）、`−60 → +248.5`、
  `−1000 → +101.5`、`−30 → −13.0`、`−15 → −2.5`、`+15 → −101.5`、`+30 → −87.0`、**`+60/+120/+1000 → −189…−276.5`**。
  - **语义是从字节里读出来的，不是猜的**：`MARGIN` 很正＝所有商品都算"积压"⇒ 阀体逐件跳过**且父磁带 reserve 也不再生效**⇒
    该格变成**直通**（三格行为逐位相同、动作改动数 0，探数当场抓到重复）；很负＝永不"积压"⇒ 永远委托父磁带。
  - ⇒ **出厂 `MARGIN = 0` 处在局部最优附近**：把它关掉要赔 189-277 金币/簇，往任何方向拧都过不了门；
    最好那格即使量到真值也在 500 地板下，所以**不必再加档、不必上第二带次**。
  - **这条把路线 §3 第⓪项补完了**（先枚举 θ 再学 `V`）：**θ 本身没有可晋级档位**，
    这反过来解释了 §4.21 的 Ridge 头与更早的价值头为什么都是负的——**没有 θ 增益可让学出来的 `V` 去拿**。
  - 证据：`src/agent/experiments/results/base-release-valve-theta-grid/`（`variants.json` 十格字节、`gate_band11603.json` 含语义与逐格分布）。
- **判定（2026-09-28 09:3xZ，6 个最新笔记本抓取＋1 个新可加载 agent、64 局筛查，0 error／0 非法）**：
  **停止条件③：09-28 的公开件里没有能推翻基座的东西。**
  - 六个最新笔记本（按 `lastRunTime`，含 09-28 当天两个）里 **4 个 `NO_LOADABLE_AGENT`**（抽不出可加载 agent），
    1 个字节与在库载荷逐位相同（`ec8851db556a`＝guruprasaathas v53e01，早已量过），
    只有 **`36812d632b18`（flexonafft/multi-route-farming-agent，494,061 B）是新字节**。
  - 那一格对基座 **每簇中位 −654.5（se 338.4、6/16 领先）**＝没过门且方向为负；对 `nb3` **−950.0（se 417.1、5/16）**＝**`nb3` 过门打赢它**。
    ⇒ 外源没有出现更强物体，**基座仍无人能推翻**。
- **仪器修复（本轮实测两处判词都错，已改＋加测试）**：`tools/open_source_lineage_ingest.py` 把"字节是否已在库"只查 22 节点的 lineage 图，
  于是 `ec8851db556a`（**在库**）被判 `NEW_BYTES_NOT_PREVIOUSLY_HELD`；而 `36812d632b18` 因 seed-0 PASS 摘要与旧件相同被判
  `ALREADY_IN_LOCAL_LIBRARY`，**读起来像"字节早已持有"，其实是"行为像旧件"**。修法分两步：
  ① **字节匹配与行为匹配分成两个通道**（`matched_channel=content_hash` 对 `identity_probe_digest`，后者附 `bytes_are_new: true`）；
  ② 载荷库的内容哈希作为**与判定并列的新事实** `measured_since_capture_in_payload_store` 报出来，**不参与判定本身**。
  **第①版实现踩过线**：我先把载荷目录直接并进入定的库索引，`pytest` 立刻抓出两条 09-26 到达件的判词从"新"变成"已持有"——
  因为那支后来被我们量过并落进了 `payloads/`。**"当时新不新"不能随库增长而漂移**，所以历史判词冻结在已提交的 lineage 图上，
  当前库的匹配只并列上报。三条新测试把这三件事钉住（冻结性、字节通道、行为通道），`tests/t0_contract/test_open_source_intake_novelty.py`
  那 14 条 09-26 判词表逐条不变。
  **一条自留提醒**：我为做哈希核对把 `36812d632b18` 落进了 `payloads/`，所以现在并列事实会显示"已在库"——**筛查时刻它是新的**，
  两个时刻的状态都写在这里，不事后追改判词。
