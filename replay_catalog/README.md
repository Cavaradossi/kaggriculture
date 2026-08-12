# Replay Catalog

本目录保存 gitignored `replay/` 原始缓存的 tracked manifest。JSON 由
`tools/replay_catalog.py` 生成，使用前必须针对对应 raw 目录通过 audit。

除显式的抓取快照字段外，manifest 是确定性的。不要手工修改 episode record；
raw 变化后应重建并审查 diff。submission manifest 额外记录 Kaggle 分数、状态、
当前 episode API window 和可选构建 lineage。Kaggle CLI/API 当前只返回最近窗口，
未提供可验证的生命周期全量分页；catalog 可包含已退出当前窗口的历史 episode。

原始 replay 不进 Git，因为单次提交即可达到数百 MB。catalog 是可审查契约：
它说明分析时有哪些 episode、如何识别座位，以及使用的具体字节和派生指标。

动态 Top-N 参考池使用：

```text
.venv/bin/python tools/sync_top_replays.py --top 10 --episodes-per-team 3
.venv/bin/python tools/analyze_top_branches.py \
  --output replay_catalog/references/top-live-branches.json
```

同步器按榜单 `teamId` 查询活跃 submission，并选择与榜单分数匹配的版本；不能用
最新上传时间代替榜单版本。`top-live.json` 是有采集时间的滚动快照，不是永久固定的
benchmark；原始 replay 位于 `replay/reference/top-live/episodes/`。分析器同时记录逐字动作与
去坐标宏动作，按 49/96/161/213 回合前缀聚类，避免把不同流派混成一个公共脚本。

叙事和证据分层遵守 `docs/AGENTS.md`：本目录只保存可再生 manifest/分析结果；机制
解释写入 `docs/MODELING.md`，实施状态写入 `docs/BLUEPRINT.md`，动态快照与留存规则
写入 `docs/REPLAY_GOVERNANCE.md`，不得在 catalog 旁新增临时 review 文档。
