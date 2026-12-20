/*
 ****************************************************************************
 *
 *                   "DHRYSTONE" Benchmark Program
 *                   -----------------------------
 *                                                                            
 *  Version:    C, Version 2.1
 *                                                                            
 *  File:       dhry_1.c (part 2 of 3)
 *
 *  Date:       May 25, 1988
 *
 *  MCU port notes (CH32V203G6U6):
 *  - The benchmark loop is the original Dhrystone 2.1 code.
 *  - The host main() is replaced by Dhrystone_Run(), which is called from
 *    main.c after the UART has been initialized.
 *  - Timing uses the CH32V203 64-bit SysTick counter clocked by HCLK.
 *  - Arr_2_Glob is reduced to [29][50] to fit the 10KB SRAM (see dhry.h).
 *
 *  Author:     Reinhold P. Weicker
 *
 ****************************************************************************
 */

#include "dhry.h"
#include "debug.h"
#include <stdint.h>

/* Global Variables: */

Rec_Pointer     Ptr_Glob,
                Next_Ptr_Glob;
int             Int_Glob;
Boolean         Bool_Glob;
char            Ch_1_Glob,
                Ch_2_Glob;
int             Arr_1_Glob [50];
int             Arr_2_Glob [29] [50];

#ifndef REG
        Boolean Reg = false;
#define REG
        /* REG becomes defined as empty */
        /* i.e. no register variables   */
#else
        Boolean Reg = true;
#endif

/* CH32V203 SysTick control register bits used by the MCU timing code. */
#define DHRYSTONE_STK_STE   (1U << 0)  /* Counter enable. */
#define DHRYSTONE_STK_STCLK (1U << 2)  /* 1: HCLK, 0: HCLK/8. */

/*********************************************************************
 * @fn      Dhrystone_TimerStart
 *
 * @brief   Start the 64-bit SysTick counter in free-running up-count mode
 *          at HCLK. Interrupts are not enabled for this counter.
 *
 * @return  none
 */
static void Dhrystone_TimerStart(void)
{
    SysTick->CTLR = 0U;
    SysTick->SR = 0U;
    SysTick->CNT = 0ULL;
    SysTick->CMP = 0xFFFFFFFFFFFFFFFFULL;
    SysTick->CTLR = DHRYSTONE_STK_STCLK | DHRYSTONE_STK_STE;
}


