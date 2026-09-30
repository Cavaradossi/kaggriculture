# Kaggriculture 工程化方案（Blueprint）

## Competition observer maintenance

`tools/observe_competition.py` owns bounded incremental CLI collection of our
latest-two replays, recent top-team replays, and dateRun/hotness notebook samples.
This user-authorized engineering maintenance does not execute agents, consume
evaluation seeds, change strategy, infer causal mechanisms, or authorize uploads.
It uses `tools/observer_storage.py` for OS locking, path containment, child memory
limits and private-cache retention. `tools/schedule_observer.ps1` installs an
optional per-user Windows task; it refuses to overwrite an existing task.

Goal bootstrap contract: discover the observer through this document and
REPLAY_GOVERNANCE in the current main checkout. Inspect git status, actual
scheduled-task status and cache freshness; reuse tools/observe_competition.py
and tools/schedule_observer.ps1. Read latest.json/state.json as operational
inputs, not as promotion evidence. Do not depend on a historical branch,
commit, worktree path or assumed task installation state.

Data belongs exclusively to `.research/competition-observer/`: `state.json`
indexes content hashes and retained/evicted raw, `objects/` contains unexecuted
source and replay bytes, `runs/` holds at most 90 operational snapshots, and
`latest.json` is the Goal handoff. `pins.json` has `episode_ids` to protect manual
selections. These are disposable operational records, not new research authority.
Research-selected raw must be pinned and promoted to the existing replay/catalog
contract before citation. Never cite an evicted raw as currently hash-audited.
This cache retires when recurring observation stops; pinned research data must
first be preserved in its owning catalog. Stable operation/retention instructions
belong in REPLAY_GOVERNANCE, checks in TESTING; no new status document is created.

Current scripts collect source hashes and a pending review queue, not a verified
DAG or an automated replay causal review. CLI list rows lack reliable kernel
version IDs: retain lastRunTime and downloaded hashes, leave version_id null.
No downloaded notebook is executed or automatically unpacked into production.

## OSS mechanism inventory

`replay_catalog/references/oss-mechanism-inventory.json` owns the structured
public-code mechanism ledger. It records external OSS lineage as a DAG of
source nodes plus mechanism rows keyed by the authors' own layer names where
available. Each committed revision must carry `captured_at`, `source`, and
`kind`; static author claims, inferred assumptions, probes, ablations, and
closed-loop measurements stay in separate fields.

`docs/OPEN_SOURCE_COMPARISON.md` is the human-readable owner for interpretation
and caveats. `tools/oss_mechanism_inventory.py` is the validation/query tool.
The ledger updates when a new public source is captured, a source hash changes,
a family edge is reclassified, or a mechanism advances along the static →
probe → ablation → closed-loop evidence ladder. It retires when public-code
mechanism mining stops or moves to a different catalog owner registered here.
Rows with `composable=action_sequence` are lineage evidence only and must not
enter stitch experiments.

## Strategy module assembly pipeline

`replay_catalog/references/strategy-module-registry.json` owns the machine-readable
strategy module registry.  This is the durable intake point for OSS mechanisms,
self-developed low-power candidates, and ML/RL/search-derived selectors.  It is
called the **策略模块装配管线** in research prose.  The pipeline is not V39-specific:
V39 is an attribution baseline, while the current productization parent is read
from the registry's `current_local_strongest` row.

`tools/strategy_module_assembly.py` validates the registry and derives three
fail-closed artifacts: a parent/module compatibility matrix, a per-parent
single-module screen queue, and an explicit ordered compose plan.  It never
copies UNVERIFIED public source into production, never mutates root `main.py`,
and never authorizes upload.  Existing mechanism inventory and module
portability JSON remain valid; the assembly registry is an adapter layer over
those older records, not a replacement schema.

Registry statuses are intentionally extensible.  `NOT_TESTED`,
`STATIC_COMPATIBLE`, `RUNTIME_SAFE`, `NONREGRESSION`, `REGRESSED`,
`INCONCLUSIVE_LOW_POWER`, `BLOCKED_INTERFACE`, and
`PRESENT_IN_PARENT` are the initial vocabulary.  Small-n screens may reject
obvious regressions, but an `INCONCLUSIVE_LOW_POWER` row must not be rewritten as
`REGRESSED` or `NONREGRESSION` without the matching evidence.  A module already
present in the selected parent is a parent capability and must not be re-applied
by the composer.

### Research method classification index

`replay_catalog/references/research-method-classification.json` owns the
retrofit classification of completed research cards. It is an index, not a
second research-state source and not promotion evidence. Each row points to
the preregistration and, when present, result evidence; it records the three
orthogonal method fields, the frozen base policy, the unique change, fallback,
classification basis and confidence. Historical verdicts are immutable.

`tools/validate_research_card.py` owns schema validation for new cards. It
accepts legacy cards without the new fields and reports them as
`LEGACY_UNCLASSIFIED`; it fails a new or `PLAN_READY` card that lacks required
classification or method-family elements. Whether a card is current is read
from `docs/RESEARCH.md`, never from the preregistration's own `status` string:
thirteen closed campaigns still carry `PLAN_READY` in their JSON, and
`docs/BLUEPRINT.md` itself states that a `PLAN_READY` in an old record applied
only at the time it was written. A prereg that claims readiness the index does
not back is reported as a stale claim, and only a card the index names is held
to the full schema. The tool must remain backward compatible with existing
preregistration JSON and must not rewrite cards.
The index is updated when a completed card is archived or its implementation
classification is corrected. It may be retired only when its owner is moved
to a successor index with an explicit migration note.

The pipeline updates when a new OSS method is harvested, a self-developed
module reaches a stable interface, a compatibility/safety screen changes a
status, or the current productization parent changes.  It retires only if module
assembly is replaced by a different current owner registered here.

### OSS intake and semantic dedup contract

The reusable OSS intake is deliberately separate from module assembly.  Each
capture first receives source/package hashes, a fixed-probe behavior fingerprint,
and a relationship classification in the lineage DAG.  Exact duplicates and
behavior-equivalent artifacts are suppressed; related behavior families remain
separate candidates until the paired screen establishes that they can be
collapsed.  A score gap between two uploads is a reason to reopen an
equivalence claim, not a mechanism attribution.

Every capture now produces two linked records:

- `direct_candidate`: the complete recoverable package, its exact/behavior
  dedup decision, executable screen, release readiness, and (if actually
  uploaded) submission tag and online observation.
- `module_harvest`: the mechanism inventory for reusable pieces, including
  parent lineage, state/action interface, trigger, fallback, ordering
  constraints, conflict risks, evidence level, and the first falsifiable
  migration test.

The records share source identity and DAG edges but have independent decisions.
`direct_candidate` may be rejected while `module_harvest` remains valuable.
`module_harvest` may not authorize upload and does not convert a whole-package
screen into causal module evidence.

The two reusable workflows are named **OSS-Direct** and **OSS-Compose**:

1. **OSS-Direct** captures, restores, deduplicates, screens, audits, guards,
   uploads, tags, and observes the strongest complete package.
2. **OSS-Compose** harvests modules, tests them one at a time on a frozen
   parent, admits only `RUNTIME_SAFE` or `NONREGRESSION` modules into the combo
   pool, assembles them in explicit order, runs backward ablation, and compares
   the result against the parent, strong OSS controls, and holdout.

The composer must not copy a module already marked `PRESENT_IN_PARENT`, must
not bypass an interface or license block, and must never treat a low-power
screen as proof of non-regression. A failed composition is archived with its
module ordering and conflict diagnostics so a later OSS refresh can reuse the
negative result.

The short operational path is:

`discover -> capture -> extract -> audit -> dedup -> probe -> smoke -> paired
screen -> package/guard -> upload -> tag -> ledger -> convergence`.

The path is reusable for every new OSS refresh.  It must preserve the capture
command, `captured_at`, `kind`, source/main/package hashes, license caveat,
lineage family, paired result, and the exact upload tag.  It is a release
workflow, not a replacement for the research card or the strict promotion
gate.

## Production ownership

The root `main.py` is the production shop-router-0909 policy after
`CARD-OSS-0909-ISOLATED-ADOPT`. `src/agent/` retains the legacy Hungarian
implementation for explicit comparison; its configuration does not configure
production. The displaced King buy 30 / sell 25 control is frozen at
`tests/fixtures/opponents/king-buy30-sell25/main.py`.
`tests/fixtures/submissions/` owns byte-frozen submitted source and `manifest.json`
records source and package identity.
These fixtures are updated only when adopting a different submitted baseline, remain
immutable per submission, and retire only when no supported recovery or regression
check uses them. They are excluded from production packages. No replay or credential
belongs in this directory. `tools/package.py` defaults to `main.py` plus
`actions.json` and `LICENSE.txt`; `--legacy` explicitly packages the legacy
entrypoint and modules.

This migration is an action-preserving work item, not a strategy research card.
King remains a frozen research control at
`tests/fixtures/opponents/king-buy30-sell25/main.py`; Tschinkel remains the
previous safety lineage. Production is shop-router-0909. The displaced King
opening wheat stays buy 30 / sell 25.
Local perturbations of that opening (including buy 16 / hold 0 and buy 32 / hold 5)
are closed: they do not authorize another search or upload. King-family variants
must pass an out-of-family IsolatedFileAgent panel (Tschinkel plus at least one
shelf row whose seed-0-vs-PASS digest differs from King and Tschinkel) before
upload consideration. Beating an in-family clone is not that panel. Historical
submission roles and observations are not rewritten as current online status.
Other behavioral changes still require a separate gate.

> 对齐真源：MODELING.md / COMPETITION_OVERVIEW.md 机制复核 2026-08-11；TESTING.md 风险目录复核 2026-08-11
> 版本追踪：E0 冻结时一并记录 MODELING.md / COMPETITION_OVERVIEW.md / TESTING.md 内容哈希与 `kaggriculture.py` 哈希，供 BUILD_ID 反查与防漂移。
> 适用：单人 + AI coding agent；仅保留技术依赖与门禁，不含开发排期
> 当前机制基线：PyPI `kaggle-environments==1.32.7`，wheel/source SHA-256 `2a1bb862...c4c8f` / `bc8a5487...e653e`；线上 replay 已观察相同 module version。1.32.6 环境只用于历史复现。当前 `.venv` 必须由 `tools/bootstrap_env.py` 创建并由 `tools/verify_engine.py` fail-closed 验证。

## 0. 文档治理与阅读入口

