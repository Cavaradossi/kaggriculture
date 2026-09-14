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

## 本轮可验收目标

1. 对齐 `55413748` 之后的提交、代码和 Git 变更，增量同步 `55422258` 当前可见对局窗口。
2. 区分 submission、手工高分样本和冻结压力池，形成稳定目录契约。
3. catalog 必须记录 lineage、精确座位、回报、哈希、扩地时点和生产峰值；
   build/audit/sync 对部分下载、重复、损坏、未编目和 drift fail-closed。
4. 交叉验证“顶尖余额 7–9 万”和“经常买两块新地”，不得把少量 replay
   或开放环对手当成真实胜率 oracle。
5. 修复审查发现的代码—文档差异；用相同 seed、座位和 reactive 对手完成
   cap1/2 A/B，只有 mean 与 min reward 均不回退才允许晋级。
6. T0–T6、边界、720 冒烟、性能、打包和 catalog audit 全过；提交 Git，
   工作树保持干净。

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
```

原始文件可能达到数百 MB，不进入 Git。catalog 记录 episode ID、seed、队伍、
reward/status、精确队伍座位、SHA-256、相对路径、操作计数、扩地时间线和
plant/structure/animal 峰值。submission manifest 还记录动态分数快照和可选的
`git_commit`、tag、BUILD_ID、package SHA-256。

## 分类规则

- submission catalog 必须覆盖 Kaggle API 当前返回窗口中的全部 episode；API 未提供
  生命周期分页/结束标志，因此不能声称 catalog 等于该 submission 的全部历史对局。
  当前窗口之外的历史 episode 只要已下载且哈希未漂移，应允许继续保留。
- 队伍只按完整名称精确匹配。自博弈记录为 `self_play=true`、
  `our_seats=[0,1]`、`our_seat=null`，不猜主座位，也不计普通胜率。
  我方座位匹配用 `replay_catalog/references/operator-identity.json` 的
  `team_name` / `team_name_aliases` / `former_team_names`（当前 `OnlyFarms`，
  旧名 `Hoo Woo`）。稳定唯一键是 `kaggle_username=hoowoo` 与 `team_id=16658365`。
  **展示名 `CavaradØssi` 不是队名**，不得传给 `--team` 或 `team_seats`。
  GitHub owner `Cavaradossi` 也不是 Kaggle 队名。
- reference replay 必须是 `DONE/DONE` 并保留原始来源与哈希。冻结池还要求
  双方终局余额至少 60,000；它只能提供开放环压力，不能充当 reactive 胜率
  oracle。
- 当前三局手工高分对局只是证据快照，不足以估计比赛总体分布。

## 标准流程

增量下载 submission 并生成 catalog：

```text
.venv/bin/python tools/sync_submission_replays.py 55422258 \
  --team 'OnlyFarms' --git-commit <commit> --tag <tag> \
  --build-id <build-id> --package-sha256 <sha256>
# 历史窗若 TeamNames 仍是 Hoo Woo，把 --team 换成那个旧队名。
# 不要把展示名 CavaradØssi 传给 --team。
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
`latest-2` 才能做 champion/challenger 回归和最终锁版。采用三层留存：

- **Hot**：最近两次 submission 保留当前 API 窗口 raw、catalog、lineage 和事故局；
- **Warm**：退出 latest-2 的版本保留 catalog、代表性/失败归因 episode 与 logs；
- **Cold**：其余完整 raw 在 catalog 与代表样本核验后压缩归档，释放工作盘空间；
  本轮默认 dry-run，不自动删除任何已有 raw。

`reference/` 不随 submission retention 清理。手工高分样本必须记录
`captured_at`、当时可见的 rank/score（若可得）、环境版本、选择规则和策略簇；
按行为聚类去重，并拆分 tuning 与 holdout。当前 reference 适合研究双扩地、
高产和开放环压力，但不是无偏的 top benchmark，也不能直接当 reactive 胜率 oracle。
若我方进入 top10，自有 replay 仍放在 `submissions/<id>` 并保留 lineage，只增加
逻辑标签 `self_top`；不得复制成 external reference，也不得把它用于自己的
holdout。外部 top 样本继续独立保留，避免把自有策略的成功局当作泛化证据。

## 证据新鲜度与时效标签（takeover 新增：2026-09-02）

**为什么需要这一节**：2026-09-02 实测，`2026-08-13` 采集的 `top-live.json` 榜首
（カワシギ 3244.4）在 20 天后只剩 1669.2、rank 1132；**旧 top10 全部跌出新 top10，
换血 100%**，旧 top10 平均 **−1,293 分**。任何以"榜首水平"为对照的结论，
只要用了超过两周的快照，对照对象已经不是同一批选手。冲刺期默认窗口现为 **2 天**
（截止前 14 天再缩到 1 天），见下表。证据固化于
`replay_catalog/references/leaderboard-2026-09-02.json`。

**机制未验证（不得断言单一原因）**：旧 top 队伍的分数下滑可能来自全局
Bradley-Terry 重估、这些队伍自身持续提交产生新对局、或对手池整体变强，
三者都会产生同样的观测。**未做机制验证前，只陈述观测事实，不解释成因。**

