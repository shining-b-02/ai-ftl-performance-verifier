#include "ftl.h"

#include <stdlib.h>

bool ftl_init(ftl_table_t *table, size_t entry_count)
{
    if ((table == NULL) || (entry_count == 0U) || (entry_count > UINT32_MAX)) {
        return false;
    }

    table->entries = calloc(entry_count, sizeof(*table->entries));
    if (table->entries == NULL) {
        table->entry_count = 0U;
        return false;
    }
    table->entry_count = entry_count;
    for (size_t index = 0U; index < entry_count; ++index) {
        table->entries[index].lpn = (uint32_t)index;
        table->entries[index].ppn = FTL_UNMAPPED;
        table->entries[index].valid = false;
    }
    return true;
}

void ftl_destroy(ftl_table_t *table)
{
    if (table == NULL) {
        return;
    }
    free(table->entries);
    table->entries = NULL;
    table->entry_count = 0U;
}

bool ftl_program(ftl_table_t *table, uint32_t lpn, uint32_t ppn)
{
    if ((table == NULL) || (table->entries == NULL) ||
        ((size_t)lpn >= table->entry_count) || (ppn == FTL_UNMAPPED)) {
        return false;
    }
    table->entries[lpn].ppn = ppn;
    table->entries[lpn].valid = true;
    return true;
}

bool ftl_trim(ftl_table_t *table, uint32_t lpn)
{
    if ((table == NULL) || (table->entries == NULL) ||
        ((size_t)lpn >= table->entry_count)) {
        return false;
    }
    table->entries[lpn].ppn = FTL_UNMAPPED;
    table->entries[lpn].valid = false;
    return true;
}

uint32_t ftl_lookup(const ftl_table_t *table, uint32_t lpn)
{
    /* AI_EDIT_BEGIN lookup */
    if ((table == NULL) || (table->entries == NULL)) {
        return FTL_UNMAPPED;
    }
    for (size_t index = 0U; index < table->entry_count; ++index) {
        const ftl_entry_t *entry = &table->entries[index];
        if (entry->valid && (entry->lpn == lpn)) {
            return entry->ppn;
        }
    }
    return FTL_UNMAPPED;
    /* AI_EDIT_END lookup */
}
