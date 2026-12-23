# dhrystone_coremark_at32f405rct7

AT32F405RCT7-7 的 Dhrystone 2.1 与 CoreMark v1.02 合并基准测试工程，基于
AT32 Work Bench V1.2.04 生成，通过统一配置头文件 `project/inc/benchmark_config.h`
在编译期切换基准与运行模式。

## 测试条件

| 项目 | 数值 |
|---|---|
| MCU | AT32F405RCT7-7（ARM Cortex-M4F，带单精度 FPU / DSP） |
| 存储资源 | 256 KB Flash（按主频配置 0~6 个等待周期）/ 102 KB SRAM（默认无奇校验） |
| 外部晶振 | HEXT 12 MHz |
| 默认系统时钟 | 216 MHz（`12 × 72 / (1 × 4)`，AHB/APB2 = 216 MHz，APB1 = 108 MHz，LDO 1.3V，Flash 6 WT） |
| 运行位置 | 代码和常量位于内部 Flash，数据位于内部 SRAM |
| 堆栈大小 | Stack 4 KB（`0x1000`），Heap 4 KB（`0x1000`） |
| 编译工具链 | Keil MDK 5.25 自带 `ARMCC v5.06 update 6 (build 750)`，C99 模式，`--split_sections` |
| 默认编译选项 | `-O3 -Otime --c99`，`AT32F405RCT7_7, USE_STDPERIPH_DRIVER` |
| 串口 | USART1（PA9 TX / PA10 RX），115200 8N1 |
| 基准版本 | Dhrystone C Version 2.1（`DHRYSTONE_RUNS = 10000`，标准 `[50][50]`）；EEMBC CoreMark v1.02（`TOTAL_DATA_SIZE = 2000`，`MEM_STATIC`） |

## 编译切换方式

打开 `project/inc/benchmark_config.h` 修改宏开关后重新编译（仅允许启用其中一项）：

- **切换基准**：
  - `BENCHMARK_USE_DHRYSTONE`（`1`/`0`）与 `BENCHMARK_USE_COREMARK`（`0`/`1`）二选一。
- **CoreMark 运行模式**（仅 `BENCHMARK_USE_COREMARK == 1` 时有效）：
  - `BENCHMARK_COREMARK_VALIDATION = 0`：2K performance run（seeds `0,0,0x66`，输出 `CoreMark 1.0 : ...`）。
  - `BENCHMARK_COREMARK_VALIDATION = 1`：2K validation run（seeds `0x3415,0x3415,0x66`，验证全部算法 CRC）。
  - 若在 Keil 预处理器宏中显式定义 `PERFORMANCE_RUN=1` 或 `VALIDATION_RUN=1`，会优先覆盖上述开关。
- **Dhrystone 迭代次数**：`DHRYSTONE_RUNS`（默认 `10000`）。

工程已开启 `--split_sections`（Keil `One ELF Section per Function`），未启用的基准会在链接阶段被自动剔除，不占用最终固件体积或 SRAM。

## 移植说明

1. **Dhrystone 2.1（`project/dhrystone/`）**
   - 保持标准 `Arr_2_Glob[50][50]`，未做 SRAM 裁剪。
   - 计时使用 Cortex-M4 内核 `DWT->CYCCNT`（时钟源 HCLK），主循环期间关闭全局中断，前后插入编译器屏障。
   - 将原 K&R 形参声明调整为 ANSI C 声明以兼容 C99；入口为 `Dhrystone_Run()`，由 `main.c` 调用。
2. **CoreMark v1.02（`project/coremark/`）**
   - 核心算法文件（`coremark.h`、`core_main.c`、`core_list_join.c`、`core_matrix.c`、`core_state.c`、`core_util.c`、`cvt.c`）保持官方 v1.02 原样，经 `coremark.md5` 校验一致。
   - 通过 `core_portme.h` 中的 `#define MAIN_FUNC_NAME coremark_main` 与 `main.c` 解耦。
   - 计时使用片上 32 位 `TMR2`：在 `portable_init()` 中读取 `crm_clocks_freq_get()` 并重配为 `0xFFFFFFFF` 向上计数、预分频至 `1 MHz`，确保在 96~216 MHz 下运行 10 秒以上不溢出。
   - `ee_printf()` 通过轮询 `USART1` 输出，不开启 MicroLIB 浮点支持；`portable_fini()` 恢复全局中断并返回 `main.c`。

## 实测记录（2026-12-23）

工具链：`ARMCC v5060750`（C99），多主频测试通过临时工程副本调节 PLL、Flash 等待周期、LDO 电压与总线分频完成：
- `96 MHz`：`12 × 64 / (1 × 8)`，`PLLU=16`，`PWC_LDO_OUTPUT_1V1`，`FLASH_WAIT_CYCLE_2`，`APB1 = 96 MHz`
- `144 MHz`：`12 × 48 / (1 × 4)`，`PLLU=12`，`PWC_LDO_OUTPUT_1V2`，`FLASH_WAIT_CYCLE_4`，`APB1 = 72 MHz`
- `192 MHz`：`12 × 64 / (1 × 4)`，`PLLU=16`，`PWC_LDO_OUTPUT_1V2`，`FLASH_WAIT_CYCLE_5`，`APB1 = 96 MHz`
- `216 MHz`：`12 × 72 / (1 × 4)`，`PLLU=18`，`PWC_LDO_OUTPUT_1V3`，`FLASH_WAIT_CYCLE_6`，`APB1 = 108 MHz`

