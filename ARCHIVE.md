# 归档说明（比赛已结束）

本文件是这条赛线的**收尾记录**：比赛结果、保留了什么、删掉了什么、删掉的东西从哪里取回。
它不替代 `docs/HANDOVER.md`（接手入口）与 `docs/RESEARCH.md`（研究索引），只回答"这条线已经关了，现在该看哪"。

- 归档日期：2026-12-02
- 归档时工作区：`D:\project\Kaggriculture`，分支 `main`，工作树干净
- 归档前最后提交：`50f06f0`（它之前把 `exp/win/valve-state-switch` 上 5 个未并入的复盘提交合进了 `main`；
  本文件与 `AGENTS.md`、`docs/HANDOVER.md` 的归档改动另有一次提交，位于其后）

## 1. 成绩（正式终评）

| 项 | 值 |
|---|---|
| 队伍 | `OnlyFarms`（TeamId `16658365`，用户名 `hoowoo`） |
| 终评 Bradley-Terry 名次 / 分 | **1489 / 4317.1** |
| 公开 skill 名次 / 分 | 1548 / 1698.5 |
| 参赛规模 | 10,149 队 |
| 奖牌 | 无 |
| 百分位 | 前 15.3% |
| 最后一次提交 | 2026-09-30 22:59 UTC |

数字来源 `replay_catalog/references/final-standing-2026-11-25.json`（`captured_at` 2026-11-25T13:04:18+00:00）。
两套刻度排序略有差异（BT 1489 对 public 1548），两者都是无奖牌，这不是矛盾而是口径不同，原文件 `boundaries` 已写明。

赛后复盘（我们为什么没进奖牌区、优胜者代码深读、Farmcore 从头复现）在
`docs/PERSPECTIVES_ANALYSIS.md` §18–§23。

## 2. 仓库里保留的东西

| 路径 | 体积 | 为什么留 |
|---|---:|---|
| `src/` | 431 MB | 生产策略与 350 个实验目录（2,105 个受跟踪文件是证据本体） |
| `.venv/` | 488 MB | 可直接跑 `pytest` 与重现归档包的环境（已卸 `torch`） |
| `.git/` | 81 MB | 单一 pack，全部 166 个 tag（`sub/*` 是提交记录）与 70 条未并入分支 |
| `.audit/` | 129 MB | `kaggle-environments` 1.32.6 / 1.32.7 源码副本，引擎事实的引用源 |
| `.research/competition-observer/` | 71 MB | 93 个 kernel 原件 + `state.json`（373 条回放的索引，全部标 `evicted`） |
| `replay_catalog/` | 45 MB | 证据目录与 `external-evidence.json`（195 行声明，闸门可复检） |
| `tests/` / `tools/` / `docs/` / `dist/` | 76 MB | 契约测试、仪器、文档、候选包；其中**终评两发已强制入库**（见 §5.1） |

`src/agent/experiments/results` 的 399 MB 看上去最该瘦身，但它是**受 git 跟踪的证据**：
删工作区副本只会让 `git status` 出现 2,105 条删除记录，历史里一个字节都省不下来。
要减小它只能改写历史，收益与风险不成比例，故保留。

## 3. 移到仓库外的归档包