- 根目录 `AGENTS.md` 是不含日期、排名、提交 ID、动态分数和当前策略判断的稳定 bootstrap / 接管契约；coding agent 必须先读它。动态接管状态只写 `RESEARCH.md`，因此不再建立 `TAKEOVER*.md` 或复制型 master prompt。
- `COMPETITION_OVERVIEW.md`：稳定赛事事实；`MODELING.md`：机制模型、证据边界与长期结论；本文件：当前实施契约、依赖、门禁和迁移说明。
- `PROBLEM_MAP.md`：稳定子问题合同，把理论编译为输入、输出、信息边界、oracle、任务指标、预算和依赖；不记录当前实验状态。
- `RESEARCH.md`：唯一的当前研究索引，承接 hypothesis → preregistration → experiment → evidence → decision。gitignored 原始对局在 `replay/`；`replay_catalog/` 只存跟踪清单和派生表。叙事文档不复制大表。
- `CODE_HYGIENE_INVENTORY.md`：legacy Hungarian 树的 KEEP_ARCHIVE / rename 登记，不是现状报告。更新触发：生产路径或 removal-gate 变化。
- `PERSPECTIVES_ANALYSIS.md`：多专家假设生成器，只提出可证伪方向，不记录提交或宣称结论。
- `SUBMISSIONS.md`、`REPLAY_GOVERNANCE.md`、`TESTING.md`、`SUBMIT_CHECKLIST.md`：分别负责上传台账与 artifact 复盘、回放审计、测试契约和出包门禁。
- `CLOSED_AXES.md`：重测黑名单——一条已判负的轴一行，带数字、判定、卡号与出处。**单一职责**：只回答"这条轴量过没有、量到多少"，不承载研究状态（那是 `RESEARCH.md`）也不承载过程（那是预注册与产物）。**更新触发**：任何一张卡写下 `DECIDED_*` 判定、或一条旧依据被撤回时。**生命周期**：长期；终评后并入 `EXPERIMENT_HISTORY.md`，本文件保留为黑名单。**与现有源的关系**：每行的出处列必须是**可解析定位符**（`RESEARCH §小节号`／`产物目录 X`／`产物 文件`／`分支 <ref>`／`按短语现查 RESEARCH`），或者明示证据落点（`main`／`分支（未合入）`）；**禁止行号锚**——2026-09-27 实测 154 处 `R###` 行号锚里 89% 已漂到别的句子，所以整列换掉了。这个约束由 `tools/handover_pointer_check.py` 当场验证（小节号要真的存在、产物要真的在某个 ref 上）。本文件不新造结论。**退役条件**：无（比赛后作为负结果档案保留）。
- `HANDOVER.md`：接手方（人或模型）动手前必读的唯一冷启动入口。**单一职责**：只放"先读什么、当前读数从哪个产物取、哪几件事归操作者"，不放研究状态也不放读数本身。**更新触发**：入口顺序变化、新增/撤换常驻仪器、操作者裁定变化。**生命周期**：长期；终评后并入 `EXPERIMENT_HISTORY.md`。**与现有源的关系**：每一条读数都必须写成"命令或产物路径"，本文件里不出现抄来的当前值（抄来的值一定会过期）。**退役条件**：无（每个新会话都需要入口）。
- `ROUTE.md`：操作者已点名的冲刺期主路线，一次写全（15 个形式化要素、门链、数据合同、预算、停止条件、未定项）。**单一职责**：路线规格；运行状态一律回 `RESEARCH.md`。**更新触发**：操作者改动路线、某道门产生新事实、数据合同变更（挂载点钉死、日窗选定、θ 定型）。**生命周期**：冲刺期与终评期。**与现有源的关系**：它是 `PROBLEM_MAP.md` 里 `BASE-RL-01` 组合合同的字段级实现，取代带日期的预注册 JSON（校验记录留在 Git）。**退役条件**：终评后整体并入 `EXPERIMENT_HISTORY.md`。
- **不建 CHANGELOG.md**。账号/队名变更写入 `replay_catalog/references/operator-identity.json`（单一职责：Kaggle/GitHub 唯一键 vs 可变标签）。更新触发：`kaggle_username`、`team_id`、`display_name` 或 `team_name` 变化。把旧队名追加进 `former_team_names` / `team_name_aliases`。比赛结束且不再匹配历史回放后可退休。当前：username `hoowoo`，TeamId `16658365`，展示名 `CavaradØssi`，队名 `OnlyFarms`；旧 `TeamNames` `Hoo Woo` 仍是我方。
- **历史档案分离**：原 §15 明细与 §16 施工复盘已原样迁入 `EXPERIMENT_HISTORY.md`；不再向 Blueprint 追加日期型流水账。新研究只更新 `RESEARCH.md`，只有改变实施契约、门禁或长期机制模型时才回写本文件或 `MODELING.md`。
- **Git 纪律**：`main` 是当前事实源；短期实验分支统一命名为 `exp/<os>/<topic>`。不重写已推送历史；实验分支必须在一个可审计里程碑合并。一个实验提交至少应成组包含 preregistration、代码、结果 JSON、结论索引；禁止为同一实验拆出“指令 / 中间输出 / 复述”多个 docs-only 提交。线上提交用 annotated tag `sub/YYYY-MM-DD-<slug>-<submission-id>` 追踪；同一包/同一 lineage 的重提保留多个 submission tag，并在 tag message 标明 shared package lineage。额度不是提交 KPI。
- **漏预注册处置**：不得在看到结果后补写伪 preregistration。此类实验标为 `UNREGISTERED_POSTHOC`，保留原始产物并另写结构化 decision；只能否定已测试的具体实现，不能授权晋级、读取 holdout 或关闭整个架构族。
- **远程机器纪律**：Windows/AMD 只运行带 commit SHA 的 `exp/win/<topic>` 实验分支，并把结果 JSON 与命令行参数回传到 `RESEARCH.md`；不得直接改动 `main` 的生产默认参数。过夜作业必须可断点续跑（JSONL 按局追加）、写心跳文件（进程、当前局、开始时刻），并把墙钟写成「局数 × 已测秒/局 × 分割数」，再按约两倍留量。只写 train 局数不算墙钟：`CARD-OSS-0909-ISOLATED-ADOPT` 预注册只报 train 640 局，三门合计约 1920 局，实测约 3 小时。单卡因前提不成立而停止时，机器应接下一条已预注册作业，而不是空转。没有可执行生成器或未读 seed 矩阵时，禁止用旋钮笛卡尔积填满夜间。
- **环境命名与重建**：`.venv` 永远表示当前 main 的默认引擎；`python tools/bootstrap_env.py` 从 `requirements-dev.txt` 装依赖、从 `tools/engine_contract.py` 取引擎版本（`requirements-engine.txt` 只给人和 `conftest.py` 的报错信息看，由 `tests/t0_contract/test_environment_bootstrap.py` 钉住它不漂移；改版本只改 `engine_contract`）。历史复现使用 `.venv-kaggriculture-<version>`，例如 `--historical` 创建 1.32.6。禁止通过移动/重命名 venv 目录升级；venv 内脚本和 `.pth` 可能含绝对路径。所有 `.venv*` 均不进入 Git 或 package。

### 0.1 当前索引与路线档案

`RESEARCH.md` 的 §1/§2 必须直接给出当前状态和组合判断，不能在它们前面堆叠已完成卡。
已决定卡保留结论摘要、证据路径和适用范围后移入档案；当前页只保留活动卡、阻塞项和必要的最新交接。
动态分数只在需要比较时记录带来源、时间的观察，不为每次轮询追加正文。

| 载体 | Owner / 单一职责 | 更新触发与生命周期 | 与现有来源的关系 / 退役条件 |
|---|---|---|---|
| `EXPERIMENT_HISTORY.md` | 研究记录维护者；路线、时间与旧章节号的检索入口 | 卡片决定或原记录迁移时更新索引；记录追加，解释可纠正 | 不维护当前状态；指向下面的完整原文；停止支持历史复现后才可整体冻结 |
| `docs/history/{planning,selector,learning,market,oss,foundation}.md`（只有这六卷；`submissions` 与 `tools` 两个 lane 有意不设卷，它们的真源分别是 `SUBMISSIONS.md` 每上传一行与本页 §4 的工具合同，见 `EXPERIMENT_HISTORY.md` 路线索引里的理由） | 同一维护者；按方法路线保存完整历史记录 | 决定后追加，不覆盖旧决定；每条保留来源、稳定锚点和证据路径 | 是 `EXPERIMENT_HISTORY.md` 的分卷，不是新的研究授权源；旧文中的“当前”、排名、`PLAN_READY` 和指令只适用于原记录时点；不再保留对应证据时先登记退役原因 |
| `docs/history/migration-manifest.json` | 文档维护者；证明本次原文迁移无损 | 仅记录迁移时两份源文档及逐段的内容哈希、顺序、目标锚点；该批次封存 | 内部文档完整性清单，不是外部观察或实验结果；未来迁移使用新批次，不重写此批次 |
| `replay_catalog/external-evidence.json` | 证据维护者；声明 `references/` 里哪些文件是对外观察、各自现在能不能引用 | 每次在 `replay_catalog/references/` 增删或修复文件都要同步；`citable=true` 不由本行自证，`tools/provenance_gate.py` 会重读文件字节核对 | 只登记可引用性，不复制证据内容；`--check` 不过即视为该轮结论未做来源核验；当全部行都可引用且分类器覆盖整目录时可退役 |
| `replay_catalog/references/insight-*.json` 与 `v53-weedlag-replay-diagnostic-20260921.json` | 证据维护者；保存本轮方法采集与描述性回放诊断的来源、哈希、适用域和反证 | 每批观察单独冻结；更正标明原因，不把登记时间当原始捕获时间 | 分开保存 OSS、论坛、top-tier、自身提交证据；当前判断仅在 `RESEARCH.md`。不是预注册实验、发布 catalog 或新研究授权；原始证据失效时停止引用，后续正式研究引用合格的冻结数据集 |

路线分卷允许一条记录横跨多个问题：原文只存一次，索引交叉引用；不要为每次实验另开一份日期文件。
本次迁移保留旧 `RESEARCH.md` 的未提交 V53 备注；移位不表示原历史结论获得重新验证。
维护检查包括：源文逐段哈希可重建、链接/锚点存在、当前页活动卡状态唯一、时间性观察与稳定合同分离。
旧 §15/§16 等引用从历史索引的“旧章节定位”跳转，禁止把档案中的待办当成当前命令。

`PROBLEM_MAP.md` 只有在子问题边界、接口、oracle、指标族、预算等级或依赖关系发生持久变化时更新。它与 `MODELING.md` 不重复推导公式，也不得追加提交分数、实验日志、当前参数或阶段施工记录；当前实例统一由 `RESEARCH.md` 的研究卡片引用。比赛结束或问题合同迁入通用基准库后，该文件可退休。

Git ref 只使用以下命名：

- `main`：唯一集成事实源和 GitHub default branch；不再保留 `master` 或第二条集成分支。
- `exp/<os>/<topic>`：短期活动实验，`<os>` 为实际运行机器 `mac` 或 `win`；决策完成后删除分支。
- `archive/<os>/<topic>`：含独有失败/基础证据的完成 campaign annotated tag；没有独有提交的已合入分支直接删除。
- `sub/YYYY-MM-DD-<slug>-<submission-id>`：每次实际上传的 annotated tag；重复上传仍各有一个 tag。
- `baseline/<name>`：长期可复现基线 tag。

