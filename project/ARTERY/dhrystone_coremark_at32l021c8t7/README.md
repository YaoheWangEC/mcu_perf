# dhrystone_coremark_at32l021c8t7

AT32L021C8T7 的 Dhrystone 2.1 与 CoreMark v1.02 合并基准测试工程，基于
AT32 Work Bench 生成，通过统一配置头文件 `project/inc/benchmark_config.h`
在编译期切换基准与运行模式。

## 测试条件

| 项目 | 数值 |
|---|---|
| MCU | AT32L021C8T7（ARM Cortex-M0+，无 FPU，无 DWT，含 MPU / HWDIV） |
| 存储资源 | 64 KB Flash（按主频配置 0~2 个等待周期）/ 9 KB SRAM（无奇偶校验，零等待） |
| 外部晶振 | HEXT 16 MHz |
| 默认系统时钟 | 80 MHz（`16 / 2 × 10`，AHB = APB1 = APB2 = 80 MHz，LDO 1.2V，Flash 2 WT） |
| 运行位置 | 代码和常量位于内部 Flash，数据位于内部 SRAM |
| 堆栈大小 | Stack 2 KB（`0x800`），Heap 512 B（`0x200`） |
| 编译工具链 | Keil MDK 5.25 自带 `ARMCC v5.06 update 6 (build 750)`，C99 模式，`--split_sections` |
| 默认编译选项 | `-O3 -Otime --c99`，`AT32L021C8T7, USE_STDPERIPH_DRIVER, AT_START_L021_V1` |
| 串口 | USART1（PA9 TX / PA10 RX），115200 8N1 |
| 基准版本 | Dhrystone C Version 2.1（`DHRYSTONE_RUNS = 10000`，`Arr_2_Glob[29][50]` SRAM 适配版）；EEMBC CoreMark v1.02（`TOTAL_DATA_SIZE = 2000`，`MEM_STATIC`） |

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
   - **SRAM 适配（影响可比性）**：原版 `int Arr_2_Glob[50][50]` 单独占用 `10,000 B`，超出 AT32L021C8T7 的 `9 KB` SRAM。参照 `CH32V203G6U6` 工程，仅裁剪从未访问的行，将 `Arr_2_Glob` 与 `Arr_2_Dim` 缩减为 `[29][50]`（`5,800 B`），保留访问区间（最大下标 `[28][8]`）与行跨度（50）不变。因此结果应标注为 **Dhrystone 2.1（`Arr_2_Glob[29][50]` SRAM 适配版）**。
   - 计时使用两颗 16 位定时器主从级联为 32 位计数器：`TMR1`（主，溢出）→ `TMR3`（从，`IS0` 外部时钟模式 A），时钟源为 `HCLK`，主循环期间关闭全局中断，采用“读高-读低-再读高”防止进位撕裂。
   - 将原 K&R 形参声明调整为 ANSI C 声明以兼容 C99；入口为 `Dhrystone_Run()`，由 `main.c` 调用。
2. **CoreMark v1.02（`project/coremark/`）**
   - 核心算法文件（`coremark.h`、`core_main.c`、`core_list_join.c`、`core_matrix.c`、`core_state.c`、`core_util.c`、`cvt.c`）保持官方 v1.02 原样，经 `coremark.md5` 校验一致。
   - 通过 `core_portme.h` 中的 `#define MAIN_FUNC_NAME coremark_main` 与 `main.c` 解耦。
   - 计时使用同样的 `TMR1 + TMR3` 32 位级联计数器：`TMR1` 在 `portable_init()` 中按 `crm_clocks_freq_get()` 预分频至 `1 MHz`，确保运行 10 秒以上不溢出（满量程约 `4294.97 s`）。
   - `ee_printf()` 通过轮询 `USART1` 输出，不开启 MicroLIB 浮点支持；`portable_fini()` 恢复全局中断并返回 `main.c`。

## 实测记录（2026-12-24）

工具链：`ARMCC v5060750`（C99），DeviceID：`0x10012114`。多主频测试通过临时工程副本调节 PLL 与 Flash 等待周期完成（`HEXT = 16 MHz`，`CRM_PLL_SOURCE_HEXT_DIV`，`PWC_LDO_OUTPUT_1V2`，`AHB = APB1 = APB2 = DIV_1`）：
- `48 MHz`：`CRM_PLL_MULT_6`，`FLASH_WAIT_CYCLE_1`
- `64 MHz`：`CRM_PLL_MULT_8`，`FLASH_WAIT_CYCLE_1`
- `72 MHz`：`CRM_PLL_MULT_9`，`FLASH_WAIT_CYCLE_2`
- `80 MHz`：`CRM_PLL_MULT_10`，`FLASH_WAIT_CYCLE_2`

