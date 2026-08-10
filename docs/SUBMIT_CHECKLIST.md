# SUBMIT_CHECKLIST（每次提交前逐项勾）

- [x] `python tools/print_build_id.py` 记录 BUILD_ID（四段式：VERSION+VCS7.CAPS_SHA8.LEDGER_SHA8.BUDGET_SHA8；提交后以 clean Git SHA 重打）
- [x] T0–T6 对应强制集全绿（`.venv/bin/python -m pytest tests -q` → 354 passed）
- [x] `python tools/boundary_scan.py` 通过（导入方向 + `LAYER` 一致性门禁）
- [x] `python tools/smoke720.py` 720 满、0 Error、终局可清算
- [x] 打包冒烟：`python tools/package.py` 生成 `sub.tar.gz`，校验根目录 `main.py`、无越界成员、无 `__pycache__`（PACKAGE OK；当前 71.6 KiB / 48 members）
- [x] `python tools/perf_baseline.py` 记录性能基线（cold 28.6ms；normal p99 1.37ms；day-boundary p99 0.48ms；status DONE/DONE）
- [x] 已知缺口已写入 `SUBMISSIONS.md`：E4/E5 已关闭；E6 消融关闭但消费者默认 off；routing A/B 完成但生产仍 legacy；A5、A4、η 和后半程路线/市场模型仍开放；终局物流与 day-29 雇工浪费已修复
- [x] 出包：**使用 `python tools/package.py`，禁止手搓 `tar`**（手搓 `tar -czf sub.tar.gz main.py src` 会带入 `__pycache__` 且缺 `package.py`/`perf_baseline.py`，与 PKG-003 绝对路径扫描冲突）
