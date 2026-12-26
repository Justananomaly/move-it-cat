/* 1.4.3 tom tuning (usage: test_v143 mc.so reference_mc.so, the reference being the 1.4.2 build): every kit's four toms (low / mid / high / floor) are tuned
 * 4 semitones LOWER than in 1.4.2 - their 1.4.0 tuning again. For all 21 kits it proves:
 *   - the default Tune of each of the 84 toms is the 1.4.2 value - 4 (inside -24..+24), and EVERYTHING else is as in 1.4.2: every other setting of every
 *     voice and every global default, so the hat / tom Level 15 of 1.4.2 is untouched
 *   - with a tom's Tune put back to its 1.4.2 value the new engine renders that tom bit for bit as 1.4.2, so the change is exactly the tuning and nothing else
 *   - at the new default each tom really is lower: its main frequency after the pitch dive is about x0.79 that of 1.4.2 (-4 semitones)
 *   - saved sets: a set that never touched a tom's Tune plays the new, lower default; one that set the Tune itself keeps its value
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
static const char *VP[] = { "tune", "decay", "tone", "level", "pan", "verb", "sweep", "noise", "tape", "lofi" };
static const char *GL[] = { "volume", "tune", "decay", "drive", "tone", "width", "velsens", "verb", "gate", "size", "chorus", "chrate", "lofi", "wobble", "dust", "glue", "pump", "pumprel", "predelay", "swell", "swelltone", "machine", "tompitch", "vhuman", "clapstack" };
#define NK 21
#define NS (128 * 60)
static int is_tom(int v) { return v >= 6 && v <= 9; }          /* voice index 0-based: ... LTOM MTOM HTOM FTOM */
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
    if (argc < 3 || !strcmp(argv[1], argv[2])) { printf("1.4.3 tom tuning: skipped (needs the 1.4.2 build as the second argument)\n"); return 0; }
    plugin_api_v2_t *N = ld(argv[1]), *O = ld(argv[2]); int fails = 0, checks = 0, lower = 0, lowered = 0; double rmin = 9, rmax = 0;
    static int16_t a[NS], b[NS]; char vn[64], vo[64], key[32]; const char *TN[] = { "low tom", "mid tom", "high tom", "floor tom" };
    for (int k = 0; k < NK; k++) {
        void *mn = N->create_instance(".", "{}"), *mo = O->create_instance(".", "{}");
        N->set_param(mn, "kit", KITS[k]); O->set_param(mo, "kit", KITS[k]);
        for (int g = 0; g < (int)(sizeof GL / sizeof *GL); g++) { N->get_param(mn, GL[g], vn, sizeof vn); O->get_param(mo, GL[g], vo, sizeof vo); checks++;
            if (strcmp(vn, vo)) { fails++; printf("FAIL %s global %s: %s vs %s in 1.4.2\n", KITS[k], GL[g], vn, vo); } }
        for (int v = 0; v < 17; v++) for (int p = 0; p < 10; p++) {
            snprintf(key, sizeof key, "v%02d_%s", v + 1, VP[p]); N->get_param(mn, key, vn, sizeof vn); O->get_param(mo, key, vo, sizeof vo);
            int nn = atoi(vn), oo = atoi(vo), want = (p == 0 && is_tom(v)) ? oo - 4 : oo; checks++;
            if (nn != want || (p == 0 && (nn < -24 || nn > 24))) { fails++; printf("FAIL %s %s: %d, 1.4.2 had %d (want %d, within -24..24)\n", KITS[k], key, nn, oo, want); }
            else if (p == 0 && is_tom(v)) lowered++;
        }
        N->destroy_instance(mn); O->destroy_instance(mo);
        for (int t = 0; t < 4; t++) {
            int note = 42 + t; snprintf(key, sizeof key, "v%02d_tune", 7 + t);
            mn = N->create_instance(".", "{}"); mo = O->create_instance(".", "{}"); N->set_param(mn, "kit", KITS[k]); O->set_param(mo, "kit", KITS[k]);
            O->get_param(mo, key, vo, sizeof vo);
            hit(N, mn, note, a); hit(O, mo, note, b); checks++;
            if (!memcmp(a, b, sizeof a)) { fails++; printf("FAIL %s %s renders the same as 1.4.2\n", KITS[k], TN[t]); }
            { double fa = peak_hz(a), fb = peak_hz(b), r = fb > 0 ? fa / fb : 0; checks++;          /* -4 semitones = x0.794 */
              if (r >= 0.69 && r <= 0.90) { lower++; if (r < rmin) rmin = r; if (r > rmax) rmax = r; } else { fails++; printf("FAIL %s %s: main frequency %.0f Hz vs %.0f Hz in 1.4.2 = x%.2f (want about x0.79)\n", KITS[k], TN[t], fa, fb, r); } }
            N->destroy_instance(mn); O->destroy_instance(mo);
            mn = N->create_instance(".", "{}"); mo = O->create_instance(".", "{}"); N->set_param(mn, "kit", KITS[k]); O->set_param(mo, "kit", KITS[k]);   /* fresh instances: no reverb tail / noise state left from the hits above */
            N->set_param(mn, key, vo);                                                                                      /* put the 1.4.2 tune back: must be 1.4.2 bit for bit */
            hit(N, mn, note, a); hit(O, mo, note, b); checks++;
            if (memcmp(a, b, sizeof a)) { fails++; printf("FAIL %s %s with the 1.4.2 tune put back differs from 1.4.2\n", KITS[k], TN[t]); }
            N->destroy_instance(mn); O->destroy_instance(mo);
        }
    }
    {   /* saved sets: only what you changed is stored */
        void *mo = O->create_instance(".", "{}"), *mn = N->create_instance(".", "{}"); static char st[65536]; char b1[64], b2[64];
        O->set_param(mo, "kit", "Hexagon Sunset"); O->set_param(mo, "v07_tune", "9"); O->get_param(mo, "state", st, sizeof st); N->set_param(mn, "state", st);
        N->get_param(mn, "v07_tune", b1, sizeof b1); N->get_param(mn, "v08_tune", b2, sizeof b2); O->get_param(mo, "v08_tune", vo, sizeof vo); checks += 2;
        if (atoi(b1) != 9) { fails++; printf("FAIL a low-tom Tune you set yourself (9) became %s\n", b1); }
        if (atoi(b2) != atoi(vo) - 4) { fails++; printf("FAIL an untouched mid-tom Tune is %s (want the new default %d)\n", b2, atoi(vo) - 4); }
        N->destroy_instance(mn); O->destroy_instance(mo);
    }
    printf("1.4.3 toms: %d checks (21 kits): %d tom tunes are the 1.4.2 value - 4 and nothing else moved; %d of 84 toms measure x%.2f .. x%.2f of 1.4.2's main frequency (-4 semitones = x0.79); the 1.4.2 tunes put back sound exactly like 1.4.2 - %d failures\n", checks, lowered, lower, rmin, rmax, fails);
    printf("%s\n", fails ? "1.4.3 TOM TESTS FAILED" : "1.4.3 TOM TESTS PASSED");
    return fails != 0;
}
