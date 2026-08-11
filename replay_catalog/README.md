# Replay Catalog

本目录保存 gitignored `replay/` 原始缓存的 tracked manifest。JSON 由
`tools/replay_catalog.py` 生成，使用前必须针对对应 raw 目录通过 audit。

除显式的抓取快照字段外，manifest 是确定性的。不要手工修改 episode record；
raw 变化后应重建并审查 diff。submission manifest 额外记录 Kaggle 分数、状态、
当前 episode API window 和可选构建 lineage。Kaggle CLI/API 当前只返回最近窗口，
未提供可验证的生命周期全量分页；catalog 可包含已退出当前窗口的历史 episode。

原始 replay 不进 Git，因为单次提交即可达到数百 MB。catalog 是可审查契约：
它说明分析时有哪些 episode、如何识别座位，以及使用的具体字节和派生指标。
