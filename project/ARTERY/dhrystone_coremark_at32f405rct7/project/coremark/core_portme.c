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
 * AT32F405RCT7-7 CoreMark 1.0 port (EEMBC CoreMark source v1.02).
 *
 * Port-specific changes:
 * - Timing uses the 32-bit TMR2 up-counter configured for 0xFFFFFFFF period
 *   and prescaled to 1 MHz (derived dynamically from crm_clocks_freq_get()).
 * - USART1 is initialized by main.c (wk_usart1_init()) for 115200-baud output.
 * - The benchmark runs with global interrupts disabled; interrupts are
 *   re-enabled in portable_fini() and control returns to main.c.
 * - When BENCHMARK_USE_DHRYSTONE == 1, coremark_main() is unreferenced and
 *   removed by the linker (--split_sections).
 * - The EEMBC CoreMark algorithm files are not modified.
 */

#include "coremark.h"
#include "core_portme.h"
#include "at32f402_405.h"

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

static ee_u32 coremark_tmr2_ticks_per_sec = 1000000U;

#define EE_TICKS_PER_SEC           (coremark_tmr2_ticks_per_sec)
#define GETMYTIME(_t)              (*_t = barebones_clock())
#define MYTIMEDIFF(fin, ini)       ((fin) - (ini))
#define SAMPLE_TIME_IMPLEMENTATION 1

/**
 * @brief  Configure 32-bit TMR2 for ~1 MHz free-running timing up to 0xFFFFFFFF.
 * @return Actual TMR2 counter clock frequency in Hz.
 */
static ee_u32
coremark_tmr2_configure(void)
{
    crm_clocks_freq_type clocks;
    uint32_t             tmr2_clk_hz;
    uint32_t             div;

    crm_clocks_freq_get(&clocks);
    tmr2_clk_hz = (clocks.ahb_freq == clocks.apb1_freq)
                      ? clocks.apb1_freq
                      : (clocks.apb1_freq * 2U);

    div = (tmr2_clk_hz >= 1000000U) ? ((tmr2_clk_hz / 1000000U) - 1U) : 0U;
    if (div > 0xFFFFU)
    {
        div = 0xFFFFU;
    }

    crm_periph_clock_enable(CRM_TMR2_PERIPH_CLOCK, TRUE);
    tmr_counter_enable(TMR2, FALSE);
    tmr_32_bit_function_enable(TMR2, TRUE);
    tmr_cnt_dir_set(TMR2, TMR_COUNT_UP);
    tmr_clock_source_div_set(TMR2, TMR_CLOCK_DIV1);
    tmr_period_buffer_enable(TMR2, FALSE);
    tmr_base_init(TMR2, 0xFFFFFFFFU, div);
    tmr_flag_clear(TMR2, TMR_OVF_FLAG);
    tmr_counter_value_set(TMR2, 0U);

    return tmr2_clk_hz / (div + 1U);
}

CORETIMETYPE
barebones_clock(void)
{
    return (CORETIMETYPE)tmr_counter_value_get(TMR2);
}

static CORETIMETYPE start_time_val, stop_time_val;

void
start_time(void)
{
    tmr_counter_enable(TMR2, FALSE);
    tmr_counter_value_set(TMR2, 0U);
    tmr_flag_clear(TMR2, TMR_OVF_FLAG);
    __COMPILER_BARRIER();
    tmr_counter_enable(TMR2, TRUE);
    GETMYTIME(&start_time_val);
    __COMPILER_BARRIER();
}

void
stop_time(void)
{
    __COMPILER_BARRIER();
    GETMYTIME(&stop_time_val);
    tmr_counter_enable(TMR2, FALSE);
    __COMPILER_BARRIER();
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

    system_core_clock_update();
    coremark_tmr2_ticks_per_sec = coremark_tmr2_configure();

    ee_printf("\r\n");
    ee_printf("CoreMark port: AT32F405RCT7-7, EEMBC CoreMark v1.02\r\n");
    ee_printf("SystemCoreClock: %lu Hz\r\n", (unsigned long)SystemCoreClock);
    ee_printf("DeviceID: 0x%08lx\r\n", (unsigned long)debug_device_id_get());
    ee_printf("Memory: MEM_STATIC, 2000-byte performance/validation data\r\n");
    ee_printf("Timer: TMR2 32-bit up-counting (%lu Hz), global interrupts disabled\r\n",
              (unsigned long)coremark_tmr2_ticks_per_sec);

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
    __enable_irq();
    p->portable_id = 0;
}
