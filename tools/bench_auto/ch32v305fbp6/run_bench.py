"""Build, flash and capture a CH32V305FBP6 benchmark variant automatically.

The repository project is never modified. Each run copies the project into
``agent/temp/bench_auto_ch32v305/`` and patches frequency, optimization level,
FPU ABI/march, and benchmark selection only in that temporary copy.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

import serial
import serial.tools.list_ports


WORKSPACE = Path(r"D:\EE_Project\Project\MCU_Performance")
MRS_ROOT = Path(
    r"D:\MounRiver\MounRiver_Studio2\resources\app\resources\win32"
)
GCC_BIN = MRS_ROOT / "components/WCH/Toolchain/RISC-V Embedded GCC/bin"
MAKE_BIN = MRS_ROOT / "others/Build_Tools/Make/bin"
OPENOCD = MRS_ROOT / "components/WCH/OpenOCD/OpenOCD/bin/openocd.exe"
OPENOCD_CFG = (
    MRS_ROOT / "components/WCH/OpenOCD/OpenOCD/bin/wch-riscv.cfg"
)
PROJECT_DIR = (
    WORKSPACE / "mcu_perf/project/WCH/dhrystone_coremark_ch32v305fbp6"
)
HEX_NAME = "dhrystone_coremark_ch32v305fbp6.hex"
WORK_ROOT = WORKSPACE / "agent/temp/bench_auto_ch32v305"

FREQ_TO_MACRO = {
    48: "SYSCLK_FREQ_48MHz_HSE",
    56: "SYSCLK_FREQ_56MHz_HSE",
    72: "SYSCLK_FREQ_72MHz_HSE",
    96: "SYSCLK_FREQ_96MHz_HSE",
    120: "SYSCLK_FREQ_120MHz_HSE",
    144: "SYSCLK_FREQ_144MHz_HSE",
}

FPU_TO_FLAGS = {
    "off": ("rv32imacxw", "ilp32"),
    "on": ("rv32imafcxw", "ilp32f"),
}

SERIAL_BAUDRATE = 115200
DHRYSTONE_TIMEOUT_S = 20.0
COREMARK_TIMEOUT_S = 90.0


def find_wch_serial_port() -> str:
    """Return the COM port belonging to the WCH-LinkE serial bridge."""
    for port in serial.tools.list_ports.comports():
        if "WCH-Link SERIAL" in (port.description or ""):
            return port.device
    raise RuntimeError("未找到 WCH-Link SERIAL 串口，请检查 WCH-LinkE 连接")


def copy_project(project_dir: Path, dest_dir: Path) -> None:
    """Copy a project for a variant without build artifacts."""
    ignore = shutil.ignore_patterns(
        "*.o",
        "*.d",
        "*.elf",
        "*.hex",
        "*.map",
        "*.lst",
        "*.siz",
        "*.bin",
        "__pycache__",
        ".mrs",
    )
    shutil.copytree(project_dir, dest_dir, ignore=ignore)


def replace_project_paths(dest_dir: Path, project_dir: Path) -> None:
    """Rewrite absolute paths in generated makefiles to the temp copy."""
    replacements: dict[str, str] = {
        project_dir.as_posix(): dest_dir.as_posix(),
        str(project_dir): str(dest_dir),
    }
    for path in list(dest_dir.rglob("*.mk")) + list(dest_dir.rglob("makefile")):
        text = path.read_text(encoding="utf-8")
        updated = text
        for old, new in replacements.items():
            updated = re.sub(
                re.escape(old),
                new.replace("\\", "\\\\"),
                updated,
                flags=re.IGNORECASE,
            )
        if updated != text:
            path.write_text(updated, encoding="utf-8")


def patch_sysclk(dest_dir: Path, freq_mhz: int) -> None:
    """Select the requested HSE PLL frequency in the temp system file."""
    system_file = dest_dir / "User/system_ch32v30x.c"
    text = system_file.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(?m)^#define\s+SYSCLK_FREQ_[A-Za-z0-9_]+_HSE\s+\d+"
    )
    matches = pattern.findall(text)
    if len(matches) != 1:
        raise RuntimeError(
            f"期望 system_ch32v30x.c 中恰有一个启用的 HSE 频率宏，实际 {len(matches)} 个"
        )
    macro = FREQ_TO_MACRO[freq_mhz]
    replacement = f"#define {macro}  {freq_mhz * 1_000_000}"
    text = pattern.sub(replacement, text, count=1)
    system_file.write_text(text, encoding="utf-8")


def patch_compiler_flags(
    dest_dir: Path, optimization: str, fpu: str
) -> None:
    """Change optimization and march/mabi options in temp makefiles."""
    march, mabi = FPU_TO_FLAGS[fpu]
    for path in list(dest_dir.rglob("*.mk")) + list(dest_dir.rglob("makefile")):
        text = path.read_text(encoding="utf-8")
        updated = re.sub(r"(?<!\w)-Os(?!\w)", f"-{optimization}", text)
        updated = re.sub(r"(?<!\w)-O3(?!\w)", f"-{optimization}", updated)
        updated = re.sub(
            r"-march=rv32imacxw\s+-mabi=ilp32",
            f"-march={march} -mabi={mabi}",
            updated,
        )
        if updated != text:
            path.write_text(updated, encoding="utf-8")


def patch_benchmark_config(
    dest_dir: Path, bench: str, mode: str
) -> None:
    """Select Dhrystone or CoreMark (performance/validation) in temp config."""
    cfg_h = dest_dir / "User/benchmark_config.h"
    text = cfg_h.read_text(encoding="utf-8")
    use_dhry = "1" if bench == "dhrystone" else "0"
    use_cm = "1" if bench == "coremark" else "0"
    cm_val = "1" if (bench == "coremark" and mode == "validation") else "0"

    text, n1 = re.subn(
        r"(#define\s+BENCHMARK_USE_DHRYSTONE\s+)\d+",
        rf"\g<1>{use_dhry}",
        text,
        count=1,
    )
    text, n2 = re.subn(
        r"(#define\s+BENCHMARK_USE_COREMARK\s+)\d+",
        rf"\g<1>{use_cm}",
        text,
        count=1,
    )
    text, n3 = re.subn(
        r"(#define\s+BENCHMARK_COREMARK_VALIDATION\s+)\d+",
        rf"\g<1>{cm_val}",
        text,
        count=1,
    )
    if (n1, n2, n3) != (1, 1, 1):
        raise RuntimeError(
            f"未能准确更新 benchmark_config.h (matches={(n1, n2, n3)})"
        )
    cfg_h.write_text(text, encoding="utf-8")


def patch_coremark_flags_str(
    dest_dir: Path, optimization: str, fpu: str
) -> None:
    """Keep CoreMark's reported FLAGS_STR aligned with the real build flags."""
    march, mabi = FPU_TO_FLAGS[fpu]
    portme_h = dest_dir / "User/coremark/core_portme.h"
    text = portme_h.read_text(encoding="utf-8")
    updated, count = re.subn(
        r'"-Os\s+-march=rv32imacxw\s+-mabi=ilp32\b',
        f'"-{optimization} -march={march} -mabi={mabi}',
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError("未找到 CoreMark 的 FLAGS_STR 定义")
    portme_h.write_text(updated, encoding="utf-8")


def parse_size(build_output: str) -> dict[str, int] | None:
    """Parse Berkeley size output (text/data/bss/dec) from make stdout."""
    match = re.search(
        r"(?m)^\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+[0-9a-fA-F]+\s+\S+\.elf\s*$",
        build_output,
    )
    if not match:
        return None
    return {
        "text": int(match.group(1)),
        "data": int(match.group(2)),
        "bss": int(match.group(3)),
        "dec": int(match.group(4)),
    }


def run_make(build_dir: Path, build_log: Path) -> tuple[Path, dict[str, int] | None]:
    """Build a prepared variant and return (hex_path, size_dict)."""
    env = os.environ.copy()
    env["PATH"] = os.pathsep.join(
        [str(GCC_BIN), str(MAKE_BIN), env.get("PATH", "")]
    )
    result = subprocess.run(
        [str(MAKE_BIN / "make.exe")],
        cwd=str(build_dir / "obj"),
        env=env,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=180,
    )
    build_log.write_text(
        "--- stdout ---\n" + result.stdout + "\n--- stderr ---\n" + result.stderr,
        encoding="utf-8",
    )
    if result.returncode != 0:
        tail = (result.stdout + result.stderr)[-2000:]
        raise RuntimeError(f"make 失败（退出码 {result.returncode}）:\n{tail}")
    hex_path = build_dir / "obj" / HEX_NAME
    if not hex_path.exists():
        raise RuntimeError(f"构建成功但未找到固件: {hex_path}")
    return hex_path, parse_size(result.stdout)


class SerialCapture:
    """Background reader for the WCH-Link serial port."""

    def __init__(self, port: str) -> None:
        self.port = serial.Serial(
            port, SERIAL_BAUDRATE, timeout=0.1, write_timeout=0.1
        )
        self.port.reset_input_buffer()
        self.data = bytearray()
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._reader, daemon=True)

    def start(self) -> None:
        """Start the reader thread."""
        self.thread.start()

    def _reader(self) -> None:
        while not self.stop_event.is_set():
            try:
                chunk = self.port.read(self.port.in_waiting or 1)
            except serial.SerialException:
                break
            if chunk:
                with self.lock:
                    self.data.extend(chunk)

    def snapshot(self) -> bytes:
        """Return a copy of the bytes received so far."""
        with self.lock:
            return bytes(self.data)

    def wait_for(self, marker: str, timeout: float) -> str:
        """Wait for a marker and a short quiet tail, then return decoded text."""
        deadline = time.monotonic() + timeout
        marker_time = None
        while time.monotonic() < deadline:
            text = self.snapshot().decode("utf-8", errors="replace")
            if marker in text:
                if marker_time is None:
                    marker_time = time.monotonic()
                if time.monotonic() - marker_time >= 0.5:
                    return text
            time.sleep(0.1)
        return self.snapshot().decode("utf-8", errors="replace")

    def close(self) -> None:
        """Stop the reader and close the serial port."""
        self.stop_event.set()
        if self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.port.close()


