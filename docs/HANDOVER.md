# Kaggriculture 冲刺交接文档

> **owner**：本文件（`docs/HANDOVER.md`），单一职责＝"新会话/新人接手时的唯一入口"。
> **更新触发**：每次实际上传、每次切主检出分支、每次仓库结构治理。
> **生命周期**：仅在冲刺期（2026-09-26 → 2026-09-30 截止）有效；终评提交完成后并入
> `docs/EXPERIMENT_HISTORY.md` 并删除本文件。
> **退役条件**：比赛结束且最终两个提交已记账。
> 建立依据：用户 2026-09-26 明确要求"以上任务全部服务于后续交接"。
> 本文件不替代 `AGENTS.md`（契约）、`docs/RESEARCH.md`（研究状态）、`docs/SUBMISSIONS.md`（上传台账）。

---

## 2026-09-27 15:3x 增量（新到公开件：试探面板 360 局，判定"无新最强"）

按操作者要求"先跑几场对三档考官、内部互打、严格去重"。登记：**本会话消耗种子带
`260927000-260927003`（7 对象 21 边，168 局）与 `260927004-260927019`（4 对象 6 边，192 局）**，
跑前均由 `tools/check_seed_band_free.py --strict` 判 FREE；两批均 0 error 0 illegal。
产物在 gitignored `.research/probe_20260927_oss_sprint/`（探针级，不当证据引用）。门槛照 `AGENTS.md`：
**|中位| > 500 金币 且 > 2×SE**；资助线 2,000/簇。

**入库与去重（24 份抓取 → 7 份可加载 agent → 只有 4 个字节身份 → 3 个行为身份）**：

| 字节身份 | 上架标签 | 去重判决 |
|---|---|---|
| `127ed3e62988` | `abhinav0370/cha22-agent` ＋ `guruprasaathas111/master-engine-v3` ＋ `flexonafft/multi-route-farming-agent` | **三个名字一份代码**；09-26 已入库 |
| `1cb28df50353` | `kunaldesale2408/2026-v1` ＋ `evgendvorkin/version-31` | 昨夜已判负 |
| `6ab076b92773` | `syedtahahassan/kaggriculture-hack` | 字节与上一行差 2 B，**逐簇差值恒为 0 ⇒ 行为等同**（四层去重的第 3 层） |
| `701c0157cb5f` | `haideptry/the-2965-master-hybrid-engine` | `UPDATED_VERSION_OF_SHIPPED`＝在槽 `56506987` 作者的新版 |

**逐边结果（合并两带次；正数＝左胜，金币/簇）**：
`1cb28df50353`/`6ab076b92773` 对 v45 −7,972、对 v53 −4,352、对 pipe18 −5,994、对 `127ed3e62988` −4,666 **全部过门判负**；
`127ed3e62988` 对 v45 **＋7,012**、对两弱件 ＋4,666 过门，对 v53 ＋162、对 pipe18 ＋269 **未分辨**；
`701c0157cb5f` 对 v45 ＋8,798、对 v53 ＋1,214（过门未到资助线），对 pipe18 ＋758（14/20 同向，se 579）**未分辨**，
**对我们在槽的那一版 `661d35ff8512` 只有 −216（7/16 同向）＝未分辨**。
`nb1 80b97ae30c0f` 对 pipe18 ＋176（se 171）、`nb2` 对 `nb1` −4 ⇒ **这一整片全在 500 金币分辨率之下**。

**判定**：`无新最强`——没有任何新到件对我们在槽档位跑出过门胜边；唯一值得看的血缘（2965 新版）与槽内版本
统计上同一。**不进入打包/上传**。内部最强＝`127ed3e62988`，但它不高于 v53/pipe18。

**顺带抓到的三处仪器缺陷（都影响"严格去重"）**：
① `open_source_lineage_ingest.py` 的新旧判别**不扫已量过的载荷库** `.research/oss_reproduce_20260921/payloads/`，
导致 `1cb28df50353`（昨夜已判负）与 `6ab076b92773` 今天都被报 `NEW_BYTES_NOT_PREVIOUSLY_HELD`；
② `oss_ladder.py report` **把一个覆盖完整的节点整片丢掉**（`6ab076b92773` 有全部 48 个 in-band 缓存文件，
报告却只给 6 节点/15 边并写 `pairs_attempted: 15`，`pairs_dropped_every_game_failed` 还是 0）⇒ 静默缩面板；
③ `allpairs --only` 在 `registry` 刷新前直接拒绝新载荷（"unknown method names"），流程上必须先 `oss_ladder.py registry`。


## 2026-09-27 14:3x 增量（`56575557` 对手档位实测 ＋ 撤回两句）

**撤回**：本节 §1.2/§1.3 与本轮会话初稿里"BT 高分≠高胜率，所以败局对手是高分队这件事解释不了低分"一类的
因果说法**没有依据**——`COMPETITION_OVERVIEW §3.2/§3.4` 明写 rating 初值、更新系数、`mu/sigma` 口径都不公开，
不能从实时分数反推 BT 参数。涉及打分的句子只允许写观测。

**实测**（44 局计分局，对手分数取 09-27T06:30:32Z 全榜下载 `competitions leaderboard -d`，10,063 行）：

