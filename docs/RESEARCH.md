# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-11：生产源码仍是根 `main.py` 的 shop-router-0909。`CARD-OSS-0909-ISOLATED-ADOPT` 为 `DECIDED_ACCEPT`，挑战包 `56146840`。CLI `captured_at` **2026-09-11T03:05:27Z** publicScore **2204.4**（COMPLETE）。latest-two 为 `56146840` **2204.4** 与 `56120209` **1215.7**。公开榜 `captured_at` **2026-09-11T03:07:02Z**：`n_teams=8593`，榜首 SpaTaro **3141.8**，Hoo Woo rank **1072** / **2204.4**。禁止按分钟轮换。

`CARD-0909-OWN-SCHEDULE` 为 `DECIDED_REJECT`（仓压清仓 SELL，不是全部中期）。`CARD-0909-HIRE-FEED-TAKEOVER` 为 `DECIDED_REJECT`：机制上能把 `107615409` 步 33 的两头牛留到步 48，但屏 `4824–4831` 对 `wheat-squeeze-0909` 的 16 局现金 L **0 flip**；仍 L 上多现金不算翻盘。根包未改。Wilson `4612–4803` 未读。没有下一张 `PLAN_READY` 卡：保住牛没有把雇工缺口改成现金胜局，不得把本卡扩成开局买麦或 Hiro Nomo overlay。

**给其它 agent 的停点：** 开源普查、`OPEN_SOURCE_COMPARISON.md` 热门本核验、`tape_ood` 新卡、许可证审查都不是下一步。未预注册不得实现。

种子 `3982–4205`、`4206–4397`、`4400–4411`、`4412–4603`、`4604–4611`、`4824–4831` 不重用。Wilson `4612–4803` 仍未读。空闲货架 `4816–4823` 不能当晋级样本。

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
| `CARD-0909-OWN-SCHEDULE` | `PRODUCTION_CANDIDATE` | `DECIDED_REJECT` |
| `CARD-0909-HIRE-FEED-TAKEOVER` | `PRODUCTION_CANDIDATE` | `DECIDED_REJECT` |

`STOP_AND_REPORT`（行为线）：买 32 / 留 5 相对买 30 未能在 Tschinkel + shop-router-0909 上过门。
对照仍为源码买 30。不得把买 32 / 留 5 写入生产。开局买麦邻域关闭。

竞技场完成了生产 King 的货架筛查。商店动作表路线在本样本上明显压过 King，Tschinkel
原版及同指纹行被 King 小幅击败；自己的买 32、买 16 夹具也能击败 King，因此不能把
“打赢 King”当族外晋级门。完整结果与身份补充见 `src/agent/experiments/results/king_shelf_arena/`。
`UNVERIFIED` 行仍只作对手；结果里的许可证审查名单不是采用许可，本卡不开展许可证审查。

`CARD-OSS-0909-ISOLATED-ADOPT` 已过闭环门、替换根包，并以上传 `56146840` 进入公开窗。`CARD-0909-OWN-SCHEDULE` 与 `CARD-0909-HIRE-FEED-TAKEOVER` 均为 `DECIDED_REJECT`。当前没有 `PLAN_READY` 卡。公开 13 盘库被多份 notebook 共用，但同盘库不是同策略。没有找到能重建整季盘库的完整搜索流程。C++ 现在不是优先项。开源 `actions.json` 不是训练集。不重用 `3982–4603`、`4604–4611`、`4824–4831`。Wilson `4612–4803` 未读。

开源核血缘在 `replay_catalog/references/oss-families.json`，不是研究卡。2026-09-10 已追加 13 盘家族 `tape-shoprouter-first2shops144-plan648-13`，与 4 盘 shopforge 分行。现榜走路普查见
`top-tape-census-*.json`，引用须带 `captured_at`，禁止把名次写进本节当当前状态。
固定 seeds 0–7 是整理回归探针，不是未见样本，不用于 Wilson 推断或策略选择。

## 3. 关键实现与证据边界

King 依据商店阶段选择预存动作序列，再用公开状态特征选择市场订单。它不是统一最优规划器。
公开 notebook 的作者胜率不是公开 BT，也不是本卡指标。可加载 `main.py` 的身份探针是
seed 0 对 PASS 的动作指纹（字段 `g0_pass_digest`）。配对门禁为逐局现金 W/D/L（`>` / `=` / `<`，
无 margin 阈值），再按 seed 取均值。族外面板再把候选与对照的 seed 得分做成 1/0.5/0 配对：
配对平局表示「该 seed 上两边对对手的得分相同」，不是两局现金打平。
历史 `STRICTLY_BETTER` 仍按当时口径阅读。

