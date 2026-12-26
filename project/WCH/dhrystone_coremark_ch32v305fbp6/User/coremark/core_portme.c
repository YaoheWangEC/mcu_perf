/*
Copyright 2018 Embedded Microprocessor Benchmark Consortium (EEMBC)

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.

Original Author: Shay Gal-on
*/

/*
 * CH32V305FBP6 CoreMark 1.0 port (EEMBC CoreMark source v1.02).
 *
 * Port-specific changes:
 * - Timing uses the CH32V203 64-bit SysTick counter with clock source HCLK/8.
 *   Only the low 32 bits are read; at 144 MHz this gives an 18 MHz tick and
 *   a 32-bit range of about 238 seconds.
 * - USART3 (PB10) is initialized for 115200-baud printf output.
 * - The benchmark runs with global interrupts disabled (no interrupt is used
 *   by the timer or UART polling).
 * - portable_fini() never returns because the WCH startup code enters main()
 *   with mret and does not provide a return address for main().
 *
 * The EEMBC CoreMark algorithm files are not modified.
 */

#include "coremark.h"
#include "core_portme.h"
#include "debug.h"

#if VALIDATION_RUN
volatile ee_s32 seed1_volatile = 0x3415;
volatile ee_s32 seed2_volatile = 0x3415;
volatile ee_s32 seed3_volatile = 0x66;
#endif
#if PERFORMANCE_RUN
volatile ee_s32 seed1_volatile = 0x0;
volatile ee_s32 seed2_volatile = 0x0;
volatile ee_s32 seed3_volatile = 0x66;
#endif
#if PROFILE_RUN
volatile ee_s32 seed1_volatile = 0x8;
volatile ee_s32 seed2_volatile = 0x8;
volatile ee_s32 seed3_volatile = 0x8;
#endif
volatile ee_s32 seed4_volatile = ITERATIONS;
volatile ee_s32 seed5_volatile = 0;

/* CH32V20x SysTick control bit used by this port. */
#define COREMARK_STK_STE   (1U << 0)

/*
 * SysTick clock source is HCLK/8 (STCLK = 0). At HCLK = 144 MHz this is
 * 18 MHz. The 32-bit read range is comfortable for CoreMark's automatic
 * 10-100 second iteration selection.
 */
#define COREMARK_TIMER_DIV        8U
#define CLOCKS_PER_SEC            (SystemCoreClock / COREMARK_TIMER_DIV)
#define TIMER_RES_DIVIDER         1
#define EE_TICKS_PER_SEC          (CLOCKS_PER_SEC / TIMER_RES_DIVIDER)
#define GETMYTIME(_t)             (*_t = barebones_clock())
#define MYTIMEDIFF(fin, ini)      ((fin) - (ini))
#define SAMPLE_TIME_IMPLEMENTATION 1

CORETIMETYPE
barebones_clock(void)
{
    return (CORETIMETYPE)(SysTick->CNT & 0xFFFFFFFFULL);
}

static CORETIMETYPE start_time_val, stop_time_val;

void
start_time(void)
{
    SysTick->CTLR = 0U;
    SysTick->SR = 0U;
    SysTick->CNT = 0ULL;
    SysTick->CMP = 0xFFFFFFFFFFFFFFFFULL;
    /* STCLK = 0 selects HCLK/8, up-count, no interrupt. */
    SysTick->CTLR = COREMARK_STK_STE;
    GETMYTIME(&start_time_val);
}

void
stop_time(void)
{
    SysTick->CTLR = 0U;
    GETMYTIME(&stop_time_val);
}

CORE_TICKS
get_time(void)
{
    CORE_TICKS elapsed
        = (CORE_TICKS)(MYTIMEDIFF(stop_time_val, start_time_val));
    return elapsed;
}

secs_ret
time_in_secs(CORE_TICKS ticks)
{
    secs_ret retval = ((secs_ret)ticks) / (secs_ret)EE_TICKS_PER_SEC;
    return retval;
}

ee_u32 default_num_contexts = 1;

void
portable_init(core_portable *p, int *argc, char *argv[])
{
    (void)argc;
    (void)argv;

    SystemCoreClockUpdate();
    Delay_Init();
    USART_Printf_Init(115200);

    ee_printf("\r\n");
    ee_printf("CoreMark port: CH32V305FBP6, EEMBC CoreMark v1.02\r\n");
    ee_printf("SystemCoreClock: %lu Hz\r\n", (unsigned long)SystemCoreClock);
    ee_printf("ChipID: %08x\r\n", (unsigned int)DBGMCU_GetCHIPID());
    ee_printf("Memory: MEM_STATIC, 2000-byte performance/validation data\r\n");
    ee_printf("Timer: SysTick HCLK/8, global interrupts disabled\r\n");

    if (sizeof(ee_ptr_int) < sizeof(ee_u8 *))
    {
        ee_printf(
            "ERROR! Please define ee_ptr_int to a type that holds a "
            "pointer!\n");
    }
    if (sizeof(ee_u32) != 4)
    {
        ee_printf("ERROR! Please define ee_u32 to a 32b unsigned type!\n");
    }
    p->portable_id = 1;

    /* No interrupt source is used by the benchmark. */
    __disable_irq();
}

void
portable_fini(core_portable *p)
{
    p->portable_id = 0;

    /*
     * The WCH startup jumps to main() through mret without setting a return
     * address, so main() must not return.
     */
    while (1)
    {
    }
}
