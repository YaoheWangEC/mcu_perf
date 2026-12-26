# dhrystone_coremark_ch32v305fbp6

CH32V305FBP6（TSSOP20, WCH QingKe V4F, RV32IMAFC, HSE = 8 MHz）的 Dhrystone 2.1 与 EEMBC CoreMark v1.02 统一测试工程。

## 硬件与工具链

- MCU：`CH32V305FBP6`（`ChipID: 30520568`, OpenOCD `device id = 0x5363abcd`, `misa = 0x40901125`）
- 内存配置：`FLASH = 128K`, `RAM = 32K`（`Ld/Link.ld`）
- 启动文件：`Startup/startup_ch32v30x_D8C.S`（开启流水线/指令预测 `0xbc0=0x1f`、FPU `mstatus=0x6088`）
- 工具链：MounRiver Studio 2 / `riscv-none-embed-gcc` 8.2.0
- 串口输出：`USART3_Tx (PB10, Pin 3)`，115200 8N1
  - TSSOP20 封装中 Pin 13 为 `PA9/UART1_RTS/PA13/SWDIO`，默认 `USART1_TX` 与 `SWDIO` 合封冲突，故改用 `DEBUG_UART3`（`PB10`）并同步修改 `User/coremark/ee_printf.c`。

## 切换测试项

编辑 `User/benchmark_config.h`：

- `BENCHMARK_USE_DHRYSTONE` / `BENCHMARK_USE_COREMARK`（互斥，二选一）
- `BENCHMARK_COREMARK_VALIDATION`：`0` 为 2K performance，`1` 为 2K validation
- `DHRYSTONE_RUNS`：默认 `10000`（标准 `Arr_2_Glob[50][50]`）

## 实测结果（120 / 144 MHz，36/36 PASS）

自动化脚本：`tools/bench_auto/ch32v305fbp6/`。

### Dhrystone 2.1（10000 runs, `[50][50]`）

| 频率/MHz | 优化 | FPU | text (B) | cycles | DMIPS | DMIPS/MHz |
|---:|:---:|:---:|---:|---:|---:|---:|
| 120 | -O3 | off | 14292 | 3420111 | 199.695 | 1.664 |
| 120 | -O3 | on  | 14296 | 3410115 | 200.281 | 1.669 |
| 120 | -Os | off | 13008 | 6250094 | 109.275 | 0.910 |
| 120 | -Os | on  | 13008 | 6250094 | 109.275 | 0.910 |
| 120 | -O0 | off | 17260 | 9220156 | 74.074 | 0.617 |
| 120 | -O0 | on  | 17264 | 9340097 | 73.123 | 0.609 |
| 144 | -O3 | off | 14288 | 3420133 | 239.633 | 1.664 |
| 144 | -O3 | on  | 14292 | 3440132 | 238.240 | 1.654 |
| 144 | -Os | off | 13008 | 6300122 | 130.089 | 0.903 |
| 144 | -Os | on  | 13008 | 6300122 | 130.089 | 0.903 |
| 144 | -O0 | off | 17260 | 9220117 | 88.890 | 0.617 |
| 144 | -O0 | on  | 17260 | 9370155 | 87.466 | 0.607 |

### CoreMark v1.02（`MEM_STATIC`, 2K performance，validation 12/12 PASS）

| 频率/MHz | 优化 | FPU | text (B) | CoreMark | CoreMark/MHz |
|---:|:---:|:---:|---:|---:|---:|
| 120 | -O3 | off | 25532 | 317.998 | 2.650 |
| 120 | -O3 | on  | 28340 | 317.998 | 2.650 |
| 120 | -Os | off | 19288 | 228.599 | 1.905 |
| 120 | -Os | on  | 22080 | 228.599 | 1.905 |
| 120 | -O0 | off | 31636 | 72.412 | 0.603 |
| 120 | -O0 | on  | 34428 | 72.412 | 0.603 |
| 144 | -O3 | off | 25532 | 381.597 | 2.650 |
| 144 | -O3 | on  | 28340 | 381.597 | 2.650 |
| 144 | -Os | off | 19280 | 274.319 | 1.905 |
| 144 | -Os | on  | 22080 | 274.319 | 1.905 |
| 144 | -O0 | off | 31628 | 86.895 | 0.603 |
| 144 | -O0 | on  | 34428 | 86.895 | 0.603 |

## 与 CH32V307VCT6 对比结论

尽管 `CH32V305FBP6` 的 `ChipID`（`30520568`）与 OpenOCD `device id`（`0x5363abcd`）独立于 `CH32V307VCT6`（`30700528` / `0x721dabcd`）和 `CH32V303RCT6`（`30310564` / `0x721dabcd`），但计算内核性能完全一致：

- CoreMark v1.02 全部 12 组 performance 与 `CH32V307VCT6` 差异均为 `0.0000%`（`2.650 / 1.905 / 0.603 CM/MHz`）；144 MHz `-O3 fpu=off` 6000 次迭代仅差 2 个 tick（`283021129` vs `283021127`）。
- Dhrystone 2.1 差异 `-0.60% ~ +0.83%`，源于 `text` 相差 12~52 B 引起的 Flash 对齐/预取边界偏移。