void Dhrystone_Run(int Number_Of_Runs)
/**************************************/

  /* benchmark program, corresponds to procedures   */
  /* Main and Proc_0 in the Ada version             */
{
        One_Fifty       Int_1_Loc;
  REG   One_Fifty       Int_2_Loc;
        One_Fifty       Int_3_Loc;
  REG   char            Ch_Index;
        Enumeration     Enum_Loc;
        Str_30          Str_1_Loc;
        Str_30          Str_2_Loc;
  REG   int             Run_Index;
        uint64_t        Elapsed_Cycles;
        uint64_t        Elapsed_Us;
        uint64_t        Dhrystones_Per_Second;
        uint64_t        Dmips_Milli;
        uint64_t        Dmips_Per_Mhz_Milli;
        int             Pass;

  if (Number_Of_Runs <= 0)
  {
    printf ("Number_Of_Runs must be greater than 0\r\n");
    return;
  }

  /* Initializations */

  Next_Ptr_Glob = (Rec_Pointer) malloc (sizeof (Rec_Type));
  Ptr_Glob = (Rec_Pointer) malloc (sizeof (Rec_Type));

  Ptr_Glob->Ptr_Comp                    = Next_Ptr_Glob;
  Ptr_Glob->Discr                       = Ident_1;
  Ptr_Glob->variant.var_1.Enum_Comp     = Ident_3;
  Ptr_Glob->variant.var_1.Int_Comp      = 40;
  strcpy (Ptr_Glob->variant.var_1.Str_Comp, 
          "DHRYSTONE PROGRAM, SOME STRING");
  strcpy (Str_1_Loc, "DHRYSTONE PROGRAM, 1'ST STRING");

  Arr_2_Glob [8][7] = 10;
        /* Was missing in published program. Without this statement,    */
        /* Arr_2_Glob [8][7] would have an undefined value.             */
        /* Warning: With 16-Bit processors and Number_Of_Runs > 32000,  */
        /* overflow may occur for this array element.                   */

  printf ("\r\n");
  printf ("Dhrystone Benchmark, Version 2.1 (Language: C)\r\n");
  printf ("MCU: CH32V203G6U6, SystemCoreClock: %lu Hz\r\n",
          (unsigned long) SystemCoreClock);
  printf ("Compiler: %s\r\n", __VERSION__);
  printf ("Timer: SysTick 64-bit free-running, clock source HCLK\r\n");
  printf ("Arr_2_Glob: [29][50] (SRAM adaptation, original [50][50])\r\n");
  printf ("\r\n");
  if (Reg)
  {
    printf ("Program compiled with 'register' attribute\r\n");
    printf ("\r\n");
  }
  else
  {
    printf ("Program compiled without 'register' attribute\r\n");
    printf ("\r\n");
  }

  printf ("Execution starts, %d runs through Dhrystone\r\n", Number_Of_Runs);

  /***************/
  /* Start timer */
  /***************/

  __disable_irq();
  Dhrystone_TimerStart();
  __asm volatile ("" : : : "memory");

  for (Run_Index = 1; Run_Index <= Number_Of_Runs; ++Run_Index)
  {

    Proc_5();
    Proc_4();
      /* Ch_1_Glob == 'A', Ch_2_Glob == 'B', Bool_Glob == true */
    Int_1_Loc = 2;
    Int_2_Loc = 3;
    strcpy (Str_2_Loc, "DHRYSTONE PROGRAM, 2'ND STRING");
    Enum_Loc = Ident_2;
    Bool_Glob = ! Func_2 (Str_1_Loc, Str_2_Loc);
      /* Bool_Glob == 1 */
    while (Int_1_Loc < Int_2_Loc)  /* loop body executed once */
    {
      Int_3_Loc = 5 * Int_1_Loc - Int_2_Loc;
        /* Int_3_Loc == 7 */
      Proc_7 (Int_1_Loc, Int_2_Loc, &Int_3_Loc);
        /* Int_3_Loc == 7 */
      Int_1_Loc += 1;
    } /* while */
      /* Int_1_Loc == 3, Int_2_Loc == 3, Int_3_Loc == 7 */
    Proc_8 (Arr_1_Glob, Arr_2_Glob, Int_1_Loc, Int_3_Loc);
      /* Int_Glob == 5 */
    Proc_1 (Ptr_Glob);
    for (Ch_Index = 'A'; Ch_Index <= Ch_2_Glob; ++Ch_Index)
                             /* loop body executed twice */
    {
      if (Enum_Loc == Func_1 (Ch_Index, 'C'))
          /* then, not executed */
        {
        Proc_6 (Ident_1, &Enum_Loc);
        strcpy (Str_2_Loc, "DHRYSTONE PROGRAM, 3'RD STRING");
        Int_2_Loc = Run_Index;
        Int_Glob = Run_Index;
        }
    }
      /* Int_1_Loc == 3, Int_2_Loc == 3, Int_3_Loc == 7 */
    Int_2_Loc = Int_2_Loc * Int_1_Loc;
    Int_1_Loc = Int_2_Loc / Int_3_Loc;
    Int_2_Loc = 7 * (Int_2_Loc - Int_3_Loc) - Int_1_Loc;
      /* Int_1_Loc == 1, Int_2_Loc == 13, Int_3_Loc == 7 */
    Proc_2 (&Int_1_Loc);
      /* Int_1_Loc == 5 */

  } /* loop "for Run_Index" */

  /**************/
  /* Stop timer */
  /**************/

  __asm volatile ("" : : : "memory");
  SysTick->CTLR = 0U;
  Elapsed_Cycles = SysTick->CNT;
  __enable_irq();

  /* The validation below mirrors the final values in the original program. */
  Pass = (Int_Glob == 5)
      && (Bool_Glob == 1)
      && (Ch_1_Glob == 'A')
      && (Ch_2_Glob == 'B')
      && (Arr_1_Glob[8] == 7)
      && (Arr_2_Glob[8][7] == Number_Of_Runs + 10)
      && (Ptr_Glob->Discr == Ident_1)
      && (Ptr_Glob->variant.var_1.Enum_Comp == Ident_3)
      && (Ptr_Glob->variant.var_1.Int_Comp == 17)
      && (strcmp (Ptr_Glob->variant.var_1.Str_Comp,
                  "DHRYSTONE PROGRAM, SOME STRING") == 0)
      && (Next_Ptr_Glob->Discr == Ident_1)
      && (Next_Ptr_Glob->variant.var_1.Enum_Comp == Ident_2)
      && (Next_Ptr_Glob->variant.var_1.Int_Comp == 18)
      && (strcmp (Next_Ptr_Glob->variant.var_1.Str_Comp,
                  "DHRYSTONE PROGRAM, SOME STRING") == 0)
      && (Int_1_Loc == 5)
      && (Int_2_Loc == 13)
      && (Int_3_Loc == 7)
      && (Enum_Loc == Ident_2)
      && (strcmp (Str_1_Loc, "DHRYSTONE PROGRAM, 1'ST STRING") == 0)
      && (strcmp (Str_2_Loc, "DHRYSTONE PROGRAM, 2'ND STRING") == 0);

  printf ("\r\nExecution ends\r\n");
  printf ("\r\nFinal values of the variables used in the benchmark:\r\n");
  printf ("Int_Glob:            %d (expected 5)\r\n", Int_Glob);
  printf ("Bool_Glob:           %d (expected 1)\r\n", Bool_Glob);
  printf ("Ch_1_Glob:           %c (expected A)\r\n", Ch_1_Glob);
  printf ("Ch_2_Glob:           %c (expected B)\r\n", Ch_2_Glob);
  printf ("Arr_1_Glob[8]:       %d (expected 7)\r\n", Arr_1_Glob[8]);
  printf ("Arr_2_Glob[8][7]:    %d (expected %d)\r\n",
          Arr_2_Glob[8][7], Number_Of_Runs + 10);
  printf ("Ptr_Glob: Discr=%d Enum_Comp=%d Int_Comp=%d\r\n",
          Ptr_Glob->Discr, Ptr_Glob->variant.var_1.Enum_Comp,
          Ptr_Glob->variant.var_1.Int_Comp);
  printf ("Ptr_Glob Str_Comp:   %s\r\n",
          Ptr_Glob->variant.var_1.Str_Comp);
  printf ("Next_Ptr_Glob: Discr=%d Enum_Comp=%d Int_Comp=%d\r\n",
          Next_Ptr_Glob->Discr, Next_Ptr_Glob->variant.var_1.Enum_Comp,
          Next_Ptr_Glob->variant.var_1.Int_Comp);
  printf ("Int_1_Loc=%d Int_2_Loc=%d Int_3_Loc=%d Enum_Loc=%d\r\n",
          Int_1_Loc, Int_2_Loc, Int_3_Loc, Enum_Loc);
  printf ("Str_1_Loc:           %s\r\n", Str_1_Loc);
  printf ("Str_2_Loc:           %s\r\n", Str_2_Loc);
  printf ("Result:              %s\r\n", Pass ? "PASS" : "FAIL");

  if (Elapsed_Cycles == 0ULL)
  {
    printf ("ERROR: SysTick returned 0 cycles\r\n");
    return;
  }

  Elapsed_Us = (Elapsed_Cycles * 1000000ULL) / (uint64_t) SystemCoreClock;
  Dhrystones_Per_Second = ((uint64_t) Number_Of_Runs
                           * (uint64_t) SystemCoreClock) / Elapsed_Cycles;
  Dmips_Milli = ((uint64_t) Number_Of_Runs
                 * (uint64_t) SystemCoreClock * 1000ULL)
                / (Elapsed_Cycles * 1757ULL);
  Dmips_Per_Mhz_Milli = ((uint64_t) Number_Of_Runs * 1000000ULL * 1000ULL)
                        / (Elapsed_Cycles * 1757ULL);

  printf ("\r\n");
  /*
   * newlib-nano's printf in this toolchain does not support the "ll"
   * length modifier. With 1000 runs at 144MHz the values printed below
   * are all below 2^32, so use 32-bit "l" conversions.
   */
  printf ("Elapsed Cycles:      %lu\r\n",
          (unsigned long) Elapsed_Cycles);
  printf ("Time:                %lu.%03lu ms\r\n",
          (unsigned long) (Elapsed_Us / 1000ULL),
          (unsigned long) (Elapsed_Us % 1000ULL));
  printf ("Dhrystones per Second: %lu\r\n",
          (unsigned long) Dhrystones_Per_Second);
  printf ("DMIPS:               %lu.%03lu\r\n",
          (unsigned long) (Dmips_Milli / 1000ULL),
          (unsigned long) (Dmips_Milli % 1000ULL));
  printf ("DMIPS/MHz:           %lu.%03lu\r\n",
          (unsigned long) (Dmips_Per_Mhz_Milli / 1000ULL),
          (unsigned long) (Dmips_Per_Mhz_Milli % 1000ULL));
  printf ("\r\n");
}


