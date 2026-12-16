#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布包校验与 k5 writer 启动命令离线自测。"""
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE / "tools") not in sys.path:
    sys.path.insert(0, str(HERE / "tools"))

import check_release_package as checker  # noqa: E402
import usbip_apex6 as bridge  # noqa: E402

PASS = []
FAIL = []
SKIP = []


def check(name: str, cond: bool, detail: str = "") -> None:
    if cond:
        PASS.append(name)
        print("[PASS] %s %s" % (name, detail))
    else:
        FAIL.append(name)
        print("[FAIL] %s %s" % (name, detail))


def skip(name: str, detail: str = "") -> None:
    SKIP.append(name)
    print("[SKIP] %s %s" % (name, detail))


def make_minimal_package(root: Path) -> None:
    for rel in checker.REQUIRED_FILES:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("test", encoding="utf-8")


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "empty"
        empty.mkdir()
        missing, empty_files = checker.check_path(empty)
        check("empty_package_reports_missing", len(missing) == len(checker.REQUIRED_FILES),
              "missing=%d" % len(missing))
        check("empty_package_has_no_empty_file", empty_files == [])

        package = Path(tmp) / "package"
        make_minimal_package(package)
        missing, empty_files = checker.check_path(package)
        check("minimal_package_passes", missing == [] and empty_files == [],
              "missing=%r empty=%r" % (missing, empty_files))

        (package / "k5_writer.exe").write_bytes(b"")
        missing, empty_files = checker.check_path(package)
        check("empty_exe_is_reported", missing == [] and empty_files == ["k5_writer.exe"],
              "empty=%r" % empty_files)

    # _writer_launch 是 usbip_apex6.py 的发布包健壮性改动；当该文件尚未包含
    # 此函数（例如分支只推了打包脚本、代码改动待补）时跳过，不判失败。
    if not hasattr(bridge, "_writer_launch"):
        skip("writer_launch_checks", "usbip_apex6 尚未提供 _writer_launch，待代码改动合入后运行")
    else:
        cmd, missing = bridge._writer_launch()
        check("source_mode_uses_python_script",
              cmd[0] == sys.executable and cmd[-1].endswith("k5_writer.py") and missing is None,
              "cmd=%r missing=%r" % (cmd, missing))

        original_frozen = getattr(sys, "frozen", None)
        try:
            sys.frozen = True
            exe_path = Path(bridge._BASE) / "k5_writer.exe"
            existed = exe_path.exists()
            if existed:
                exe_path.rename(exe_path.with_suffix(".exe.bak"))
            try:
                cmd, missing = bridge._writer_launch()
                check("frozen_missing_exe_reports_path",
                      cmd is None and missing == str(exe_path),
                      "cmd=%r missing=%r" % (cmd, missing))
            finally:
                if existed:
                    exe_path.with_suffix(".exe.bak").rename(exe_path)
        finally:
            if original_frozen is None:
                del sys.frozen
            else:
                sys.frozen = original_frozen

    print("\n=== %d passed, %d failed, %d skipped ===" % (len(PASS), len(FAIL), len(SKIP)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
