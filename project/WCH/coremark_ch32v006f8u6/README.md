# coremark_ch32v006f8u6

CH32V006F8U6（青稞 RISC-V2C，`rv32ec_zmmul_xw`，HSE = 24 MHz）的 EEMBC CoreMark v1.02 基准工程。

## 硬件与工具链

- 芯片分区：`FLASH = 62K`，`RAM = 8K`（`Ld/Link.ld` 中 `__stack_size = 4096`）。
- 调试串口：`USART1_Tx (PD5)`，115200 bps（通过 `ee_printf()` 输出）。
- 编译器：MounRiver Studio 2 `riscv-wch-elf-gcc 12.2.0`。
- 编译参数：`-march=rv32ec_zmmul_xw -mabi=ilp32e -msmall-data-limit=0 -msave-restore -fsigned-char -ffunction-sections -fdata-sections -fno-common -std=gnu99`。
- 计时源：32 位 `SysTick->CNT`（`HCLK/8`）。
- 配置：`MEM_STATIC`，2K performance（`seedcrc = 0xe9f5`）与 2K validation（`-DVALIDATION_RUN=1`，`seedcrc = 0x18f2`），`ITERATIONS = 0`（自动选择 ≥10 s 运行）。

## 官方等待周期测试结果（18/18 PASS，含 9 组 validation）

| Freq/MHz | Flash WS | Opt | text/B | Iterations | Total time/s | CoreMark | CoreMark/MHz | Validation |
|---:|---:|---|---:|---:|---:|---:|---:|---|
| 8 | 0 | O3 | 27468 | 300 | 16.995125 | 17.652 | 2.207 | PASS (`0x18f2`) |
| 24 | 1 | O3 | 27468 | 600 | 14.281166 | 42.013 | 1.751 | PASS (`0x18f2`) |
| 48 | 2 | O3 | 27508 | 1100 | 18.220628 | 60.371 | 1.258 | PASS (`0x18f2`) |
| 8 | 0 | Os | 20612 | 200 | 15.110701 | 13.236 | 1.654 | PASS (`0x18f2`) |
| 24 | 1 | Os | 20604 | 400 | 12.615406 | 31.707 | 1.321 | PASS (`0x18f2`) |
| 48 | 2 | Os | 20644 | 600 | 12.905564 | 46.492 | 0.969 | PASS (`0x18f2`) |
| 8 | 0 | O0 | 33708 | 60 | 14.386678 | 4.171 | 0.521 | PASS (`0x18f2`) |
| 24 | 1 | O0 | 33708 | 200 | 18.210321 | 10.983 | 0.458 | PASS (`0x18f2`) |
| 48 | 2 | O0 | 33772 | 200 | 12.926714 | 15.472 | 0.322 | PASS (`0x18f2`) |

> 注：performance 构建的 `data/bss`（含 4096 B `.stack`）为 `-O3`/`-Os`: `64/6128 B`，`-O0`: `176/6124 B`。