位置：`D:\project\kaggriculture-archive-2026-12\`（合计 2.9 GB）

| 文件 | 体积 | 内容 | 校验方式 |
|---|---:|---|---|
| `all-refs-2026-12-02.bundle` | 62 MB | 全部 ref（分支、tag、工作树头），`git bundle verify` 报 "complete history" | bundle 自校验 |
| `observer-raw-replays-2026-12.tar.gz` | 380 MB | 440 个回放/kernel 文件（8.07 GB 原始） | **440/440 逐文件 sha256 对 `state.json` 全量比对，0 偏差** |
| `research-scratch-2026-12.tar.gz` | 2.4 GB | `.scratch` 与 `.research` 除 observer 外全部（98,114 个文件） | 98,114/98,114 尺寸对账；2,218 个 ≥256 KB 文件 sha256 全对 |
| `handover-snapshot-20260927.tar.gz` | 60 MB | 2026-09-27 的救援快照（2,004 个文件） | 2,004/2,004 尺寸对账 |
| `codex-worktree-71f8.tar.gz` | 4.7 MB | 一个残缺的 codex 检出（工作树缺 4.6 M 行） | 直接打包，无删除前比对 |

同目录 `MANIFEST.md` 记有五个包的 sha256 与解包命令。

## 4. 删掉的东西与删除依据

| 项 | 原体积 | 依据 |
|---|---:|---|
| `.research/competition-observer/objects` 的回放原件 | 6.29 GB | 已全量压包并对账；`state.json` 里对应条目已写 `evicted_at`，工具约定"raw cache 可丢弃、元数据与 summary 保留" |
| `torch` 与两个 `~` 前缀的坏分布 | 4.2 GB | 不在 `requirements-dev.txt` / `requirements-engine.txt`；只被 `tools/atomic_policy_trainer.py` 这类离线训练器使用，`tools/atomic_policy.py` 本身 torch-free；pip 早已不认这两个坏目录，`pip uninstall` 报 "not installed" |
| `.scratch` 与 `.research` 其余 | 4.4 GB | 研究过程产物，结论已进 `docs/`；整包在归档里 |
| `.git` 松散对象 | 318 MB | `git gc --prune=now` 后单 pack 73.93 MiB，历史一字未改 |
| 99 条已并入 `main` 的本地分支 | — | 提交全部可从 `main` 到达，删除不丢对象；tag 与 70 条未并入分支全留 |
| 失效工作树注册（57 条） | 30 MB | 目录早已不存在，`git worktree prune` |
| `C:\Users\86185\.codex\worktrees` 下的 kaggriculture 目录 | 728 MB | 3 个注册工作树工作区均干净（分支在 bundle 里）；1 个残缺检出已压包；其余 3 个属别的项目，未动 |
| `D:\project\_kag_handover_20260926` | 431 MB | 已压包并对账 |
| 根目录 5 个空的 `v5x_agent` 目录、`__pycache__`、`.pytest_cache` | 8 MB | 空目录与可再生缓存 |

主仓合计：**18.1 GB → 1.33 GB**。

## 5. 顺手修掉的两个问题

归档前的合并把这些原先没人管的问题暴露了出来，两处都已修并提交：

1. **证据闸门红**：13 份新证据（2026-09-28 至 2026-11-26 采集）提交后没有在
   `replay_catalog/external-evidence.json` 里声明，`tools/provenance_gate.py --check` 报违规。
   已按各自文件里的 `captured_at` / `kind` 补声明，现为 195 行、citability 与文件一致。
2. **CRLF 污染**：`core.autocrlf=true` 把 `src/agent/experiments/fixtures/shipped_bytes/valve_off_base_main.py`
   在检出时改写成了 CRLF（blob 本身是 LF），契约测试 `test_shipped_byte_fixtures` 因此失败。
   已从 blob 还原为逐字节 LF。

归档后全量测试：**1,857 passed / 5 skipped / 0 failed**（`--basetemp` 指向仓库外的干净目录）。

五个 skip 是设计如此，不是坏掉：`test_oss_layer_graft`、`test_v45_commitment_finance`、
`test_oss_v39_module_composition` 依赖 `.scratch` / `.research` 里的机器本地捕获，
这些捕获已进 `research-scratch-2026-12.tar.gz`，工作区里不再有，测试按 skip 处理。

**冷恢复演练（2026-12-02 实际执行过，不是计划）**：在 `D:\tmp_restore` 用
`all-refs-2026-12-02.bundle` 冷克隆 → 解开 `research-scratch-2026-12.tar.gz` →
用同一批测试跑一遍，结果 **1,861 passed / 1 skipped / 0 failed**。多出的 4 个通过项正是上面那四个
依赖本地捕获的测试，说明"解包后放回 `.scratch/` 与 `.research/`"这条恢复路径是通的。
剩下的 1 个 skip 是 `test_oss_layer_graft` 里的 v53 捕获，它从未进过 `.scratch/.research`，属真正的机器本地件。

归档前的四个失败项定位如下：两处是给 pytest 传仓库内 `--basetemp` 造成的路径判据假阳性
（路径类契约测试要求临时目录在 checkout 之外），另两处即上面提到的证据闸门与 CRLF。
复用同一个 `--basetemp` 目录重跑还会额外产生 19 个 collection error，也是同一原因，换新目录即消失。

演练还暴露出一个真问题并被修掉：注册表里两行"诚实留空"（`56700358`、`56714553` 归档已失）
违反了仓库自己钉的两条不变量——"每行必须带完整哈希""未被指名的 incumbent 不得存在"。
处理方式是**撤掉那两行、只在台账里留`UNRECOVERABLE_NO_LOCAL_ARCHIVE`**，而不是放宽门禁。

### 5.1 台账与注册表补登（2026-12-02）

比赛期最后一节治理缺口（`PERSPECTIVES_ANALYSIS.md` §18.10 自己写下的）在这里补完：
`2026-09-29T17:40Z` 至 `2026-09-30T22:59Z` 的五次上传此前没有台账行、没有 `sub/` tag、也没有注册表行。

| 提交 | 现状 | 依据 |
|---|---|---|
| `56683565` | 台账行已补；注册表本已有行（与 `56662072` 同字节） | 三项哈希与 `dist` 归档逐位相符 |
| `56700358` | 台账行已补，标 `UNRECOVERABLE_NO_LOCAL_ARCHIVE` | 归档不在 `dist/`，文件名只给出载荷前缀 `03165654e70b` |
| `56714553` | 同上；唯一留存物是 32 局回放 | `replay_catalog/submissions/56714553.json` |
| `56720725` | 台账行 + 注册表行；**归档已入库**；`restore_eligible: true` | 三项哈希 + `fingerprint_v1` 现算 |
| `56720825` | 同上 | 与上一发第一 seed 指纹相同、第二 seed 不同（符合"只改 coop"） |

`current_incumbent_artifact_id` 由 `null` 改为 `ART-HARVEST-LEDGER-DEADSTOCK-547E5C2E27C4`
（显示队分的那一件）。这不是晋级，是归档指定：比赛已截止，不会再上传。改完后
`submission_guard` 对该字节返回 `allowed: true`，此前它对任何恢复请求都拒。
`anchor_submission_ids` 同时更新为终评两支 `56720725` / `56720825`（原值停在 2026-09-20）。

注册表条数：36 → 38（只增加两行完整可核验的；两条无归档的**不建行**）。
台账的"带哈希行"计数从 15 变 18，`tests/t0_contract/test_artifact_recoverability.py` 的钉子同步更新。
`tests/t0_contract/test_evaluation_tools.py` 里"注册表不得指名 incumbent"那条断言，改为
"被指名者必须可恢复、且策略文字说明指定用途"——这是本次唯一的门禁语义变更，理由写在测试注释里。

## 6. 停机开关

两个 Windows 计划任务会在清理后重新灌满缓存，已置为 `Disabled`：

| 任务 | 原节奏 | 恢复命令 |
|---|---|---|
| `Kaggriculture Competition Observer` | 每 8 小时一次 | `Enable-ScheduledTask -TaskName 'Kaggriculture Competition Observer'` |
| `KaggricultureOSSKernelScan` | 每 8 小时一次 | `Enable-ScheduledTask -TaskName 'KaggricultureOSSKernelScan'` |

## 7. 取回方法

```bash
# 全部历史与分支
git clone D:/project/kaggriculture-archive-2026-12/all-refs-2026-12-02.bundle kaggriculture-restored
git bundle verify D:/project/kaggriculture-archive-2026-12/all-refs-2026-12-02.bundle

# 某一局原始回放（包内路径为 objects/<uuid>/episode-<id>-replay.json）
tar -xzf D:/project/kaggriculture-archive-2026-12/observer-raw-replays-2026-12.tar.gz objects/<uuid>/

# 研究过程产物（恢复时落在当前目录，路径为 .scratch/ 与 .research/）
tar -xzf D:/project/kaggriculture-archive-2026-12/research-scratch-2026-12.tar.gz

# 重新下载回放（网络允许时，比重建缓存更快）
.venv/Scripts/python.exe tools/observe_competition.py run --workspace D:/project/Kaggriculture
```

`state.json` 保留了每局的 `episode_id`、`sha256`、`source` 命令，所以即使不碰归档包，也能按 id 从 Kaggle 重下并核对哈希。
