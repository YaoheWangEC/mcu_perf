# coremark_ch32v203g6u6

CH32V203G6U6 的 CoreMark 测试工程。工程内自带官方 EEMBC CoreMark v1.02 源码，
不依赖跨 MCU 的公共测试源码目录。

## 测试条件

| 项目 | 数值 |
|---|---|
| MCU | CH32V203G6U6（RISC-V QingKe V4B，无 FPU） |
| 存储资源 | 32KB Flash / 10KB SRAM |
| 外部晶振 | HSE 8MHz |
| 系统时钟 | 144MHz（HSE × 18） |
| 编译工具链 | MounRiver Studio 2.4.0 自带 `riscv-none-embed-gcc` 8.2.0 |
| 编译选项 | `-O3`，`-std=gnu99`，newlib-nano |
| 运行位置 | 代码和常量位于内部 Flash，数据位于内部 SRAM |
| 串口 | USART1_Tx（PA9），115200 8N1 |
| 栈大小 | 4096 字节（`Link.ld` 中 `__stack_size = 4096`） |
| CoreMark 版本 | EEMBC CoreMark v1.02（Apache 2.0） |

编译选项（所有源文件统一使用）：

```text
-march=rv32imacxw -mabi=ilp32 -msmall-data-limit=8 -msave-restore
-O3 -fsigned-char -ffunction-sections -fdata-sections -fno-common -std=gnu99
```

链接选项：

```text
-nostartfiles -Wl,--gc-sections --specs=nano.specs --specs=nosys.specs -lm
```

没有使用 `-u _printf_float`，也没有调用 newlib 的浮点 `printf`。CoreMark 的
`%f` 输出由官方 barebones 端口自带的 `ee_printf()` 完成，底层只通过
`uart_send_char()` 发送 USART1 字节。`HAS_FLOAT=1` 仅用于计时和分数计算的
`double` 运算，RISC-V 会使用软件浮点；CoreMark 主循环本身是整数运算。

## 源码来源与修改说明

算法源码来自 EEMBC CoreMark v1.02：

- <https://github.com/eembc/coremark/tree/v1.02>

`User/coremark/` 中的以下文件保持官方原样，并已用官方 `coremark.md5` 核对：

- `coremark.h`
- `core_main.c`
- `core_list_join.c`
- `core_matrix.c`
- `core_state.c`
- `core_util.c`

移植相关文件和本工程修改如下：

1. `core_portme.h`：在官方 v1.02 barebones 配置基础上
   - `HAS_STDIO=0`、`HAS_PRINTF=0`，改由 `ee_printf()` 输出；
   - `MEM_METHOD=MEM_STATIC`、`MEM_LOCATION="STATIC"`；
   - `MAIN_HAS_NOARGC=1`，入口为 `main(void)`；
   - `ITERATIONS=0`，使用 CoreMark 自动迭代次数选择；
   - `FLAGS_STR` 记录本工程实际使用的核心编译选项。
2. `core_portme.c`：
   - 计时使用 CH32V203 的 64 位 SysTick，时钟源为 **HCLK/8**；144MHz 下计数
     频率为 18MHz，读取低 32 位，覆盖范围约 238 秒；
   - `portable_init()` 初始化 USART1，并关闭全局中断；SysTick 不使用中断；
   - `portable_fini()` 进入死循环。原因是 WCH 启动代码通过 `mret` 跳转到
     `main`，没有为 `main` 设置返回地址，因此 `main` 不能返回；
   - seed 定义、标准计时接口和 `EE_TICKS_PER_SEC` 均按 CoreMark 移植规则实现。
3. `ee_printf.c`：使用官方 barebones 版本，只改动
   - 增加 `debug.h`；
   - 实现 `uart_send_char()`，直接检查 USART1 发送完成标志并输出字节；
   - 将 `\n` 自动转换为 `\r\n`。
