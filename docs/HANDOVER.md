# Kaggriculture 接手入口（冷启动：只读这一份就能动手）

> **owner**：本文件。单一职责＝接手方（人或模型）动手前必读的唯一入口。
> **更新触发**：入口顺序、常驻仪器、制度或操作者裁定发生变化时。**出现一次新读数不构成更新理由**——
> 读数住在它自己的产物文件里（§2）。
> **生命周期**：长期，终评后并入 `docs/EXPERIMENT_HISTORY.md`。旧正文（2026-09-26/27 的治理记录、
> 工具与制度审计、卫生清单）已原文迁到 `docs/EXPERIMENT_HISTORY.md` 末尾，其中被更正的论断保留原样。
> **本文件不含**：研究状态与路线规格（`docs/ROUTE.md`、`docs/RESEARCH.md`）、契约与门禁（`AGENTS.md`）、
> 重测黑名单（`docs/CLOSED_AXES.md`）、工具地图（`docs/BLUEPRINT.md` §4.1），**也不含任何当前读数**——
> 读数一律现查（§2 给出命令与产物路径）。**不要再建第二份入口文档，也不要把读数抄回本文件。**

> **比赛已于 2026-09-30 截止，终评已公布，本仓库进入只读归档（2026-12-02）。**
> 收尾记录见仓库根 `ARCHIVE.md`：最终名次、保留/删除清单、归档包位置与 sha256、停机开关、取回命令。
> 本文件描述的冲刺制度（分支纪律、上传门禁、latest-two 锚）按历史制度理解，不再有在线动作需要执行。

## 启动提示词（操作者复制粘贴给新会话）

> 本节的小标题**刻意不编号**：上面 §0–§8 的序号被 `docs/CLOSED_AXES.md` 与 `docs/RESEARCH.md` 交叉引用，
> 插入编号会打断它们。本节内的**自引用一律写小标题的名字**（例如"见「现查命令」一节"），
> 只有指向别的文档时才写 `文档名 §N`。裸 `§3` 这种既可能指本提示词、又可能指别的文档的写法，
> 已经咬过人一次，不再使用。

```text
# Kaggriculture 冷启动（接手会话）

目标：让 OnlyFarms（TeamId 16658365、username hoowoo；这三个值现查
`replay_catalog/references/operator-identity.json`，显示名不等于 TeamNames，别把显示名传给 `--team`）
成为最终官方第一。
工作目录：D:\project\kaggriculture
解释器：下面每条命令都按原文给出 `.venv/Scripts/python.exe`（正斜杠拼写在 Git Bash 和 PowerShell 里都成立）。
裸 `python` 是另一个解释器、没有 kaggle_environments，`conftest.py` 会拒绝收集测试。

## 起步动作
跑「现查命令」一节里的命令，把当前读数打出来。在读完「阅读顺序」一节之前，
不要建分支、不要改代码、不要跑实验。

## 阅读顺序（按此顺序；大文档不要通读）
体积一律现查（`wc -l -c <file>`），别照抄这里的数——这几份文档每天都在长。
1. AGENTS.md —— 全读。唯一稳定合同。末尾 Sprint regime 决定冲刺期哪些手续暂停、哪些门禁不降。
2. docs/HANDOVER.md —— 全读本文件。唯一冷启动入口。它给出：四条先读、读数该去哪个产物取、
   五条度量红线、不归接手方的四件事；它自己的 §2 是现查命令拼写、§5 是工具与坑、§7 是不许动的动作。
3. docs/ROUTE.md —— 全读。操作者点名的主路线规格（开源基座＋TOP 回放训练的后段决策头）：
   15 个 RL 形式化要素、门链 G0-G3、数据合同、预算、停止条件、未定项。开工读它，不要靠对话复述。
4. docs/CLOSED_AXES.md —— 只读头部"怎么用这张表"，其余按轴名 grep，禁止通读。
   开任何新任务前先查这里：带数字判负的轴，任务简报不足以重开，须操作者裁定重排组合。
5. docs/COMPETITION_OVERVIEW.md 的 §1、§3、§4。重点是 §3.3：截止后约两周官方再做一次 Bradley-Terry
   锦标赛定榜 ⇒ 当前 publicScore 不是最终成绩。
6. docs/PROBLEM_MAP.md 里的 BASE-RL-01 —— 组合合同（输入／输出／信息边界／oracle／指标／预算／依赖）。
7. docs/RESEARCH.md —— 只读 §1、§2 与路线段的最后一节，其余按小节号 grep，禁止通读。
   §1 说的是当前组合状态（唯一 `PLAN_READY` 卡在那一节被点名），任务简报按 `### 4.N` 递增编号、
   最后一节＝最新一条，所以"最新"要靠 `grep -n '^### 4\.' docs/RESEARCH.md | tail -3` 现查。
8. docs/BLUEPRINT.md 的 §4.1 —— 命令拼写的唯一住所。工具参数只信这里，别处可能抄错。
9. 需要时再按节读：TESTING.md、SUBMIT_CHECKLIST.md、REPLAY_GOVERNANCE.md、MODELING.md、SUBMISSIONS.md。
注：docs/STRATEGY.md 不在 AGENTS.md 的归属表里，不是当前路线来源。

