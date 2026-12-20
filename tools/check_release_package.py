#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布包完整性校验：确保三个 exe 与运行所需配置/界面资源同时入包。

用法：
    python -I tools/check_release_package.py [dist/release 或 zip 路径]

退出码 0 表示必备文件齐全且非空；1 表示缺件或存在空文件。
"""
from pathlib import Path
import sys
import zipfile

# runner 控制台默认 cp1252：本脚本的中文 print（含成功路径的 [PASS]）会
# UnicodeEncodeError。强制 UTF-8 输出，与 build_release.py 同款保护。
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = [
    "app.exe",
    "server.exe",
    "k5_writer.exe",
    "motor_config.json",
    "app.ini.example",
    "README.md",
    "ui/index.html",
    "ui/style.css",
    "ui/app.js",
    "assets/icon.ico",
    "Start-全链路.bat",
    "Stop-全链路.bat",
]


def _files_from_directory(path: Path) -> dict[str, Path]:
    return {p.relative_to(path).as_posix(): p for p in path.rglob("*") if p.is_file()}


def _files_from_zip(path: Path) -> tuple[dict[str, str], dict[str, int]]:
    with zipfile.ZipFile(path) as zf:
        entries = {info.filename: info.filename for info in zf.infolist() if not info.is_dir()}
        sizes = {info.filename: info.file_size for info in zf.infolist() if not info.is_dir()}
    return entries, sizes


def check_path(path: Path) -> tuple[list[str], list[str]]:
    """返回 (缺失文件, 空文件)；列表为空代表发布包完整。"""
    if not path.exists():
        return ["<发布目录/压缩包不存在: %s>" % path], []

    if path.suffix.lower() == ".zip":
        entries, sizes = _files_from_zip(path)
    else:
        files = _files_from_directory(path)
        entries = {name: p for name, p in files.items()}
        sizes = {name: p.stat().st_size for name, p in files.items()}

    missing: list[str] = []
    empty: list[str] = []
    for rel in REQUIRED_FILES:
        if rel not in entries:
            missing.append(rel)
        elif sizes.get(rel, 0) == 0:
            empty.append(rel)
    return missing, empty


def main(argv: list[str]) -> int:
    target = Path(argv[1]).resolve() if len(argv) > 1 else ROOT / "dist" / "release"
    missing, empty = check_path(target)

    if missing:
        print("[FAIL] 发布包缺少以下文件：")
        for rel in missing:
            print("  - %s" % rel)
    if empty:
        print("[FAIL] 以下文件为空：")
        for rel in empty:
            print("  - %s" % rel)

    if missing or empty:
        print("\n发布包不完整；请检查 PyInstaller 是否同时构建 app/server/k5_writer 三个 exe，"
              "并复制配置与 ui 资源。")
        return 1

    print("[PASS] 发布包必备文件齐全：%s" % target)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
