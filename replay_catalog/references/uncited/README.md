# 这个目录里的东西不可引用

`replay_catalog/references/uncited/` 存放**缺 `captured_at`/`source`/`kind` 任一项、或已被判为
"不是外部观察"**的历史文件。它们留在仓库里是因为文件名与体积记录了当时做过什么，
但按 `AGENTS.md` 的证据规矩**不得作为依据引用**，也不得为了让它们可引用而回填字段。

移入原因（2026-09-27 实测）：`tools/provenance_gate.py --check` 把 `references/` 与派生产物混在一起，
接手方要逐个打开才能分辨能不能引。这里放的 8 个文件在仓库内**零引用**（移动前用
`git ls-files` 全库文本查过文件名），所以搬动不断任何链。

**其余 25 个不可引用件仍留在 `references/`**：它们被 `docs/*`、预注册或结果台账点名引用，
搬走只会把引用变成断链。判断"能不能引"只问一条命令：

```
python tools/provenance_gate.py --check      # 退出码非 0 就是不能引
python tools/provenance_gate.py --report     # 逐行给出 missing=… 或 reason=…
```
