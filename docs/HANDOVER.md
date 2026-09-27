# Kaggriculture 接手入口（冷启动：只读这一份就能动手）

> **owner**：本文件。单一职责＝接手方（人或模型）动手前必读的唯一入口。
> **更新触发**：入口顺序、常驻仪器、制度或操作者裁定发生变化时。**出现一次新读数不构成更新理由**——
> 读数住在它自己的产物文件里（§2）。
> **生命周期**：长期，终评后并入 `docs/EXPERIMENT_HISTORY.md`。旧正文（2026-09-26/27 的治理记录、
> 工具与制度审计、卫生清单）已原文迁到 `docs/EXPERIMENT_HISTORY.md` 末尾，其中被更正的论断保留原样。
> **本文件不含**：研究状态与路线规格（`docs/ROUTE.md`、`docs/RESEARCH.md`）、契约与门禁（`AGENTS.md`）、
> 重测黑名单（`docs/CLOSED_AXES.md`）、工具地图（`docs/BLUEPRINT.md` §4.1），**也不含任何当前读数**——
> 读数一律现查（§2 给出命令与产物路径）。**不要再建第二份入口文档，也不要把读数抄回本文件。**

## 0. 四条先读（违反任何一条都会产出假结论）

1. **榜分不能判断包强弱**。已判负的记录：两个在槽包的配对差只有 **8 金币/簇**，榜分却差 **311 分**
   （第52卡，`docs/RESEARCH.md`）；而"榜分 1400 的包 held 胜率 0.725／榜分 1750 的包 held 0.275"是同一屏读数
   （`replay_catalog/references/` 里最新一份 `live_slot_strength_panel_*.json`）。
   判断强弱只看**逐局 W/D/L 与同种子配对现金差**；`publicScore` 只用于记账。
2. **唯一还能改变官方名次的动作，是截止时刻 latest-two 槽里放哪两支**。其余把手已全部带数字量过：
   `docs/CLOSED_AXES.md` §一–§四 共 **146 条判负行**（现查 `grep -c '^| ' docs/CLOSED_AXES.md` 读 183＝含 6 行表头，
   另有 §五 20 条证据治理与 §七 11 条"未判定"，那两类不是判负），覆盖生产量、市场卖法、学习件、
   开源件四条通道，资助线 ＋2,000 金币/簇以上**没有任何一条内部手柄过线**。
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

```
python tools/kaggle_cli.py competitions submissions -c kaggriculture --csv > .scratch/subs.csv
python tools/kaggle_cli.py --timeout=180 competitions leaderboard kaggriculture -d -p .scratch
python tools/submission_episode_snapshot.py --submission-id <id> --submission-id <id> ... --out .scratch/snap.json
python tools/live_slot_strength_panel.py --submissions .scratch/subs.csv --snapshot .scratch/snap.json --dist D:/project/kaggriculture/dist --out replay_catalog/references/live_slot_strength_panel_<UTC>.json
```

- **在槽的两支**＝`docs/SUBMISSIONS.md` 台账的最新两行；**队分**＝这两条的榜分取较大（实测与榜单行吻合）。
- 面板产物给：公开局数、held 胜率（最近 40 场）＋se、终身胜率、中位差、攒局速度、距最后一局的小时数。
- **引用其中任何一条都要带上文件名里的 UTC 时刻**（`AGENTS.md` 证据时效节；缺时刻的引用不成立）。
- 已出槽的包读数是**冻结值**，与活读数不可互排（第52卡与槽位读数陷阱各记录一次）。

**再上传的算术（本阶段最大的操作风险）**：在最新一行之上再传 1 支 ⇒ 挤出当前"次新"那条，队分变成
`max(新值, 当前最新那条)`；连传 2 支 ⇒ 把当前最新那条也挤掉。所以"传不传"必须连着"槽里留谁"一起判：
**槽位内容归操作者，本文件不下指令。**

## 3. 三条度量红线（每条都有翻车记录）

1. **跨时刻的榜分相减没有因果含义**；唯一可信比较是**同刻 cohort**（2.45 小时复测：只有当时在槽的两包动了分，其余 43 包一分未动）。
2. **单带次只读符号，不读幅度**。500 金币/簇是实测分辨率地板（250–500 段跨带同意率 53%＝等于猜）；
   要把 500 金币的效应钉到 2 个标准误需约 **9 个带次（≈144 簇、每次比较≈4,600 局）**。
3. **胜负是后段才定的**：日 5/10/15/20/25 现金与终局现金的秩相关 **−0.048/0.165/0.347/0.611/0.834**
   ⇒ 价值标签放**日 20+**，早于日 10 的定价没有依据。