### Dhrystone 2.1（10000 次，`Arr_2_Glob[29][50]` SRAM 适配版）

| Freq/MHz | Flash WT | Opt | Code/B | Elapsed Cycles | Time/ms | Dhrystones/s | DMIPS | DMIPS/MHz | Result |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| 48 | 1 WT | `-O3 -Otime` | 9176 | 5,040,209 | 105.004 | 95,234 | 54.202 | 1.129 | PASS |
| 64 | 1 WT | `-O3 -Otime` | 9176 | 5,040,209 | 78.753 | 126,978 | 72.270 | 1.129 | PASS |
| 72 | 2 WT | `-O3 -Otime` | 9176 | 5,040,281 | 70.003 | 142,849 | 81.302 | 1.129 | PASS |
| 80 | 2 WT | `-O3 -Otime` | 9176 | 5,040,281 | 63.003 | 158,721 | 90.336 | 1.129 | PASS |
| 48 | 1 WT | `-O3 -Ospace` | 9156 | 8,030,282 | 167.297 | 59,773 | 34.020 | 0.708 | PASS |
| 64 | 1 WT | `-O3 -Ospace` | 9156 | 8,030,282 | 125.473 | 79,698 | 45.360 | 0.708 | PASS |
| 72 | 2 WT | `-O3 -Ospace` | 9156 | 8,050,367 | 111.810 | 89,436 | 50.903 | 0.706 | PASS |
| 80 | 2 WT | `-O3 -Ospace` | 9156 | 8,050,367 | 100.629 | 99,374 | 56.559 | 0.706 | PASS |
| 48 | 1 WT | `-O0 -Ospace` | 10860 | 9,940,289 | 207.089 | 48,288 | 27.483 | 0.572 | PASS |
| 64 | 1 WT | `-O0 -Ospace` | 10860 | 9,940,289 | 155.317 | 64,384 | 36.644 | 0.572 | PASS |
| 72 | 2 WT | `-O0 -Ospace` | 10860 | 10,390,334 | 144.310 | 69,295 | 39.439 | 0.547 | PASS |
| 80 | 2 WT | `-O0 -Ospace` | 10860 | 10,390,334 | 129.879 | 76,994 | 43.821 | 0.547 | PASS |

### CoreMark v1.02（2K `MEM_STATIC`）

| Freq/MHz | Flash WT | Opt | Code/B | Iterations | Total time/s | CoreMark 1.0 | CoreMark/MHz | Validation (`0x18f2`) |
|---:|---|---|---:|---:|---:|---:|---:|---|
| 48 | 1 WT | `-O3 -Otime` | 17188 | 1100 | 11.373725 | 96.714 | 2.015 | PASS（1100 iter, 11.370615 s） |
| 64 | 1 WT | `-O3 -Otime` | 17188 | 2000 | 15.509272 | 128.955 | 2.015 | PASS（2000 iter, 15.504758 s） |
| 72 | 2 WT | `-O3 -Otime` | 17188 | 2000 | 13.791146 | 145.021 | 2.014 | PASS（2000 iter, 13.787538 s） |
| 80 | 2 WT | `-O3 -Otime` | 17188 | 2000 | 12.412031 | 161.134 | 2.014 | PASS（2000 iter, 12.408784 s） |
| 48 | 1 WT | `-O3 -Ospace` | 15480 | 1100 | 18.789084 | 58.545 | 1.220 | PASS（1100 iter, 18.756719 s） |
| 64 | 1 WT | `-O3 -Ospace` | 15480 | 1100 | 14.092002 | 78.058 | 1.220 | PASS（1100 iter, 14.067625 s） |
| 72 | 2 WT | `-O3 -Ospace` | 15480 | 1100 | 12.541695 | 87.707 | 1.218 | PASS（1100 iter, 12.509382 s） |
| 80 | 2 WT | `-O3 -Ospace` | 15480 | 1100 | 11.287526 | 97.453 | 1.218 | PASS（1100 iter, 11.258264 s） |
| 48 | 1 WT | `-O0 -Ospace` | 18524 | 600 | 13.086861 | 45.848 | 0.955 | PASS（600 iter, 13.065548 s） |
| 64 | 1 WT | `-O0 -Ospace` | 18524 | 1100 | 17.994389 | 61.130 | 0.955 | PASS（1100 iter, 17.965147 s） |
| 72 | 2 WT | `-O0 -Ospace` | 18524 | 1100 | 15.999290 | 68.753 | 0.955 | PASS（1100 iter, 15.976204 s） |
| 80 | 2 WT | `-O0 -Ospace` | 18524 | 1100 | 14.399361 | 76.392 | 0.955 | PASS（1100 iter, 14.378584 s） |