void Proc_1 (Ptr_Val_Par)
/************************/

REG Rec_Pointer Ptr_Val_Par;
    /* executed once */
{
  REG Rec_Pointer Next_Record = Ptr_Val_Par->Ptr_Comp;  
                                        /* == Ptr_Glob_Next */
  /* Local variable, initialized with Ptr_Val_Par->Ptr_Comp,    */
  /* corresponds to "rename" in Ada, "with" in Pascal           */
  
  structassign (*Ptr_Val_Par->Ptr_Comp, *Ptr_Glob); 
  Ptr_Val_Par->variant.var_1.Int_Comp = 5;
  Next_Record->variant.var_1.Int_Comp 
        = Ptr_Val_Par->variant.var_1.Int_Comp;
  Next_Record->Ptr_Comp = Ptr_Val_Par->Ptr_Comp;
  Proc_3 (&Next_Record->Ptr_Comp);
    /* Ptr_Val_Par->Ptr_Comp->Ptr_Comp 
                        == Ptr_Glob->Ptr_Comp */
  if (Next_Record->Discr == Ident_1)
    /* then, executed */
  {
    Next_Record->variant.var_1.Int_Comp = 6;
    Proc_6 (Ptr_Val_Par->variant.var_1.Enum_Comp, 
           &Next_Record->variant.var_1.Enum_Comp);
    Next_Record->Ptr_Comp = Ptr_Glob->Ptr_Comp;
    Proc_7 (Next_Record->variant.var_1.Int_Comp, 10, 
           &Next_Record->variant.var_1.Int_Comp);
  }
  else /* not executed */
    structassign (*Ptr_Val_Par, *Ptr_Val_Par->Ptr_Comp);
} /* Proc_1 */


