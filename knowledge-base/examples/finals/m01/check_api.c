/* Observe both the API result and the allocation/release contract. */
#include "score_summary.h"
#include <assert.h>
#include <stdlib.h>

static int attempts;
static int frees;
static void *live;

static void *give(size_t size) {
    ++attempts;
    live = malloc(size);
    assert(live != NULL);
    return live;
}

static void *deny(size_t size) {
    (void)size;
    ++attempts;
    return NULL;
}

static void take_back(void *object) {
    assert(live != NULL && live == object);
    ++frees;
    free(live);
    live = NULL;
}

static void test(char const *text, unsigned limit, score_alloc_fn alloc,
                 enum score_status expected, int tries, int releases) {
    FILE *stream = tmpfile();
    struct score_report r = { .count = 7, .total = 71, .median = 9, .passed = 3 };
    attempts = frees = 0;
    assert(stream != NULL);
    assert(fputs(text, stream) >= 0);
    rewind(stream);
    enum score_status actual = score_summarize(stream, 2, limit, alloc, take_back, &r);
    assert(actual == expected);
    assert(attempts == tries && frees == releases && live == NULL);
    if (expected == SCORE_OK) {
        assert(r.count == 2 && r.total == 34 && r.median == 15 && r.passed == 1);
    } else {
        assert(r.count == 7 && r.total == 71 && r.median == 9 && r.passed == 3);
    }
    assert(fclose(stream) == 0);
}

int main(void) {
    test("19\n15", 18, give, SCORE_OK, 1, 1);
    test("19\nx", 18, give, SCORE_BAD_RECORD, 1, 1);
    test("19\n15\n20", 18, give, SCORE_TOO_MANY, 1, 1);
    test("19", 18, deny, SCORE_ALLOC_ERROR, 1, 0);
    test("19", 1001, give, SCORE_BAD_ARGUMENT, 0, 0);
    return 0;
}
