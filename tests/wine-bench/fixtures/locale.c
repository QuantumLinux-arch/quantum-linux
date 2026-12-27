#include <windows.h>
#include <stdio.h>
#include <stdlib.h>

// Sonda de idioma: escribe el LCID y el nombre de locale que Wine da a Windows.
int main(void) {
    const char *out = getenv("QUANTUM_TEST_OUT");
    if (!out || !*out) out = "locale.txt";
    FILE *f = fopen(out, "wb");
    if (!f) return 2;
    wchar_t name[LOCALE_NAME_MAX_LENGTH] = {0};
    LCID lcid = GetUserDefaultLCID();
    LCID ui = GetUserDefaultUILanguage();
    GetUserDefaultLocaleName(name, LOCALE_NAME_MAX_LENGTH);
    fprintf(f, "lcid=%lu\nui=%lu\nname=%ls\n", (unsigned long)lcid, (unsigned long)ui,
            name[0] ? name : L"(none)");
    const char *lang = getenv("LANG");
    fprintf(f, "LANG=%s\n", lang ? lang : "(unset)");
    const char *lc_all = getenv("LC_ALL");
    fprintf(f, "LC_ALL=%s\n", lc_all ? lc_all : "(unset)");
    fclose(f);
    return 0;
}
