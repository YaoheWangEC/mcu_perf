/********************************** (C) COPYRIGHT *******************************
* File Name          : main.c
* Author             : WCH
* Version            : V1.0.0
* Date               : 2021/06/06
* Description        : Main program body.
*********************************************************************************
* Copyright (c) 2021 Nanjing Qinheng Microelectronics Co., Ltd.
* Attention: This software (modified or not) and binary are used for 
* microcontroller manufactured by Nanjing Qinheng Microelectronics.
*******************************************************************************/

/*
 *@Note
 * CH32V305FBP6 Dhrystone 2.1 / CoreMark v1.02 benchmark.
 * Switch benchmark mode in User/benchmark_config.h.
 * USART3_Tx(PB10) is used as the 115200-baud debug output port.
 */

#include "debug.h"
#include "benchmark_config.h"
#if BENCHMARK_USE_DHRYSTONE
#include "dhry.h"
#endif
#if BENCHMARK_USE_COREMARK
#include "core_portme.h"
#endif


/* Global typedef */

/* Global define */

/* Global Variable */


/*********************************************************************
 * @fn      main
 *
 * @brief   Main program.
 *
 * @return  none
 */
int main(void)
{
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2);
    SystemCoreClockUpdate();
    Delay_Init();
    USART_Printf_Init(115200);
#if BENCHMARK_USE_DHRYSTONE
    printf("SystemClk:%lu\r\n", (unsigned long)SystemCoreClock);
    printf("ChipID:%08x\r\n", (unsigned int)DBGMCU_GetCHIPID());
    Dhrystone_Run(DHRYSTONE_RUNS);
#elif BENCHMARK_USE_COREMARK
    (void)coremark_main();
#endif

    while(1)
    {

    }
}