| 第几局 | 对手 | 该队现榜分/名次 | 现金差 |
|---|---|---|---:|
| 1 | Rairo Mukamuri | 2341.9 / 523 | −2,363 |
| 15 | **Vadim Vasilenko** | **2994.0 / 名 3** | −22,026 |
| 34 | elmo | 2754.9 / 37 | −27,291 |
| 38 | 我小栗帽要娶藤正进行曲💍 | 1854.3 / 1750 | −51,548 |

40 场胜局对手榜分**中位 1201**（min 358 / max 2152）。分档：对手 <1300 → 31/31 胜；1300–1800 → 7/7 胜；
>1800 → 2 胜 4 负。**四场败局全部来自名次 3–1750 的队。**
⇒ 这支包的 0.909 终身胜率**几乎全部来自一个异常弱的池**（池中位分 1227，历史各包是 1591–2029）；
它对 ≥1800 档是 2/6。复算工具 `.scratch/tier_join.py`（一次性，36 份 catalog 全跑）。
**同一把尺横比 ourselves**（局数｜池中位分｜pooled｜对手≥1900 档 n:胜率｜现榜分）：
`56207467` 30｜1804｜.917｜13:.88｜1895.7 ＋ `56401279`(v53) 116｜1735｜.832｜51:.74｜2306.6 ＋
`56246289`(v43) 38｜1825｜.855｜18:.69｜2649.1 ＋ `56266203`(v45) 99｜1931｜.702｜51:.66｜2703.5 ＋
`56445007`(pipe18) 161｜2029｜.503｜102:.43｜2533.1 ＋ **在槽 `56575557` 44｜1227｜.909｜5:.40｜1433.5**。
⇒ **在槽两支里唯一有 catalog 的那支，是全部历史包里对强队最差的一支。**
**跨时代比较本身有偏**（榜分随赛季整体收缩，V46 曾三天跌 540 分），所以上表只作档位量级参照，
**不构成"谁最强"的判定**；判定仍须同档同池的本地配对。

**新的空白（比之前所有断言都更该先补）**：当前替我们持有 1766.2 榜分的 `56506987` 有 **400 局计分、5.14 局/时**，
`56506970` 有 292 局，**两支都从未编目**（`replay_catalog/submissions/` 里没有它们的行）。
⇒ 在决定"截止时留哪两支"之前，这两份 catalog 是唯一能改变判断的缺失证据。

---

## 2026-09-27 14:0x 增量（版本治理第二轮 ＋ 就地更正）

本节由第二轮治理会话写。**下面 §0/§1/§2/§3/§5 中标 ⚠ 的句子已在错误对象上测过**（前一轮的测量发生在
`transplant/20260924-ledger` 那个陈旧检出上，不是 main），已就地更正，保留原判断痕迹以便追责。

- **主检出已在 main**：`D:\project\kaggriculture` ＝ `main` @ `18646bd`，与 `origin/main` **0 ahead / 0 behind**，
  跟踪文件零改动（本轮有 8 个文件被有意改动未提交，见下条）。⇒ §0 第 2 条与 §2.1 的表格作废。
- **本轮 8 个未提交文件**（等复核后由人 commit）：`.gitattributes`（`actions.json`/`LICENSE.txt` 钉 `text=crlf`，
  自证重建包 canonical v3 仍是 `f63d529e0949…` 逐位不变）、`tools/replay_catalog.py`（audit 不再对空清单／不存在的
  raw 根报 OK）、`tools/winrate_gate.py`（`--allow-inconclusive` 不再赦 WORSE；取消落在已消耗带 `0-45` 的默认种子；
  对手路径 abspath）、`tools/smoke720.py`（四条裸 `assert` 改显式检查＋非零退出，`python -O` 不再让门禁消失）、
  `tools/run_episode.py`（入口改用平台自己的 `get_last_callable`，不再按名字取）、`tools/package.py`（仅 docstring：
  说清 `verify_params` 属 legacy，生产路径的等价检查是 `missing_production_members`＋`check_packaged_agent`）、
  `docs/BLUEPRINT.md`（新增 §4.1 工具地基与上手清单）、`AGENTS.md`（§Repository map 指向 §4.1 ＋ 新增
  "Time-scoped relaxation"，让 §2.5 的冲刺精简在 bootstrap 里可见）。
- **版本治理**：删 5 个死工作树 ＋ 1 个 `.codex` detached 残留（删前把各自 `.research` 复制进抢救区）；
  `_kag_archive_20260926` 实测 **18.5 GB**（本文件 §3.1/§3.2 写的"约 10.4 GB"少报 8.1 GB，因为清点用了
  `git status --porcelain -uall`，看不见 gitignored 的 raw）已整体删除，删前救出 16 个唯一小文件（88 KB）。
  剩 **9 个在用工作树**，其中 4 支在治理期间仍在提交 ⇒ 统一到单一地址要等它们落 main，
  复核 `git rev-list --count main..<branch>` 为 0。D: 空闲 63.4 → 81.4 GB。
- **⚠ 更正 §5.2.5**：`tools/check_seed_band_free.py`、`replay_catalog/external-evidence.json` **在 main 上都在**；
  seed registry 的实际路径是 `src/agent/experiments/prereg/seed_registry.json`（不是 `replay_catalog/` 下）。
  真只在分支、main 上没有的是 `tools/live_slot_strength_panel.py` 与 `tools/release_candidate_sheet.py`
  （main 共 313 个工具脚本，另有 59 个只在未合并分支上）。⇒ "seed 带防冲突与 provenance 门禁没有执行面"
  这句不成立；门禁有执行面，只是**没人自动跑**（无 CI）。