def flash_hex(hex_path: Path, log_path: Path) -> None:
    """Flash and verify a hex file, then reset the target."""
    command = (
        "init; program {"
        + hex_path.as_posix()
        + "} verify reset exit"
    )
    result = subprocess.run(
        [str(OPENOCD), "-f", str(OPENOCD_CFG), "-c", command],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=60,
    )
    log_path.write_text(
        "--- stdout ---\n" + result.stdout + "\n--- stderr ---\n" + result.stderr,
        encoding="utf-8",
    )
    if result.returncode != 0:
        tail = (result.stdout + result.stderr)[-2000:]
        raise RuntimeError(f"OpenOCD 烧录失败（退出码 {result.returncode}）:\n{tail}")


def parse_dhrystone(text: str) -> dict[str, object]:
    """Extract Dhrystone result fields from the last run in serial output."""
    def search(pattern: str) -> str | None:
        matches = re.findall(pattern, text)
        return matches[-1] if matches else None

    parsed: dict[str, object] = {
        "system_clock": search(r"SystemClk:\s*(\d+)"),
        "result": search(r"Result:\s*(PASS|FAIL)"),
        "elapsed_cycles": search(r"Elapsed Cycles:\s*(\d+)"),
        "time_ms": search(r"Time:\s*([0-9.]+)\s*ms"),
        "dhrystones_per_second": search(r"Dhrystones per Second:\s*(\d+)"),
        "dmips": search(r"DMIPS:\s*([0-9.]+)"),
        "dmips_per_mhz": search(r"DMIPS/MHz:\s*([0-9.]+)"),
    }
    for key in ("system_clock", "elapsed_cycles", "dhrystones_per_second"):
        if parsed[key] is not None:
            parsed[key] = int(parsed[key])
    for key in ("time_ms", "dmips", "dmips_per_mhz"):
        if parsed[key] is not None:
            parsed[key] = float(parsed[key])
    return parsed


