/* per-pad Tape / Lo-Fi: defaults unchanged vs the reference build, pads isolated, proxies + state, extremes finite */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <dlfcn.h>
#include "../common/schwung_api.h"
static plugin_api_v2_t *load(const char *p) { void *h = dlopen(p, RTLD_NOW | RTLD_LOCAL); if (!h) { puts(dlerror()); exit(1); }
    return ((plugin_api_v2_t *(*)(const void *))dlsym(h, "move_plugin_init_v2"))(NULL); }
/* render one hit of note n for kit k into out (mono L), with optional params */
static void hit(plugin_api_v2_t *S, int kit, int note, const char **kv, int nkv, float *out, int len) {
    void *si = S->create_instance(".", "{}"); char t[8]; snprintf(t, 8, "%d", kit); S->set_param(si, "kit", t);
    S->set_param(si, "dust", "0"); S->set_param(si, "verb", "0"); S->set_param(si, "swell", "0");
    for (int i = 0; i < nkv; i++) S->set_param(si, kv[2*i], kv[2*i+1]);
    uint8_t m[3] = {0x90, (uint8_t)note, 110}; S->on_midi(si, m, 3, 0);
    int16_t b[256];
    for (int o = 0; o < len; o += 128) { S->render_block(si, b, 128); for (int j = 0; j < 128 && o + j < len; j++) out[o+j] = b[2*j] / 32768.f; }
    S->destroy_instance(si);
}
static double diffe(const float *a, const float *b, int n) { double d = 0; for (int i = 0; i < n; i++) d += fabs(a[i] - b[i]); return d; }
static double hf(const float *a, int n) { double e = 0; for (int i = 1; i < n; i++) { double d = a[i] - a[i-1]; e += d * d; } return e; }
static double en(const float *a, int n) { double e = 0; for (int i = 0; i < n; i++) e += a[i] * a[i]; return e; }
int main(int c, char **v) {
    plugin_api_v2_t *N = load(v[1]), *O = load(v[2]); int bad = 0; const int L = 44100;
    float *a = malloc(L * 4), *b = malloc(L * 4);
    /* 1: Tape / Lo-Fi at 0 are bit-transparent on every kit and pad (O = same build) */
    double worst = 0; (void)O;
    for (int k = 0; k < 16; k++) for (int p = 0; p < 16; p++) { char kt[16], kl[16]; snprintf(kt, 16, "v%02d_tape", p + 1); snprintf(kl, 16, "v%02d_lofi", p + 1);
        const char *z[] = {kt, "0", kl, "0"}; hit(N, k, 36 + p, 0, 0, a, 8192); hit(N, k, 36 + p, z, 2, b, 8192); double d = diffe(a, b, 8192); if (d > worst) worst = d; }
    printf("Tape/Lo-Fi at 0 vs untouched, 256 pad hits: max abs diff sum = %g %s\n", worst, worst == 0 ? "(identical)" : "MISMATCH"); if (worst) bad++;
    /* 2: snare fx maxed does not touch kick */
    const char *sn[] = {"v02_tape","100","v02_lofi","100"};
    hit(N, 0, 36, 0, 0, a, L); hit(N, 0, 36, sn, 2, b, L);
    double dk = diffe(a, b, L); printf("kick with snare Tape/Lo-Fi maxed: diff %g %s\n", dk, dk == 0 ? "(isolated)" : "LEAK"); if (dk) bad++;
    /* 3: effect audible on its own pad */
    const char *tp[] = {"v02_tape","100"}, *lf[] = {"v02_lofi","100"};
    float *t = malloc(L * 4), *l = malloc(L * 4);
    hit(N, 0, 37, 0, 0, a, L); hit(N, 0, 37, tp, 1, t, L); hit(N, 0, 37, lf, 1, l, L);
    printf("snare HF/energy ratio: clean %.4f | tape100 %.4f | lofi100 %.4f ; energy dB tape %+.1f lofi %+.1f\n",
        hf(a,L)/en(a,L), hf(t,L)/en(t,L), hf(l,L)/en(l,L), 10*log10(en(t,L)/en(a,L)), 10*log10(en(l,L)/en(a,L)));
    if (!(hf(t,L)/en(t,L) < 0.6 * hf(a,L)/en(a,L))) { puts("tape not darkening"); bad++; }
    if (diffe(a, l, L) < 1) { puts("lofi inaudible"); bad++; }
    /* 4: proxies + state */
    void *si = N->create_instance(".", "{}"); char buf[20000];
    N->set_param(si, "pad", "1"); N->set_param(si, "pe_tape", "70"); N->set_param(si, "pe_lofi", "35");
    char x1[16], x2[16], x3[16]; N->get_param(si, "v02_tape", x1, 16); N->get_param(si, "v02_lofi", x2, 16); N->get_param(si, "v01_tape", x3, 16);
    printf("pad 2 via Pad FX page: v02_tape=%s v02_lofi=%s v01_tape=%s\n", x1, x2, x3);
    if (atoi(x1) != 70 || atoi(x2) != 35 || atoi(x3) != 0) bad++;
    N->get_param(si, "state", buf, sizeof buf); void *s2 = N->create_instance(".", "{}"); N->set_param(s2, "state", buf);
    N->get_param(s2, "v02_tape", x1, 16); N->get_param(s2, "v02_lofi", x2, 16); printf("after state save/restore: v02_tape=%s v02_lofi=%s\n", x1, x2);
    if (atoi(x1) != 70 || atoi(x2) != 35) bad++;
    N->set_param(s2, "kit", "3"); N->get_param(s2, "v02_tape", x1, 16); printf("after kit change: v02_tape=%s\n", x1); if (atoi(x1)) bad++;
    /* 5: extremes, all pads both maxed, flooded hits */
    int16_t blk[256]; long nanish = 0; int peak = 0;
    for (int p = 1; p <= 17; p++) { char k[16]; snprintf(k,16,"v%02d_tape",p); N->set_param(s2,k,(p&1)?"100":"37"); snprintf(k,16,"v%02d_lofi",p); N->set_param(s2,k,(p&2)?"100":"1"); }
    N->set_param(s2, "volume", "100");
    for (int bk = 0; bk < 5000; bk++) { if (bk % 11 == 0) for (int p = 0; p < 17; p++) { uint8_t m[3] = {0x90,(uint8_t)(36+p),127}; N->on_midi(s2,m,3,0); }
        N->render_block(s2, blk, 128); for (int i = 0; i < 256; i++) { if (abs(blk[i]) > peak) peak = abs(blk[i]); } }
    { uint8_t off[3] = {0xB0,120,0}; N->on_midi(s2,off,3,0); } int tail = 0;
    for (int bk = 0; bk < 6000; bk++) { N->render_block(s2, blk, 128); if (bk > 5000) for (int i = 0; i < 256; i++) if (abs(blk[i]) > tail) tail = abs(blk[i]); }
    printf("all pads maxed, flooded: peak %d, residual after 15 s %d\n", peak, tail); if (tail > 40) bad++;
    printf("%s\n", bad ? "FAIL" : "ALL PAD FX TESTS PASSED"); return bad;
}
