# Replay 治理规范

## Bounded periodic observer

The user-authorized observer writes only `.research/competition-observer/` under
the explicit `--workspace`. Existing `replay/`, catalogs, fixtures and notebooks
outside this private cache are never deleted. Existing retention tools are not
invoked automatically.

Run with the installed project Python:

```powershell
.venv/Scripts/python.exe tools/observe_competition.py status --workspace .
.venv/Scripts/python.exe tools/observe_competition.py run --workspace .
.venv/Scripts/python.exe tools/observe_competition.py cleanup --workspace .
```

`cleanup` previews; `cleanup --apply` applies. Each `run` automatically prunes
eligible private raw before reserving space for the next download. Defaults:
8 GiB cache; 15 GiB free disk reserve; 128 MiB maximum staged download; 2 GiB
Windows Job Object aggregate child memory; enough free physical RAM for that
allowance before launch; 180-second child timeout; serial work; at most 24 new
replays and 8 kernels per run. Disk monitoring polls every 0.2 seconds, so the
disk quota is a stop threshold with bounded polling overshoot, not an OS disk
quota. Parent metadata is rejected above 32 MiB. No model tokens are used by
the collector. Non-Windows execution has no Job Object memory guarantee.

Replay raw expires after 7 days, or sooner under pressure. Current latest-two
observed episodes, manually pinned IDs, and IDs found in repository catalogs,
docs and experiment results are protected. Put additional cross-worktree
references in `.research/competition-observer/pins.json`, for example
`{"episode_ids": [108086932]}`. Other worktrees are not implicitly scanned.
Protected data filling the quota pauses downloads; it does not authorize deletion.
Notebook source stays UNVERIFIED and retained. A missing/drifted file blocks its
consumer. Eviction retains summaries/hashes with `evicted_at`; old IDs are not
redownloaded every poll. Historical raw is not guaranteed downloadable forever.
Do not rely on this cache as the sole archive of a research result.

Default selection is bounded: first 40 entries of each dateRun/hotness ordering,
latest 8 complete public episodes per own submission, latest 2 per top-10 team.
This is not a complete census or an unbiased outcome sample. Every run records
exact commands, start/completion timestamps, current submission and selection
rows, errors and hashes. Exceeding a per-run item cap leaves a backlog; transport,
audit and budget errors yield PARTIAL/exit 2. The collector never declares score
convergence: 2 hours and 8 observed defeats yield only READY_FOR_REVIEW_NOT_CONVERGENCE.

Optional native schedule (not installed merely by running the collector):

```powershell
pwsh -NoProfile -File tools/schedule_observer.ps1 -Action Install -Workspace . -IntervalHours 8
pwsh -NoProfile -File tools/schedule_observer.ps1 -Action Status -Workspace .
pwsh -NoProfile -File tools/schedule_observer.ps1 -Action Remove -Workspace .
```

The task uses the logged-in user's credentials, limited privileges, pythonw when
available, no overlapping instances and a two-hour execution limit. Codex need
not be open; Windows must be running and this user logged in. It does not wake a
powered-off computer, run after logoff, or guarantee network availability.
If a previously installed task points to a retired worktree, inspect it and
remove/reinstall it against the main checkout. A Goal may read latest.json and pending source reviews; neither
the task nor collector changes Codex thinking/model settings or starts a Goal.

`replay/` 是本地原始数据缓存，保持 gitignored。版本库中的可审查真源是
`replay_catalog/`：只有原始 JSON 存在且字节哈希一致时，catalog 记录才有效。
Hungarian 时代提交（约 `55397849`–`55931105` 以及 TOP1 误 restore `56205001`）的 raw 可由操作者从 `replay/submissions/<id>/` 删除以瘦身；对应 `replay_catalog/submissions/<id>.json` 保留。缺 raw 时 audit 对该 catalog fail-closed，这是有意的冷档，不是允许把 Hungarian 分数当成现行证据。King / 0909 / Guru / Two Coins / Herd-Safe / aurax7 / v40 的 raw 不按这条删。`replay/reference/top-live/` 不是 Hungarian-only，默认保留。

## 职责与证据分流

