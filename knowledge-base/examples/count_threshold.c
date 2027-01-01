#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>

static int at_least(int score, int threshold) {
    return score >= threshold;
}

int main(void) {
    int const scores[] = {10, 20, 25};
    size_t const n = sizeof scores / sizeof scores[0];
    size_t count = 0;

    for (size_t i = 0; i < n; ++i) {
        if (at_least(scores[i], 20)) {
            ++count;
        }
    }

    if (count != 2) {
        return EXIT_FAILURE;
    }
    printf("%zu\n", count);
    return EXIT_SUCCESS;
}