- **⚠ 更正 §5.2.4 后半**：`56506970`/`56506987`/`56575557` 现已各有 `docs/SUBMISSIONS.md` 行、
  `submission_artifacts.json` 行（含 `package_sha256`）和 `sub/` tag ⇒ §7 第 4 条已完成。
  **但 `restore_eligible` 32 行全为 false、`current_incumbent_artifact_id` 仍为 null ⇒ `submission_guard`
  现在拒绝一切 restore**，也就是说"截止时刻把某支已上传过的包放回槽里"这条动作目前**不可执行**。
- **本轮新发现的仓库内死物**：根目录 `_block.py`（已跟踪，7 个函数逐字复制 `tools/oss_ladder.py` 的
  `coverage_flags`/`resolution_floor` 等，零引用，调用即抛）与 `run_stage2.sh`（已跟踪，它点名的
  `tools/run_stage2.py`/`stage2_verify.py`/`param_search.py` 三个都不存在）。两者删除各一行命令。
- **4 个测试红，且都与本轮改动无关**（跑过 pristine-main 对照臂）：`test_provenance_gate` ← 13 个
  **从未提交**的 `replay_catalog/references/oss-ladder-*`、`top-live-*` 未登记（其中 9 个三字段完备，
  `docs/RESEARCH.md §4.3/§4.5` 正在引用它们 ⇒ fresh clone 上引用链断裂）；`test_artifact_recoverability`
  ← `dist/sub-ship-main-production.tar.gz`（mtime 09-01）与 registry 记录不符，而 `dist/` 被 ignore
  ⇒ 在别人机器上这测试**静默全绿**；`test_prereg_card_verdict_coverage` ×2 ← 这个测试文件本身
  连同 `tools/card_verdict_backfill.py`、`tools/deploy_latency_curve.py`、`tools/render_oss_lineage_graph.py`
  是堆在 main 工作副本里**未跟踪**的。

---

## 2026-09-27 06:xx 增量（WorkBuddy 接替兄弟会话）

- **版本治理已推进**：① 12 个本地-only 分支全部 push 到 origin（含抢救 `.codex` 悬空链
  `109e59a` → `exp/win/module-portability`，原不在任何分支）；② `origin/main` 快进
  **8785e1c → ad743ba**（落地 `integrate/win/20260927-ledger-and-fixes`，仅 docs/台账/provenance
  修复，不碰 `main.py`/`src/agent`/生产件）。origin 分支数 162→174。
- **已删**：`memory/OPERATIONS.md`（内容早并入 `MEMORY.md`）、2 个 `*.bak-2026092*`、5 个重复
  ladder 脚本（`_ladder3/3b/3c`、`_promo2`、`_inslot_round_robin`）。
- **仍未做**：P0-1 冲突（`oss-lineage-dag.json`）、§4.3 的 P0/P1 修复、`56506970/56506987/56575557`
  三个 `sub/` tag、`premium-glut-cliff` 与 `live-slot-state-refresh` 两支对 `RESEARCH.md` 卡序冲突。
- **⚠️ 本文件本身未被 git 跟踪**（`git ls-files docs/HANDOVER.md` 为空），须尽快 commit 到 main。

---

## 0. 先读这三行（最重要）

1. **我们当前在榜单上是 Rank 1786 / 10048，Score 1872.6**（`captured_at 2026-09-26T16:24:32Z`）。
   ⚠️ **这个分数不能用来判断包的强弱**。在槽的 `56575557` 显示 1403.9 只是因为它 09-26 09:23 才上传、
   当时只有 45 局样本、Bradley-Terry 评级尚在爬升；**它的逐局胜率是 90.9%（40/45）**。
   对比 09-21 的 pipe18：分数 2533.1 却只有 **48.8%** 胜率。
   **判断包强弱只看逐局 W/D/L 与现金差，不看 publicScore。**（详见 §1.2，本条是本文件最重要的一条）
2. ⚠ **已作废（09-27 14:0x 更正）**：主工作区 `D:\project\kaggriculture` 现在**就在 `main`** @ `18646bd`，
   与 `origin/main` 同步（0 ahead / 0 behind），无未解决冲突；上一条是在 `transplant/20260924-ledger`
   那个陈旧检出上测的。可以在此开新卡，但**并行会话仍占着 9 个兄弟工作树**（清单见顶部增量）。
3. 距截止 **2026-09-30 23:59 UTC ＝ 北京时间 2026-10-01 07:59**（09-27 14:03 北京时点剩 3 天 17 小时）；
   每日提交配额 5 次；**终评只取 latest-two**，其分数 = 两条的较大值。

---

## 1. 竞赛现状（必须现查，不要相信任何文档里的分数）

### 1.1 本队实时状态