本次历史迁移仅在缺少 manifest 时采用机器归属推断：只存在本地且并非远端拉取的旧分支记为 `mac`；来自远端 campaign 的旧分支记为 `win`。新实验不得靠该推断，必须在 branch 名与 prereg 中显式登记。已发布 commit 不为翻译 message 而重写 hash；以下英文别名是关键旧提交的规范引用，新 commit subject/tag message 一律使用英文：

| Commit | Canonical English description |
|---|---|
| `bac000f` | `docs: repair documentation, backfill experiment results, and remove false-green claims` |
| `fd20fc2` | `docs: align town mechanics with Kaggriculture 1.32.6` |
| `fbd29c3` | `docs: align modeling and land constraints with the 1.32.6 engine` |
| `3566dc3` | `docs: adopt submission tag naming and rename final evaluation terminology` |
| `9102724` | `experiment(q53): implement the event-trace harness and pass smoke` |
| `662e68b` | `fix(q53): repair root-path resolution and rebuild the 38/26 strata` |
| `4c2d56a` | `prereg(q54): approve ablation and correct the incumbent binding` |
| `fc2c60c` | `record(q53-q54): document clean verification and ablation results` |
| `6bc84f8` | `govern: align incumbent lineage and q53-q54 evidence boundaries` |

## 1. 硬约束（来自 OVERVIEW，工程必须服从）

- 时限：`actTimeout=1s`/回合；整局 `remainingOverageTime=60s` 初始储备（**非每回合预算**）；约 1.6 vCPU / 6.5 GiB RAM / 8 GiB HDD。该约束只作用于提交热路径与蒸馏学生（`online-budget`）。`tools/` 中的 teacher 编译、反事实 rollout 与计划搜索为 `unbounded-offline`，不得用本条反向裁剪教师。
- 提交物：根目录 `main.py` 暴露 `agent()`；多文件打 `tar.gz` 且 `main.py` 在压缩包根；≤100 MiB；线上路径 `/kaggle_simulations/agent/`。
- 封闭性：评测期 **禁 ingress/egress** → 代码/参数/数据随包序列化；线上禁首次构建大表、导入未用重型框架或 JIT warm-up。
- 版本：最近 2 次提交进 BT 终评；每日 ≤5 次提交（额度为官方上限，不是必须用满的 KPI；采用 incumbent/challenger 轮换）。
- 不可变竞赛事实（仅作备注，非计划）：Join 须 **09-23 前**接受规则；最终提交 **09-30** 截止。
- 资源事实：10×10 农场、5×5 象限按 `NE → SW → SE` 解锁；锁地可通行但 tile 操作为 no-op；shed 非种子容量 100；`SELL` 只从 shed 出货；shed 满会阻断 `BUY_PRODUCT/BUY_ANIMAL`；`maxMarketOrdersPerTurn=10`；开局资金 3,000。
- 随机性边界：商店解锁对固定 seed **且空地轨迹相同**时可复现，供本地 benchmark 枚举。日终先对两边空地生杂草，再用同一随机流抽商店；策略改变空地数量可能改变后续商店。seed 不暴露给线上 agent，线上规划只能读取已公开的 `town.unlocked_shops`。

## 2. 核心原则（防过度工程）

1. **单一账本生成源**：所有数值由 `ledger/core.py` 纯函数生成，禁止手算静态表当新真源（MODELING §3.6）。
2. **消费门禁先行**：未 verified 机制不得折成无条件单点 ROI；CAP 翻转为 verified 后必须**重建账本行**才可消费（§6）。
3. **Pin 纪律**：`kaggle-environments` 版本 + `kaggriculture.py` 哈希在 E0 冻结；capability 结果绑定 `(env 版本, 源码哈希)`。
4. **离线构造、受限线上执行**：查表、规则、固定参数小模型和混合策略均可作为候选；用实际包测延迟、整局预算与 fallback。当前查表入口不限定未来算法族，线上禁止训练与搜索。
5. **真源链（冲突时调查而非盲信）**：遵循 `AGENTS.md`：pin 环境行为与确定性测试、源码与配置、带来源的已审计回放、官方规则与 staff 声明、叙事文档。先查版本与测试前提，不把模型文档放在引擎或审计证据之前。
6. **显式"不做"清单**（§12）。
7. **Corner-case 目录**：详细用例、属性测试和 fuzz 域以 `TESTING.md` 为唯一目录；本文 T0–T6 只定义验收层级和提交门槛。

## 3. Legacy Hungarian 模块契约（对齐 MODELING §7）

本节只描述显式 `legacy_main.py` 入口。King 的接口为根 `main.py` 中的
`agent(observation, configuration)`；动作序列与市场样本内嵌于单文件，
不读取 legacy 参数、账本或预算文件。King 原提交中的函数对象捕获顺序保持不变。

```text
observation
  -> state_parser + capability profile
  -> ledger + opponent_intervals
  -> planner_day / cached plan
  -> scheduler_turn + local repair
  -> market_planner Top-10 + safety_layer
  -> schema-valid action
```

| 模块(文件) | 输入 | 输出 |
|---|---|---|
| `state_parser.py` | observation, env 版本 | 规范化公开/私有状态 |
| `ledger/core.py` + `ledger/timeline.py` | 状态、候选产量、显式订单/入仓日程、情景、`opponent_intervals` | schema v1 时间线逐回合重放买后报价、同价锁步、town、现金、shed 与 Top-10；组合层输出 `binding_constraint` / `clearable_revenue_per_tile` / `clearable_revenue_per_action` / 各约束松弛量 / 逐日现金路径 / 终局余额 / `sale_timing_value_gap` / `latest_commitment_day`（MODELING §3.6 / §4.3 / §5.1）；路线保留 lower/nominal 界与 `uncertain` 标签 |
| `opponent_tracker.py` | 公开农场、余额、市场变化 | `WHEAT`/`FERTILIZER` 供给/库存区间；实验消费者可开关且生产默认关闭，**非粒子 belief** |
| `planner_day.py` | 账本、`opponent_intervals`、缓存 | 目标/配额/deadline/计划 |
| `scheduler_turn.py` + `routing.py` | 计划、单位、地图、每单位私有背包 | farmer/hands 单位动作；生产用 `hungarian`（`strategy.json:routing_mode`，已晋升，见 MODELING §8.4 / SUBMISSIONS），`legacy` 保留为回退模式 |
| `market_planner.py` | 配额、库存、订单槽 | ≤10 条订单 |
| `safety_layer.py` | capability profile、资源 | 合法动作或确定性 fallback |

- **双侧共享契约（MODELING §3.3 共享库存状态方程 / §3.6）**：账本对 wheat 与 fertilizer **必须**显式输出四个量而非单人曲线——`Q_buy_self` / `Q_buy_opp`（区间）/ `Q_sell_self` / `Q_sell_opp`（区间），以及由此生成的 **shared procurement cost path**（按可能的逐单位交错给出采购成本区间）。禁止用开局库存或单人采购曲线为整季买粮定价；自种 wheat 的影子价值须同时含"避免的当期采购成本"与"减少己方采购对后续共享价格路径的推高"。
- **命名规范**：以 `planner_day` / `scheduler_turn` / `opponent_tracker` 为准；MODELING §7 的 `daily_planner` / `task_scheduler` / `opponent` 为同义别名，禁止双名并存。
- **旧实现预算**：`plan_cache=false` 时每回合调用 `decide()`，账本网格缓存不等于计划缓存。降级按市场否定、对手区间、候选评分、计划重建顺序停用；安全清洗始终启用。当前描述不承诺日界外不重建计划。
- **离线 vs 线上边界**：

| 计算 | 离线账本 | 线上热路径 |
|---|---|---|
| 价格曲线积分 | ✅ | ✅ **分档**：小范围整数区间用预计算前缀缓存；超出缓存域（wheat 有效深度极大，全域前缀和不可行）用解析闭式或按需分段积分 |
| 吸收日均 | ✅ | ⚠ 必须读 `obs.town.unlocked_shops` |
| 完整共享库存联立（价格状态方程） | ✅ | ❌ 禁止全量重新求解（超预算） |
| 对手区间追踪 | ✅ 生成更新规则/残差阈值/状态机参数 | ⚠ 每回合常数级增量更新（依赖本局实时公开状态与市场变化） |
| 粒子 belief / 在线 MPC / MCTS / 重新拟合 / 全历史回放 | ❌ | ❌ 整删 |

- **交互层战略层（L2/L3/L4）的晋级纪律（对齐 MODELING §6.4）**：legacy 可选战略层默认关闭；旧 E6 消费者未获得可靠晋级证据。任何层从 OFF 转为 ON，必须通过当前卡的 `EVAL-01` 与发布门，不能以 `INCONCLUSIVE` 晋级。历史上线观察见研究档案，不在实施合同重复动态分数。

## 4. 目录结构

本节列出 production 边界、legacy 主要模块与关键离线入口，不是全部工具/实验资产的逐文件清单。
新增或删除线上边界模块时同步本文与 `tools/boundary_scan.py` 的层级登记；离线工具不因此进入线上层级。
具体文件是否存在、是否实际被入口消费，以当前代码为准。