## 4. 冲刺制度（依据 `AGENTS.md` 的 **Sprint regime**；制度正文不在本文件里）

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
| 天梯／面板 | `oss_ladder.py` → `oss_panel_edge_statistics.py` | 实测吞吐 **≈91 局/分钟 @14 worker**（14 支两两 91 对＝1,456 局跑完 16 分钟，0 错 0 非法）；**不指定带次时它用自己那份历史带**，那份带缓存里已有约 7,900 行而 `check_seed_band_free.py` 看不见 ⇒ 不能当"未见带"用 |
| 选种子带 | `check_seed_band_free.py` | 秒级；真源 `src/agent/experiments/prereg/seed_registry.json`；未登记的带见 §6 |
| 上传前最后一道闸 | `submission_guard.py` | 秒级；包哈希＋`fingerprint_v1`＋latest-two＋restore 五条件 |
| 证据可引用性 | `provenance_gate.py` | 秒级；条数由 `--report` 打印。另有一批零引用不可引件住在 `replay_catalog/references/uncited/`，那里只放不能引也不能回填的文件 |
| 入口文档的指针完整性 | `handover_pointer_check.py` | 秒级；把入口文档引用的每条路径分成已提交／未提交／只在某个 ref／正文自己声明它不存在，并**逐条验证 `docs/CLOSED_AXES.md` 的出处定位符**（小节号是否存在、产物是否在某个 ref 上、是否还有人用会漂的行号锚） |
| **以往实验结果在哪里**（别重做，先取回） | `decided_card_landing_audit.py` → `unlanded_evidence_index.py` | 秒级；实测已判定 155 张卡里 **45 张**的预注册/逐臂产物不在 main，索引给每张一条 `git show <ref>:<path>`，且实测**没有一张是彻底丢失的**。清单产物 `replay_catalog/references/unlanded-evidence-index.json`（内部账，不可当证据引用） |
| 回放编目 | `replay_catalog.py`（`replay_io.py` **是库不是命令**） | 秒级；audit 需要 manifest 与 raw 根两个参数，**空清单不再报 OK** |
| 第三方观察池的下载与**退出** | `observe_competition.py` | 体积与可回收量用 `status` 和干跑现查，**不要引用文档里的旧体积**；`cleanup` 默认干跑；裁切参数见下段 |
| 语料抽取（路线的数据面） | `episode_corpus_tiering.py` | 每日 ≈647 局／≈21.45 GB（全档案实测 40,306 局）；**抽取件住 `.research/`（gitignored），只有派生证据才提交** |

**回放的退出与抽取件的存放**：合同在 `docs/REPLAY_GOVERNANCE.md` 的"抽取件存放地与语料循环的自限参数"一节，
要点三条——① 解出的逐位行与日档案住 `.research/`（gitignored，**默认不可引用**），要引用先派生成
`replay_catalog/references/` 或 `results/` 里带 `captured_at` 的文件；② 循环必须自我回收：下载→抽取→
逐局验证→验证通过才删原始→`replay_budget.py check`；③ 裁切参数必须**显式给**
（`observe_competition.py cleanup --retention-days 3 --cache-gb 2 --free-gb 60`；默认 7/8/15 在本池当前体积下回收 0）。

三个必踩过的坑：**入口按位置解析**（任何 `from main import agent` 都看不见 SUB-001 那类缺陷，用
`kaggle_environments.agent.get_last_callable`）；**`PYTHONHASHSEED=0` 必须在子进程启动前设**（函数体内设是空操作，24 个工具这么写过）；
**同名开源包的"层"不能按 `def agent` 数**（v53 真入口是 `_e363_agent`、population 是 `v15_submission_entry`）。

## 6. 种子带：真源在 registry，未登记的住在这里

跑前 `python tools/check_seed_band_free.py --strict --band <LO-HI>`（退出 3＝已被占）。**正式登记归操作者**
（写进 `src/agent/experiments/prereg/seed_registry.json`）。已消费但尚未登记的带次列在
`replay_catalog/references/seed-bands-consumed-pending.json`——`check_seed_band_free.py` 看不见那个文件，
所以在操作者并入之前，任何接手方都必须把里面列的带当"已用过"，否则所谓"第二条独立带次复现"是假的。
探针 seed 一律避开登记带；曾有冒烟 seed 混进正式带，把 8 簇读成 9 簇。

## 7. 不归接手方的四件事（缺一句就别动）

| 动作 | 现状 | 需要操作者给的东西 |
|---|---|---|
| `git push`（领先多少：`git rev-list --count origin/main..HEAD`） | 未授权。**推之前 `origin/main` 上没有 `docs/ROUTE.md`、`docs/CLOSED_AXES.md` 和 Sprint regime**，所以任何新分支只能从本地 handover 提交（tag `baseline/handover-ready-20260927`）开，而不是从 `origin/main` 开——`AGENTS.md` 那条"从最新 fetched origin/main 建分支"在未推送期间按此执行 | 一句"push" |
| 上传/换槽 | 沙箱不自动上传；面板只给方向 | 一句"传 X／不传"，命令由我给出后由操作者执行 |
| `restore_eligible` 翻旗（latest-two 安全锚） | 现查：`grep -c '"restore_eligible": true' replay_catalog/submission_artifacts.json`；归档件的哈希逐位验证由 `tests/t0_contract/test_artifact_recoverability.py` 做 | 指定翻哪 2–3 行（我没有替你翻） |
| 4 张老卡无判定 | `day_option_compiler`/`e6_opp`/`opening_book`/`opening_book_prefix` 的档案里**给不出可引用的判定原话**；`tools/card_verdict_backfill.py` 已改成"不能原话引用就不写"。这就是 `pytest` 剩的那 1 红 | 要么手写原话，要么明确授权给"约定之前的卡"加显式豁免（＝改门禁） |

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
会静默使用它自己那份历史带，那份带在缓存里已有约 7,900 行而 `check_seed_band_free.py` 看不见（§5 已警告）。
**归档正文断档是制度选择不是丢记录**：`docs/EXPERIMENT_HISTORY.md` 的日期节按新在前排列，`grep -n "^### 2026-09-" docs/EXPERIMENT_HISTORY.md | head -1`
读到的是 `### 2026-09-20`，09-21 之后没有新节，`docs/history/*` 对 09-24…27 是 0 条；这两周的判定住在 `docs/RESEARCH.md` 与 `docs/CLOSED_AXES.md`，
逐臂产物按 §5 那条取回命令拿。Sprint regime 暂停的正是"实验历史索引"这道手续。