void Proc_2 (Int_Par_Ref)
/************************/
    /* executed once */
    /* *Int_Par_Ref == 1, becomes 4 */

One_Fifty   *Int_Par_Ref;
{
  One_Fifty  Int_Loc;  
  Enumeration   Enum_Loc;

  Int_Loc = *Int_Par_Ref + 10;
  do /* executed once */
    if (Ch_1_Glob == 'A')
      /* then, executed */
    {
      Int_Loc -= 1;
      *Int_Par_Ref = Int_Loc - Int_Glob;
      Enum_Loc = Ident_1;
    } /* if */
  while (Enum_Loc != Ident_1); /* true */
} /* Proc_2 */


void Proc_3 (Ptr_Ref_Par)
/************************/
    /* executed once */
    /* Ptr_Ref_Par becomes Ptr_Glob */

Rec_Pointer *Ptr_Ref_Par;

{
  if (Ptr_Glob != Null)
    /* then, executed */
    *Ptr_Ref_Par = Ptr_Glob->Ptr_Comp;
  Proc_7 (10, Int_Glob, &Ptr_Glob->variant.var_1.Int_Comp);
} /* Proc_3 */


void Proc_4 (void) /* without parameters */
/*****************************************/
    /* executed once */
{
  Boolean Bool_Loc;

  Bool_Loc = Ch_1_Glob == 'A';
  Bool_Glob = Bool_Loc | Bool_Glob;
  Ch_2_Glob = 'B';
} /* Proc_4 */


void Proc_5 (void) /* without parameters */
/*****************************************/
    /* executed once */
{
  Ch_1_Glob = 'A';
  Bool_Glob = false;
} /* Proc_5 */


        /* Procedure for the assignment of structures,          */
        /* if the C compiler doesn't support this feature       */
#ifdef  NOSTRUCTASSIGN
memcpy (d, s, l)
register char   *d;
register char   *s;
register int    l;
{
        while (l--) *d++ = *s++;
}
#endif
