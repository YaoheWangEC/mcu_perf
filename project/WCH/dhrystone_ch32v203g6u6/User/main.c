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
 * Dhrystone benchmark for CH32V203G6U6.
 * USART1_Tx(PA9) is used as the 115200-baud debug output port.
 */

#include "debug.h"
#include "dhry.h"

/* Global typedef */

/* Global define */
#define DHRYSTONE_RUNS  1000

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
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_1);
    SystemCoreClockUpdate();
    Delay_Init();
    USART_Printf_Init(115200);
    printf("SystemClk:%lu\r\n", (unsigned long) SystemCoreClock);
    printf("ChipID:%08x\r\n", (unsigned int) DBGMCU_GetCHIPID());

    Dhrystone_Run(DHRYSTONE_RUNS);

    while(1)
    {
    }
}