4. `cvt.c`：官方 barebones 原文件，用于 `ee_printf` 的浮点格式化。
5. `Debug/debug.c`：保持 WCH 原样，未修改。
6. `Ld/Link.ld`：仅将栈大小从 2048 字节增大到 4096 字节，给 CoreMark barebones
   `ee_printf()` 的 1024 字节输出缓冲留出余量。
7. 工程配置：`.project`、`.cproject`、`.launch`、`.template` 已改为
   `coremark_ch32v203g6u6`；`.cproject` 增加 `User/coremark` 头文件路径和 `-lm`。

CoreMark 源码和许可证位于：

- `User/coremark/LICENSE.md`
- `User/coremark/README.md`
- `User/coremark/coremark.md5`

## 运行模式

CoreMark 官方运行规则要求使用 seeds `0,0,0x66` 的 2K performance run，
以及 seeds `0x3415,0x3415,0x66` 的 2K validation run，二者都必须校验通过；
同时单次计时运行至少持续 10 秒。

- **默认构建（performance）**：`TOTAL_DATA_SIZE=2000`，
  `PERFORMANCE_RUN` 自动选择，seeds 为 `0,0,0x66`。
  最终输出中会出现 `CoreMark 1.0 : ...` 和 `Correct operation validated.`。
- **validation 构建**：在编译宏中定义 `VALIDATION_RUN=1`，并且不要同时定义
  `PERFORMANCE_RUN`。seeds 会变为 `0x3415,0x3415,0x66`。该版本用于确认
  所有算法 CRC 正确，不一定输出 `CoreMark 1.0` 行。

`ITERATIONS=0` 时 CoreMark 会先试跑并自动选择迭代次数，目标运行时间在 10 秒
以上，因此上电后需要等待一段时间才会打印结果，不是程序挂死。

## 构建与烧录

- 用 MounRiver Studio 2.4.0 打开本工程，默认即 performance 模式；
  编译生成 `obj/coremark_ch32v203g6u6.hex`。
- 做 validation 测试时，在项目属性的 C 编译器 Defined symbols 中加入
  `VALIDATION_RUN=1`，重新编译；结束后删除该符号。
- 注意：MounRiver Studio 的“编译并下载”默认使用工程当前的 performance
  构建结果。要测试预生成的 validation 固件，需要用烧录工具明确选择
  `obj/coremark_ch32v203g6u6_validation.hex`，或者在工程中临时加入
  `VALIDATION_RUN=1` 后重新编译下载。
- 已预先生成的固件：
  - performance：`obj/coremark_ch32v203g6u6.hex`
  - validation：`obj/coremark_ch32v203g6u6_validation.hex`
- 使用 WCH-Link 烧录相应 hex，USART1_Tx（PA9）接 115200 8N1 串口工具。

## 当前 Flash / SRAM 占用

按当前 performance 构建（`-O3`）：

| 区域 | 字节 | 说明 |
|---|---:|---|
| `.text` | 25,868 | 含 `.init`、`.vector` |
| `.data` | 48 | 同时计入 Flash 和 SRAM |
| `.bss` | 2,032 | 不含栈；含 `static_memblk[2000]` |
| `.stack` | 4,096 | 链接脚本预留 |

- Flash 实际占用：25,868 + 48 = 25,916 字节，占 32 KiB 的约 **79.1%**，
  剩余 6,852 字节。
- SRAM 实际占用：48 + 2,032 + 4,096 = 6,176 字节，占 10 KiB 的约
  **60.3%**，剩余 4,064 字节。
- `_end = 0x20000820`，栈起点为 `0x20001800`。
- validation 构建的 `.data` 为 56 字节、`.bss`（不含栈）为 2,024 字节，
  总 SRAM 占用仍为 6,176 字节，Flash 占用约 25,924 字节。
- `-Os` performance：`.text` 19,648 字节、`.data` 48 字节、`.bss`（不含栈）
  2,032 字节、`.stack` 4,096 字节；Flash 占用 19,696 字节（约 60.1%），
  SRAM 占用 6,176 字节。