本文件只维护 provenance、留存、同步、时效和审计合同。研究状态归
`RESEARCH.md`，历史 campaign 归 `EXPERIMENT_HISTORY.md`，晋级合同归
`TESTING.md` / `SUBMIT_CHECKLIST.md`；catalog audit 通过不等于策略晋级。

| 证据类别 | 必须保留的身份与范围 | 不得混作 |
|---|---|---|
| 开源代码 | owner/slug、kernel ID、可取得的 version ID（未知则明确 null）、捕获时间/命令/kind、notebook/源码/动作载荷哈希；父节点、派生、共享载荷与行为关系分别记录 | 作者线上 submission、top-tier 强度或独立机制收益 |
| 外部 top-tier replay | team ID/name、submission/episode ID、seat、捕获时间/命令/kind、engine/module version、双方现金、DONE/DONE、raw SHA-256、选择规则 | 同名公开源码的执行结果或无偏对手分布 |
| 我方 submission replay | submission ID、上传时间、包哈希、带时刻的 latest-two 状态、公开完成局/胜平负/败局、validation 自博弈区分、listing 范围、观察窗口与收敛状态 | 当前分数的永久快照或生命周期完整样本 |

raw 未含 team ID 等字段时，从对应 listing/selection 证据关联并记录来源，不从
display name 推断。三类证据可以通过已证实的身份关联，但不能因标题、队名、
版本号或行为相似而合并为同一实现。每个研究用 catalog 都须先通过相关审计。

### OSS 语义去重与快速上线

开源代码的去重分四层，按强度递增，不能把较弱层级写成较强结论：

1. `EXACT_SOURCE_DUPLICATE`：源码字节或规范化解码后的 `main.py` 完全相同。
2. `CANONICAL_PACKAGE_DUPLICATE`：规范化归档成员和内容哈希相同。
3. `BEHAVIOR_EQUIVALENT`：同一固定探针协议、同一引擎 pin、同一 seed/座位安排下，
   行为指纹相同，并通过受控多 seed 双座位复核。
4. `BEHAVIOR_FAMILY_RELATED`：行为接近、共享载荷、共同底盘或血缘相近，但尚未
   证明完整行为等价。

只有前三层可以阻止重复上传候选；第四层只能合并到行为族或血缘 DAG，不能删除候选。
尤其是线上 publicScore 的差异足以否定“行为等价”的断言，但不能单独证明机制差异。
`submission_guard.py` 的固定指纹是去重门，不是强度门；所有强度结论仍须来自同一
父包、同一考官和同一 seed-cluster 的配对评测。

新增可运行 OSS 后，快速上线固定为以下顺序，任何一步失败都停止上传并保留证据：

`discover -> capture -> extract -> static audit -> exact/canonical dedup ->
behavior probe -> smoke -> paired screen -> package audit -> submission guard ->
proxy-aware upload -> submission tag -> ledger/registry/DAG update -> public convergence wait`.

快速筛选允许使用小批量 paired screen 淘汰明显退化者，但不能把低功效结果写成
“无效”；上传记录必须注明是 `PRODUCTION_CANDIDATE` 严格晋级，还是操作者明确授权的
`observation challenger`。上传后至少等待两小时 UTC 墙钟并收集足够公开局，再比较
latest-two；早期分数和一次失败都不构成轮换依据。

## 目录契约

```text
replay/
  submissions/<submission-id>/episodes/*.json   # CLI 下载的原始对局
  submissions/<submission-id>/logs/*            # 可选 agent logs
  reference/top/*.json                          # 手工选择的高分对局
  reference/top-live/episodes/*.json            # 动态 Top-N 累计原始对局
  reference/frozen-pool/*.json                  # 测试使用的压力池来源
  # reference/ is the contracted raw tree (singular).
  # replay/references/ (plural) is not contracted leftover and may be deleted locally.
replay_catalog/
  submissions/<submission-id>.json              # tracked 派生 manifest
  references/{top-manual,top-live-branches,frozen-pool}.json
  references/top-live.json                      # 当前 top-tier，重采样会覆盖 → 不可被引用
  references/top-live-<YYYY-MM-DD>.json         # 冻结副本，captured_at 即文件名日期
  references/leaderboard-<YYYY-MM-DD>.json      # 带时间戳的榜单快照（见 §证据新鲜度）
  references/oss-families.json                  # 开源核可执行家族指纹（耐久；非现榜）
  references/top-tape-census-<YYYY-MM-DD>.json  # 公开局走路/买地普查（按 payload captured_at 日期命名，不覆盖）
  references/<submission-id>-<topic>.json       # 派生诊断，文件名带来源 submission
.research/                                      # gitignored 工作存放地：日档案、解出的逐位行、探针中间件
  corpus/<date>/                                # 当日原始 episode（验证通过后可删，可按 id 重取）
  corpus/rows/<date>.jsonl                      # 抽取产物 (观测,动作)，默认不可引用
  corpus/index.json                             # 哪天解了多少位、验证结果
```

