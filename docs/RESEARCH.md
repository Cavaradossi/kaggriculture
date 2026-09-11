# Kaggriculture Research Portfolio

## 1. 当前状态

2026-09-11：生产仍是根 `main.py` 的 shop-router-0909。冻结 incumbent `56146840` 必须留在 latest-two。`CARD-GURU-ISOLATED-CHALLENGER` 已上传 `56161972`（PENDING）。并行诊断均已 `DECIDED_ACCEPT_DIAGNOSTIC`：家族互打上 Guru 对 Tschinkel / aurax7 / 0909 点估计均为 8–0；Guru−0909 消融在 V231/V226/V219 上 **0 把 L→W 刀**。没有下一张 `PLAN_READY`：`STOP_AND_REPORT`。`CARD-0909-LIVESTOCK-RESTOCK` 保持 `PARKED`。不自动开第三张诊断卡。

线上 latest-two（CLI `python -m kaggle competitions submissions kaggriculture --csv`，
`captured_at` **2026-09-11T08:30:04Z**）：`56161972` Guru isolated challenger PENDING；`56146840` shop-router-0909 COMPLETE publicScore **2193.5**。`56120209` 已被挤出 latest-two。禁止按分钟轮换；禁止挤掉 `56146840`。满 2h 最早 **10:29:35Z**（北京 18:29）。
公开榜 `captured_at` **2026-09-11T03:07:02Z**：SpaTaro **3141.8**，Hoo Woo 排名 **1072** / **2204.4**，`n_teams=8593`。截止 **2026-09-30 23:59 UTC**。

种子 `3982–4603`、`4604–4611`、`4824–4831`、`4832–4839`、`4840–4843` 不重用。本卡 survey `4844–4851`。Wilson `4612–4803` 仍封印。Idle `4816–4823` 不能晋级。

兄弟分支（未合入本 `origin/main` 快照，不在本工作区重开）：`CARD-0909-OWN-SCHEDULE` 与 `CARD-0909-HIRE-FEED-TAKEOVER` 均为拒绝/停止。本卡不得续做 hire-feed 或补栏。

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
| `CARD-0909-EXAMINER-ARENA` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-GURU-ISOLATED-CHALLENGER` | `PRODUCTION_CANDIDATE` | `DECIDED_ACCEPT` |
| `CARD-FAMILY-CHAMPION-MATRIX` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-GURU-MINUS-0909` | `DIAGNOSTIC` | `DECIDED_ACCEPT_DIAGNOSTIC` |
| `CARD-0909-LIVESTOCK-RESTOCK` | `PRODUCTION_CANDIDATE` | `PARKED` |
| `CARD-OFFLINE-TAPE-FACTORY` | `FOUNDATION` | `DRAFT` |

`STOP_AND_REPORT`（行为线）：买 32 / 留 5 相对买 30 未能在 Tschinkel + shop-router-0909 上过门。
对照仍为源码买 30。不得把买 32 / 留 5 写入生产。开局买麦邻域关闭。

竞技场完成了生产 King 的货架筛查。商店动作表路线在本样本上明显压过 King，Tschinkel
原版及同指纹行被 King 小幅击败；自己的买 32、买 16 夹具也能击败 King，因此不能把
“打赢 King”当族外晋级门。完整结果与身份补充见 `src/agent/experiments/results/king_shelf_arena/`。
`UNVERIFIED` 行仍只作对手；结果里的许可证审查名单不是采用许可，本卡不开展许可证审查。

`CARD-OSS-0909-ISOLATED-ADOPT` 已过闭环门、替换根包，并以上传 `56146840` 进入公开窗。`CARD-0909-EXAMINER-ARENA` 在未见种子 `4832–4839` 上把 Guru 从 0909 别名拆出：0909 对 Guru 为 0–8、中位现金差 −3750。公开 13 盘库被多份 notebook 共用，但同盘库不是同策略。Guru 属于 `tape-shoprouter-first2shops144-plan648-13` 的 `economic` overlay，**不是** 0909 马甲。操作者授权把隔离 Guru 当作第二槽 challenger：短烟测过了就打包，不把许可证审查或 EVAL-01 长门当开工许可。第二级互打和 Guru−0909 消融在 challenger 上线后并行。`CARD-0909-LIVESTOCK-RESTOCK` 从主线拿掉，除非消融证明那一刀能 L→W。`CARD-OFFLINE-TAPE-FACTORY` 仍为 `DRAFT`。开源 `actions.json` 不是训练集。根 `main.py` 在本卡保持 0909。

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
- **下一卡**：上传已完成。当前执行卡是 `CARD-GURU-ISOLATED-CHALLENGER`。禁止按分钟轮换。

