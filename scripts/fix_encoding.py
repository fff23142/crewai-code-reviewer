#!/usr/bin/env python
"""将 task 目录下的代码文件从 GBK/其他编码转换为 UTF-8。"""
import os
import sys
from pathlib import Path

SUPPORTED_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".go", ".java", ".rs", ".rb", ".php", ".c", ".cpp", ".h"}

folder = sys.argv[1] if len(sys.argv) > 1 else "./task"

try:
    files = [f for f in Path(folder).rglob("*") if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS]
except FileNotFoundError:
    print(f"目录不存在: {folder}")
    sys.exit(1)

for path in files:
    try:
        raw = path.read_bytes()
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            text = raw.decode('gbk')
        path.write_text(text, encoding='utf-8')
        print(f"OK {path.name}")
    except Exception as e:
        print(f"FAIL {path.name}: {e}")
