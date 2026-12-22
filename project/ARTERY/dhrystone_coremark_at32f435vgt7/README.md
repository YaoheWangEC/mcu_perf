# dhrystone_coremark_at32f435vgt7

AT32F435VGT7 的 Dhrystone 2.1 与 CoreMark v1.02 合并基准测试工程，基于
AT32 Work Bench V1.2.04 生成，通过统一配置头文件 `project/inc/benchmark_config.h`
在编译期切换基准与运行模式。

## 测试条件

| 项目 | 数值 |
|---|---|
| MCU | AT32F435VGT7（ARM Cortex-M4F，带单精度 FPU / DSP） |
| 存储资源 | 1024 KB Flash（默认 256 KB 零等待区 ZW）/ 384 KB SRAM |
| 外部晶振 | HEXT 16 MHz |
| 默认系统时钟 | 288 MHz（`16 × 72 / (1 × 4)`，AHB = 288 MHz，APB1/APB2 = 144 MHz） |
| 运行位置 | 代码和常量位于内部 Flash（256 KB ZW 零等待区内），数据位于内部 SRAM |
| 堆栈大小 | Stack 4 KB（`0x1000`），Heap 4 KB（`0x1000`） |
| 编译工具链 | Keil MDK 5.25 自带 `ARMCC v5.06 update 6 (build 750)`，C99 模式，`--split_sections` |
| 默认编译选项 | `-O3 -Otime --c99`，`AT32F435VGT7, USE_STDPERIPH_DRIVER` |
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
   - 计时使用片上 32 位 `TMR5`：在 `portable_init()` 中读取 `crm_clocks_freq_get()` 并重配为 `0xFFFFFFFF` 向上计数、预分频至 `1 MHz`，确保在 192~288 MHz 下运行 10 秒以上不溢出。
   - `ee_printf()` 通过轮询 `USART1` 输出，不开启 MicroLIB 浮点支持；`portable_fini()` 恢复全局中断并返回 `main.c`。

## 实测记录（2026-12-22）

工具链：`ARMCC v5060750`（C99），多主频测试通过临时工程副本调节 PLL、FLASH 分频与手册推荐 LDO 电压完成：
- `192 MHz`：`PWC_LDO_OUTPUT_1V2`、`FLASH_CLOCK_DIV_2`（96 MHz）、`APB1/APB2 = 96 MHz`
- `240 MHz`：`PWC_LDO_OUTPUT_1V2`、`FLASH_CLOCK_DIV_3`（80 MHz）、`APB1/APB2 = 120 MHz`
- `288 MHz`：`PWC_LDO_OUTPUT_1V3`、`FLASH_CLOCK_DIV_3`（96 MHz）、`APB1/APB2 = 144 MHz`

### Dhrystone 2.1（10000 次，标准 `[50][50]`）

| Freq/MHz | Opt | Code/B | Elapsed Cycles | Time/ms | Dhrystones/s | DMIPS | DMIPS/MHz | Result |
|---:|---|---:|---:|---:|---:|---:|---:|---|
| 192 | `-O3 -Otime` | 8214 | 3,740,014 | 19.479 | 513,367 | 292.183 | 1.521 | PASS |
| 240 | `-O3 -Otime` | 8214 | 3,740,014 | 15.583 | 641,708 | 365.229 | 1.521 | PASS |
| 288 | `-O3 -Otime` | 8218 | 3,740,014 | 12.986 | 770,050 | 438.275 | 1.521 | PASS |
| 192 | `-O3 -Ospace` | 8090 | 6,460,008 | 33.645 | 297,213 | 169.159 | 0.881 | PASS |
| 240 | `-O3 -Ospace` | 8090 | 6,460,008 | 26.916 | 371,516 | 211.449 | 0.881 | PASS |
| 288 | `-O3 -Ospace` | 8094 | 6,460,008 | 22.430 | 445,819 | 253.739 | 0.881 | PASS |
| 192 | `-O0 -Ospace` | 9234 | 8,460,015 | 44.062 | 226,949 | 129.169 | 0.672 | PASS |
| 240 | `-O0 -Ospace` | 9238 | 8,460,015 | 35.250 | 283,687 | 161.461 | 0.672 | PASS |
| 288 | `-O0 -Ospace` | 9238 | 8,460,015 | 29.375 | 340,424 | 193.753 | 0.672 | PASS |

### CoreMark v1.02（2K `MEM_STATIC`）

| Freq/MHz | Opt | Code/B | Iterations | Total time/s | CoreMark 1.0 | CoreMark/MHz | Validation (`0x18f2`) |
|---:|---|---:|---:|---:|---:|---:|---|
| 192 | `-O3 -Otime` | 16194 | 11000 | 21.686744 | 507.222 | 2.642 | PASS（11000 iter, 21.634591 s） |
| 240 | `-O3 -Otime` | 16194 | 11000 | 17.349396 | 634.028 | 2.642 | PASS（11000 iter, 17.307673 s） |
| 288 | `-O3 -Otime` | 16198 | 11000 | 14.457830 | 760.833 | 2.642 | PASS（11000 iter, 14.423060 s） |
| 192 | `-O3 -Ospace` | 14038 | 4000 | 12.414889 | 322.194 | 1.678 | PASS（4000 iter, 12.394947 s） |
| 240 | `-O3 -Ospace` | 14038 | 6000 | 14.897865 | 402.742 | 1.678 | PASS（6000 iter, 14.873937 s） |
| 288 | `-O3 -Ospace` | 14042 | 6000 | 12.414887 | 483.291 | 1.678 | PASS（6000 iter, 12.394948 s） |
| 192 | `-O0 -Ospace` | 16502 | 4000 | 15.989380 | 250.166 | 1.303 | PASS（4000 iter, 15.945833 s） |
| 240 | `-O0 -Ospace` | 16506 | 4000 | 12.791504 | 312.708 | 1.303 | PASS（4000 iter, 12.756667 s） |
| 288 | `-O0 -Ospace` | 16506 | 6000 | 15.989378 | 375.249 | 1.303 | PASS（6000 iter, 15.945834 s） |