原始文件可能达到数百 MB，不进入 Git。catalog 记录 episode ID、seed、队伍、
reward/status、精确队伍座位、SHA-256、相对路径、操作计数、扩地时间线和
plant/structure/animal 峰值。submission manifest 还记录动态分数快照和可选的
`git_commit`、tag、BUILD_ID、package SHA-256。

- **逐拍仪器的下标必须按"回合"对齐，并按"该回合看到的棋盘"复算一遍报价。**
  `steps[r].observation` 是第 r 回合双方做动作时看到的棋盘：它等于该回合市场阶段
  开始前的状态，**不含**本回合成交的卖单；而 `tools/market_cash_recorder.py` 给成交
  行打的标签是 `observation.step + 1`，也就是这一回合**产出**的那一行。所以标签 L 的
  成交，报价来自 `steps[L-1]` 的棋盘，仓库状态也取 `steps[L-1]`。第62卡实测：按 L 对齐
  3,289 件里 2,030 件报错价，按 L-1 对齐 620 个(回合·件)全部精确命中；残余 14% 只差
  一格库存，那是引擎 lockstep 的固有现象——同一轮双方按同一库存同时报价、再逐件入库。
  任何按步归因（哪天卖、哪天被拒、哪天成交）如果不做这一步，就会把每天最后一拍的成交
  记到次日。

## 分类规则

- submission catalog 必须覆盖 Kaggle API 当前返回窗口中的全部 episode；API 未提供
  生命周期分页/结束标志，因此不能声称 catalog 等于该 submission 的全部历史对局。
  当前窗口之外的历史 episode 只要已下载且哈希未漂移，应允许继续保留。
- 队伍按**完整名称精确匹配，但必须对全部别名匹配**。队名可变，且一个 submission
  会跨越改名，所以同一个 `episodes/` 目录可以合法地同时含 `Hoo Woo`（改名前）与
  `OnlyFarms`（改名后）两类局——它们属于同一 submission，必须进同一份 catalog。
  匹配集合取自 `replay_catalog/references/operator-identity.json` 的
  `team_name` / `team_name_aliases` / `former_team_names`，由
  `tools/operator_identity.team_name_aliases()` 提供、`tools/replay_io.accepted_team_names()`
  归一化。catalog 把该集合记在 `team_aliases`，`audit` 用**同一集合**复算，
  否则旧名局会被误判成哈希漂移。
  **只按单个字面名匹配是错的**（2026-09-14 修）：实测把某 submission 123 局中的
  91 局判成"不属于它"，并连带让 retention 认为该目录未编目而拒绝压缩。
  自博弈记录为 `self_play=true`、`our_seats=[0,1]`、`our_seat=null`，
  不猜主座位，也不计普通胜率。一个 submission 应**恰好 1 局**自博弈（Kaggle 上传
  后约 1 秒的 `EPISODE_TYPE_VALIDATION`）；多于 1 局按异常排查——可能是第三方
  占用了我们的旧队名，那会污染胜率统计。
  稳定唯一键是 `kaggle_username=hoowoo` 与 `team_id=16658365`（回放里**不含**
  TeamId，只有可变的 `info.TeamNames` / `info.Agents`，所以只能靠别名集合）。
  **展示名 `CavaradØssi` 不是队名**，不得传给 `--team` 或 `team_seats`。
  GitHub owner `Cavaradossi` 也不是 Kaggle 队名。
- reference replay 必须是 `DONE/DONE` 并保留原始来源与哈希。冻结池还要求
  双方终局余额至少 60,000；它只能提供开放环压力，不能充当 reactive 胜率
  oracle。
