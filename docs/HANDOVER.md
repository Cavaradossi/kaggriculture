# Kaggriculture 接手入口（冷启动：只读这一份就能动手）

> **owner**：本文件。单一职责＝接手方（人或模型）动手前必读的唯一入口。
> **更新触发**：每次实际上传、每次现查出读数、每次分支位或门禁状态变化。
> **生命周期**：长期，终评后并入 `docs/EXPERIMENT_HISTORY.md`。旧正文（2026-09-26/27 的治理记录、
> 工具与制度审计、卫生清单）已原文迁到 `docs/EXPERIMENT_HISTORY.md` 末尾，其中被更正的论断保留原样。
> **本文件不含**：研究状态（`docs/RESEARCH.md`）、契约与门禁（`AGENTS.md`）、重测黑名单
> （`docs/CLOSED_AXES.md`）、工具地图（`docs/BLUEPRINT.md` §4.1）。**不要再建第二份入口文档。**

## 0. 四条先读（违反任何一条都会产出假结论）

1. **榜分不能判断包强弱**。同一时点实测：`56445007` 榜分 **2533.1** 而逐局胜率 **0.4861**（180 局）；
   `56575557` 榜分 **1438.9** 而最近 40 场 held 胜率 **0.725**、中位差 **＋4,464 金币**。
   判断强弱只看**逐局 W/D/L 与同种子配对现金差**；`publicScore` 只用于记账。
2. **唯一还能改变官方名次的动作，是截止时刻 latest-two 槽里放哪两支**。其余把手已全部带数字量过：
   `docs/CLOSED_AXES.md` 183 行判负覆盖生产量、市场卖法、学习件、开源件四条通道，
   资助线 ＋2,000 金币/簇以上**没有任何一条内部手柄过线**。
3. **主路线已由操作者点名（2026-09-27T11:55Z）**：开源基座 ＋ TOP 选手回放训练的**后段决策头**，
   其余方法/手段/路线为它让路。唯一就绪卡＝`docs/RESEARCH.md` §4.18
   `CARD-OSS-BASE-TOP-REPLAY-RL-20260927`（class `PRODUCTION_CANDIDATE`，合同 `docs/PROBLEM_MAP.md` 的
   `BASE-RL-01`）。**RL 的 15 个形式化字段（agent／environment／observation／action／reward／return／γ／
   policy／value／transition／termination／exploration／learning algorithm／hyperparameters／evaluation）、
   门链 G0-G3、算力与停止条件、数据合同与泄漏控制，全部在**
   `src/agent/experiments/prereg/oss_base_top_replay_rl_20260927.json`，由 `tools/validate_research_card.py`
   判 VALID。开工读这三处，不要靠对话复述；未定项（挂载点、日窗、θ 维度、抽取件存放位置）就写在卡里。
4. **开任何新卡之前先查 `docs/CLOSED_AXES.md`**。找到带数字的判负行 ⇒ 必须说明你的差异在哪一层、
   且该差异能改变结论，否则这张卡不该开。

## 1. 身份与不会过期的事实

| 项 | 值 | 来源 |
|---|---|---|
| TeamId / 队名 / 用户 | `16658365` / `OnlyFarms` / `hoowoo`（旧 `TeamNames` `Hoo Woo` 仍是我方；展示名 `CavaradØssi` **不是队名**） | `replay_catalog/references/operator-identity.json` |
| 生产入口 | 根 `main.py`＝shop-router-0909，按前两家店选 13 盘磁带、终局清算；随包 `actions.json`＋`LICENSE.txt` | `docs/BLUEPRINT.md` |
| 引擎钉 | `kaggle-environments==1.32.7`，`kaggriculture.py` SHA-256 `bc8a5487…e653e` | `docs/COMPETITION_OVERVIEW.md` |
| 截止 | **2026-09-30 23:59 UTC**（北京 10-01 07:59）；每日配额 5 次 | 同上（引用前重看现查日期） |
| 终评口径 | 取最后两条 tracked 提交，截止后约两周继续攒局做一次 Bradley-Terry 锦标赛；队分观测为两条取较大 | `docs/COMPETITION_OVERVIEW.md` §1,§4 |
| 事实会不会过期 | **引擎事实不过期**（定价式、商店节奏、地价、`maxMarketOrdersPerTurn=10`、共仓 100 格）；会过期的是对手池与榜面读数 | `AGENTS.md` 证据时效节 |

## 2. 槽位现状（现查于 2026-09-27T08:54–08:57Z；**引用前先重跑，别信本文这屏字**）

队分＝`max(1438.9, 1750.4)＝1750.4`，与榜单行完全吻合。榜单 **Rank 1989 / 10,069 队**；
榜首 `DSM` 3109.8（末次上传 09-26 15:21），第 2 `Boey` 3016.9，第 3 `M & M & P & Q` 3011.7。

