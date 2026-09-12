@echo off
cd /d D:\project\kaggriculture
set PYTHONUTF8=1
set PYTHONUNBUFFERED=1
set PYTHONPATH=D:\project\kaggriculture
".venv\Scripts\python.exe" tools\oss_kernel_scan.py scan