- 手工高分对局是带选择偏差的证据快照，不能据少量样本估计比赛总体分布。
- **逐拍仪器的下标必须按"回合"对齐，并按"该回合看到的棋盘"复算一遍报价。**
  `steps[r].observation` 是第 r 回合双方做动作时看到的棋盘：它等于该回合市场阶段
  开始前的状态，**不含**本回合成交的卖单；而 `tools/market_cash_recorder.py` 给成交
  行打的标签是 `observation.step + 1`，也就是这一回合**产出**的那一行。所以标签 L 的
  成交，报价来自 `steps[L-1]` 的棋盘，仓库状态也取 `steps[L-1]`。第62卡实测：按 L 对齐
  3,289 件里 2,030 件报错价，按 L-1 对齐 620 个(回合·件)全部精确命中；残余 14% 只差
  一格库存，那是引擎 lockstep 的固有现象——同一轮双方按同一库存同时报价、再逐件入库。
  任何按步归因（哪天卖、哪天被拒、哪天成交）如果不做这一步，就会把每天最后一拍的成交
  记到次日。

**出处门禁的分类信号（2026-09-26 起）**：`tools/provenance_gate.py` 判断一个 `references/` 文件是不是外部证据，
看两个信号，任一命中即算外部：**文件名前缀**，或**文件自己带 `captured_at`＋`source`＋`kind` 三件套**。
只看前缀是 fail-open 的——2026-09-26 实测有 **17 份**带完整三件套的外部读数（`live-slot-state-*` 四次 CLI 提交列表、
`episode-window-*`、`tschinkel-current-*` 两份他人数据、四份 `tmp-oss-method-rescan-*` 抓取索引、以及 `community-intel-*` 等）
因为名字不在前缀表里而**从未被门禁查过**，这正是"过期对手池混进决策"的漏口。
判为内部现在必须在台账里留下理由：要么用内部带次后缀（`-screen`／`-census`／`-train`），要么在行上写 `not_evidence_reason`
（本次 6 份走这条：`operator-identity` 是我们自己的身份、`research-method-classification` 与 `strategy-module-registry`
是内部索引、`artifact-recoverability` 是对自家 tar 的派生诊断、两份 `community-intel` 文件自带的 `kind` 就写着 unverified）。
空理由＝违规。`--seed` 会保留这些理由，不会把审核判断重新写成 `citable: true`。
**引用任何 `references/` 文件前，先确认它的 `source` 真能重跑**：本轮另修两处硬编码 `source` 的仪器
（`tools/submission_episode_snapshot.py`、`tools/live_slot_strength_panel.py`），同类手写 `source` 的约 20 支工具尚未清扫。

## 标准流程

增量下载 submission 并生成 catalog：

```text
.venv/bin/python tools/sync_submission_replays.py <submission-id> \
  --git-commit <commit> --tag <tag> \
  --build-id <build-id> --package-sha256 <sha256>
# --team 默认取 operator-identity.json 的全部别名（OnlyFarms + 旧名 Hoo Woo）。
# 这是跨越改名的 submission 唯一正确的用法；只有整个本地窗口都早于改名时，
# 才用 --team 'Hoo Woo' 这类单名（语义是"只认这一个名字"，别的局一律判为不可解析）。
# 多个名字用逗号分隔。不要把展示名 CavaradØssi 传给 --team。
```

新增或删除 reference raw 后重建 catalog：

```text
.venv/bin/python tools/replay_catalog.py build --source replay/reference/top \
  --kind reference --id top-manual --output replay_catalog/references/top-manual.json
.venv/bin/python tools/replay_catalog.py build --source replay/reference/frozen-pool \
  --kind reference --id frozen-pool --output replay_catalog/references/frozen-pool.json
```

