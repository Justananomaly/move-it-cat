/* kit lab renderer: reads jobs from stdin, one per line:
 *   <outfile.f32> <kit 0-15> <voice 0-16> <seconds> [key=value ...]
 * each job: fresh instance, kit loaded, master FX off, optional per-voice params set (e.g. v01_tune=-2),
 * one hit at velocity 110, rendered dry to raw mono float32 at 44.1 kHz.
 * usage: render_jobs move_it_cat.so < jobs.txt */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include "../../common/schwung_api.h"
int main(int c, char **v) {
    if (c < 2) { fprintf(stderr, "usage: render_jobs module.so < jobs\n"); return 2; }
    void *h = dlopen(v[1], RTLD_NOW); if (!h) { puts(dlerror()); return 1; }
    plugin_api_v2_t *S = ((plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2"))(NULL);
    char line[4096]; int n = 0;
    while (fgets(line, sizeof line, stdin)) {
        char *tok = strtok(line, " \t\r\n"); if (!tok || tok[0] == '#') continue;
        char out[1024]; snprintf(out, sizeof out, "%s", tok);
        char *ks = strtok(NULL, " \t\r\n"), *vs = strtok(NULL, " \t\r\n"), *ss = strtok(NULL, " \t\r\n");
        if (!ks || !vs || !ss) { fprintf(stderr, "bad job: %s\n", out); return 3; }
        int vo = atoi(vs); float sec = (float)atof(ss);
        void *si = S->create_instance(".", "{}");
        S->set_param(si, "kit", ks);
        const char *z[] = {"verb","glue","pump","chorus","lofi","wobble","dust","swell"};
        for (int i = 0; i < 8; i++) S->set_param(si, z[i], "0");
        char *kv;
        while ((kv = strtok(NULL, " \t\r\n"))) { char *eq = strchr(kv, '='); if (!eq) continue; *eq = 0; S->set_param(si, kv, eq + 1); }
        uint8_t m[3] = {0x90, (uint8_t)(vo == 16 ? 53 : 36 + vo), 110}; S->on_midi(si, m, 3, 0);
        FILE *f = fopen(out, "wb"); if (!f) { perror(out); return 4; }
        int blocks = (int)(44100.f * sec / 128.f) + 1; int16_t b[256]; float o[128];
        for (int i = 0; i < blocks; i++) { S->render_block(si, b, 128); for (int j = 0; j < 128; j++) o[j] = (b[2*j] + b[2*j+1]) / 65536.f; fwrite(o, 4, 128, f); }
        fclose(f); S->destroy_instance(si); n++;
    }
    fprintf(stderr, "rendered %d\n", n);
    return 0;
}