- `-Os` validation：`.data` 56 字节、`.bss`（不含栈）2,024 字节；
  Flash 占用约 19,704 字节，SRAM 占用 6,176 字节。

## 串口输出格式

```text
CoreMark port: CH32V203G6U6, EEMBC CoreMark v1.02
SystemCoreClock: 144000000 Hz
ChipID: 20360500
Memory: MEM_STATIC, 2000-byte performance/validation data
Timer: SysTick HCLK/8, global interrupts disabled

2K performance run parameters for coremark.
CoreMark Size    : 666
Total ticks      : ...
Total time (secs): ...
Iterations/Sec   : ...
Iterations       : ...
Compiler version : GCC8.2.0
Compiler flags   : -O3 ... -std=gnu99
Memory location  : STATIC
seedcrc          : 0xe9f5
[0]crclist       : ...
[0]crcmatrix     : ...
[0]crcstate      : ...
[0]crcfinal      : ...
Correct operation validated. See README.md for run and reporting rules.
CoreMark 1.0 : ... / GCC8.2.0 -O3 ...
```

`CoreMark Size` 显示 666 是正常的：`TOTAL_DATA_SIZE=2000` 字节由 list、matrix、
state 三个算法共享，输出的是每个算法分到的 666 字节；`seedcrc=0xe9f5` 对应
官方 2K performance run 参数。

CoreMark/MHz 由结果计算：

```text
CoreMark/MHz = CoreMark 1.0 score / 144
```

## 测量记录

### Performance run（2026-12-20）

条件：CoreMark v1.02，`TOTAL_DATA_SIZE=2000`（2K performance run），
seeds `0,0,0x66`，`-O3`，`MEM_STATIC`，HCLK/8 SysTick，144MHz。

| 项目 | 实测 |
|---|---:|
| Iterations | 6000 |
| Total ticks | 291,242,491 |
| Total time | 16.180138 s |
| Iterations/Sec（CoreMark 1.0） | 370.825011 |
| CoreMark/MHz | 2.575 |
| seedcrc | 0xe9f5 |
| CRCs | list=0xe714, matrix=0x1fd7, state=0x8e3a, final=0xa14c |
| Result | Correct operation validated |

计算复核：`291,242,491 / 18,000,000 = 16.180138 s`，
`6000 / 16.180138 = 370.825011`，`370.825011 / 144 = 2.575`。

### Validation run（2026-12-20）

条件：CoreMark v1.02，`TOTAL_DATA_SIZE=2000`（2K validation run），
seeds `0x3415,0x3415,0x66`，`-O3`，`MEM_STATIC`，HCLK/8 SysTick，144MHz。

| 项目 | 实测 |
|---|---:|
| Iterations | 6000 |
| Total ticks | 292,944,439 |
| Total time | 16.274691 s |
| Iterations/Sec | 368.670593 |
| seedcrc | 0x18f2 |
| CRCs | list=0xe3c1, matrix=0x0747, state=0x8d84, final=0x18e1 |
| Result | Correct operation validated |

计算复核：`292,944,439 / 18,000,000 = 16.274691 s`，
`6000 / 16.274691 = 368.670593`。

官方运行规则要求的 2K performance run 和 2K validation run 均已通过；
用于报告和结果表的 CoreMark 分数取 performance run，即 **370.825011**
（CoreMark/MHz **2.575**）。

### Performance run（-Os，2026-12-20）

条件同上，仅编译优化等级为 `-Os`。

| 项目 | 实测 |
|---|---:|
| Iterations | 3000 |
| Total ticks | 225,381,170 |
| Total time | 12.521176 s |
| Iterations/Sec（CoreMark 1.0） | 239.594106 |
| CoreMark/MHz | 1.664 |
| seedcrc | 0xe9f5 |
| CRCs | list=0xe714, matrix=0x1fd7, state=0x8e3a, final=0xcc42 |
| Result | Correct operation validated |

