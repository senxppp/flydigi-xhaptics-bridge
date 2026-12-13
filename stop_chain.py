#!/usr/bin/env python3
"""一键干净停止八爪鱼 k5 全链路（引擎 / 服务 / 写进程 / 虚拟设备）。

只按「命令行特征」杀本项目进程，不碰其他程序；不递归删除任何文件。
用法：python -I stop_chain.py  或直接双击 Stop-全链路.bat
"""
import os
import subprocess
import sys
import time

BASE = os.path.dirname(os.path.abspath(__file__))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _ini_paths():
    """与 app.py / reload_chain.py 共用 app.ini，不另存一份路径。"""
    import configparser
    d = {"usbip": "", "python": ""}
    try:
        cp = configparser.ConfigParser()
        cp.read(os.path.join(BASE, "app.ini"), encoding="utf-8")
        if cp.has_section("paths"):
            for k in d:
                d[k] = (cp.get("paths", k, fallback="") or "").strip()
    except Exception:
        pass
    return d


_P = _ini_paths()
PY = _P["python"] or sys.executable
USBIP = _P["usbip"]

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def log(m):
    print(m, flush=True)


def ps(cmd):
    try:
        return subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                              capture_output=True, timeout=60,
                              creationflags=NO_WINDOW)
    except Exception as e:
        log("  powershell 调用失败: %r" % e)
        return None


def main():
    log("1/6 停 app.exe（看门狗必须最先杀，否则会把引擎/server 自动拉回来）")
    subprocess.run(["taskkill", "/F", "/IM", "app.exe"],
                   capture_output=True, timeout=30, creationflags=NO_WINDOW)
    ps("Get-Process 'xHaptics Engine' -EA SilentlyContinue | Stop-Process -Force -EA SilentlyContinue")
    ps("Get-CimInstance Win32_Process -Filter \"Name='crashpad_handler.exe'\" | "
       "Where-Object { -not (Get-Process -Id $_.ParentProcessId -EA SilentlyContinue) } | "
       "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -EA SilentlyContinue }")

    log("2/6 停本项目 python 链路进程与 server/k5_writer EXE（按命令行特征，不误伤其他 python）")
    ps("Get-CimInstance Win32_Process -Filter \"Name like '%python%'\" | "
       "Where-Object { $_.CommandLine -match "
       "'usbip_apex6|tcp_proxy|xinput_activity|k5_writer|watchdog|auto_keepalive|vibe_monitor|play_test_tone|run_live_test|hotplug' } | "
       "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -EA SilentlyContinue }")
    # 2026-12-13 修复：server.exe / k5_writer.exe 是独立 EXE，python 过滤器匹配不到，
    # 之前每次都残留、靠手动 taskkill 补刀。这里正式并入。
    for exe in ("server.exe", "k5_writer.exe"):
        subprocess.run(["taskkill", "/F", "/IM", exe],
                       capture_output=True, timeout=30, creationflags=NO_WINDOW)
    time.sleep(1)

    log("3/6 摘除虚拟设备")
    try:
        subprocess.run([USBIP, "detach", "-p", "1"], capture_output=True,
                       timeout=30, creationflags=NO_WINDOW)
    except Exception as e:
        log("  detach 跳过: %r" % e)
    try:
        subprocess.run(["pnputil", "/remove-device", r"USB\VID_37D7&PID_2502"],
                       capture_output=True, timeout=30, creationflags=NO_WINDOW)
    except Exception as e:
        log("  remove-device 跳过: %r" % e)

    log("4/6 核对残留")
    r = ps("Get-CimInstance Win32_Process | Where-Object { "
           "$_.Name -in @('app.exe','server.exe','k5_writer.exe') -or "
           "$_.Name -like '*xHaptics*' } | Select-Object -ExpandProperty ProcessId")
    left = (r.stdout or b"").decode("utf-8", "replace").strip() if r else ""
    log("  残留核心进程: %s" % (left or "无"))

    # 5/6 HidHide 退出清理（2026-12-04）：撤销本链路的隐藏与 cloak，防止残留
    # 配置挡住第三方工具（ApexSenseBridge 检测到"已有 HidHide 配置"会拒绝接管）。
    # 链路启动后自愈线程 60s 内自动补隐，所以这里清掉是无副作用的。
    log("5/6 HidHide 退出清理（撤隐藏 + cloak-off）")
    try:
        rr = subprocess.run([PY, "-I", os.path.join(BASE, "tools", "hidhide_revert.py")],
                            capture_output=True, timeout=120,
                            creationflags=NO_WINDOW)
        out = (rr.stdout or b"").decode("utf-8", "replace")
        for line in out.splitlines():
            if line.strip():
                log("  " + line.strip())
        if rr.returncode != 0:
            log("  清理返回码 %d（不阻断停链；可手动跑 tools/hidhide_revert.py）" % rr.returncode)
    except Exception as e:
        log("  清理跳过: %r" % e)

    log("6/6 完成")
    return 0


if __name__ == "__main__":
    sys.exit(main())
