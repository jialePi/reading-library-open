/* Isolated, self-authored memory-safety teaching example. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int tracing(void) { return getenv("REV_TRACE") != NULL; }

static int copy_fixed(const char *src) {
    char dst[4];
    size_t n = strlen(src);
    if (tracing()) fprintf(stderr, "copy_fixed length=%zu capacity=%zu\n", n, sizeof dst);
    if (n >= sizeof dst) {
        if (tracing()) fprintf(stderr, "copy_fixed reject\n");
        return -1;
    }
    memcpy(dst, src, n + 1);
    if (tracing()) fprintf(stderr, "copy_fixed copied=%zu\n", n + 1);
    return (int)n;
}

static int read_fixed(void) {
    int *p = malloc(sizeof *p);
    if (!p) return -1;
    *p = 7;
    int value = *p;
    if (tracing()) fprintf(stderr, "read_fixed before-free value=%d\n", value);
    free(p);
    return value;
}

static int copy_bug(void) {
    char dst[4] = {0};
    volatile int index = 4;
    if (tracing()) fprintf(stderr, "copy_bug index=%d capacity=%zu\n", index, sizeof dst);
    dst[index] = 'x'; /* Intentional one-past-end write in owned sample. */
    return dst[0];
}

static int lifetime_bug(void) {
    int *p = malloc(sizeof *p);
    if (!p) return -1;
    *p = 7;
    free(p);
    if (tracing()) fprintf(stderr, "lifetime_bug freed-before-read\n");
    volatile int value = *p; /* Intentional use after free in owned sample. */
    return value;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    if (strcmp(argv[1], "safe") == 0) {
        printf("%d %d %d\n", copy_fixed("abc"), copy_fixed("abcd"), read_fixed());
        return 0;
    }
    if (strcmp(argv[1], "overflow") == 0) return copy_bug();
    if (strcmp(argv[1], "uaf") == 0) return lifetime_bug();
    return 2;
}
