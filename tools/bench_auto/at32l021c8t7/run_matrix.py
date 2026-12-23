"""Run the AT32L021C8T7 multi-frequency/optimization benchmark matrix."""

from __future__ import annotations

import argparse
import csv
import json
import traceback
from datetime import datetime
from pathlib import Path

import run_bench as rb


FREQUENCIES = [48, 64, 72, 80]
OPTIMIZATIONS = ["O3_time", "O3_space", "O0_space"]
MAX_CONSECUTIVE_FAILURES = 2


def build_cases() -> list[tuple[str, int, str, str]]:
    """Return all benchmark variants in a clean execution order."""
    cases: list[tuple[str, int, str, str]] = []
    for opt in OPTIMIZATIONS:
        for freq in FREQUENCIES:
            cases.append(("dhrystone", freq, opt, "standard"))
    for mode in ("performance", "validation"):
        for opt in OPTIMIZATIONS:
            for freq in FREQUENCIES:
                cases.append(("coremark", freq, opt, mode))
    return cases


def variant_name(bench: str, freq: int, opt: str, mode: str) -> str:
    """Return directory name for a variant."""
    name = f"{bench}_{freq}_{opt}"
    if bench == "coremark":
        name += f"_{mode}"
    return name


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    """Write incremental CSV summary."""
    fields = [
        "bench",
        "freq_mhz",
        "opt_key",
        "opt_label",
        "ldo",
        "flash_wtcyc",
        "mode",
        "status",
        "code_bytes",
        "ro_data_bytes",
        "rw_data_bytes",
        "zi_data_bytes",
        "system_clock",
        "elapsed_cycles",
        "time_ms",
        "dhrystones_per_second",
        "dmips",
        "dmips_per_mhz",
        "iterations",
        "total_time_s",
        "iterations_per_second",
        "coremark",
        "coremark_per_mhz",
        "seedcrc",
        "correct",
        "error",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fields})


def build_row(
    bench: str,
    freq: int,
    opt: str,
    mode: str,
    data: dict[str, object],
) -> dict[str, object]:
    """Flatten one result JSON payload into a CSV row."""
    parsed = data.get("parsed", {})
    build = data.get("build", {})
    if not isinstance(parsed, dict):
        parsed = {}
    if not isinstance(build, dict):
        build = {}
    return {
        "bench": bench,
        "freq_mhz": freq,
        "opt_key": opt,
        "opt_label": rb.OPT_CONFIGS[opt][2],
        "ldo": rb.FREQ_CONFIGS[freq]["ldo"],
        "flash_wtcyc": rb.FREQ_CONFIGS[freq]["flash_wtcyc"],
        "mode": mode,
        "status": "valid",
        "code_bytes": build.get("code_bytes", ""),
        "ro_data_bytes": build.get("ro_data_bytes", ""),
        "rw_data_bytes": build.get("rw_data_bytes", ""),
        "zi_data_bytes": build.get("zi_data_bytes", ""),
        **{
            key: parsed.get(key, "")
            for key in (
                "system_clock",
                "elapsed_cycles",
                "time_ms",
                "dhrystones_per_second",
                "dmips",
                "dmips_per_mhz",
                "iterations",
                "total_time_s",
                "iterations_per_second",
                "coremark",
                "coremark_per_mhz",
                "seedcrc",
                "correct",
            )
        },
    }


def main() -> None:
    """Execute the full AT32L021 benchmark matrix with resume support."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--port", default=None)
    parser.add_argument("--uv4", default=None, help="Path to Keil UV4.exe")
    args = parser.parse_args()

    uv4_exe = rb.resolve_uv4_exe(args.uv4)
    port = args.port or rb.find_atlink_serial_port()
    matrix_dir = args.out_dir
    if matrix_dir is None:
        matrix_dir = (
            rb.WORK_ROOT
            / "matrix"
            / datetime.now().strftime("%Y%m%d-%H%M%S")
        )
    matrix_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, object]] = []
    failures: list[dict[str, object]] = []
    consecutive_failures = 0
    cases = build_cases()
    print(f"matrix_dir={matrix_dir}", flush=True)
    print(f"cases={len(cases)} port={port}", flush=True)

    try:
        for index, (bench, freq, opt, mode) in enumerate(cases, start=1):
            name = variant_name(bench, freq, opt, mode)
            variant_dir = matrix_dir / name
            existing = variant_dir / "result.json"
            if existing.exists():
                data = json.loads(existing.read_text(encoding="utf-8"))
                if data.get("valid") is True:
                    print(f"[{index}/{len(cases)}] SKIP {name}", flush=True)
                    rows.append(build_row(bench, freq, opt, mode, data))
                    continue

            print(f"[{index}/{len(cases)}] RUN {name}", flush=True)
            started = datetime.now()
            try:
                summary = rb.run_variant(
                    bench,
                    freq,
                    opt,
                    mode,
                    port,
                    restore_default=False,
                    build_only=False,
                    run_root=matrix_dir,
                    uv4_exe=uv4_exe,
                )
                rows.append(build_row(bench, freq, opt, mode, summary))
                consecutive_failures = 0
                print(f"    OK {name} ({datetime.now() - started})", flush=True)
            except Exception as exc:  # noqa: BLE001 - keep running matrix
                consecutive_failures += 1
                failure = {
                    "bench": bench,
                    "freq_mhz": freq,
                    "opt_key": opt,
                    "mode": mode,
                    "status": "failed",
                    "error": str(exc),
                    "traceback": traceback.format_exc(),
                    "elapsed": str(datetime.now() - started),
                }
                failures.append(failure)
                rows.append(
                    {
                        "bench": bench,
                        "freq_mhz": freq,
                        "opt_key": opt,
                        "opt_label": rb.OPT_CONFIGS[opt][2],
                        "ldo": rb.FREQ_CONFIGS[freq]["ldo"],
                        "flash_wtcyc": rb.FREQ_CONFIGS[freq]["flash_wtcyc"],
                        "mode": mode,
                        "status": "failed",
                        "error": str(exc).replace("\n", " ")[:500],
                    }
                )
                (matrix_dir / "failures.json").write_text(
                    json.dumps(failures, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                print(f"    FAIL {name}: {exc}", flush=True)
                if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                    print(
                        f"ABORT: reached {consecutive_failures} consecutive failures "
                        "(check HSE crystal startup / board connection)",
                        flush=True,
                    )
                    break

            write_csv(matrix_dir / "matrix_results.csv", rows)
            (matrix_dir / "matrix_summary.json").write_text(
                json.dumps(
                    {"rows": rows, "failures": failures},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            print(
                f"    progress {index}/{len(cases)} rows={len(rows)} failures={len(failures)}",
                flush=True,
            )
    finally:
        write_csv(matrix_dir / "matrix_results.csv", rows)
        (matrix_dir / "matrix_summary.json").write_text(
            json.dumps(
                {"rows": rows, "failures": failures},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        try:
            rb.restore_default_firmware(matrix_dir, uv4_exe=uv4_exe)
            print("restored default AT32L021 firmware", flush=True)
        except Exception as exc:  # noqa: BLE001 - report restore error
            print(f"RESTORE FAILED: {exc}", flush=True)
        print("matrix done", flush=True)


if __name__ == "__main__":
    main()