| 项 | 值 | 来源 |
|---|---|---|
| TeamId / 队名 / 用户 | `16658365` / `OnlyFarms` / `hoowoo` | `replay_catalog/references/operator-identity.json` |
| 榜单 Rank / 总队数 | **1980 / 10060**（09-26 读数 1786/10048） | `kaggle competitions list -s kaggriculture --csv` 的 `userRank`，现查于 09-27 14:03 北京 |
| 榜单 Score（best-of-two） | **1760.6**（＝`max(56575557 1429.5, 56506987 1760.6)`；09-26 读数是 1872.6） | 现查于 09-27 14:03 北京，`competitions submissions --csv` |
| Leaderboard leader | `DSM` 3086.9、`Boey` 3035.6（09-26 读数 leader 是 Boey 3080.2） | `competitions leaderboard -s` 前 20 行，现查于 09-27 14:0x 北京 |
| 截止 | 2026-09-30 23:59 UTC ＝ **北京 2026-10-01 07:59** | `competitions list` 的 `deadline` 字段现查 |
| 每日提交配额 | 5（`numToday` 0、累计 69） | `competitions submission-limits kaggriculture` 现查 |
| 在槽包公开局窗口 | `56575557` 共 **70** 局计分＋1 局 validation，跨 19.88 h ⇒ **3.52 局/时**，最后一局止于 09-27T05:20Z | `tools/sync_submission_replays.py 56575557 --list-only` 现查 |

`kaggle competitions leaderboard --csv` 这一版本不支持（只接受 `--show/--download`），
`-s` 只返回前 20 行且无翻页参数 ⇒ 自己的名次只能用 `competitions list ... --csv` 的 `userRank` 读；
仓库里**没有**读取自身名次的工具，别手写第二份。

### 1.2 latest-two 与被挤掉的包

| submission_id | 上传时间(UTC) | 内容 | publicScore | 局数 | **逐局胜率** | 状态 |
|---|---|---|---:|---:|---:|---|
| **56575557** | 2026-09-26 09:23 | card54 melon chassis + population late takeover，canonical `cf049678` | 1403.9 | 45→55 | **90.9%**（40/45） | 在槽（最新），**仍在爬分** |
| **56506987** | 2026-09-24 00:21 | OSS nb2 2965-hybrid 隔离挑战者 | 1872.6 | 350 | 未编目 | 在槽（次新） |
| ~~56506970~~ | 2026-09-24 00:20 | OSS nb1 shepherds-ledger | ~~1923.0~~ | — | 未编目 | **已被 56575557 挤出 latest-two** |

**榜单分 = max(1403.9, 1872.6) = 1872.6**，与榜单行完全吻合 ⇒ best-of-two 口径得到现查印证。

### ⚠️ 为什么这两个包的分数不可比（读 §1.3 之前必读）

同一时点的实测对照，`replay_catalog/submissions/*.json`：

| 包 | publicScore | 局数 | **胜率** | 我方现金均值 | 对手现金均值 | captured_at |
|---|---:|---:|---:|---:|---:|---|
| **56575557** | 1397.6 | 45 | **0.909** | 110,043 | 90,264 | 2026-09-26T12:20Z |
| 56445007 (pipe18) | 2533.1 | 169 | **0.488** | 98,125 | 96,016 | 2026-09-26T06:58Z |

**分数低 1,136 分的那个，胜率高 42 个百分点。** 三个原因：
① 局数差 3.8 倍（45 vs 169）——BT 评级需要局数才收敛；
② BT 分数取决于**匹配到的对手强度**，强池里赢球涨分慢；
③ 已知 56575557 的败局对手含 **TOP-10 选手**。
⇒ 本仓 `MEMORY.md §2` 的"**BT 高分 ≠ 高胜率**"在此得到最强印证。
**结论：⚠ 已被 09-27 14:3x 的档位实测否证。** 原文"56575557 是目前本地＋线上证据下最强的包，1403.9 是爬升期读数"
不成立：它那 0.909 里 38 场来自榜分中位 1201 的对手（历史各包的池是 1591–2029），而它对 >1800 档是 2 胜 4 负、
四场败局对手名次 3–1750（含第 15 局负于当时名 3 的 `Vadim Vasilenko` −22,026）。
**准确说法是：它的终身胜率高到 0.909 主要因为池子弱，而不是因为它强**；爬升期读数这半句仍然成立。
详见顶部 09-27 14:3x 增量的横比表。

### 1.3 最后 4 天真正要算的事（不要用 1872.6 当基准）

**先纠正一个会被误用的算术**。若现在上传 1 个包 X ⇒ latest-two 变 `{56575557, X}`，
`56506987` 被挤掉；再传第 2 个包 Y ⇒ `56575557` **出局**。
⇒ **连续两次上传会把当前最强的包挤掉**，这是本阶段最大的操作风险。

**为什么 1872.6 不是有效基准**（三条，缺一不可）：

1. 终评取 best-of-two 的**较大值**，但两个槽的读数处于**不同的生命阶段**：
   `56575557` 在**爬升期**（45→55 局，1397.6@12:20Z → 1403.9@16:24Z），
   `56506987` 已 350 局、处于**衰减期**。把爬升期读数与衰减期读数取 max，比较的是生命阶段不是实力。
2. `MEMORY.md §2`：**唯一可信比较＝同刻 cohort**。跨时点的 publicScore 相减没有因果含义。
3. 分数随竞争深化整体衰减（V46 三天跌 540 分）⇒ 09-16 的 2703.5 今天重传不会还是 2703.5。

**正确的决策口径（按此执行）**：