### CARD-0909-EXAMINER-ARENA

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`EVAL-01`（给下一张生产卡提供独立家族考官座次，不是实力总榜）。
- **假设**：未见种子上，生产 0909 对每个独立家族一份 IsolatedFileAgent（外加 Guru 作为独立 13 盘 economic overlay，而不是 0909 马甲）能给出 W/D/L 考官顺序。**成立（诊断交付）。**
- **唯一变化**：离线 harness 在 `exp/win/0909-examiner-arena`。根 `main.py` 冻结。
- **划分**：survey **`4832–4839`**（8 seed × 双座位，96 局，0 crash）。
- **结果（0909 视角 seed 聚类）**：Guru 0W/0D/8L，中位现金差 **−3750**。seven-turn / Market-Smart 0–8，中位 −5 / −7（全部 `|gap|<100`）。King / aurax7 / Tschinkel 均为 8W/0D/0L。Guru seed 0 vs PASS digest `e5528af1…` ≠ 0909 `f86af8b5…`。
- **停止 / 决策**：`DECIDED_ACCEPT_DIAGNOSTIC`。证据在 `exp/win/0909-examiner-arena` 的 `src/agent/experiments/results/own_0909_examiner_arena/`。本分支不重跑该 survey。
- **下一卡**：`CARD-GURU-ISOLATED-CHALLENGER`。补栏不自动升 `PLAN_READY`。

