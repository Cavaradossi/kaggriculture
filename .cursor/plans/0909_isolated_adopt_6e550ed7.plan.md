---
name: 0909 Isolated Adopt
overview: 竞技场已由 Codex 结项并推送（origin/main 与本地 main 均为 9a84450）。下一张从该主线新开的生产候选卡是隔离整包采用 0909（许可证 → 夹具 → 闭环门 → 过门才改根包）。跨家族选择器不进这张卡。
todos:
  - id: fact-line
    content: git fetch 后确认 origin/main 为 9a84450；从该提交新开 exp/win/oss-0909-isolated-adopt。竞技场已结项，不要重做、不要找回已删分支。
    status: pending
  - id: license-0909
    content: 按与 King/Tschinkel 相同流程审 yhay81/shop-router-0909；写可复核记录；不通过则 BLOCKED 不拷贝
    status: pending
  - id: prereg-panel
    content: 写 PLAN_READY 卡与 prereg：夹具候选 vs 生产 King；主门直接 H2H STRICTLY_BETTER；vs Tschinkel 非 WORSE；vs aurax7 STRICTLY_BETTER；种子 4412+
    status: pending
  - id: package-sidecar
    content: 为 0909 的 actions.json 准备打包 sidecar 测试与 package.py 变更；未过门不换根 main.py
    status: pending
  - id: run-gates
    content: 许可证通过后拷进夹具并跑 train；失败则 REJECT 不读 val/holdout；全过才换生产包并跑 SUBMIT_CHECKLIST
    status: pending
  - id: upload-operator
    content: 仅全过后查当前 latest-two 与 submission_guard；上传会挤掉 King restore，须人再点一次
    status: pending
isProject: false
---

# 隔离采用 0909（跨家族路由后置）

## 你的路由问题（理解，但不做进这张卡）

不是把几盘磁带剪成一条 719 步，而是线上用公开局面在 **完整策略** 之间选择：King 块路由、Tschinkel 前缀路由、0909 商店磁带等。文档里这是 [POLICY-01](docs/PROBLEM_MAP.md) 的 contextual policy selection，也接近「离线 archetype、线上查表」。

硬限制：**各家族开局从第 1 步就不同**（King 买麦 30 vs 0909 雇工+牛羊+瓜）。商店大约步 144 才稳定可见。先走 A 的开局再改播 B 的后半盘，农场状态对不上 B 的磁带——效果上就是你说不要做的拼接。0909 **自己已经是**「前两家商店对 → 选一盘完整 719 步后续」。跨家族要么第 0 步就定（几乎没有商店信息），要么共用开局（仍停在商店磁带底盘里扩库）。King / Tschinkel 已是我们的；新许可证主要是 0909 这一支。

本卡只整包 0909。选择器只作为后续假设写进结项后的 `docs/RESEARCH.md`，不实现、不挡上传。

## 当前事实线（Codex 已结项竞技场）

本地 `main` 与 `origin/main` 均为 **`9a84450`**。`CARD-KING-SHELF-ARENA` 为 `DECIDED_ACCEPT_DIAGNOSTIC`；归档标签 `archive/win/king-shelf-arena` 已推送；竞技场分支已删。生产仍为买 30 / 卖 25。没有新对局、打包或上传。`.cursor/plans/` 不进 Git。

证据：`src/agent/experiments/results/king_shelf_arena/decision.json`（432 局完整、汇总重算一致、runner 0 crash）。种子 `4400–4411` 不重用，下一未用块 **`4412`**。组合为 `STOP_AND_REPORT`，没有第二张已开的卡。

Codex 事实修正（写入计划，避免再引用旧表）：**公开 King 12 个 seed 聚类全平 ≠ 24 局现金全平。** 逐局为 **1 胜 / 22 平 / 1 负**；seed `4411` 双座位分差 **+457 / −457**（见 `audit.json`）。后补 30 局 seed 0 身份探针标 `UNREGISTERED_POSTHOC`，不用于排名或晋级。

不要重做竞技场，不要 checkout 已删除的 `exp/win/king-shelf-arena`。0909 卡从 **`origin/main` @ `9a84450`**（fetch 后再确认哈希）新开 `exp/win/oss-0909-isolated-adopt`。

## 生产候选卡：隔离 0909

新分支：`exp/win/oss-0909-isolated-adopt`（从 fetched `origin/main` **`9a84450`**）。一张卡：`CARD-OSS-0909-ISOLATED-ADOPT`，`class=PRODUCTION_CANDIDATE`，`upload` 仅在预注册门全过且人确认 latest-two 之后。

**唯一变化**：隔离采用 `oss-shop-router-0909` 的 `main.py` + `actions.json`。不进 seven-turn / tetsutani-market-smart / Ahmed v27 / aurax7 / 0908，不调开局买麦，不做跨家族选择器。

**对照**：根 `[main.py](main.py)` 买 30 / 卖 25，`IsolatedFileAgent`。失败则生产默认不变（根文件不改或必须回退）。

### 0. 许可证（拷贝之前）

与 King / Tschinkel 同一套审查流程，不另立更严标准；按 notebook 逐个看，不能把四个 slug 合成一份授权。本卡只审 **0909**。

