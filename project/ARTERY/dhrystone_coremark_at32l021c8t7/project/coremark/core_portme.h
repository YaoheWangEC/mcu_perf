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
/* AT32L021C8T7 port configuration:
 * - Unified with Dhrystone via benchmark_config.h (MAIN_FUNC_NAME = coremark_main).
 * - Bare-metal build with USART1 output via ee_printf().
 * - MEM_METHOD = MEM_STATIC, 2000-byte performance/validation run.
 * - Cascaded 16-bit TMR1 + TMR3 (32-bit, 1 MHz, see core_portme.c);
 *   interrupts are disabled by portable_init.
 * - ITERATIONS = 0: let CoreMark choose a >=10 second run automatically.
 * - Official CoreMark algorithm files are left untouched.
 */
/* Topic : Description
        This file contains configuration constants required to execute on
   different platforms
*/
#ifndef CORE_PORTME_H
#define CORE_PORTME_H

#include "benchmark_config.h"

/************************/
/* Data types and settings */
/************************/
/* Configuration : HAS_FLOAT
        Define to 1 if the platform supports floating point.
*/
#ifndef HAS_FLOAT
#define HAS_FLOAT 1
#endif
/* Configuration : HAS_TIME_H
        Define to 1 if platform has the time.h header file,
        and implementation of functions thereof.
*/
#ifndef HAS_TIME_H
#define HAS_TIME_H 1
#endif
/* Configuration : USE_CLOCK
        Define to 1 if platform has the time.h header file,
        and implementation of functions thereof.
*/
#ifndef USE_CLOCK
#define USE_CLOCK 1
#endif
/* Configuration : HAS_STDIO
        Define to 1 if the platform has stdio.h.
*/
#ifndef HAS_STDIO
#define HAS_STDIO 0
#endif
/* Configuration : HAS_PRINTF
        Define to 1 if the platform has stdio.h and implements the printf
   function.
*/
#ifndef HAS_PRINTF
#define HAS_PRINTF 0
#endif

#define COREMARK_STR_HELPER(x) #x
#define COREMARK_STR(x)        COREMARK_STR_HELPER(x)

/* Definitions : COMPILER_VERSION, COMPILER_FLAGS, MEM_LOCATION
        Initialize these strings per platform
*/
#ifndef COMPILER_VERSION
#if defined(__CC_ARM)
#define COMPILER_VERSION "ARMCC v" COREMARK_STR(__ARMCC_VERSION)
#elif defined(__ARMCOMPILER_VERSION)
#define COMPILER_VERSION "ARMCLANG v" COREMARK_STR(__ARMCOMPILER_VERSION)
#elif defined(__GNUC__)
#define COMPILER_VERSION "GCC" __VERSION__
#else
#define COMPILER_VERSION "unknown"
#endif
#endif

#ifndef COMPILER_FLAGS
#ifndef FLAGS_STR
#if defined(__CC_ARM)
  #if defined(__OPTIMISE_TIME)
    #define COREMARK_OPT_MODE " -Otime"
  #elif defined(__OPTIMISE_SPACE)
    #define COREMARK_OPT_MODE " -Ospace"
  #else
    #define COREMARK_OPT_MODE ""
  #endif
  #if (__OPTIMISE_LEVEL == 0)
    #define FLAGS_STR "-O0" COREMARK_OPT_MODE " --c99"
  #elif (__OPTIMISE_LEVEL == 1)
    #define FLAGS_STR "-O1" COREMARK_OPT_MODE " --c99"
  #elif (__OPTIMISE_LEVEL == 2)
    #define FLAGS_STR "-O2" COREMARK_OPT_MODE " --c99"
  #elif (__OPTIMISE_LEVEL == 3)
    #define FLAGS_STR "-O3" COREMARK_OPT_MODE " --c99"
  #else
    #define FLAGS_STR "-O?" COREMARK_OPT_MODE " --c99"
  #endif