### CARD-GURU-ISOLATED-CHALLENGER

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`（已上传 `56161972`）；**状态**：`DECIDED_ACCEPT`。
- **Problem**：`EVAL-01`。
- **假设**：隔离拷贝 Guru 在未见短烟测上仍能赢生产 0909，且对 Tschinkel 不是明显更弱。过了就占第二个 latest-two 槽。许可证审查、64+64+64、家族冠军全矩阵不是本卡门。**成立（短烟测）。**
- **唯一变化**：challenger 包 = gitignored extract 的 `main.py` + `actions.json`。根生产仍是 0909。incumbent `56146840` 留槽；挤 `56120209`。
- **对照**：根 `main.py` IsolatedFileAgent。
- **划分**：smoke **`4840–4843`**（4 seed × 双座位 × 0909 + Tschinkel = 16 局）。不重用 `3982–4839`。不读 Wilson `4612–4803`。
- **结果**：seeds `4840–4843` 双座位 16 局，0 crash。对生产 0909 **4W/0D/0L**，中位 mean margin +3079 / +4461 / +2072 / +6142.5。对 Tschinkel **4W/0D/0L**。`package.py --from-dir` `PACKAGE OK`，canonical v3 `439f033b…`，Kaggle 选中 `agent/2`。`submission_guard` `allowed: true`。
- **门**：extract 哈希钉死；digest ≠ 0909；0 crash；对 0909 seed 得分 `> 0.5`；对 Tschinkel seed 得分 `>= 0.5`；`package.py --from-dir`；`submission_guard` challenger。点估计，不用 Wilson `STRICTLY_BETTER` 当短烟测门。全部过。
- **未授权**：改根 `main.py`；挤 `56146840`；按分钟轮换；把许可证审查当门；把补栏当本卡实现。
- **证据**：`src/agent/experiments/prereg/guru_isolated_challenger.json`；结果 `src/agent/experiments/results/guru_isolated_challenger/`。
- **下一卡**：并行诊断已结束。组合决策见 §5 `STOP_AND_REPORT`。

### CARD-FAMILY-CHAMPION-MATRIX

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`EVAL-01`（家族冠军座次，不是以 0909 为本体的排名）。
- **假设**：未见种子上，IsolatedFileAgent 家族代表循环赛能回答 Guru 是否只克 0909，还是对其他家族冠军也站得住。**成立（诊断）：Guru 不是只克 0909。**
- **家族代表**：Guru / Tschinkel / aurax7 / 0909 对照座。King 跳过。同指纹不另开家族。
- **唯一变化**：离线循环赛 `tools/family_champion_matrix.py`。根包未改。不上传。
- **划分**：survey **`4844–4851`**，96 局，0 crash。`captured_at` **2026-09-11T09:08:55Z**。
- **6 对表（seed W/D/L，点估计；Wilson 只描述，n=8）**：
  - Guru vs Tschinkel **8–0**，中位差 +6528，`still_ahead`，Wilson `[0.676, 1.0]`
  - Guru vs aurax7 **8–0**，中位差 +6089.5，`still_ahead`
  - Guru vs 0909 **8–0**，中位差 +3915，`still_ahead`
  - aurax7 vs Tschinkel **8–0**，中位差 +5530
  - 0909 vs Tschinkel **8–0**，中位差 +5721
  - aurax7 vs 0909 **0–8**，中位差 −4479，aurax7 `collapse`
- **停止 / 决策**：`DECIDED_ACCEPT_DIAGNOSTIC`。不授权再上传、不采用 aurax7、不用 `STRICTLY_BETTER`。
- **证据**：`exp/win/family-champion-matrix` 的 `src/agent/experiments/results/family_champion_matrix/`。

### CARD-GURU-MINUS-0909

- **class**：`DIAGNOSTIC`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DECIDED_ACCEPT_DIAGNOSTIC`。
- **Problem**：`EVAL-01` / `POLICY-01`。
- **假设**：对 0909 的缺口来自 V231 / V226 / V219。**不成立（在已测三层上 0 把 L→W 刀）。**
- **划分**：机制面板 **`4832–4839`** 复用，不是新 Wilson。64 局 vs 0909 + 16 局可选 minus_v231 vs Tschinkel，0 crash。`captured_at` **2026-09-11T09:07:25Z**。
- **结果**：full / minus_v231 / minus_v226 / minus_v219 对 0909 均为 **8–0**。完整 Guru 8 个 seed 均赢，剥层后仍赢，故 **knife=null**。V219 旗标与 full 的 seed 差额相同；minus_v226 与 minus_v231 的差额相同（本面板上 V226 无额外 W/D/L 作用）。V231 在 4837/4839 加大领先但未改变胜负。完整 Guru 对 0909 的 seed 均差中位 **3749.5**，与考官 −3750 同量级。minus_v231 对 Tschinkel 仍 **8–0**。
- **L→W**：没有命名刀。V231 是替换不是补栏。`CARD-0909-LIVESTOCK-RESTOCK` 保持 `PARKED`。
- **未授权**：把 V218/V224 当本卡已测刀；拷进 `src/agent`；改根包；自动开第三张诊断卡。
- **证据**：`exp/win/guru-minus-0909` 的 `src/agent/experiments/results/guru_minus_0909/`。

### CARD-0909-LIVESTOCK-RESTOCK

- **class**：`PRODUCTION_CANDIDATE`；**submission_capable**：`yes`；**distance_to_upload**：`none`；**状态**：`PARKED`。
- **假设**：开局后牛/羊补栏能在 Guru 上 L→W。消融未证明这一刀。
- **停止**：解释刀不是 `BUY_ANIMAL` 补栏。保持 `PARKED`。无种子预留。

### CARD-OFFLINE-TAPE-FACTORY