```text
main.py                      # production shop-router-0909；最后可调用对象必须是 agent()
actions.json                 # 13 条 719 步商店路线磁带；与 main.py 同目录
LICENSE.txt                  # Apache 2.0；与 notebook 授权副本一并出包
legacy_main.py               # Hungarian shim：from src.agent.policy import agent
src/__init__.py
src/agent/
  __init__.py
  policy.py                  # agent(observation, configuration)；per-seat _Session + 降级门控
  opening_book.py            # 冻结高分 day0-day2 fertilizer 融资前缀；随后回动态调度
  starter_policy.py              # 冻结的 L0 starter 基线（测试直接 import，不进提交开关）
  contracts.py               # action/observation schema, RunMode enum
  constants.py               # pin 后常量 + SOURCE 三态
  capability.py              # CAP_ID 注册表 + 三态 + 阻塞矩阵
  consumption.py             # provenance/usage 两字段 + can_score/can_enter_param_grid + prune()
  state_parser.py
  ledger/
    __init__.py
    core.py                  # 纯函数公共入口，组合并对外输出版本化账本
    absorption.py            # 逐日 town 吸收（读 town.unlocked_shops）
    animal.py                # 动物账本行（base=1 / CARE+1 / HARVEST 全收）
    param_grid.py            # E4 L2b 联合网格搜索 + E5 buy_land 轴
  opponent_tracker.py
  archetypes.py              # generate/prune/score/select
  planner_day.py
  scheduler_turn.py
  routing.py                 # 受背包兼容约束的 greedy/Hungarian 实验 kernel
  market_planner.py
  safety_layer.py
  opponent_flow_consumer.py            # L3 对手流量消费（strategy 层；生产默认 off；D-track 接管新增）
  market_impact.py          # L2 共享市场冲击（strategy 层；生产默认 off；D-track 接管新增）
  meta_controller.py        # L4 锦标赛元控制（strategy 层；生产默认 off；D-track 接管新增）
  strategy.py               # 读取 params/strategy.json 的 L2/L3/L4/terminal_sweep/phase_policy/macro_mix/deadline_sched/market_priority/market_commitment_guard/supply_aware_macro/pressure_exec_macro/fixed_expansion_targets/reserve_guarded_expansion(归档cooldown repair lane)/herd_feed_budget/backlog_crew 开关（D-track 接管新增）
  budget.py                  # 读 params/budget.json (profiling 冻结)
  degrade.py                 # 降级阶梯控制器（第 0 层，理由见下）
  build_id.py                # BUILD_ID 组装；随包发布，恒用源码树内容哈希（§8）
  lib/
    prices.py                # 价格与前缀缓存（§7）
  params/
    caps.json                # capability 三态结果 (B.3)，15 条
    budget.json              # profiling 冻结预算
  experiments/prereg/        # 预注册实验：e4_l2b.json / e5_land.json / e6_opp.json
tools/                       # 均不随包发布
  pin_env.py                 # pin + 记哈希
  boundary_scan.py           # CI 边界扫描
  provenance_gate.py         # 外部证据可引用性门（captured_at/source/kind）
  package.py                 # 打包 + artifact 校验（PKG-001..004）+ 出货根件齐全性
  perf_baseline.py           # T6 性能基线（PERF-001/002）
  calibrate_opp.py           # E6 对手区间标定报告
  evaluate_animal_allocation.py             # E4 统一时间线结果
  evaluate_land_expansion.py             # E5 reactive land cap A/B
  evaluate_opponent_flow.py             # E6 threshold/shift 开关消融
  evaluate_routing_live.py   # 真实任务 routing reward A/B
  top_tier_diagnostics.py    # P1 top-tier replay forecast labels（day0-15 supply/cash/land/reachability）
  top_tier_pressure_coverage.py # P1 top-tier visible-pressure × self-executable coverage audit
  scripted_opponents.py      # P2 deterministic non-learning opponent archetypes（offline-only）
  scripted_opponent_matrix.py # P2 closed-loop scripted opponent matrix runner（promotion gate）
  isolated_file_agent.py     # spawn IsolatedFileAgent；不 import 根 main.py
  opponent_shelf.py          # 对手台 scan/audit/append/extract/fingerprint
  day_option_compiler.py     # P2 offline day-boundary option labels and feasibility transitions
  smoke720.py                # 720 回合冒烟
  run_episode.py             # 对手矩阵基准（pass/random/starter/自定义 + --seed）
  tape_ood.py                # 磁带 OOD 分层：执行 no-op / 实际商店 / 考官标签；不改生产
  tape_factory.py            # 离线录回放；IsolatedFileAgent 加载 0909；Stage 0 已过门；禁止 Stage 1 beam
  operator_identity.py       # 操作者 Kaggle 唯一键 vs 展示名/队名标签
  loss_mechanisms.py         # 0909 败局机制诊断；公开回放 + 已消耗种子复录；禁止搜盘
  print_build_id.py          # 线下 BUILD_ID（取 Git SHA，供 SUBMISSIONS.md 记账）
tests/
  t0_contract/ t1_capability/ t2_ledger/ t3_consumption/
  t4_e2e/     t5_mirror/     t6_stress/
  fixtures/submissions/      # 冻结 King / Tschinkel 提交字节；对手台引用，不复制
  fixtures/opponents/        # git 跟踪的 file agent（q32 / buy16）；不含 UNVERIFIED 开源
replay_catalog/
  opponent_shelf.json        # IsolatedFileAgent 对手台；追加不改写 identity 字段
```

磁带工厂入口是 `tools/tape_factory.py`，只在线下经 `IsolatedFileAgent` 加载冻结源，禁止被根 `main.py` import。已有录回放恒等证据不自动授权搜索；任何新搜索须由独立研究卡选择。

**登记与磁盘的一致性**（避免"文档写了=已存在"的误读）：

- `tools/ledger/build.py`（序列化 `ledger.pack`）——**本轮结项，不再列为逾期**。依据三条客观证据：①`BUILD_ID` 的 `LEDGER_SHA8` 取的是 `src/agent/ledger` **源码树**内容哈希（`build_id.py:41`），从不读 pack；②全仓对 `ledger.pack` 的引用只剩 `lib/prices.py:60` 的一行注释，无任何代码依赖；③`budget.json` 现有 6 个键（`cash_reserve`/`shed_buffer`/`shed_warn_threshold`/`animals`/`perf_budget_s`/`overage_degrade_threshold`）中没有 §7 要求的 size-cap 键，即该契约从未开工。其唯一实质用途——小范围整数区间前缀缓存——已由 `lib/prices.py` 的**进程内**形式满足（step0 0.637s→0.051s，预算 0.5s）。结论：**功能已被包含，落盘形态无支撑，撤销该待办**（§7 同步改写）。
- `src/agent/logmin.py`——从未建立却挂在 `boundary_scan.py` 的 `LAYER` 表里，是**死条目**。**本轮已删除**，并补上该表的对偶自检 `check_layer_table()`：`LAYER` 每个键都必须在磁盘上有对应模块。该自检上线即抓出第二个真实缺陷——`src/agent/lib` 已登记却没有 `__init__.py`（PEP 420 命名空间包），已补建空 `__init__.py`。
- 打包侧同批修正：`tools/package.py` 新增 `EXCLUDE_NAMES`（`.DS_Store`/`Thumbs.db`/`.gitkeep`），此前有 4 个 `.DS_Store` 随提交包发布（41→38 members）。

### 4.1 工具地基与上手清单

`tools/` 不是"一个脚本目录"，而是四种不同寿命的东西叠在一起。接手时按层读，不要按字母表读。
本节数字来自 2026-09-27 的全库清点（`git ls-files` ＋ 标识符引用索引），**是一次观测不是常量**，
引用前先重算，别把这里的数字当事实。

| 层 | 规模 | 判据 | 处置 |
|---|---:|---|---|
| 地基仪器 | 13（全库被 ≥5 处引用的共 124 个） | 自己校验输入（缺数据即失败），被多处引用 | 下表，改动须配契约测试 |
| 卡片探针 | 274 个 / 70,288 行自 09-22 起未再改动 | 零引用 11 个、只被提到一次 41 个；CLI 默认值常写死某张卡的预注册路径 | 作为历史收据保留，不复用、不顺手删 |
| 重复运行器家族 | 约 51 个 | 同一件事的多份实现：`pipe7_*` 15、`tape_executor_*` 8、`atomic_*` 7、`v46_*` 6、`method_suite_*` 5、`fastsim*` 5、`v45_*` 3、`oss_reproduce*` 3 | 整族归档候选，不要再往任一成员上加功能 |
| 分支独有 | 59 | `git ls-files tools/<name>.py` 在 main 上为 0 | 先决定"合入还是放弃"，不能当 main 能力引用 |
| 会话草稿 | ~290 项 | 位于 gitignored `.workbuddy/`，一次性 `_*.py` / `_*.txt` | 其中 `ladder_config.json`、`_oom_resume.py` 是被点名的在用件，别当垃圾清 |

**地基仪器**（`refs` ＝全库引用点数，作量级参考）：