## 定策略的那条事实（先确认它，否则整轮会做反）
终评＝截止后 BT 锦标赛，取最后两条 tracked 提交。上传一次＝挤掉两槽里较旧那条、保留最新那条。publicScore 只用于记账，绝不用于判断包强弱。

**【2026-09-29T00:52Z 按官方原文订正本段；原文见 `docs/COMPETITION_OVERVIEW.md` §3.4】** 官方 Evaluation 写
"**only your best-scoring bot will be shown**"、"**the actual coin difference in a match does not affect the rating change—only the win, loss, or tie outcome matters**"。
⇒ 决定名次的不是"latest-two 里**放哪两支**"，而是"**我们最强那一支在不在 latest-two 里**"：
- 第二格在"取较强 bot"的读法下**既不加分也不减分**（唯一保留的余地：终评那句没重复该措辞；若按"合池"读它才会减分），
  它的实际作用是**保险**——防止误把最强那一支挤出窗口。
- ⇒ **要涨名次只有一条路：造出一支严格强于当前最强 bot 的字节**。同水平的字节换来换去、或"把弱槽换成强的"这类安排，
  在官方口径下不产生增量（本轮实测就是一例：新候选与在槽最强那支在同局配对里差 +47 金币、0.67 se＝不可分）。
- ⇒ 目标量因此是**胜/负/平**，不是金币：把"薄负翻成胜"才是有效改动（`docs/RESEARCH.md` §4.43 判定段给了换算桥与所需量级）。

## 现查命令（只读，约 3 分钟；禁止手写 kaggle 命令，走封装）
mkdir -p .scratch
.venv/Scripts/python.exe tools/kaggle_cli.py competitions submissions -c kaggriculture --csv > .scratch/subs.csv
.venv/Scripts/python.exe tools/kaggle_cli.py competitions list -s kaggriculture --csv
.venv/Scripts/python.exe tools/kaggle_cli.py competitions submission-limits kaggriculture --json
.venv/Scripts/python.exe tools/kaggle_cli.py competitions leaderboard kaggriculture -d -p .scratch
git worktree list                                  # 是否有并行会话在同一个仓上干活
git ls-remote origin main                          # 远端权威值；不要只信本地的 origin/main
在槽两支＝第一条命令里 date 最新的两条（latest-two 的定义）。**不要**用「文件最后两行」代替它：
docs/SUBMISSIONS.md 是正文文件，§1 台账表按时间正序排在文件中段，表后还有 §2–§4，它只作交叉核对且分数是旧值。
队分＝在槽这两条榜分取较大。每个数字引用时都带上 captured_at。

## 自家公开局按对手名次分桶（只读，0 引擎局；`docs/RESEARCH.md` §4.50 的仪器）

```bash
mkdir -p .scratch
# 1) 全量榜面（这一步是唯一的联网动作；zip 里带 TeamId/TeamName/Rank/Score）
.venv/Scripts/python.exe tools/kaggle_cli.py competitions leaderboard kaggriculture -d -p .scratch
# 2) 自家最近几个提交的局号与 createTime（日期只在这里取；缓存里的 captured_at 是下载时刻，不是比赛日）
.venv/Scripts/python.exe tools/kaggle_cli.py competitions episodes <submission_ref> --csv -q > .scratch/own_episodes/own__<submission_ref>.csv
# 3) 分桶读数：读观测器缓存的 1,069+ 条回放摘要（双方队名＋双方末拍现金），与榜面 join，写进 results/
KAG_OSS_LADDER_ROOT=D:/project/kaggriculture .venv/Scripts/python.exe tools/medal_zone_replay_gap.py \
  --own-dates .scratch/own_episodes --out src/agent/experiments/results/medal-zone-replay-gap/bucketed_own_games.json
```
它读什么：`D:/project/kaggriculture/.research/competition-observer/state.json`（默认，只读）＋一份已入库的
全量榜面参照件；**不联网、不打引擎局、不改线上任何东西**，唯一的写是 `--out` 那个产物。
开场先跑**恒等对照**：按队名与现金重算的 W/L/D 必须与观测器自己逐局记的字母一致，
`identity_control.mismatches > 0` 会把所有桶级结论标为不可用（本轮 06:52Z 与 07:32 之后两次读数分别是 715 场与 727 场，**都是 0 处不一致**）。
三条必读限度写在产物的 `caveats` 里：名次是**今天**的名次而局是当时打的、样本是观测器的下载顺序不是随机、
**桶级胜率是血统层合计**——按自家提交号拆现役两支时，奖牌区场次是 0 与 2，**读不出**（配对按分数带，
我们住在哪带就只能打哪带；要看奖牌区就下他们互打的局）。

## 决策归属：这五件事必须停下来问操作者，不许自决
① git push；② 上传与换槽；③ src/agent/experiments/prereg/seed_registry.json 写入；
④ restore_eligible 翻旗；⑤ 四张老卡的手写判定。只交带前后文的命令，不代为执行。

