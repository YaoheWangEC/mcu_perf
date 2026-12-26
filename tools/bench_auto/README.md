# bench_auto

AT32 与 WCH CH32V 系列 MCU 的自动化编译、烧录与串口跑分采集脚本。每颗 MCU 保留独立、可读的脚本目录，便于在不同 PC 上复用和供后续适配新芯片时参考。

所有脚本均在**临时副本**中修改基准开关、主频/Flash 等待周期/LDO 与优化等级，不改动 `project/` 下的仓库原工程；临时产物默认写入被 `.gitignore` 忽略的 `tools/bench_auto/work/<mcu>/`。

## 目录结构

| 目录 | 对应工程 | 已验证频点 (MHz) |
|---|---|---|
| `at32f435vgt7/` | `project/ARTERY/dhrystone_coremark_at32f435vgt7` | 192 / 240 / 288 |
| `at32f405rct7/` | `project/ARTERY/dhrystone_coremark_at32f405rct7` | 96 / 144 / 192 / 216 |
| `at32f415cbt7/` | `project/ARTERY/dhrystone_coremark_at32f415cbt7` | 64 / 96 / 120 / 150 |
| `at32l021c8t7/` | `project/ARTERY/dhrystone_coremark_at32l021c8t7` | 48 / 64 / 72 / 80 |
| `ch32v307vct6/` | `project/WCH/dhrystone_coremark_ch32v307vct6` | 48 / 72 / 96 / 120 / 144 (MRS2 + GCC 8.2.0, FPU off/on) |
| `ch32v303rct6/` | `project/WCH/dhrystone_coremark_ch32v303rct6` | 120 / 144 (MRS2 + GCC 8.2.0, FPU off/on) |
| `ch32v305fbp6/` | `project/WCH/dhrystone_coremark_ch32v305fbp6` | 120 / 144 (MRS2 + GCC 8.2.0, FPU off/on) |
| `ch32v006f8u6/` | `project/WCH/dhrystone_ch32v006f8u6`, `project/WCH/coremark_ch32v006f8u6` | 8 / 24 / 48 (MRS2 + GCC 12.2.0, 含 `run_ws_probe.py`) |
| `ch32x035f8u6/` | `project/WCH/dhrystone_coremark_ch32x035f8u6` | 8 / 12 / 16 / 24 / 48 (MRS2 + GCC 8.2.0, HSI) |

## 环境依赖

- Windows + Keil MDK（`UV4.exe`）及对应芯片 DFP
- Python 3.10+ 及 `pyserial`：

```powershell
pip install pyserial
```

## Keil 路径配置（`--uv4`）

`run_bench.py` 与 `run_matrix.py` 按以下优先级定位 `UV4.exe`：

1. 命令行参数 `--uv4 "D:\Keil_v5\UV4\UV4.exe"`
2. 环境变量 `UV4_EXE`
3. 常见默认路径自动探测：`C:\Keil_v5\UV4\UV4.exe`、`C:\Keil\UV4\UV4.exe`

## 使用示例

```powershell
# 单项测试（仅构建验证，不烧录）
python tools/bench_auto/at32l021c8t7/run_bench.py `
  --bench dhrystone --freq 80 --opt O3_time `
  --uv4 "C:\Keil_v5\UV4\UV4.exe" --build-only

# 单项测试（构建 + 烧录 + 串口采集）
python tools/bench_auto/at32l021c8t7/run_bench.py `
  --bench coremark --freq 80 --opt O3_time --mode performance `
  --uv4 "C:\Keil_v5\UV4\UV4.exe" --port COM4

# 完整多频点 × 多优化矩阵（支持断点续跑；结束后自动恢复默认固件）
python tools/bench_auto/at32l021c8t7/run_matrix.py `
  --uv4 "C:\Keil_v5\UV4\UV4.exe" --port COM4
```

常用参数：

- `--uv4`：显式指定 Keil `UV4.exe` 路径
- `--port`：指定串口号（不传时自动查找 `ATLink-USART`）
- `--build-only`：`run_bench.py` 仅执行编译验证，不烧录、不打开串口
- `--restore-default`：`run_bench.py` 完成后重新编译并烧录仓库默认工程
- `--out-dir`：`run_matrix.py` 指定输出目录（指向已有目录时会自动跳过已完成且有效的条目）

> 注：请勿直接运行 `UV4.exe -?`，在部分 Keil 版本下会弹出 GUI 并阻塞命令行。
