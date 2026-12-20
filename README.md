# mcu_perf

## Dhrystone scores of some MCUs

| MCU | Opt | Arch | Freq/MHz | Time/ms | DMIPS | DMIPS/MHz | Notes |
|---|---|---|---:|---:|---:|---:|---|
| CH32V203G6U6 | O3 | RISC-V | 144 | 2.437 | 233.466 | 1.621 | `Arr_2_Glob[29][50]` SRAM adaptation |
| CH32V203G6U6 | Os | RISC-V | 144 | 4.763 | 119.470 | 0.829 | `Arr_2_Glob[29][50]` SRAM adaptation |

说明：

- `Time/ms` 为 1000 次 Dhrystone 2.1 主循环的耗时。
- CH32V203G6U6 原版 `Arr_2_Glob[50][50]` 占 10,000 字节，受 10KB SRAM 限制
  改为 `[29][50]`；其余基准语句保持不变。测试条件与修改说明见
  `project/WCH/dhrystone_ch32v203g6u6/README.md`。
- 编译工具链：MounRiver Studio 2.4.0 / riscv-none-embed-gcc 8.2.0。
- 两次测量均为 1000 次运行、单次上电；`-Os` 与 `-O3` 除优化等级外条件相同。

## CoreMark scores of some MCUs

| MCU | Version | Opt | Arch | Freq/MHz | CoreMark | CoreMark/MHz | Notes |
|---|---|---|---|---:|---:|---:|---|
| CH32V203G6U6 | 1.02 | O3 | RISC-V | 144 | 370.825 | 2.575 | MEM_STATIC; validation run PASS |
| CH32V203G6U6 | 1.02 | Os | RISC-V | 144 | 239.594 | 1.664 | MEM_STATIC; validation run PASS |

说明：

- CoreMark 分数取官方 `CoreMark 1.0 : ...` 行的值；
  均为 2K performance run，seeds `0,0,0x66`：
  `-O3` 自动迭代 6000 次，耗时 16.180138 s；
  `-Os` 自动迭代 3000 次，耗时 12.521176 s。
- 编译工具链：MounRiver Studio 2.4.0 / riscv-none-embed-gcc 8.2.0；
  编译选项和移植细节见 `project/WCH/coremark_ch32v203g6u6/README.md`。
- `-O3` 和 `-Os` 的官方 2K validation run（seeds `0x3415,0x3415,0x66`，
  `seedcrc=0x18f2`）均已通过；详细结果见工程 README。

## 许可证

除第三方代码外，本仓库原创的代码和文档采用根目录 [LICENSE](LICENSE) 的 MIT 许可；
厂商固件库、启动文件以及 CoreMark、Dhrystone 等第三方代码保留其原有版权和许可证。