## 第一份产出（读完再决定做什么）
一段不超过十行的简报：现查读数（带 captured_at）＋当前 latest-two 与队分＋唯一杠杆＋需要操作者裁定的项。
在操作者点头前，不开实验、不建分支、不改代码。

## 预算与停止条件（先算再跑）
一条任务＝三条简报（唯一变化／冻结对照／停止条件），先写进 docs/RESEARCH.md 的路线段再跑；一分支一任务，判定即停。
判据：`|每簇中位| > 500 金币` 且 `> 2×SE`；资助线 `+2,000/簇`。
**簇数没有通用常数**：`n簇 ≈ (2×sd簇/δ)²`，而 `sd簇` 按比较设计变——本路线实测的两点已差 3.7 倍：逐字节相同的一对包互打
（零假设对照）六条带次读到带宽 sd 754 ⇒ 换算 `sd簇≈3,016`，两个近乎同一份代码的包互打 `sd簇≈11,280`（差异全在后段路径上）。
所以每条新先跑 16 簇量自己的 `sd簇`，再决定要不要加样本；照抄别处的"分辨 500 要几条带次"一定算错。
吞吐 ≈ 91 局/分钟 @14 worker；4 worker 峰值 ≈ 175 MB；单次调用 ≤ 400 局；长链要 `--max-seconds` 分段 ＋ 含 rng 状态的检查点。
**上界不到 2,000/簇 不开卡。** 连续两张非生产判定之后，第三张必须是 `PRODUCTION_CANDIDATE`、`STOP_AND_REPORT`、
或一次显式的组合批准请求（`AGENTS.md` 原文的三选一；不要用"建造"之类的口语转写）。

## 红线
- 不上传、不换槽、不 push、不打 tag、不读封存 holdout、不降任何门槛、不按分钟轮换。
- 外部证据缺 captured_at / source / kind 三者之一 ⇒ 不可引用。文档是待核实的模型；冲突时信引擎、代码、测试。
- 命名不出现无意义字母数字组合；不滥用 LLM 黑话。
- 改代码前先看 git status；别人未提交的改动不删不代提交。
- PYTHONHASHSEED=0 必须在子进程启动前设；两文件互打用 IsolatedFileAgent(reload_on_reset=True)。
- 长跑必须能续跑（内容寻址缓存／含 rng 状态的 checkpoint），单次调用别超约 400 局；
  worker 数按实际内存调，16 worker ≈ 3.0 GB 是安全区。
