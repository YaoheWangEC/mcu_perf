"""Build, flash and capture an AT32F405RCT7-7 benchmark variant automatically.

The repository project is never modified. Each run copies the project into
``agent/temp/bench_auto_at32f405`` and patches the benchmark mode, clock
settings, and Keil optimization flags only inside that temporary copy.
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


REPO_ROOT = Path(__file__).resolve().parents[3]
PROJECT_DIR = REPO_ROOT / "project/ARTERY/dhrystone_coremark_at32f405rct7"
WORK_ROOT = Path(__file__).resolve().parents[1] / "work/at32f405rct7"
DEFAULT_UV4_CANDIDATES = (
    Path(r"C:\Keil_v5\UV4\UV4.exe"),
    Path(r"C:\Keil\UV4\UV4.exe"),
)


def resolve_uv4_exe(explicit: str | Path | None = None) -> Path:
    """Resolve Keil UV4.exe path from CLI arg, UV4_EXE env, or common defaults."""
    if explicit:
        candidate = Path(explicit)
        if not candidate.is_file():
            raise FileNotFoundError(f"指定的 UV4.exe 不存在: {candidate}")
        return candidate
    env_val = os.environ.get("UV4_EXE")
    if env_val:
        candidate = Path(env_val)
        if not candidate.is_file():
            raise FileNotFoundError(f"环境变量 UV4_EXE 指向的文件不存在: {candidate}")
        return candidate
    for candidate in DEFAULT_UV4_CANDIDATES:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        "未找到 Keil UV4.exe，请通过 --uv4 <路径> 参数或环境变量 UV4_EXE 指定"
    )

# Validated PLL/LDO/Flash configurations for HEXT = 12 MHz, pll_ms = 1.
# Flash wait cycles follow DS_AT32F405_402_V2.03_CH section 4.3.5:
#   65~96 MHz -> 2 WT, 129~160 MHz -> 4 WT, 161~192 MHz -> 5 WT, 193~216 MHz -> 6 WT.
# LDO voltage follows at32f402_405_pwc.h:
#   <=108 MHz -> 1V1, <=192 MHz -> 1V2, <=216 MHz -> 1V3.
FREQ_CONFIGS: dict[int, dict[str, object]] = {
    96: {
        "ldo": "PWC_LDO_OUTPUT_1V1",
        "flash_wtcyc": "FLASH_WAIT_CYCLE_2",
        "pll_ns": 64,
        "pll_ms": 1,
        "pll_fp": "CRM_PLL_FP_8",
        "pll_fu": "CRM_PLL_FU_16",
        "ahb_div": "CRM_AHB_DIV_1",
        "apb1_div": "CRM_APB1_DIV_1",
        "apb2_div": "CRM_APB2_DIV_1",
    },
    144: {
        "ldo": "PWC_LDO_OUTPUT_1V2",
        "flash_wtcyc": "FLASH_WAIT_CYCLE_4",
        "pll_ns": 48,
        "pll_ms": 1,
        "pll_fp": "CRM_PLL_FP_4",
        "pll_fu": "CRM_PLL_FU_12",
        "ahb_div": "CRM_AHB_DIV_1",
        "apb1_div": "CRM_APB1_DIV_2",
        "apb2_div": "CRM_APB2_DIV_1",
    },
    192: {
        "ldo": "PWC_LDO_OUTPUT_1V2",
        "flash_wtcyc": "FLASH_WAIT_CYCLE_5",
        "pll_ns": 64,
        "pll_ms": 1,
        "pll_fp": "CRM_PLL_FP_4",
        "pll_fu": "CRM_PLL_FU_16",
        "ahb_div": "CRM_AHB_DIV_1",
        "apb1_div": "CRM_APB1_DIV_2",
        "apb2_div": "CRM_APB2_DIV_1",
    },
    216: {
        "ldo": "PWC_LDO_OUTPUT_1V3",
        "flash_wtcyc": "FLASH_WAIT_CYCLE_6",
        "pll_ns": 72,
        "pll_ms": 1,
        "pll_fp": "CRM_PLL_FP_4",
        "pll_fu": "CRM_PLL_FU_18",
        "ahb_div": "CRM_AHB_DIV_1",
        "apb1_div": "CRM_APB1_DIV_2",
        "apb2_div": "CRM_APB2_DIV_1",
    },
}

# Mapping from optimization label to Keil uVision <Optim> and <oTime> values.
OPT_CONFIGS: dict[str, tuple[int, int, str]] = {
    "O0_space": (1, 0, "-O0 -Ospace"),
    "O3_space": (4, 0, "-O3 -Ospace"),
    "O3_time": (4, 1, "-O3 -Otime"),
}

SERIAL_BAUDRATE = 115200
DHRYSTONE_TIMEOUT_S = 20.0
COREMARK_TIMEOUT_S = 90.0


def find_atlink_serial_port() -> str:
    """Return the COM port belonging to the AT-Link USART bridge.

    Raises:
        RuntimeError: If no AT-Link USART port is detected.
    """
    for port in serial.tools.list_ports.comports():
        desc = port.description or ""
        hwid = port.hwid or ""
        if "ATLink-USART" in desc or "2E3C:F000" in hwid.upper():
            return port.device
    raise RuntimeError("未找到 ATLink-USART 串口，请检查 AT-Link 连接")


def copy_project(project_dir: Path, dest_dir: Path) -> None:
    """Copy the Workbench project into a clean temporary directory.

    Args:
        project_dir: Source AT32 project directory.
        dest_dir: Destination temporary directory.
    """
    ignore = shutil.ignore_patterns(
        "objects",
        "listings",
        "*.uvguix.*",
        "*.bak",
        "__pycache__",
    )
    shutil.copytree(project_dir, dest_dir, ignore=ignore)


def patch_benchmark_config(dest_dir: Path, bench: str, mode: str) -> None:
    """Set benchmark selection and CoreMark run mode in benchmark_config.h.

    Args:
        dest_dir: Temporary project directory.
        bench: ``"dhrystone"`` or ``"coremark"``.
        mode: ``"standard"``, ``"performance"``, or ``"validation"``.
    """
    cfg_path = dest_dir / "project/inc/benchmark_config.h"
    text = cfg_path.read_text(encoding="utf-8")

    use_dhry = 1 if bench == "dhrystone" else 0
    use_cm = 1 if bench == "coremark" else 0
    cm_val = 1 if (bench == "coremark" and mode == "validation") else 0

    replacements = {
        "BENCHMARK_USE_DHRYSTONE": use_dhry,
        "BENCHMARK_USE_COREMARK": use_cm,
        "BENCHMARK_COREMARK_VALIDATION": cm_val,
    }
    updated = text
    for macro, value in replacements.items():
        pattern = re.compile(rf"(?m)^(#define\s+{macro}\s+)\d+")
        updated, count = pattern.subn(rf"\g<1>{value}", updated, count=1)
        if count != 1:
            raise RuntimeError(f"未能唯一替换 {macro} 于 {cfg_path}")

    cfg_path.write_text(updated, encoding="utf-8")


def patch_sysclk(dest_dir: Path, freq_mhz: int) -> None:
    """Patch LDO voltage, Flash wait cycles, PLL and bus dividers in wk_config.c.

    Args:
        dest_dir: Temporary project directory.
        freq_mhz: Target system clock frequency in MHz.
    """
    cfg = FREQ_CONFIGS[freq_mhz]
    wk_cfg = dest_dir / "project/src/at32f402_405_wk_config.c"
    text = wk_cfg.read_text(encoding="utf-8")

    patterns = [
        (
            r"pwc_ldo_output_voltage_set\([^)]+\);",
            f"pwc_ldo_output_voltage_set({cfg['ldo']});",
        ),
        (
            r"flash_psr_set\([^)]+\);",
            f"flash_psr_set({cfg['flash_wtcyc']});",
        ),
        (
            r"crm_pll_config\([^)]+\);",
            (
                f"crm_pll_config(CRM_PLL_SOURCE_HEXT, {cfg['pll_ns']}, "
                f"{cfg['pll_ms']}, {cfg['pll_fp']});"
            ),
        ),
        (
            r"crm_pllu_div_set\([^)]+\);",
            f"crm_pllu_div_set({cfg['pll_fu']});",
        ),
        (
            r"crm_ahb_div_set\([^)]+\);",
            f"crm_ahb_div_set({cfg['ahb_div']});",
        ),
        (
            r"crm_apb2_div_set\([^)]+\);",
            f"crm_apb2_div_set({cfg['apb2_div']});",
        ),
        (
            r"crm_apb1_div_set\([^)]+\);",
            f"crm_apb1_div_set({cfg['apb1_div']});",
        ),
    ]
    updated = text
    for pat, repl in patterns:
        updated, count = re.subn(pat, repl, updated, count=1)
        if count != 1:
            raise RuntimeError(f"时钟配置替换失败（匹配 {count} 次）: {pat}")

    wk_cfg.write_text(updated, encoding="utf-8")


def patch_optimization(dest_dir: Path, opt_key: str) -> None:
    """Update Keil <Optim> and <oTime> options in the temporary .uvprojx.

    Args:
        dest_dir: Temporary project directory.
        opt_key: One of ``"O0_space"``, ``"O3_space"``, ``"O3_time"``.
    """
    optim, otime, _ = OPT_CONFIGS[opt_key]
    uvprojx = dest_dir / "project/MDK_V5/dhrystone_coremark_at32f405rct7.uvprojx"
    text = uvprojx.read_text(encoding="utf-8")

    updated, c1 = re.subn(r"<Optim>\d+</Optim>", f"<Optim>{optim}</Optim>", text, count=1)
    updated, c2 = re.subn(r"<oTime>\d+</oTime>", f"<oTime>{otime}</oTime>", updated, count=1)
    if c1 != 1 or c2 != 1:
        raise RuntimeError(f"未能更新 Keil 优化选项: c1={c1}, c2={c2}")

    uvprojx.write_text(updated, encoding="utf-8")


def run_uv4_build(
    uvprojx: Path, log_path: Path, uv4_exe: Path | None = None
) -> dict[str, int | None]:
    """Build the Keil project silently with UV4.exe -b and parse image sizes.

    Args:
        uvprojx: Path to temporary ``.uvprojx`` file.
        log_path: Path to write Keil build log.

    Returns:
        Dictionary with ``code_bytes``, ``ro_data_bytes``, ``rw_data_bytes``,
        ``zi_data_bytes``, and ``exit_code``.
    """
    exe = uv4_exe or resolve_uv4_exe()
    result = subprocess.run(
        [str(exe), "-b", str(uvprojx), "-j0", "-o", str(log_path)],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=180,
    )
    log_text = (
        log_path.read_text(encoding="utf-8", errors="replace")
        if log_path.exists()
        else ""
    )
    if result.returncode > 1:
        tail = (log_text or result.stdout or result.stderr)[-2000:]
        raise RuntimeError(
            f"UV4 编译失败（退出码 {result.returncode}）:\n{tail}"
        )

    size_match = re.search(
        r"Program Size:\s*Code=(\d+)\s+RO-data=(\d+)\s+RW-data=(\d+)\s+ZI-data=(\d+)",
        log_text,
    )
    if not size_match:
        raise RuntimeError(f"编译日志中未找到 Program Size:\n{log_text[-1500:]}")

    return {
        "exit_code": result.returncode,
        "code_bytes": int(size_match.group(1)),
        "ro_data_bytes": int(size_match.group(2)),
        "rw_data_bytes": int(size_match.group(3)),
        "zi_data_bytes": int(size_match.group(4)),
    }


def run_uv4_flash(
    uvprojx: Path, log_path: Path, uv4_exe: Path | None = None
) -> None:
    """Flash the compiled target silently via UV4.exe -f.

    Args:
        uvprojx: Path to ``.uvprojx`` file whose image has already been built.
        log_path: Path to write Keil flash log.
    """
    exe = uv4_exe or resolve_uv4_exe()
    result = subprocess.run(
        [str(exe), "-f", str(uvprojx), "-j0", "-o", str(log_path)],
        capture_output=True,
        text=True,
        errors="replace",
        timeout=120,
    )
    log_text = (
        log_path.read_text(encoding="utf-8", errors="replace")
        if log_path.exists()
        else ""
    )
    if result.returncode != 0:
        tail = (log_text or result.stdout or result.stderr)[-2000:]
        raise RuntimeError(
            f"UV4 烧录失败（退出码 {result.returncode}）:\n{tail}"
        )
    if "Programming Done" not in log_text and "Verify OK" not in log_text:
        raise RuntimeError(f"UV4 烧录日志异常:\n{log_text[-1500:]}")


class SerialCapture:
    """Background reader for the AT-Link USART serial port."""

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
        """Return a copy of the received bytes."""
        with self.lock:
            return bytes(self.data)

    def wait_for(self, marker: str, timeout: float) -> str:
        """Wait until marker appears and output settles briefly."""
        deadline = time.monotonic() + timeout
        marker_time = None
        while time.monotonic() < deadline:
            text = self.snapshot().decode("utf-8", errors="replace")
            if marker in text:
                if marker_time is None:
                    marker_time = time.monotonic()
                if time.monotonic() - marker_time >= 0.6:
                    return text
            time.sleep(0.1)
        return self.snapshot().decode("utf-8", errors="replace")

    def close(self) -> None:
        """Stop the reader and close the serial port."""
        self.stop_event.set()
        if self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.port.close()


def parse_dhrystone(text: str) -> dict[str, object]:
    """Extract Dhrystone result fields from captured serial output."""
    def search(pattern: str) -> str | None:
        match = re.search(pattern, text)
        return match.group(1).strip() if match else None

    parsed: dict[str, object] = {
        "system_clock": search(r"SystemCoreClock:\s*(\d+)\s*Hz"),
        "device_id": search(r"DeviceID:\s*(0x[0-9a-fA-F]+)"),
        "compiler": search(r"Compiler:\s*(.+)"),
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
    """Extract CoreMark result fields from captured serial output."""
    def search(pattern: str) -> str | None:
        match = re.search(pattern, text)
        return match.group(1).strip() if match else None

    parsed: dict[str, object] = {
        "mode": mode,
        "system_clock": search(r"SystemCoreClock:\s*(\d+)\s*Hz"),
        "device_id": search(r"DeviceID:\s*(0x[0-9a-fA-F]+)"),
        "correct": "Correct operation validated" in text,
        "seedcrc": search(r"seedcrc\s*:\s*(0x[0-9a-fA-F]+)"),
        "iterations": search(r"Iterations\s*:\s*(\d+)"),
        "total_time_s": search(r"Total time \(secs\)\s*:\s*([0-9.]+)"),
        "iterations_per_second": search(r"Iterations/Sec\s*:\s*([0-9.]+)"),
        "coremark": search(r"CoreMark 1\.0\s*:\s*([0-9.]+)"),
        "compiler_version": search(r"Compiler version\s*:\s*(.+)"),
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


def restore_default_firmware(run_root: Path, uv4_exe: Path | None = None) -> None:
    """Build and flash a clean temp copy of the untouched repo defaults."""
    restore_dir = run_root / "_restore_default"
    copy_project(PROJECT_DIR, restore_dir / "project")
    uvprojx = (
        restore_dir / "project/project/MDK_V5/dhrystone_coremark_at32f405rct7.uvprojx"
    )
    run_uv4_build(uvprojx, restore_dir / "build.log", uv4_exe)
    run_uv4_flash(uvprojx, restore_dir / "flash.log", uv4_exe)


def run_variant(
    bench: str,
    freq_mhz: int,
    opt_key: str,
    mode: str,
    port: str,
    restore_default: bool,
    build_only: bool,
    run_root: Path | None = None,
    uv4_exe: Path | None = None,
) -> dict[str, object]:
    """Run one AT32F405 benchmark variant end-to-end and store artifacts."""
    variant_name = f"{bench}_{freq_mhz}_{opt_key}"
    if bench == "coremark":
        variant_name += f"_{mode}"

    if run_root is None:
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = WORK_ROOT / "runs" / run_id / variant_name
    else:
        run_dir = run_root / variant_name
    run_dir.mkdir(parents=True, exist_ok=False)

    temp_proj = run_dir / "proj"
    copy_project(PROJECT_DIR, temp_proj)
    patch_benchmark_config(temp_proj, bench, mode)
    patch_sysclk(temp_proj, freq_mhz)
    patch_optimization(temp_proj, opt_key)

    uvprojx = temp_proj / "project/MDK_V5/dhrystone_coremark_at32f405rct7.uvprojx"
    build_info = run_uv4_build(uvprojx, run_dir / "build.log", uv4_exe)
    axf_path = temp_proj / "project/MDK_V5/objects/dhrystone_coremark_at32f405rct7.axf"
    hex_path = temp_proj / "project/MDK_V5/objects/dhrystone_coremark_at32f405rct7.hex"

    summary: dict[str, object] = {
        "bench": bench,
        "freq_mhz": freq_mhz,
        "opt_key": opt_key,
        "opt_label": OPT_CONFIGS[opt_key][2],
        "ldo": FREQ_CONFIGS[freq_mhz]["ldo"],
        "flash_wtcyc": FREQ_CONFIGS[freq_mhz]["flash_wtcyc"],
        "mode": mode,
        "port": port,
        "build": build_info,
        "axf": str(axf_path),
        "hex": str(hex_path),
    }

    if build_only:
        summary["build_only"] = True
        (run_dir / "result.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return summary

    capture = SerialCapture(port)
    capture.start()
    try:
        run_uv4_flash(uvprojx, run_dir / "flash.log", uv4_exe)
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

    expected_opt = OPT_CONFIGS[opt_key][2]
    if bench == "dhrystone":
        if parsed.get("result") != "PASS":
            raise RuntimeError("Dhrystone 未返回 PASS")
        if parsed.get("system_clock") != freq_mhz * 1_000_000:
            raise RuntimeError(
                f"SystemCoreClock 不匹配: {parsed.get('system_clock')} != {freq_mhz * 1_000_000}"
            )
        compiler_str = str(parsed.get("compiler") or "")
        if expected_opt not in compiler_str:
            raise RuntimeError(f"编译选项不匹配: {compiler_str} 不含 {expected_opt}")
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
        flags_str = str(parsed.get("compiler_flags") or "")
        if expected_opt not in flags_str:
            raise RuntimeError(f"CoreMark flags 不匹配: {flags_str} 不含 {expected_opt}")
        if mode == "performance" and parsed["coremark"] is None:
            raise RuntimeError("CoreMark performance 输出缺少 CoreMark 1.0 行")

    summary["valid"] = True
    (run_dir / "result.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    if restore_default:
        restore_default_firmware(run_dir.parent, uv4_exe)

    return summary


def main() -> None:
    """Parse CLI arguments and execute one AT32F405 benchmark variant."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bench", choices=["dhrystone", "coremark"], default="dhrystone")
    parser.add_argument("--freq", type=int, choices=sorted(FREQ_CONFIGS), required=True)
    parser.add_argument("--opt", choices=sorted(OPT_CONFIGS), required=True)
    parser.add_argument(
        "--mode",
        choices=["standard", "performance", "validation"],
        default="standard",
    )
    parser.add_argument("--port", default=None)
    parser.add_argument("--uv4", default=None, help="Path to Keil UV4.exe")
    parser.add_argument("--restore-default", action="store_true")
    parser.add_argument("--build-only", action="store_true")
    args = parser.parse_args()

    mode = args.mode
    if args.bench == "coremark" and mode == "standard":
        mode = "performance"

    uv4_exe = resolve_uv4_exe(args.uv4)
    port = args.port or ("" if args.build_only else find_atlink_serial_port())
    summary = run_variant(
        args.bench,
        args.freq,
        args.opt,
        mode,
        port,
        args.restore_default,
        args.build_only,
        uv4_exe=uv4_exe,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