### 强制字段

任何进入 `replay_catalog/references/` 的**外部**证据必须带：

- `captured_at`：ISO 8601 带时区（Kaggle CLI 返回 UTC，见 `SUBMISSIONS.md` 时区约定）
- `source`：产生它的确切命令或下载路径
- `kind`：例如 `public_leaderboard_snapshot` / `top_tier_replay` / `derived_diagnostic` / `oss_family_fingerprint` / `public_tape_census`

缺任一字段的证据**不得被引用**，且 `catalog audit` 应 fail-closed。

### 时效分级

| 证据类型 | 有效窗口 | 过期后 |
|---|---:|---|
| 公开榜单快照、top-tier 对手池、`public_tape_census` | **2 天**（冲刺默认；原 7 天过宽） | 必须重采样才能用于"与榜首差距 / 现榜谁在播带子"类论断 |
| 单个 submission 的公开分 | 见 `RESEARCH.md §1` 冻结/漂移铁律 | 冻结值不可与活跃值比较 |
| 我方 submission replay manifest | 与该 submission 生命周期绑定 | 退出 latest-2 后仍可用于机制研究，不可用于当前分推断 |
| `oss_family_fingerprint`（开源核磁带哈希与切点） | **随 pin 版本，不随时间过期** | 引擎 pin 变更时重新验证；新 notebook 哈希变化则追加成员，不覆盖旧行 |
| 引擎行为、定价公式、常量 | **随 pin 版本，不随时间过期** | 引擎 pin 变更时重新验证（见 `caps.json`） |

`public_tape_census` 的当前行按 **`submission_id` + `captured_at`** 引用，不按队名。同一队伍换了提交 ID，旧行立即作废，即使仍在 2 天窗口内。名次和 publicScore 只是量级，不是机制证明，也不是配对门。`leaderboard-2026-09-02.json` 与 `top-tape-census-2026-09-08.json` 的名次在冲刺 2 天窗下均已过期；普查文件内的 `structure_valid_until` 是当时按 7 天写的，现已被本节覆盖，引用结构标签时仍须标 `STALE`。

引擎机制类结论**不受时间影响**：定价公式、商店抽取节奏、土地价格这类由
`kaggle_environments` pin 决定的事实，只要 pin 未变就长期有效，
不需要因为"快照旧了"而重新验证。**过期的是对手池，不是引擎。**

### 引用纪律

1. 引用外部证据时必须同时给出**采集时间与年龄**（例："榜首 tetsuya 2891.5，
   2026-09-02 采样"），不得只给数字不给时间。
2. 用超过有效窗口的快照做对照时，必须显式标注 `STALE:<n>天`，
   并说明结论中哪些部分**不依赖**该快照（否则结论整体待重估）。
3. 结论的**核心部分应尽可能只依赖自身分布**（我方公开局的 win rate / CV /
   尾部比例），把外部对照降级为量级参考而非判据。这样对照过期时，
   核心结论仍然成立。
4. 重采样后**必须更新本文件与 `RESEARCH.md §1` 的状态表**，并把旧快照保留为
   带日期的文件（不覆盖），以便计算换血率。

### 冻结规则（易踩坑）

`sync_top_replays.py --output` 默认指向 `top-live.json`，**重采样会直接覆盖它**。
凡是已经写进结论的对照，必须先把 `top-live.json` 另存为
`top-live-<captured_at 日期>.json`，并把文档中的引用改指冻结副本。

- **可被引用**：`top-live-<YYYY-MM-DD>.json`、`leaderboard-<YYYY-MM-DD>.json`、`oss-families.json`、`top-tape-census-<YYYY-MM-DD>.json`、`operator-identity.json`（普查与榜单仍须带 `captured_at`；普查/榜单/top-tier 现受 **2 天**窗约束。身份 JSON 的 username/team_id 不随展示名过期）
- **不可被引用**：`top-live.json`（"当前"语义，随时会被下一次重采样改写）
- 冻结时以文件内的 `captured_at` 命名，**不要用文件 mtime**（两者可能相差数日）。

### 重采样触发条件（满足任一即执行）

- 距上次榜单快照 > 2 天
- 准备写任何"与榜首 / 与 top-tier 的差距"类论断
- 距离最终提交截止 < 14 天（对手池加速变化，缩短到 **1 天**）

### 远程实验机权限

Windows/Cursor campaign 可以直接通过 Kaggle CLI 同步自有 submission replay、公开榜首
replay、submission 状态和 leaderboard 快照，以便让实现者同时接触原始局面与派生证据。
同步前后仍执行 Hot/Warm/Cold 容量治理与 catalog audit。`replay/` 原始 JSON、Kaggle
凭据、`.venv/` 和上传包不得 push；远端分支只回传 `replay_catalog/` manifest、派生统计、
实验 JSON 和可复现代码。下载 replay 是只读研究动作，不需要等待代码晋级。

Cursor 仅在 `RESEARCH.md` 定义的预注册质量门全部通过后获得一次 challenger 上传权限。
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

> 历史时点快照已迁入 `EXPERIMENT_HISTORY.md §17.2`；本文件只维护可复用的 replay 治理契约。
