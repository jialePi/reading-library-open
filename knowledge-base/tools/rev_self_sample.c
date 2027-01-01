/* Self-authored, benign sample for REV-STATIC and REV-DYNAMIC. */
#include <stdio.h>
#include <stdlib.h>

__attribute__((noinline)) int classify(int x) {
    int tracing = getenv("REV_TRACE") != NULL;
    if (tracing) fprintf(stderr, "enter classify x=%d addr=%p\n", x, (void *)&x);
    if (x < 0) {
        if (tracing) fprintf(stderr, "branch negative\n");
        return -1;
    }
    if (x % 2 == 0) {
        if (tracing) fprintf(stderr, "branch even\n");
        return x / 2;
    }
    if (tracing) fprintf(stderr, "branch odd\n");
    return 3 * x + 1;
}

int main(int argc, char **argv) {
    int x = argc > 1 ? atoi(argv[1]) : 0;
    if (getenv("REV_TRACE")) fprintf(stderr, "call main->classify x=%d\n", x);
    int y = classify(x);
    if (getenv("REV_TRACE")) fprintf(stderr, "return classify->main y=%d\n", y);
    printf("%d\n", y);
    return 0;
}
