---
name: Eval gate contract
overview: 从最新 origin/main 新开卫生分支，把验收对象改回 King、把门禁胜率改成逐局聚类，并补齐文档/台账与 ONLINE 兜底。不改开局小麦、不上传、不重算历史实验。
todos:
  - id: branch-from-origin
    content: 从 origin/main 建 exp/win/eval-gate-prod-contract；移植 7df5885 的 oss-families 目录，不 merge 本地 main
    status: completed
  - id: fix-cluster-score
    content: seed_cluster_summary 改逐局胜负 + seed 聚类；补合成反例测试；懒加载 main；更新 EVAL-01 / TESTING 口径
    status: completed
  - id: retarget-prod-tests
    content: 生产指纹改测根 King 149105；打包路径扫描扫默认包内的 main.py
    status: completed
  - id: king-online-fallback
    content: 最外层 agent() 异常返回 PASS；T0 覆盖非法 player；指纹不变
    status: completed
  - id: docs-ledger-stop
    content: 补 SUBMISSIONS 三行、BLUEPRINT §4、OPEN_SOURCE_COMPARISON、RESEARCH 本卡 DECIDED；零 PLAN_READY；默认+release 相关测试与 smoke/package
    status: completed
isProject: false
---

# 对齐 King 验收对象与门禁口径

当前没有 `PLAN_READY` 卡。这是用户明确要求的 **EVAL-01 / 实施契约修复**（`FOUNDATION`，`submission_capable=no`），不是又一张策略搜索卡。对手货架已在 `origin/main=82f15d5` 关闭；小麦 overlay 草稿分支不得续做。

对照仍是根 `[main.py](main.py)` 的买 30 King。线上 King 家族峰值按你的观察记为 **Q=32（买 32 / 留 5）**，只写入研究状态，不把 Q=32 灌进生产、不授权上传。

```mermaid
flowchart TD
  originMain["origin/main 82f15d5"] --> branch["exp/win/eval-gate-prod-contract"]
  localOss["7df5885 oss-families 目录"] --> branch
  branch --> gate["逐局胜负 + seed 聚类"]
  branch --> tests["指纹/打包扫根 main.py"]
  branch --> fallback["King 外层 ONLINE PASS"]
  branch --> docs["BLUEPRINT RESEARCH SUBMISSIONS"]
  gate --> stop["DECIDED_ACCEPT_FOUNDATION 不上传"]
```



## 分支与范围

1. `git fetch origin` 后从 `**origin/main**` 建 `exp/win/eval-gate-prod-contract`。不 checkout 已被其它 worktree 占用的分支；不把本地 `main` 的 `7df5885` 整支 merge 进来。
2. 只移植 `7df5885` 里远端没有的目录资产：`[replay_catalog/references/oss-families.json](replay_catalog/references/oss-families.json)`、`top-tape-census-2026-09-08.json`、`[tests/t0_contract/test_oss_lineage_catalog.py](tests/t0_contract/test_oss_lineage_catalog.py)`，以及 `tools/audit_open_source.py` 的必要增量。文档以远端 RESEARCH 为底再追加本卡。
3. **禁止**：改开局买 30 / 卖 25、改磁带、上传、重跑或改写历史 `STRICTLY_BETTER` JSON、把 UNVERIFIED 开源拷进提交包。

本卡一次 `experiment(...)` 提交（预注册 + 实现 + 测试 + 决策）。合入 `main` 前停在分支上。

## 1. 门禁：逐局胜负，seed 聚类，现金差另报

现有 `[tools/winrate_gate.py](tools/winrate_gate.py)` 的 `seed_cluster_summary` 用 `sum(seat margins)` 的符号当一粒种子的胜负。现有测试 `[test_mirrored_games_are_clustered_by_seed_before_wilson_interval](tests/t0_contract/test_winrate_gate_policy.py)` 恰好是 +10/−10 相消，**测不到** Codex 的合成反例。

改为：

- 每一局（每个座位）先比现金：`>` 胜、`=` 平、`<` 负。
- 同一 seed（或同一 cluster key）的聚类得分 = 这些局结果的均值（双座位 1 胜 1 负 → 0.5）。
- Wilson 仍以 **seed 数为 n**，不得把两座位当两次独立 Bernoulli。
- `margin_sum` / mean margin / CVaR 继续输出，**不参与** `paired_score` 与 `STRICTLY_BETTER`。
- JSON 增加 `game_wins/draws/losses`（已有）和明确的 `cluster_rule` 字段，避免以后把 `win_rate` 当成 margin-sum。

补测试：`(seed0, +100 与 −10)` → 逐局 50%、聚类 0.5，而不是 100%。旧的 +10/−10 用例应仍为 1/1/1。

`candidate_confirmation` / `strategy_override_gate` / `scripted_opponent_matrix` 从本函数 import，会自动跟上。`crop_mix_search.py` 等归档拷贝不改、不重跑。

