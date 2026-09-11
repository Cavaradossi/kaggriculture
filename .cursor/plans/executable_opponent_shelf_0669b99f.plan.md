---
name: Executable opponent shelf
overview: FOUNDATION 卡：把已审计公开 notebook 和冻结夹具收成可加载、hash 钉死的 IsolatedFileAgent 对手台。下载的目的是进 catalog、能 spawn、有 G0 指纹，不是分类表。第三方字节留在 gitignored 提取物；CI 缺开源缓存不红。不改生产、不上传、不做 Wilson。
todos:
  - id: prereg-branch
    content: 从 origin/main 开 exp/win/opponent-shelf；写 PLAN_READY 预注册与 RESEARCH 卡；种子只记 seed 0 身份探针；预注册列出 canonical 开源 agent_id
    status: completed
  - id: catalog-loader
    content: 新建 opponent_shelf.json 与 tools/opponent_shelf.py；抽 IsolatedFileAgent；移植 q32/buy16 到 tests/fixtures/opponents/；引用 king/tschinkel 不复制
    status: completed
  - id: oss-extract-register
    content: 从 notebook/tar 解出 canonical 独立 main.py 到 .research/open_source/extracted_agents/<id>/；catalog 追加 research_untracked；本机 audit --include-untracked 与 seed 0 vs PASS 必过；克隆折叠；禁止 _code.py
    status: completed
  - id: audit-tests
    content: t0：git 四条哈希钉死、未编目失败、append 不改旧行；CI 对缺 gitignored 开源行 skip；本机 include-untracked 缺提取物失败
    status: completed
  - id: docs-stop
    content: BLUEPRINT/TESTING/REPLAY_GOVERNANCE/EVAL-01 输入更新；确认 main.py 未动、不上传
    status: completed
isProject: false
---

# 可执行对手台（FOUNDATION）

## 这张卡是干什么的

下载开源不是为了列家族表。下一张生产卡要能 `scan` 到 0909 / King / Tschinkel 并 **真的打一局**。本卡把那些字节收进 `[replay_catalog/opponent_shelf.json](replay_catalog/opponent_shelf.json)`，用 IsolatedFileAgent 加载，seed 0 vs PASS 记下 `g0_pass_digest`。分类、克隆折叠、双根路径只是为了 **一条身份一行**，避免马甲重复和把分析本当成 bot。

「纳入体系」= catalog 行 + 可 spawn 的 `main.py` + G0 指纹。不是写进根 `[main.py](main.py)`，也不是这张卡就 Wilson 对打（那是后面 EVAL-01 消费卡）。作者自称胜率不是登记条件；**能加载**才是。

新卡 `CARD-OPPONENT-SHELF`：`FOUNDATION`，`submission_capable=no`，`distance_to_upload=none`。Problem ID：`EVAL-01`，顺带守住 `OPP-01`（公开买麦标签 ≠ 可执行对手）。

从最新 `origin/main` 开 `exp/win/opponent-shelf`。不要在 `exp/win/opp-opening-wheat-precheck` 上续做。不重用种子 `3982–4205`。身份探针 seed 0 标 `not_an_allocation`。

不改根 `main.py`、不改 King 磁带、不上传、不把 UNVERIFIED 源码复制进 `src/agent` / 根 `main.py` / `tests/fixtures/opponents/`、不手写买 6 假对手、不改 king/tschinkel `[manifest.json](tests/fixtures/submissions/manifest.json)`。

```mermaid
flowchart TD
  nbs["gitignored notebooks and tars"] --> extract["Extract standalone main.py per family"]
  extract --> catalog["Append research_untracked row"]
  ours["king tschinkel q32 buy16 git fixtures"] --> catalog
  catalog --> audit["Fail-closed hash"]
  audit --> load["IsolatedFileAgent seed0 vs PASS"]
  load --> g0["Record g0_pass_digest"]
```

## 后向兼容（硬约束）