记录必须可复核：Kaggle slug/URL、页面 license 字段、检查日期、结论、依据。已知提取物里有 Apache 2.0 文本（`[.research/open_source/extracted_agents/oss-shop-router-0909/LICENSE.txt](.research/open_source/extracted_agents/oss-shop-router-0909/LICENSE.txt)`）；**有文件 ≠ 授权完成**（版权行/页面字段仍要核）。不通过则卡 `BLOCKED`，不拷贝、不改 `[tools/package.py](tools/package.py)`、不上传。

通过后才允许拷进 git 跟踪夹具（例如 `tests/fixtures/opponents/oss-shop-router-0909/`），**仍不写入根 `main.py`，直到闭环门全过**。

### 1. 打包契约（0909 不是单文件）

当前 `[tools/package.py](tools/package.py)` 默认只打根 `main.py`。0909 运行时读同目录 `actions.json`（约 5.5MB，远低于 100MB 上限）。门全过要换生产时，默认包必须带 sidecar：相对 `Path(__file__)`，无绝对路径、无网络、无断言当控制流。同步改 `[tests/t6_stress/test_packaging.py](tests/t6_stress/test_packaging.py)` 与 `[docs/BLUEPRINT.md](docs/BLUEPRINT.md)` / `[docs/SUBMIT_CHECKLIST.md](docs/SUBMIT_CHECKLIST.md)`。此项可在夹具上先写测试，未过门不换根文件。

### 2. 闭环门（为什么不能「只打 Tschinkel 且 STRICTLY_BETTER」）

配对指标是 seed 聚类 W/D/L，**分差不进 `STRICTLY_BETTER`**。竞技场上生产 King 对 `tschinkel-router` 已是 12W/0L（中位只多 122）。若 0909 也对 Tschinkel 全胜，配对全是平局 → `INCONCLUSIVE`，即使 0909 更强。买 32 那张「每个对手都 STRICTLY_BETTER」不能原样套在已经打满 1.0 的对手上。

预注册锁死（种子从 **4412** 起，不重用 `3982–4411`）：

- **主门（直接 H2H）**：0909 夹具 vs 生产 King，双座位。这是整包采用问题本身，不是族内买麦镜像。要 `STRICTLY_BETTER`。
- **场上 1**：双方都打 `tschinkel-router`。要求 **不是 `WORSE`**（King 已接近满分；禁止 0909 把已收编的 Tschinkel 打崩）。
- **场上 2**：双方都打指纹不同于 0909 族的对手，且 King 在筛查里明显更弱——锁 `oss-aurax7-reactive-router`（不要 seven-turn / market-smart / Ahmed v27）。要 `STRICTLY_BETTER`。用来回答「不是只克 King 磁带」。

train 64 seed 双座位；任一门失败则 `DECIDED_REJECT`，不读 validation/holdout，不改根包。全过才读 val，再 holdout。对照与候选都走 `IsolatedFileAgent`。复用 `[tools/out_of_family_panel.py](tools/out_of_family_panel.py)` 的配对口径，为「候选 vs 对照直接打」加一条或小扩展，不要新口径。

0 crash / 非法动作。UNVERIFIED 在许可证通过前不得进 `src/agent`、根 `main.py`、夹具。

### 3. 过门之后才谈打包上传

仅当 train+val+holdout 全过：把夹具写入根 `main.py` + `actions.json`，打开 sidecar 打包，跑 `[docs/SUBMIT_CHECKLIST.md](docs/SUBMIT_CHECKLIST.md)`（pytest、boundary、smoke720、package、指纹）。`submission_guard`：新行为指纹，角色 `challenger`。

**上传会挤掉 latest-two 里的 King restore**（CLI `captured_at` **2026-09-10T03:43:09Z**：买 16 `56120209` / King restore `56114315`）。上传前必须再查一次官方 latest-two，不能用过期快照。本卡可以进发布核验；**实际 `kaggle submit` 仍要人点一次**。

失败或许可证 `BLOCKED`：生产保持买 30 King；开局买麦保持关闭。

```mermaid
flowchart TD
  fact[Fetch origin/main 9a84450]
  lic[License review 0909 notebook only]
  copy[Copy to git fixture not root]
  train[Train 64: H2H vs King plus Tschinkel not-WORSE plus aurax7 STRICTLY_BETTER]
  val[Validation then holdout]
  pkg[Write root main plus actions.json and package sidecar]
  up[submission_guard and operator upload]
  stop[Reject: keep King buy 30]
  fact --> lic
  lic -->|fail| stop
  lic -->|pass| copy
  copy --> train
  train -->|fail| stop
  train -->|pass| val
  val -->|fail| stop
  val -->|pass| pkg
  pkg --> up
```



## 明确不做

- 磁带拼接、跨家族选择器、把 aurax7 修补打进 0909、seven-turn 换盘
- 再搜开局买麦
- 重做竞技场或找回已删的 `exp/win/king-shelf-arena`
- 许可证未过就拷贝或打包
- 用对 King 的中位差给簇内排名或代替本卡门禁

