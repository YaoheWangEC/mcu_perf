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
 *  MCU port notes (AT32L021C8T7):
 *  - Compiled only when BENCHMARK_USE_DHRYSTONE == 1 in benchmark_config.h.
 *  - The benchmark loop is the original Dhrystone 2.1 code.
 *  - Host main() is replaced by Dhrystone_Run(), called from main.c after
 *    clock and USART1 initialization.
 *  - Timing uses 16-bit TMR1 (master, overflow) + TMR3 (slave, IS0 external
 *    clock mode A) cascaded as a 32-bit counter clocked at HCLK.
 *  - Arr_2_Glob uses [29][50] SRAM adaptation (original [50][50]).
 *
 *  Author:     Reinhold P. Weicker
 *
 ****************************************************************************
 */

#include "benchmark_config.h"

#if BENCHMARK_USE_DHRYSTONE

#include "dhry.h"
#include "at32l021.h"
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

#if defined(__CC_ARM)
  #if defined(__OPTIMISE_TIME)
    #define DHRY_OPT_TAIL "-Otime"
  #elif defined(__OPTIMISE_SPACE)
    #define DHRY_OPT_TAIL "-Ospace"
  #else
    #define DHRY_OPT_TAIL ""
  #endif
  #if (__OPTIMISE_LEVEL == 0)
    #define DHRY_OPT_STR "-O0 " DHRY_OPT_TAIL
  #elif (__OPTIMISE_LEVEL == 1)
    #define DHRY_OPT_STR "-O1 " DHRY_OPT_TAIL
  #elif (__OPTIMISE_LEVEL == 2)
    #define DHRY_OPT_STR "-O2 " DHRY_OPT_TAIL
  #elif (__OPTIMISE_LEVEL == 3)
    #define DHRY_OPT_STR "-O3 " DHRY_OPT_TAIL
  #else
    #define DHRY_OPT_STR "-O? " DHRY_OPT_TAIL
  #endif
#elif defined(__ARMCOMPILER_VERSION) && defined(__clang__)
  #if defined(__OPTIMIZE_SIZE__)
    #define DHRY_OPT_STR "-Os/-Oz"
  #elif defined(__OPTIMIZE__)
    #define DHRY_OPT_STR "-O1/-O2/-O3"
  #else
    #define DHRY_OPT_STR "-O0"
  #endif
#elif defined(__GNUC__)
  #if defined(__OPTIMIZE_SIZE__)
    #define DHRY_OPT_STR "-Os"
  #elif defined(__OPTIMIZE__)
    #define DHRY_OPT_STR "-O1/-O2/-O3"
  #else
    #define DHRY_OPT_STR "-O0"
  #endif
#else
  #define DHRY_OPT_STR "unknown"
#endif

/**
 * @brief  Configure TMR1 (master) + TMR3 (slave) as a 32-bit HCLK counter.
 * @return none
 */
static void Dhrystone_Timer32Init(void)
{
  crm_periph_clock_enable(CRM_TMR1_PERIPH_CLOCK, TRUE);
  crm_periph_clock_enable(CRM_TMR3_PERIPH_CLOCK, TRUE);

  tmr_counter_enable(TMR1, FALSE);
  tmr_counter_enable(TMR3, FALSE);

  /* Master: TMR1 counts HCLK directly, period = 0xFFFF (overflow every 65536 cycles). */
  tmr_base_init(TMR1, 0xFFFFU, 0U);
  tmr_cnt_dir_set(TMR1, TMR_COUNT_UP);
  tmr_clock_source_div_set(TMR1, TMR_CLOCK_DIV1);
  tmr_repetition_counter_set(TMR1, 0U);
  tmr_period_buffer_enable(TMR1, FALSE);
  tmr_primary_mode_select(TMR1, TMR_PRIMARY_SEL_OVERFLOW);
  tmr_sub_sync_mode_set(TMR1, TRUE);
  tmr_flag_clear(TMR1, TMR_OVF_FLAG);
  tmr_counter_value_set(TMR1, 0U);

  /* Slave: TMR3 counts TMR1 overflow events via IS0. */
  tmr_base_init(TMR3, 0xFFFFU, 0U);
  tmr_cnt_dir_set(TMR3, TMR_COUNT_UP);
  tmr_clock_source_div_set(TMR3, TMR_CLOCK_DIV1);
  tmr_period_buffer_enable(TMR3, FALSE);
  tmr_trigger_input_select(TMR3, TMR_SUB_INPUT_SEL_IS0);
  tmr_sub_mode_select(TMR3, TMR_SUB_EXTERNAL_CLOCK_MODE_A);
  tmr_flag_clear(TMR3, TMR_OVF_FLAG);
  tmr_counter_value_set(TMR3, 0U);

  tmr_counter_enable(TMR3, TRUE);
  tmr_counter_enable(TMR1, TRUE);
}

