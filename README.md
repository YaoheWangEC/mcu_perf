# mcu_perf

## Dhrystone scores of some MCUs

| MCU | Opt | Arch | Freq/MHz | DMIPS | DMIPS/MHz | Notes |
|---|---|---|---:|---:|---:|---|
| CH32V203G6U6 | O3 | RISC-V | 144 | 233.466 | 1.621 | 1000 runs; `Arr_2_Glob[29][50]` SRAM adaptation |
| CH32V203G6U6 | Os | RISC-V | 144 | 119.470 | 0.829 | 1000 runs; `Arr_2_Glob[29][50]` SRAM adaptation |
| CH32V203G6U6 | O0 | RISC-V | 144 | 84.578 | 0.587 | 1000 runs; `Arr_2_Glob[29][50]` SRAM adaptation |
| CH32V307VCT6 | O3 (FPU off) | RISC-V | 144 | 241.044 | 1.673 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V307VCT6 | O3 (FPU on) | RISC-V | 144 | 239.633 | 1.664 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V307VCT6 | Os (FPU off) | RISC-V | 144 | 130.089 | 0.903 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V307VCT6 | Os (FPU on) | RISC-V | 144 | 130.089 | 0.903 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V307VCT6 | O0 (FPU off) | RISC-V | 144 | 88.601 | 0.615 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V307VCT6 | O0 (FPU on) | RISC-V | 144 | 87.467 | 0.607 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V303RCT6 | O3 (FPU off) | RISC-V | 144 | 236.870 | 1.644 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V303RCT6 | O3 (FPU on) | RISC-V | 144 | 243.196 | 1.688 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V303RCT6 | Os (FPU off) | RISC-V | 144 | 128.866 | 0.894 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V303RCT6 | Os (FPU on) | RISC-V | 144 | 128.866 | 0.894 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V303RCT6 | O0 (FPU off) | RISC-V | 144 | 88.700 | 0.615 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V303RCT6 | O0 (FPU on) | RISC-V | 144 | 88.508 | 0.614 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V305FBP6 | O3 (FPU off) | RISC-V | 144 | 239.633 | 1.664 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V305FBP6 | O3 (FPU on) | RISC-V | 144 | 238.240 | 1.654 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V305FBP6 | Os (FPU off) | RISC-V | 144 | 130.089 | 0.903 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V305FBP6 | Os (FPU on) | RISC-V | 144 | 130.089 | 0.903 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V305FBP6 | O0 (FPU off) | RISC-V | 144 | 88.890 | 0.617 | 10000 runs; standard `[50][50]`; `rv32imacxw/ilp32` |
| CH32V305FBP6 | O0 (FPU on) | RISC-V | 144 | 87.466 | 0.607 | 10000 runs; standard `[50][50]`; `rv32imafcxw/ilp32f` |
| CH32V006F8U6 | O3 | RISC-V | 48 | 25.436 | 0.529 | 10000 runs; `Arr_2_Glob[29][50]` SRAM adaptation; 2 WS; `rv32ec_zmmul_xw/ilp32e` |
| CH32V006F8U6 | Os | RISC-V | 48 | 10.713 | 0.223 | 10000 runs; `Arr_2_Glob[29][50]` SRAM adaptation; 2 WS; `rv32ec_zmmul_xw/ilp32e` |
| CH32V006F8U6 | O0 | RISC-V | 48 | 13.009 | 0.271 | 10000 runs; `Arr_2_Glob[29][50]` SRAM adaptation; 2 WS; `rv32ec_zmmul_xw/ilp32e` |
| CH32X035F8U6 | O3 | RISC-V | 48 | 27.875 | 0.580 | 10000 runs; standard `[50][50]`; HSI 48 MHz, 2 WS; `rv32imacxw/ilp32` |
| CH32X035F8U6 | Os | RISC-V | 48 | 13.184 | 0.274 | 10000 runs; standard `[50][50]`; HSI 48 MHz, 2 WS; `rv32imacxw/ilp32` |
| CH32X035F8U6 | O0 | RISC-V | 48 | 10.998 | 0.229 | 10000 runs; standard `[50][50]`; HSI 48 MHz, 2 WS; `rv32imacxw/ilp32` |
| AT32F435VGT7 | O3 (-Otime) | ARM Cortex-M4F | 288 | 438.275 | 1.521 | 10000 runs; standard `[50][50]` |
| AT32F435VGT7 | O3 (-Ospace) | ARM Cortex-M4F | 288 | 253.739 | 0.881 | 10000 runs; standard `[50][50]` |
| AT32F435VGT7 | O0 (-Ospace) | ARM Cortex-M4F | 288 | 193.753 | 0.672 | 10000 runs; standard `[50][50]` |
| AT32F405RCT7-7 | O3 (-Otime) | ARM Cortex-M4F | 216 | 331.311 | 1.533 | 10000 runs; standard `[50][50]` |
| AT32F405RCT7-7 | O3 (-Ospace) | ARM Cortex-M4F | 216 | 194.495 | 0.900 | 10000 runs; standard `[50][50]` |
| AT32F405RCT7-7 | O0 (-Ospace) | ARM Cortex-M4F | 216 | 147.566 | 0.683 | 10000 runs; standard `[50][50]` |
| AT32F415CBT7 | O3 (-Otime) | ARM Cortex-M4 | 150 | 179.717 | 1.198 | 10000 runs; standard `[50][50]` |
| AT32F415CBT7 | O3 (-Ospace) | ARM Cortex-M4 | 150 | 106.977 | 0.713 | 10000 runs; standard `[50][50]` |
| AT32F415CBT7 | O0 (-Ospace) | ARM Cortex-M4 | 150 | 81.770 | 0.545 | 10000 runs; standard `[50][50]` |
| AT32L021C8T7 | O3 (-Otime) | ARM Cortex-M0+ | 80 | 90.336 | 1.129 | 10000 runs; `Arr_2_Glob[29][50]` SRAM adaptation |
| AT32L021C8T7 | O3 (-Ospace) | ARM Cortex-M0+ | 80 | 56.559 | 0.706 | 10000 runs; `Arr_2_Glob[29][50]` SRAM adaptation |
| AT32L021C8T7 | O0 (-Ospace) | ARM Cortex-M0+ | 80 | 43.821 | 0.547 | 10000 runs; `Arr_2_Glob[29][50]` SRAM adaptation |

