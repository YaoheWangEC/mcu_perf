# dhrystone_ch32v203g6u6

CH32V203G6U6 的 Dhrystone 测试工程。工程内自带完整的 Dhrystone 2.1 源码，
不依赖跨 MCU 的公共测试目录。

## 测试条件

| 项目 | 数值 |
|---|---|
| MCU | CH32V203G6U6（RISC-V QingKe V4B） |
| 存储资源 | 32KB Flash / 10KB SRAM |
| 外部晶振 | HSE 8MHz |
| 系统时钟 | 144MHz（HSE × 18，`SYSCLK_FREQ_144MHz_HSE`） |
| 时钟配置 | HCLK = SYSCLK = 144MHz，PCLK1 = HCLK / 2 |
| 运行位置 | 代码和常量位于内部 Flash，数据位于内部 SRAM |
| 栈 | 2KB（`Link.ld` 中 `__stack_size = 2048`） |
| 编译器 | MounRiver Studio 2.4.0 自带 `riscv-none-embed-gcc` 8.2.0 |
| 架构参数 | `-march=rv32imacxw -mabi=ilp32 -msmall-data-limit=8 -msave-restore` |
| 优化选项（当前工程） | `-O3`（未启用 LTO；`-Os` 结果见测量记录） |
| C 库 | newlib-nano（`--specs=nano.specs --specs=nosys.specs`） |
| 基准 | Dhrystone C Version 2.1，`Number_Of_Runs = 1000` |
| 串口 | USART1_Tx（PA9），115200 波特率 |

Link map 占用情况：

- 当前 `-O3` 构建：`.text` 13,748 字节
- 已测 `-Os` 构建：`.text` 12,516 字节
- `.data`：152 字节
- `.bss`：6,048 字节
- `.stack`：2,048 字节
- `_end = 0x20001838`，栈起点为 `0x20002000`，留给 `malloc` 的堆空间约 1,992 字节

## 源码来源与修改说明

基准源码为 Reinhold P. Weicker 的 Dhrystone C Version 2.1（1988-05-25），
包含 `dhry.h`、`dhry_1.c`、`dhry_2.c`，本工程直接放在 `User/` 目录下。
参考来源：

- <https://www.netlib.org/benchmark/dhry-c>
- <https://github.com/Keith-S-Thompson/dhrystone/tree/master/v2.1>

为在 CH32V203G6U6 上运行及适配工具链，做了以下修改：

1. **SRAM 适配（影响结果可比性）**
   - `Arr_2_Glob` 及 `Arr_2_Dim` 由 `[50][50]` 改为 `[29][50]`。
   - 原因：原版仅 `int Arr_2_Glob[50][50]` 就占 10,000 字节，再加上 200 字节的
     `Arr_1_Glob`、堆上的 `Rec_Type`、其他全局变量和栈，无法放入本芯片的
     10KB SRAM。
   - 基准实际访问的元素为 `[8][7]`、`[8][8]`、`[8][9]`、`[28][8]`；
     最大行号 28、最大列号 9（行只用 0..28，列只用 0..9）。
     本次只缩减从未访问过的行，列维度和行跨度（50）保持不变。
   - 因此本工程结果应标注为 **Dhrystone 2.1（G6 SRAM 适配版，`Arr_2_Glob[29][50]`）**，
     不能宣称是未经修改的标准 Dhrystone 2.1。

2. **计时替换**
   - 删除主机端的 `times()` / `time()` / `clock()` 相关代码与头文件依赖。
   - 使用 CH32V203 内核自带的 64 位 SysTick 计数器作为计时源：
     `STK_CTLR.STCLK = 1`（HCLK，144MHz）、向上计数、自由运行。
   - 计时区间内关闭全局中断，计时前后各插入编译器内存屏障。
   - 计时区间只包含 Dhrystone 的主循环，不包含初始化、`printf` 和结果校验。

3. **入口与输出替换**
   - 原 `main()` 改为 `Dhrystone_Run(int Number_Of_Runs)`，由本工程的
     `User/main.c` 在初始化串口后调用。
   - 删除交互式 `scanf()`，固定 `Number_Of_Runs = 1000`。
   - 结果通过 USART1 输出；DMIPS、DMIPS/MHz 用整数定点数计算，不启用浮点打印。
   - 该工具链的 newlib-nano `printf` 不支持 `%llu`（64 位）格式说明符；
     在 1000 次运行的测试范围内各输出量均小于 2^32，因此统一使用 `%lu`
     输出。内部计时和分数计算仍保持 64 位。
   - 保留原版最终变量的检查逻辑，并增加 `Result: PASS/FAIL` 汇总。

4. **工具链适配**
   - 增加 ANSI 函数原型和显式返回类型，使 `-std=gnu99` 下无隐式函数声明。
   - 未修改 Dhrystone 主循环内的任何语句、调用顺序、下标或数据类型。

## 构建与烧录

- 使用 MounRiver Studio 2.4.0 打开本工程，执行构建；工程默认优化等级已设为
  `-O3`，生成的固件位于 `obj/dhrystone_ch32v203g6u6.hex`，与
  `obj/dhrystone_ch32v203g6u6.elf` 同目录。
