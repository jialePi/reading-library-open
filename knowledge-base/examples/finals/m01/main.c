#include "score_summary.h"

#include <stdio.h>
#include <stdlib.h>

static int parse_number(char const *text, size_t limit, size_t *out) {
    size_t value = 0;
    if (*text == '\0') return 0;
    for (; *text != '\0'; ++text) {
        size_t digit;
        if (*text < '0' || *text > '9') return 0;
        digit = (size_t)(*text - '0');
        if (digit > limit || value > (limit - digit) / 10u) return 0;
        value = value * 10u + digit;
    }
    *out = value;
    return 1;
}

static char const *status_message(enum score_status status) {
    switch (status) {
    case SCORE_BAD_ARGUMENT: return "bad module argument";
    case SCORE_ALLOC_ERROR: return "allocation failed";
    case SCORE_TOO_LONG: return "record longer than 16 bytes";
    case SCORE_BAD_RECORD: return "invalid score record";
    case SCORE_TOO_MANY: return "record count exceeds capacity";
    case SCORE_READ_ERROR: return "input read failed";
    case SCORE_OK: return "ok";
    }
    return "unknown error";
}

int main(int argc, char **argv) {
    size_t capacity;
    size_t threshold;
    FILE *in;
    struct score_report report;
    enum score_status status;
    int close_status;
    if (argc != 4 || !parse_number(argv[2], SCORE_MAX_RECORDS, &capacity) ||
        capacity == 0 || !parse_number(argv[3], SCORE_MAX_VALUE, &threshold)) {
        fputs("usage: score_summary FILE MAX_RECORDS(1..10000) "
              "THRESHOLD(0..1000)\n", stderr);
        return 2;
    }
    in = fopen(argv[1], "rb");
    if (!in) {
        perror("open input");
        return 1;
    }
    status = score_summarize(in, capacity, (unsigned)threshold, malloc, free, &report);
    close_status = fclose(in);
    if (status != SCORE_OK) {
        fprintf(stderr, "%s\n", status_message(status));
        return 1;
    }
    if (close_status != 0) {
        fputs("input close failed\n", stderr);
        return 1;
    }
    if (report.count == 0) {
        puts("count=0 total=0 median=none passed=0");
    } else {
        printf("count=%zu total=%llu median=%u passed=%zu\n",
               report.count, report.total, report.median, report.passed);
    }
    return 0;
}