分析或提交前，对每个 catalog 运行 `replay_catalog.py audit`。缺文件、哈希或
元数据漂移、重复 ID、损坏 JSON、合法 raw 未入 catalog 都必须阻断。审计通过
后，才能用 `build_replay_pool.py` 生成压缩、版本化的开放环测试夹具。
对手台 `replay_catalog/opponent_shelf.json` 与回放一样追加、fail-closed：旧行的
`agent_id` / `path` / `source_sha256` 不可改写；`tests/fixtures/opponents/**/main.py`
未编目即失败；`research_untracked` 缺 gitignored 提取物在 CI 中 skip。
当前研究卡必需的对手若缺文件或哈希漂移则阻断运行，不能沿用 CI skip 规则缩小面板。
新源码追加身份与家族关系，旧行保留；新卡从审计过的货架冻结机制对照、在槽晋级
对照、多样可执行考官与旧回归考官。面板字段与更新纪律见 `TESTING.md §1.2`。
源码/载荷哈希是身份事实，不因捕获时间变旧失效；它代表当前对手池的判断会过期。

动态 Top-N 快照与分支分析：

```text
.venv/bin/python tools/sync_top_replays.py --top 10 --episodes-per-team 3
.venv/bin/python tools/analyze_top_branches.py \
  --output replay_catalog/references/top-live-branches.json
.venv/bin/python tools/replay_catalog.py audit \
  replay_catalog/references/top-live.json \
  --raw-root replay/reference/top-live/episodes
```

同步器必须按 leaderboard `teamId` 查询 active submissions，并优先选择分数与榜单
快照匹配的 submission；最新上传不等于当前榜单版本。每队选择最近 completed public
episodes，直赛 replay 只存一份，队伍 seat 放在 selection 记录中。manifest 的
`leaderboard` 是当前选择集，`episodes` 是累计已采集集；榜单滚动不得让旧证据变成
uncataloged raw。分析器同时比较逐字动作和去坐标宏动作，49/96/161/213 只是聚类与
变点观察点，不是预设策略阶段。

阶段侧写使用 `tools/phase_profile.py`，输出
`replay_catalog/references/top-live-phase-profile.json`。它将 labour slot 的
work/move/idle、整回合 PASS、作物/动物/weed、土地、现金、买种/买粮和分品销售放在
同一口径下，并按 opening(day 0–4)、expansion(5–11)、production(12–26)、
liquidation(27–29) 汇总。四段只是可解释的报告窗口，不宣称为真实隐状态；真实结构
另以里程碑同日状态包及其有向转移频次表达。相关系数只能提出候选，不构成因果或晋级
证据。MST 会丢掉方向、频次和条件分支，不作为策略树主模型；后续 option extraction
应从该有向状态图提取 `precondition/action/termination/fallback`，再做反事实门禁。
每次更新 top-live selection 后，用以下命令重新整理侧写（只读 raw，不做 retention）：

```bash
.venv/bin/python tools/phase_profile.py \
  --manifest replay_catalog/references/top-live.json \
  --replay-root replay/reference/top-live/episodes \
  --output replay_catalog/references/top-live-phase-profile.json
```

## 留存与复核

不建议机械地只保留最近一次 submission：Evaluation 只跟踪最近两次，保留
`latest-2` 才能复核在槽方案并准备最终锁版；占槽本身不代表已命名 incumbent。采用三层留存：

- **Hot**：最近两次 submission 保留当前 API 窗口 raw、catalog、lineage 和事故局；
- **Warm**：退出 latest-2 的版本保留 catalog、代表性/失败归因 episode 与 logs；
- **Cold**：其余完整 raw 在 catalog 与代表样本核验后压缩归档，释放工作盘空间；
  本轮默认 dry-run，不自动删除任何已有 raw。

**压缩的三条硬约束**（2026-09-14 补）：① 压缩端在 `os.remove` 原文件**之前**必须做
gzip round-trip 校验，读回字节与原文不一致就删掉归档、保留原件、抛错；② 读取端必须
**透明支持 `.json.gz`**——`tools/replay_io` 按 gzip magic bytes 判定，因此归档后的
episode 仍可被机制研究读取；③ **全链路容器无关**：`discover_episode_files` 同时接受
`.json` 与 `.json.gz`；`episode_record` 的 `raw_path` / `bytes` / `sha256` 一律按
**解压后的载荷**归一化（`episode_identity_path`），所以同一 episode 压缩前后的记录
完全相同；`replay_catalog.py audit` 接受 `.gz` 兄弟文件，并把"同一 episode 存在两个
容器"报成 `duplicate replay container`；`sync_submission_replays.py` 把已压缩的局视为
"已在本地"，否则会白白重下 ~22 MB/局。缺 ② 或 ③，压缩就是把它变成死档，或让审计把
留存压缩误报成 raw 损坏。