/**
 * @brief  Read cascaded 32-bit TMR3:TMR1 counter coherently.
 * @return Current 32-bit cycle count.
 */
static uint32_t Dhrystone_Timer32Read(void)
{
  uint16_t hi1;
  uint16_t hi2;
  uint16_t lo;

  do
  {
    hi1 = (uint16_t) tmr_counter_value_get(TMR3);
    lo  = (uint16_t) tmr_counter_value_get(TMR1);
    hi2 = (uint16_t) tmr_counter_value_get(TMR3);
  } while (hi1 != hi2);

  return (((uint32_t) hi1) << 16) | (uint32_t) lo;
}

/**
 * @brief  Stop cascaded TMR1 + TMR3 counters.
 * @return none
 */
static void Dhrystone_Timer32Stop(void)
{
  tmr_counter_enable(TMR1, FALSE);
  tmr_counter_enable(TMR3, FALSE);
}

/**
 * @brief  Print compiler identity and active optimization flags.
 * @return none
 */
static void Dhrystone_PrintCompiler(void)
{
#if defined(__CC_ARM)
  printf ("Compiler: ARMCC v%ld (%s)\r\n",
          (long) __ARMCC_VERSION, DHRY_OPT_STR);
#elif defined(__ARMCOMPILER_VERSION)
  printf ("Compiler: ARMCLANG v%ld (%s)\r\n",
          (long) __ARMCOMPILER_VERSION, DHRY_OPT_STR);
#elif defined(__GNUC__)
  printf ("Compiler: GCC %s (%s)\r\n", __VERSION__, DHRY_OPT_STR);
#else
  printf ("Compiler: unknown (%s)\r\n", DHRY_OPT_STR);
#endif
}

/**
 * @brief  Execute the Dhrystone 2.1 benchmark and report results over USART1.
 * @param  Number_Of_Runs: number of benchmark iterations (must be > 0).
 * @return none
 */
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
        uint32_t        Start_Cycles;
        uint32_t        Stop_Cycles;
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
  if ((Next_Ptr_Glob == NULL) || (Ptr_Glob == NULL))
  {
    printf ("ERROR: malloc failed (check Heap_Size in startup file)\r\n");
    free (Next_Ptr_Glob);
    free (Ptr_Glob);
    return;
  }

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

  system_core_clock_update();

  printf ("\r\n");
  printf ("Dhrystone Benchmark, Version 2.1 (Language: C)\r\n");
  printf ("MCU: AT32L021C8T7, SystemCoreClock: %lu Hz\r\n",
          (unsigned long) SystemCoreClock);
  printf ("DeviceID: 0x%08lx\r\n", (unsigned long) debug_device_id_get());
  Dhrystone_PrintCompiler();
  printf ("Timer: TMR1+TMR3 32-bit cascade, clock source HCLK\r\n");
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
  Dhrystone_Timer32Init();
  __COMPILER_BARRIER();
  Start_Cycles = Dhrystone_Timer32Read();
  __COMPILER_BARRIER();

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

  __COMPILER_BARRIER();
  Stop_Cycles = Dhrystone_Timer32Read();
  __COMPILER_BARRIER();
  Dhrystone_Timer32Stop();
  __enable_irq();

  Elapsed_Cycles = (uint64_t) (uint32_t) (Stop_Cycles - Start_Cycles);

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

  free (Next_Ptr_Glob);
  free (Ptr_Glob);
  Next_Ptr_Glob = NULL;
  Ptr_Glob = NULL;

  if (Elapsed_Cycles == 0ULL)
  {
    printf ("ERROR: TMR1+TMR3 returned 0 cycles\r\n");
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


void Proc_1 (REG Rec_Pointer Ptr_Val_Par)
/****************************************/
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


void Proc_2 (One_Fifty *Int_Par_Ref)
/************************************/
    /* executed once */
    /* *Int_Par_Ref == 1, becomes 4 */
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


void Proc_3 (Rec_Pointer *Ptr_Ref_Par)
/**************************************/
    /* executed once */
    /* Ptr_Ref_Par becomes Ptr_Glob */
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
void memcpy (register char *d, register char *s, register int l)
{
        while (l--) *d++ = *s++;
}
#endif

#endif /* BENCHMARK_USE_DHRYSTONE */
