#!/usr/bin/env python3
"""CRC gate: every symbol imported by a stock vendor module must keep its CRC.

Usage: crcgate.py <vendor_versions.json> <Module.symvers> [report.txt]

Why: this device has CONFIG_MODVERSIONS=y and 223 prebuilt vendor modules in
/vendor/lib/modules/5.4-gki. If the CRC of an exported symbol they import moves,
the module refuses to load and Wi-Fi / audio / camera / display die (bootloop).
"""
import json
import sys


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    ref_path, symvers_path = sys.argv[1], sys.argv[2]
    report_path = sys.argv[3] if len(sys.argv) > 3 else None

    ref = json.load(open(ref_path, encoding="utf-8"))
    vendor = ref["symbols"]

    built = {}
    with open(symvers_path, encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 2:
                continue
            try:
                crc = int(parts[0], 16)
            except ValueError:
                continue
            built[parts[1]] = crc

    if not built:
        print("ERROR: Module.symvers is empty - kernel was not built with CONFIG_MODVERSIONS or modpost did not run")
        return 2

    missing, mismatch, ok = [], [], 0
    for sym, crc in sorted(vendor.items()):
        if sym not in built:
            missing.append((sym, crc))
        elif built[sym] != crc:
            mismatch.append((sym, crc, built[sym]))
        else:
            ok += 1

    lines = []
    lines.append(f"vendor modules referenced symbols : {len(vendor)}")
    lines.append(f"built kernel exported symbols     : {len(built)}")
    lines.append(f"matching CRCs                     : {ok}")
    lines.append(f"CRC MISMATCHES                    : {len(mismatch)}")
    lines.append(f"SYMBOLS MISSING FROM BUILD        : {len(missing)}")
    if mismatch:
        lines.append("--- mismatched symbols (symbol, vendor_crc, built_crc) ---")
        for s, v, b in mismatch[:200]:
            lines.append(f"  {s}\t0x{v:08x}\t0x{b:08x}")
        if len(mismatch) > 200:
            lines.append(f"  ... {len(mismatch) - 200} more")
    if missing:
        lines.append("--- symbols missing from build ---")
        for s, v in missing[:200]:
            lines.append(f"  {s}\t0x{v:08x}")
        if len(missing) > 200:
            lines.append(f"  ... {len(missing) - 200} more")
    verdict = "kABI PRESERVED" if not mismatch and not missing else "kABI BROKEN - DO NOT FLASH"
    lines.append(f"VERDICT: {verdict}")
    text = "\n".join(lines)
    print(text)
    if report_path:
        open(report_path, "w", encoding="utf-8").write(text + "\n")
    return 0 if verdict == "kABI PRESERVED" else 1


if __name__ == "__main__":
    sys.exit(main())