| 文件 | 它保证什么 | 单独跑 |
|---|---|---|
| `package.py` | 三包齐全、Kaggle 按位置解析入口（SUB-001）、空目录解压冒烟、canonical v1/v2/v3 哈希 | `python tools/package.py` |
| `replay_catalog.py` ＋ `replay_io.py` | 逐行重算 raw 哈希比对清单；缺文件/漂移/未编目即失败；容器无关（`.json`/`.gz`） | `python tools/replay_catalog.py audit <manifest> --raw-root <dir>` |
| `submission_guard.py` | 上传前最后一道闸：包哈希与 `fingerprint_v1` 去重、latest-two、restore 五条件 | `python tools/submission_guard.py --help` |
| `winrate_gate.py` | 唯一权威的配对门：逐局现金判 W/D/L → 按 seed 取均值 → Wilson；`--mode file` 用 IsolatedFileAgent；**`--baseline-json` 带逐簇结果时并列报告 McNemar**（`mcnemar_vs_baseline`：b／c／不配对数／精确双侧 p；无共同种子报 null 而非 0，**不参与判据**） | 需显式 `--seeds`（见 §4.2） |
| `isolated_file_agent.py` | 每个候选在**独立解释器**里加载并按 reset 重建，避免同名 package 串味 | 作为库使用 |
| `opponent_shelf.py` | 对手台身份/家族/哈希登记，追加不改写；`kind=file` 行 fail-closed | `python tools/opponent_shelf.py audit` |
| `oss_ladder.py` | 天梯：内容寻址载荷缓存、镜像座位、逐簇差值 `cluster_margins`、分辨率地板 | `python tools/oss_ladder.py report` |
| `public_candidate_screen.py` | 公开候选筛查与 `SATURATED_NO_RESOLUTION` 判定（只看逐局负局） | 需冻结面板 |
| `boundary_scan.py` | 分层 import 方向、禁网/禁写盘/禁 env、线上零 assert，双向查表 | `python tools/boundary_scan.py` |
| `smoke720.py` | 真入口跑满 720 回合、DONE、非全 PASS | `python tools/smoke720.py` |
| `kaggle_cli.py` | Kaggle CLI 唯一封装（含 `NO_PROXY` 与 UTF-8 中继）；既是 API 也可当转发器 | `python tools/kaggle_cli.py competitions submissions kaggriculture --csv` |
| `check_seed_band_free.py` | 种子带是否已被消耗（真源 `src/agent/experiments/prereg/seed_registry.json`） | `python tools/check_seed_band_free.py --strict --band <LO-HI>`（`--band` 必填） |
| `pair_provenance_gate.py` | 开卡前的两道拒绝闸门：这条边是否已在 ladder 缓存/`RESEARCH` 近期小节里量过，以及计划簇数能否分辨资助线（散布来自 `--sd` 或 `--sd-from-edge` 实测，不用记忆值）。**跑任何配对局之前先过它**；拒绝即退出码 1。简报必须点名对照与对象，所以那份简报一旦合进 main 就会被这条边检自己挡住——`--preregistered-section 4.112` 声明"这一节就是本测量的简报"，仅当该节**不含任何每簇数值**时才免计；缓存里的行永远照拦 | `python tools/pair_provenance_gate.py --left <sha12> --right <sha12> --planned-clusters 128 --sd-from-edge <sha12>:<sha12>` |
| `run_episode.py` | 双 agent 引擎对跑（发布验证集里那条），按 seed 与步数跑一局并落逐拍结果 | `python tools/run_episode.py --p0 <agent-a> --p1 <agent-b> --seed <seed>` |
| `replay_io.py` | **不是命令，是库**：录像行读取、`_seat_metrics`（末拍现金、步数、状态）等复用实现；写新脚本前先用它，别自己 parse JSON | `from tools import replay_io` |
| `provenance_gate.py` | 外部证据可引用性门：`references/` 里每个对外观察文件必须有 `captured_at`/`source`/`kind`，声明与文件字节不符即失败 | `python tools/provenance_gate.py --check`（`--report` 打印条数与不可引清单，`--seed` 重建声明表） |
| `observe_competition.py` | 第三方观察池的有界增量采集与**退出**：下载、状态、按引用集裁旧、解析单局 | `python tools/observe_competition.py {run,status,cleanup,parse-replay}`（`cleanup` 默认干跑，加 `--apply` 才删；裁切用 `--retention-days/--cache-gb/--free-gb`，默认值在大池上回收 0。内核清单按 `dateRun/hotness/dateCreated` **逐排序翻到列表尽头**，`--list-size` 默认 100；没翻到头就直接报错，不把截断当扫完） |
| `top_tier_kernel_census.py` | 把当场榜与公开内核联结：谁排在我们上面、谁真发了代码、我们已知哪些。它答"缺的是覆盖面还是强度"，不跑一局 | `python tools/top_tier_kernel_census.py --leaderboard-zip <zip> --snapshot-out <json> --census-out <json> --top 100 --band <名次带> --page-size 100`（三个路径必填；`--band` 列出该名次带内全部发布者，`--known-token` 可重复传我们已持有的 slug；**`--page-size` 会被夹到实测 API 上限 100**，产物带 `reached_end`） |
| `audit_open_source.py --discover` | 答"有没有新的公开内核"：逐页翻到尽头、去重、把覆盖数打到 stderr | `python tools/audit_open_source.py --discover`（2026-09-28 起：不穷举即 `RuntimeError: did not exhaust`、空清单即 `came back empty`。**引用它时必须带上 `pages / unique refs / page size`**；此前它固定 `--page-size 1000` 且不翻页，而该 API 单次只回 100 行） |
| `oss_panel_edge_statistics.py` | 把天梯原始行汇总成可引边与环：每条边的每簇中位、SE、反向簇数 | `python tools/oss_panel_edge_statistics.py --band <LO-HI> --subject <节点> --out <报告.json>`（`--band` 与 `--out` 必填） |
| `ladder_entry_audit.py` | 入口口径审计：`audit` 逐载荷给出"Kaggle 会跑的最后一个可调用体 vs `module.agent`"， exec 不了的载荷标 `needs_human_review`（不算相同）；`coverage` 数一条边在缓存里有多少行带/不带 `entry` 字段（**混用即 `mixed_band: true`，不可当同一对象比较**） | `python tools/ladder_entry_audit.py audit --out <json>` ／ `python tools/ladder_entry_audit.py coverage --left <sha12> --right <sha12> --seed-band <LO-HI> --out <json>` |
| `live_slot_strength_panel.py` | 槽内两支与已出槽支的现读强度（公开局数、held 胜率与 se、终身胜率、中位差、攒局速度）；只给方向，不给晋级结论 | `python tools/live_slot_strength_panel.py --submissions <csv> --snapshot <json> --dist D:/project/kaggriculture/dist --out replay_catalog/references/live_slot_strength_panel_<UTC>.json` |
| `submission_episode_snapshot.py` | 取指定提交的逐局结果与末拍现金，喂给上面那把看板 | `python tools/submission_episode_snapshot.py --submission-id <id> --submission-id <id> --out <json>` |
| `episode_corpus_tiering.py` | 公开语料按天编目：每天最小 episode id 括号、可学位数、下载价码（第67卡的仪器） | `python tools/episode_corpus_tiering.py {crawl,scan,report,probe}`（子命令各自的参数看 `--help`） |
| `handover_pointer_check.py` | 交接文档里每一条路径引用是否**在干净克隆里也成立**：分成已提交／未提交／只在某个 ref（打印 ref）／正文自己声明它不存在；未提交与悬空即退出码 1 | `python tools/handover_pointer_check.py`（`--docs` 换文档集，`--no-flags` 跳过命令参数探针） |
| `decided_card_landing_audit.py` → `unlanded_evidence_index.py` | 已判定卡的产物有没有落到集成分支；前者数账，后者把没落的每张写成可执行的取回命令 | `python tools/decided_card_landing_audit.py --integration main --include all`，再 `python tools/unlanded_evidence_index.py`（落 `replay_catalog/references/unlanded-evidence-index.json`） |
| `market_cash_recorder.py` | 逐件"成交件数 × 成交价"，替代按报价算均价（磁带会重复发未成交单） | 作为库/CLI 使用 |

**新写脚本之前必须做两次检查**（本目录最大的浪费就是重复造同一把尺）：

1. 名字与引用面：`git ls-files tools | grep <关键词>`，再按标识符（不是 `tools/x.py` 整串）数引用点——
   零引用不等于死码（历史收据有意保留），但"只被一张卡引用"通常意味着它是一次性探针。
2. 统计与门禁一律复用现成实现：配对统计用 `winrate_gate.seed_cluster_summary` / `wilson_ci` /
   `cvar10`，逐簇差值用 `oss_ladder.cluster_margins`。就地数过的重复实现：**14 个工具自带一份
   `wilson_ci`/`wilson_interval` 定义**（`conditional_winrate_search`、`crop_mix_search`、`gate_c_check`、
   `pipe7_critical_path_rescue`、`pipe7_joint_terminal_assignment`、`pipe7_race_lost_plan`、
   `pipe7_race_mirror`、`pipe7_step1_wheat_netting`、`planner_behavior_search`、`reverify_survivor`、
   `run_v44_cashflow_train`、`staged_land_search`、`supply_controller_distillation`、
   `v45_commitment_finance`），**8 个工具自带一份 seed-cluster 汇总**（其中 4 个是同批 `pipe7_*`）。
   这些副本与权威口径的差异（是否按 seed 聚、是否把双座位当两次 Bernoulli、平局记 0.5 还是不算）
   就是本仓库最主要的错数来源，不是风格问题。

**四条最容易踩的执行事实**（都踩过，写在代码注释里也要保留在这里）：

- 入口按**位置**解析：`kaggle_environments.agent.get_last_callable` 取模块最后一个 callable 再按 `co_argcount`
  截参；任何"按名字 `from main import agent`"的测试对 SUB-001 那类缺陷完全不可见。
- 确定性必须在**子进程启动前**设 `PYTHONHASHSEED=0`；在函数体内 `os.environ[...] = "0"` 是空操作
  （清点时 24 个工具这么写）。跨包 H2H 的边际结论若未钉 hashseed，一律存疑。
- 种子带登记是唯一真源：跑任何 outcome-bearing 面板前先 `check_seed_band_free.py --strict --band <LO-HI>`；
  探针用的 seed 必须避开登记带（曾有一次冒烟 seed 混进正式带，把 8 簇读成 9 簇）。
- **进程池复用 worker，内存会随局数涨。** `concurrent.futures.ProcessPoolExecutor` 默认把后续任务塞进同一个子进程。
  2026-09-28 重放 `75fa1c89dde4`（约 1 MB 的基座）对 v53：一个 worker 打了几十局后工作集约 **4.7 GB**，
  另一个约 **3.9 GB**，合计约 **9 GB**；当时空闲物理内存 **0.18 GB**，机器换页后崩溃。
  把 `max_workers` 改成 1 **不能**解决，因为泄漏在那个被复用的进程里，不在进程个数里。
  Python 3.11 起用 `max_tasks_per_child=2`（每两局换一个新进程），或每小批单独起一次解释器。
  `tools/valve_state_separation.py` 的 `play` 已这样写。早先「16 worker ≈ 3 GB」是不泄漏时的峰值，
  不能拿来给会复用 worker 的长回放开预算。


**边界规则**（~几十行检查，非重框架）：

- `src/agent/**` 禁 import `tools`/`tests`；第三方仅白名单锁版本；禁网络/写盘/`subprocess`/读机密 env。
- **允许的 import 方向（单向，反向即失败）**：下表中**上层可以 import 下层，下层禁止 import 上层**；同层禁互相 import。

  | 层 | 模块 |
  |---|---|
  | 6（最上） | `main.py` / `policy.py` / `starter_policy` |
  | 5 | `safety_layer` |
  | 4 | `scheduler_turn` / `routing` / `market_planner` |
  | 3 | `planner_day` / `archetypes` |
  | 2 | `ledger/*` / `opponent_tracker` |
  | 1 | `state_parser` |
  | 0（最底） | `contracts` / `constants` / `capability` / `consumption` / `budget` / `degrade` / `build_id` / `lib/*` |

  本表与 `boundary_scan.py` 的 `LAYER` 常量必须逐项一致，**双向**：`check_imports()` 查"用到但未登记"，`check_layer_table()` 查"登记但不存在"，两者都进 `boundary_scan.main()` 的返回码。当前无已知不一致。`ledger` 与 `lib` 是仅有的两个允许子模块继承包层级的包（判定口径 #2），故二者都必须是**真包**（带 `__init__.py`），否则登记项在磁盘上无锚点。

- `safety_layer` 只依赖第 0–1 层与 capability profile，**不依赖对手区间细化与 L3 deny**（保证降级路径不被上层污染）。
- `degrade` 置于第 0 层同理：降级控制器只可依赖 `contracts` / `budget`，若它反向依赖 planner/ledger，则"预算不足时剥离上层"会先执行一遍被剥离的上层，自相矛盾。

**打包冒烟**：将 `tar.gz` 解压到空目录后，仅经根目录 `main.py` 调用 `agent()`，`actions.json` 必须在同一目录；不得有绝对路径或未声明侧车。环境注入 `observation`/`configuration` 以 pin 后契约为准。

## 5. Capability 三态 + 阻塞矩阵（`capability.py` + `params/caps.json`）

三态：`verified` / `version_specific` / `unresolved`；每条绑定 `env_version + source_hash + source_location`（B.3）。

11 个 P0 `CAP_ID`（对齐 B.1）：

| CAP_ID | 阻塞对象 |
|---|---|
| `CAP_ACTION_SCHEMA` | 纯作物 L1 |
| `CAP_SELL_SOURCE` | 纯作物 L1；预期 `SELL` 只取 shed |
| `CAP_HIRE_TIMING` | 纯作物 L1 |
| `CAP_SHED_ACCESS_CONCURRENCY` | 纯作物 L1 |
| `CAP_PLANT_ATOMICITY` | 纯作物 L1 |
| `CAP_BUY_USE_ORDER` | 纯作物 L1 |
| `CAP_UNIT_INVENTORY_CAP` | 纯作物 L1；当前 wheel 无单位背包容量检查，版本变化时重验 |
| `CAP_ONGOING_FERT_CAP` | ongoing-fertilizer；预期按计划事件计寿命 |
| `CAP_ANIMAL_ECONOMY` | 动物核心；预期 base=1、CARE bank +1/合格日 |
| `CAP_FEED_COST` | 动物核心；预期从执行单位背包扣 1 wheat |
| `CAP_HARVEST_GRANULARITY` | 动物核心；预期一次取全部 `yield_units` |

两个 P1 gate 有明确阶段绑定，不得只作"待办"：

- `CAP_TOWN_BOUNDARY` —— **E4 前置条件**。verified（并按 §6 重建吸收行）之前，`daily_absorption` 只能读实际 `town.unlocked_shops`，**禁把 §3.4 表值写入 `param_grid`**；因此 E4 的逐日吸收配比搜索在该 gate 未过时不得启动。
- `CAP_OPP_FLOW_IDENTIFIABILITY` —— **E6 验收范围内**。该实验只标定对手净流量的区间宽度，**不要求**从可买可卖品中恢复唯一买卖分解；价格触底时改以余额方程为主。

