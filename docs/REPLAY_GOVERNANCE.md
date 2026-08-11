# Replay 治理规范

`replay/` 是本地原始数据缓存，保持 gitignored。版本库中的可审查真源是
`replay_catalog/`：只有原始 JSON 存在且字节哈希一致时，catalog 记录才有效。

## 本轮可验收目标

1. 对齐 `55413748` 之后的提交、代码和 Git 变更，完整下载 `55422258` 对局。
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
  reference/frozen-pool/*.json                  # 测试使用的压力池来源
replay_catalog/
  submissions/<submission-id>.json              # tracked 派生 manifest
  references/{top-manual,frozen-pool}.json
```

原始文件可能达到数百 MB，不进入 Git。catalog 记录 episode ID、seed、队伍、
reward/status、精确队伍座位、SHA-256、相对路径、操作计数、扩地时间线和
plant/structure/animal 峰值。submission manifest 还记录动态分数快照和可选的
`git_commit`、tag、BUILD_ID、package SHA-256。

## 分类规则

- submission catalog 必须覆盖 Kaggle API 列出的全部 episode。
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

## 留存与复核

本地保留 submission raw 供复盘；Git 只保存 catalog、压缩冻结夹具和简洁报告。
raw 变化后必须重建并审查 diff，不得手改 episode record 掩盖变化。Kaggle 分数
是动态快照，不是稳定机制结论。live 前固定包哈希并审计对应 catalog，未经验证
的实验不得覆盖最终两个 submission 槽位。

## 2026-08-11 快照

`55422258` 共 29 局，其中 28 局真实匹配、1 局自博弈：12/28 胜，平均余额
66,126。`55413748` 有 25 局真实匹配：13/25 胜，平均余额 56,733。三局手工
高分样本中，所有 70k–102k 高分座位都达到 3 象限，第一、第二块新地通常约在
day 6/day 10 解锁。这足以要求重测 cap2，但不能直接授权修改生产上限。
