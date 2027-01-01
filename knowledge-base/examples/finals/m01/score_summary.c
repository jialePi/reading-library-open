#include "score_summary.h"

#include <stdint.h>
#include <stdlib.h>

enum { RECORD_BYTES = 16 };

static int compare_unsigned(void const *left, void const *right) {
    unsigned a = *(unsigned const *)left;
    unsigned b = *(unsigned const *)right;
    return (a > b) - (a < b);
}

static enum score_status parse_score(char const *text, size_t length,
                                     unsigned *value) {
    unsigned parsed = 0;
    if (length == 0) return SCORE_BAD_RECORD;
    for (size_t i = 0; i < length; ++i) {
        unsigned digit;
        if (text[i] < '0' || text[i] > '9') return SCORE_BAD_RECORD;
        digit = (unsigned)(text[i] - '0');
        if (parsed > (SCORE_MAX_VALUE - digit) / 10u) return SCORE_BAD_RECORD;
        parsed = parsed * 10u + digit;
    }
    *value = parsed;
    return SCORE_OK;
}

enum score_status score_summarize(FILE *in, size_t capacity, unsigned threshold,
                                  score_alloc_fn allocate, score_free_fn release,
                                  struct score_report *out) {
    unsigned *scores;
    char record[RECORD_BYTES];
    size_t used = 0;
    size_t count = 0;
    size_t passed = 0;
    unsigned long long total = 0;
    int too_long = 0;
    enum score_status status = SCORE_OK;

    if (!in || !allocate || !release || !out || capacity == 0 ||
        threshold > SCORE_MAX_VALUE || capacity > SCORE_MAX_RECORDS ||
        capacity > SIZE_MAX / sizeof *scores) {
        return SCORE_BAD_ARGUMENT;
    }
    scores = allocate(capacity * sizeof *scores);
    if (!scores) return SCORE_ALLOC_ERROR;

    for (;;) {
        int c = fgetc(in);
        if (c == EOF && ferror(in)) {
            status = SCORE_READ_ERROR;
            break;
        }
        if (c == '\n' || (c == EOF && (used != 0 || too_long))) {
            unsigned value = 0;
            if (too_long) { status = SCORE_TOO_LONG; break; }
            status = parse_score(record, used, &value);
            if (status != SCORE_OK) break;
            if (count == capacity) { status = SCORE_TOO_MANY; break; }
            scores[count++] = value;
            if (value >= threshold) ++passed;
            total += value; /* capacity <= 10000 and value <= 1000. */
            used = 0;
            too_long = 0;
            if (c == EOF) break;
        } else if (c == EOF) {
            break;
        } else if (used < sizeof record) {
            record[used++] = (char)c;
        } else {
            too_long = 1;
        }
    }

    if (status == SCORE_OK) {
        struct score_report result = { count, total, 0, passed };
        if (count > 0) {
            qsort(scores, count, sizeof *scores, compare_unsigned);
            result.median = scores[(count - 1) / 2];
        }
        *out = result;
    }
    release(scores);
    return status;
}