`reference/` 不随 submission 的三层留存自动清理（它是外部样本，不是 submission）。
冻结的 reference raw 用**显式**的 `retain_replays.py --include-reference` 单独压缩归档，
默认关闭；这不是 tier 规则的一部分，也不会被 submission 留存顺带触发。任何情况下都
不得因压缩而丢失 episode。

**局部窗口 catalog（`sync_submission_replays.py --scope local`）**：默认 `--scope api`
要求 catalog 覆盖整个 API listing 窗口；当某个历史 submission 的窗口里有大量未下载的
episode 时，为解锁 cold 压缩而去下载它们往往得不偿失（实测：补 314 局 ≈9.7 GiB 只为换
8.41 GiB 压缩）。`--scope local` 允许生成一个**显式自述为局部**的 catalog：只覆盖本机
已有的 raw，`episode_listing_scope = "local_raw_only"` 并附 `coverage_note`，同时把
无法解析两座位队名的 episode 记入 `unresolved_team_episodes`（不静默丢弃）。
**这种 catalog 只可用于留存分层判定，不得当作该 submission 公开局的完整记录，也不得
用于覆盖率或胜率类结论。** 同一 submission 的显示名会在生命周期中改变（`Hoo Woo` →
`OnlyFarms`），因此目录里混名是正常的，不是数据损坏。

手工高分样本必须记录
`captured_at`、当时可见的 rank/score（若可得）、环境版本、选择规则和策略簇；
按行为聚类去重，并拆分 tuning 与 holdout。当前 reference 适合研究双扩地、
高产和开放环压力，但不是无偏的 top benchmark，也不能直接当 reactive 胜率 oracle。
若我方进入 top10，自有 replay 仍放在 `submissions/<id>` 并保留 lineage，只增加
逻辑标签 `self_top`；不得复制成 external reference，也不得把它用于自己的
holdout。外部 top 样本继续独立保留，避免把自有策略的成功局当作泛化证据。

## 证据新鲜度与时效标签

榜单与对手池会变化，旧实现仍能复现不代表它仍能代表当前竞争水平。历史换血
观测与日期型统计由 `RESEARCH.md` / `EXPERIMENT_HISTORY.md` 维护；本节只定义
复用条件。分数变化不能单独识别评级重估、继续产生对局或对手池变强等原因。

### 强制字段

任何进入 `replay_catalog/references/` 的**外部**证据必须带：

- `captured_at`：ISO 8601 带时区（Kaggle CLI 返回 UTC，见 `SUBMISSIONS.md` 时区约定）
- `source`：产生它的确切命令；下载路径另存，不以路径代替命令
- `kind`：例如 `public_leaderboard_snapshot` / `top_tier_replay` / `derived_diagnostic` / `oss_family_fingerprint` / `public_tape_census`

缺任一字段的证据**不得被引用**，且 `catalog audit` 应 fail-closed。

### 时效分级

| 证据类型 | 有效窗口 | 过期后 |
|---|---:|---|
| 公开榜单快照、top-tier 对手池、`public_tape_census` | **2 天；最终提交截止前 14 天内缩为 1 天** | 必须重采样才能用于"与榜首差距 / 现榜谁在播带子"类论断 |
| 单个 submission 的公开分与 latest-two 状态 | 仅代表记录的观测时刻；在线动作前重新查询 | 冻结值不可与活跃值比较，旧占槽记录不可当操作依据 |
| 我方 submission replay manifest | 与该 submission 生命周期绑定 | 退出 latest-2 后仍可用于机制研究，不可用于当前分推断 |
| `oss_family_fingerprint`（开源核磁带哈希与切点） | **随 pin 版本，不随时间过期** | 引擎 pin 变更时重新验证；新 notebook 哈希变化则追加成员，不覆盖旧行 |
| 引擎行为、定价公式、常量 | **随 pin 版本，不随时间过期** | 引擎 pin 变更时重新验证（见 `caps.json`） |

