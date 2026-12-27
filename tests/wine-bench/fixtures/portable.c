#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

// Escribe una marca exacta en QUANTUM_TEST_OUT (o portable.txt) y sale con 0.
int main(void) {
    const char *out = getenv("QUANTUM_TEST_OUT");
    if (!out || !*out) out = "portable.txt";
    FILE *f = fopen(out, "wb");
    if (!f) return 2;
    fputs("QUANTUM_BENCH_PORTABLE=ok\n", f);
    fclose(f);
    return 0;
}