- `obj/dhrystone_ch32v203g6u6_O3.hex` 是同一 `-O3` 固件的副本；已测的 `-Os`
  固件保留为 `obj/dhrystone_ch32v203g6u6_Os.hex`。两者内容不同，烧录前请注意
  文件名。
- 使用 WCH-Link 烧录相应 `.hex`。
- 将 USART1_Tx（PA9）接至串口工具，115200 8N1。
- 烧录后复位，程序运行一次 Dhrystone 后进入死循环。

## 预期串口输出格式

```text
SystemClk:144000000
ChipID:xxxxxxxx
Dhrystone Benchmark, Version 2.1 (Language: C)
MCU: CH32V203G6U6, SystemCoreClock: 144000000 Hz
Compiler: 8.2.0
Timer: SysTick 64-bit free-running, clock source HCLK
Arr_2_Glob: [29][50] (SRAM adaptation, original [50][50])

Program compiled without 'register' attribute

Execution starts, 1000 runs through Dhrystone
Execution ends

Final values of the variables used in the benchmark:
...
Result:              PASS

Elapsed Cycles:      ...
Time:                .... ms
Dhrystones per Second: ...
DMIPS:               ....
DMIPS/MHz:           ....
```

## 测量记录

记录条件：编译器 `riscv-none-embed-gcc` 8.2.0，`Number_Of_Runs = 1000`，
SysTick 时钟源 HCLK = CPU 主频，结果来自串口实测。多主频测试在临时工程副本中
切换 `SYSCLK_FREQ_*_HSE` 和优化等级，仓库默认仍为 144MHz、`-O3`。

| 日期 | Opt | Freq/MHz | Time/ms | Elapsed Cycles | Dhrystones/s | DMIPS | DMIPS/MHz | Result |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 2026-12-20 | `-O3` | 48 | 7.313 | 351,047 | 136,733 | 77.822 | 1.621 | PASS |
| 2026-12-20 | `-O3` | 72 | 4.875 | 351,047 | 205,100 | 116.733 | 1.621 | PASS |
| 2026-12-20 | `-O3` | 96 | 3.656 | 351,047 | 273,467 | 155.644 | 1.621 | PASS |
| 2026-12-20 | `-O3` | 120 | 2.925 | 351,047 | 341,834 | 194.555 | 1.621 | PASS |
| 2026-12-20 | `-O3` | 144 | 2.437 | 351,047 | 410,201 | 233.466 | 1.621 | PASS |
| 2026-12-20 | `-Os` | 48 | 14.291 | 686,012 | 69,969 | 39.823 | 0.829 | PASS |
| 2026-12-20 | `-Os` | 72 | 9.527 | 686,012 | 104,954 | 59.735 | 0.829 | PASS |
| 2026-12-20 | `-Os` | 96 | 7.145 | 686,012 | 139,939 | 79.646 | 0.829 | PASS |
| 2026-12-20 | `-Os` | 120 | 5.716 | 686,012 | 174,924 | 99.558 | 0.829 | PASS |
| 2026-12-20 | `-Os` | 144 | 4.763 | 686,012 | 209,908 | 119.470 | 0.829 | PASS |
| 2026-12-20 | `-O0` | 48 | 20.187 | 969,021 | 49,534 | 28.192 | 0.587 | PASS |
| 2026-12-20 | `-O0` | 72 | 13.458 | 969,021 | 74,301 | 42.289 | 0.587 | PASS |
| 2026-12-20 | `-O0` | 96 | 10.093 | 969,021 | 99,069 | 56.385 | 0.587 | PASS |
| 2026-12-20 | `-O0` | 120 | 8.075 | 969,021 | 123,836 | 70.481 | 0.587 | PASS |
| 2026-12-20 | `-O0` | 144 | 6.729 | 969,021 | 148,603 | 84.578 | 0.587 | PASS |

每个档位均为单次上电、1000 次运行；同一优化等级下除主频外测试条件相同。
当前工程默认优化等级为 `-O3`，默认主频为 144MHz。

备注：

- 本表所有结果对应 `Arr_2_Glob[29][50]` 的 SRAM 适配版（原版为 `[50][50]`），
  属于 G6 专用适配，不能称为未经修改的标准 Dhrystone 2.1 结果。
- `Time/ms` 是固件按微秒截断后输出的小数；用 `Elapsed Cycles / 主频` 可复核。
  同一优化等级下各主频的 `Elapsed Cycles` 相同：`-O3` 351,047、
  `-Os` 686,012、`-O0` 969,021 周期。
- 同一份日志中 `%llu` 不可用导致的无标签行已在后续构建中修复为 `%lu`。
- 当前 `-O3` 构建中，GCC 对同一编译单元内的 `Proc_2`、`Proc_3`、`Proc_4`、
  `Proc_5` 进行了内联；`-Os` 和 `-O0` 构建未观察到该内联。这与上游 Dhrystone
  ground rules 中的 “No procedure merging” 不完全一致。本表数值是当前工程
  与上述选项下的实测记录，未另行测量 `-O3 -fno-inline`。
- 主频约束：使用 USB 功能时 CPU 必须为 48/96/144MHz；FLASH 相关操作建议
  系统主频不大于 120MHz，高于 120MHz 时需按 RM 对 FLASH 访问时钟做处理。
  本基准只从 Flash 取指运行，不做编程/擦除。