- **class**：`FOUNDATION`；**submission_capable**：`no`；**distance_to_upload**：`none`；**状态**：`DRAFT`。
- **Problem**：`POLICY-01`（线上预算内播盘、修补与已晋级 overlay）、`EVAL-01`（自研盘的考官是 Tschinkel 与商店磁带，不能只打赢 King）。
- **假设（未钉死，缺生成器故不能升 `PLAN_READY`）**：从明确的失败机制出发，离线生成我们自己的经济计划和可执行日程（资金、库存、单位位置、雇工、未完成任务都要接得上），再按经济条件切路线，用独立对手检验新增胜利。生产 `SHOP_PLANS` 给 **15** 个含纱店有序对起了名，其余 **49** 个无纱组合共用默认 plan 0；默认不是缺失。新增路线应回答「哪类公开条件下现有安排反复造成可挽回的失败」，不是把表堆到 64。现金、空闲劳动、损耗用于诊断和搜索辅助；是否采用仍由逐局现金 W/D/L 及其跨对手稳定性决定。同一种子不保证同商店：日终杂草与商店抽取共用随机流，空地数量变了后续商店可能变，分析必须记录实际 `town.unlocked_shops`。公开 notebook 共用 13 盘库，但同盘库不是同策略，也没有公开的整季盘库搜索流程；局部规划、搜索代码和动态执行器已经公开，不能统称为「只有查表」。「复制恢复约 88% 评级」和「榜首玩家的盘最差」都不能关闭本方向。
- **OOD 合同（已落地分类器，不是生成器）**：`tools/tape_ood.py` 把三类分开。执行错位 = 提交单位动作被引擎静默 no-op。商店世界 = 实际 `unlocked_shops`（64 对闭集；15 含纱点名，49 走 plan 0，plan 0 不是 unknown）。考官 = Tschinkel / 商店磁带才算独立；vs-PASS 与 King 家族不够。族谱仍只做身份。本分类器不改生产播盘、不消耗 `4604+`、不授权上传。
- **已锁定的边界**：
  - 线上 1 秒不搜。离线录整局。修补是磁带与观测的胶水。Market-Smart 步 712 最多 256 次候选模拟不是已证明的 1s 预算，不授权抄进生产。
  - 开源 `actions.json`（含 UNVERIFIED，也不把生产 0909 磁带当模仿训练集）不得当训练集；0909 只作生产对照/考官。
  - 考官：Tschinkel + 商店磁带族。打赢 King 或族内镜像不够。
  - 本卡不做 C++ 迁移，不做夜间互打排座次，不调开局买麦，不上传。
- **缺的 `PLAN_READY` 字段（补齐前禁止实现）**：命名的离线生成器（目标函数、分叉事件集、搜索算法）；第一张卡是「能录并能回放」还是「自研盘对 0909 过闭环门」；种子块（下一未用从 `4604` 起，锁定前不写入 `do_not_reuse`）；墙钟/进程/断点预算；停止条件。
- **划分**：未分配。seed 0 vs PASS 只做身份。不重用 `3982–4603`。
- **指标**：身份用 `g0_pass_digest`；闭环仍用逐局现金 W/D/L、seed 均值、Wilson n = seed 数。未发明新阈值。
- **未授权**：在本 `DRAFT` 上写生成器、拷贝公开磁带当训练、C++、夜间互打、改根包、上传。
- **下一卡**：无。升 `PLAN_READY` 须先补生成器与预算，并从最新 fetched `origin/main` 新开 `exp/win/offline-tape-factory`。

## 5. 滚动目标与计划模式

没有下一张 `PLAN_READY` 研究卡：`STOP_AND_REPORT`。Guru 在 `4844–4851` 上对 Tschinkel / aurax7 / 0909 点估计均为 8–0，但 V231/V226/V219 都不能在 `4832–4839` 上把对 0909 的胜变成负或平，因此没有可拼接的命名刀，也不能把补栏升为生产卡。禁止自动再开一张诊断卡去剥 V218/V224。incumbent `56146840` 与 challenger `56161972` 留在 latest-two；禁止按分钟轮换。许可证审查与 EVAL-01 64+64+64 仍不是上传前置。`CARD-0909-LIVESTOCK-RESTOCK` 为 `PARKED`。`CARD-OFFLINE-TAPE-FACTORY` 仍为 `DRAFT`。买 32 / 留 5 与开局买麦邻域关闭。两文件互打必须用 IsolatedFileAgent。

## 6. 维护规则

当前状态仅在本文维护；实现合同在 BLUEPRINT；验收在 TESTING；上传事实在 SUBMISSIONS。
每个外部观察必须带采集时间与来源。本次 CLI 成绩快照见 §1。
