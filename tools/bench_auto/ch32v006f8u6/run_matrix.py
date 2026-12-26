"""Run a CH32V006F8U6 benchmark matrix with incremental CSV/JSON logging."""

from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import datetime
from pathlib import Path

from run_bench import WORK_ROOT, find_wch_serial_port, run_variant


CSV_FIELDS = [
    "bench",
    "mode",
    "freq_mhz",
    "flash_ws",
    "optimization",
    "valid",
    "error",
    "text",
    "data",
    "bss",
    "system_clock",
    "result",
    "elapsed_cycles",
    "time_ms",
    "dhrystones_per_second",
    "dmips",
    "dmips_per_mhz",
    "correct",
    "seedcrc",
    "iterations",
    "total_time_s",
    "iterations_per_second",
    "coremark",
    "coremark_per_mhz",
    "compiler_flags",
    "serial_log",
]


def parse_int_list(value: str) -> list[int]:
    """Parse a comma-separated integer list."""
    return [int(item.strip()) for item in value.split(",") if item.strip()]


def parse_str_list(value: str) -> list[str]:
    """Parse a comma-separated string list."""
    return [item.strip() for item in value.split(",") if item.strip()]


def to_row(summary: dict[str, object]) -> dict[str, object]:
    """Flatten a run summary dict into a CSV row."""
    size = summary.get("size") or {}
    parsed = summary.get("parsed") or {}
    row: dict[str, object] = {field: "" for field in CSV_FIELDS}
    row.update(
        {
            "bench": summary.get("bench", ""),
            "mode": summary.get("mode", ""),
            "freq_mhz": summary.get("freq_mhz", ""),
            "flash_ws": summary.get("flash_ws", ""),
            "optimization": summary.get("optimization", ""),
            "valid": summary.get("valid", False),
            "error": summary.get("error", ""),
            "text": size.get("text", ""),
            "data": size.get("data", ""),
            "bss": size.get("bss", ""),
            "serial_log": summary.get("serial_log", ""),
        }
    )
    for key in (
        "system_clock",
        "result",
        "elapsed_cycles",
        "time_ms",
        "dhrystones_per_second",
        "dmips",
        "dmips_per_mhz",
        "correct",
        "seedcrc",
        "iterations",
        "total_time_s",
        "iterations_per_second",
        "coremark",
        "coremark_per_mhz",
        "compiler_flags",
    ):
        if key in parsed and parsed[key] is not None:
            row[key] = parsed[key]
    return row


def write_summary(
    run_root: Path, rows: list[dict[str, object]], meta: dict[str, object]
) -> None:
    """Persist incremental CSV and JSON results after each variant."""
    csv_path = run_root / "matrix_results.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    json_path = run_root / "matrix_summary.json"
    json_path.write_text(
        json.dumps(
            {"meta": meta, "rows": rows}, ensure_ascii=False, indent=2
        ),
        encoding="utf-8",
    )


def main() -> None:
    """Run the selected matrix of CH32V006 benchmark variants."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freqs", default="8,24,48")
    parser.add_argument("--opts", default="O3,Os,O0")
    parser.add_argument("--include-validation", action="store_true")
    parser.add_argument("--port", default=None)
    parser.add_argument("--name", default=None)
    args = parser.parse_args()

    freqs = parse_int_list(args.freqs)
    opts = parse_str_list(args.opts)
    port = args.port or find_wch_serial_port()

    run_name = args.name or f"matrix_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    run_root = WORK_ROOT / run_name
    run_root.mkdir(parents=True, exist_ok=False)

    tasks: list[tuple[str, int, str, str]] = []
    for opt in opts:
        for freq in freqs:
            tasks.append(("dhrystone", freq, opt, "performance"))
    for opt in opts:
        for freq in freqs:
            tasks.append(("coremark", freq, opt, "performance"))
            if args.include_validation:
                tasks.append(("coremark", freq, opt, "validation"))

    meta: dict[str, object] = {
        "name": run_name,
        "port": port,
        "freqs": freqs,
        "opts": opts,
        "include_validation": args.include_validation,
        "total": len(tasks),
        "started_at": datetime.now().isoformat(),
    }
    rows: list[dict[str, object]] = []
    t0 = time.monotonic()

    print(f"CH32V006 matrix '{run_name}': {len(tasks)} variants on {port}")
    for idx, (bench, freq, opt, mode) in enumerate(tasks, 1):
        label = f"[{idx}/{len(tasks)}] {bench} {freq}MHz -{opt} {mode}"
        print(f"START {label}", flush=True)
        try:
            summary = run_variant(
                bench, freq, opt, mode, port, run_root=run_root
            )
            row = to_row(summary)
            rows.append(row)
            if bench == "dhrystone":
                print(
                    f"PASS  {label} | cyc={row['elapsed_cycles']} "
                    f"DMIPS/MHz={row['dmips_per_mhz']} text={row['text']}",
                    flush=True,
                )
            elif mode == "validation":
                print(
                    f"PASS  {label} | seedcrc={row['seedcrc']} "
                    f"text={row['text']}",
                    flush=True,
                )
            else:
                print(
                    f"PASS  {label} | CM={row['coremark']} "
                    f"CM/MHz={row['coremark_per_mhz']:.3f} "
                    f"t={row['total_time_s']}s text={row['text']}",
                    flush=True,
                )
        except Exception as exc:  # noqa: BLE001
            row = to_row(
                {
                    "bench": bench,
                    "freq_mhz": freq,
                    "optimization": opt,
                    "mode": mode,
                    "valid": False,
                    "error": str(exc),
                }
            )
            rows.append(row)
            print(f"FAIL  {label} | {exc}", flush=True)
        write_summary(run_root, rows, meta)

    elapsed = time.monotonic() - t0
    passed = sum(1 for r in rows if r["valid"])
    failed = len(rows) - passed
    meta["finished_at"] = datetime.now().isoformat()
    meta["elapsed_s"] = round(elapsed, 1)
    meta["passed"] = passed
    meta["failed"] = failed
    write_summary(run_root, rows, meta)
    print(f"DONE  passed={passed}/{len(rows)} failed={failed} elapsed={elapsed:.1f}s")
    print(f"CSV:  {run_root / 'matrix_results.csv'}")


if __name__ == "__main__":
    main()