`public_tape_census` 的当前行按 **`submission_id` + `captured_at`** 引用，不按队名。同一队伍换了提交 ID，旧行立即失去代表该队当前实现的资格，即使仍在有效窗口内；其历史记录仍保留。名次和 publicScore 只是量级，不是机制证明，也不是配对门。旧文件若写有更宽的 `structure_valid_until`，当前引用采用本节较短窗口，过期标 `STALE:<n>d`。

引擎机制类结论**不受时间影响**：定价公式、商店抽取节奏、土地价格这类由
`kaggle_environments` pin 决定的事实，只要 pin 未变就长期有效，
不需要因为"快照旧了"而重新验证。**过期的是对手池，不是引擎。**

### 引用纪律

1. 引用外部证据时必须同时给出**带时区的采集时间与年龄**，不得只给数字不给时间。
2. 用超过有效窗口的快照做对照时，必须显式标注 `STALE:<n>d`，
   并说明结论中哪些部分**不依赖**该快照（否则结论整体待重估）。
3. 结论的**核心部分应尽可能只依赖自身分布**（我方公开局的 win rate / CV /
   尾部比例），把外部对照降级为量级参考而非判据。这样对照过期时，
   核心结论仍然成立。
4. 重采样后更新 `RESEARCH.md` 的当前状态与证据引用，并把旧快照保留为
   带日期的文件（不覆盖），以便计算换血率。本文件不维护动态状态表。

### 冻结规则（易踩坑）

`sync_top_replays.py --output` 默认指向 `top-live.json`，**重采样会直接覆盖它**。
凡是已经写进结论的对照，必须先把 `top-live.json` 另存为
`top-live-<captured_at 日期>.json`，并把文档中的引用改指冻结副本。

- **可被引用**：`top-live-<YYYY-MM-DD>.json`、`leaderboard-<YYYY-MM-DD>.json`、`oss-families.json`、`top-tape-census-<YYYY-MM-DD>.json`、`operator-identity.json`（均须满足字段和审计要求；普查/榜单/top-tier 的当前比较受上表窗口约束。身份 JSON 的 username/team_id 不随展示名过期）
- **不可被引用**：`top-live.json`（"当前"语义，随时会被下一次重采样改写）
- 冻结时以文件内的 `captured_at` 命名，**不要用文件 mtime**（两者可能相差数日）。

### 重采样触发条件（满足任一即执行）

- 用于当前比较的榜单/对手池快照超过上表适用窗口
- 准备写任何"与榜首 / 与 top-tier 的差距"类论断
- 距离最终提交截止 < 14 天（对手池加速变化，缩短到 **1 天**）

### 远程实验机权限

远程实验机可以通过 `tools/kaggle_cli.py` 封装和仓库同步工具采集自有 submission replay、公开榜首
replay、submission 状态和 leaderboard 快照，以便让实现者同时接触原始局面与派生证据。
同步前后仍执行 Hot/Warm/Cold 容量治理与 catalog audit。`replay/` 原始 JSON、Kaggle
凭据、`.venv/` 和上传包不得 push；远端分支只回传 `replay_catalog/` manifest、派生统计、
实验 JSON 和可复现代码。下载 replay 是只读研究动作，不需要等待代码晋级。

读取证据不授予上传权限。只有 `RESEARCH.md` 当前 `PRODUCTION_CANDIDATE` 卡可以在
已有操作授权、预注册质量门和完整发布合同均满足后进入 challenger 上传流程；
FOUNDATION/DIAGNOSTIC 卡在决策后停止。
上传后至少等待 2 小时（CLI `date` 为 UTC，换算北京时间须 +8）并积累足够真实对局，
再同步 replay 和判断。单场公开败局不锁定 publicScore：后续胜局仍可把 BT 拉回
（操作者观察，2026-09-10：`56114304` 早期输给 Kobe BRYANT 后回升）。不得根据 PENDING
状态、分钟级分数或少量连胜继续轮换 submission。早期冲高也不授权再传。任何上传前后都必须保证 latest-2
至少包含一个冻结 incumbent。

raw 变化后必须重建并审查 diff，不得手改 episode record 掩盖变化。Kaggle 分数
是动态快照，不是稳定机制结论。live 前固定包哈希并审计对应 catalog，未经验证
的实验不得覆盖最终两个 submission 槽位。