- **衡量候选强弱只用本地天梯的逐局 W/D/L 与配对现金差**，`publicScore` 只用于记录不用于判断。
  `56575557` 的本地基准是 **90.9% 胜率 / 我方均值 110,043 / 对手 90,264**——
  任何新候选要在本地天梯上**接近或超过这个数**才值得占槽。
- **观测而不是下结论**：持续记录两个槽的 `publicScore × 时间 × 累计局数` 三条序列，
  等 `56575557` 局数收敛（经验阈值 >150 局）后再判断它的稳定位。
- **禁区**：在没有本地天梯证据前，不要做会挤掉 `56575557` 的操作（即不要连续上传两个新包）。

历史提交（**观测值，仅作候选来源；"高分"≠"强"**，见 §1.2 对照表）：
⚠️ 下表 pipe18 分数 2533.1 但实测胜率仅 **48.8%**；`56575557` 分数 1397.6 而胜率 **90.9%**。
选候选时**先查 `replay_catalog/submissions/<id>.json` 的 `summary.win_rate`**，没有编目的先编目再说。

| submission_id | 内容 | 当时 publicScore | 观测时间 |
|---|---|---:|---|
| 56445007 | OSS pipe18 | 2533.1 | 2026-09-21 |
| 56426854 | OSS farmer-john idle seller | 2535.0 | 2026-09-21 |
| 56480046 | OSS v15 market stack（`harveyel/...`） | 2347.6 | 2026-09-23 |
| 56266203 | OSS V45 isolated | 2703.5 | 2026-09-16 |
| 56246289 | OSS V43 isolated | 2649.1 | 2026-09-15 |

### 1.4 可执行的上传决策（需要人拍板，AI 不自动上传）

沙箱阻止 AI 自动上传。命令模板（PowerShell，走 `tools/kaggle_cli.py` 封装，不要手写 `NO_PROXY`）：

```powershell
cd D:\project\kaggriculture
.\.venv\Scripts\python.exe tools\kaggle_cli.py competitions submissions -c kaggriculture
.\.venv\Scripts\python.exe tools\kaggle_cli.py competitions leaderboard kaggriculture -d -p $env:TEMP
```

---

## 2. 仓库现状（2026-09-26 核对结果）

### 2.1 分支与提交

| 项 | 值 |
|---|---|
| 主工作区 HEAD | `2fe0b5c`（分支 `transplant/20260924-ledger`） |
| `origin/main` | `ad743ba`（本会话已快进，原 `b61c934`→`8785e1c`→`ad743ba`） |
| HEAD vs origin/main | **0 ahead / 142 behind**（HEAD 是 origin/main 的祖先） |
| 12 个本地分支 | 已全部 push 到 origin（详见顶部增量） |
| 未提交改动 | **718 条**（含 staged 与 unstaged） |
| **未解决冲突** | `replay_catalog/references/oss-lineage-dag.json`（`UU`，298 处冲突标记） |
| 远端分支 | 163 个，其中 `origin/exp/win/*` 141 个 |
| tag | 146 个；`git fetch` 报 1 个冲突：`archive/win/v7-m1-onto-pipe18`（would clobber） |

**接手第一步**：决定主检出切到哪条线。**不要**在 `transplant/20260924-ledger` 上开新卡
（`AGENTS.md` 要求 `main` 是唯一事实源）。切换前先按 `.workbuddy/memory/MEMORY.md §8`
走 `git status --porcelain` 核对（沙箱 `git checkout` 只删不写）。

### 2.2 根生产入口

- `main.py`（257 行）＝ **shop-router-0909**：13 盘磁带、按前两家店选 plan、终局清算。
  标准库 only，`def agent(observation, configuration=None)` 在 248 行。
- 依赖：`actions.json`（5.5 MB，13 盘动作）+ `LICENSE.txt`。
- `src/agent/params/strategy.json` **只配置 legacy Hungarian 策略，不控制生产**。
- 线上 latest-two 是**隔离拷贝的开源包**，与 git 根 `main.py` 不是同一个 agent。

### 2.3 证据目录审计（fail-closed 结论）

`replay_catalog/references/` 共 221 个 JSON：

| 类别 | 数量 |
|---|---:|
| 三字段（`captured_at`+`source`+`kind`）完备、可引用 | **100** |
| **缺字段 ⇒ 按 `AGENTS.md` 判为不可引用** | **121** |

⇒ 任何依赖 `references/` 内部实验产物的结论，引用前必须先查这一条。
外部证据（榜单、top-tier）另遵守新鲜期规则（距截止 <14 天 ⇒ 窗口 1 天）；
**最新榜单快照在 `replay_catalog/references/leaderboard-2026-09-19.json`，已过期** ⇒
所有"与榜首差距"类论断当前不合法，写之前重采样。

---

## 3. 版本治理（已完成）

### 3.1 做了什么

- 目标：`D:\project\kaggriculture` 成为唯一工作地址。
- **删除前强制保全**：扫描 `D:\project` 下全部 90 个 Kag 相关目录，对每个目录记录
  分支 / SHA / 未提交改动清单，并把**全部未提交改动文件复制**到抢救区。

| 结果 | 值 |
|---|---|
| 扫描目录 | 90（其中 89 个为待治理目录） |
| 含未提交改动的目录 | 15 个 |
| **抢救的未提交改动文件** | **1,282 个** |
| 移入归档区目录 | 89 个（约 **10.4 GB**） |
| 清单 | `D:\project\_kag_handover_20260926\worktree_manifest.json` |

