# dhrystone_ch32v006f8u6

CH32V006F8U6（青稞 RISC-V2C，`rv32ec_zmmul_xw`，HSE = 24 MHz）的 Dhrystone 2.1（SRAM 适配版）测试工程。

## 硬件与工具链

- 芯片分区：`FLASH = 62K`，`RAM = 8K`（`Ld/Link.ld` 中 `__stack_size = 1024`）。
- 调试串口：`USART1_Tx (PD5)`，115200 bps。
- 编译器：MounRiver Studio 2 `riscv-wch-elf-gcc 12.2.0`。
- 编译参数：`-march=rv32ec_zmmul_xw -mabi=ilp32e -msmall-data-limit=0 -msave-restore -fsigned-char -ffunction-sections -fdata-sections -fno-common -std=gnu99`。
- 计时源：32 位 `SysTick->CNT`（`HCLK`）。
- **SRAM 适配说明**：原版 `Arr_2_Glob[50][50]` 占 10,000 B，超过 8 KB SRAM 上限；参照 `CH32V203G6U6` 改为 `Arr_2_Glob[29][50]`（5,800 B，只裁掉基准从未访问过的行，列跨度 50 不变）。结果须标注为 **Dhrystone 2.1（SRAM 适配版）**。
- `DHRYSTONE_RUNS`：默认 `10000`。

## 官方等待周期测试结果（9/9 PASS）

| Freq/MHz | Flash WS | Opt | text/B | Elapsed Cycles | Time/ms | Dhrystones/s | DMIPS | DMIPS/MHz |
|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 8 | 0 | O3 | 12452 | 6730017 | 841.252 | 11887 | 6.765 | 0.845 |
| 24 | 1 | O3 | 12448 | 8170016 | 340.417 | 29375 | 16.719 | 0.696 |
| 48 | 2 | O3 | 12492 | 10740027 | 223.750 | 44692 | 25.436 | 0.529 |
| 8 | 0 | Os | 10456 | 14880008 | 1860.001 | 5376 | 3.059 | 0.382 |
| 24 | 1 | Os | 10452 | 18990010 | 791.250 | 12638 | 7.193 | 0.299 |
| 48 | 2 | Os | 10488 | 25500011 | 531.250 | 18823 | 10.713 | 0.223 |
| 8 | 0 | O0 | 15840 | 13360023 | 1670.002 | 5988 | 3.408 | 0.426 |
| 24 | 1 | O0 | 15836 | 15510028 | 646.251 | 15473 | 8.806 | 0.366 |
| 48 | 2 | O0 | 15904 | 21000039 | 437.500 | 22857 | 13.009 | 0.271 |

> 注：以上所有行 `.data = 168 B`，`.bss = 7072 B`（Berkeley `size` 含 1024 B `.stack`）。
