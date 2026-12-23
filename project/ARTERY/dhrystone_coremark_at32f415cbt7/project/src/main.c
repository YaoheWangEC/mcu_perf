/* add user code begin Header */
/**
  **************************************************************************
  * @file     main.c
  * @brief    main program for AT32F415CBT7 Dhrystone / CoreMark benchmark
  **************************************************************************
  * [Benchmark Switch Guide]
  *   Open project/inc/benchmark_config.h to switch benchmarks at compile time:
  *     1. BENCHMARK_USE_DHRYSTONE (1/0) vs BENCHMARK_USE_COREMARK (0/1)
  *        - Mutually exclusive: set exactly one to 1 and the other to 0.
  *     2. BENCHMARK_COREMARK_VALIDATION (only when BENCHMARK_USE_COREMARK == 1)
  *        - 0: 2K performance run (seeds 0, 0, 0x66)
  *        - 1: 2K validation  run (seeds 0x3415, 0x3415, 0x66)
  *     3. DHRYSTONE_RUNS (default 10000)
  **************************************************************************
  */
/* add user code end Header */

/* Includes ------------------------------------------------------------------*/
#include "at32f415_wk_config.h"
#include "wk_debug.h"
#include "wk_tmr.h"
#include "wk_usart.h"
#include "wk_system.h"

/* private includes ----------------------------------------------------------*/
/* add user code begin private includes */
#include "benchmark_config.h"
#if BENCHMARK_USE_DHRYSTONE
#include "dhry.h"
#endif
#if BENCHMARK_USE_COREMARK
#include "core_portme.h"
#endif
/* add user code end private includes */

/* private typedef -----------------------------------------------------------*/
/* add user code begin private typedef */

/* add user code end private typedef */

/* private define ------------------------------------------------------------*/
/* add user code begin private define */

/* add user code end private define */

/* private macro -------------------------------------------------------------*/
/* add user code begin private macro */

/* add user code end private macro */

/* private variables ---------------------------------------------------------*/
/* add user code begin private variables */

/* add user code end private variables */

/* private function prototypes --------------------------------------------*/
/* add user code begin function prototypes */

/* add user code end function prototypes */

/* private user code ---------------------------------------------------------*/
/* add user code begin 0 */

/* add user code end 0 */

/**
  * @brief main function.
  * @param  none
  * @retval none
  */
int main(void)
{
  /* add user code begin 1 */

  /* add user code end 1 */

  /* system clock config. */
  wk_system_clock_config();

  /* config periph clock. */
  wk_periph_clock_config();

  /* init debug function. */
  wk_debug_config();

  /* nvic config. */
  wk_nvic_config();

  /* timebase config for
     void wk_delay_us(uint32_t delay);
     void wk_delay_ms(uint32_t delay); */
  wk_timebase_init();

  /* init usart1 function. */
  wk_usart1_init();

  /* init tmr2 function. */
  wk_tmr2_init();

  /* add user code begin 2 */
  /* Benchmark mode is selected in project/inc/benchmark_config.h */
#if BENCHMARK_USE_DHRYSTONE
  Dhrystone_Run(DHRYSTONE_RUNS);
#elif BENCHMARK_USE_COREMARK
  (void)coremark_main();
#endif
  /* add user code end 2 */

  while(1)
  {
    /* add user code begin 3 */

    /* add user code end 3 */
  }
}

  /* add user code begin 4 */

  /* add user code end 4 */