| 提交 | 在槽 | 公开局 | held 胜率(最近40场) | 终身胜率 | 中位差 | 现读榜分 | 攒局速度 | 距最后一局 |
|---|---|---:|---|---:|---:|---:|---:|---|
| `56575557` melon 底盘＋population 后程接管 | **在槽（最新）** | 72 | **0.725**（se 0.071） | 0.819 | **＋4,464** | 1438.9 | 3.23/时 | 1.26h，**还在涨** |
| `56506987` nb2 2965-hybrid | **在槽（次新）＝当前带分的那条** | 407 | **0.275**（se 0.071） | 0.394 | **−424.5** | 1750.4 | 5.10/时 | 0.79h，**还在跌** |
| `56506970` nb1 shepherds-ledger | 已出槽 | 291 | 0.3375 | 0.419 | −64.5 | 1923.0（已冻 23.7h） | — | 出槽即归零 |
| `56401279` v53-opening-signature | 已出槽 | 142 | 0.688 | 0.817 | ＋493 | 2306.6（已冻 141.9h） | — | 冻结读数**不可与活读数互排** |
| `56445007` pipe18 | 已出槽 | 180 | 0.2875 | 0.486 | −217 | 2533.1（已冻 102.5h） | — | 同上 |
| `56207467` v40（09-13 上传后已停） | 已出槽 | 111 | 0.900 | 0.937 | ＋26,608 | 1895.7 | — | **异常件**：held 最高却停在 312 小时前，引用前单独查 |

**算术要点（本阶段最大的操作风险）**：再上传 1 支 ⇒ `56506987` 出局，队分变 `max(新值, 1438.9)`；
连续上传 2 支 ⇒ 把 `56575557` 也挤掉。`56575557` 的 held 0.725 说明它仍在往上爬，而带分的
`56506987` held 0.275、中位差 −424.5 已 407 局，在往下走。
**槽位内容归操作者，本文件不下指令。**

重跑（只读，一次约 3 分钟，输出落 `replay_catalog/references/live_slot_strength_panel_<UTC>.json`）：

```
python tools/kaggle_cli.py competitions submissions -c kaggriculture --csv > .scratch/subs.csv
python tools/kaggle_cli.py --timeout=180 competitions leaderboard kaggriculture -d -p .scratch
python tools/submission_episode_snapshot.py --submission-id <id> --submission-id <id> ... --out .scratch/snap.json
python tools/live_slot_strength_panel.py --submissions .scratch/subs.csv --snapshot .scratch/snap.json --dist D:/project/kaggriculture/dist --out replay_catalog/references/live_slot_strength_panel_<UTC>.json
```

## 3. 三条度量红线（每条都有翻车记录）

1. **跨时刻的榜分相减没有因果含义**；唯一可信比较是**同刻 cohort**（2.45 小时复测：只有当时在槽的两包动了分，其余 43 包一分未动）。
2. **单带次只读符号，不读幅度**。500 金币/簇是实测分辨率地板（250–500 段跨带同意率 53%＝等于猜）；
   要把 500 金币的效应钉到 2 个标准误需约 **9 个带次（≈144 簇、每次比较≈4,600 局）**。
3. **胜负是后段才定的**：日 5/10/15/20/25 现金与终局现金的秩相关 **−0.048/0.165/0.347/0.611/0.834**
   ⇒ 价值标签放**日 20+**，早于日 10 的定价没有依据。

## 4. 冲刺期只保留 7 条流程（`AGENTS.md` 的 time-scoped relaxation 指向这里）

① branch-per-card＋一卡一次 commit＋commit 后验父提交；② `boundary_scan.py`＋`package.py`（SUB-001）；
③ 晋级门＋冻结 promotion control；④ OSS 语义去重＋`submission_guard`；⑤ latest-two 安全锚；
⑥ 上传即补 `docs/SUBMISSIONS.md` 行＋`sub/` tag；⑦ `SATURATED_NO_RESOLUTION`＋种子带登记。
**被暂停的**：预注册九字段（只留"唯一变化/冻结对照/停止条件"）、实验历史九字段索引、文档 ownership 手续、
STALE 重采样、capability 三态、Hot/Warm/Cold 与压缩护栏、里程碑提交上限与命名规范。
**暂停永不覆盖**：`AGENTS.md` 的 Non-negotiable runtime rules 与 Verification 里的发布门。

## 5. 动手会用到的东西（13 把仪器的职责与命令在 `docs/BLUEPRINT.md` §4.1，这里只给算力和坑）

