#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

// Instalador que se cuelga: marca que empezó y duerme hasta que lo maten.
int main(void) {
    const char *out = getenv("QUANTUM_TEST_OUT");
    if (out && *out) {
        FILE *f = fopen(out, "wb");
        if (f) {
            fputs("QUANTUM_BENCH_HANG=started\n", f);
            fclose(f);
        }
    }
    for (;;) {
        Sleep(1000);
    }
    return 0;
}
