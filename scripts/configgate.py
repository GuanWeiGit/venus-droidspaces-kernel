#!/usr/bin/env python3
"""Config gate: built .config must stay ABI-compatible with the stock MIUI 14 config.

Usage: configgate.py <stock.config> <built.config> <report.txt>

Checks
  1. every stock `=y` symbol that still exists in the built config must remain `=y`
  2. every stock `=m` symbol must remain `=m` or become `=y`
  3. the Droidspaces options must be `=y`
  4. the kABI-breaking / Magisk-conflicting options must NOT be `=y`
Any failure means struct layouts may have moved: do not flash.
"""
import re
import sys

REQUIRED = """SYSVIPC POSIX_MQUEUE IPC_NS PID_NS USER_NS UTS_NS NET_NS DEVTMPFS
NETFILTER_XT_MATCH_ADDRTYPE IP6_NF_NAT IP6_NF_TARGET_MASQUERADE MACVLAN
NETFILTER_XT_TARGET_LOG NETFILTER_XT_MATCH_RECENT IP_SET IP_SET_HASH_IP
IP_SET_HASH_NET NETFILTER_XT_SET TMPFS_POSIX_ACL TMPFS_XATTR""".split()
FORBIDDEN = "CFS_BANDWIDTH CGROUP_PIDS CGROUP_DEVICE KSU KSU_SUSFS".split()


def parse(path):
    d = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.strip()
        m = re.match(r"^(CONFIG_[A-Z0-9_]+)=(.*)$", line)
        if m:
            d[m.group(1)] = m.group(2)
            continue
        m = re.match(r"^# (CONFIG_[A-Z0-9_]+) is not set$", line)
        if m:
            d[m.group(1)] = "n"
    return d


def main():
    base = parse(sys.argv[1])
    built = parse(sys.argv[2])
    report = sys.argv[3] if len(sys.argv) > 3 else None

    out = []
    fail = 0

    lost_y = sorted(k for k, v in base.items() if v == "y" and k in built and built[k] != "y")
    lost_m = sorted(k for k, v in base.items() if v == "m" and k in built and built[k] not in ("m", "y"))
    absent = sorted(k for k, v in base.items() if v in ("y", "m") and k not in built)
    gained_y = sorted(k for k, v in built.items() if v == "y" and base.get(k, "n") != "y")

    out.append(f"stock symbols: {len(base)}  built symbols: {len(built)}")
    out.append(f"stock =y lost in build           : {len(lost_y)}")
    for k in lost_y:
        out.append(f"  LOST_Y  {k}: stock={base[k]} built={built[k]}")
    out.append(f"stock =m lost in build           : {len(lost_m)}")
    for k in lost_m:
        out.append(f"  LOST_M  {k}: stock={base[k]} built={built[k]}")
    out.append(f"stock =y/=m symbols not in tree  : {len(absent)}")
    out.append("  " + " ".join(absent))
    out.append(f"newly enabled (stock != y -> built y): {len(gained_y)}")
    for k in gained_y:
        out.append(f"  GAINED  {k}: stock={base.get(k, 'absent')} built=y")

    if lost_y or lost_m:
        fail = 1

    out.append("--- Droidspaces required options ---")
    for s in REQUIRED:
        k = "CONFIG_" + s
        ok = built.get(k) == "y"
        out.append(f"  [{'OK' if ok else 'FAIL'}] {k}={built.get(k, 'absent')}")
        if not ok:
            fail = 1

    out.append("--- must stay disabled ---")
    for s in FORBIDDEN:
        k = "CONFIG_" + s
        v = built.get(k, "absent")
        ok = v != "y"
        out.append(f"  [{'OK' if ok else 'FAIL'}] {k}={v}")
        if not ok:
            fail = 1

    out.append("VERDICT: " + ("CONFIG OK" if not fail else "CONFIG DRIFT - DO NOT FLASH"))
    text = "\n".join(out)
    print(text)
    if report:
        open(report, "w", encoding="utf-8").write(text + "\n")
    return 0 if not fail else 1


if __name__ == "__main__":
    sys.exit(main())
