# SUBMIT_CHECKLIST（每次提交前逐项勾）

- [ ] `python tools/print_build_id.py` 记录 BUILD_ID
- [ ] T0–T6 对应强制集全绿（`pytest -q`）
- [ ] `python tools/boundary_scan.py` 通过
- [ ] `python tools/smoke720.py` 720 满、0 Error、终局可清算
- [ ] 打包冒烟：解压空目录仅经 `main.py` 调用跑通（见下命令）
- [ ] 已知回归已写入 `SUBMISSIONS.md`
- [ ] `tar -czf sub.tar.gz main.py src` 且 ≤100MiB、根目录有 main.py