- **追加不改写**：catalog 旧行的 `agent_id`、`path`、`source_sha256` 不可变。同一策略新字节用**新** `agent_id`。
- **未编目即失败**：`tests/fixtures/opponents/` 多出一个 `main.py` 而 catalog 没有行 → 失败。`.research/**` 里多一个 ipynb **不**失败。
- **缺文件/哈希漂了**：git 跟踪行对齐 `[tools/replay_catalog.py](tools/replay_catalog.py)` `audit`。`research_untracked`：默认 CI 缺文件 skip；**本机** `audit --include-untracked` 缺 canonical 提取物或哈希漂了 → 失败。
- **回放**：不改写 `[replay_catalog/submissions/*.json](replay_catalog/submissions)`。分组从当局动作现算。
- **许可证**：UNVERIFIED 不得进生产或 git 夹具。提取物只放 gitignored `.research/open_source/extracted_agents/<agent_id>/main.py`。catalog（tracked JSON）只存路径、SHA、`captured_at`、`source`、`aliases`。
- **King/Tschinkel 夹具**：仍由 `[tests/t0_contract/test_king_baseline.py](tests/t0_contract/test_king_baseline.py)` 钉死。对手台 **引用** 路径，不复制第二份字节。
- **双根**：主仓 `D:\project\kaggriculture\.research\open_source` 与 worktree `.research/open_source` 分开写 `source`。重叠 slug 哈希不同则以带时间的新 pull 为准。

## 两层登记（都要做）

**Git / CI 层（四条，`kind=file`，`license_status=ours`）**：没开源缓存的机器也能绿。

| agent_id | 路径 | 来源 |
| --- | --- | --- |
| `king-buy30` | `[tests/fixtures/submissions/king/main.py](tests/fixtures/submissions/king/main.py)` | `56079669`；公开 King + 两行包装，不是 notebook 原文 `26ffba52…` |
| `tschinkel-router` | `[tests/fixtures/submissions/tschinkel/main.py](tests/fixtures/submissions/tschinkel/main.py)` | `56079695` |
| `q32-buy32-hold5` | `tests/fixtures/opponents/q32-buy32-hold5/main.py` | 从 `[contestants/q32/main.py](src/agent/experiments/results/opp_opening_wheat_precheck/contestants/q32/main.py)` 移植；公开身份 `56114304`；**不要**写入 king/tschinkel `manifest.json` |
| `buy16-hold0` | `tests/fixtures/opponents/buy16-hold0/main.py` | 从 `[contestants/buy16/main.py](src/agent/experiments/results/opp_opening_wheat_precheck/contestants/buy16/main.py)` 移植；诊断对照；公开身份 `56120209` |

**本机开源层（canonical 家族，`kind=research_untracked`，`license_status=UNVERIFIED`）**：这是下载的交付物。解出独立 `def agent` 的 `main.py`（禁止把 notebook 拼接 `_code.py` 当对手），追加 catalog，本机 seed 0 vs PASS。马甲只进 `aliases`。

必须解出并登记（有 tar/`write_main_py`/已抽出 `yamakawanin_main.py` 的优先；解不出则本卡 `BLOCKED` 写原因，不得假装登记）：

| agent_id | canonical 源（2026-09-09 快照） | 折叠进 aliases、不再开行 |
| --- | --- | --- |
| `oss-shop-router-0909` | `yhay81/shop-router-0909` | `aurax7/...-reactive-v2`、`guruprasaathas111/...-economic-policy-v2` |
| `oss-shop-router-0908` | `yhay81/shop-router-0908` | `navazshfathi`、`nusrati/2715-6`、主仓 FarmSignalEngine |
| `oss-king-v4e-rc4-public` | notebook 宣称 `main.py` `26ffba52…`（已有 `extracted/yamakawanin_main.py`） | 不得覆盖 `king-buy30` |
| `oss-seven-turn-rescue` | `dmitriigluzdov/...-seven-turn-rescue` | `flexonafft/...-most-powerfull-route` |
| `oss-tschinkel-93-8` | `thomastschinkel/...-93-8-win-rate-public-state-router` | |
| `oss-tschinkel-95-5` | `thomastschinkel/...-95-5-win-rate-via-replay-routing` | |
| `oss-farming-score` | payload `1dc166ae…`（lynnsakurai math / Arlene） | `tokenjunkielabs`、`kunaldesale2408` |
| `oss-ahmed-v27` | `ahmedberatozer/notebookfea7d71a35` | 新 pull `evgendvorkin/kaggriculture`（近克隆） |
| `oss-aurax7-reactive-router` | 优先主仓 Yaxon 跑通本（更完整 chassis）；与 live 57602 字节不同则 `source` 写清哪份 | |
| `oss-y3uanm-v4-impact` | 仅主仓 `y3uanm/...-market-impact-router-v4`（74.5 磁带 + `_rank_sell_orders`）。y3uanm v5 是旧 74.5 文，不另开行 | |