计算复核：`225,381,170 / 18,000,000 = 12.521176 s`，
`3000 / 12.521176 = 239.594106`，`239.594106 / 144 = 1.664`。

### Validation run（-Os，2026-12-20）

条件同上，编译优化等级为 `-Os`，seeds 为 `0x3415,0x3415,0x66`。

| 项目 | 实测 |
|---|---:|
| Iterations | 3000 |
| Total ticks | 224,686,836 |
| Total time | 12.482602 s |
| Iterations/Sec | 240.334507 |
| seedcrc | 0x18f2 |
| CRCs | list=0xe3c1, matrix=0x0747, state=0x8d84, final=0x2717 |
| Result | Correct operation validated |

计算复核：`224,686,836 / 18,000,000 = 12.482602 s`，
`3000 / 12.482602 = 240.334507`。

以上为 144MHz 的详细记录。`-O3` 和 `-Os` 的 performance/validation
共四组均已通过官方校验；结果表报告各自的 performance 分数：

- `-O3`：CoreMark **370.825011**，CoreMark/MHz **2.575**
- `-Os`：CoreMark **239.594106**，CoreMark/MHz **1.664**

### 多主频汇总（2026-12-20）

条件：CoreMark v1.02，`TOTAL_DATA_SIZE=2000`（2K performance run），
seeds `0,0,0x66`，`MEM_STATIC`；各主频的 SysTick 均为 HCLK/8。
多主频测试在临时工程副本中切换 `SYSCLK_FREQ_*_HSE` 和优化等级，
仓库默认仍为 144MHz、`-O3`。`-Os`/`-O0` 构建时临时同步修改了
`core_portme.h` 的 `FLAGS_STR`，使串口报告的 Compiler flags 与实际一致。

| Freq/MHz | Opt | Iterations | Total time/s | CoreMark | CoreMark/MHz |
|---:|---|---:|---:|---:|---:|
| 48 | `-O3` | 2000 | 16.180140 | 123.608 | 2.575 |
| 72 | `-O3` | 3000 | 16.180142 | 185.412 | 2.575 |
| 96 | `-O3` | 3000 | 12.135107 | 247.217 | 2.575 |
| 120 | `-O3` | 4000 | 12.944112 | 309.021 | 2.575 |
| 144 | `-O3` | 6000 | 16.180138 | 370.825 | 2.575 |
| 48 | `-Os` | 1100 | 13.773272 | 79.865 | 1.664 |
| 72 | `-Os` | 2000 | 16.694900 | 119.797 | 1.664 |
| 96 | `-Os` | 2000 | 12.521175 | 159.729 | 1.664 |
| 120 | `-Os` | 3000 | 15.025411 | 199.662 | 1.664 |
| 144 | `-Os` | 3000 | 12.521176 | 239.594 | 1.664 |
| 48 | `-O0` | 400 | 14.076024 | 28.417 | 0.592 |
| 72 | `-O0` | 600 | 14.075990 | 42.626 | 0.592 |
| 96 | `-O0` | 1100 | 19.354439 | 56.835 | 0.592 |
| 120 | `-O0` | 1100 | 15.483552 | 71.043 | 0.592 |
| 144 | `-O0` | 1100 | 12.902960 | 85.252 | 0.592 |

48/72/96/120/144MHz × O3/Os/O0 共 15 组 2K validation run
（seeds `0x3415,0x3415,0x66`）全部通过，`seedcrc = 0x18f2`，
均输出 `Correct operation validated`。

`-O0` performance 构建的 `.text` 为 31,964 字节、`.data` 为 160 字节，
32KB Flash 余量约 644 字节；可以编译运行，但余量很小。

主频约束：使用 USB 功能时 CPU 必须为 48/96/144MHz；FLASH 相关操作建议
系统主频不大于 120MHz，高于 120MHz 时需按 RM 对 FLASH 访问时钟做处理。
CoreMark 只从 Flash 取指运行，不做编程/擦除。
