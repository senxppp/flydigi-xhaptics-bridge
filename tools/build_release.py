#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 Windows 发布包，并在打包前/后校验必备文件。

建议在 Windows 上执行：
    python -m pip install pyinstaller hidapi
    python -I tools/build_release.py

本脚本会分别构建 app.exe、server.exe、k5_writer.exe，再复制配置与界面资源到
dist/release；最后调用 check_release_package.py 校验，避免再次漏带 k5_writer.exe。
"""
from pathlib import Path
import shutil
import subprocess
import sys

# GitHub Actions runner 控制台默认 cp1252：末尾 [PASS] 中文 print 会直接
# UnicodeEncodeError 把构建判败（第二次 runner 实锤）。强制 UTF-8 输出。
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import check_release_package  # noqa: E402

BUILD = ROOT / "dist" / "build"
RELEASE = ROOT / "dist" / "release"

EXE_BUILDS = [
    ("app", "app.py", ["--windowed"]),
    ("server", "usbip_apex6.py", ["--console"]),
    ("k5_writer", "k5_writer.py", ["--console"]),
]

DATA_ITEMS = [
    "motor_config.json",
    "app.ini.example",
    "README.md",
    "ui",
    "assets/icon.ico",
    "Start-全链路.bat",
    "Stop-全链路.bat",
]


def clean_release() -> None:
    if RELEASE.exists():
        shutil.rmtree(RELEASE)
    RELEASE.mkdir(parents=True)


def build_exe(name: str, source_name: str, mode_args: list[str]) -> None:
    source = ROOT / source_name
    if not source.is_file():
        raise FileNotFoundError(source)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        *mode_args,
        "--name", name,
        "--distpath", str(BUILD / "dist"),
        "--workpath", str(BUILD / "work"),
        "--specpath", str(BUILD / "spec"),
        str(source),
    ]
    if name == "k5_writer":
        cmd.append("--hidden-import=hid")

    print("[build] %s <- %s" % (name, source_name))
    subprocess.run(cmd, check=True, cwd=ROOT)

    built_exe = BUILD / "dist" / ("%s.exe" % name)
    if not built_exe.is_file():
        raise FileNotFoundError(built_exe)
    shutil.copy2(built_exe, RELEASE / built_exe.name)


def copy_data() -> None:
    for item in DATA_ITEMS:
        src = ROOT / item
        dst = RELEASE / item
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            # copy2 不会自建父目录：assets/icon.ico 的父目录 release/assets
            # 不存在时直接 WinError 3（runner 上首跑实锤）
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def main() -> int:
    if sys.platform != "win32":
        print("[error] PyInstaller 不是交叉编译器：生成 Windows exe 必须在 Windows 上运行。")
        return 2

    clean_release()
    for name, source, mode_args in EXE_BUILDS:
        build_exe(name, source, mode_args)
    copy_data()

    missing, empty = check_release_package.check_path(RELEASE)
    if missing or empty:
        code = check_release_package.main([str(RELEASE)])
        return code

    archive = ROOT / "dist" / "haptic-bridge-release-win64.zip"
    if archive.exists():
        archive.unlink()
    shutil.make_archive(str(archive.with_suffix("")), "zip", RELEASE)
    print("[PASS] 发布目录: %s" % RELEASE)
    print("[PASS] 压缩包: %s" % archive)
    return 0


if __name__ == "__main__":
    sys.exit(main())
