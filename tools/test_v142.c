/* 1.4.2 default levels (usage: test_v142 mc.so reference_mc.so, the reference being the 1.4.1 build): the DEFAULT Level of every kit's closed hat, open hat and
 * four toms (low / mid / high / floor) is 15 (%). Proves, for all 21 kits:
 *   - every setting of every voice and every global default is the 1.4.1 value, except those 6 levels (21 x 6 = 126 values), which are all 15
 *   - with a voice's Level put back to its 1.4.1 value the new engine renders that hat / tom bit for bit as 1.4.1 (so nothing but the level changed)
 *   - at the new default each of them really is quieter than in 1.4.1 (RMS of the hit at most 0.97 of it) - the measured loudness is printed
 *   - saved sets: a set that never touched a hat / tom level plays the new default; one that set the level itself keeps it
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
#define NEW_LEVEL 15
static int is_hat_or_tom(int v) { return v >= 4 && v <= 9; }          /* voice index 0-based: kick snare clap rim CHAT OHAT LTOM MTOM HTOM FTOM ... */
static void hit(plugin_api_v2_t *S, void *m, int note, int16_t *out) {
    int16_t blk[256]; uint8_t on[3] = { 0x90, (uint8_t)note, 100 }, off[3] = { 0x80, (uint8_t)note, 0 }; int w = 0;
    S->on_midi(m, on, 3, 0);
    for (int b = 0; b < 60; b++) { S->render_block(m, blk, 128); for (int k = 0; k < 256; k += 2) out[w++] = blk[k]; if (b == 8) S->on_midi(m, off, 3, 0); }
}
static double rms(const int16_t *x) { double p = 0; for (int i = 0; i < NS; i++) p += (double)x[i] * x[i]; return sqrt(p / NS); }
int main(int argc, char **argv) {
    if (argc < 3 || !strcmp(argv[1], argv[2])) { printf("1.4.2 levels: skipped (needs the 1.4.1 build as the second argument)\n"); return 0; }
    plugin_api_v2_t *N = ld(argv[1]), *O = ld(argv[2]); int fails = 0, checks = 0, changedLevels = 0, quieter = 0; double rmin = 9, rmax = 0;
    static int16_t a[NS], b[NS]; char vn[64], vo[64], key[32];
    for (int k = 0; k < NK; k++) {
        void *mn = N->create_instance(".", "{}"), *mo = O->create_instance(".", "{}");
        N->set_param(mn, "kit", KITS[k]); O->set_param(mo, "kit", KITS[k]);
        for (int g = 0; g < (int)(sizeof GL / sizeof *GL); g++) { N->get_param(mn, GL[g], vn, sizeof vn); O->get_param(mo, GL[g], vo, sizeof vo); checks++;
            if (strcmp(vn, vo)) { fails++; printf("FAIL %s global %s: %s vs %s in 1.4.1\n", KITS[k], GL[g], vn, vo); } }
        for (int v = 0; v < 17; v++) for (int p = 0; p < 10; p++) {
            snprintf(key, sizeof key, "v%02d_%s", v + 1, VP[p]); N->get_param(mn, key, vn, sizeof vn); O->get_param(mo, key, vo, sizeof vo);
            int nn = atoi(vn), oo = atoi(vo), want = (p == 3 && is_hat_or_tom(v)) ? NEW_LEVEL : oo; checks++;
            if (nn != want) { fails++; printf("FAIL %s %s: %d, 1.4.1 had %d (want %d)\n", KITS[k], key, nn, oo, want); }
            else if (p == 3 && is_hat_or_tom(v)) changedLevels++;
        }
        for (int v = 4; v <= 9; v++) {                                   /* the six: renders */
            int note = 36 + v; snprintf(key, sizeof key, "v%02d_level", v + 1);
            hit(N, mn, note, a); hit(O, mo, note, b); double r = rms(b) > 0 ? rms(a) / rms(b) : 0; checks++;
            if (r > 0 && r <= 0.97 && memcmp(a, b, sizeof a)) { quieter++; if (r < rmin) rmin = r; if (r > rmax) rmax = r; }
            else { fails++; printf("FAIL %s note %d: RMS is x%.2f of 1.4.1 (want quieter)\n", KITS[k], note, r); }
            N->destroy_instance(mn); mn = N->create_instance(".", "{}"); N->set_param(mn, "kit", KITS[k]);   /* fresh instance: no reverb tail from the hit above */
            O->destroy_instance(mo); mo = O->create_instance(".", "{}"); O->set_param(mo, "kit", KITS[k]);
            O->get_param(mo, key, vo, sizeof vo); N->set_param(mn, key, vo);                                  /* put the 1.4.1 level back: must be 1.4.1 bit for bit */
            hit(N, mn, note, a); hit(O, mo, note, b); checks++;
            if (memcmp(a, b, sizeof a)) { fails++; printf("FAIL %s note %d with the 1.4.1 level put back differs from 1.4.1\n", KITS[k], note); }
            N->destroy_instance(mn); mn = N->create_instance(".", "{}"); N->set_param(mn, "kit", KITS[k]);
            O->destroy_instance(mo); mo = O->create_instance(".", "{}"); O->set_param(mo, "kit", KITS[k]);
        }
        N->destroy_instance(mn); O->destroy_instance(mo);
    }
    {   /* saved sets: only what you changed is stored */
        void *mo = O->create_instance(".", "{}"), *mn = N->create_instance(".", "{}"); static char st[65536]; char b1[64], b2[64];
        O->set_param(mo, "kit", "Hexagon Sunset"); O->set_param(mo, "v05_level", "20"); O->get_param(mo, "state", st, sizeof st); N->set_param(mn, "state", st);
        N->get_param(mn, "v05_level", b1, sizeof b1); N->get_param(mn, "v06_level", b2, sizeof b2); O->get_param(mo, "v06_level", vo, sizeof vo); checks += 2;
        if (atoi(b1) != 20) { fails++; printf("FAIL a closed hat level you set yourself (20) became %s\n", b1); }
        if (atoi(b2) != NEW_LEVEL) { fails++; printf("FAIL an untouched open hat level is %s (want the new default %d)\n", b2, NEW_LEVEL); }
        N->destroy_instance(mn); O->destroy_instance(mo);
    }
    printf("1.4.2 levels: %d checks (21 kits): %d hat / tom levels are 15 and nothing else moved; %d of 126 are quieter (RMS x%.2f .. x%.2f of 1.4.1); the 1.4.1 levels put back sound exactly like 1.4.1 - %d failures\n", checks, changedLevels, quieter, rmin, rmax, fails);
    printf("%s\n", fails ? "1.4.2 LEVEL TESTS FAILED" : "1.4.2 LEVEL TESTS PASSED");
    return fails != 0;
}
