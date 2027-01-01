#ifndef SCORE_SUMMARY_H
#define SCORE_SUMMARY_H

#include <stddef.h>
#include <stdio.h>

enum { SCORE_MAX_RECORDS = 10000, SCORE_MAX_VALUE = 1000 };

enum score_status {
    SCORE_OK,
    SCORE_BAD_ARGUMENT,
    SCORE_ALLOC_ERROR,
    SCORE_TOO_LONG,
    SCORE_BAD_RECORD,
    SCORE_TOO_MANY,
    SCORE_READ_ERROR
};

struct score_report {
    size_t count;
    unsigned long long total;
    unsigned median; /* Lower median; defined only if count > 0. */
    size_t passed; /* Count of scores >= threshold. */
};

typedef void *(*score_alloc_fn)(size_t);
typedef void (*score_free_fn)(void *);

/* in stays caller-owned and open; this function never closes it.
   capacity is 1..SCORE_MAX_RECORDS; an empty input file is allowed.
   threshold is 0..SCORE_MAX_VALUE. Each line contains one score 0..1000
   using 1..16 ASCII decimal digits. The final newline is optional.
   allocate/release must be a matching pair. The temporary array is released
   on every return after allocation. On failure, *out is unchanged. */
enum score_status score_summarize(FILE *in, size_t capacity, unsigned threshold,
                                  score_alloc_fn allocate, score_free_fn release,
                                  struct score_report *out);

#endif