| 要做的事 | 用什么 | 实测耗时/规模 |
|---|---|---|
| 跑全量验证 | `pytest -q`（现况 **1,449 通过／1 已知红**，见 §7）；`tools/boundary_scan.py`；`tools/smoke720.py`；`tools/package.py` | 全量 **165 秒** |
| 配对强度判定（adopt/kill 唯一正门） | `tools/winrate_gate.py --mode file --seeds …`（**种子带必须显式给**，默认带已删） | 见下条 |
| 天梯/面板 | `tools/oss_ladder.py allpairs --only …` → `tools/oss_panel_edge_statistics.py --band … --subject …` | 14 支两两 91 对＝**1,456 局／16 分钟／14 worker ≈ 91 局/分钟**，0 错 0 非法 |
| 选种子带 | `tools/check_seed_band_free.py --strict <band>`（真源 `src/agent/experiments/prereg/seed_registry.json`） | 秒级 |
| 上传前最后一道闸 | `tools/submission_guard.py`（包哈希＋`fingerprint_v1`＋latest-two＋restore 五条件） | 秒级 |
| 证据可引用性 | `tools/provenance_gate.py --check/--report/--seed` | 秒级；现况 **147 条声明／可引 122／不可引 25**（另 8 个零引用的不可引用件已移入 `references/uncited/`，那里只放不能引也不能回填的文件） |
| 回放编目 | `tools/replay_catalog.py audit`＋`tools/replay_io.py` | 秒级（**空清单不再报 OK**） |
| 第三方观察池的下载与**退出** | `tools/observe_competition.py {run,status,cleanup,parse-replay}`；`cleanup` 默认干跑，加 `--apply` 才删 | 池现 7.85 GB＝248 局 episode（7.72 GB）＋292 notebook；默认参数（保留 7 天／缓存 8 GB／磁盘下限 15 GB）下**回收 0**，收到 `--retention-days 3 --cache-gb 2 --free-gb 60` 时**可回收 87 局＝2.77 GB，保护 161 局** |

**回放退出机制的正确用法**（三件工具只有第一件管这个池）：`observe_competition.py cleanup` 的保护集是
**算出来的**——被跟踪文件引用到的 episode ＋ `state.json` 的 `own_results`（活跃提交的自家局）＋
`pins.json` 里显式钉住的 id，其余按保留天数／缓存上限／磁盘下限裁。
`replay_catalog.py build` 不能指向这个池（`objects/` 混放 episode 与 `kernel-metadata.json`，
strict 发现会拒绝）；`retain_replays.py` 是按**提交台账**分 hot/warm/cold 的，指到池上会找到 0 局。
删掉的局可按 episode id ＋日期括号从官方每日数据集重取（`kaggle datasets download -f <id>.json
kaggle/kaggriculture-episodes-<date>`），所以现在不必为了省磁盘而删。

三个必踩过的坑：**入口按位置解析**（任何 `from main import agent` 都看不见 SUB-001 那类缺陷，用
`kaggle_environments.agent.get_last_callable`）；**`PYTHONHASHSEED=0` 必须在子进程启动前设**（函数体内设是空操作，24 个工具这么写过）；
**同名开源包的"层"不能按 `def agent` 数**（v53 真入口是 `_e363_agent`、population 是 `v15_submission_entry`）。

## 6. 已消费的种子带（今天；正式登记由操作者写进 `seed_registry.json`）

`260927000-260927003`（168 局）、`260927004-260927019`（192 局）、`260927020-260927027`（1,456 局，14 节点面板）。
探针 seed 一律避开登记带；曾有冒烟 seed 混进正式带，把 8 簇读成 9 簇。

## 7. 不归接手方的四件事（缺一句就别动）

| 动作 | 现状 | 需要操作者给的东西 |
|---|---|---|
| `git push`（本地 main 领先 `origin/main` **26 个提交**） | 未授权 | 一句"push" |
| 上传/换槽 | 沙箱不自动上传；面板只给方向 | 一句"传 X／不传"，命令由我给出后由操作者执行 |
| `restore_eligible` 翻旗（latest-two 安全锚） | 0 行 true；19 行归档已逐位验证哈希 | 指定翻哪 2–3 行（我没有替你翻） |
| 4 张老卡无判定 | `day_option_compiler`/`e6_opp`/`opening_book`/`opening_book_prefix` 的档案里**给不出可引用的判定原话**；`tools/card_verdict_backfill.py` 已改成"不能原话引用就不写"。这就是 `pytest` 剩的那 1 红 | 要么手写原话，要么明确授权给"约定之前的卡"加显式豁免（＝改门禁） |

## 8. 已知未修（不阻断，但别让它重新被发现）

`tools/oss_anchor_triage.py:285` 饱和判据写错；`fastsim_gate.py:183` 无条件 `return 0`；
`fastsim_g2_screen.py:37` 用 z 分位当 t；提交的 `tools/fastsim/rollout.exe` 无哈希钉与等价性测试；
`main.py:196` `read_text()` 未带 encoding；`main.py:250-257` 磁带加载失败会静默 720 回合 PASS 且每回合重试；
仓库**没有任何 CI**；`tools/` 313 个脚本里 59 个只活在分支上，约 40 把可复用仪器（含
`recorded_episode_ledger.py`、`market_absorption_census.py`、`closed_channel_check.py`）未合入 main。
