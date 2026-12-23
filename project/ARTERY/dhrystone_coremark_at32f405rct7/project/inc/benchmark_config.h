/**
  **************************************************************************
  * @file     benchmark_config.h
  * @brief    Unified compile-time configuration for MCU performance benchmarks.
  *
  * @note     Switch between Dhrystone 2.1 and CoreMark v1.02 by setting
  *           BENCHMARK_USE_DHRYSTONE and BENCHMARK_USE_COREMARK below
  *           (mutually exclusive: exactly one must be 1, the other 0).
  **************************************************************************
  */

#ifndef BENCHMARK_CONFIG_H
#define BENCHMARK_CONFIG_H

#ifdef __cplusplus
extern "C" {
#endif

/* --------------------------------------------------------------------------
 * Benchmark Selection (mutually exclusive: set exactly one to 1)
 * -------------------------------------------------------------------------- */
#ifndef BENCHMARK_USE_DHRYSTONE
#define BENCHMARK_USE_DHRYSTONE         1
#endif

#ifndef BENCHMARK_USE_COREMARK
#define BENCHMARK_USE_COREMARK          0
#endif

/* --------------------------------------------------------------------------
 * CoreMark Run Mode (effective only when BENCHMARK_USE_COREMARK == 1)
 *   0 : 2K performance run (seeds 0, 0, 0x66 -> prints "CoreMark 1.0 : ...")
 *   1 : 2K validation  run (seeds 0x3415, 0x3415, 0x66 -> verifies CRCs)
 * Note: Defining PERFORMANCE_RUN=1 or VALIDATION_RUN=1 in compiler symbols
 *       overrides this setting.
 * -------------------------------------------------------------------------- */
#ifndef BENCHMARK_COREMARK_VALIDATION
#define BENCHMARK_COREMARK_VALIDATION   0
#endif

/* --------------------------------------------------------------------------
 * Dhrystone Run Parameters
 * -------------------------------------------------------------------------- */
#ifndef DHRYSTONE_RUNS
#define DHRYSTONE_RUNS                  10000
#endif

/* --------------------------------------------------------------------------
 * Compile-time Sanity Checks
 * -------------------------------------------------------------------------- */
#if ((BENCHMARK_USE_DHRYSTONE != 0) && (BENCHMARK_USE_DHRYSTONE != 1)) || \
    ((BENCHMARK_USE_COREMARK != 0) && (BENCHMARK_USE_COREMARK != 1))
#error "BENCHMARK_USE_DHRYSTONE and BENCHMARK_USE_COREMARK must be 0 or 1."
#endif

#if (BENCHMARK_USE_DHRYSTONE + BENCHMARK_USE_COREMARK) != 1
#error "Select exactly one benchmark in benchmark_config.h (set one to 1 and the other to 0)."
#endif

#if (BENCHMARK_COREMARK_VALIDATION != 0) && (BENCHMARK_COREMARK_VALIDATION != 1)
#error "BENCHMARK_COREMARK_VALIDATION must be 0 or 1."
#endif

#ifdef __cplusplus
}
#endif

#endif /* BENCHMARK_CONFIG_H */
