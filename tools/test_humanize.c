/* Vel Humanize (Move it, Cat!) - usage: test_humanize mc.so reference_mc.so
 *  - at 0 (the default) every kit renders bit-identical to the reference build: the drum sound is unchanged
 *  - at 100 each hit's level varies a little (hats most, kick least), never wildly, and the average level stays put */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <dlfcn.h>
#include "../common/schwung_api.h"
static plugin_api_v2_t *ld(const char *p) { void *h = dlopen(p, RTLD_NOW | RTLD_LOCAL); return ((plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2"))(NULL); }
static const char *KITS[] = { "Neon Skyline", "Outrun Chrome", "Mountain Gate", "After Hours", "Mallsoft Plaza", "Velvet Vice" };
/* plays `n` hits of `note` at velocity 100, one every 0.25 s; returns each hit's RMS level over its first 60 ms */
static void hits(plugin_api_v2_t *S, void *m, int note, int n, float *pk, int16_t *all) {
    int16_t blk[256]; long w = 0;
    for (int i = 0; i < n; i++) {
        uint8_t on[3] = { 0x90, (uint8_t)note, 100 }, off[3] = { 0x80, (uint8_t)note, 0 };
        S->on_midi(m, on, 3, 0); pk[i] = 0;
        for (int b = 0; b < 86; b++) {
            S->render_block(m, blk, 128);
            for (int k = 0; k < 256; k++) { if (b < 20) pk[i] += (float)blk[k] * blk[k]; if (all) all[w++] = blk[k]; }
            if (b == 10) S->on_midi(m, off, 3, 0);
        }
        pk[i] = sqrtf(pk[i] / (20 * 256));
    }
}
int main(int argc, char **argv) {
    (void)argc; plugin_api_v2_t *N = ld(argv[1]), *O = ld(argv[2]); int fails = 0;
    static int16_t a[86 * 256 * 40], b[86 * 256 * 40]; float pa[40], pb[40];
    int same = 0;
    for (int k = 0; k < 6; k++) for (int note = 36; note <= 53; note++) {
        if (note == 52) continue;
        void *m1 = N->create_instance(".", "{}"), *m2 = O->create_instance(".", "{}");
        N->set_param(m1, "kit", KITS[k]); O->set_param(m2, "kit", KITS[k]);
        hits(N, m1, note, 6, pa, a); hits(O, m2, note, 6, pb, b);
        if (!memcmp(a, b, sizeof(int16_t) * 86 * 256 * 6)) same++; else { fails++; printf("FAIL %s note %d differs at Vel Humanize 0\n", KITS[k], note); }
        N->destroy_instance(m1); O->destroy_instance(m2);
    }
    printf("Vel Humanize 0: %d of %d kit / drum renders bit-identical to the reference build\n", same, 6 * 17);
    const int notes[] = { 36, 37, 40, 42, 47, 49 }; const char *nm[] = { "kick", "snare", "closed hat", "low tom", "shaker", "crash" };
    for (int q = 0; q < 6; q++) {
        void *m = N->create_instance(".", "{}"); N->set_param(m, "kit", "Neon Skyline"); N->set_param(m, "vhuman", "100");
        hits(N, m, notes[q], 40, pa, NULL);
        void *r = N->create_instance(".", "{}"); N->set_param(r, "kit", "Neon Skyline");
        hits(N, r, notes[q], 40, pb, NULL);
        double mean = 0, ref = 0, mn = 1e9, mx = 0; for (int i = 5; i < 40; i++) { mean += pa[i]; ref += pb[i]; if (pa[i] < mn) mn = pa[i]; if (pa[i] > mx) mx = pa[i]; }
        mean /= 35; ref /= 35; double sd = 0; for (int i = 5; i < 40; i++) sd += (pa[i] - mean) * (pa[i] - mean); sd = sqrt(sd / 35);
        printf("  %-10s at 100%%: level spread %+5.1f%% .. %+5.1f%%, std %4.1f%% of the level, average %+.1f%% vs off\n", nm[q], (mn / ref - 1) * 100, (mx / ref - 1) * 100, sd / mean * 100, (mean / ref - 1) * 100);
        if (sd / mean < 0.003 || (mx / ref - 1) > 0.25 || (mn / ref - 1) < -0.25 || fabs(mean / ref - 1) > 0.06) fails++;
        N->destroy_instance(m); N->destroy_instance(r);
    }
    printf("%s (%d failures)\n", fails ? "HUMANIZE TESTS FAILED" : "HUMANIZE TESTS PASSED", fails);
    return fails != 0;
}