### 3.2 现在的 `D:\project` 布局

```
D:\project\
├─ kaggriculture\                     ← 唯一工作地址（保留）
├─ Kaggriculture.herd-stocking-plan\  ← 在册 worktree，另一个会话在用（保留）
├─ _kag_archive_20260926\             ← 89 个旧分支目录的归档（可释放，约 10.4 GB）
├─ _kag_handover_20260926\            ← 抢救区：manifest + 1,282 个未提交文件（必须保留）
└─ （其它非 Kag 项目：CASMI / AgriClimateRisk / IndiciumForge 等，未触碰）
```

### 3.3 事故与恢复（如实记录）

- **误伤**：`Kaggriculture.herd-stocking-plan` **不在**用户给的删除清单里（它是新开的
  `exp/win/herd-stocking-plan`），被目录名正则一起扫进归档。
- **已完整恢复**：目录已移回原位，3,012 文件，分支 `exp/win/herd-stocking-plan`、
  SHA `b61c934`、dirty=0、worktree 元数据完好 ⇒ 另一个会话可直接继续。
- **教训（已写入 `MEMORY.md`）**：治理脚本必须**白名单比对用户清单**，禁止用名称正则批量删除；
  在册 worktree 默认视为"有人在用"。

### 3.4 归档区处置（需要人确认后执行）

归档区内容**均已保全**（改动已抢救、commit 仍在主仓库对象库、分支大多在 `origin`），
确认无遗漏后可一次性释放约 10.4 GB：

```powershell
Remove-Item -LiteralPath "D:\project\_kag_archive_20260926" -Recurse -Force
```

未完成的：`D:\project\Kaggriculture.candidate-release-audit` 仍残留 45 个 `__pycache__` 文件
（归档副本完整，SHA `61e1c37`）；回收站机制对此目录报 `trash` 失败，需手动删：

```powershell
Remove-Item -LiteralPath "D:\project\Kaggriculture.candidate-release-audit" -Recurse -Force
```

---

## 4. 工具资产盘点与代码审计（已完成）

### 4.1 体量

| 层 | 文件 | 行数 |
|---|---:|---:|
| `tools/` | 286 个 `.py` | 74,218 |
| `tests/` | 180 个 `.py` | 49,769 |
| `src/agent/` | 78 个 `.py` | 160,975 |

### 4.2 判定分布（`tools/`）

| 判定 | 数量 | 说明 |
|---|---:|---|
| 核心保留 | 30 | 冲刺期地基，见 §4.4 |
| 有缺陷待修 | 14 | 含 2 个 P0 |
| 重复实现 | 31 | 被核心工具覆盖 |
| 死代码候选 | ~55 | 零引用且非历史收据 |
| 历史收据 | ~75 | **归档不要删**（docstring 记录了实验结论） |
| 边缘有用 | ~68 | 有 CLI、有单据 |

⇒ **约 60% 的 `tools/`（~170 个 / ~41,000 行）应在赛后归档**。

### 4.3 必须修的缺陷（按严重度）

**P0 — 阻断**

| # | 位置 | 问题 | 后果 |
|---|---|---|---|
| P0-1 | `replay_catalog/references/oss-lineage-dag.json` | `UU` 冲突，298 处 `<<<<<<<` 标记，**`json.load` 直接抛异常** | `build_oss_lineage_dag.py`、`render_oss_lineage_graph.py` 及依赖它的分析链全部不可用；被上层 `except` 吞掉后会产出"看似合理的空结论"。**冲刺期第一件事** |
| P0-2 | `tools/pop_search.py:69-73` | `except Exception: pass` 包住 transform 的全部异常，静默回落到 parent 动作 | 坏候选 100% 表现得和 parent 一样 ⇒ 测到的"改进为零"可能是"变换根本没跑过"。同类注入式 wrapper 需全局排查 |

**P1 — 结果不可信（不报错但数字可能错）**

| # | 位置 | 问题 |
|---|---|---|
| P1-1 | `tools/winrate_gate.py:228,238` | `IsolatedFileAgent(...)` **未传 `reload_on_reset=True`**，且全文件无 `PYTHONHASHSEED` ⇒ **决定 adopt/kill 的门本身不确定** |
| P1-2 | 约 **120** 个驱动真实对局的脚本 | 缺 `PYTHONHASHSEED` 和/或 `reload_on_reset`。**杠杆修法**：在 `tools/isolated_file_agent.py` 的 spawn 入口统一注入 `PYTHONHASHSEED=0`，并把构造默认改为 `reload_on_reset=True`（一处改覆盖全库） |
| P1-3 | `tools/audit_open_source.py:59-62,138-153`、`tools/open_source_lineage_ingest.py:68-76` | 自拼 `kaggle` 命令，**未经 `tools/kaggle_cli.py`** ⇒ 缺 `NO_PROXY`/`PYTHONIOENCODING` ⇒ **间歇性**下载失败（最坏的一类 bug：时好时坏会被当成网络问题） |
| P1-4 | `tools/observe_competition.py:102` | 用 `python -m kaggle` 绕过 `kaggle_executable()` ⇒ 在 linked worktree 里找不到 CLI |
| P1-5 | 8 个脚本硬编码 `D:\project\Kaggriculture` | `expansion_option_extraction.py:137-155` 甚至成对写了仅大小写不同的两条路径（Windows 上等价，等于把同一目录查 6 遍；换机器一半路径不存在） |
| P1-6 | `tools/reverify_survivor.py:422,437` | 两处 `except Exception: pass` 吞掉 worker 消息读取与终止失败 ⇒ 残缺 shard 被静默 merge 成"看起来完整"的验证结论 |

