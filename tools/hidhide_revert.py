#!/usr/bin/env python3
"""一键解除本链路的 HidHide 隐藏（退出清理 / 回滚开关）。

v2（2026-12-04）：不再依赖写死的实例路径——按 VID_37D7&PID_2501 模式匹配
dev-list 里的所有条目逐个解除。实例路径随重插/换口会变，旧版只清两条固定
ID 会留幽灵条目，而第三方工具（如 ApexSenseBridge）只要检测到"已有 HidHide
配置"就拒绝接管，幽灵条目也会挡它。链路启动后自愈线程会自动补隐，本脚本
随时可安全执行。需要管理员权限（与配置时一致）。
用法：python -I tools/hidhide_revert.py
"""
import os
import re
import subprocess
import sys

def _find_cli():
    """新版 HidHide 安装路径是架构中立的（HidHide\\HidHideCLI.exe），
    旧版才在 x64 子目录——先查新路径再回退。"""
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    root = os.path.join(pf, "Nefarius Software Solutions", "HidHide")
    for rel in ("HidHideCLI.exe", os.path.join("x64", "HidHideCLI.exe")):
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            return p
    return os.path.join(root, "HidHideCLI.exe")


CLI = _find_cli()
PAT = "VID_37D7&PID_2501"      # 只清本链路管理的物理手柄条目，不碰别人的
LEGACY = [                      # dev-list 查询失败时的兜底（旧版写死的两条）
    r"USB\VID_37D7&PID_2501&MI_00\6&30DF0C63&0&0000",
    r"HID\VID_37D7&PID_2501&IG_00\8&2173FFBC&0&0000",
]


def run(*args):
    return subprocess.run([CLI] + list(args), capture_output=True, text=True,
                          timeout=15)


def main():
    if not os.path.isfile(CLI):
        print("HidHideCLI 不存在，跳过清理")
        return 0
    r = run("--dev-list")
    if r.returncode == 0:
        targets = sorted({x for x in re.findall(r'"([^"]+)"', r.stdout or "")
                          if PAT.upper() in x.upper()})
    else:
        targets = sorted(set(LEGACY))   # dev-list 都读不到，退回旧兜底
    ok = 0
    for iid in targets:
        rr = run("--dev-unhide", iid)
        ok += (rr.returncode == 0)
        print("[%s] dev-unhide %s" % ("OK" if rr.returncode == 0 else "FAIL", iid))
    rr = run("--cloak-off")
    print("[%s] cloak-off" % ("OK" if rr.returncode == 0 else "FAIL"))
    left = run("--dev-list").stdout.strip()
    print("剩余隐藏列表:", left or "(空)")
    return 0 if (not targets or ok == len(targets)) else 1


if __name__ == "__main__":
    sys.exit(main())
