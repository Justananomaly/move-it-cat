/* prints the module's Remote UI snapshot ("rsnap") as JSON (usage: test_rsnap module.so [key=value ...]) - works for both modules (sound generator or MIDI FX);
 * the optional key=value pairs are set first (so a test can start from a chosen state) */
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include "../common/schwung_api.h"
int main(int c, char **v) {
    void *h = dlopen(v[1], RTLD_NOW); if (!h) { fprintf(stderr, "%s\n", dlerror()); return 1; }
    static char b[65536]; int n = -1;
    plugin_api_v2_t *(*s)(const void *) = (plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2");
    if (s) { plugin_api_v2_t *S = s(NULL); void *m = S->create_instance(".", "{}"); for (int i = 2; i < c; i++) { char *e = strchr(v[i], '='); if (e) { *e = 0; S->set_param(m, v[i], e + 1); } } n = S->get_param(m, "rsnap", b, sizeof b); S->destroy_instance(m); }
    else { midi_fx_api_v1_t *M = ((midi_fx_api_v1_t *(*)(const void *))dlsym(h, "move_midi_fx_init"))(NULL); void *m = M->create_instance(".", "{}"); for (int i = 2; i < c; i++) { char *e = strchr(v[i], '='); if (e) { *e = 0; M->set_param(m, v[i], e + 1); } } n = M->get_param(m, "rsnap", b, sizeof b); M->destroy_instance(m); }
    if (n <= 0) { fprintf(stderr, "no rsnap\n"); return 1; }
    fputs(b, stdout); return 0;
}
