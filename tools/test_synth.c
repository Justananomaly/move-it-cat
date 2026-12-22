/* Move it, Cat! robustness: every kit at extreme params, swell held/stuck, decay to silence, param fuzz */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <dlfcn.h>
#include "../common/schwung_api.h"
int main(int argc, char **argv) {
    void *h = dlopen(argv[1], RTLD_NOW); if (!h) { puts(dlerror()); return 1; }
    plugin_api_v2_t *S = ((plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2"))(NULL);
    int16_t blk[256]; int problems = 0;
    const char *ext[][2] = {{"tune","12"},{"decay","400"},{"drive","100"},{"tone","0"},{"verb","100"},{"gate","2000"},{"size","100"},
        {"chorus","100"},{"chrate","100"},{"lofi","100"},{"wobble","100"},{"dust","100"},{"width","0"},{"volume","100"},
        {"glue","100"},{"pump","100"},{"pumprel","40"},{"predelay","80"},{"swell","100"},{"swelltone","100"}};
    for (int k = 0; k < 10; k++) {
        void *si = S->create_instance(".", "{}");
        char t[8]; snprintf(t, 8, "%d", k); S->set_param(si, "kit", t);
        for (int e = 0; e < 20; e++) S->set_param(si, ext[e][0], ext[e][1]);
        for (int v = 0; v < 17; v++) {
            char key[32];
            snprintf(key, 32, "v%02d_tune", v + 1); S->set_param(si, key, (v & 1) ? "24" : "-24");
            snprintf(key, 32, "v%02d_decay", v + 1); S->set_param(si, key, (v & 1) ? "4000" : "5");
            snprintf(key, 32, "v%02d_sweep", v + 1); S->set_param(si, key, "100");
            snprintf(key, 32, "v%02d_noise", v + 1); S->set_param(si, key, (v & 2) ? "100" : "0");
            snprintf(key, 32, "v%02d_tone", v + 1); S->set_param(si, key, (v & 4) ? "100" : "0");
        }
        int peak = 0;
        uint8_t son[3] = {0x90, 52, 127};
        S->on_midi(si, son, 3, 0);     /* swell left hanging on purpose: safety release must end it */
        for (int b = 0; b < 3000; b++) {
            if (b % 37 == 0) for (int v = 0; v < 17; v++) { uint8_t m[3] = {0x90, (uint8_t)(36 + v), (uint8_t)(1 + (b * 7 + v) % 127)}; S->on_midi(si, m, 3, 0); }
            S->render_block(si, blk, 128);
            for (int i = 0; i < 256; i++) if (abs(blk[i]) > peak) peak = abs(blk[i]);
        }
        S->set_param(si, "dust", "0"); S->set_param(si, "gate", "280");
        { uint8_t off[3] = {0xB0, 120, 0}; S->on_midi(si, off, 3, 0); }   /* all sound off: only FX tails remain */
        int tail = 0;
        for (int b = 0; b < 6000; b++) { S->render_block(si, blk, 128); if (b > 5000) for (int i = 0; i < 256; i++) if (abs(blk[i]) > tail) tail = abs(blk[i]); }
        printf("kit %d extreme: peak %d, residual after 15 s %d\n", k + 1, peak, tail);
        if (tail > 40) problems++;
        S->destroy_instance(si);
    }
    void *si = S->create_instance(".", "{}");
    const char *keys[] = {"kit","volume","tune","v05_decay","v14_pan","gate","state","preset","audition","bogus","v16_noise","lofi","glue","pump","swell"};
    const char *vals[] = {"-1","0","7","99999","Laser Cat","x","","{\"kit\":3,\"v01_decay\":900}","15","0.4","-50","Neon Nights"};
    srand(3);
    for (int i = 0; i < 30000; i++) {
        S->set_param(si, keys[rand() % 15], vals[rand() % 12]);
        if (i % 30 == 0) { uint8_t m[3] = {(uint8_t)(rand() & 1 ? 0x90 : 0x80), (uint8_t)(rand() % 128), (uint8_t)(rand() % 128)}; S->on_midi(si, m, 3, 0); S->render_block(si, blk, 128); }
        char b[20000]; S->get_param(si, keys[rand() % 15], b, sizeof b);
    }
    char sm[16]; S->get_param(si, "state", sm, sizeof sm);
    printf("fuzz ok; problems=%d\n", problems);
    return problems;
}
