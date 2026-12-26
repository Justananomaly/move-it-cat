/* 1.4.1 tom tuning (usage: test_tomtune mc.so reference_mc.so): every kit's four toms (low / mid / high / floor) are tuned +4 semitones from their
 * 1.4.0 values. Against a 1.4.0 reference build this proves it exactly:
 *   - the new default tune of each tom is the reference's default + 4 (all 21 kits x 4 toms), inside the -24..+24 range
 *   - the new engine with that tom's tune put back to the old value renders bit-identical to the reference's default tom, so the change is
 *     exactly +4 semitones and nothing else
 *   - at the new default the tom really is higher: its main frequency after the pitch dive is about x1.26 that of 1.4.0
 * Without a reference (both arguments the same file) the test is skipped. */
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
#define NS (128 * 60)
static void hit(plugin_api_v2_t *S, void *m, int note, int16_t *out) {
    int16_t blk[256]; uint8_t on[3] = { 0x90, (uint8_t)note, 100 }, off[3] = { 0x80, (uint8_t)note, 0 }; int w = 0;
    S->on_midi(m, on, 3, 0);
    for (int b = 0; b < 60; b++) { S->render_block(m, blk, 128); for (int k = 0; k < 256; k += 2) out[w++] = blk[k]; if (b == 8) S->on_midi(m, off, 3, 0); }
}
/* strongest frequency (40-700 Hz, 2 Hz steps, Hann window) of the part of the hit after the pitch dive (40 ms to the end of the render) */
static double peak_hz(const int16_t *x) {
    int lo = 40 * 44100 / 1000, n = NS - lo; double best = 0, bf = 0;
    for (double f = 40; f <= 700; f += 2) {
        double re = 0, im = 0, w = 2 * M_PI * f / 44100;
        for (int i = 0; i < n; i++) { double h = 0.5 - 0.5 * cos(2 * M_PI * i / (n - 1)), v = x[lo + i] * h; re += v * cos(w * i); im -= v * sin(w * i); }
        double p = re * re + im * im; if (p > best) { best = p; bf = f; }
    }
    return bf;
}
int main(int argc, char **argv) {
    if (argc < 3 || !strcmp(argv[1], argv[2])) { printf("tom tuning: skipped (needs a 1.4.0 reference build as the second argument)\n"); return 0; }
    plugin_api_v2_t *N = ld(argv[1]), *O = ld(argv[2]); int fails = 0, checks = 0, higher = 0; double rmin = 9, rmax = 0;
    static int16_t a[NS], b[NS]; const char *TN[] = { "low tom", "mid tom", "high tom", "floor tom" };
    for (int k = 0; k < NK; k++) for (int t = 0; t < 4; t++) {
        int note = 42 + t; char key[16]; snprintf(key, sizeof key, "v%02d_tune", 7 + t);
        void *mn = N->create_instance(".", "{}"), *mo = O->create_instance(".", "{}"); char vn[32], vo[32];
        N->set_param(mn, "kit", KITS[k]); O->set_param(mo, "kit", KITS[k]);
        N->get_param(mn, key, vn, sizeof vn); O->get_param(mo, key, vo, sizeof vo); int tn = atoi(vn), to = atoi(vo); checks++;
        if (tn != to + 4 || tn < -24 || tn > 24) { fails++; printf("FAIL %s %s: default tune %d, reference %d (want %d, within -24..24)\n", KITS[k], TN[t], tn, to, to + 4); }
        hit(N, mn, note, a); hit(O, mo, note, b);
        if (!memcmp(a, b, sizeof a)) { fails++; printf("FAIL %s %s renders the same as 1.4.0\n", KITS[k], TN[t]); }
        { double fa = peak_hz(a), fb = peak_hz(b), r = fb > 0 ? fa / fb : 0; checks++;   /* +4 semitones = x1.26 */
          if (r >= 1.12 && r <= 1.45) { higher++; if (r < rmin) rmin = r; if (r > rmax) rmax = r; } else { fails++; printf("FAIL %s %s: main frequency %.0f Hz vs %.0f Hz in 1.4.0 = x%.2f (want about x1.26)\n", KITS[k], TN[t], fa, fb, r); } }
        N->destroy_instance(mn);
        mn = N->create_instance(".", "{}"); N->set_param(mn, "kit", KITS[k]);   /* a fresh instance (no reverb tail / noise state left from the hit above) */
        snprintf(vn, sizeof vn, "%d", to); N->set_param(mn, key, vn);          /* put the old tune back: must be the 1.4.0 sound, bit for bit */
        hit(N, mn, note, a); checks++;
        if (memcmp(a, b, sizeof a)) { fails++; printf("FAIL %s %s with the old tune put back differs from 1.4.0\n", KITS[k], TN[t]); }
        N->destroy_instance(mn); O->destroy_instance(mo);
    }
    printf("tom tuning: %d checks (21 kits x 4 toms): every default is the 1.4.0 value + 4 semitones, within range, about a major third higher (x%.2f .. x%.2f measured, %d of 84; +4 semitones = x1.26), and exactly 1.4.0 when put back - %d failures\n", checks, rmin, rmax, higher, fails);
    printf("%s\n", fails ? "TOM TUNING TESTS FAILED" : "TOM TUNING TESTS PASSED");
    return fails != 0;
}
