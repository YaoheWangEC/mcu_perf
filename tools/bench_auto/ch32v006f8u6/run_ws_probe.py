"""Probe CH32V006F8U6 at 48 MHz with reduced Flash wait states (1 WS / 0 WS).

Runs in temp copies under ``agent/temp/bench_auto_ch32v006/`` and never
modifies the repository projects. Logs every point incrementally.
"""

from __future__ import annotations

import csv
import json
import re
import shutil
import time
from datetime import datetime
from pathlib import Path

from run_bench import (
    PROJECTS,
    WORK_ROOT,
    SerialCapture,
    copy_project,
    find_wch_serial_port,
    flash_hex,
    parse_coremark,
    parse_dhrystone,
    patch_compiler_flags,
    patch_coremark_mode,
    patch_sysclk,
    replace_project_paths,
    run_make,
)


def patch_48mhz_latency(dest_dir: Path, ws: int) -> None:
    """Override FLASH_ACTLR_LATENCY_2 inside SetSysClockTo_48MHz_HSE."""
    system_file = dest_dir / "User/system_ch32v00X.c"
    text = system_file.read_text(encoding="utf-8")
    updated, count = re.subn(
        r"(static void SetSysClockTo_48MHz_HSE\(void\).*?FLASH->ACTLR\s*=\s*\(uint32_t\))FLASH_ACTLR_LATENCY_2",
        rf"\g<1>FLASH_ACTLR_LATENCY_{ws}",
        text,
        count=1,
        flags=re.DOTALL,
    )
    if count != 1:
        raise RuntimeError(f"未能在 SetSysClockTo_48MHz_HSE 中替换等待周期为 {ws}")
    system_file.write_text(updated, encoding="utf-8")


def run_one(
    bench: str, opt: str, mode: str, ws: int, port: str, run_root: Path
) -> dict[str, object]:
    """Build, flash and capture one 48 MHz reduced-WS point."""
    project_dir, hex_name = PROJECTS[bench]
    name = f"{bench}_48_{opt}_ws{ws}"
    if bench == "coremark":
        name += f"_{mode}"
    run_dir = run_root / name
    run_dir.mkdir(parents=True, exist_ok=True)

    build_dir = run_dir / "project"
    if build_dir.exists():
        shutil.rmtree(build_dir)
    copy_project(project_dir, build_dir)
    replace_project_paths(build_dir, project_dir)
    patch_sysclk(build_dir, 48)
    patch_48mhz_latency(build_dir, ws)
    patch_compiler_flags(build_dir, opt)
    if bench == "coremark":
        patch_coremark_mode(build_dir, opt, mode)

    hex_path, size_info = run_make(build_dir, hex_name, run_dir / "build.log")
    variant_hex = run_dir / f"{name}.hex"
    shutil.copy2(hex_path, variant_hex)

    capture = SerialCapture(port)
    capture.start()
    try:
        flash_hex(variant_hex, run_dir / "openocd.log")
        if bench == "dhrystone":
            marker, timeout = "DMIPS/MHz:", 20.0
        elif mode == "validation":
            marker, timeout = "Correct operation validated", 60.0
        else:
            marker, timeout = "CoreMark 1.0", 60.0
        output = capture.wait_for(marker, timeout)
    finally:
        capture.close()

    (run_dir / "serial.log").write_text(output, encoding="utf-8")
    parsed = (
        parse_dhrystone(output)
        if bench == "dhrystone"
        else parse_coremark(output, mode, 48)
    )
    row: dict[str, object] = {
        "bench": bench,
        "mode": mode,
        "freq_mhz": 48,
        "flash_ws": ws,
        "optimization": opt,
        "text": (size_info or {}).get("text", ""),
        "valid": False,
        "error": "",
        "elapsed_cycles": parsed.get("elapsed_cycles", ""),
        "dmips": parsed.get("dmips", ""),
        "dmips_per_mhz": parsed.get("dmips_per_mhz", ""),
        "iterations": parsed.get("iterations", ""),
        "total_time_s": parsed.get("total_time_s", ""),
        "coremark": parsed.get("coremark", ""),
        "coremark_per_mhz": parsed.get("coremark_per_mhz", ""),
        "seedcrc": parsed.get("seedcrc", ""),
        "result": parsed.get("result", ""),
        "correct": parsed.get("correct", ""),
    }
    if bench == "dhrystone":
        row["valid"] = parsed.get("result") == "PASS"
        if not row["valid"]:
            row["error"] = "no PASS in serial output"
    else:
        expected_crc = "0x18f2" if mode == "validation" else "0xe9f5"
        row["valid"] = bool(parsed.get("correct")) and parsed.get("seedcrc") == expected_crc
        if not row["valid"]:
            row["error"] = f"correct={parsed.get('correct')} seedcrc={parsed.get('seedcrc')}"
    return row


def main() -> None:
    """Run 48 MHz 1 WS first, then 0 WS, across -O3 and -Os."""
    port = find_wch_serial_port()
    run_root = WORK_ROOT / "probe_48mhz_ws_20261226"
    run_root.mkdir(parents=True, exist_ok=False)

    tasks: list[tuple[int, str, str, str]] = []
    for ws in (1, 0):
        for opt in ("O3", "Os"):
            tasks.append((ws, "dhrystone", opt, "performance"))
            tasks.append((ws, "coremark", opt, "performance"))
            tasks.append((ws, "coremark", opt, "validation"))

    rows: list[dict[str, object]] = []
    csv_path = run_root / "ws_probe_results.csv"
    fields = [
        "bench", "mode", "freq_mhz", "flash_ws", "optimization", "text",
        "valid", "error", "result", "elapsed_cycles", "dmips", "dmips_per_mhz",
        "correct", "seedcrc", "iterations", "total_time_s", "coremark", "coremark_per_mhz",
    ]
    t0 = time.monotonic()
    print(f"CH32V006 48MHz WS probe: {len(tasks)} variants on {port}")
    for idx, (ws, bench, opt, mode) in enumerate(tasks, 1):
        label = f"[{idx}/{len(tasks)}] {bench} 48MHz {ws}WS -{opt} {mode}"
        print(f"START {label}", flush=True)
        try:
            row = run_one(bench, opt, mode, ws, port, run_root)
            rows.append(row)
            status = "PASS" if row["valid"] else "FAIL"
            if bench == "dhrystone":
                print(
                    f"{status}  {label} | cyc={row['elapsed_cycles']} "
                    f"DMIPS/MHz={row['dmips_per_mhz']} err={row['error']}",
                    flush=True,
                )
            else:
                print(
                    f"{status}  {label} | CM={row['coremark']} "
                    f"CM/MHz={row['coremark_per_mhz']} crc={row['seedcrc']} err={row['error']}",
                    flush=True,
                )
        except Exception as exc:  # noqa: BLE001
            row = {k: "" for k in fields}
            row.update({
                "bench": bench, "mode": mode, "freq_mhz": 48,
                "flash_ws": ws, "optimization": opt,
                "valid": False, "error": str(exc),
            })
            rows.append(row)
            print(f"ERROR {label} | {exc}", flush=True)
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        (run_root / "ws_probe_summary.json").write_text(
            json.dumps(
                {"updated_at": datetime.now().isoformat(), "rows": rows},
                ensure_ascii=False, indent=2,
            ),
            encoding="utf-8",
        )
    print(f"DONE  elapsed={time.monotonic() - t0:.1f}s CSV={csv_path}")


if __name__ == "__main__":
    main()