## 4. 当前研究卡片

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
- **下一卡**：无。`CARD-0909-HIRE-FEED-TAKEOVER` 已 `DECIDED_REJECT`。禁止按分钟轮换。

### CARD-0909-OWN-SCHEDULE

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`；**状态**：`DECIDED_REJECT`。
- **Problem**：`POLICY-01`、`EVAL-01`。
- **假设**：未用种子 `4604–4611` 上，生产 0909 仍会对 Tschinkel / seven-turn / Market-Smart / shop-router-0908 输掉若干现金局；其中一部分败局有最后一天未采、满仓背包、未成交 SELL 或终局执行 no-op。保留 0909 前段、离线生成自己的终局采收/运输/清仓后缀，能把至少一局败局翻成胜局。若有败局但无终局症状，同一张卡改做中期资产与劳动。若点名考官和剩余可加载货架都没有现金败局，终局与中期都停。空闲货架互打不能晋级。
- **唯一变化**：自研终局后缀；终局否决后才武装中期生成器。不抄 overlay，不开展许可证审查，不调开局买麦，不做 C++。
- **生成器（已命名，Stage 0 通过前不跑搜索）**：`own_terminal_harvest_haul_liquidate`：目标是引擎终局现金，采用仍看逐局 W/D/L；从步 696 合法观测做离线引擎贪心可行 HARVEST→归仓→SELL，不是 Market-Smart 的 256 次在线模拟。`own_midgame_asset_labor`：只在终局否决或 Stage 2 只在已胜局多现金时武装；接不上可执行衔接则停，不扩工厂。
- **Stage 0**：8 种子 × 双座位 × 四考官，先快速 W/D/L，再只对败局做终局分层。继续终局当且仅当存在现金 L 且至少一局 L 有 `last_day_symptom`。仓里剩货本身不是症状。点名考官打满零败则同一种子扫剩余可加载货架；仍零败则 `DECIDED_REJECT`。
- **Stage 2 门禁**（有候选才锁 Wilson `4612–4803`）：对冻结 0909 直接 H2H 要 `STRICTLY_BETTER`；双方打 Tschinkel 不是 `WORSE`；双方打 Stage 0 败局家族（否则 seven-turn）为 `STRICTLY_BETTER`。只在已胜局多现金 → 停终局。
- **划分**：屏 `4604–4611`；train `4612–4675`；validation `4676–4739`；holdout `4740–4803`。空闲货架 `4816–4823` 不是晋级样本。seed 0 vs PASS 只做身份。
- **指标**：闭环仍用逐局现金 W/D/L、seed 均值、Wilson n = seed 数。未发明新阈值。`last_day_symptom` 只诊断。
- **预算**：屏 64 局快打 + 败局回放；货架余量可选；Stage 2 仅在有候选时 train 640 局。JSONL 断点。无在线搜索。
- **停止**：考官加载失败 `BLOCKED`；屏零可翻败局 `DECIDED_REJECT`；生成器翻不了屏上的 L 则否决该生成器；Stage 2 失败保持生产 0909。
- **未授权**：把 UNVERIFIED overlay 拷进生产；把开源磁带当训练集；把空闲货架胜率当 `STRICTLY_BETTER`；未预注册就读 holdout。
- **证据**：预注册 `src/agent/experiments/prereg/own_0909_schedule.json`；面板 `tools/own_schedule_panel.py`；结项 `src/agent/experiments/results/own_0909_schedule/decision.json`。Stage 0 屏 `CONTINUE_TERMINAL`：Tschinkel / 0908 16–0，seven-turn / Market-Smart 0–16（+5 / +7）。Stage 1：712–717 只加 SELL 为 0 flip、与 0909 同现金；696 贪心 HARVEST/haul 0–32 且现金更差（seed 4604：140985 vs 0909 的 142220）。中期实现是仓压≥90 后**整表替换为清仓 SELL**，不是资产/劳动日程；`stage1_midgame.json` 为 **32** 局 0–32，seed 4604 对 seven-turn 124109 vs 0909 的 142220。`decision.json` 曾误写 3 局 / early-stop；`continue_midgame=true` 是终局否决模板残留。根包未改。Wilson `4612–4803` 未读，已改挂新卡。公开局 125 公开 **84W/10D/31L**。不是配对门。
- **下一卡**：无。hire-feed 已否决；不得在 own-schedule 分支执行。

`CARD-OFFLINE-TAPE-FACTORY` 的 `DRAFT` 已吸收进 OWN-SCHEDULE，不再作为可执行卡片。

### CARD-0909-HIRE-FEED-TAKEOVER

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`；**状态**：`DECIDED_REJECT`。
- **Problem**：`SCHED-01`、`POLICY-01`、`EVAL-01`。
- **假设**：生产 0909 在雇工失败后仍播放依赖这些工人的日程。若当时观测满足：实际缺工、已有牛当天再未喂就会逃走、农夫有合法短喂养路径（含站在未喂牛格上 `PASS`）、仓内或背包有麦，则由农夫执行短 `PICKUP`/`FEED` 再接回 0909，能把这些牛留到次日。未用种子上，这能翻至少一局对「制造早期雇工缺口」的可执行考官的现金败局。冻结回放 `107615409` 只做机制验证，不能冒充 vasujain7 程序，也不能用保住牛声称追回 110501。
- **唯一变化**：农夫紧急喂养接管。不改开局买麦，不抄小麦 overlay，不改雇工价格，不改 `SHOP_PLANS`，不抄 Market-Smart，不抠最后一天。
- **发现（catalog `2026-09-11T03:18:46Z`，raw `episode-107615409-replay.json`）**：终局 57554 vs 168055。步 24 现金 0；步 25 三次 `HIRE` 失败，对手雇到 3 人；步 33 农夫在 `(4,4)` 未喂牛格上 `PLACE FERTILIZER`，仓内 2 麦、背包空；步 34–47 连续 `PASS`；步 48 两头牛逃走、对手两头牛在。plan 0 在步 144，当时已 2 vs 6 只动物。公开 31 负里动物峰值我方落后 ≥3 的只有 2 局（本局与 `Benjamin H Pepper`）。Hiro Nomo 不是本卡。
- **Stage 0**：公开败局扫描该触发；从步 33 做合法农夫喂养，oracle 是步 48 牛还在；屏 `4824–4831` 对 Tschinkel / seven-turn / `wheat-squeeze-0909`（用本局观察到的步 1 小麦单做考官，不是生产）。机制检查失败则 `DECIDED_REJECT`。
- **Stage 2 门禁**（有候选才读 Wilson `4612–4803`）：对冻结 0909 直接 H2H 为 `not_WORSE`（稀有触发，大量平局是预期，不要求 `STRICTLY_BETTER`）；双方打 Tschinkel 不是 `WORSE`；双方打 `wheat-squeeze-0909` 为 `STRICTLY_BETTER`。只在已胜局多现金 → 否决。
- **划分**：屏 `4824–4831`；train `4612–4675`；validation `4676–4739`；holdout `4740–4803`。不重用 `4604–4611`。空闲货架 `4816–4823` 不是晋级样本。
- **指标**：机制看次日动物还在；闭环仍用逐局现金 W/D/L。公开回放 open-loop 不能晋级。
- **预算**：一局机制 rollout + 屏 48 局；有候选才 train 640 局。无在线搜索。
- **停止 / 决策**：机制通过（步 48 两头牛仍在，`consecutive_unfed=0`）。屏 48 局：Tschinkel 16–0，seven-turn 0–16，wheat-squeeze 0–16。Stage 1 对 hire-hole 考官 16 局仍全 L、**0 flip**；seed 4824 现金 75149→103784 仍败，不算翻盘。Wilson 未读。**DECIDED_REJECT**，保持生产 0909。
- **证据**：预注册 `src/agent/experiments/prereg/own_0909_hire_feed_takeover.json`；机制 `src/agent/experiments/results/own_0909_hire_feed/mechanism.json`；屏/Stage1/结项同目录 `screen.json` / `stage1.json` / `decision.json`；发现记录 `src/agent/experiments/results/own_0909_schedule/episode_107615409_opening.json`。
- **分支**：`exp/win/0909-hire-feed-takeover`，从 `origin/main` `52f63e0` 新开。
- **下一卡**：无。未预注册不得把本卡扩成开局买麦或 Hiro Nomo。

## 5. 滚动目标与计划模式

操作者要求提高吞吐：非互斥阶段写进同一张 `PRODUCTION_CANDIDATE` 的预注册门，阶段之间不另开诊断卡、不另做许可证审查、不等用户确认。晋级规则不变。抄更新的公开 notebook 不是研究阶段。C++ 与纯 RL 仍降优先。
0909 CLI `2026-09-11T03:05:27Z` publicScore **2204.4**。`CARD-0909-OWN-SCHEDULE` 与 `CARD-0909-HIRE-FEED-TAKEOVER` 均已否决。当前没有 `PLAN_READY` 卡。其它 agent 不要从 `OPEN_SOURCE_COMPARISON.md` 接活。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