## 6. 消费门禁（`consumption.py`）— 第一护栏

数值来源 `provenance` 与用途 `usage` 为正交两字段：

- `provenance`：`ledger-derived` / `gated(CAP_ID)` / `provisional`
- `usage`：`quota_allowed`（可进候选配额网格）/ `score_only`（可作在线筛选锚点，**不进配额**）/ `experiment_only`（仅离线实验）

`MODELING.md` 的 `ledger-derived | not-for-quota-search` 等价于 `provenance=ledger-derived, usage=score_only`。

门禁暴露**两个互不替代**的接口，禁止合并为单一 `usable` 布尔量（合并会把合法的筛选锚点一起拒掉）：

| 接口 | 通过条件 | 失败行为 |
|---|---|---|
| `can_score(value)` | `provenance == ledger-derived` 且源码哈希匹配 且 `usage ∈ {quota_allowed, score_only}` | `prune()` |
| `can_enter_param_grid(value)` | `provenance == ledger-derived` 且源码哈希匹配 **且** `usage == quota_allowed` | `prune()` |

- `gated(CAP_ID)` 在对应 CAP `verified` 之前**等同 `provisional`**，两个接口都拒绝。
- **CAP 转 verified 不自动放行**：必须用实测口径由 `ledger/core.py` 重新生成该行、`provenance` 改写为 `ledger-derived` 后才可消费（MODELING §3 门禁定义）。仅翻转 CAP 状态而不重建账本行 = 门禁绕过，属红线违规。
- CAP 为 `version_specific` 时，仅当 `env_version + source_hash` 与当前 pinned 环境完全匹配，才允许触发上一条的重建；不匹配即回落 `unresolved`。
- `provisional` / `unresolved` / 版本不匹配 / `experiment_only` 一律 `prune()`。

## 7. 单一账本生成源（`ledger/core.py`）

- `ledger/core.py`：纯函数公共入口，实现 MODELING §3 全部联立（生产账本、双侧价格曲线、共享吸收与共享采购成本路径、资金与资本爬坡、情景可清算前沿）；可拆分 `ledger/{prices,production,absorption,cashflow,logistics}.py` 子模块，**仅 `core.py` 组合并对外输出版本化账本**，禁止他处计算经济数值。
- ~~`tools/ledger/build.py`（序列化 `ledger.pack` + `docs/generated`）~~ **已撤销**（§4 给出三条证据：`LEDGER_SHA8` 取源码树哈希、全仓无 pack 依赖、`budget.json` 无 size-cap 键）。版本可追溯性由 `BUILD_ID` 的源码树哈希承担，落盘 pack 不再是前置条件；E0–E2 用 `caps.json` + 少量 `constants` SOURCE + 能跑的 L1。
- `ledger.pack` 契约（**仅在未来确有落盘需求时才恢复**）：必须带 **schema 版本号 + 内容哈希 + 大小上限**（上限写进 `budget.json`，超限即打包失败）；只序列化"小范围整数区间前缀缓存 + 参数"，**不得**试图落盘全库存域价格前缀和。
- **前缀缓存已落地（内存态）**：`lib/prices.py:price_path` 是官方 `BUY_PRODUCT` 的边际报价前缀 `[P(I0−1), P(I0−2), …]`；销售路径另用 `[P(I0), P(I0+1), …]`。两者是 `(item, I0)` 的纯函数且**前缀可复用**，E4 网格搜索会重复索取约 2.6k 次。缓存前 step0 = 0.637s（超 `budget.json` 的 0.5s），缓存后 = 0.051s。双向设界：**仅缓存默认 `I0`**（移位 `I0` 由对手实时净流量决定，缓存键会无界增长），且长度不超过 `_MAX_PREFIX`；越界请求直接计算不入缓存。等价性由 `tests/t2_ledger/test_price_path_cache.py` 逐点对齐朴素表达式并做变异验证。序列化落盘的 `ledger.pack` 仍按本节延后。
- 禁止把 §3.1 / §3.3 / §3.4 手工静态表当新真源——派生表必须由同一账本生成。

## 8. RunMode 与 BUILD_ID

本节以下旧五段编号及 RunMode 只适用于 Hungarian。King 不读取这些模块；
其离线编号为 `king+<git revision>.sha256:<root source SHA-256>`，由
`tools/print_build_id.py` 输出。默认包和冻结包另核对 canonical v3。
King 保持原提交打印行为，不增加在线编号计算。

**四模式**（`contracts.py`）：`BUILD`（打包校验 capability）、`LOCAL_DEV`（违即抛）、`SIM_EVAL`（离线证据 fail-fast）、`ONLINE`（**零 assert**，submission 必须此模式并在异常时安全降级）。

**BUILD_ID**：`{VERSION}+{VCS7}.{CAPS_SHA8}.{LEDGER_SHA8}.{BUDGET_SHA8}.{STRATEGY_SHA8}`，step0 打印首行（含 env 指纹）。任一段变即代表可复现单元变。`STRATEGY_SHA8` 覆盖 routing mode、全部策略开关及其参数，防止行为不同的 submission 复用同一 ID。

- `VCS7` 分线上/线下两种口径：**随包发布的 `src/agent/build_id.py` 恒取源码树内容哈希前 7 位并加 `t` 前缀**（如 `ta1b2c3d`）——它不得 `subprocess`、不得读 `.git`（§4 边界），所以线上永远是 `t` 形；**线下的 `tools/print_build_id.py`（不随包发布）才取 Git commit SHA 前 7 位**（工作区脏时追加 `-dirty`），供 `SUBMISSIONS.md` 记账用，取不到时同样回落 `t` 形。版本可追溯性由内容哈希保证，**打包合法性不依赖 `.git` 是否存在**。

**边界扫描**（`tools/boundary_scan.py`，CI 门禁）：禁第三方 import（白名单外）、禁 `open`/`io.open`/`os.open` 等写盘、禁线上热路径 `assert`、禁读 env var / 网络、检查 §4 的 import 方向表。`src/agent/**` 走分层扫描；根目录 `main.py` 复用 import 与 runtime 扫描，因其不在 agent 树 walk 内。

判定口径（四条，均为踩过坑后固化）：
1. **方向检查只对一方模块生效**。标准库不参与层比较——早期把未知模块默认成第 2 层，导致第 0 层的 `from enum import Enum` 被报成"下层 import 上层"。
2. **未登记的一方模块 = 硬违规**，不做最长前缀猜测。只有 `ledger` / `lib` 两个包允许子模块继承包层级（§4 明确允许 `ledger/core.py` 组合同包子模块）；其余模块必须逐个登记，否则新增模块会静默绕过门禁。
3. **禁用调用走 AST 而非子串匹配**。`build_id.py` 文档字符串里写着"no subprocess"曾被误判为违规。
4. **`from pkg import submodule` 必须解析到子模块**。原实现只读 `ImportFrom.node.module`，于是 `from src.agent import safety_layer` 只被记成对包 `src.agent`（第 0 层）的依赖——第 3 层的 `planner_day` 借这种写法 import 第 5 层的 `safety_layer` 可以静默过闸，是**真漏洞不是误报**。现在对 `node.names` 逐个判定：若 `<base>.<name>` 在磁盘上确实存在（`<mod>.py` 或 `<mod>/__init__.py`，见 `is_module_on_disk`），就用该子模块边替换掉裸包边；符号（函数/常量）名磁盘上不存在，仍退回包边，不误伤。

扫描器自身由 `tests/t0_contract/test_boundary_scan.py` 用变异用例守护：每条规则都有一个"故意违规的合成模块"证明它仍会触发，另有历史误报的回归用例。

## 9. 测试七层 T0–T6

详细测试 ID、oracle、边界值、并发顺序、属性测试和有状态 fuzz 见 `TESTING.md`。任何新增机制、状态字段、fallback 或市场分支必须先更新该目录；T0–T6 不允许只凭代码覆盖率判定通过。

| 层 | 目标 | 关键断言 |
|---|---|---|
| T0 契约 | action/observation schema | `TESTING.md` `ACT-*` + `INV-001/002/014` 全绿；`policy.agent` 签名与 pin 后契约一致 |
| T1 Capability | **11 项均有源码结论；仅歧义项有微测回归** | B.3 中 11 个 P0 CAP 每项填有 `source_location` 与源码结论；**只对源码歧义或版本相关项**写最小微测（避免为源码已明确的行为堆脆弱测试）；结果回填 `caps.json` 三态（含 `version_specific` 哈希绑定） |
| T2 账本正确性 | 单一源正确且可复现 | hash 一致（E2 后启用）**+** 双侧价格分支与锚点 `P_wheat(I0−400)=45`；逐单位积分 vs 直接模拟差分；市场库存守恒；共享库存状态方程含双方买卖；**订单队列每个前缀 `cash_after_prefix >= reserve`**；**规划解满足 `projected_shed + inbound + feed_reserve <= capacity − safety_buffer`**；终局清算量只计可在剩余回合完成 `背包→shed→SELL` 的货；`provisional`/`gated` 输入不生成正式 quota；固定小场景对照 pin 后官方 environment（kaggriculture.py） |
| T3 消费门禁 | 两接口语义正确 | `can_score` 放行 `score_only` 的 `ledger-derived` 值，`can_enter_param_grid` 拒之；`gated` 未 verified 两接口全拒；**CAP 翻 verified 但未重建账本行仍拒**；`provisional`/`unresolved`/版本不匹配被拒；`version_specific` 哈希匹配放行重建 |
| T4 E2E | 720 回合闭环 + **运行时安全不变量** | `TESTING.md` `INV-*`、`SCH-*`、`END-*`、`E2E-001/002` 全绿；跑满、0 Error/非法、终局可清算；解压空目录仅经 `main.py` 调用；不得靠官方 environment no-op/部分失败兜底 |
| T5 Mirror | **结构性自毁专项** | `TESTING.md` `E2E-003/004/005`：exact + 参数扰动 + 玩家编号交换均不 self-destruct |
| T6 强度 | 性能 / 竞争回归 / 打包压力 **三类** | `TESTING.md` `PERF-*`、`PKG-*` 与 `E2E-006` 全绿；planner 超时注入仍返回 cached feasible action/PASS 且不 Error |

**T6 实测基线**（`tools/perf_baseline.py`，seed=0，719 回合，`kaggle-environments==1.32.6`）：

| 桶 | p50 | p99 | max | budget | 结论 |
|---|---|---|---|---|---|
| step0（独立冷进程） | — | 0.1352 | 0.1352 | 0.500 | PASS |
| day_boundary | 0.00015 | 0.00043 | 0.00043 | 0.100 | PASS |
| normal | 0.00015 | 0.00036 | 0.00045 | 0.050 | PASS |