**P2 — 可维护性**：`conftest.py:29` 用硬编码文件名集合划 research marker（新增测试不会自动降级）；
`src/agent/policy.py:64-71` `reset_sessions` 内的 `except Exception: pass` 会放大跨局状态泄漏。
正面结论：`tools/` 全库**零** `FIXME/TODO/HACK/XXX` ——问题都藏在没有标记的地方，
建议把 `ruff` 的 `S110 (try-except-pass)` 规则接进 CI。

### 4.4 冲刺期最小工具集（12 个）

| 工具 | 干什么 |
|---|---|
| `tools/package.py` | 打包 + 产物校验，唯一能证明"上传的就是测过的那个" |
| `tools/submission_guard.py` | 上传前 fail-closed 的最后一道闸 |
| `tools/boundary_scan.py` | CI 边界扫描，提交前必须绿 |
| `tools/winrate_gate.py` | 决定 adopt/kill 的成对胜率门（**先修 P1-1**） |
| `tools/oss_ladder.py` | 天梯唯一正主 |
| `tools/kaggle_cli.py` | Kaggle CLI 唯一封装（查榜单/名额/提交全靠它） |
| `tools/isolated_file_agent.py` | 隔离执行基座（**先修 P1-2，全库杠杆点**） |
| `tools/opponent_shelf.py` | 对手货架 |
| `tools/replay_catalog.py` | 回放清单 + 可引用性审计 |
| `tools/smoke720.py` | 720 回合冒烟 |
| `tools/perf_baseline.py` | 延迟/冷启动预算 |
| `tools/top_submission_ledger.py` | 记账链，防重复占槽 |

### 4.5 重复造轮子（归档候选）

- **天梯类**：`king_shelf_arena`(423)、`out_of_family_panel`(718)、`currentgen_matrix`(100)、
  `oss_reload_h2h`(155)、`run_replay_pool`(35)、`scripted_opponent_matrix`(257) → 统一到 `oss_ladder.py`。
- **胜率门类**：`conditional_winrate_search`(461)、`conditional_winrate_fast`(215)、
  `strategy_override_gate`(145) → 统一到 `winrate_gate.py`。
- **回放画像类**：`analyze_replay`(268)、`trace_episode`(66)、`summarize_replays`(156)、
  `reference_replay_profile`(308)、`replay_seat_provenance`(425) → 统一到 `replay_io.py` + `phase_profile.py`。
- **学习式执行器族 `tape_executor_*`**：8 个文件 ~3,000 行，**全族外部引用 = 0**，
  `tape_executor_ppo.py`(725) 与 `tape_executor_shaped_ppo.py`(751) 几乎是同份代码两次复制
  ⇒ 本次审计发现的**最大单一浪费块**，建议整族归档。

---

## 5. 制度盘点与冲刺期精简（已完成）

### 5.1 现有制度（26 条，完整清单在审计报告中）

主干：研究卡 / pre-registration / 晋级门 / 四角色对照 / 三字段证据 / STALE 新鲜期 /
回放分级留存 / OSS 入库 13 步 / OSS 语义去重四层 / 边界扫描 / SUB-001 / branch-per-card /
一卡一次 commit / 里程碑上限 / 实验历史归档 / upload+tag 记账 / candidate audit /
latest-two 安全锚 / capability 三态 / seed 带登记 / 文档 ownership / SATURATED_NO_RESOLUTION。

### 5.2 制度缺陷（已确认，含证据）

1. **有实证拦截过灾难的制度只有 5 条**：晋级门（h5 惨案 `0W/0D/16L`）、
   branch-per-card+一卡一次 commit（1147 文件垃圾 commit）、SUB-001+边界扫描（720 回合全空动作却全绿）、
   OSS 语义去重（避免两槽押同一血缘）、upload/tag 记账。
   **其余 20 余条在仓库里找不到它拦截过任何真实风险的记录** —— 冲刺期属于纯成本。
2. **同一条规则重复 4–5 处且口径不一致**：「上传后观察纪律」5 处、「incumbent restore 五条件」4 处、
   「考官四角色」4 处、「SATURATED_NO_RESOLUTION」5 处；「OSS 快速上线路径」在两个文档里步数不一致。
3. **制度与实证结论直接冲突**：文档主门是稀疏 W/D/L 配对 Wilson，而实测结论说
   "正确量尺是确定性配对的 dense 现金差"（`MEMORY.md §4.2`）。
4. **制度已被违反但无人发现**：在槽的 `56506970`/`56506987` 在 `docs/SUBMISSIONS.md` 里**零记录、零 tag**
   （违反"每次上传一行 + 打 tag"）；`replay_catalog/references/` 有 121/221 文件缺三字段。