def parse_coremark(
    text: str, mode: str, freq_mhz: int
) -> dict[str, object]:
    """Extract CoreMark result fields from serial output."""
    def search(pattern: str) -> str | None:
        match = re.search(pattern, text)
        return match.group(1) if match else None

    parsed: dict[str, object] = {
        "mode": mode,
        "system_clock": search(r"SystemCoreClock:\s*(\d+)"),
        "correct": "Correct operation validated" in text,
        "seedcrc": search(r"seedcrc\s*:\s*(0x[0-9a-fA-F]+)"),
        "iterations": search(r"Iterations\s*:\s*(\d+)"),
        "total_time_s": search(r"Total time \(secs\)\s*:\s*([0-9.]+)"),
        "iterations_per_second": search(
            r"Iterations/Sec\s*:\s*([0-9.]+)"
        ),
        "coremark": search(r"CoreMark 1\.0\s*:\s*([0-9.]+)"),
        "compiler_flags": search(r"Compiler flags\s*:\s*(.+)"),
    }
    for key in ("system_clock", "iterations"):
        if parsed[key] is not None:
            parsed[key] = int(parsed[key])
    for key in ("total_time_s", "iterations_per_second", "coremark"):
        if parsed[key] is not None:
            parsed[key] = float(parsed[key])
    if parsed["coremark"] is not None:
        parsed["coremark_per_mhz"] = parsed["coremark"] / freq_mhz
    return parsed


