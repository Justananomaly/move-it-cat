/* 1.4 kit list + saved-set migration (usage: test_kits mc.so):
 *  - 21 kits: 16 vintage + 5 "MN" (modern)
 *  - a 1.4-beta set (_v 14) that used one of the five removed MN kits opens the vintage kit it was built from; the surviving MN kits
 *    follow their names; v1.3 sets (kit 0-15) are untouched; a current set (_v 15) is not remapped */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <dlfcn.h>
#include "../common/schwung_api.h"
static int bad = 0;
#define CHECK(c, ...) do { if (!(c)) { printf("FAIL: " __VA_ARGS__); printf("\n"); bad++; } } while (0)
int main(int c, char **v) {
    (void)c; void *h = dlopen(v[1], RTLD_NOW); if (!h) { puts(dlerror()); return 1; }
    plugin_api_v2_t *S = ((plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2"))(NULL);
    void *mi = S->create_instance(".", "{}"); char b[256];
    /* 1.4 final: a fresh instance starts on Velvet Vice with that kit's own settings (not on slot 0 with its globals) */
    { char d[256], e[256]; S->get_param(mi, "kit", d, sizeof d); CHECK(strcmp(d, "Velvet Vice") == 0, "default kit %s (want Velvet Vice)", d);
      void *m2 = S->create_instance(".", "{}"); S->set_param(m2, "kit", "Neon Skyline"); S->set_param(m2, "kit", "Velvet Vice");
      const char *keys[] = { "volume", "drive", "tone", "verb", "glue", "decay", "v01_decay", "v01_tone", "v14_level" };
      for (unsigned i = 0; i < sizeof keys / sizeof keys[0]; i++) { S->get_param(mi, keys[i], d, sizeof d); S->get_param(m2, keys[i], e, sizeof e); CHECK(strcmp(d, e) == 0, "fresh instance %s = %s but Velvet Vice loads %s", keys[i], d, e); }
      S->destroy_instance(m2); }
    S->get_param(mi, "preset_count", b, sizeof b); CHECK(atoi(b) == 21, "kit count %s", b);
    struct { int old; const char *want; } T[] = { { 3, "Palm Vice" }, { 15, "Mountain Gate" }, { 16, "MN Dark Pulse" }, { 19, "MN Turbo Ghost" }, { 20, "Neon Skyline" },
        { 21, "MN Neon Syncopate" }, { 22, "Sunset Kids" }, { 23, "After Hours" }, { 24, "Mallsoft Plaza" }, { 25, "Tape Odyssey" } };
    for (unsigned i = 0; i < sizeof T / sizeof T[0]; i++) {
        char st[96]; snprintf(st, sizeof st, "{\"_v\":14,\"kit\":%d}", T[i].old); S->set_param(mi, "state", st); S->get_param(mi, "kit", b, sizeof b);
        CHECK(strcmp(b, T[i].want) == 0, "old kit %d -> %s (want %s)", T[i].old, b, T[i].want);
    }
    S->set_param(mi, "state", "{\"kit\":22}"); S->get_param(mi, "kit", b, sizeof b); CHECK(strcmp(b, "Sunset Kids") == 0, "no marker = old set (%s)", b);
    S->set_param(mi, "state", "{\"_v\":15,\"kit\":20}"); S->get_param(mi, "kit", b, sizeof b); CHECK(strcmp(b, "MN Neon Syncopate") == 0, "current set kit 20 (%s)", b);
    S->destroy_instance(mi);
    printf("kit list + migration: %d failures\n", bad); return bad != 0;
}