- 进度与查询历史写 D:\project\kaggriculture\.workbuddy\memory\ 下的 YYYY-MM-DD.md，不覆盖代码／测试／结论。
```

## 0. 四条先读（违反任何一条都会产出假结论）

1. **榜分不能判断包强弱**。已判负的记录：两个在槽包的配对差只有 **8 金币/簇**，榜分却差 **311 分**
   （第52卡，`docs/RESEARCH.md`）；而"榜分 1400 的包 held 胜率 0.725／榜分 1750 的包 held 0.275"是同一屏读数
   （`replay_catalog/references/` 里最新一份 `live_slot_strength_panel_*.json`）。
   判断强弱只看**逐局 W/D/L 与同种子配对现金差**；`publicScore` 只用于记账。
2. **【2026-09-29T00:52Z 订正本条，原文照抄在 `docs/COMPETITION_OVERVIEW.md` §3.4】能改变官方名次的动作，是"让我们最强那一支 bot 出现在截止时刻的 latest-two 里"**——
   官方 Evaluation 写 "**only your best-scoring bot will be shown**"，所以第二格在这条口径下不加分也不减分（只当保险），
   "换一支同水平的字节"不产生增量；要涨名次只有**造出严格更强的一支**（本轮 §4.43 的实测例子：候选与在槽最强差 +47 金币、0.67 se＝不可分）。
   且官方写明 "**the actual coin difference in a match does not affect the rating change—only the win, loss, or tie outcome matters**"
   ⇒ 有效改动的判据是**胜/负/平**，金币只是代理量。
   其余把手已全部带数字量过：
   `docs/CLOSED_AXES.md` §一–§四 共 **146 条判负行**（现查 `grep -c '^| ' docs/CLOSED_AXES.md` 读 183＝含 6 行表头，
   另有 §五 20 条证据治理与 §七 11 条"未判定"，那两类不是判负），覆盖生产量、市场卖法、学习件、
   开源件四条通道。**资助线现读是 ＋700 金币/簇**（操作者 2026-09-28 豁免下调，`>500` 分辨率地板与 `>2×SE` 判定线未动）
   ⇒ 本条原写的 ＋2,000 是降线前口径；按 700 逐行重判各行不由本文件代判，要看各行自己的数字与 `docs/CLOSED_AXES.md`。
3. **主路线已由操作者点名，其余路线为它让路**。路线规格＝`docs/ROUTE.md`（15 个形式化要素、门链 G0-G3、
   算力与停止条件、数据合同与泄漏控制、未定项清单全在里面，含基座候选与其血缘互斥约束）；
   组合合同＝`docs/PROBLEM_MAP.md` 的 `BASE-RL-01`；制度＝`AGENTS.md` 的 **Sprint regime**；
   就绪项＝`docs/RESEARCH.md` §4.18。开工读这几处，不要靠对话复述。
4. **开任何新任务之前先查 `docs/CLOSED_AXES.md`**。找到带数字的判负行 ⇒ 必须说明你的差异在哪一层、
   且该差异能改变结论，否则这条轴不该重开（重开须操作者裁定）。

## 1. 身份与不会过期的事实

| 项 | 值 | 来源 |
|---|---|---|
| TeamId / 队名 / 用户 | `16658365` / `OnlyFarms` / `hoowoo`（旧 `TeamNames` `Hoo Woo` 仍是我方；展示名 `CavaradØssi` **不是队名**） | `replay_catalog/references/operator-identity.json` |
| 生产入口 | 根 `main.py`＝shop-router-0909，按前两家店选 13 盘磁带、终局清算；随包 `actions.json`＋`LICENSE.txt` | `docs/BLUEPRINT.md` |
| 引擎钉 | `kaggle-environments==1.32.7`，`kaggriculture.py` SHA-256 `bc8a5487…e653e` | `docs/COMPETITION_OVERVIEW.md` |
| 截止 | **2026-09-30 23:59 UTC**（北京 10-01 07:59）；每日配额 5 次 | 同上（引用前重看现查日期） |
| 终评口径 | 取最后两条 tracked 提交，截止后约两周继续攒局做一次 Bradley-Terry 锦标赛；队分观测为两条取较大 | `docs/COMPETITION_OVERVIEW.md` §1,§4 |
| 事实会不会过期 | **引擎事实不过期**（定价式、商店节奏、地价、`maxMarketOrdersPerTurn=10`、共仓 100 格）；会过期的是对手池与榜面读数 | `AGENTS.md` 证据时效节 |

## 2. 当前读数从哪里取（本文件不抄读数）

想知道"现在第几名／槽里是哪两支／榜分多少"必须现查。取法（全部只读，一次约 3 分钟）：

**下面四条命令写的是相对路径，要在"装着 `main` 的那个检出"里跑**——现查 `git worktree list`，取行尾标 `[main]` 的那一行。
主检出 `D:/project/kaggriculture` **可能被并行会话停在实验分支上**（2026-09-29T07:5xZ 实测：它当时在
`exp/win/valve-state-switch`），在那种目录里跑，用的是**那条分支上的工具版本**，写出来的读数长得和 main 的一模一样、
却少了字段（那次少的就是 `panel_built_at`）。跑前一句 `git -C <目录> rev-parse --abbrev-ref HEAD` 就能挡住，
跑完面板文件自己的 `built_from`（commit／branch／worktree）就是证据。

工作树（`git worktree` 造的）里没有 `.venv`（2026-09-29T00:00Z 实测 `ls -d .venv` 报不存在），
所以解释器一律写绝对路径 `D:/project/kaggriculture/.venv/Scripts/python.exe`；
`.scratch/` 只在主检出里有，跨目录跑时把它写成绝对路径。

```
mkdir -p .scratch
.venv/Scripts/python.exe tools/kaggle_cli.py competitions submissions -c kaggriculture --csv > .scratch/subs.csv
.venv/Scripts/python.exe tools/kaggle_cli.py --timeout=180 competitions leaderboard kaggriculture -d -p .scratch
.venv/Scripts/python.exe tools/submission_episode_snapshot.py --submission-id <id> --submission-id <id> ... --out .scratch/snap.json
.venv/Scripts/python.exe tools/live_slot_strength_panel.py --submissions .scratch/subs.csv --snapshot .scratch/snap.json --dist D:/project/kaggriculture/dist --out replay_catalog/references/live_slot_strength_panel_<UTC>.json
```

- **在槽的两支**＝第一条命令输出里 `date` 最新的两条（这就是 latest-two 的定义）。**不要**用"文件末尾行"代替它：
  `docs/SUBMISSIONS.md` 是正文文件，§1 上传台账按**时间正序**排在文件中段（现查
  `grep -n '^## ' docs/SUBMISSIONS.md` 看 §1 与 §2 的行号），表后还有 §2–§4，"台账最新两行"
  只在"§1 表最后两行"这个读法下成立，容易被读成"文件最后两行"（那几行是维护规则）。
  该台账只作**交叉核对**，且它记的 publicScore 是旧值。
- **队分**＝在槽这两条的榜分取较大（实测与榜单行吻合）。
- `mkdir -p .scratch` 不能省：它是 gitignored 的工作区，新鲜克隆里不存在，重定向会直接失败。
- 面板产物给：公开局数、held 胜率（最近 40 场）＋se、终身胜率、中位差、攒局速度、距最后一局的小时数。
- **引用其中任何一条都要带上文件名里的 UTC 时刻**（`AGENTS.md` 证据时效节；缺时刻的引用不成立）。
- 已出槽的包读数是**冻结值**，与活读数不可互排（第52卡与槽位读数陷阱各记录一次）。

**再上传的算术（本阶段最大的操作风险）**：在最新一行之上再传 1 支 ⇒ 挤出当前"次新"那条，队分变成
`max(新值, 当前最新那条)`；连传 2 支 ⇒ 把当前最新那条也挤掉。所以"传不传"必须连着"槽里留谁"一起判：
**槽位内容归操作者，本文件不下指令。**

## 3. 五条度量红线（每条都有翻车记录）

1. **跨时刻的榜分相减没有因果含义**；唯一可信比较是**同刻 cohort**（2.45 小时复测：只有当时在槽的两包动了分，其余 43 包一分未动）。
2. **单带次只读符号，不读幅度**。500 金币/簇是实测分辨率地板（250–500 段跨带同意率 53%＝等于猜）；
   簇数按 **`n簇 ≈ (2×sd簇/δ)²`** 现算，`sd簇` 必须在该比较自己的头 16 簇里量（一条带次＝16 簇，
   所以带宽的 sd 是 `sd簇/4`）。两个实测点：**逐字节相同**的一对包互打（＝零假设对照）`sd簇≈3,016` ⇒ 分辨 500 金币要 ≈
   **9 个带次（144 簇、每次比较≈4,600 局）**；两个近乎同一份代码的包互打 `sd簇≈11,280` ⇒ 分辨 1,000 就要 **509 簇**。拿别处的 sd 套自己的比较，功效能差一个数量级。
   **补一条同方向的实测（§4.41）**：同一条边在 16 簇带与 513 簇带上的**中位差可达几百金币**
   （关阀×基座：16 簇读 −416.5、513 簇读 −17.0＝**3.25 个合并标准误**），而**同一带次内部对半切只差 0.35-0.7 个标准误**
   ⇒ **带内同质、跨带不可交换**；`>500` 地板与 `+700` 资金线**只允许用在 ≥64 簇的边上**。
3. **胜负是后段才定的**：日 5/10/15/20/25 现金与终局现金的秩相关 **−0.048/0.165/0.347/0.611/0.834**
   ⇒ 价值标签放**日 20+**，早于日 10 的定价没有依据。
4. **配对金币差额不可相加**：`(A−B)+(B−C)` 推不出 `A−C`。同带次同 seed 的配对残差实测 **−660（se 41，16 个标准误）**
   与 **−299（se 41，7.2 个）**，973 个可闭合三角形里 **335 个（34.4%）**在 2 个标准误外违例、违例中位幅度 **3,101 金币/簇**
   （§4.41；`docs/CLOSED_AXES.md` 第 173 行更早就把这条判负过）。恒等分解给出原因：残差＝各字节**自己现金随对手的变化**之和
   ⇒ **差额量的是生态位重叠，不是强弱**。后果是硬规则：**槽位/晋级表只准引用"候选 vs 被替代者"的直读边，禁止任何跨配对拼接**。
5. **入口口径必须与线上加载器一致，且新旧缓存行不可混用**：Kaggle 跑文件里**最后一个可调用体**，天梯旧版按名字取 `module.agent`，
   于是某些包的边量的是线上不会跑的函数——订正实例：一条 513 簇**过门边 +664 在正确入口下＝+255（未分辨）**，另一条 +966→+886（仍过门）。
   两条判据：**(i)** 逐载荷比较"名字入口 vs 位置入口"并用**同种子两入口各跑一局的现金差**定量（委托壳等价、独立实现不等价，别凭包名假设）；
   **(ii)** 修好入口后**只引用重打之后的行**（详见 `src/agent/experiments/results/edge-additivity-check/v53_entry_defect_correction.json`）。
   同一份坑还有反方向的 sys.path 污染：**`KAG_OSS_LADDER_ROOT` 只选数据根**，代码根必须取本文件自己的 `parents[1]`，
   否则 `from tools import …` 会解析到别的检出、静默换掉被测代码（`b2f176d` 修）。

## 4. 冲刺制度（依据 `AGENTS.md` 的 **Sprint regime**；制度正文不在本文件里）

> **历史条款，2026-12-02 起不再执行。** 比赛已截止，没有上传、没有晋级、没有在槽需要维护；
> 下列七件事按"当时的制度"读。仍有现实用途的只有第①条（一分支一提交、commit 后验父提交）与
> 第⑥条的反面教训：最后五发正是漏了⑥，补登见 `docs/SUBMISSIONS.md` 的 2026-12-02 小节。

一条任务＝三条（**唯一变化／冻结对照／停止条件**），写在 `docs/RESEARCH.md` 路线段，**先写后跑**；
一条分支一条任务，判定即停。仍全部生效的七件事：① 一分支一任务＋commit 后验父提交；
② `boundary_scan.py`＋`package.py`（SUB-001）；③ 配对晋级门＋冻结 promotion control；
④ OSS 语义去重＋`submission_guard`；⑤ latest-two 安全锚；⑥ 上传即补 `docs/SUBMISSIONS.md` 行＋`sub/` tag；
⑦ `SATURATED_NO_RESOLUTION`＋种子带登记。**暂停永不覆盖任何门禁**（`AGENTS.md` 原文）。
重开 `docs/CLOSED_AXES.md` 判负的轴＝操作者裁定，任务简报不构成授权。

## 5. 动手会用到的东西（只给"用什么＋坑＋实测算力"）

**命令拼写的唯一住所是 `docs/BLUEPRINT.md` §4.1**，本表有意不再抄一遍参数——今天就是被这种重复咬的：
同一把工具的参数在两处各写一次，其中一处写错，照抄的人直接跑不动（`--band` 漏写、`audit` 少两个必填参数）。
要改参数就改 §4.1，别在这里另起炉灶。

**解释器**：一律用项目 venv——Windows `.venv/Scripts/python.exe`，POSIX `.venv/bin/python`；裸 `python` 没有
`kaggle_environments`，`conftest.py` 会当场拒绝收集测试。

| 要做的事 | 用什么 | 坑与实测 |
|---|---|---|
| 跑全量验证 | `pytest`＋`boundary_scan.py`＋`smoke720.py`＋`package.py` | 全量约 **165 秒**；**通过/失败数以你这次跑出来的为准，本文件不记**（已知的一处红见 §7 第 4 行） |
| 配对强度判定（adopt/kill 唯一正门） | `winrate_gate.py` | 种子带**必须显式给**，默认带已删；`--allow-inconclusive` 只放松 `INCONCLUSIVE` 这一种判定（它曾把判负一起放过，`winrate_gate.py:476` 起记着这次修正），判负与判崩仍退非零 |
| 天梯／面板 | `oss_ladder.py` → `oss_panel_edge_statistics.py` | 实测吞吐 **≈91 局/分钟 @14 worker**（14 支两两 91 对＝1,456 局跑完 16 分钟，0 错 0 非法）；**不指定带次时它用自己那份历史带**，那份带缓存里已有约 7,900 行，设了 `KAG_OSS_LADDER_ROOT` 时检查器会数到它们并判 `SEEDS_ALREADY_PLAYED`，没设就只报 `CACHE_UNREADABLE` ⇒ 不能当"未见带"用（§6）；**每行现带 `entry` 字段记录实际跑的是哪个可调用体**，没有该字段的行是 2026-09-28 之前打的，不得与有字段的行混在同一比较 |
| 入口口径审计 | `ladder_entry_audit.py` | `audit` 逐载荷比"Kaggle 会跑的最后一个可调用体 vs `module.agent`"（exec 不了的标 `needs_human_review`，不算相同）；`coverage` 数一条边的缓存行有多少带/不带 `entry` ⇒ 混带即 `mixed_band: true`。命令拼写在 `docs/BLUEPRINT.md` §4.1 |
| 选种子带 | `check_seed_band_free.py` | 秒级；真源 `src/agent/experiments/prereg/seed_registry.json`；未登记的带见 §6 |
| 上传前最后一道闸 | `submission_guard.py` | 秒级；包哈希＋`fingerprint_v1`＋latest-two＋restore 五条件 |
| 证据可引用性 | `provenance_gate.py` | 秒级；条数由 `--report` 打印。另有一批零引用不可引件住在 `replay_catalog/references/uncited/`，那里只放不能引也不能回填的文件 |
| 入口文档的指针完整性 | `handover_pointer_check.py` | 秒级；把入口文档引用的每条路径分成已提交／未提交／只在某个 ref／正文自己声明它不存在，并**逐条验证 `docs/CLOSED_AXES.md` 的出处定位符**（小节号是否存在、产物是否在某个 ref 上、是否还有人用会漂的行号锚） |
| **以往实验结果在哪里**（别重做，先取回） | `decided_card_landing_audit.py` → `unlanded_evidence_index.py` | 秒级；实测已判定 155 张卡里 **45 张**的预注册/逐臂产物不在 main，索引给每张一条 `git show <ref>:<path>`，且实测**没有一张是彻底丢失的**。清单产物 `replay_catalog/references/unlanded-evidence-index.json`（内部账，不可当证据引用） |
| 回放编目 | `replay_catalog.py`（`replay_io.py` **是库不是命令**） | 秒级；audit 需要 manifest 与 raw 根两个参数，**空清单不再报 OK** |
| 第三方观察池的下载与**退出** | `observe_competition.py` | 体积与可回收量用 `status` 和干跑现查，**不要引用文档里的旧体积**；`cleanup` 默认干跑；内核清单已改为**逐排序翻到尽头**（此前只读一页＝608 条里看 100 条）；裁切参数见下段；**工作树里跑必须显式给 `--workspace D:/project/kaggriculture`**——缓存根是 `<workspace>/.research/competition-observer`，`--workspace` 默认取工具所在检出，所以在 linked worktree 里直接跑会**另起一份平行缓存**（2026-09-29 06:2xZ 实测：一次 `run --lanes own --own-per-submission 6 --replays 4` 在工作树里落出 126 MB 新缓存，主缓存 1,412 条文丝不动）；解释器默认值同轮已修：工作树没有 `.venv` 时回落到**当前正在跑的 python**，此前是拿工作树路径拼 `.venv/Scripts/python.exe`，每条 Kaggle 命令 `WinError 2` 而整轮只报 `PARTIAL`、下载 0 条 |
| **"有没有新公开代码"这条问句** | `audit_open_source.py --discover` ＋ `top_tier_kernel_census.py` | **`kernels list` 单次只回 100 行**（实测 `--page-size` 给 100／200／1000／2000 都是 100；CLI 帮助写的 max 200 不是真上限）。所以任何"公开池里没有更强的"结论**必须带覆盖三件套**：`pages`、去重 `unique refs`、`reached_end`；缺这三样就是"扫过了"的假绿（本仓 2026-09-28 正是在这里错了一次：文档让后来人用 `--page-size 1000` 当全量入口）。覆盖面与"取码入库"是两件事：前者现查 608 条／251 作者，后者看 registry 覆盖到多少个发布者 |
| 语料抽取（路线的数据面） | `episode_corpus_tiering.py` | 每日 ≈647 局／≈21.45 GB（全档案实测 40,306 局）；**抽取件住 `.research/`（gitignored），只有派生证据才提交** |

**回放的退出与抽取件的存放**：合同在 `docs/REPLAY_GOVERNANCE.md` 的"抽取件存放地与语料循环的自限参数"一节，
要点三条——① 解出的逐位行与日档案住 `.research/`（gitignored，**默认不可引用**），要引用先派生成
`replay_catalog/references/` 或 `results/` 里带 `captured_at` 的文件；② 循环必须自我回收：下载→抽取→
逐局验证→验证通过才删原始→`replay_budget.py check`；③ 裁切参数必须**显式给**
（`observe_competition.py cleanup --retention-days 3 --cache-gb 2 --free-gb 60`；默认 7/8/15 在本池当前体积下回收 0）。

三个必踩过的坑：**入口按位置解析**（任何 `from main import agent` 都看不见 SUB-001 那类缺陷，用
`kaggle_environments.agent.get_last_callable`）；**`PYTHONHASHSEED=0` 必须在子进程启动前设**（函数体内设是空操作，24 个工具这么写过）；
**同名开源包的"层"不能按 `def agent` 数**（v53 真入口是 `_e363_agent`、population 是 `v15_submission_entry`）；
**`ProcessPoolExecutor` 会复用同一个 worker**。2026-09-28 重放牧羊人基座时，一个 worker 打了几十局之后工作集涨到约 4 GB，
两个 worker 合计约 9 GB，空闲内存掉到 0.18 GB，机器开始换页并崩溃；`max_workers=1` 防不住，复用的就是那一个进程。
Python 3.11 起必须加 `max_tasks_per_child=2`，或每小批新开进程——`tools/valve_state_separation.py` 已按此写。
长回放不要再开一串不回收的 worker，细节在 `docs/BLUEPRINT.md` §4.1。

## 6. 种子带：真源在 registry，未登记的住在这里，两者检查器都读

跑前带次要给全：`KAG_OSS_LADDER_ROOT=D:/project/kaggriculture .venv/Scripts/python.exe tools/check_seed_band_free.py --strict --band <LO-HI>`。
**正式登记归操作者**（写进 `src/agent/experiments/prereg/seed_registry.json`）。已消费但尚未登记的带次列在
`replay_catalog/references/seed-bands-consumed-pending.json`，检查器现在**既读那个文件**（判 `PENDING_CONSUMED`），
**也数缓存里已有的行**（判 `SEEDS_ALREADY_PLAYED`）——2026-09-29 实测 51 条待登记带次全部可见。
退出码含义：**0＝FREE**；**1＝BLOCKED／SEEDS_ALREADY_PLAYED／PENDING_CONSUMED**（带次已被消费，与有没有加 `--strict` 无关）；
`--strict` 下另有 **3＝CLAIMED_HERE_ONLY**（本检出自己占的）和 **1＝CACHE_UNREADABLE**（没设 `KAG_OSS_LADDER_ROOT`，
读不到缓存就不能宣布"没打过"）。把带次已被消费的种子当"第二条独立带次复现"是假的。
探针 seed 一律避开登记带；曾有冒烟 seed 混进正式带，把 8 簇读成 9 簇。

## 7. 不归接手方的四件事（缺一句就别动）

| 动作 | 现状 | 需要操作者给的东西 |
|---|---|---|
| `git push`（领先多少：`git rev-list --count origin/main..HEAD`） | 未授权。**新分支从哪开要现查，不抄本节任何一句话**：`git ls-tree --name-only origin/main docs/` 看 `ROUTE.md`/`CLOSED_AXES.md` 在不在，`git rev-list --left-right --count origin/main...main` 看本地领先多少。两者都满足时按 `AGENTS.md` 原文从最新 fetched `origin/main` 开；**只有 `origin/main` 确实缺文件时**才走"从本地 handover 提交开＋在分支首条记录里说明＋请操作者 push"这条例外 | 一句"push" |
| 上传/换槽 | 沙箱不自动上传；面板只给方向 | 一句"传 X／不传"，命令由我给出后由操作者执行 |
| `restore_eligible` 翻旗（latest-two 安全锚） | 现查：`grep -c '"restore_eligible": true' replay_catalog/submission_artifacts.json`；归档件的哈希逐位验证由 `tests/t0_contract/test_artifact_recoverability.py` 做 | 指定翻哪 2–3 行（我没有替你翻） |
| 4 张老卡无判定 → **2026-09-29 已闭合** | 四张卡现在都带**可逐字引用**的判定，出处各不相同：`day_option_compiler` ← `results/day_option_compiler_001.json` 的 `status`（旧解析器只找不带 `_001` 的同名文件）；`opening_book` ← `results/e1_rescue/decision.json` 里的 `FAIL_HOLDOUT`；`opening_book_prefix` ← 它自己点名的 `prereg/opening_book_retirement_gate.json` 的 `status: DRAFT`；`e6_opp` ← `docs/history/foundation.md` 的 E6 行原话 `ablation closed`（该档案把这条的判定写在表格里，旧提取器只认 ``- **决策**：`TOKEN``` 形状）。顺带修掉表里一处不实：`e6_opp` 那行原来挂的理由其实是另一条线（MELON 压力消费者 0W/20D/0L）。**门禁没有下调**：工具依旧"引用不到原话就不写"，只是额外承认"能在点名该卡的档案条目里逐字找到的标签" | 无（不再是待办）。复验：`python tools/card_verdict_backfill.py --check` 与 `pytest -q tests/t0_contract/test_prereg_status_writeback.py` |

## 8. 已知未修（不阻断，但别让它重新被发现）

`tools/oss_anchor_triage.py:285` 饱和判据写错；`fastsim_gate.py:183` 无条件 `return 0`；
`fastsim_g2_screen.py:37` 用 z 分位当 t；提交的 `tools/fastsim/rollout.exe` 无哈希钉与等价性测试；
`main.py:196` `read_text()` 未带 encoding；`main.py:250-257` 磁带加载失败会静默 720 回合 PASS 且每回合重试；
仓库**没有任何 CI**；`tools/` 的人口现查 `git ls-files tools/ | wc -l`，"哪些仪器只在分支上"现查
`docs/CLOSED_AXES.md` §八（那份清单由 `tools/handover_pointer_check.py` 逐条核过，每条都注了可取到它的分支名）；
`recorded_episode_ledger.py` 本轮已合进 main，`market_absorption_census.py` 与 `closed_channel_check.py` 仍在分支上。
**留一处未修**：`tools/idle_feed_census.py:41`、`tools/terminal_exit_solver.py:37`、`tools/town_drain_price_census.py:63`
在**模块作用域**调用 `sell_price_calibration.load_engine_module()` ⇒ 该函数一旦解析不到 pin 引擎，`pytest` 收集就整体死掉
（不是某个测试失败）。本轮已把两处成因收掉：pin 现在**先按当前解释器实际安装的模块**解析（原来只有两条硬编码路径，
其中一条猜的是 `<父目录>/kaggriculture/.venv`，在第二个检出／工作树里必然落空），并把 `SystemExit` 换成 `RuntimeError`。
三个 import 期调用点本身仍未改。
另两处本轮查到但没修的：根目录 `sub.tar.gz` 与 `dist/sub-oss-0909-isolated-56146840.tar.gz` 同哈希
（`3a728681…`），可这个哈希不在任何被跟踪文件里（`ART-OSS-0909-ISOLATED` 行缺 `package_sha256`）
⇒ 按现有登记它过不了 `submission_guard` 的哈希核对；以及 `tools/oss_ladder.py` 不传 `--seed-band` 时
会静默使用它自己那份历史带（那份带在缓存里约 7,900 行）。后半句已在 2026-09-29 改掉一半：带次若被这样默认掉，
`check_seed_band_free.py` 现在会把缓存里的行数出来并判 `SEEDS_ALREADY_PLAYED`（前提是 `KAG_OSS_LADDER_ROOT`
指向那个检出，§6），但**`oss_ladder.py` 自己仍然不要求显式带次**，所以默认带这件事仍归下一次修。
**归档正文断档是制度选择不是丢记录**：`docs/EXPERIMENT_HISTORY.md` 的日期节按新在前排列，`grep -n "^### 2026-09-" docs/EXPERIMENT_HISTORY.md | head -1`
读到的是 `### 2026-09-20`，09-21 之后没有新节，`docs/history/*` 对 09-24…27 是 0 条；这两周的判定住在 `docs/RESEARCH.md` 与 `docs/CLOSED_AXES.md`，
逐臂产物按 §5 那条取回命令拿。Sprint regime 暂停的正是"实验历史索引"这道手续。