## CoreMark scores of some MCUs

| MCU | Version | Opt | Arch | Freq/MHz | CoreMark | CoreMark/MHz | Notes |
|---|---|---|---|---:|---:|---:|---|
| CH32V203G6U6 | 1.02 | O3 | RISC-V | 144 | 370.825 | 2.575 | MEM_STATIC; validation run PASS |
| CH32V203G6U6 | 1.02 | Os | RISC-V | 144 | 239.594 | 1.664 | MEM_STATIC; validation run PASS |
| CH32V203G6U6 | 1.02 | O0 | RISC-V | 144 | 85.252 | 0.592 | MEM_STATIC; validation run PASS |
| CH32V307VCT6 | 1.02 | O3 (FPU off) | RISC-V | 144 | 381.597 | 2.650 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V307VCT6 | 1.02 | O3 (FPU on) | RISC-V | 144 | 381.597 | 2.650 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V307VCT6 | 1.02 | Os (FPU off) | RISC-V | 144 | 274.319 | 1.905 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V307VCT6 | 1.02 | Os (FPU on) | RISC-V | 144 | 274.319 | 1.905 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V307VCT6 | 1.02 | O0 (FPU off) | RISC-V | 144 | 86.895 | 0.603 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V307VCT6 | 1.02 | O0 (FPU on) | RISC-V | 144 | 86.895 | 0.603 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V303RCT6 | 1.02 | O3 (FPU off) | RISC-V | 144 | 382.263 | 2.655 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V303RCT6 | 1.02 | O3 (FPU on) | RISC-V | 144 | 382.263 | 2.655 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V303RCT6 | 1.02 | Os (FPU off) | RISC-V | 144 | 275.689 | 1.915 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V303RCT6 | 1.02 | Os (FPU on) | RISC-V | 144 | 275.689 | 1.915 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V303RCT6 | 1.02 | O0 (FPU off) | RISC-V | 144 | 86.311 | 0.599 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V303RCT6 | 1.02 | O0 (FPU on) | RISC-V | 144 | 86.311 | 0.599 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V305FBP6 | 1.02 | O3 (FPU off) | RISC-V | 144 | 381.597 | 2.650 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V305FBP6 | 1.02 | O3 (FPU on) | RISC-V | 144 | 381.597 | 2.650 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V305FBP6 | 1.02 | Os (FPU off) | RISC-V | 144 | 274.319 | 1.905 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V305FBP6 | 1.02 | Os (FPU on) | RISC-V | 144 | 274.319 | 1.905 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V305FBP6 | 1.02 | O0 (FPU off) | RISC-V | 144 | 86.895 | 0.603 | MEM_STATIC; validation PASS; `rv32imacxw/ilp32` |
| CH32V305FBP6 | 1.02 | O0 (FPU on) | RISC-V | 144 | 86.895 | 0.603 | MEM_STATIC; validation PASS; `rv32imafcxw/ilp32f` |
| CH32V006F8U6 | 1.02 | O3 | RISC-V | 48 | 60.371 | 1.258 | MEM_STATIC; validation PASS; 2 WS; `rv32ec_zmmul_xw/ilp32e` |
| CH32V006F8U6 | 1.02 | Os | RISC-V | 48 | 46.492 | 0.969 | MEM_STATIC; validation PASS; 2 WS; `rv32ec_zmmul_xw/ilp32e` |
| CH32V006F8U6 | 1.02 | O0 | RISC-V | 48 | 15.472 | 0.322 | MEM_STATIC; validation PASS; 2 WS; `rv32ec_zmmul_xw/ilp32e` |
| CH32X035F8U6 | 1.02 | O3 | RISC-V | 48 | 44.567 | 0.928 | MEM_STATIC; validation PASS; HSI 48 MHz, 2 WS; `rv32imacxw/ilp32` |
| CH32X035F8U6 | 1.02 | Os | RISC-V | 48 | 31.690 | 0.660 | MEM_STATIC; validation PASS; HSI 48 MHz, 2 WS; `rv32imacxw/ilp32` |
| CH32X035F8U6 | 1.02 | O0 | RISC-V | 48 | 11.652 | 0.243 | MEM_STATIC; validation PASS; HSI 48 MHz, 2 WS; `rv32imacxw/ilp32` |
| AT32F435VGT7 | 1.02 | O3 (-Otime) | ARM Cortex-M4F | 288 | 760.833 | 2.642 | MEM_STATIC; validation run PASS |
| AT32F435VGT7 | 1.02 | O3 (-Ospace) | ARM Cortex-M4F | 288 | 483.291 | 1.678 | MEM_STATIC; validation run PASS |
| AT32F435VGT7 | 1.02 | O0 (-Ospace) | ARM Cortex-M4F | 288 | 375.249 | 1.303 | MEM_STATIC; validation run PASS |
| AT32F405RCT7-7 | 1.02 | O3 (-Otime) | ARM Cortex-M4F | 216 | 569.807 | 2.638 | MEM_STATIC; validation run PASS |
| AT32F405RCT7-7 | 1.02 | O3 (-Ospace) | ARM Cortex-M4F | 216 | 365.155 | 1.691 | MEM_STATIC; validation run PASS |
| AT32F405RCT7-7 | 1.02 | O0 (-Ospace) | ARM Cortex-M4F | 216 | 283.034 | 1.310 | MEM_STATIC; validation run PASS |
| AT32F415CBT7 | 1.02 | O3 (-Otime) | ARM Cortex-M4 | 150 | 305.929 | 2.040 | MEM_STATIC; validation run PASS |
| AT32F415CBT7 | 1.02 | O3 (-Ospace) | ARM Cortex-M4 | 150 | 193.243 | 1.288 | MEM_STATIC; validation run PASS |
| AT32F415CBT7 | 1.02 | O0 (-Ospace) | ARM Cortex-M4 | 150 | 159.081 | 1.061 | MEM_STATIC; validation run PASS |
| AT32L021C8T7 | 1.02 | O3 (-Otime) | ARM Cortex-M0+ | 80 | 161.134 | 2.014 | MEM_STATIC; validation run PASS |
| AT32L021C8T7 | 1.02 | O3 (-Ospace) | ARM Cortex-M0+ | 80 | 97.453 | 1.218 | MEM_STATIC; validation run PASS |
| AT32L021C8T7 | 1.02 | O0 (-Ospace) | ARM Cortex-M0+ | 80 | 76.392 | 0.955 | MEM_STATIC; validation run PASS |

## 许可证

除第三方代码外，本仓库原创的代码和文档采用根目录 [LICENSE](LICENSE) 的 MIT 许可；
厂商固件库、启动文件以及 CoreMark、Dhrystone 等第三方代码保留其原有版权和许可证。