同步快照使用以下字段表达 API 语义：`episode_listing_window`、
`episode_listing_scope="latest_api_window"`、`episode_listing_count` 和
`listing_complete=false`。旧字段不得再解释为生命周期全量。

## 存储配额与下载护栏（takeover 新增：复盘点 4）

`replay/` 单局原始 JSON 约 22 MB，全量同步一次 submission（约 29 局）即 ~0.6 GB，
`sync_top_replays.py` 滚动采集会持续累积（实测曾达 6.4 GB / 275 文件）。为防止无限
膨胀，新增 `tools/replay_budget.py` 与两处下载护栏：

- `replay_budget.py report`：按 class/tier 汇总 `replay/` 体积与最大单局。
- `replay_budget.py check --max-gb X`：超过配额即退出码 2（可用于 CI 门禁）。
- `replay_budget.py prune --max-gb X [--apply]`：dry-run 默认；只会删除已压缩的
  Cold ``.json.gz`` 归档，或（`--allow-raw`）把 Cold WON 局 gzip 后删原文件；
  Hot/Warm 原始、LOST 局、reference 顶尖对局默认全部保留（`--allow-lose` /
  `--allow-reference` 才放开，不推荐）。
- `sync_submission_replays.py` 与 `sync_top_replays.py` 已加 `--budget-gb`（默认
  8 GB）护栏：估算入站体积后若会超配额则拒绝下载（除非 `--force`）。

建议工作流：下载新 submission 前先 `retain_replays.py --apply` 压缩 Cold/Warm 原始，
再用 `replay_budget.py check` 复核；只有确需回收空间才 `prune --allow-raw`。
护栏只防"无限膨胀"，不替代 §留存与复核 的三层归档策略。

## 抽取件存放地与语料循环的自限参数

冲刺期主路线要按天下载公开对局、解出 (观测,动作) 行、验证后再删。这条循环的**存放地与退出合同**如下
（路线侧的引用见 `docs/ROUTE.md` §5）：

- **存放地＝`.research/`**（已 gitignore）。子约定：`.research/corpus/<date>/` 放当日原始档案，
  `.research/corpus/rows/<date>.jsonl` 放解出的逐位行，`.research/corpus/index.json` 放"哪一天解了多少位、
  验证结果如何"。**这里的任何东西都不是可引用证据**；要引用必须先派生成
  `replay_catalog/references/` 或 `src/agent/experiments/results/` 里的文件，并带
  `captured_at`/`source`/`kind`（见 §证据新鲜度与时效标签）。
- **循环顺序不可颠倒**：下载一天 → 抽取 → **逐局验证**（DONE/DONE、步数＝配置 `episodeSteps`、
  reward 与引擎末拍现金逐位相等）→ 该天全部验证通过才删该天原始档案 → `replay_budget.py check` 复核。
  未通过验证的档案不得删（它就是唯一副本）；**删过就必须能重取**（按 episode id＋日期括号
  `kaggle datasets download -f <id>.json kaggle/kaggriculture-episodes-<date>`）。
- **自限参数（跑循环时显式给）**：单批下载 `--max-gb 1.5`；磁盘可用低于 **60 GB 停止入站**（**这两条是跑循环时由调用方显式传的参数，不是小体量一次性入站的门禁；一次性下载按本文件 20-21 行的工具默认判断：15 GiB 空闲预留 + 128 MiB 单次入站上限**）；
  第三方观察池 `observe_competition.py cleanup --retention-days 3 --cache-gb 2 --free-gb 60`
  （默认值 7/8/15 在本池当前体积下**回收 0**，所以必须显式给）。工具默认值不改，因为那会静默改变
  其它实验的保留语义。
- **不许动的部分**：`cleanup` 的保护集是算出来的（被跟踪文件引用到的 episode ＋ `state.json` 的
  `own_results` ＋ `pins.json` 显式钉住的 id），任何"为了腾地方"把它们删掉的做法都等于销毁证据。
- 本池的归档分层另见 §留存与复核；`replay_catalog.py build` 与 `retain_replays.py` 对
  `.research/` 与观察池**都不适用**（前者因 `objects/` 混放被 strict 拒收，后者按提交台账分层会找到 0 局）。

> 历史时点快照已迁入 `EXPERIMENT_HISTORY.md §17.2`；本文件只维护可复用的 replay 治理契约。
