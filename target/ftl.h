#ifndef FTL_H
#define FTL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define FTL_UNMAPPED UINT32_MAX

typedef struct {
    uint32_t lpn;
    uint32_t ppn;
    bool valid;
} ftl_entry_t;

typedef struct {
    ftl_entry_t *entries;
    size_t entry_count;
} ftl_table_t;

bool ftl_init(ftl_table_t *table, size_t entry_count);
void ftl_destroy(ftl_table_t *table);
bool ftl_program(ftl_table_t *table, uint32_t lpn, uint32_t ppn);
bool ftl_trim(ftl_table_t *table, uint32_t lpn);
uint32_t ftl_lookup(const ftl_table_t *table, uint32_t lpn);

#endif
