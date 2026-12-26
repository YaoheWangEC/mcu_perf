/********************************** (C) COPYRIGHT *******************************
 * File Name          : main.c
 * Description        : Dhrystone 2.1 (SRAM adaptation [29][50]) entry for
 *                      CH32V006F8U6.
 *******************************************************************************/

#include "debug.h"
#include "dhrystone/dhry.h"

#ifndef DHRYSTONE_RUNS
#define DHRYSTONE_RUNS  10000
#endif

/*********************************************************************
 * @fn      main
 *
 * @brief   Initialize system clock, debug UART and run Dhrystone once.
 *
 * @return  none
 */
int main(void)
{
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_1);
    SystemCoreClockUpdate();
    Delay_Init();
#if (SDI_PRINT == SDI_PR_OPEN)
    SDI_Printf_Enable();
#else
    USART_Printf_Init(115200);
#endif
    printf("SystemClk:%lu\r\n", (unsigned long)SystemCoreClock);
    printf("ChipID:%08lx\r\n", (unsigned long)DBGMCU_GetCHIPID());

    Dhrystone_Run(DHRYSTONE_RUNS);

    while(1)
    {
    }
}
