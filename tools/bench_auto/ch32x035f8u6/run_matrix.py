"""Run the CH32X035F8U6 benchmark matrix and save results incrementally.

Every completed variant is immediately appended to ``matrix_results.csv`` and
flushed to ``matrix_summary.json`` so partial progress is always preserved.
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from datetime import datetime
from pathlib import Path

import run_bench


DEFAULT_FREQS = [8, 12, 16, 24, 48]
DEFAULT_OPTS = ["O3", "Os", "O0"]
DEFAULT_BENCHES = ["dhrystone", "coremark"]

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
    "chip_id",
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


def row_from_summary(summary: dict[str, object]) -> dict[str, object]:
    """Flatten a variant summary dictionary into a CSV row."""
    parsed = summary.get("parsed") or {}
    size = summary.get("size") or {}
    return {
        "bench": summary.get("bench"),
        "mode": summary.get("mode"),
        "freq_mhz": summary.get("freq_mhz"),
        "flash_ws": summary.get("flash_ws"),
        "optimization": summary.get("optimization"),
        "valid": summary.get("valid", False),
        "error": summary.get("error", ""),
        "text": size.get("text"),
        "data": size.get("data"),
        "bss": size.get("bss"),
        "system_clock": parsed.get("system_clock"),
        "chip_id": parsed.get("chip_id"),
        "result": parsed.get("result"),
        "elapsed_cycles": parsed.get("elapsed_cycles"),
        "time_ms": parsed.get("time_ms"),
        "dhrystones_per_second": parsed.get("dhrystones_per_second"),
        "dmips": parsed.get("dmips"),
        "dmips_per_mhz": parsed.get("dmips_per_mhz"),
        "correct": parsed.get("correct"),
        "seedcrc": parsed.get("seedcrc"),
        "iterations": parsed.get("iterations"),
        "total_time_s": parsed.get("total_time_s"),
        "iterations_per_second": parsed.get("iterations_per_second"),
        "coremark": parsed.get("coremark"),
        "coremark_per_mhz": parsed.get("coremark_per_mhz"),
        "compiler_flags": parsed.get("compiler_flags"),
        "serial_log": summary.get("serial_log"),
    }


def main() -> None:
    """Parse matrix arguments and execute all selected variants."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--freqs",
        nargs="+",
        type=int,
        default=DEFAULT_FREQS,
    )
    parser.add_argument(
        "--opts",
        nargs="+",
        choices=["O3", "Os", "O0"],
        default=DEFAULT_OPTS,
    )
    parser.add_argument(
        "--benches",
        nargs="+",
        choices=["dhrystone", "coremark"],
        default=DEFAULT_BENCHES,
    )
    parser.add_argument("--skip-validation", action="store_true")
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--port", default=None)
    parser.add_argument("--max-retries", type=int, default=2)
    args = parser.parse_args()

    port = args.port or run_bench.find_wch_serial_port()
    out_dir = args.out_dir or (
        run_bench.WORK_ROOT / f"matrix_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "matrix_results.csv"
    summary_path = out_dir / "matrix_summary.json"

    tasks: list[tuple[str, int, str, str]] = []
    for bench in args.benches:
        modes = (
            ["performance"]
            if bench == "dhrystone"
            else (["performance"] if args.skip_validation else ["performance", "validation"])
        )
        for freq in args.freqs:
            for opt in args.opts:
                for mode in modes:
                    tasks.append((bench, freq, opt, mode))

    print(
        f"Starting CH32X035F8U6 matrix: {len(tasks)} variants on {port}, output -> {out_dir}",
        flush=True,
    )
    t_start = time.monotonic()
    summaries: list[dict[str, object]] = []
    passed = 0
    failed = 0

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        f.flush()

        for idx, (bench, freq, opt, mode) in enumerate(tasks, start=1):
            label = f"[{idx}/{len(tasks)}] {bench} {freq}MHz {opt} {mode}"
            last_err = ""
            variant_summary: dict[str, object] | None = None
            for attempt in range(1, args.max_retries + 2):
                run_root = out_dir / (
                    "runs" if attempt == 1 else f"runs_retry{attempt - 1}"
                )
                try:
                    variant_summary = run_bench.run_variant(
                        bench=bench,
                        freq_mhz=freq,
                        optimization=opt,
                        mode=mode,
                        port=port,
                        run_root=run_root,
                    )
                    passed += 1
                    parsed = variant_summary.get("parsed") or {}
                    if bench == "dhrystone":
                        metric = f"DMIPS={parsed.get('dmips')} ({parsed.get('dmips_per_mhz')}/MHz)"
                    elif mode == "validation":
                        metric = f"seedcrc={parsed.get('seedcrc')} PASS"
                    else:
                        metric = f"CM={parsed.get('coremark')} ({parsed.get('coremark_per_mhz', 0):.3f}/MHz)"
                    print(f"{label} -> PASS {metric}", flush=True)
                    break
                except Exception as exc:  # noqa: BLE001
                    last_err = str(exc)
                    print(
                        f"{label} (attempt {attempt}) -> FAIL: {last_err}",
                        flush=True,
                    )

            if variant_summary is None:
                failed += 1
                variant_summary = {
                    "bench": bench,
                    "freq_mhz": freq,
                    "flash_ws": run_bench.FREQ_TO_INFO[freq][2],
                    "optimization": opt,
                    "mode": mode,
                    "valid": False,
                    "error": last_err,
                }

            summaries.append(variant_summary)
            writer.writerow(row_from_summary(variant_summary))
            f.flush()
            summary_path.write_text(
                json.dumps(
                    {
                        "total": len(tasks),
                        "completed": idx,
                        "passed": passed,
                        "failed": failed,
                        "elapsed_s": round(time.monotonic() - t_start, 2),
                        "results": summaries,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

    elapsed = time.monotonic() - t_start
    print(
        f"DONE: {passed}/{len(tasks)} PASS, {failed} FAIL in {elapsed:.1f}s -> {csv_path}",
        flush=True,
    )


if __name__ == "__main__":
    main()