上表之外、同样能解出独立 `main.py` 的（prvsiyan 两份、Gluzdov cow-placement、mzcao7、tetsutani、Farming Score V4、yamakawanin 公开态多路、Ahmed v25）：**同一张卡追加**，仍折叠克隆。解不出或 C++ → 不登记 file agent，在预注册写 `not_loadable`。

**不登记为对手：** Apex / Adaptive Farm（C++）；分析本（Decision Trees、X-ray、Market Machine、800 paired、Dariush、DNA、fierus、daily meta、what-wins、Daily Top、nagatakengo、101、zhincez 88% 文、bovard starter）；讨论帖；`salemali7/kaggriculture-2900`。

`tools/scripted_opponents.py` 可用 `kind=scripted`。本卡不新写买 6。

每条 file 行必填：`agent_id`、`kind`、`path`、`source_sha256`、`captured_at`、`source`、`license_status`；加载成功后填 `g0_pass_digest`。缺 `captured_at`/`source` 不得被引用。开源行 `optional_in_ci: true`，**不是** optional_on_implementing_machine。

## 2026-09-09 盘点（手段，不是交付物）

`kernels_list_20260909T154024Z.json`，`captured_at` **2026-09-09T15:40:24Z**，461 份。本卡不拉全量。主仓约 17 份 ipynb 与 worktree `pulls_20260909/`（35+6）必须当「已看见」。King notebook 与夹具差两行包装，不是漏下载。主仓旧、worktree 新：`evgendvorkin`、`smart-farm-strategy-lab`、Yaxon vs live aurax7。

讨论区无新可执行 agent。461 未穷尽不得写成公开场已扫完。

## 实现落点

- Catalog：`[replay_catalog/opponent_shelf.json](replay_catalog/opponent_shelf.json)`（tracked）。
- 提取物：`.research/open_source/extracted_agents/<agent_id>/main.py`（gitignore）。
- 加载器：`[tools/isolated_file_agent.py](tools/isolated_file_agent.py)`。两文件互打禁止 `[tools/winrate_gate.py](tools/winrate_gate.py)`。
- 工具：`[tools/opponent_shelf.py](tools/opponent_shelf.py)`：`scan` / `audit` / `fingerprint` / `append` / `extract`（或等价脚本）。`append` 拒覆盖已有 SHA。`audit` 默认 skip 缺失 untracked；`--include-untracked` 本机必过 canonical 表。
- 测试：`[tests/t0_contract/test_opponent_shelf.py](tests/t0_contract/test_opponent_shelf.py)` 只强制 git 四条。开源 G0 写进 catalog / results，不把 720 步开源指纹放进默认 pytest。
- 文档：`[docs/RESEARCH.md](docs/RESEARCH.md)` 本卡唯一 `PLAN_READY`；BLUEPRINT 目录契约；TESTING：后续生产卡从 shelf **扫描含 untracked**（本机有提取物时）；REPLAY_GOVERNANCE 一句追加 fail-closed；EVAL-01 输入改为冻结 opponent shelf。OPEN_SOURCE_COMPARISON 只追加 2026-09-09 指针，不把作者胜率当机制证明。
- 预注册：`[src/agent/experiments/prereg/opponent_shelf.json](src/agent/experiments/prereg/opponent_shelf.json)` + seed 0。

## 验收

1. `python tools/opponent_shelf.py audit`：git 四条 fail-closed 通过。
2. 四条 seed 0 vs PASS `DONE`；`king-buy30` ≠ `tschinkel-router` ≠ `q32` ≠ `buy16` 的 G0。
3. 未编目 `tests/fixtures/opponents/**/main.py` 或改钉死字节 → 失败；`.research` 多一个 ipynb 不失败。
4. 本机 `audit --include-untracked`：canonical 开源表每条有提取物、SHA、`g0_pass_digest`；克隆未重复开 `agent_id`。
5. 默认 `pytest -q` 通过；根 `main.py` diff 空。
6. 不上传。不把 UNVERIFIED 字节 commit 进 git。

## 明确不做

智能路由、OPP-01 消费者、减 `own_buy` 再打 Q=32、HJ、按 1224 轮换、notebook 进生产或 git 夹具、Q=32 写入 king/tschinkel manifest、买 6 脚本对手、`_code.py`/C++/分析本/讨论帖当 IsolatedFileAgent、每个马甲新 `agent_id`、主仓与 worktree 当同一 SHA、拉全 461、**用分类表代替提取和 G0**、本卡 Wilson 对打公开 bot。
