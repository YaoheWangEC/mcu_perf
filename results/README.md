# MCU 基准测试汇总与排序

下表按 **默认优化等级 + 各芯片手册支持最高主频/Flash等待** 抽样，分别按 **DMIPS** 和 **CoreMark** 从高到低排序。

## Dhrystone 2.1

| 排名 | MCU | 内核架构 | 主频/MHz | 优化等级 | DMIPS | DMIPS/MHz | Notes |
|---:|---|---|---:|---|---:|---:|---|
| 1 | AT32F435VGT7 | ARM Cortex-M4F | 288 | `-O0 -Ospace` | 193.753 | 0.672 | 10000 runs, `[50][50]`, `FLASH_CLOCK_DIV_3` |
| 2 | AT32F405RCT7-7 | ARM Cortex-M4F | 216 | `-O0 -Ospace` | 147.566 | 0.683 | 10000 runs, `[50][50]`, `FLASH_WAIT_CYCLE_6` |
| 3 | CH32V305FBP6 | RISC-V (QingKe V4F) | 144 | `-Os` | 130.089 | 0.903 | 10000 runs, `[50][50]`, FPU on (`rv32imafcxw/ilp32f`) |
| 3 | CH32V307VCT6 | RISC-V (QingKe V4F) | 144 | `-Os` | 130.089 | 0.903 | 10000 runs, `[50][50]`, FPU on (`rv32imafcxw/ilp32f`) |
| 5 | CH32V303RCT6 | RISC-V (QingKe V4F) | 144 | `-Os` | 128.862 | 0.894 | 10000 runs, `[50][50]`, FPU on (`rv32imafcxw/ilp32f`) |
| 6 | CH32V203G6U6 | RISC-V (QingKe V4B) | 144 | `-Os` | 119.470 | 0.829 | 1000 runs, `Arr_2_Glob[29][50]` SRAM adaptation |
| 7 | AT32F415CBT7 | ARM Cortex-M4 | 150 | `-O0 -Ospace` | 81.770 | 0.545 | 10000 runs, `[50][50]`, `FLASH_WAIT_CYCLE_4` |
| 8 | AT32L021C8T7 | ARM Cortex-M0+ | 80 | `-O0 -Ospace` | 43.821 | 0.547 | 10000 runs, `Arr_2_Glob[29][50]` SRAM adaptation, `FLASH_WAIT_CYCLE_2` |
| 9 | CH32X035F8U6 | RISC-V (QingKe V4C) | 48 | `-Os` | 13.184 | 0.274 | 10000 runs, `[50][50]`, HSI 48 MHz, 2 WS |
| 10 | CH32V006F8U6 | RISC-V (QingKe V2C) | 48 | `-Os` | 10.713 | 0.223 | 10000 runs, `Arr_2_Glob[29][50]` SRAM adaptation, 2 WS |

## CoreMark v1.02

| 排名 | MCU | 内核架构 | 主频/MHz | 优化等级 | CoreMark | CoreMark/MHz | Notes |
|---:|---|---|---:|---|---:|---:|---|
| 1 | AT32F435VGT7 | ARM Cortex-M4F | 288 | `-O0 -Ospace` | 375.249 | 1.303 | `MEM_STATIC`, `FLASH_CLOCK_DIV_3` |
| 2 | AT32F405RCT7-7 | ARM Cortex-M4F | 216 | `-O0 -Ospace` | 283.034 | 1.310 | `MEM_STATIC`, `FLASH_WAIT_CYCLE_6` |
| 3 | CH32V303RCT6 | RISC-V (QingKe V4F) | 144 | `-Os` | 275.689 | 1.915 | `MEM_STATIC`, FPU on (`rv32imafcxw/ilp32f`) |
| 4 | CH32V307VCT6 | RISC-V (QingKe V4F) | 144 | `-Os` | 274.319 | 1.905 | `MEM_STATIC`, FPU on (`rv32imafcxw/ilp32f`) |
| 4 | CH32V305FBP6 | RISC-V (QingKe V4F) | 144 | `-Os` | 274.319 | 1.905 | `MEM_STATIC`, FPU on (`rv32imafcxw/ilp32f`) |
| 6 | CH32V203G6U6 | RISC-V (QingKe V4B) | 144 | `-Os` | 239.594 | 1.664 | `MEM_STATIC` |
| 7 | AT32F415CBT7 | ARM Cortex-M4 | 150 | `-O0 -Ospace` | 159.081 | 1.061 | `MEM_STATIC`, `FLASH_WAIT_CYCLE_4` |
| 8 | AT32L021C8T7 | ARM Cortex-M0+ | 80 | `-O0 -Ospace` | 76.392 | 0.955 | `MEM_STATIC`, `FLASH_WAIT_CYCLE_2` |
| 9 | CH32V006F8U6 | RISC-V (QingKe V2C) | 48 | `-Os` | 46.492 | 0.969 | `MEM_STATIC`, 2 WS |
| 10 | CH32X035F8U6 | RISC-V (QingKe V4C) | 48 | `-Os` | 31.690 | 0.660 | `MEM_STATIC`, HSI 48 MHz, 2 WS |

> 注：以上两表均为“默认工程优化等级”下的对比，**并非各芯片 `-O3` / `-Otime` 的极限性能排名**。例如，若对比极限优化（`-O3`），`CH32V30x` 在 144 MHz 下的 CoreMark/MHz 可达 `2.650 ~ 2.655`，`AT32F435` 在 288 MHz 下可达 `2.642`。完整优化等级与多频点结果请查阅 [all_results.csv](all_results.csv) 或各工程子目录 README。

## 抽样规则说明

本页排序采用“模拟工程开箱即用”的口径，不方便用一条统一规则概括所有平台，各个型号需具体问题具体分析：

1. **CH32 系列（MounRiver Studio 2）**
   - 仅选取各芯片支持的**最高标称主频**下的 **`-Os`** 结果（对应 MRS2 新建工程后不额外调整优化等级时的默认选项）。
   - **带 FPU 的型号（`CH32V303` / `CH32V305` / `CH32V307`）**：统一选取 **使能 FPU** 的结果（`rv32imafcxw` / `ilp32f`）。
   - 尽管 `CH32V303` / `CH32V305` / `CH32V307` 存在小幅分数差异（`128.862` vs `130.089`，`275.689` vs `274.319`），已通过独立对比与交叉烧录确认三者计算内核性能一致，差异仅来源于启动文件/代码布局导致的 Flash 对齐与预取边界偏移。
2. **AT32 系列（Keil MDK / ARMCC）**
   - 仅选取各芯片支持的**最高标称主频**下的 **`-O0 -Ospace`** 结果（对应 Keil MDK 新建工程后不额外调整优化等级时的默认选项）。
   - Flash 等待周期 / 分频（`FLASH_CLOCK_DIV_3`、`FLASH_WAIT_CYCLE_2/4/6` 等）按各型号手册及官方工程配置选取。
3. **小容量 SRAM 与特殊条件适配**
   - `CH32V203G6U6`、`AT32L021C8T7`、`CH32V006F8U6` 因片上 SRAM 容量限制，Dhrystone 使用 `Arr_2_Glob[29][50]` 适配版（标准版为 `[50][50]`），横向比较时需留意该差异。
   - `CH32V203G6U6` 的 Dhrystone 使用 `1000 runs`，其余型号为 `10000 runs`。
   - `CH32X035F8U6` 与 `CH32V006F8U6` 在 48 MHz 下均使用 2 个 Flash 等待周期（`2 WS`）；`CH32X035F8U6` 使用内部 `HSI 48 MHz`。
