"""Run the CH32V307VCT6 benchmark matrix and save results incrementally.

Every completed variant is immediately appended to ``matrix_results.csv`` and
flushed to ``matrix_summary.json`` so partial progress is always preserved.
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime
from pathlib import Path

import run_bench


DEFAULT_FREQS = [48, 72, 96, 120, 144]
DEFAULT_OPTS = ["O3", "Os", "O0"]
DEFAULT_FPUS = ["off", "on"]
DEFAULT_BENCHES = ["dhrystone", "coremark"]

CSV_FIELDS = [
    "bench",
    "mode",
    "freq_mhz",
    "optimization",
    "fpu",
    "march",
    "mabi",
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


def row_from_summary(summary: dict[str, object]) -> dict[str, object]:
    """Flatten a variant summary dictionary into a CSV row."""
    parsed = summary.get("parsed") or {}
    size = summary.get("size") or {}
    return {
        "bench": summary.get("bench"),
        "mode": summary.get("mode"),
        "freq_mhz": summary.get("freq_mhz"),
        "optimization": summary.get("optimization"),
        "fpu": summary.get("fpu"),
        "march": summary.get("march"),
        "mabi": summary.get("mabi"),
        "valid": summary.get("valid", False),
        "error": summary.get("error", ""),
        "text": size.get("text"),
        "data": size.get("data"),
        "bss": size.get("bss"),
        "system_clock": parsed.get("system_clock"),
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
        "--fpus",
        nargs="+",
        choices=["off", "on"],
        default=DEFAULT_FPUS,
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
    args = parser.parse_args()

    port = args.port or run_bench.find_wch_serial_port()
    out_dir = args.out_dir or (
        run_bench.WORK_ROOT
        / "matrix"
        / datetime.now().strftime("%Y%m%d-%H%M%S")
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "matrix_results.csv"
    summary_path = out_dir / "matrix_summary.json"

    tasks: list[tuple[str, str, int, str, str]] = []
    for bench in args.benches:
        modes = ["performance"]
        if bench == "coremark" and not args.skip_validation:
            modes.append("validation")
        for mode in modes:
            for fpu in args.fpus:
                for opt in args.opts:
                    for freq in args.freqs:
                        tasks.append((bench, mode, freq, opt, fpu))

    results: list[dict[str, object]] = []
    valid_count = 0
    failed_count = 0

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
        writer.writeheader()
        fh.flush()

        for idx, (bench, mode, freq, opt, fpu) in enumerate(tasks, start=1):
            label = f"[{idx}/{len(tasks)}] {bench} {mode} {freq}MHz -{opt} fpu={fpu}"
            print(f"RUN  {label}", flush=True)
            try:
                summary = run_bench.run_variant(
                    bench=bench,
                    freq_mhz=freq,
                    optimization=opt,
                    fpu=fpu,
                    mode=mode,
                    port=port,
                    build_only=False,
                    run_root=out_dir,
                )
                valid_count += 1
                parsed = summary.get("parsed") or {}
                if bench == "dhrystone":
                    detail = (
                        f"PASS cyc={parsed.get('elapsed_cycles')} "
                        f"DMIPS/MHz={parsed.get('dmips_per_mhz')}"
                    )
                elif mode == "validation":
                    detail = f"PASS seedcrc={parsed.get('seedcrc')}"
                else:
                    detail = (
                        f"PASS CM={parsed.get('coremark')} "
                        f"CM/MHz={parsed.get('coremark_per_mhz'):.3f}"
                    )
                print(f"OK   {label} -> {detail}", flush=True)
            except Exception as exc:
                failed_count += 1
                march, mabi = run_bench.FPU_TO_FLAGS[fpu]
                summary = {
                    "bench": bench,
                    "mode": mode,
                    "freq_mhz": freq,
                    "optimization": opt,
                    "fpu": fpu,
                    "march": march,
                    "mabi": mabi,
                    "valid": False,
                    "error": str(exc),
                }
                print(f"FAIL {label} -> {exc}", flush=True)

            results.append(summary)
            writer.writerow(row_from_summary(summary))
            fh.flush()

            summary_path.write_text(
                json.dumps(
                    {
                        "total": len(tasks),
                        "completed": idx,
                        "valid": valid_count,
                        "failed": failed_count,
                        "results": results,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )

    print(
        f"DONE total={len(tasks)} valid={valid_count} failed={failed_count} "
        f"out={out_dir}",
        flush=True,
    )


if __name__ == "__main__":
    main()