### Dhrystone 2.1（10000 次，标准 `[50][50]`）

| Freq/MHz | Flash WT | Opt | Code/B | Elapsed Cycles | Time/ms | Dhrystones/s | DMIPS | DMIPS/MHz | Result |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| 96 | 2 WT | `-O3 -Otime` | 8702 | 3,710,254 | 38.648 | 258,742 | 147.263 | 1.533 | PASS |
| 144 | 4 WT | `-O3 -Otime` | 8702 | 3,710,434 | 25.766 | 388,094 | 220.884 | 1.533 | PASS |
| 192 | 5 WT | `-O3 -Otime` | 8702 | 3,710,527 | 19.325 | 517,446 | 294.505 | 1.533 | PASS |
| 216 | 6 WT | `-O3 -Otime` | 8698 | 3,710,611 | 17.178 | 582,114 | 331.311 | 1.533 | PASS |
| 96 | 2 WT | `-O3 -Ospace` | 8550 | 6,320,328 | 65.836 | 151,890 | 86.448 | 0.900 | PASS |
| 144 | 4 WT | `-O3 -Ospace` | 8550 | 6,320,520 | 43.892 | 227,829 | 129.669 | 0.900 | PASS |
| 192 | 5 WT | `-O3 -Ospace` | 8550 | 6,320,646 | 32.920 | 303,766 | 172.889 | 0.900 | PASS |
| 216 | 6 WT | `-O3 -Ospace` | 8546 | 6,320,801 | 29.262 | 341,728 | 194.495 | 0.900 | PASS |
| 96 | 2 WT | `-O0 -Ospace` | 9770 | 8,310,381 | 86.566 | 115,518 | 65.747 | 0.684 | PASS |
| 144 | 4 WT | `-O0 -Ospace` | 9770 | 8,280,645 | 57.504 | 173,899 | 98.975 | 0.687 | PASS |
| 192 | 5 WT | `-O0 -Ospace` | 9770 | 8,220,791 | 42.816 | 233,554 | 132.927 | 0.692 | PASS |
| 216 | 6 WT | `-O0 -Ospace` | 9770 | 8,330,959 | 38.569 | 259,273 | 147.566 | 0.683 | PASS |

### CoreMark v1.02（2K `MEM_STATIC`）

| Freq/MHz | Flash WT | Opt | Code/B | Iterations | Total time/s | CoreMark 1.0 | CoreMark/MHz | Validation (`0x18f2`) |
|---:|---|---|---:|---:|---:|---:|---:|---|
| 96 | 2 WT | `-O3 -Otime` | 16686 | 4000 | 15.782445 | 253.446 | 2.640 | PASS（4000 iter, 15.741998 s） |
| 144 | 4 WT | `-O3 -Otime` | 16686 | 6000 | 15.789026 | 380.011 | 2.639 | PASS（6000 iter, 15.749707 s） |
| 192 | 5 WT | `-O3 -Otime` | 16686 | 11000 | 21.715620 | 506.548 | 2.638 | PASS（11000 iter, 21.661175 s） |
| 216 | 6 WT | `-O3 -Otime` | 16682 | 11000 | 19.304777 | 569.807 | 2.638 | PASS（11000 iter, 19.253258 s） |
| 96 | 2 WT | `-O3 -Ospace` | 14486 | 2000 | 12.323164 | 162.296 | 1.691 | PASS（2000 iter, 12.303584 s） |
| 144 | 4 WT | `-O3 -Ospace` | 14486 | 3000 | 12.324121 | 243.425 | 1.690 | PASS（3000 iter, 12.303201 s） |
| 192 | 5 WT | `-O3 -Ospace` | 14486 | 4000 | 12.324352 | 324.561 | 1.690 | PASS（4000 iter, 12.303181 s） |
| 216 | 6 WT | `-O3 -Ospace` | 14482 | 6000 | 16.431382 | 365.155 | 1.691 | PASS（6000 iter, 16.405463 s） |
| 96 | 2 WT | `-O0 -Ospace` | 17042 | 2000 | 15.899945 | 125.787 | 1.310 | PASS（2000 iter, 15.855944 s） |
| 144 | 4 WT | `-O0 -Ospace` | 17042 | 3000 | 15.898842 | 188.693 | 1.310 | PASS（3000 iter, 15.856611 s） |
| 192 | 5 WT | `-O0 -Ospace` | 17042 | 4000 | 15.901280 | 251.552 | 1.310 | PASS（4000 iter, 15.855962 s） |
| 216 | 6 WT | `-O0 -Ospace` | 17042 | 4000 | 14.132601 | 283.034 | 1.310 | PASS（4000 iter, 14.096708 s） |
