# Replay 治理规范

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
replay_catalog/
  submissions/<submission-id>.json              # tracked 派生 manifest
  references/{top-manual,top-live,top-live-branches,frozen-pool}.json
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
- reference replay 必须是 `DONE/DONE` 并保留原始来源与哈希。冻结池还要求
  双方终局余额至少 60,000；它只能提供开放环压力，不能充当 reactive 胜率
  oracle。
- 当前三局手工高分对局只是证据快照，不足以估计比赛总体分布。

## 标准流程

增量下载 submission 并生成 catalog：

```text
.venv/bin/python tools/sync_submission_replays.py 55422258 \
  --team 'Hoo Woo' --git-commit <commit> --tag <tag> \
  --build-id <build-id> --package-sha256 <sha256>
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

### 远程实验机权限

Windows/Cursor campaign 可以直接通过 Kaggle CLI 同步自有 submission replay、公开榜首
replay、submission 状态和 leaderboard 快照，以便让实现者同时接触原始局面与派生证据。
同步前后仍执行 Hot/Warm/Cold 容量治理与 catalog audit。`replay/` 原始 JSON、Kaggle
凭据、`.venv/` 和上传包不得 push；远端分支只回传 `replay_catalog/` manifest、派生统计、
实验 JSON 和可复现代码。下载 replay 是只读研究动作，不需要等待代码晋级。

Cursor 仅在 `RESEARCH.md` 定义的预注册质量门全部通过后获得一次 challenger 上传权限。
上传后至少等待 3 小时并积累足够真实对局，再同步 replay 和判断；不得根据 PENDING 状态、
分钟级分数或少量连胜继续轮换 submission。任何上传前后都必须保证 latest-2 至少包含一个
冻结 champion。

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

## 2026-08-11 快照

截至该快照，`55422258` catalog 曾记录 29 局，其中 28 局真实匹配、1 局自博弈：
12/28 胜，平均余额 66,126；该数字是历史窗口快照，不是生命周期总数。
`55413748` 曾记录 25 局真实匹配：13/25 胜，平均余额 56,733。三局手工
高分样本中，所有 70k–102k 高分座位都达到 3 象限，第一、第二块新地通常约在
day 6/day 10 解锁。这足以要求重测 cap2，但不能直接授权修改生产上限。

## 2026-08-12 动态 Top-10 快照

真源为 `replay_catalog/references/top-live.json`，采集时间以其 `captured_at` 为准；
`top-live-branches.json` 由同一选择集再生。该快照覆盖 10 队、30 条当前顶尖座位序列，
catalog 累计 29 个去重 replay，hash audit 已通过。混合全部策略时公共逐字前缀只有
step 0，0–48 两两逐字相似率中位数 12.2%；这否定“当前 Top-10 统一使用同一 49 步”，
但前缀哈希显示多个内部稳定策略簇。30/30 座位均至少达到 3 象限，28 条为 3 象限、
2 条为 4 象限；这是双扩地的强观察证据，不是直接修改 production cap 的授权。

23:06 CST 刷新的 Top-10 selection 覆盖 10 队、30 条座位序列、累计 52 个去重 raw；
30/30 当前样本的里程碑主干为 day6 `LAND_2+CROPS_20`、day10
`LAND_3+CROPS_40+CREW_8/10/12`、day11 `CROPS_60`。同期 `55459330` 当前窗口的
28 场真实对局全部固定 2 象限。后续 phase review 必须同时报告我方胜局、我方败局、
击败我方的对手和 Top-N，不能只把所有座位平均；我方胜败轨迹近同本身就是“缺乏在线
响应”的诊断信号。