#elif defined(__ARMCOMPILER_VERSION) && defined(__clang__)
  #if defined(__OPTIMIZE_SIZE__)
    #define FLAGS_STR "-Os/-Oz (ARMCLANG)"
  #elif defined(__OPTIMIZE__)
    #define FLAGS_STR "-O1/-O2/-O3 (ARMCLANG)"
  #else
    #define FLAGS_STR "-O0 (ARMCLANG)"
  #endif
#elif defined(__GNUC__)
  #if defined(__OPTIMIZE_SIZE__)
    #define FLAGS_STR "-Os (GCC)"
  #elif defined(__OPTIMIZE__)
    #define FLAGS_STR "-O1/-O2/-O3 (GCC)"
  #else
    #define FLAGS_STR "-O0 (GCC)"
  #endif
#else
  #define FLAGS_STR "unknown"
#endif
#endif
#define COMPILER_FLAGS \
    FLAGS_STR /* "Please put compiler flags here (e.g. -o3)" */
#endif

#ifndef MEM_LOCATION
#define MEM_LOCATION "STATIC"
#endif
#ifndef ITERATIONS
#define ITERATIONS 0
#endif

/* Data Types :
        To avoid compiler issues, define the data types that need to be used for
   8b, 16b and 32b in <core_portme.h>.

        *Important* :
        ee_ptr_int needs to be the data type used to hold pointers, otherwise
   coremark may fail!!!
*/

#include <stddef.h> /* Note: Required for size_t */
#include <stdint.h> /* Note: Required for int32_t and uint32_t */

typedef signed short   ee_s16;
typedef unsigned short ee_u16;
typedef int32_t        ee_s32;
typedef float          ee_f32;
typedef unsigned char  ee_u8;
typedef uint32_t       ee_u32;
typedef ee_u32         ee_ptr_int;
typedef size_t         ee_size_t;
#ifndef NULL
#define NULL ((void *)0)
#endif
#define align_mem(x) (void *)(4 + (((ee_ptr_int)(x)-1) & ~3))

/* Configuration : CORE_TICKS
        Define type of return from the timing functions.
 */
#define CORETIMETYPE ee_u32
typedef ee_u32 CORE_TICKS;

/* Configuration : SEED_METHOD */
#ifndef SEED_METHOD
#define SEED_METHOD SEED_VOLATILE
#endif

/* Configuration : MEM_METHOD */
#ifndef MEM_METHOD
#define MEM_METHOD MEM_STATIC
#endif

/* Configuration : MULTITHREAD */
#ifndef MULTITHREAD
#define MULTITHREAD 1
#define USE_PTHREAD 0
#define USE_FORK    0
#define USE_SOCKET  0
#endif

/* Configuration : MAIN_HAS_NOARGC */
#ifndef MAIN_HAS_NOARGC
#define MAIN_HAS_NOARGC 1
#endif

/* Configuration : MAIN_HAS_NORETURN */
#ifndef MAIN_HAS_NORETURN
#define MAIN_HAS_NORETURN 0
#endif

/* Rename CoreMark's entry point so project/src/main.c owns main(). */
#ifndef MAIN_FUNC_NAME
#define MAIN_FUNC_NAME coremark_main
#endif

/* Variable : default_num_contexts */
extern ee_u32 default_num_contexts;

typedef struct CORE_PORTABLE_S
{
    ee_u8 portable_id;
} core_portable;

/* target specific init/fini */
void portable_init(core_portable *p, int *argc, char *argv[]);
void portable_fini(core_portable *p);
int  coremark_main(void);

#if !defined(PROFILE_RUN) && !defined(PERFORMANCE_RUN) \
    && !defined(VALIDATION_RUN)
#if BENCHMARK_COREMARK_VALIDATION
#define VALIDATION_RUN 1
#elif (TOTAL_DATA_SIZE == 1200)
#define PROFILE_RUN 1
#elif (TOTAL_DATA_SIZE == 2000)
#define PERFORMANCE_RUN 1
#else
#define VALIDATION_RUN 1
#endif
#endif

int ee_printf(const char *fmt, ...);

#endif /* CORE_PORTME_H */
