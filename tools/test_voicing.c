/* sound tests (desktop only, not shipped). usage: test_v13 mc.so
 * - sample-clock tuning: a drum tuned up an octave is about half as long (all three converters)
 * - Crisp 8-Bit hats / crash / ride keep their analog-style envelope length when tuned
 * - every kit's kick and snare differ from every other kit's (no two kits share a kick or a snare)
 * - every kit: all 17 voices finite, below full scale, and audible */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <dlfcn.h>
#include "../common/schwung_api.h"
static plugin_api_v2_t *S;
static int bad = 0;
#define CHECK(c, ...) do { if (!(c)) { printf("FAIL: " __VA_ARGS__); printf("\n"); bad++; } } while (0)
static void hit(int kit, const char *mach, int note, const char *k1, const char *v1, float *out, int len) {
    void *si = S->create_instance(".", "{}"); char t[8]; snprintf(t, 8, "%d", kit); S->set_param(si, "kit", t);
    const char *z[] = {"verb","glue","pump","chorus","lofi","wobble","dust","swell"};
    for (int i = 0; i < 8; i++) S->set_param(si, z[i], "0");
    if (mach) S->set_param(si, "machine", mach);
    if (note == 37) { S->set_param(si, "v02_decay", "300"); S->set_param(si, "v02_tone", "60"); S->set_param(si, "v02_noise", "50"); }   /* a fixed test snare, independent of kit tuning */
    if (k1) S->set_param(si, k1, v1);
    uint8_t m[3] = {0x90, (uint8_t)note, 110}; S->on_midi(si, m, 3, 0);
    int16_t b[256];
    for (int o = 0; o < len; o += 128) { S->render_block(si, b, 128); for (int j = 0; j < 128 && o + j < len; j++) out[o + j] = (b[2*j] + b[2*j+1]) / 65536.f; }
    S->destroy_instance(si);
}
static double t40(const float *x, int n) {           /* ms until the 10 ms RMS falls 40 dB under its peak */
    double pk = 0, e[2000]; int nb = n / 441; if (nb > 2000) nb = 2000;
    for (int b = 0; b < nb; b++) { double s = 0; for (int i = 0; i < 441; i++) s += x[b * 441 + i] * x[b * 441 + i]; e[b] = sqrt(s / 441); if (e[b] > pk) pk = e[b]; }
    int last = 0; for (int b = 0; b < nb; b++) if (e[b] > pk * 0.01) last = b;
    return last * 10.0;
}
int main(int c, char **v) {
    (void)c; void *h = dlopen(v[1], RTLD_NOW); if (!h) { puts(dlerror()); return 1; }
    S = ((plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2"))(NULL);
    const int L = 44100 * 3; float *a = malloc(L * 4), *b = malloc(L * 4);
    const char *mach[3] = {"Warm 8-Bit", "Crisp 8-Bit", "Clean 11-Bit"};
    for (int mi = 0; mi < 3; mi++) {
        hit(9, mach[mi], 37, "v02_tune", "0", a, L); hit(9, mach[mi], 37, "v02_tune", "12", b, L);
        double r = t40(b, L) / t40(a, L);
        printf("%-14s snare +12 st: length x%.2f (sample clock: ~0.5)\n", mach[mi], r);
        CHECK(r > 0.35 && r < 0.7, "%s snare tune does not shorten it (x%.2f)", mach[mi], r);
        hit(9, mach[mi], 42, 0, 0, a, L); hit(9, mach[mi], 42, "v07_tune", "-12", b, L);
        r = t40(b, L) / t40(a, L);
        printf("%-14s low tom -12 st: length x%.2f (sample clock: ~2)\n", mach[mi], r);
        CHECK(r > 1.4, "%s tom tune down does not lengthen it (x%.2f)", mach[mi], r);
    }
    hit(2, "Crisp 8-Bit", 49, 0, 0, a, L); hit(2, "Crisp 8-Bit", 49, "v14_tune", "7", b, L);
    { double r = t40(b, L) / t40(a, L); printf("Crisp crash +7 st: length x%.2f (analog envelope: ~1)\n", r); CHECK(r > 0.85 && r < 1.15, "Crisp crash length follows tune (x%.2f)", r); }
    /* every kit's kick / snare is its own */
    static float K[21][8192], N[21][8192];
    for (int k = 0; k < 21; k++) { hit(k, 0, 36, 0, 0, K[k], 8192); hit(k, 0, 37, 0, 0, N[k], 8192); }
    int same = 0;
    for (int i = 0; i < 21; i++) for (int j = i + 1; j < 21; j++) {
        double dk = 0, dn = 0, ek = 0, en = 0;
        for (int s = 0; s < 8192; s++) { dk += fabs(K[i][s] - K[j][s]); dn += fabs(N[i][s] - N[j][s]); ek += fabs(K[i][s]); en += fabs(N[i][s]); }
        if (dk < ek * 0.05 || dn < en * 0.05) { same++; printf("kits %d and %d share a kick or snare\n", i + 1, j + 1); }
    }
    printf("kick / snare pairs that are (nearly) identical across the 21 kits: %d\n", same); CHECK(same == 0, "identical kick/snare");
    int quiet = 0, hot = 0, nanc = 0;
    for (int k = 0; k < 21; k++) for (int n = 0; n < 17; n++) {
        hit(k, 0, n == 16 ? 53 : 36 + n, 0, 0, a, 44100); double pk = 0;
        for (int s = 0; s < 44100; s++) { if (!isfinite(a[s])) nanc++; if (fabs(a[s]) > pk) pk = fabs(a[s]); }
        if (pk < 0.02) quiet++;
        if (pk > 0.99) hot++;
    }
    printf("%d voice hits: silent %d, clipping %d, non-finite samples %d\n", 21 * 17, quiet, hot, nanc); CHECK(!quiet && !hot && !nanc, "voice levels");
    printf("%s\n", bad ? "VOICING TESTS FAILED" : "VOICING TESTS PASSED"); return bad;
}
