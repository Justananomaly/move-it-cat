/* kit lab: renders every voice of every kit dry (no verb/glue/chorus/fx) at vel 110 to raw mono f32.
 * usage: render_voices mc.so outdir [nkits] */
#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>
#include "../common/schwung_api.h"
int main(int c, char **v) {
    void *h = dlopen(v[1], RTLD_NOW); if (!h) { puts(dlerror()); return 1; }
    plugin_api_v2_t *S = ((plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2"))(NULL);
    int nk = c > 3 ? atoi(v[3]) : 16;
    for (int k = 0; k < nk; k++) for (int vo = 0; vo < 17; vo++) {
        void *si = S->create_instance(".", "{}"); char t[8]; snprintf(t, 8, "%d", k); S->set_param(si, "kit", t);
        const char *z[] = {"verb","glue","pump","chorus","lofi","wobble","dust","swell"};
        for (int i = 0; i < 8; i++) S->set_param(si, z[i], "0");
        uint8_t m[3] = {0x90, (uint8_t)(vo == 16 ? 53 : 36 + vo), 110}; S->on_midi(si, m, 3, 0);
        char p[256]; snprintf(p, 256, "%s/k%02d_v%02d.f32", v[2], k, vo); FILE *f = fopen(p, "wb");
        int16_t b[256];
        for (int i = 0; i < 44100 * 2 / 128; i++) { S->render_block(si, b, 128); float o[128]; for (int j = 0; j < 128; j++) o[j] = (b[2*j] + b[2*j+1]) / 65536.f; fwrite(o, 4, 128, f); }
        fclose(f); S->destroy_instance(si);
    }
    return 0;
}
