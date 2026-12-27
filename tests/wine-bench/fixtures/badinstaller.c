#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

// Instalador que falla: no crea nada y devuelve código 7.
int main(void) {
    const char *out = getenv("QUANTUM_TEST_OUT");
    if (out && *out) {
        FILE *f = fopen(out, "wb");
        if (f) {
            fputs("QUANTUM_BENCH_BAD_INSTALLER=ran\n", f);
            fclose(f);
        }
    }
    return 7;
}