`param_grid` 每局重建 1 次（PERF-002 要求 ≤1）；旧纯作物整局 wall/reward `[5135.0, 3000.0]` 仅作历史快照，当前动物启动版本需重新记录配对基线。step0 必须在**新进程**里测——同进程复测量到的是热缓存，会假绿。账本差分修正后仍应以新进程冷启动和 720 回合实测为准。

**E2E-006 既不能钉死 seed→首店表，也不能穷举"8 家店全覆盖"**：

- *不能钉死映射*：env 的 `_end_of_day` 里 `_spawn_weeds` 与首店抽取**共用同一个 rng**，而 `if tile is None and rng.random() < chance` 的短路语义使抽取次数正比于空地块数，即随双方 agent 行为变化。同一 seed 0，`["pass","pass"]` 得 `YARN_STORE`，本方 agent 得 `ICE_CREAM_SHOP`。故映射改为**运行时自发现**。
- *不能穷举覆盖*：1.32.6 起店铺**有放回**解锁（`unlocked_shops` 是多重集，上限 `MAX_SHOP_INSTANCES=8`），"本局见过 8 家店"不再是可达性质。即便只要求"首店抽取在 48 个 seed 内覆盖全部 8 家"，也是一场 coupon-collector 赌局：单店漏掉的概率 `(7/8)^48 ≈ 0.16%`，并集界给出约 **1.3% 的无故失败率**（约每 75 次跑挂 1 次）。故改为**分布式断言**：门槛设为 `len(SHOPS) - 2`，漏 2 家的概率 `C(8,2)·(6/8)^48 ≈ 3e-5` —— 失败即意味着抽取真的坏了，而非运气差。未被抽中的店对应的存活用例 `skip`（有意为之，覆盖度由上一条断言兜底）。
- 另加两条 1.32.6 形状断言：整局结束时 `len(unlocked_shops) == 8` 且 **distinct < 8**（8 家互不相同在有放回抽取下是 ~0.24% 事件；若常态失败说明引擎退回了无放回解锁，吸收模型即刻过期）。

**seed 擦除语义**：`resolve_episode_seed` **不删除** key，而是 `config["seed"] = None`（`kaggle_environments/utils.py:227-230`）。故 `"seed" in configuration` 恒为真、值为 `None`——`configuration.get("seed", 0)` 会拿到 `None` 而非 `0`，任何算术都会在 1s actTimeout 内抛异常。源码扫描据此只针对 `configuration`/`cfg`/`env`/`info` 根名，不再匹配 `CROPS[crop]["seed"]`（那是作物**种子售价**）。

## 10. 依赖阶梯 E0–E7（历史 L1–L3 实施依赖）

下表是 legacy L1–L3 实施依赖，不是所有新候选必须遍历的算法阶梯。阈值取自对应预注册
或 profiling 预算；局部能力、现金与非劣门不替代当前 `EVAL-01` 的在槽 W/D/L 晋级门。

| 阶段 | 入口条件 | 内容 | 产物 | 退出判据 |
|---|---|---|---|---|
| **E0** | — | 建立版本基线（有 Git 用 commit SHA，无 Git 用源码树内容哈希）；Pin wheel + 源码 commit；读源码填 B.3；测 `t_episode` | pinned 版本号 + `kaggriculture.py` 哈希 + B.3 骨架 + `t_episode` 基线 | BUILD_ID 可复现打印；B.3 每行有 `env_version/source_hash/source_location` 字段 |
| **E1** | E0 | 完成 **7 个 L1 阻塞 CAP**（动物三项不在此阶段） | `caps.json` | 7 项为 `verified`，或 `version_specific` 且哈希与 pinned 环境匹配；每项在 B.3 有源码结论 |
| **E2** | E1 | 实现并冻结 L0/L1：跑满 720、0 Error、闭环、终局清算 | 可提交 `tar.gz` + 冻结基线 tag（**E3 起所有竞争回归的对照基线**） | T0/T2/T3/T4 全绿（不卡胜率） |
| **E3** | 动物三项 + `CAP_ONGOING_FERT_CAP` 已验证，且动物账本行已按固定 `base=1/CARE+1/HARVEST全收` 语义重建为 `ledger-derived` | 最小动物 L2a 闭环 | ≥1 个可跑动物 archetype + 预注册记录 | T5 全绿（无结构性自毁）；相对 E2 冻结基线的竞争回归**不劣化**（预注册边界判定）；未达成则按 §14 回退深品 ± 限量 melon |
| **E4** | `CAP_TOWN_BOUNDARY` verified 且吸收行已重建为 `ledger-derived` | 整数排程—价格—逐日吸收—动作联立账本；L2b 搜动物/wheat/hand/fertilizer | L2b `param_grid` + 候选账本打分表（含 `binding_constraint` 与共享采购成本路径） | T2 全绿；**每个入网格候选均通过 `can_enter_param_grid`**；胜出候选相对 E2 基线的终局可清算价值提升越过预注册边界 |
| **E5** | E4 | 在胜出核心上搜 `BUY_LAND`/通路/shed/weed | 扩地/通路候选集 + 冻结 reactive control 配对记录 | 账本只作筛选；局部现金/尾部指标须预注册，T4/T6 通过后仍需 EVAL-01。旧 mean/min 现金门及扩地结论只适用于历史卡，不授权新候选晋级或自动重开。 |
| **E6** | `CAP_OPP_FLOW_IDENTIFIABILITY` 实验已执行并登记 | 建带来源/版本/哈希的对手区间库，校准追踪器并对消费者做开关消融 | `opponent_intervals` 更新规则 + 标定报告 + threshold/shift 配对结果 | tracker 覆盖率/宽度/p99 通过；消费者只有在每类对手均有 reward 增益、无 margin 回退且无负配对时才上线，否则保留观测并默认关闭 |
| **E7** | E5 且 E6 | 接 L3 市场否定/共享份额/滴卖/清算倒推 | L3 分支开关 + 预注册对照 | 四条红线全过；T6 三类全绿；相对 E5 冻结基线竞争回归不劣化；未达成则冻结简化 L3（§14） |

历史层级失败时保留对应证据，不降低原判据。是否扩大候选、改换表示或停止由新的组合评审决定；不自动按旧阶梯继续搜索。

## 11. 运维最小集

- 根目录 `AGENTS.md`（≤200 行稳定 bootstrap）：仓库地图、接管读取顺序、文档 ownership、不可违反条款、六命令和记录规则；不得写入任何时点状态。当前事实只从代码、`RESEARCH.md`、`SUBMISSIONS.md` 和经审计 catalog 获取。
- `SUBMISSIONS.md` 台账：date / kaggle id / tag / git+config+caps+env / pool hash / 摘要 / 本地指标 / **已知回归** / 线上状态。
- tag 约定：实际上传使用 `sub/YYYY-MM-DD-<slug>-<submission-id>`，冻结基线使用 `baseline/<name>`。challenger 的规范包哈希和固定 probe 行为指纹必须均不同于既有 artifact。**行为可比性只认 `fingerprint_v1` 语法**：`tools/submission_guard.py` 读 `behavior_fingerprint_v1`（没有则读 `behavior_fingerprint`，且要求同一语法），两个字段都无可比值的行会作为盲区报出；早于 `tools/fingerprint_v1.py` 的 probe 字符串永远不能充当"行为不同"的证据。存量行可由 `tools/register_fingerprint_v1_backfill.py` 从留存包字节重算补进新字段（不改写原字段），包字节已不存在的行是**永久盲区**。`incumbent_restore` 仅当操作者在**同一请求**中点名 registry `current_incumbent_artifact_id`、latest-two 已不含该 lineage、包哈希匹配、artifact 非 `RETIRED_LEGACY`、且 `submission_guard --confirm-restore` 通过。台账 `role=incumbent restore` 是历史事实，不是上传指令。`submission_guard` `allowed: true` 不是 `kaggle submit`。禁止按每日槽位轮换重提旧 tag。`champion-lineage.json` 不是 restore 身份。
- `SUBMIT_CHECKLIST`：BUILD_ID 打印 / `TESTING.md` 提交强制集通过 / 边界扫描通过 / 720 满 / 0 Error / 终局可清算 / 已知回归已记录。
- 不可变竞赛事实仅一行备注（Join 09-23 前 / Submit 09-30）；**不写开发排期**。

### 11.1 离线机器学习资产契约

机器学习可承担 value/ranking、对手估计、动作策略、宏动作选择和混合执行器；研究卡按问题选择
BC、离线学习或在线采样的 RL，不要求先按算法复杂度逐级耗尽。训练与搜索只在线下运行，
提交只消费冻结策略。直接从 replay 模仿原始动作不得宣称获得反事实价值。
数据、训练器和模型导出位于 `tools/` 或 `src/agent/experiments/`；通过闭环和发布门后，
才按候选包的实际入口集成 consumer，不能假定 legacy `src/agent/` 配置控制根生产。

每个数据集 manifest 必须记录：engine 版本与哈希、状态生成器、对手、seed/episode/day/seat、
特征 schema、`ONLINE_OBSERVABLE`/`PRIVILEGED_TEACHER_ONLY` 标记、label provenance、split group、
生成代码 commit 与内容哈希。相同 episode 的相邻状态必须位于同一 split；replay 按采集时间做
walk-forward，engine rollout 按 seed、生成器和对手分组，禁止逐行随机切分造成泄漏。

基线应与任务匹配：常量/多数预测、现有 router、冻结父策略、同预算简单模型。树、GBDT、MLP、
时序策略之间没有强制先后；训练算法、观测历史、动作表示、reward、对手混合及预算必须注册。
任务验证使用独立 split 的 ranking/regret、校准、OOD 和闭环结果；动作策略还必须验证学生状态
分布、长程任务完成与合法动作掩码。不能只看 accuracy、fidelity 或 loss。模型选择完成前 holdout 保持封印；
超参数、early stop、树深和 cluster 数属于训练选择，必须只消费 train/validation。

提交内模型必须导出为有 schema 版本和内容哈希的纯 Python 小树、查表或固定参数小网络，不依赖
sklearn/LightGBM/PyTorch，不在线训练、不访问网络或写盘；只允许读取已审计且随包冻结的资产。consumer 默认 OFF，遇到缺失特征、
未知 category、低置信度、schema/hash 不匹配或预算不足时回退 production。BUILD_ID 必须覆盖模型
artifact；`package.py` 必须校验大小、导入边界和无 dev-only 依赖。

ML readiness 分四级：`DATA_ONLY`（数据可复现）-> `MODEL_VALIDATED`（独立 ranking/regret 有效）
-> `CLOSED_LOOP_PASS`（consumer 配对门禁通过）-> `PRODUCTION_READY`（性能、包与安全全过）。
EM 聚类稳定、树模型准确或 teacher fidelity 高最多到 `MODEL_VALIDATED`，不得跳级。

## 12. 显式"不做"清单

