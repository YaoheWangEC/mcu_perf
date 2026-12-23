# dhrystone_coremark_at32f415cbt7

AT32F415CBT7 的 Dhrystone 2.1 与 CoreMark v1.02 合并基准测试工程，基于
AT32 Work Bench 生成，通过统一配置头文件 `project/inc/benchmark_config.h`
在编译期切换基准与运行模式。

## 测试条件

| 项目 | 数值 |
|---|---|
| MCU | AT32F415CBT7（ARM Cortex-M4，无 FPU，含 MPU / DSP） |
| 存储资源 | 128 KB Flash（按主频配置 0~4 个等待周期）/ 32 KB SRAM（零等待） |
| 外部晶振 | HEXT 8 MHz |
| 默认系统时钟 | 150 MHz（`8 × 75 / (1 × 4)`，AHB = 150 MHz，APB1/APB2 = 75 MHz，LDO 固定 1.2V，Flash 4 WT） |
| 运行位置 | 代码和常量位于内部 Flash，数据位于内部 SRAM |
| 堆栈大小 | Stack 4 KB（`0x1000`），Heap 4 KB（`0x1000`） |
| 编译工具链 | Keil MDK 5.25 自带 `ARMCC v5.06 update 6 (build 750)`，C99 模式，`--split_sections` |
| 默认编译选项 | `-O3 -Otime --c99`，`AT32F415CBT7, USE_STDPERIPH_DRIVER` |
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
   - 计时使用片上 32 位 `TMR2`：在 `portable_init()` 中读取 `crm_clocks_freq_get()` 并重配为 `0xFFFFFFFF` 向上计数、预分频至 `1 MHz`，确保在 64~150 MHz 下运行 10 秒以上不溢出。
   - `ee_printf()` 通过轮询 `USART1` 输出，不开启 MicroLIB 浮点支持；`portable_fini()` 恢复全局中断并返回 `main.c`。

## 实测记录（2026-12-23）

工具链：`ARMCC v5060750`（C99），多主频测试通过临时工程副本调节 PLL、Flash 等待周期与总线分频完成（AT32F415 内核 LDO 固定为 1.2V，无多档位调压 API）：
- `64 MHz`：`8 × 32 / (1 × 4)`，`FLASH_WAIT_CYCLE_1`，`APB1 = APB2 = 64 MHz`
- `96 MHz`：`8 × 48 / (1 × 4)`，`FLASH_WAIT_CYCLE_2`，`APB1 = APB2 = 48 MHz`
- `120 MHz`：`8 × 60 / (1 × 4)`，`FLASH_WAIT_CYCLE_3`，`APB1 = APB2 = 60 MHz`
- `150 MHz`：`8 × 75 / (1 × 4)`，`FLASH_WAIT_CYCLE_4`，`APB1 = APB2 = 75 MHz`

### Dhrystone 2.1（10000 次，标准 `[50][50]`）

| Freq/MHz | Flash WT | Opt | Code/B | Elapsed Cycles | Time/ms | Dhrystones/s | DMIPS | DMIPS/MHz | Result |
|---:|---|---|---:|---:|---:|---:|---:|---:|---|
| 64 | 1 WT | `-O3 -Otime` | 8656 | 4,750,250 | 74.222 | 134,729 | 76.681 | 1.198 | PASS |
| 96 | 2 WT | `-O3 -Otime` | 8656 | 4,750,300 | 49.482 | 202,092 | 115.021 | 1.198 | PASS |
| 120 | 3 WT | `-O3 -Otime` | 8656 | 4,750,350 | 39.586 | 252,612 | 143.775 | 1.198 | PASS |
| 150 | 4 WT | `-O3 -Otime` | 8656 | 4,750,400 | 31.669 | 315,762 | 179.717 | 1.198 | PASS |
| 64 | 1 WT | `-O3 -Ospace` | 8228 | 7,980,270 | 124.691 | 80,197 | 45.644 | 0.713 | PASS |
| 96 | 2 WT | `-O3 -Ospace` | 8228 | 7,980,326 | 83.128 | 120,295 | 68.466 | 0.713 | PASS |
| 120 | 3 WT | `-O3 -Ospace` | 8228 | 7,980,382 | 66.503 | 150,368 | 85.582 | 0.713 | PASS |
| 150 | 4 WT | `-O3 -Ospace` | 8228 | 7,980,439 | 53.202 | 187,959 | 106.977 | 0.713 | PASS |
| 64 | 1 WT | `-O0 -Ospace` | 9484 | 10,440,324 | 163.130 | 61,300 | 34.889 | 0.545 | PASS |
| 96 | 2 WT | `-O0 -Ospace` | 9484 | 10,440,392 | 108.754 | 91,950 | 52.333 | 0.545 | PASS |
| 120 | 3 WT | `-O0 -Ospace` | 9484 | 10,440,460 | 87.003 | 114,937 | 65.416 | 0.545 | PASS |
| 150 | 4 WT | `-O0 -Ospace` | 9484 | 10,440,528 | 69.603 | 143,670 | 81.770 | 0.545 | PASS |

### CoreMark v1.02（2K `MEM_STATIC`）

| Freq/MHz | Flash WT | Opt | Code/B | Iterations | Total time/s | CoreMark 1.0 | CoreMark/MHz | Validation (`0x18f2`) |
|---:|---|---|---:|---:|---:|---:|---:|---|
| 64 | 1 WT | `-O3 -Otime` | 16324 | 2000 | 15.322173 | 130.530 | 2.040 | PASS（2000 iter, 15.272506 s） |
| 96 | 2 WT | `-O3 -Otime` | 16324 | 3000 | 15.322174 | 195.795 | 2.040 | PASS（3000 iter, 15.272564 s） |
| 120 | 3 WT | `-O3 -Otime` | 16324 | 3000 | 12.257739 | 244.743 | 2.040 | PASS（3000 iter, 12.218052 s） |
| 150 | 4 WT | `-O3 -Otime` | 16324 | 4000 | 13.074923 | 305.929 | 2.040 | PASS（4000 iter, 13.032558 s） |
| 64 | 1 WT | `-O3 -Ospace` | 13868 | 1100 | 13.341355 | 82.450 | 1.288 | PASS（1100 iter, 13.330146 s） |
| 96 | 2 WT | `-O3 -Ospace` | 13868 | 2000 | 16.171358 | 123.675 | 1.288 | PASS（2000 iter, 16.157687 s） |
| 120 | 3 WT | `-O3 -Ospace` | 13868 | 2000 | 12.937086 | 154.594 | 1.288 | PASS（2000 iter, 12.926150 s） |
| 150 | 4 WT | `-O3 -Ospace` | 13868 | 3000 | 15.524503 | 193.243 | 1.288 | PASS（3000 iter, 15.511418 s） |
| 64 | 1 WT | `-O0 -Ospace` | 16380 | 1100 | 16.205413 | 67.879 | 1.061 | PASS（1100 iter, 16.179720 s） |
| 96 | 2 WT | `-O0 -Ospace` | 16380 | 2000 | 19.643320 | 101.816 | 1.061 | PASS（2000 iter, 19.612104 s） |
| 120 | 3 WT | `-O0 -Ospace` | 16380 | 2000 | 15.714957 | 127.267 | 1.061 | PASS（2000 iter, 15.690000 s） |
| 150 | 4 WT | `-O0 -Ospace` | 16380 | 2000 | 12.572206 | 159.081 | 1.061 | PASS（2000 iter, 12.552253 s） |