5. **文档声称存在、代码里不存在**（实测）：`tools/check_seed_band_free.py`、
   `replay_catalog/seed_registry.json`、`tools/release_candidate_sheet.py`、
   `replay_catalog/external-evidence.json` 在本检出**均不存在** ⇒ seed 带防冲突制度与
   provenance 门禁**没有执行面**。
6. `docs/OSS_LINEAGE_DAG.md`（586 行）在 `AGENTS.md` 与 `BLUEPRINT.md` 里**零登记** ⇒ 无 owner、无退役条件。

### 5.3 冲刺期只保留 7 条（已写入 `MEMORY.md §12`）

① branch-per-card + 一卡一次 commit + commit 后验父提交；
② `boundary_scan.py` + `package.py` SUB-001；
③ 晋级门 + 冻结 promotion control；
④ OSS 语义去重 + `submission_guard`；
⑤ latest-two 安全锚（任一时刻至少一槽可恢复）；
⑥ 上传即补 `SUBMISSIONS.md` 行 + `sub/` tag；
⑦ SATURATED_NO_RESOLUTION + seed 带登记。

**暂停**：pre-registration 九字段（只留"唯一变化/冻结对照/停止条件"）、实验历史九字段索引、
文档 ownership 与"禁建 dated 文档"、STALE 重采样、账本 capability 三态门禁、
Hot/Warm/Cold 与压缩护栏、里程碑提交上限与命名规范。

**精简后仍可交接**，因为身份（canonical v3 + `fingerprint_v1` + `source_sha256`）、
决定（`src/agent/experiments/results/<topic>/decision.json`）、
入口（根 `main.py` + `actions.json` + `LICENSE.txt` + BUILD_ID 源码树哈希）三件事都不依赖被暂停的制度。

### 5.4 记忆文档治理（已完成）

`OPERATIONS.md` 是因"MEMORY.md 装不下"而生的折衷文件，**已全文合并回 `MEMORY.md` 并退役**。
依据：本轮实测 `MEMORY.md` 196 行 / 18,848 字符被**完整注入**（§11 尾部可见＝哨兵通过）
⇒ 生效上限 ≥ 18,848 字符，旧的"≤10,000 字符"假设已失效。
合并后写作红线定为 **≤22,000 字符 / ≤280 行**。

---

## 6. 仓库卫生（待执行清单）

主检出 `D:\project\kaggriculture` 的未跟踪/临时产物（**未删除**，需确认后执行）：

| 项 | 说明 | 建议 |
|---|---|---|
| `kaggriculture.zip`（320 KB，untracked） | 榜单下载产物，可随时重下 | 删 |
| `land_6_0_1.py`（untracked，无 docstring） | 文件名不回答"它是什么"，且**放在根目录易被误当成另一个入口** | 移到 `.scratch/` |
| `.workbuddy/_*`（约 200 个临时 `.py/.txt/.json`） | 一次性探针输出，如 `_align_git.txt` 60 KB、`_gnn_cells.txt` 100 KB、`_insights.txt` 147 KB | 归档到 `.workbuddy/_tmp_20260926/` |
| `.workbuddy/{tmp,_tmp,scratch,gitrepair,lb,_nb3,_stash_backup,__pycache__}` | 历史临时目录 | 同上 |
| `.workbuddy/memory.zip`（209 KB） | memory 的旧打包 | 删 |
| `sub.tar.gz`（168 KB，untracked） | 上传产物残留 | 删 |
| `replay_catalog/references/*.bak-2026092*` | 两个冲突备份 | 保留到 P0-1 解决后删 |
| `.scratch/replay-mining/*` | 6 个一次性分析脚本 | 归档 |

执行前注意：**`.workbuddy/ladder_config.json` 与 `.workbuddy/_oom_resume.py` 是在用资产，不要动。**

---

## 7. 最后 4 天的行动顺序（建议）

| 序 | 动作 | 为什么 |
|---|---|---|
| 1 | 解 `oss-lineage-dag.json` 冲突（P0-1） | 不解决则所有血缘/去重分析拿不到数据，且会被静默吞成空结论 |
| 2 | 修 `winrate_gate.py` 的 `reload_on_reset` + `PYTHONHASHSEED`（P1-1/P1-2） | 否则后续每一次"要不要晋级"的判断都不可信 |
| 3 | 修 `pop_search.py` 静默回落（P0-2） | 否则搜索结果可能是幻觉 |
| 4 | 把 `56506970`/`56506987` 补进 `SUBMISSIONS.md` 并补 `sub/` tag | 终评取用的两个包必须可复现 |
| 5 | 决定主检出切到哪条线（当前 `transplant/20260924-ledger` 落后 121） | 不切则新卡开在错误基线上 |
| 6 | 上传决策：**不要以 publicScore 为基准**。先用本地天梯证明候选的逐局胜率接近/超过 `56575557` 的 90.9%，再决定占哪个槽；**禁止连续上传两个新包**（会把 56575557 挤掉） | 见 §1.3 |
| 7 | 清理 §6 卫生清单（在确认没有别的会话在读之后） | 减少误操作风险 |

**不要做的事**：不要在 `transplant/20260924-ledger` 上开新卡；
不要按分钟轮换上传（至少等 2h UTC + 足够公开局）；
不要用稀疏胜负门去量 0.2% 级效应（`MEMORY.md §4.2`）；
不要相信任何没有 `captured_at` 的分数。