顺手把模块顶层 `from main import agent` 改成 builtin/pool/matrix 路径懒加载，避免 `import tools.winrate_gate` 误加载根 King。`--mode file` 继续只用远端已有的 `[tools/isolated_file_agent.py](tools/isolated_file_agent.py)`（本卡以 origin 为底，该文件已在）。

更新 `[docs/PROBLEM_MAP.md](docs/PROBLEM_MAP.md)` EVAL-01 指标句、`[docs/TESTING.md](docs/TESTING.md)` 门禁说明：历史 verdict 仍按当时口径阅读，本修复不授权否定旧实验。

## 2. 生产测试对准根 `main.py`

- `[tests/t6_stress/test_production_fingerprint.py](tests/t6_stress/test_production_fingerprint.py)`：改为 `import main`（根 King），锚点改为基线清理已钉死的 **149105.0**（vs PASS seed 0）。`[tests/helpers_episode.py](tests/helpers_episode.py)` 保持 Hungarian，供 `test_behavioral_search` / `test_planner_behavior` 使用；加一行注释标明它不是生产 canary。
- `[tests/t6_stress/test_packaging.py](tests/t6_stress/test_packaging.py)` `test_pkg003_no_absolute_dev_paths_in_shipped_sources`：扫描 `tools/package.py` **实际打进默认包的路径**（现在是根 `main.py`），不要只 `os.walk(src)`。变异守卫同步覆盖根文件。
- `[docs/TESTING.md](docs/TESTING.md)` `PERF-005`：King 锚点 149105；149519 标为 legacy Hungarian，不再叫 production。

不把 `t4_e2e` / `t5_mirror` 整批改去测 King。TESTING 文首已规定旧机制显式 import `src.agent.policy`。

## 3. King ONLINE 兜底（不改正常局）

根 `[main.py](main.py)` 最终 `agent()` 直接转 `late_hire_entry`；`int(o.get('player', 0) or 0)` 对非法值会抛，内核查表的 PASS 兜底够不到外层。

在**最外层** `agent()` 包 `try/except`，失败时返回 schema-valid PASS（hands 长度能从 observation 读到就对齐，否则 `[]`）。正常 seed-0 vs PASS 指纹必须仍是 149105。

加一条 T0：`player="abc"`（以及非 dict observation）不抛、返回合法动作。不声称官方会喂这种输入。

## 4. 文档与台账（以代码和 CLI 为准）

在 origin 已更新的 RESEARCH 上追加本卡并在完成后标 `DECIDED_ACCEPT_FOUNDATION`，留下 **零张** `PLAN_READY`。§1 写明：生产源码买 30；King 家族线上峰值是 Q=32（操作者观察，2026-09-10）；latest-two 仍是 `56120209` 与 restore `56114315`；再传会挤掉 restore。

补 `[docs/SUBMISSIONS.md](docs/SUBMISSIONS.md)` 三行实际上传（本地和远端都缺）：

- `56114304` `ART-KING-WHEAT-PROBE-Q32` 挑战者；tag `sub/2026-09-09-king-opening-wheat-buy16-hold0-56120209` 不是它的 tag，Q=32 用已有本地 tag/描述对齐。
- `56114315` King restore（与 `56079669` 同 canonical）。
- `56120209` 买 16 / 留 0 挑战者。

分数必须带采集时间。本对话 CLI **2026-09-10T03:43:09Z**：`56120209=1252.2`，`56114315=1863.5`，`56114304=1962.5`（已挤出冻结）。禁止把冻结分与活跃分排序。缺 catalog 的复盘标 `PARTIAL_REVIEW`，不把 WorkBuddy 买 6 分层写成已审计 catalog。

改 `[docs/BLUEPRINT.md](docs/BLUEPRINT.md)` §4 目录树：根 `main.py` 是 King 单文件；`legacy_main.py` 才是 Hungarian shim；默认 package 只有 `main.py`。远端已加的 opponent shelf 工具保留。

改 `[docs/OPEN_SOURCE_COMPARISON.md](docs/OPEN_SOURCE_COMPARISON.md)`「本地现状」：生产是 King 72 步块 + 市场近邻；Hungarian 是 legacy。G0 与 Tschinkel 相同的货架行（farming-score / y3uanm / tetsutani-shape）不得当独立族外对照。主仓 `.research/open_source` 缺失只陈述事实，不把别的 worktree 路径写进契约。

## 验收

默认 `pytest -q`；再跑与改动相关的 release：指纹、打包、King baseline、winrate_gate 单测。因改了根 `main.py` 外层：`tools/boundary_scan.py`、`tools/smoke720.py`、`tools/package.py`。King vs PASS seed-0 奖励仍为 149105。不跑 promotion Wilson、不上传。

决策：契约修复成立；不授权挑战者；下一张行为卡必须从更新后的 `origin/main` 新开，并从 opponent shelf 扫对手，对照买 30 源码、家族线上峰值参考 Q=32。