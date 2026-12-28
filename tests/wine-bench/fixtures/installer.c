#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Simula un instalador: copia payload.exe (junto a este .exe) a
// %ProgramFiles%\QuantumBenchSetup\app.exe y, si se pide, deja una marca.
int main(void) {
    char self[MAX_PATH];
    if (!GetModuleFileNameA(NULL, self, MAX_PATH)) return 3;
    char *slash = strrchr(self, '\\');
    if (slash) *(slash + 1) = 0;
    char src[MAX_PATH], dir[MAX_PATH], dst[MAX_PATH];
    snprintf(src, MAX_PATH, "%spayload.exe", self);
    const char *pf = getenv("ProgramFiles");
    if (!pf || !*pf) pf = "C:\\Program Files";
    snprintf(dir, MAX_PATH, "%s\\QuantumBenchSetup", pf);
    CreateDirectoryA(dir, NULL);
    snprintf(dst, MAX_PATH, "%s\\app.exe", dir);
    if (!CopyFileA(src, dst, FALSE)) return 4;
    const char *out = getenv("QUANTUM_BENCH_INSTALLER_OUT");
    if (out && *out) {
        FILE *f = fopen(out, "wb");
        if (!f) return 5;
        fputs("QUANTUM_BENCH_INSTALLER=ok\n", f);
        fclose(f);
    }
    return 0;
}