def run_variant(
    bench: str,
    freq_mhz: int,
    optimization: str,
    fpu: str,
    mode: str,
    port: str,
    build_only: bool = False,
    run_root: Path | None = None,
) -> dict[str, object]:
    """Run one CH32V307 benchmark variant and save all artifacts."""
    variant_name = f"{bench}_{freq_mhz}_{optimization}_fpu-{fpu}"
    if bench == "coremark":
        variant_name += f"_{mode}"
    if run_root is None:
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = WORK_ROOT / "runs" / run_id / variant_name
    else:
        run_dir = run_root / variant_name
    run_dir.mkdir(parents=True, exist_ok=False)

    build_dir = run_dir / "project"
    copy_project(PROJECT_DIR, build_dir)
    replace_project_paths(build_dir, PROJECT_DIR)
    patch_sysclk(build_dir, freq_mhz)
    patch_compiler_flags(build_dir, optimization, fpu)
    patch_benchmark_config(build_dir, bench, mode)
    if bench == "coremark":
        patch_coremark_flags_str(build_dir, optimization, fpu)

    hex_path, size_info = run_make(build_dir, run_dir / "build.log")
    variant_hex = run_dir / f"{variant_name}.hex"
    shutil.copy2(hex_path, variant_hex)

    march, mabi = FPU_TO_FLAGS[fpu]
    summary: dict[str, object] = {
        "bench": bench,
        "freq_mhz": freq_mhz,
        "optimization": optimization,
        "fpu": fpu,
        "march": march,
        "mabi": mabi,
        "mode": mode,
        "port": port,
        "hex": str(variant_hex),
        "size": size_info,
    }
    if build_only:
        summary["build_only"] = True
        (run_dir / "result.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return summary

    capture = SerialCapture(port)
    capture.start()
    try:
        flash_hex(variant_hex, run_dir / "openocd.log")
        if bench == "dhrystone":
            marker = "DMIPS/MHz:"
            timeout = DHRYSTONE_TIMEOUT_S
        elif mode == "validation":
            marker = "Correct operation validated"
            timeout = COREMARK_TIMEOUT_S
        else:
            marker = "CoreMark 1.0"
            timeout = COREMARK_TIMEOUT_S
        output = capture.wait_for(marker, timeout)
    finally:
        capture.close()

    (run_dir / "serial.log").write_text(output, encoding="utf-8")
    parsed = (
        parse_dhrystone(output)
        if bench == "dhrystone"
        else parse_coremark(output, mode, freq_mhz)
    )
    summary["serial_log"] = str(run_dir / "serial.log")
    summary["parsed"] = parsed

    if bench == "dhrystone":
        if parsed.get("result") != "PASS":
            raise RuntimeError("Dhrystone 未返回 PASS")
        if parsed.get("system_clock") != freq_mhz * 1_000_000:
            raise RuntimeError(
                f"SystemClk 不匹配: {parsed.get('system_clock')} != {freq_mhz * 1_000_000}"
            )
    else:
        if not parsed["correct"]:
            raise RuntimeError("CoreMark 未返回 Correct operation validated")
        if parsed["system_clock"] != freq_mhz * 1_000_000:
            raise RuntimeError(
                f"SystemCoreClock 不匹配: {parsed['system_clock']} != {freq_mhz * 1_000_000}"
            )
        expected_seedcrc = "0x18f2" if mode == "validation" else "0xe9f5"
        if parsed["seedcrc"] != expected_seedcrc:
            raise RuntimeError(
                f"seedcrc 不匹配: {parsed['seedcrc']} != {expected_seedcrc}"
            )
        if mode == "performance" and parsed["coremark"] is None:
            raise RuntimeError("CoreMark performance 输出缺少 CoreMark 1.0 行")

    summary["valid"] = True
    (run_dir / "result.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return summary


def main() -> None:
    """Parse arguments and run a single CH32V307 variant."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bench", choices=["dhrystone", "coremark"], default="dhrystone"
    )
    parser.add_argument(
        "--freq", type=int, choices=sorted(FREQ_TO_MACRO), required=True
    )
    parser.add_argument("--opt", choices=["O0", "Os", "O3"], required=True)
    parser.add_argument("--fpu", choices=["off", "on"], default="off")
    parser.add_argument(
        "--mode", choices=["performance", "validation"], default="performance"
    )
    parser.add_argument("--port", default=None)
    parser.add_argument("--build-only", action="store_true")
    args = parser.parse_args()

    port = args.port or find_wch_serial_port()
    summary = run_variant(
        args.bench,
        args.freq,
        args.opt,
        args.fpu,
        args.mode,
        port,
        build_only=args.build_only,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
