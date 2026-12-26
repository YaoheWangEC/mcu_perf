# dhrystone_coremark_ch32v303rct6

CH32V303RCT6（WCH QingKe V4F, RV32IMAFC, HSE = 8 MHz）的 Dhrystone 2.1 与 EEMBC CoreMark v1.02 统一测试工程。

## 硬件与工具链

- MCU：`CH32V303RCT6`（`ChipID: 30310564`, OpenOCD `device id = 0x721dabcd`, `misa = 0x40901125`）
- 内存配置：`FLASH = 192K`, `RAM = 128K`（`Ld/Link.ld`）
- 启动文件：`Startup/startup_ch32v30x_D8.S`（开启流水线/指令预测 `0xbc0=0x1f`、FPU `mstatus=0x6088`）
- 工具链：MounRiver Studio 2 / `riscv-none-embed-gcc` 8.2.0
- 串口输出：`USART1_Tx (PA9)`，115200 8N1

## 切换测试项

编辑 `User/benchmark_config.h`：

- `BENCHMARK_USE_DHRYSTONE` / `BENCHMARK_USE_COREMARK`（互斥，二选一）
- `BENCHMARK_COREMARK_VALIDATION`：`0` 为 2K performance，`1` 为 2K validation
- `DHRYSTONE_RUNS`：默认 `10000`（标准 `Arr_2_Glob[50][50]`）

## 实测结果（120 / 144 MHz，36/36 PASS）

自动化脚本：`tools/bench_auto/ch32v303rct6/`。

### Dhrystone 2.1（10000 runs, `[50][50]`）

| 频率/MHz | 优化 | FPU | text (B) | cycles | DMIPS | DMIPS/MHz |
|---:|:---:|:---:|---:|---:|---:|---:|
| 120 | -O3 | off | 13916 | 3460128 | 197.392 | 1.644 |
| 120 | -O3 | on  | 13920 | 3370124 | 202.663 | 1.688 |
| 120 | -Os | off | 12680 | 6360083 | 107.388 | 0.894 |
| 120 | -Os | on  | 12680 | 6360083 | 107.388 | 0.894 |
| 120 | -O0 | off | 16680 | 9240133 | 73.917 | 0.615 |
| 120 | -O0 | on  | 16684 | 9260125 | 73.757 | 0.614 |
| 144 | -O3 | off | 13916 | 3460128 | 236.870 | 1.644 |
| 144 | -O3 | on  | 13920 | 3370124 | 243.196 | 1.688 |
| 144 | -Os | off | 12680 | 6360085 | 128.866 | 0.894 |
| 144 | -Os | on  | 12680 | 6360085 | 128.866 | 0.894 |
| 144 | -O0 | off | 16680 | 9240133 | 88.700 | 0.615 |
| 144 | -O0 | on  | 16684 | 9260129 | 88.508 | 0.614 |

### CoreMark v1.02（`MEM_STATIC`, 2K performance，validation 12/12 PASS）

| 频率/MHz | 优化 | FPU | text (B) | CoreMark | CoreMark/MHz |
|---:|:---:|:---:|---:|---:|---:|
| 120 | -O3 | off | 25196 | 318.553 | 2.655 |
| 120 | -O3 | on  | 27996 | 318.553 | 2.655 |
| 120 | -Os | off | 18984 | 229.741 | 1.915 |
| 120 | -Os | on  | 21776 | 229.741 | 1.915 |
| 120 | -O0 | off | 31116 | 71.926 | 0.599 |
| 120 | -O0 | on  | 33916 | 71.926 | 0.599 |
| 144 | -O3 | off | 25196 | 382.263 | 2.655 |
| 144 | -O3 | on  | 27996 | 382.263 | 2.655 |
| 144 | -Os | off | 18984 | 275.689 | 1.915 |
| 144 | -Os | on  | 21776 | 275.689 | 1.915 |
| 144 | -O0 | off | 31116 | 86.311 | 0.599 |
| 144 | -O0 | on  | 33916 | 86.311 | 0.599 |

## 与 CH32V307VCT6 交叉验证结论

两个工程因启动文件（`D8` vs `D8C`）不同，独立编译的 `text` 段相差 264~532 B，导致 Flash 对齐/预取边界偏移（Dhrystone 差 `-1.75% ~ +1.92%`，CoreMark 差 `-0.67% ~ +0.50%`）。

将 CH32V307VCT6 编译的**同一份 `.hex` 固件**直接交叉烧录至 CH32V303RCT6（`ChipID: 30310564`）实测：

- `dhrystone_144_O3_fpu-off.hex`：均为 `3400118` cycles / `241.044` DMIPS / `1.673` DMIPS/MHz（0 周期误差）
- `dhrystone_144_O3_fpu-on.hex`：均为 `3420139` cycles / `239.633` DMIPS / `1.664` DMIPS/MHz（0 周期误差）

因此确认 CH32V303RCT6 与 CH32V307VCT6 的计算内核性能一致，不再重复测试 48/72/96 MHz 频点。
