/* Vel Humanize (Move it, Cat!) - usage: test_humanize mc.so reference_mc.so [hat07|b8|b141|b142|b143]   (b141: the reference is the 1.4.0 build - only the toms differ; b143: the reference is the 1.4.2 build - only the toms differ (4 semitones lower); b142: the reference is the 1.4.1 build - only the hats and toms differ, now Level 15)
 *  - at 0 (the default) every kit renders bit-identical to the reference build (closed hat: 30%% quieter): the drum sound is unchanged
 *  - at 100 each hit's level varies a little (hats most, kick least), never wildly, and the average level stays put */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <dlfcn.h>
#include "../common/schwung_api.h"
static plugin_api_v2_t *ld(const char *p) { void *h = dlopen(p, RTLD_NOW | RTLD_LOCAL); return ((plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2"))(NULL); }
static const char *KITS[] = { "Neon Skyline", "Hexagon Sunset", "Outrun Chrome", "Palm Vice", "Darkwave Drive", "Mallsoft Plaza", "Tape Odyssey", "Laser Cat", "Velvet Vice", "Speedboat Dusk", "Moon Caller",
                              "Autodrive", "Sunset Kids", "Endless Summer", "After Hours", "Mountain Gate", "MN Dark Pulse", "MN Midnight Run", "MN Chrome Cruise", "MN Turbo Ghost", "MN Neon Syncopate" };
#define NK 21
/* b8 (1.4 final): the kicks of these six kits (Neon Skyline, Hexagon Sunset, Darkwave Drive, Laser Cat, Sunset Kids, Mountain Gate) and the crash / ride
   of EVERY kit were redesigned on purpose; everything else must still render bit-identical to the b7 reference */
static int kick2(int k) { return k == 0 || k == 1 || k == 4 || k == 7 || k == 12 || k == 15; }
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
    plugin_api_v2_t *N = ld(argv[1]), *O = ld(argv[2]); int fails = 0;
    int hat07 = argc > 3 && !strcmp(argv[3], "hat07"), b8 = argc > 3 && !strcmp(argv[3], "b8"), b141 = argc > 3 && !strcmp(argv[3], "b141"), b142 = argc > 3 && !strcmp(argv[3], "b142"), b143 = argc > 3 && !strcmp(argv[3], "b143");   /* optional 3rd argument: the reference is a 1.3 build (closed hat x0.7); otherwise every drum must be bit-identical */
    static int16_t a[86 * 256 * 40], b[86 * 256 * 40]; float pa[40], pb[40];
    int same = 0, changed = 0, total = 0;
    for (int k = 0; k < NK; k++) for (int note = 36; note <= 53; note++) {
        if (note == 52) continue;
        void *m1 = N->create_instance(".", "{}"), *m2 = O->create_instance(".", "{}");
        N->set_param(m1, "kit", KITS[k]); O->set_param(m2, "kit", KITS[k]); total++;
        hits(N, m1, note, 6, pa, a); hits(O, m2, note, 6, pb, b);
        if (note == 40 && hat07) {   /* vs a 1.3 reference only: every kit's closed hat is 30% quieter (level x 0.7) - the one intended change to the vintage kits */
            double r = 0; for (int i = 0; i < 6; i++) r += pa[i] / (pb[i] + 1e-9); r /= 6;
            if (r > 0.60 && r < 0.86) same++;   /* kits with a lot of bus glue squash the change a little */
            else { fails++; printf("FAIL %s closed hat is x%.2f of the reference (want ~0.70)\n", KITS[k], r); }
        } else if (b8 && (note == 49 || note == 53 || (note == 36 && kick2(k)))) {     /* an intended redesign: it must really have changed (and not be silent) */
            long en = 0; for (int i = 0; i < 86 * 256 * 6; i++) en += (long)a[i] * a[i] > 0;
            if (memcmp(a, b, sizeof(int16_t) * 86 * 256 * 6) && en > 20000) changed++; else { fails++; printf("FAIL %s note %d should have changed (or is silent)\n", KITS[k], note); }
        } else if (b141 && note >= 42 && note <= 45) {     /* 1.4.1: the four toms of EVERY kit are tuned +4 semitones - they must really have changed (and not be silent) */
            long en = 0; for (int i = 0; i < 86 * 256 * 6; i++) en += (long)a[i] * a[i] > 0;
            if (memcmp(a, b, sizeof(int16_t) * 86 * 256 * 6) && en > 20000) changed++; else { fails++; printf("FAIL %s tom (note %d) should have changed (or is silent)\n", KITS[k], note); }
        } else if (b143 && note >= 42 && note <= 45) {     /* 1.4.3: the four toms of EVERY kit are tuned 4 semitones lower than in 1.4.2: they must really have changed (and not be silent) */
            long en = 0; for (int i = 0; i < 86 * 256 * 6; i++) en += (long)a[i] * a[i] > 0;
            if (memcmp(a, b, sizeof(int16_t) * 86 * 256 * 6) && en > 20000) changed++; else { fails++; printf("FAIL %s tom (note %d) should have changed (or is silent)\n", KITS[k], note); }
        } else if (b142 && note >= 40 && note <= 45) {     /* 1.4.2: the closed + open hat and the four toms of EVERY kit now default to Level 15: they must have changed, and be quieter */
            double r = 0; for (int i = 0; i < 6; i++) r += pa[i] / (pb[i] + 1e-9); r /= 6;
            if (memcmp(a, b, sizeof(int16_t) * 86 * 256 * 6) && r < 0.97) changed++; else { fails++; printf("FAIL %s note %d is x%.2f of 1.4.1 (want quieter)\n", KITS[k], note, r); }
        } else if (!memcmp(a, b, sizeof(int16_t) * 86 * 256 * 6)) same++; else { fails++; printf("FAIL %s note %d differs at Vel Humanize 0\n", KITS[k], note); }
        N->destroy_instance(m1); O->destroy_instance(m2);
    }
    if (b143) printf("1.4.3 vs the 1.4.2 reference, all %d kits: %d of %d kit / drum renders bit-identical, %d intended changes (the 4 toms of every kit, 4 semitones lower) all changed\n", NK, same, total - changed, changed);
    else if (b142) printf("1.4.2 vs the 1.4.1 reference, all %d kits: %d of %d kit / drum renders bit-identical, %d intended changes (closed hat, open hat and the 4 toms of every kit, now Level 15) all changed\n", NK, same, total - changed, changed);
    else if (b141) printf("1.4.1 vs the 1.4.0 reference, all %d kits: %d of %d kit / drum renders bit-identical, %d intended changes (the 4 toms of every kit) all changed\n", NK, same, total - changed, changed);
    else if (b8) printf("b8 vs the b7 reference, all %d kits: %d of %d kit / drum renders bit-identical, %d intended redesigns (crash + ride of every kit, kick of 6 kits) all changed\n", NK, same, total - changed, changed);
    else printf("Vel Humanize 0: %d of %d kit / drum renders bit-identical to the reference build%s\n", same, total, hat07 ? " (closed hat: 30% quieter)" : "");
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
