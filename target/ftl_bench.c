#define _POSIX_C_SOURCE 200809L

#include "ftl.h"

#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef struct {
    size_t entries;
    uint64_t lookups;
    uint32_t seed;
    bool self_test;
} options_t;

static uint64_t monotonic_ns(void)
{
    struct timespec now;
    if (clock_gettime(CLOCK_MONOTONIC, &now) != 0) {
        return 0U;
    }
    return ((uint64_t)now.tv_sec * UINT64_C(1000000000)) + (uint64_t)now.tv_nsec;
}

static uint32_t xorshift32(uint32_t *state)
{
    uint32_t value = *state;
    value ^= value << 13U;
    value ^= value >> 17U;
    value ^= value << 5U;
    *state = value;
    return value;
}

static bool parse_unsigned(const char *text, uint64_t *value)
{
    char *end = NULL;
    errno = 0;
    const unsigned long long parsed = strtoull(text, &end, 10);
    if ((errno != 0) || (end == text) || (*end != '\0')) {
        return false;
    }
    *value = (uint64_t)parsed;
    return true;
}

static bool parse_options(int argc, char **argv, options_t *options)
{
    *options = (options_t){
        .entries = 4096U,
        .lookups = UINT64_C(150000),
        .seed = UINT32_C(0x5EED1234),
        .self_test = false,
    };
    for (int index = 1; index < argc; ++index) {
        if (strcmp(argv[index], "--self-test") == 0) {
            options->self_test = true;
            continue;
        }
        if ((index + 1) >= argc) {
            return false;
        }
        uint64_t parsed = 0U;
        if (!parse_unsigned(argv[index + 1], &parsed)) {
            return false;
        }
        if (strcmp(argv[index], "--entries") == 0) {
            if ((parsed == 0U) || (parsed > UINT32_MAX)) {
                return false;
            }
            options->entries = (size_t)parsed;
        } else if (strcmp(argv[index], "--lookups") == 0) {
            if (parsed == 0U) {
                return false;
            }
            options->lookups = parsed;
        } else if (strcmp(argv[index], "--seed") == 0) {
            if ((parsed == 0U) || (parsed > UINT32_MAX)) {
                return false;
            }
            options->seed = (uint32_t)parsed;
        } else {
            return false;
        }
        ++index;
    }
    return true;
}

static int run_self_test(void)
{
    ftl_table_t table = {0};
    if (!ftl_init(&table, 8U)) {
        return 10;
    }
    int status = 0;
    if (!ftl_program(&table, 0U, 100U) || !ftl_program(&table, 3U, 303U) ||
        !ftl_program(&table, 7U, 707U)) {
        status = 11;
    } else if ((ftl_lookup(&table, 0U) != 100U) ||
               (ftl_lookup(&table, 3U) != 303U) ||
               (ftl_lookup(&table, 7U) != 707U)) {
        status = 12;
    } else if ((ftl_lookup(&table, 1U) != FTL_UNMAPPED) ||
               (ftl_lookup(&table, 8U) != FTL_UNMAPPED) ||
               (ftl_lookup(NULL, 0U) != FTL_UNMAPPED)) {
        status = 13;
    } else if (!ftl_trim(&table, 3U) ||
               (ftl_lookup(&table, 3U) != FTL_UNMAPPED)) {
        status = 14;
    }
    ftl_destroy(&table);
    if (status == 0) {
        puts("self-test: PASS");
    } else {
        fprintf(stderr, "self-test: FAIL (%d)\n", status);
    }
    return status;
}

static int run_benchmark(const options_t *options)
{
    ftl_table_t table = {0};
    if (!ftl_init(&table, options->entries)) {
        return 20;
    }
    for (size_t lpn = 0U; lpn < options->entries; ++lpn) {
        if (!ftl_program(&table, (uint32_t)lpn, (uint32_t)(lpn * 3U + 17U))) {
            ftl_destroy(&table);
            return 21;
        }
        if ((lpn % 10U) == 0U) {
            (void)ftl_trim(&table, (uint32_t)lpn);
        }
    }

    uint32_t random_state = options->seed;
    uint64_t checksum = UINT64_C(1469598103934665603);
    uint64_t hits = 0U;
    uint64_t misses = 0U;
    const uint64_t started = monotonic_ns();
    for (uint64_t index = 0U; index < options->lookups; ++index) {
        const uint32_t random_value = xorshift32(&random_state);
        const uint32_t lpn = (random_value & 0x0FU) == 0U
                                 ? (uint32_t)options->entries + (random_value & 0xFFU)
                                 : random_value % (uint32_t)options->entries;
        const uint32_t ppn = ftl_lookup(&table, lpn);
        if (ppn == FTL_UNMAPPED) {
            ++misses;
        } else {
            ++hits;
        }
        checksum ^= ((uint64_t)lpn << 32U) | ppn;
        checksum *= UINT64_C(1099511628211);
    }
    const uint64_t elapsed_ns = monotonic_ns() - started;
    ftl_destroy(&table);

    printf(
        "{\"elapsed_ns\":%" PRIu64 ",\"lookups\":%" PRIu64
        ",\"hits\":%" PRIu64 ",\"misses\":%" PRIu64
        ",\"checksum\":%" PRIu64 "}\n",
        elapsed_ns,
        options->lookups,
        hits,
        misses,
        checksum);
    return elapsed_ns == 0U ? 22 : 0;
}

int main(int argc, char **argv)
{
    options_t options;
    if (!parse_options(argc, argv, &options)) {
        fprintf(stderr, "usage: %s [--self-test] [--entries N] [--lookups N] [--seed N]\n", argv[0]);
        return 2;
    }
    return options.self_test ? run_self_test() : run_benchmark(&options);
}
