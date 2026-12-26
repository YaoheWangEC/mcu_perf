"""Build, flash and capture a CH32V006F8U6 benchmark variant automatically.

The repository projects are never modified. Each run copies the target project
into ``agent/temp/bench_auto_ch32v006/`` and patches frequency, optimization
level, and CoreMark validation macro only in that temporary copy.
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
GCC_BIN = MRS_ROOT / "components/WCH/Toolchain/RISC-V Embedded GCC12/bin"
MAKE_BIN = MRS_ROOT / "others/Build_Tools/Make/bin"
OPENOCD = MRS_ROOT / "components/WCH/OpenOCD/OpenOCD/bin/openocd.exe"
OPENOCD_CFG = (
    MRS_ROOT / "components/WCH/OpenOCD/OpenOCD/bin/wch-riscv.cfg"
)

PROJECTS = {
    "dhrystone": (
        WORKSPACE / "mcu_perf/project/WCH/dhrystone_ch32v006f8u6",
        "dhrystone_ch32v006f8u6.hex",
    ),
    "coremark": (
        WORKSPACE / "mcu_perf/project/WCH/coremark_ch32v006f8u6",
        "coremark_ch32v006f8u6.hex",
    ),
}
WORK_ROOT = WORKSPACE / "agent/temp/bench_auto_ch32v006"

# Official SDK defaults: 8MHz -> 0WS, 24MHz -> 1WS, 48MHz -> 2WS.
FREQ_TO_MACRO = {
    8: "SYSCLK_FREQ_8MHz_HSE",
    24: "SYSCLK_FREQ_24MHz_HSE",
    48: "SYSCLK_FREQ_48MHz_HSE",
}

FREQ_TO_WS = {
    8: 0,
    24: 1,
    48: 2,
}

SERIAL_BAUDRATE = 115200
DHRYSTONE_TIMEOUT_S = 20.0
COREMARK_TIMEOUT_S = 180.0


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
    """Select the requested HSE frequency macro (with official Flash WS)."""
    system_file = dest_dir / "User/system_ch32v00X.c"
    text = system_file.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(?m)^#define\s+SYSCLK_FREQ_[A-Za-z0-9_]+_HSE\s+\S+"
    )
    matches = pattern.findall(text)
    if len(matches) != 1:
        raise RuntimeError(
            f"期望 system_ch32v00X.c 中恰有一个启用的 HSE 频率宏，实际 {len(matches)} 个"
        )
    macro = FREQ_TO_MACRO[freq_mhz]
    replacement = f"#define {macro}  {freq_mhz * 1_000_000}"
    text = pattern.sub(replacement, text, count=1)
    system_file.write_text(text, encoding="utf-8")


def patch_compiler_flags(dest_dir: Path, optimization: str) -> None:
    """Change optimization level in temp makefiles."""
    for path in list(dest_dir.rglob("*.mk")) + list(dest_dir.rglob("makefile")):
        text = path.read_text(encoding="utf-8")
        updated = re.sub(r"(?<!\w)-Os(?!\w)", f"-{optimization}", text)
        updated = re.sub(r"(?<!\w)-O3(?!\w)", f"-{optimization}", updated)
        if updated != text:
            path.write_text(updated, encoding="utf-8")


def patch_coremark_mode(
    dest_dir: Path, optimization: str, mode: str
) -> None:
    """Update CoreMark FLAGS_STR and optionally enable VALIDATION_RUN=1."""
    portme_h = dest_dir / "User/coremark/core_portme.h"
    text = portme_h.read_text(encoding="utf-8")
    updated, count = re.subn(
        r'"-Os\s+-march=rv32ec_zmmul_xw\s+-mabi=ilp32e\b',
        f'"-{optimization} -march=rv32ec_zmmul_xw -mabi=ilp32e',
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError("未找到 CoreMark 的 FLAGS_STR 定义")
    portme_h.write_text(updated, encoding="utf-8")

    if mode == "validation":
        cm_mk = dest_dir / "obj/User/coremark/subdir.mk"
        mk_text = cm_mk.read_text(encoding="utf-8")
        mk_text, n = re.subn(
            r"(-std=gnu99)",
            r"-DVALIDATION_RUN=1 \1",
            mk_text,
            count=1,
        )
        if n != 1:
            raise RuntimeError("未能在 CoreMark subdir.mk 中注入 VALIDATION_RUN=1")
        cm_mk.write_text(mk_text, encoding="utf-8")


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


def run_make(
    build_dir: Path, hex_name: str, build_log: Path
) -> tuple[Path, dict[str, int] | None]:
    """Build a prepared variant and return (hex_path, size_dict)."""
    env = os.environ.copy()
    env["PATH"] = os.pathsep.join(
        [str(GCC_BIN), str(MAKE_BIN), env.get("PATH", "")]
    )
    result = subprocess.run(
        [str(MAKE_BIN / "make.exe"), "all"],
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
    hex_path = build_dir / "obj" / hex_name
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
        return matches[-1].strip() if matches else None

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
    """Extract CoreMark result fields from the last run in serial output."""
    def search(pattern: str) -> str | None:
        matches = re.findall(pattern, text)
        return matches[-1].strip() if matches else None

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
    mode: str,
    port: str,
    build_only: bool = False,
    run_root: Path | None = None,
) -> dict[str, object]:
    """Run one CH32V006 benchmark variant and save all artifacts."""
    project_dir, hex_name = PROJECTS[bench]
    variant_name = f"{bench}_{freq_mhz}_{optimization}"
    if bench == "coremark":
        variant_name += f"_{mode}"
    if run_root is None:
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = WORK_ROOT / "runs" / run_id / variant_name
    else:
        run_dir = run_root / variant_name
    run_dir.mkdir(parents=True, exist_ok=False)

    build_dir = run_dir / "project"
    copy_project(project_dir, build_dir)
    replace_project_paths(build_dir, project_dir)
    patch_sysclk(build_dir, freq_mhz)
    patch_compiler_flags(build_dir, optimization)
    if bench == "coremark":
        patch_coremark_mode(build_dir, optimization, mode)

    hex_path, size_info = run_make(build_dir, hex_name, run_dir / "build.log")
    variant_hex = run_dir / f"{variant_name}.hex"
    shutil.copy2(hex_path, variant_hex)

    summary: dict[str, object] = {
        "bench": bench,
        "freq_mhz": freq_mhz,
        "flash_ws": FREQ_TO_WS[freq_mhz],
        "optimization": optimization,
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
    """Parse arguments and run a single CH32V006 variant."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bench", choices=["dhrystone", "coremark"], required=True
    )
    parser.add_argument(
        "--freq", type=int, choices=sorted(FREQ_TO_MACRO), required=True
    )
    parser.add_argument("--opt", choices=["O0", "Os", "O3"], required=True)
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
        args.mode,
        port,
        build_only=args.build_only,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