1. 不建 API / 文档站 / dashboard。
2. 不做多环境（dev/staging/prod）配置体系。
3. 不建线上告警 / 遥测回传系统（禁 egress，单人无需；本地 profiling 指标 `budget.json` 保留）。
4. 不做灾备 / 异地备份（git + 本地即可）。
5. 不做 CVE / 依赖审计流水线（依赖极少且随包冻结）。
6. 不用 GitFlow（trunk + tag 足够）。
7. 不配 CI 自动提交 / 自动部署 Kaggle。
8. 不引入 Docker / 容器化（提交即 tar.gz）。
9. 不实现在线搜索框架 / 在线笛卡尔积（archetypes 固定流程）。
10. 不手写毫秒常数（预算来自 budget.json profiling）。
11. 不把完整 POSG 求解、MCTS 或在线训练带入提交；离线 RL/规划候选按 MODELING 的策略学习合同评估，不能用旧 v1 的技术选择永久关闭方法族。
12. 不为线上热路径预计算全库存域价格前缀和（改用解析式/分段积分，§3）。

## 13. 四条红线（任何提交前必查）

1. **无 unresolved 机制折成无条件 ROI** —— 未 verified 的 CAP 不得进配额/候选网格。
2. **无候选无来源进 `param_grid`** —— 只接受通过 `can_enter_param_grid` 的 `ledger-derived` 值；`gated` 项须 CAP verified **且账本行已按实测口径重建**。
3. **无单一"季度收入天花板"替代多约束联立** —— 必须走 §3.6 情景可清算前沿。
4. **submission 内零 assert / 零网络 / 零写盘** —— 违反即 Error 或违规。

## 14. Legacy 范围回退序（非当前研究路线优先级）

下列 L1–L3 依赖仅用于重建 legacy Hungarian，不规定新的规划、策略学习或开源候选先后。
当前研究按 `RESEARCH.md` 组合判断与实际预算选择，不以某个固定日期或这张旧表自动停研。

1. L3 市场 deny（E7）→ 整章可删。
2. 对手区间细化（E6）→ 简化为常量情景。
3. 动物 L2a/L2b（E3–E4）→ 退回纯深品作物 ± 限量 melon。
4. 扩地 L2c（E5）→ 退回只种 NW。
5. 当时未实现的 RL/PSRO/MPEC 模块不属于 legacy 重建范围；新学习候选按自身合同定预算。
6. P1 线上告警系统 → 可删（本地 profiling 指标保留）。

## 15. 当前 Readiness

当前 production 为 shop-router-0909（根 `main.py` + `actions.json` + Apache `LICENSE.txt`）。被替换的买 30 King 冻结在 `tests/fixtures/opponents/king-buy30-sell25/main.py`。冻结身份、改名映射、完整动作等价和发布验证归于
`src/agent/experiments/results/baseline_cleanup/`。下表保留旧 Hungarian 能力状态，
不表示这些模块是 0909 的运行依赖，也不授权恢复旧实验。

| 范围 | 状态 | 当前事实/剩余项 |
|---|---|---|
| E0–E1 环境与机制 | ready | wheel/source 1.32.7 已 pin；hinge 差分、engine hash、双环境 verifier 与 719-step smoke 已覆盖；1.32.6 仅历史复现 |
| E2 运行与封装 | ready-with-gap | 分层 pytest、显式 release marker、BOUNDARY SCAN、720 smoke 与 PACKAGE 链路构成发布验证；测试数量以 `pytest --collect-only` 实测为准，不在蓝图固化；END-004/005 仍缺独立机制测试 |
| E3–E5 旧实现 | legacy-only | 三象限 mixed-herd + Hungarian 保留用于显式比较，不是默认生产或研究对照 |
| E6 对手模型 | observe-only | flow tracker 已实现并校准；consumer 消融未过门禁，保持 OFF |
| E7 市场响应 | not-promoted | market-impact / meta-control / cohort selling 均未获得稳定闭环优势 |
| 离线 ML | research-only | main 已有选择器与吞吐审计资产；后续 BC/PPO 分支集成状态查 RESEARCH；尚无已晋级模型 |
| 对手台 | infrastructure-ready / panel-refresh-required | `replay_catalog/opponent_shelf.json` 提供加载身份；G0 互异不证明现时强度或完整行为异构。新卡须冻结当前 promotion control 与新鲜异构考官，合同见 TESTING / EVAL-01 |
| 磁带工厂 | Stage 0 ready | `tools/tape_factory.py` 录回放 16/16 过门；证据 `src/agent/experiments/results/offline_tape_factory/`；不授权搜盘、改根包或上传 |
| 0909 败局机制 | diagnostic-ready | `tools/loss_mechanisms.py`；`CARD-0909-LOSS-MECHANISMS` 已 `DECIDED_ACCEPT_DIAGNOSTIC`；option 草稿不是搜盘授权；不改根包 |
| 研究治理 | ready | 当前问题、假设、实验协议见 `RESEARCH.md`；历史明细见 `EXPERIMENT_HISTORY.md` |

提交前执行 `SUBMIT_CHECKLIST.md` 与 `TESTING.md` 的完整契约。旧 P0 清单、E5 option 施工过程、回放复盘和 P0–P11 搜索记录已原样迁入 `EXPERIMENT_HISTORY.md §15–§16`。

## 16. 历史记录索引

§16 已于 2026-08-14 冻结并迁移到 `EXPERIMENT_HISTORY.md`，原章节号保持不变。禁止在本文件继续追加日期型施工日志；新实验只更新 `RESEARCH.md`，只有改变实施契约时才修改 Blueprint。

## 17. 开源方案比较与代码卫生

`docs/OPEN_SOURCE_COMPARISON.md` 负责维护公开方案的结构级审计、可复现来源、与本地架构的差距，以及代码卫生候选项。它不授权生产参数、提交或删除历史实验资产；任何策略变更仍须经过 `RESEARCH.md` 的研究卡和既有门禁。更新触发条件是新增可复现公开实现、确认本地模块边界漂移，或完成一次卫生清理。完成对应移植/清理并记录证据后，相关条目转为历史记录，不另建日期型文档。

机器可读家族指纹在 `replay_catalog/references/oss-families.json`（`kind=oss_family_fingerprint`）。`family_id` 只来自可执行键（磁带规范化哈希、切点、第一笔 `BUY_LAND`、开局雇工/牲口/种子）；同一磁带加后处理只加 `overlay` 标签，不另开家族。`overlay` 可以是 `repair` / `economic` / `terminal_search` / `livestock` / `packaging` / `clone`，同磁带不是同策略。作者名和 notebook 标题不是键。13 盘、前两家商店@144 / 终局 plan 2@648 的 `tape-shoprouter-first2shops144-plan648-13` 与 4 盘 `tape-shopforge-yarn144-egg648` 分开：开局和买地可以相同，甚至共享一条磁带哈希，只要盘数或切点特征不同就不得并家。追加成员不得改已有 `family_id` 或已钉死的 `tape_sha256`。原始 notebook 字节若存在则留在 gitignored `.research/open_source/`，由 `tools/audit_open_source.py` 登记。本 checkout 可以没有该目录。

线上走路/买地推测只写入带日期的 `replay_catalog/references/top-tape-census-<UTC-date>.json`（`kind=public_tape_census`），按 `submission_id` + `captured_at` 钉死，不写入 `RESEARCH.md` 现榜表，也不另建开源档案文档。匹配某 `family_id` 不等于打赢该族线上策略，不授权拼接或上传。时效窗口只在 `docs/REPLAY_GOVERNANCE.md` 维护，不在本文件复制天数。操作者身份见 `replay_catalog/references/operator-identity.json`。

可执行对照走 `replay_catalog/opponent_shelf.json`：git 跟踪的 `kind=file` 行必须 fail-closed；`kind=research_untracked` 指向 gitignored `.research/open_source/extracted_agents/<id>/main.py`，CI 缺文件 skip。同一 `source_sha256` 只保留 canonical `agent_id`，马甲进 `aliases`。只允许拷进夹具；根入口仍须闭环门才替换。两文件互打用 `tools/isolated_file_agent.py`。`tools/winrate_gate.py --mode file` 不再 import 根 King。

## 18. 双线夺冠战略（`docs/STRATEGY.md`）

`docs/STRATEGY.md` 是**唯一**的双线（开源线 / 自研线）战略文档：定义目标、能力阶梯、
累积机制、发布纪律与交接方式。它**不授权**任何具体上传、生产参数改动或门禁放宽——
一切仍需 `RESEARCH.md` 的研究卡与既有门禁。

- **owner**：操作者（user `hoowoo`，队 `OnlyFarms`）。
- **更新触发**：出现改变通道判断的新证据（导入天花板被实测、自研 Stage 通过或失败、
  社区情报改变前提假设）。
- **退役条件**：本届竞赛终评结束，或操作者明确废弃双线框架。
- **边界**：维护稳定决策原则，修订时直接消除过时条款；历史版本由 Git 留存，不再在正文叠加相互冲突的增补。动态状态（分支 / 分数 / 提交 ID / 当前卡）查 `docs/RESEARCH.md`、`docs/SUBMISSIONS.md` 与 CLI 实查。

**两条硬约束（任何研究卡都必须服从）**：
1. **上传槽是稀缺资源**：按官方截止、验证耗时、至少两小时观察和可恢复性倒排具体候选；没有统一的 09-25 发布关闭规则。
2. **能力与收益分开验证**：Stage P 可按预注册的等价或非劣边界验证执行能力；“差异不显著”不能当非劣。Stage S 与 EVAL-01 才判断新增竞争收益，现金资助门不能替代 W/D/L 晋级门。

## 19. 多 agent 共享工作区的分支与提交约定（实施契约）

多个 coding agent（Codex / Cursor / WorkBuddy）共用 `D:/project/kaggriculture` 同一工作区。
本约定为**实施契约**，违反会直接造成工作丢失或提交分叉。

1. **`main` 是共享工作区的默认停靠态。** 实验优先在独立 worktree 中执行；不得在交接时擅自切换其他任务正在使用的 checkout。确实独占共享目录且由自己切入实验分支时，确认无并行修改后恢复 `main`。
2. **谁建的 `exp/*` 分支，谁负责它的 checkout。** 其他人只读，不代为切换。
   需要长期并行时优先 `git worktree add` 另开目录，而不是抢共享目录。
3. **提交前必查远端。** `git commit` 之前先 `git fetch`，并用 `git ls-remote origin main`
   核对真实远端 SHA。**本地 `origin/main` 跟踪 ref 会陈旧**（已据此误报过"远端落后 92 提交"）。
   远端若已前移，先调查分歧及未提交改动，使用保留双方提交的合并或安全变基；不重写已推送历史，**禁止对 `main` 使用 `--force` 推送**。
4. **切换前声明。** 确需占用共享目录切到某 `exp/*` 时，应在当天
   `D:/project/Kaggriculture.workbuddy/memory/YYYY-MM-DD.md` 留一句占用者与分支名。记忆是辅助交接，不覆盖代码、证据或 `RESEARCH.md`。

依据：09-15 与 09-16 各发生一次实测碰撞（共享目录被切到 `exp/win/v44-reproduction`；
本地提交期间远端 main 被他人推进）。交接原则见 `docs/STRATEGY.md §6`；当前操作以本节为准。
