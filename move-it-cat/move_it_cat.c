/*
 * Move it, Cat!  1.4.2  -  synthwave / retrowave / darkwave / vaporwave drum machine for Schwung (Ableton Move)
 * Sound generator, plugin API v2. 16 synthesized voices on notes 36-51 (Move drum pads) + ride on 53,
 * a reverse-cymbal swell on note 52 (held: rises until note-off), 16 factory kits tuned by AnomalyCat on three
 * converter characters - Warm 8-Bit, Crisp 8-Bit and Clean 11-Bit (each with its own sample-clock tuning, kick / snare
 * variants; Crisp keeps fixed analog-style cymbal envelopes, Clean adds a wave designer + resonant analog-style low-pass),
 * short gated room on snare/clap/toms (open plate optional), chorus, bus glue, kick-keyed pump on
 * the reverb return, swell and cymbals (never on the kick/snare/clap/toms themselves),
 * drive, lo-fi, tape wobble and vinyl dust.
 * (c) 2026 AnomalyCat. MIT license.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
#include <ctype.h>
#include "../common/schwung_api.h"
#include "params_gen.h"
#include "kits.h"

/* b7: flush-to-zero while rendering. A decaying reverb / filter tail passes through denormal numbers, which are very slow on the CPU
 * (measured: the first seconds of a tail cost 7x more than with flush-to-zero; ARM Cortex-A cores also take a slow path). The mode is switched
 * on at the start of render_block and the caller's state is restored at the end, so the host is never affected. Values below 1e-38
 * are inaudible (-760 dB) and the 16-bit output is bit-identical. */
#if defined(__aarch64__)
typedef unsigned long long fpstate_t;
static inline fpstate_t fp_ftz_on(void) { unsigned long long v; __asm__ volatile("mrs %0, fpcr" : "=r"(v)); __asm__ volatile("msr fpcr, %0" : : "r"(v | (1ULL << 24))); return v; }
static inline void fp_restore(fpstate_t v) { __asm__ volatile("msr fpcr, %0" : : "r"(v)); }
#elif defined(__SSE__)
#include <xmmintrin.h>
typedef unsigned int fpstate_t;
static inline fpstate_t fp_ftz_on(void) { unsigned int v = _mm_getcsr(); _mm_setcsr(v | 0x8040u); return v; }
static inline void fp_restore(fpstate_t v) { _mm_setcsr(v); }
#else
typedef int fpstate_t;
static inline fpstate_t fp_ftz_on(void) { return 0; }
static inline void fp_restore(fpstate_t v) { (void)v; }
#endif

#define SR 44100.0f
#define TWO_PI 6.28318530718f
#define NV 17                /* 16 pad voices (notes 36-51) + ride (note 53) */
#define G_COUNT 26          /* global params incl. kit, machine, tom pitch, velocity humanize and clap stack */
#define VP_COUNT 10                 /* + tape, lo-fi per pad */
#define P_PAD (G_COUNT + NV * VP_COUNT)   /* "Edit Pad" selector; the 8 pe_* proxies follow it */
#define P_PE0 (P_PAD + 1)
#define P_PERESET (P_PE0 + VP_COUNT)   /* "Reset Pad" (momentary) */
#define SWELL_NOTE 52
#define RIDE_NOTE 53
#define RIDE_VOICE 16
enum { P_KIT, P_VOL, P_TUNE, P_DECAY, P_DRIVE, P_TONE, P_WIDTH, P_VELS, P_VERB, P_GATE, P_SIZE,
       P_CHORUS, P_CHRATE, P_LOFI, P_WOBBLE, P_DUST, P_GLUE, P_PUMP, P_PUMPREL, P_PREDELAY, P_SWELL, P_SWTONE, P_MACH, P_TOMP, P_VHUM, P_CSTK };
enum { MACH_WARM, MACH_CRISP, MACH_CLEAN };   /* converter character: Warm 8-Bit, Crisp 8-Bit, Clean 11-Bit */
#define FILL_TOM_CC 102                      /* Play it, Cat! sends its Fill Tom Pitch on this CC */
enum { V_TUNE, V_DECAY, V_TONE, V_LEVEL, V_PAN, V_VERB, V_SWEEP, V_NOISE, V_TAPE, V_LOFI };
enum { M_KICK, M_SNARE, M_CLAP, M_RIM, M_HAT, M_TOM, M_BELL, M_SHAKER, M_CONGA, M_CRASH, M_ZAP, M_SNAP, M_RIDE };
static const int VOICE_MODEL[NV] = { M_KICK, M_SNARE, M_CLAP, M_RIM, M_HAT, M_HAT, M_TOM, M_TOM,
                                     M_TOM, M_TOM, M_BELL, M_SHAKER, M_CONGA, M_CRASH, M_ZAP, M_SNAP, M_RIDE };
static const float MODEL_GAIN[13] = { 0.95f, 0.60f, 0.75f, 0.80f, 1.00f, 0.70f, 0.42f, 0.60f, 0.62f, 0.80f, 0.75f, 0.55f, 0.90f };  /* crash -1.5 dB */

typedef struct { float ic1, ic2, a1, a2, a3, k; } SVF;
static void svf_set(SVF *f, float fc, float q) {
    if (fc > SR * 0.45f) fc = SR * 0.45f;
    if (fc < 10.f) fc = 10.f;
    float g = tanf(3.14159265f * fc / SR);
    f->k = 1.0f / q;
    f->a1 = 1.0f / (1.0f + g * (g + f->k));
    f->a2 = g * f->a1;
    f->a3 = g * f->a2;
}
/* mode 0 = LP, 1 = BP, 2 = HP */
static inline float svf_run(SVF *f, float v0, int mode) {
    float v3 = v0 - f->ic2;
    float v1 = f->a1 * f->ic1 + f->a2 * v3;
    float v2 = f->ic2 + f->a2 * f->ic1 + f->a3 * v3;
    f->ic1 = 2.f * v1 - f->ic1;
    f->ic2 = 2.f * v2 - f->ic2;
    if (mode == 0) return v2;
    if (mode == 1) return v1;
    return v0 - f->k * v1 - v2;
}

typedef struct {
    int active, model;
    float t;                       /* samples since trigger */
    float amp, ampMul;             /* main envelope */
    float env2, env2Mul;           /* body / click envelope */
    float env3, env3Mul;           /* very fast transient ("punch"/"crack") envelope */
    float penv, penvMul;           /* pitch envelope */
    float ph[6], fr[6];
    float f0, fsweep, noise, tone, gain, gl, gr, attack, spacing;
    /* converter stage: sample-and-hold at the converter's rate, its DAC resolution (Warm: companded 8-bit,
       Crisp: linear 8-bit / 6-bit cymbals before the analog-style envelope, Clean: 11-bit), reconstruction filter */
    float clickG, wireG, bodyG;
    float wdSus, vcfG, vcfK, vy[4];   /* Clean converter: wave-designer sustain + 4-pole analog-style low-pass */
    int mach; float mStep, mAcc, mHold, mLp1, mLp2, mLpA, mQ, preQ, punch, punchEnv, punchMul;
    SVF f1, f2, f3;
    SVF fb[6];                     /* b8 crash / ride: noise-excited resonator bank (replaces the 808-style fixed-pitch squares) */
    float fcHi, fcLo, darkTau, att; /* b8: the wash darkens as the cymbal rings out; soft strike attack */
    float env4, env4Mul, kDrive, kKnock, kPunchMix;   /* b8 kick: body saturation, 2nd-harmonic knock, and the "punch" envelope (loud first ~60 ms, tighter tail) */
    uint32_t rng;
} Voice;

typedef struct {                   /* reverse-cymbal swell (note 52) */
    int active, releasing;
    float env, grow, relMul, t, level, tone;
    float ph[4], fr[4];
    SVF hl, hr;
    uint32_t rl, rr;
} Swell;

#define NCOMB 6
#define NAP 4
static const int COMB_LEN[NCOMB] = { 1116, 1188, 1277, 1356, 1422, 1491 };
static const int AP_LEN[NAP] = { 556, 441, 341, 225 };
#define SPREAD 23
typedef struct { float *buf; int len, idx; float store; } Comb;
typedef struct { float *buf; int len, idx; } AP;

#define CH_LEN 4096
#define WB_LEN 8192
#define PD_LEN 4096
typedef struct {
    float p[MC_NPARAMS];
    Voice v[NV];
    Swell sw;
    Comb cl[NCOMB], cr[NCOMB];
    AP al[NAP], ar[NAP];
    float *pool;
    float pd[PD_LEN]; int pdIdx;
    float gateGain; int gateHold;
    float pumpEnv, pumpG;
    float compEnv, glueG; int glueN;   /* glue gain is recomputed every 4 samples (saves log/pow per sample) */
    float chL[CH_LEN], chR[CH_LEN]; int chIdx; float chPh;
    float wbL[WB_LEN], wbR[WB_LEN]; int wbIdx; float wowPh, flutPh, drift, driftT;
    float lofiHoldL, lofiHoldR, lofiCnt;
    float toneL, toneR, lofiLpL, lofiLpR;
    float dustAct, dustHpL, dustPrev;
    float smWob;
    uint32_t rng;
    uint32_t hrng;                /* velocity humanize: its own generator, so turning it on never changes any other randomness */
    unsigned hitCounter; int lastHit;
    long long smp;
    float fillTomSt;              /* tom pitch offset from Play it, Cat!'s Fill Tom Pitch (CC 102) */
    char err[64];
    struct { float lp1, lp2, bump, hold, cnt, alp; } pf[NV];   /* per-pad tape / lo-fi state */
} Cat;

static inline uint32_t xr(uint32_t *s) { uint32_t x = *s; x ^= x << 13; x ^= x >> 17; x ^= x << 5; return *s = x; }
static inline float wn(uint32_t *s) { return (float)(int32_t)xr(s) * (1.0f / 2147483648.0f); }
static inline float ftanh(float x) { if (x > 3.f) return 1.f; if (x < -3.f) return -1.f; float x2 = x * x; return x * (27.f + x2) / (27.f + 9.f * x2); }
/* master safety limiter (b7): identity up to 0.9, then a smooth knee that tops out at 1.0 with slope 1 at the join. (Before b7 the
 * limiter jumped from 0.95 down to 0.75 at the threshold - a click on any peak over 0.95.) */
static inline float softlim(float x) { float a = x < 0.f ? -x : x; if (a <= 0.9f) return x; float y = 0.9f + 0.1f * ftanh((a - 0.9f) * 10.f); return x < 0.f ? -y : y; }
static inline float decay_mul(float ms) { if (ms < 0.5f) ms = 0.5f; return expf(-6.9077f / (ms * 0.001f * SR)); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }

static int vidx(int voice, int k) { return G_COUNT + voice * VP_COUNT + k; }

static int find_param(const char *key);
static void kit_voice_values(int k, int v, float *p) {          /* one pad's kit values (also used by Reset Pad) */
    const KitVoice *kv = &KITS[k].v[v];
    p[vidx(v, V_TUNE)] = kv->tune;  p[vidx(v, V_DECAY)] = kv->decay;
    p[vidx(v, V_TONE)] = kv->tone;  p[vidx(v, V_LEVEL)] = kv->level;
    p[vidx(v, V_PAN)] = kv->pan;    p[vidx(v, V_VERB)] = kv->verb;
    p[vidx(v, V_SWEEP)] = kv->sweep; p[vidx(v, V_NOISE)] = kv->noise;
    p[vidx(v, V_TAPE)] = 0.f; p[vidx(v, V_LOFI)] = 0.f;            /* kits start clean */
}
static int kit_clamp(int k) { return k < 0 ? 0 : (k > NKITS - 1 ? NKITS - 1 : k); }
static void kit_values(int k, float *p) {
    k = kit_clamp(k);
    const Kit *kt = &KITS[k];
    p[P_KIT] = (float)k;
    for (int i = 0; i < 21; i++) p[1 + i] = (float)kt->g[i];
    for (int v = 0; v < NV; v++) kit_voice_values(k, v, p);
}
static void load_kit(Cat *c, int k) { kit_values(k, c->p); }

/* ---------------- voices ---------------- */
static const float HAT_RATIOS[6] = { 205.3f, 304.4f, 369.6f, 522.7f, 540.0f, 800.0f };

/* per-hit bookkeeping: gated-verb hold, pump trigger, vinyl-dust activity and the remote UI hit counter (the screen no longer
   follows the beat, so the hit log for the drummer cat is gone). */
static void beat_note(Cat *c, int vi, int vel) {
    (void)vel;
    if (c->p[vidx(vi, V_VERB)] >= 15.f) c->gateHold = (int)(c->p[P_GATE] * 0.001f * SR);
    if (vi == 0) c->pumpEnv = 1.f;
    c->dustAct = 1.f;
    c->hitCounter++; c->lastHit = vi;
}

/* per-converter voicing of the kick / snare / hats (ms values are -60 dB times), tuned by AnomalyCat.
 *  Warm  : felt-beater kick click ~2.5-4 kHz, snare with a longer ringing body and wide wires
 *  Crisp : harder, shorter kick click ~4-6 kHz, brighter "papery" snare with a shorter body
 *  Clean : Warm voicing through a cleaner 11-bit converter, wave designer and resonant analog-style low-pass
 * the kit picks its kick / snare variant (Kit.kickVar / snareVar, see tools/kits_data.py CHAR). */
typedef struct { float kHold, kClickMs, kClickHz, kClickHzT, kClickG, kClickGT;
                 float sBodyMul, sBodyMin, sBodyMax, sWireMul, sWireMin, sWireMax, sHp, sHpT, sLp, sLpT, sCrack, sWireG; } MachVoicing;
static const MachVoicing MV[3] = {
    { 0.0070f, 8.0f, 2500.f, 1500.f, 3.00f, 1.60f,  0.55f, 110.f, 260.f, 0.95f, 170.f, 500.f,  900.f,  700.f, 7000.f, 3000.f, 0.85f, 1.15f },
    { 0.0045f, 5.0f, 4200.f, 2000.f, 7.50f, 2.50f,  0.40f,  80.f, 180.f, 0.85f, 140.f, 380.f, 1300.f,  900.f, 8000.f, 2500.f, 1.00f, 1.00f },
    { 0.0065f, 7.0f, 3000.f, 1600.f, 2.80f, 1.40f,  0.50f, 110.f, 240.f, 1.00f, 180.f, 520.f,  850.f,  700.f, 7400.f, 3000.f, 0.90f, 1.20f },
};
static void trigger(Cat *c, int vi, int vel) {
    Voice *v = &c->v[vi];
    const Kit *kt = &KITS[(int)c->p[P_KIT]];
    const KitVoice *kv = &kt->v[vi];
    int m = VOICE_MODEL[vi];
    float tune = c->p[vidx(vi, V_TUNE)] + c->p[P_TUNE];
    if (m == M_TOM) tune += c->p[P_TOMP] + c->fillTomSt;          /* Tom Pitch + Play it, Cat! fill tom pitch */
    float tr = powf(2.f, tune / 12.f);
    float dec = c->p[vidx(vi, V_DECAY)] * c->p[P_DECAY] * 0.01f;
    int mach = (int)c->p[P_MACH] > 0 ? (int)c->p[P_MACH] - 1 : kt->mach;
    /* sample-clock tuning: on all three converters a drum is tuned by playing it faster or slower, so tuning up also
       makes it shorter (and down, longer). Not for the hats, nor Crisp's crash / ride: their decay is an analog-style envelope. */
    if (!(m == M_HAT || (mach == MACH_CRISP && (m == M_CRASH || m == M_RIDE)))) dec *= clampf(1.f / tr, 0.5f, 2.f);
    float tone = c->p[vidx(vi, V_TONE)] * 0.01f;
    float sweep = c->p[vidx(vi, V_SWEEP)] * 0.01f;
    float vs = c->p[P_VELS] * 0.01f, vn = vel / 127.f;
    float vg = (1.f - vs) + vs * vn * vn * 1.15f;
    float pan = clampf(c->p[vidx(vi, V_PAN)] / 50.f * c->p[P_WIDTH] * 0.01f, -1.f, 1.f);
    float pa = (pan + 1.f) * 0.785398f;
    uint32_t seed = v->rng ? v->rng : (0x9E3779B9u * (vi + 1));

    memset(v, 0, sizeof(*v));
    v->rng = seed;
    v->active = 1; v->model = m; v->bodyG = 1.f;
    v->tone = tone; v->noise = c->p[vidx(vi, V_NOISE)] * 0.01f;
    v->gain = c->p[vidx(vi, V_LEVEL)] * 0.01f * vg * MODEL_GAIN[m];
    /* b8: the redesigned crash / ride keep the loudness balance the kits were tuned with (crash ~2 dB under the snare, ride ~6 dB under;
       the old voices got louder as a kit's Noise setting went up, and so do these - fitted per kit to within about 1.5 dB) */
    if (m == M_CRASH) v->gain *= powf(10.f, (-15.8f + 0.09f * c->p[vidx(vi, V_NOISE)]) / 20.f);
    else if (m == M_RIDE) v->gain *= powf(10.f, (-15.3f + 0.093f * c->p[vidx(vi, V_NOISE)]) / 20.f);
    v->gl = cosf(pa) * 1.4142f; v->gr = sinf(pa) * 1.4142f;
    v->amp = 1.f; v->ampMul = decay_mul(dec);
    v->penv = 1.f; v->penvMul = decay_mul(kv->pdec > 1 ? kv->pdec : 30.f);
    v->env3 = 1.f; v->env3Mul = decay_mul(3.f);
    v->f0 = (kv->hz > 1.f ? kv->hz : 1.f) * tr;
    {   /* converter character */
        int cym = (m == M_HAT || m == M_CRASH || m == M_RIDE || m == M_SHAKER);
        float rate;
        v->mach = mach;
        if (mach == MACH_WARM) { rate = cym ? 35000.f : 28000.f; v->mQ = 128.f; }
        else if (mach == MACH_CRISP) { rate = 25000.f; v->mQ = 128.f; if (m == M_CRASH || m == M_RIDE) v->preQ = 96.f; else if (m == M_HAT) v->preQ = 128.f; }   /* b8: was 32 (5-bit crunch on every cymbal) */
        else {                    /* Clean: 11-bit, wave designer (attack / sustain), resonant analog-style low-pass */
            rate = 32000.f; v->mQ = 1024.f;
            float wa = kt->wdAtk * 0.01f;
            v->punch = ((m == M_KICK || m == M_SNARE || m == M_TOM || m == M_CLAP) ? 1.1f : 0.5f) * wa; v->punchEnv = 1.f; v->punchMul = decay_mul(9.f);
            v->wdSus = kt->wdSus * 0.01f * (m == M_KICK || cym ? 0.5f : 1.f);
            float fc = clampf((float)kt->vcfHz * (m == M_KICK ? 1.6f : 1.f), 2000.f, 16000.f);
            if (cym) fc = 18000.f;                     /* the filter is assigned to the drums; hats and cymbals pass open */
            v->vcfG = 1.f - expf(-TWO_PI * fc / SR); v->vcfK = cym ? 0.f : kt->vcfRes * 0.01f * 2.6f;
        }
        v->mStep = SR / rate;
        v->mLpA = 1.f - expf(-TWO_PI * (rate * 0.42f) / SR);
    }
    v->fsweep = powf(2.f, sweep * 48.f / 12.f) - 1.f;

    switch (m) {
    case M_KICK:   /* kick: tight sine body + fast pitch drop, short knock, beater tick */
        v->f0 = clampf(v->f0, 46.f, 72.f);
        v->fsweep = 1.0f + sweep * 2.2f;                                           /* starts ~2-3x the body pitch */
        { const MachVoicing *mv = &MV[v->mach];
        /* kick variant 1: Warm / Clean = harder beater, tighter body; Crisp = longer, deeper, softer click */
        float hold = mv->kHold, kdec = dec, chz = mv->kClickHz + tone * mv->kClickHzT, cg = mv->kClickG + tone * mv->kClickGT, pm = 1.f;
        if (kt->kickVar == 1) {
            if (v->mach == MACH_CRISP) { hold *= 1.5f; kdec *= 1.35f; v->f0 *= 0.92f; cg *= 0.55f; chz *= 0.8f; pm = 1.3f; }
            else { hold *= 0.7f; kdec *= 0.8f; cg *= 1.45f; chz *= 1.35f; pm = 0.8f; }
        }
        v->penvMul = decay_mul(clampf((kv->pdec > 1 ? kv->pdec * 0.8f : 24.f) * pm, 10.f, 55.f));
        v->attack = hold * SR;                                                     /* full-level hold = the "thud" */
        v->ampMul = decay_mul(clampf(kdec, 160.f, 800.f));
        v->env2 = 1.f; v->env2Mul = decay_mul(22.f);                               /* 2nd-harmonic knock */
        v->env3 = 1.f; v->env3Mul = decay_mul(mv->kClickMs);                       /* beater click */
        v->clickG = cg;
        v->kDrive = 1.25f + v->tone * 0.9f; v->kKnock = 0.30f; v->kPunchMix = 0.f;  /* kick variants 0 / 1: exactly as in every earlier build */
        if (kt->kickVar == 2) {
            /* b8 kick variant 2 - the hard-hitting synthwave kick (Neon Skyline, Hexagon Sunset, Darkwave Drive, Laser Cat, Sunset Kids,
               Mountain Gate). The old kick was a nearly pure, heavily saturated sine at 46-72 Hz whose pitch dive was over in ~10 ms and whose
               long hold rang on for half a second: a deep "donk". This one drops from about 3x the body pitch over ~35 ms (you hear the
               thump), saturates gently (the Tone knob no longer squares the sine off), has a louder first 60 ms that eases into a
               tighter tail, a stronger knock and a harder beater click. */
            v->fsweep = 1.0f + sweep * 1.8f;
            v->penvMul = decay_mul(clampf((kv->pdec > 1 ? kv->pdec : 30.f) * 2.0f, 50.f, 110.f));
            v->attack = 0.0025f * SR;
            v->ampMul = decay_mul(clampf(kdec, 160.f, 520.f));
            v->env2Mul = decay_mul(18.f);
            v->clickG = cg * 1.5f;
            v->kDrive = 1.05f + v->tone * 0.55f; v->kKnock = 0.40f;
            v->kPunchMix = 0.30f; v->gain *= 1.26f; v->env4 = 1.f; v->env4Mul = decay_mul(150.f);
        }
        svf_set(&v->f1, chz, 1.2f); }
        svf_set(&v->f2, 160.f + tone * 300.f, 0.7f);
        break;
    case M_SNARE:  /* snare: two tuned head tones + bright, fast-closing wires + stick snap */
        v->f0 = clampf(v->f0, 170.f, 260.f);
        v->penvMul = decay_mul(8.f);                                               /* head pitch bend */
        { const MachVoicing *mv = &MV[v->mach];
        /* snare variant: 0 fat (longer ringing head, fewer wires), 1 standard, 2 crisp (more wires + crack, shorter head).
           On Crisp, 0 / 1 are the body-heavy snare and 2 the brighter one. */
        int sv = kt->snareVar;
        float bm = sv == 0 ? 1.3f : (sv == 2 ? 0.78f : 1.f), wm = sv == 0 ? 0.8f : (sv == 2 ? 1.25f : 1.f), hp = sv == 2 ? 250.f : (sv == 0 ? -120.f : 0.f);
        if (v->mach == MACH_CRISP && sv == 1) { bm = 1.12f; wm = 0.9f; hp = -60.f; }
        v->bodyG = sv == 0 ? 1.12f : (sv == 2 ? 0.88f : 1.f);
        v->env2 = 1.f; v->env2Mul = decay_mul(clampf(dec * mv->sBodyMul * bm, mv->sBodyMin, mv->sBodyMax * 1.3f));    /* head body */
        v->env3 = 1.f; v->env3Mul = decay_mul(5.f);                                /* stick snap */
        v->ampMul = decay_mul(clampf(dec * mv->sWireMul, mv->sWireMin, mv->sWireMax));                     /* wires: plain exponential */
        v->clickG = mv->sCrack * (sv == 2 ? 1.3f : 1.f); v->wireG = mv->sWireG * wm;
        svf_set(&v->f1, mv->sHp + hp + tone * mv->sHpT, 0.7f);                      /* wires HP: no rumble */
        svf_set(&v->f2, mv->sLp + tone * mv->sLpT, 0.75f);                          /* wires LP: the machine's top end */
        svf_set(&v->f3, 2600.f + tone * 1600.f, 1.3f); }                            /* crack */
        break;
    case M_CLAP:
        v->spacing = (0.006f + sweep * 0.010f) * SR;
        svf_set(&v->f1, 750.f + tone * 1900.f, 1.6f);
        svf_set(&v->f2, 2500.f + tone * 4000.f, 0.7f);
        break;
    case M_RIM:
        v->env2 = 1.f; v->env2Mul = decay_mul(3.f);
        svf_set(&v->f1, v->f0 * 2.2f, 4.f);
        svf_set(&v->f2, 150.f + tone * 1500.f, 0.7f);
        break;
    case M_CRASH: {  /* b8 crash: a synthwave / vaporwave wash, not a fixed-pitch machine. Noise through six resonant bands (the 808 partial
                        ratios, a little different on every strike), a high-pass, and a low-pass that closes as it rings out (highs die first,
                        like a real cymbal), with a soft 4 ms strike attack and a short louder burst on top. */
        float spread = 0.85f + sweep * 0.3f;
        for (int i = 0; i < 6; i++) {
            float fc = HAT_RATIOS[i] * 15.f * tr * (1.f + (spread - 1.f) * (i / 5.f)) * (1.f + 0.04f * wn(&v->rng));
            svf_set(&v->fb[i], clampf(fc, 1500.f, 15000.f), 5.f);
        }
        svf_set(&v->f1, 2300.f + tone * 3000.f, 0.7f);
        v->fcHi = 8200.f + tone * 6000.f; v->fcLo = 2600.f + tone * 2000.f;
        svf_set(&v->f2, v->fcHi, 0.6f);
        svf_set(&v->f3, 6200.f * (0.8f + tone * 0.4f), 1.3f);                                   /* sheen */
        v->env2 = 1.f; v->env2Mul = decay_mul(110.f);                                           /* strike burst */
        v->att = 0.004f * SR; v->darkTau = 0.22f * dec * 0.001f * SR;
        break; }
    case M_HAT: {
        float spread = 0.85f + sweep * 0.3f;
        for (int i = 0; i < 6; i++) v->fr[i] = HAT_RATIOS[i] * tr * (1.f + (spread - 1.f) * (i / 5.f)) / SR;
        /* lower high-pass + sheen -> fuller, less hissy modern hats (centroid ~9-11 kHz, not 16-17 kHz) */
        svf_set(&v->f1, 3600.f + tone * 3400.f, 0.7f);
        svf_set(&v->f2, 9000.f + tone * 5000.f, 0.6f);                                          /* low-pass caps the hiss */
        svf_set(&v->f3, 8200.f * (0.8f + tone * 0.4f), 1.3f);                                   /* sheen */
        if (vi == 4 && c->v[5].active) c->v[5].ampMul = decay_mul(6.f);                         /* closed chokes open */
        break; }
    case M_TOM:    /* body + inharmonic overtone + stick click (gentler pitch dive) */
        v->fsweep = powf(2.f, sweep * 18.f / 12.f) - 1.f;
        v->env2 = 1.f; v->env2Mul = decay_mul(9.f);
        v->env3Mul = decay_mul(2.5f);
        svf_set(&v->f1, 2500.f + tone * 3000.f, 0.8f);
        break;
    case M_BELL:
        v->fr[0] = v->f0 / SR; v->fr[1] = 800.f / 540.f * v->f0 / SR;
        v->env2 = 1.f; v->env2Mul = decay_mul(18.f);
        svf_set(&v->f1, (2000.f + tone * 1800.f) * tr, 2.6f);
        break;
    case M_SHAKER:
        v->attack = (0.002f + sweep * 0.030f) * SR;
        svf_set(&v->f1, 3000.f + tone * 4200.f, 0.8f);   /* less hiss */
        break;
    case M_CONGA:
        v->fsweep = powf(2.f, sweep * 12.f / 12.f) - 1.f;
        v->env2 = 1.f; v->env2Mul = decay_mul(2.5f);
        svf_set(&v->f1, 3000.f, 1.f);
        break;
    case M_ZAP:
        v->fsweep = powf(2.f, sweep * 54.f / 12.f) - 1.f;
        svf_set(&v->f1, 800.f + tone * 6000.f, 0.9f);
        break;
    case M_RIDE: {  /* ride: 4 dark metallic partials (wash) + bell partials + stick ping */
        /* b8 ride: the wash is noise through four resonant bands (different on every strike) that darkens as it rings out;
           the stick ping and the bell stay, the bell's second partial is detuned a touch so it shimmers instead of ringing. */
        float spread = 0.9f + sweep * 0.2f;
        for (int i = 0; i < 4; i++) {
            float fc = HAT_RATIOS[i + 1] * 10.f * tr * (1.f + (spread - 1.f) * (i / 3.f)) * (1.f + 0.03f * wn(&v->rng));
            svf_set(&v->fb[i], clampf(fc, 1500.f, 12000.f), 4.f);
        }
        v->fcHi = 9000.f + tone * 5000.f; v->fcLo = 3000.f + tone * 1500.f; v->att = 0.0012f * SR; v->darkTau = 0.25f * dec * 0.001f * SR;
        v->fr[4] = v->f0 / SR; v->fr[5] = v->f0 * 2.78f / SR;
        v->env2 = 1.f; v->env2Mul = decay_mul(clampf(dec * 0.22f, 150.f, 900.f));          /* bell */
        v->env3 = 1.f; v->env3Mul = decay_mul(5.f);                                        /* stick ping */
        svf_set(&v->f1, 2400.f + tone * 2600.f, 0.7f);
        svf_set(&v->f2, 9000.f + tone * 5000.f, 0.7f);
        svf_set(&v->f3, (5200.f + tone * 2600.f), 1.6f);
        break; }
    case M_SNAP:
        v->env2 = 1.f; v->env2Mul = decay_mul(2.f);
        svf_set(&v->f1, 1300.f + tone * 3500.f, 2.2f);
        break;
    }
    beat_note(c, vi, vel);
}

static inline float mach_run(Voice *v, float x) {
    v->mAcc += 1.f;
    if (v->mAcc >= v->mStep) {
        v->mAcc -= v->mStep;
        float y = clampf(x, -1.5f, 1.5f) * (1.f / 1.5f);
        if (v->mach == MACH_WARM) {        /* mu-law style companded 8-bit: grainy loud, smooth tails */
            float a = fabsf(y), cpd = logf(1.f + 255.f * a) * (1.f / 5.5452f);
            cpd = floorf(cpd * 127.f + 0.5f) * (1.f / 127.f);
            a = (expf(cpd * 5.5452f) - 1.f) * (1.f / 255.f);
            y = y < 0.f ? -a : a;
        } else y = floorf(y * v->mQ + 0.5f) / v->mQ;
        v->mHold = y * 1.5f;
    }
    v->mLp1 += (v->mHold - v->mLp1) * v->mLpA;            /* 12 dB/oct reconstruction filter */
    v->mLp2 += (v->mLp1 - v->mLp2) * v->mLpA;
    float o = v->mLp2;
    if (v->mach == MACH_CLEAN) {
        /* Clean: wave designer (attack lifts the first ~10 ms, sustain lifts or trims what follows), then a resonant
           4-pole analog-style low-pass with a soft-clipping input in front of the VCA */
        o *= 1.f + v->punch * v->punchEnv + v->wdSus * (1.f - v->punchEnv); v->punchEnv *= v->punchMul;
        float u = ftanh((o - v->vcfK * v->vy[3]) * 0.5f) * 2.f;
        v->vy[0] += (u - v->vy[0]) * v->vcfG; v->vy[1] += (v->vy[0] - v->vy[1]) * v->vcfG;
        v->vy[2] += (v->vy[1] - v->vy[2]) * v->vcfG; v->vy[3] += (v->vy[2] - v->vy[3]) * v->vcfG;
        o = v->vy[3] * (1.f + v->vcfK * 0.45f);
    }
    return o;
}
static inline float sq(float ph) { return ph < 0.5f ? 1.f : -1.f; }
static inline float adv(float *ph, float inc) { *ph += inc; if (*ph >= 1.f) *ph -= floorf(*ph); return *ph; }

static float voice_tick(Voice *v) {
    float out = 0.f, n;
    float t = v->t;
    switch (v->model) {
    case M_KICK: {
        float f = v->f0 * (1.f + v->fsweep * v->penv);
        float ph = adv(&v->ph[0], f / SR);
        float a = v->amp;
        if (t < v->attack) { a = 1.f; v->amp = 1.f / v->ampMul; }                  /* hold, then decay */
        float body = ftanh(sinf(TWO_PI * ph) * v->kDrive) * a * (1.f - v->kPunchMix + v->kPunchMix * v->env4);
        float knock = sinf(TWO_PI * adv(&v->ph[1], f * 2.02f / SR)) * v->env2 * v->kKnock;
        n = wn(&v->rng);
        float tick = svf_run(&v->f1, n, 1) * v->env3 * v->clickG;
        float tail = svf_run(&v->f2, n, 0) * v->noise * 0.08f * a;
        out = body + knock + tick + tail;
        break; }
    case M_SNARE: {
        float f = v->f0 * (1.f + 0.35f * v->penv);
        float t1 = sinf(TWO_PI * adv(&v->ph[0], f / SR)) * v->env2;                       /* ~180-220 Hz head */
        float t2 = sinf(TWO_PI * adv(&v->ph[1], f * 1.72f / SR)) * v->env2 * v->env2 * 0.6f;  /* ~330 Hz ring */
        n = wn(&v->rng);
        float nz = svf_run(&v->f2, svf_run(&v->f1, n, 2), 0);
        float wires = nz * v->amp * (1.f + 1.6f * v->env3) * v->wireG;
        float crack = svf_run(&v->f3, n, 1) * v->env3 * 0.9f * v->clickG;
        float tonal = (t1 + t2) * (0.95f - v->noise * 0.35f) * v->bodyG;
        out = ftanh((tonal * 1.1f + wires * (0.40f + v->noise * 0.45f) + crack * 0.8f) * 1.3f) * 0.9f;
        break; }
    case M_CLAP: {
        float e;
        float burstEnd = v->spacing * 3.f;
        if (t < burstEnd) { float u = fmodf(t, v->spacing); e = expf(-u / (0.0028f * SR)); }
        else { e = v->amp; v->amp *= v->ampMul; }
        n = wn(&v->rng);
        out = (svf_run(&v->f1, n, 1) * 1.6f + svf_run(&v->f2, n, 2) * v->noise * 0.6f) * e;
        if (t >= burstEnd && v->amp < 0.0005f) v->active = 0;
        v->t += 1.f;
        return mach_run(v, out) * v->gain;
    }
    case M_RIM: {
        float ph = adv(&v->ph[0], v->f0 / SR);
        float tri = 4.f * fabsf(ph - 0.5f) - 1.f;
        n = wn(&v->rng);
        float click = svf_run(&v->f1, n, 1) * v->env2 * (0.5f + v->noise);
        out = svf_run(&v->f2, tri * v->amp + click, 2);
        break; }
    case M_CRASH: {
        n = wn(&v->rng);
        if (((int)t & 31) == 0) svf_set(&v->f2, v->fcLo + (v->fcHi - v->fcLo) * expf(-t / v->darkTau), 0.6f);   /* the wash darkens */
        float res = 0.f;
        for (int i = 0; i < 6; i++) res += svf_run(&v->fb[i], n, 1) * v->fb[i].k;
        float x = svf_run(&v->f1, n, 2) * (0.55f + v->noise * 0.30f) + res * 2.0f * (1.f - v->noise * 0.35f);
        float sheen = svf_run(&v->f3, x, 1);
        x = svf_run(&v->f2, x, 0) * 1.25f + sheen * 0.30f;
        if (v->preQ > 0.f) x = floorf(x * v->preQ + 0.5f) / v->preQ;     /* Crisp: steady PCM, envelope after the DAC */
        float at = t < v->att ? 0.5f - 0.5f * cosf(3.14159265f * t / v->att) : 1.f;            /* soft strike */
        out = x * v->amp * (1.f + v->env2 * 0.9f) * at;
        break; }
    case M_HAT: {
        float m = 0.f;
        for (int i = 0; i < 6; i++) m += sq(adv(&v->ph[i], v->fr[i]));
        m *= (1.f / 6.f);
        n = wn(&v->rng);
        float x = m * (1.f - v->noise * 0.8f) + n * v->noise * 0.9f;
        float sheen = svf_run(&v->f3, x, 1);
        x = svf_run(&v->f1, x, 2);
        x = svf_run(&v->f2, x, 0) * 1.25f + sheen * 0.45f;
        if (v->preQ > 0.f) x = floorf(x * v->preQ + 0.5f) / v->preQ;     /* Crisp: steady 6/8-bit PCM, envelope after the DAC */
        out = x * v->amp * (1.f + v->env3 * 0.6f);
        break; }
    case M_TOM: {
        float f = v->f0 * (1.f + v->fsweep * v->penv);
        float ph = adv(&v->ph[0], f / SR);
        float s = sinf(TWO_PI * ph) + v->tone * 0.35f * sinf(2.f * TWO_PI * ph);
        float over = sinf(TWO_PI * adv(&v->ph[1], f * 1.53f / SR)) * v->amp * v->amp * 0.22f;
        float click = sinf(TWO_PI * adv(&v->ph[2], f * 4.1f / SR)) * v->env3 * 0.25f;
        n = wn(&v->rng);
        float stick = svf_run(&v->f1, n, 0) * (v->env2 * 0.7f + v->amp * 0.08f) * v->noise;
        out = ftanh(s * (1.f + v->tone)) * v->amp + over + click + stick;
        break; }
    case M_BELL: {
        float x = sq(adv(&v->ph[0], v->fr[0])) + sq(adv(&v->ph[1], v->fr[1]));
        x = svf_run(&v->f1, x * 0.5f, 1);
        out = x * (0.55f * v->env2 + 0.45f * v->amp) * 2.2f;
        break; }
    case M_SHAKER: {
        n = wn(&v->rng);
        float a = t < v->attack ? t / v->attack : v->amp;
        if (t >= v->attack) v->amp *= v->ampMul;
        out = svf_run(&v->f1, n, 2) * a;
        v->t += 1.f;
        if (t > v->attack && v->amp < 0.0005f) v->active = 0;
        return mach_run(v, out) * v->gain;
    }
    case M_CONGA: {
        float f = v->f0 * (1.f + v->fsweep * v->penv);
        float ph = adv(&v->ph[0], f / SR);
        n = wn(&v->rng);
        out = (sinf(TWO_PI * ph) + v->tone * 0.25f * sinf(3.f * TWO_PI * ph)) * v->amp
            + svf_run(&v->f1, n, 1) * v->env2 * (0.2f + v->noise * 0.6f);
        break; }
    case M_ZAP: {
        float f = v->f0 * (1.f + v->fsweep * v->penv);
        float ph = adv(&v->ph[0], f / SR);
        float tri = 4.f * fabsf(ph - 0.5f) - 1.f;
        float s = sinf(TWO_PI * ph) * (1.f - v->tone * 0.6f) + tri * v->tone * 0.6f;
        n = wn(&v->rng);
        out = svf_run(&v->f1, s + n * v->noise * 0.4f, 0) * v->amp;
        break; }
    case M_RIDE: {
        n = wn(&v->rng);
        if (((int)t & 31) == 0) svf_set(&v->f2, v->fcLo + (v->fcHi - v->fcLo) * expf(-t / v->darkTau), 0.7f);   /* the wash darkens */
        float res = 0.f;
        for (int i = 0; i < 4; i++) res += svf_run(&v->fb[i], n, 1) * v->fb[i].k;
        float x = res * 1.6f * (1.f - v->noise * 0.4f) + n * v->noise * 0.42f;
        float wr0 = svf_run(&v->f2, svf_run(&v->f1, x, 2), 0);
        if (v->preQ > 0.f) wr0 = floorf(wr0 * v->preQ + 0.5f) / v->preQ;
        float wash = wr0 * v->amp;
        float ping = svf_run(&v->f3, n * 0.6f + res, 1) * v->env3 * 0.9f;
        float bell = (sinf(TWO_PI * adv(&v->ph[4], v->fr[4])) + 0.55f * sinf(TWO_PI * adv(&v->ph[5], v->fr[5])))
                   * (v->env2 * 0.6f + v->amp * 0.07f) * (0.22f + 0.18f * (1.f - v->tone));
        float at = t < v->att ? 0.5f - 0.5f * cosf(3.14159265f * t / v->att) : 1.f;
        out = (wash * 0.85f + ping + bell) * at;
        break; }
    case M_SNAP: {
        n = wn(&v->rng);
        out = svf_run(&v->f1, n, 1) * (v->amp * 1.4f + v->env2 * 0.8f);
        break; }
    }
    out = mach_run(v, out);
    v->amp *= v->ampMul;
    v->env2 *= v->env2Mul;
    v->env3 *= v->env3Mul;
    v->env4 *= v->env4Mul;
    v->penv *= v->penvMul;
    v->t += 1.f;
    if (v->amp < 0.0003f && v->env2 < 0.0003f && v->t > 64.f) v->active = 0;
    return out * v->gain;
}


/* ---------------- reverse swell ---------------- */
static void swell_on(Cat *c, int vel) {
    Swell *s = &c->sw;
    uint32_t rl = s->rl ? s->rl : 0x1234567u, rr = s->rr ? s->rr : 0x7654321u;
    memset(s, 0, sizeof(*s));
    s->rl = rl; s->rr = rr;
    s->active = 1;
    s->env = 0.004f;
    s->grow = expf(logf(1.f / 0.004f) / (2.2f * SR));   /* reaches full level after ~2.2 s if held */
    s->level = c->p[P_SWELL] * 0.01f * (0.4f + 0.6f * vel / 127.f);
    s->tone = c->p[P_SWTONE] * 0.01f;
    float tr = powf(2.f, c->p[P_TUNE] / 12.f);
    for (int i = 0; i < 4; i++) s->fr[i] = HAT_RATIOS[i + 1] * 1.17f * tr / SR;
    svf_set(&s->hl, 1500.f, 0.7f); svf_set(&s->hr, 1500.f, 0.7f);
    c->dustAct = 1.f;
}
static void swell_off(Cat *c) {
    if (c->sw.active) { c->sw.releasing = 1; c->sw.relMul = decay_mul(14.f); }
}
static inline void swell_tick(Swell *s, float *L, float *R) {
    if (!s->active) { *L = *R = 0.f; return; }
    if (((int)s->t & 31) == 0) {
        float fc = 1200.f + s->env * (3000.f + s->tone * 9000.f);
        svf_set(&s->hl, fc, 0.8f); svf_set(&s->hr, fc * 1.04f, 0.8f);
    }
    float m = 0.f;
    for (int i = 0; i < 4; i++) m += sq(adv(&s->ph[i], s->fr[i]));
    m *= 0.25f * (0.3f + s->tone * 0.4f);
    float a = s->env * s->env * s->level * 0.55f;
    *L = svf_run(&s->hl, wn(&s->rl) + m, 2) * a;
    *R = svf_run(&s->hr, wn(&s->rr) + m, 2) * a;
    if (s->releasing) { s->env *= s->relMul; if (s->env < 0.0005f) s->active = 0; }
    else if (s->env < 1.f) { s->env *= s->grow; if (s->env > 1.f) s->env = 1.f; }
    s->t += 1.f;
    if (s->t > SR * 6.f) s->releasing = 1, s->relMul = decay_mul(200.f);   /* safety: stuck note */
}

/* ---------------- instance ---------------- */
static void *create_instance(const char *module_dir, const char *json_defaults) {
    (void)module_dir; (void)json_defaults;
    Cat *c = (Cat *)calloc(1, sizeof(Cat));
    if (!c) return NULL;
    int total = 0;
    for (int i = 0; i < NCOMB; i++) total += 2 * COMB_LEN[i] + SPREAD;
    for (int i = 0; i < NAP; i++) total += 2 * AP_LEN[i] + SPREAD;
    c->pool = (float *)calloc((size_t)total, sizeof(float));
    if (!c->pool) { free(c); return NULL; }
    float *p = c->pool;
    for (int i = 0; i < NCOMB; i++) {
        c->cl[i].buf = p; c->cl[i].len = COMB_LEN[i]; p += COMB_LEN[i];
        c->cr[i].buf = p; c->cr[i].len = COMB_LEN[i] + SPREAD; p += COMB_LEN[i] + SPREAD;
    }
    for (int i = 0; i < NAP; i++) {
        c->al[i].buf = p; c->al[i].len = AP_LEN[i]; p += AP_LEN[i];
        c->ar[i].buf = p; c->ar[i].len = AP_LEN[i] + SPREAD; p += AP_LEN[i] + SPREAD;
    }
    c->rng = 0x12345678u;
    c->hrng = 0xC47D2u;
    for (int i = 0; i < NV; i++) c->v[i].rng = 0xA5A5A5A5u ^ (uint32_t)(i * 2654435761u);
    c->lastHit = -1;
    c->smp = 0;
    c->pumpG = 1.f;
    for (int i = 0; i < MC_NPARAMS; i++) c->p[i] = (float)MC_PARAMS[i].def;      /* every param starts at its default */
    load_kit(c, (int)MC_PARAMS[P_KIT].def);       /* b8: the default kit is Velvet Vice (gen.py) */
    return c;
}

static void destroy_instance(void *inst) {
    Cat *c = (Cat *)inst;
    if (!c) return;
    free(c->pool);
    free(c);
}

/* Vel Humanize: a small random change to each hit's velocity, like a drummer who never hits exactly the same twice.
 * The spread depends on the drum - kick and crash stay steady, snare a little looser, hats / shaker / ride move the most - and is
 * a triangular random (most hits close to the played velocity). At 100% the widest spread is about +-12% (shaker); accents stay
 * accents and ghost notes stay ghosts. At 0 the velocity is untouched, so the kits sound exactly as designed. */
static const float HUM_SPREAD[NV] = { 0.06f, 0.07f, 0.08f, 0.08f, 0.10f, 0.08f, 0.08f, 0.08f,
                                      0.08f, 0.08f, 0.09f, 0.12f, 0.10f, 0.05f, 0.06f, 0.08f, 0.10f };
static int vel_humanize(Cat *c, int vi, int vel) {
    float h = c->p[P_VHUM] * 0.01f;
    if (h <= 0.f || vi < 0 || vi >= NV) return vel;
    uint32_t x = c->hrng; x ^= x << 13; x ^= x >> 17; x ^= x << 5; float u1 = (x & 0xFFFFFF) / 16777216.0f;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5; float u2 = (x & 0xFFFFFF) / 16777216.0f; c->hrng = x;
    float r = u1 + u2 - 1.f;                                   /* triangular, -1..1 */
    float v = (float)vel * (1.f + h * HUM_SPREAD[vi] * r);
    if (v < 1.f) v = 1.f;
    if (v > 127.f) v = 127.f;
    return (int)(v + 0.5f);
}
static void on_midi(void *inst, const uint8_t *msg, int len, int source) {
    (void)source;
    Cat *c = (Cat *)inst;
    if (!c || len < 1) return;
    uint8_t st = msg[0] & 0xF0;
    if (st == 0x90 && len >= 3 && msg[2] > 0) {
        int note = msg[1];
        if (note == SWELL_NOTE) { swell_on(c, msg[2]); return; }
        int vi = note == RIDE_NOTE ? RIDE_VOICE : ((note - 36) % 16 + 16) % 16;
        trigger(c, vi, vel_humanize(c, vi, msg[2]));
        /* 1.4 Clap Stack: the big 80s snare+clap layer - every snare hit also fires the kit's clap, scaled by the knob */
        if (vi == 1 && c->p[P_CSTK] > 0.5f) { int cv = (int)(msg[2] * c->p[P_CSTK] * 0.01f + 0.5f); if (cv > 0) trigger(c, 2, vel_humanize(c, 2, cv)); }
    } else if ((st == 0x80 || (st == 0x90 && len >= 3 && msg[2] == 0)) && len >= 2) {
        if (msg[1] == SWELL_NOTE) swell_off(c);
    } else if (st == 0xB0 && len >= 3 && msg[1] == FILL_TOM_CC) {
        c->fillTomSt = clampf((float)msg[2] - 64.f, -24.f, 24.f);
    } else if (st == 0xB0 && len >= 3 && (msg[1] == 120 || msg[1] == 123)) {
        for (int i = 0; i < NV; i++) c->v[i].active = 0;
        c->sw.active = 0; c->fillTomSt = 0.f;
    }
}

/* ---------------- params ---------------- */
static int find_param(const char *key) {
    for (int i = 0; i < MC_NPARAMS; i++) if (strcmp(MC_PARAMS[i].key, key) == 0) return i;
    return -1;
}
static int str_ieq(const char *a, const char *b) {
    while (*a && *b) { if (tolower((unsigned char)*a) != tolower((unsigned char)*b)) return 0; a++; b++; }
    return *a == *b;
}
static float parse_value(int pi, const char *val) {
    const ParamDef *d = &MC_PARAMS[pi];
    if (d->is_enum) {
        for (int o = 0; o <= d->max; o++) if (str_ieq(d->opts[o], val)) return (float)o;
    }
    char *end = NULL;
    double x = strtod(val, &end);
    if (end == val || !isfinite(x)) return -99999.f;          /* "nan"/"inf" can no longer poison a param */
    return clampf(floorf((float)x + 0.5f), (float)d->min, (float)d->max);
}

static void apply_state(Cat *c, const char *js) {
    /* flat {"key":value,...}. The kit is loaded FIRST, then every other saved value is applied on top,
       so a compact state (only the changes from the kit) or a truncated one still restores the right kit. */
    const char *kp = strstr(js, "\"kit\"");
    const char *vp = strstr(js, "\"_v\""); int ver = 14; if (vp) { vp += 4; while (*vp == ' ' || *vp == ':') vp++; ver = atoi(vp); }
    if (kp) {
        kp += 5; while (*kp == ' ' || *kp == ':') kp++;
        float f = -99999.f;
        if (*kp == '"') { char vb[48]; const char *e2 = strchr(kp + 1, '"'); if (e2) { int vl = (int)(e2 - kp - 1); if (vl > 47) vl = 47; memcpy(vb, kp + 1, (size_t)vl); vb[vl] = 0; f = parse_value(P_KIT, vb); } }
        else f = parse_value(P_KIT, kp);
        /* 1.4 beta sets (_v 14) had ten MN kits in slots 16-25; five were near-duplicates of a vintage kit and are gone.
         * Those slots now open the vintage kit they were built from, the survivors keep their sound at their new slot. */
        if (ver < 15 && *kp != '"') {                    /* the saved number is read raw: the kit parameter now stops at 20 */
            double raw = strtod(kp, NULL);
            if (raw >= 16.0 && raw < 26.0) { static const int MN_OLD[10] = { 16, 17, 18, 19, 0, 20, 12, 14, 5, 6 }; f = (float)MN_OLD[(int)raw - 16]; }
        }
        if (f > -99990.f) load_kit(c, (int)f);
    }
    const char *s = js;
    char key[48];
    while ((s = strchr(s, '"')) != NULL) {
        s++;
        const char *e = strchr(s, '"');
        if (!e) break;
        int kl = (int)(e - s);
        if (kl >= (int)sizeof(key)) { s = e + 1; continue; }
        memcpy(key, s, (size_t)kl); key[kl] = 0;
        s = e + 1;
        while (*s == ' ' || *s == ':') s++;
        if (*s == '"') {
            s++;
            const char *e2 = strchr(s, '"'); if (!e2) break;
            char vb[48]; int vl = (int)(e2 - s); if (vl > 47) vl = 47;
            memcpy(vb, s, (size_t)vl); vb[vl] = 0;
            int pi = find_param(key);
            if ((pi >= P_PE0 && pi <= P_PERESET) || pi == P_KIT) pi = -1;
            if (pi >= 0) { float f = parse_value(pi, vb); if (f > -99990.f) c->p[pi] = f; }
            s = e2 + 1; continue;
        }
        char *end = NULL;
        double x = strtod(s, &end);
        if (end == s) continue;
        if (!isfinite(x)) { s = end; continue; }
        int pi = find_param(key);
        if (pi >= P_PE0 && pi <= P_PERESET) pi = -1;
        if (pi == P_KIT) { s = end; continue; }                  /* kit was loaded first */
        if (pi >= 0) c->p[pi] = clampf(floorf((float)x + 0.5f), (float)MC_PARAMS[pi].min, (float)MC_PARAMS[pi].max);
        s = end;
    }
}

static void set_param(void *inst, const char *key, const char *val) {
    Cat *c = (Cat *)inst;
    if (!c || !key || !val) return;
    if (strcmp(key, "state") == 0) {
        apply_state(c, val);
        return;
    }
    if (strcmp(key, "preset") == 0) { load_kit(c, atoi(val)); return; }
    if (strcmp(key, "audition") == 0) { int v = atoi(val); if (v >= 0 && v < NV) trigger(c, v, 110); return; }
    if (strcmp(key, "all_notes_off") == 0) { for (int i = 0; i < NV; i++) c->v[i].active = 0; c->sw.active = 0; return; }
    int pi = find_param(key);
    if (pi < 0) return;
    float f = parse_value(pi, val);
    if (f < -99990.f) return;
    if (pi == P_KIT) { if ((int)f != (int)c->p[P_KIT]) load_kit(c, (int)f); else c->p[P_KIT] = f; return; }
    if (pi >= P_PE0 && pi < P_PE0 + VP_COUNT) { c->p[vidx((int)c->p[P_PAD], pi - P_PE0)] = f; return; }
    if (pi == P_PERESET) { if (f >= 0.5f) kit_voice_values(kit_clamp((int)c->p[P_KIT]), (int)c->p[P_PAD], c->p); c->p[P_PERESET] = 0.f; return; }
    c->p[pi] = f;
}

static int get_param(void *inst, const char *key, char *buf, int buf_len) {
    Cat *c = (Cat *)inst;
    if (!c || !key || !buf || buf_len <= 0) return -1;
    if (strcmp(key, "chain_params") == 0) return snprintf(buf, (size_t)buf_len, "%s", MC_CHAIN_PARAMS_JSON);
    /* 1.4: no "ui_hierarchy" - Schwung then loads our ui_chain.js (space-cat pages, no duplicate stock grids).
     * External control surfaces read the same document as "ui_pages". */
    if (strcmp(key, "ui_hierarchy") == 0) return -1;
    if (strcmp(key, "ui_pages") == 0) return snprintf(buf, (size_t)buf_len, "%s", MC_UI_HIER_JSON);
    if (strcmp(key, "name") == 0) return snprintf(buf, (size_t)buf_len, "Move it, Cat!");
    if (strcmp(key, "version") == 0) return snprintf(buf, (size_t)buf_len, "%s", CAT_VERSION);
    if (strcmp(key, "preset") == 0) return snprintf(buf, (size_t)buf_len, "%d", (int)c->p[P_KIT]);
    if (strcmp(key, "preset_count") == 0) return snprintf(buf, (size_t)buf_len, "%d", NKITS);
    if (strcmp(key, "preset_name") == 0) return snprintf(buf, (size_t)buf_len, "%s", MC_PARAMS[P_KIT].opts[(int)c->p[P_KIT]]);
    if (strncmp(key, "mc_screen", 9) == 0 || strcmp(key, "cat_screen") == 0) return snprintf(buf, (size_t)buf_len, "0");
    if (strcmp(key, "ui_hit") == 0) return snprintf(buf, (size_t)buf_len, "%u,%d", c->hitCounter, c->lastHit);
    if (strcmp(key, "state") == 0) {
        /* compact state: the kit, then only what differs from that kit (typically a few hundred bytes) */
        float ref[MC_NPARAMS];
        for (int i = 0; i < MC_NPARAMS; i++) ref[i] = (float)MC_PARAMS[i].def;
        kit_values((int)c->p[P_KIT], ref);
        if (buf_len < 16) return -1;
        int n = snprintf(buf, (size_t)buf_len, "{\"_v\":15,\"kit\":%d", (int)c->p[P_KIT]);
        for (int i = 1; i < MC_NPARAMS; i++) {
            if (i >= P_PE0 && i <= P_PERESET) continue;
            if ((int)c->p[i] == (int)ref[i]) continue;
            char item[64]; int m = snprintf(item, sizeof item, ",\"%s\":%d", MC_PARAMS[i].key, (int)c->p[i]);
            if (n + m >= buf_len - 2) break;                         /* never cut an entry in half */
            memcpy(buf + n, item, (size_t)m + 1); n += m;
        }
        buf[n++] = '}'; buf[n] = 0;
        return n;
    }
    if (strcmp(key, "rsnap") == 0) {
        /* b5: a FULL snapshot of every parameter (enums as their index) for the browser's Remote UI. "state" is compact on purpose (the
         * kit plus what differs from it), so the manager's first value burst would miss every value that equals the kit's own. The manager
         * re-reads this key (declared as a viz extra_key on the Kit param) on every change and on a heartbeat. */
        if (buf_len < 16) return -1;
        int n = snprintf(buf, (size_t)buf_len, "{\"_v\":1");
        for (int i = 0; i < MC_NPARAMS; i++) {
            int val = (i >= P_PE0 && i < P_PE0 + VP_COUNT) ? (int)c->p[vidx((int)c->p[P_PAD], i - P_PE0)] : (i == P_PERESET ? 0 : (int)c->p[i]);
            char item[64]; int m = snprintf(item, sizeof item, ",\"%s\":%d", MC_PARAMS[i].key, val);
            if (n + m >= buf_len - 2) break;                         /* never cut an entry in half */
            memcpy(buf + n, item, (size_t)m + 1); n += m;
        }
        buf[n++] = '}'; buf[n] = 0;
        return n;
    }
    int pi = find_param(key);
    if (pi < 0) return -1;
    const ParamDef *d = &MC_PARAMS[pi];
    if (pi >= P_PE0 && pi < P_PE0 + VP_COUNT) return snprintf(buf, (size_t)buf_len, "%d", (int)c->p[vidx((int)c->p[P_PAD], pi - P_PE0)]);
    if (pi == P_PERESET) return snprintf(buf, (size_t)buf_len, "Off");
    if (d->is_enum) return snprintf(buf, (size_t)buf_len, "%s", d->opts[(int)c->p[pi]]);
    return snprintf(buf, (size_t)buf_len, "%d", (int)c->p[pi]);
}

static int get_error(void *inst, char *buf, int buf_len) {
    Cat *c = (Cat *)inst;
    if (!c || !c->err[0]) return 0;
    return snprintf(buf, (size_t)buf_len, "%s", c->err);
}

/* ---------------- per-pad tape + lo-fi ---------------- */
typedef struct { float tape, drive, lpA, bumpA, bumpG, lofi, step, q, alpA; } PadFx;
static void padfx_setup(const Cat *c, int i, PadFx *f) {
    float t = c->p[vidx(i, V_TAPE)] * 0.01f, l = c->p[vidx(i, V_LOFI)] * 0.01f;
    f->tape = t; f->lofi = l;
    if (t > 0.001f) {
        float fc = 16000.f * powf(0.2f, t);                         /* 16 kHz -> 3.2 kHz: warm tape top end */
        f->lpA = 1.f - expf(-TWO_PI * fc / SR);
        f->bumpA = 1.f - expf(-TWO_PI * 110.f / SR);                /* head bump ~110 Hz */
        f->bumpG = 0.45f * t;
        f->drive = 1.f + 2.6f * t;
    }
    if (l > 0.001f) {
        f->step = 1.f + l * l * 9.f;                                /* 44.1 kHz -> ~4.4 kHz */
        f->q = powf(2.f, 15.f - l * 11.f);                          /* 16 -> 5 bits */
        f->alpA = 1.f - expf(-TWO_PI * (17000.f - l * 13000.f) / SR);
    }
}
static inline float padfx_run(Cat *c, int i, const PadFx *f, float x) {
    if (f->tape > 0.001f) {
        float b = (c->pf[i].bump += (x - c->pf[i].bump) * f->bumpA);
        x = x + b * f->bumpG;
        x = ftanh(x * f->drive) / f->drive * (1.f + 0.35f * f->tape);   /* unity at low level, soft tape compression on peaks */
        c->pf[i].lp1 += (x - c->pf[i].lp1) * f->lpA;
        c->pf[i].lp2 += (c->pf[i].lp1 - c->pf[i].lp2) * f->lpA;    /* 12 dB/oct */
        x = c->pf[i].lp2;
    }
    if (f->lofi > 0.001f) {
        c->pf[i].cnt += 1.f;
        if (c->pf[i].cnt >= f->step) { c->pf[i].cnt -= f->step; c->pf[i].hold = floorf(x * f->q + 0.5f) / f->q; }
        c->pf[i].alp += (c->pf[i].hold - c->pf[i].alp) * f->alpA;
        x = c->pf[i].alp;
    }
    return x;
}

/* ---------------- render ---------------- */
static void render_block(void *inst, int16_t *out, int frames) {
    Cat *c = (Cat *)inst;
    if (!c) { memset(out, 0, (size_t)frames * 4); return; }
    const fpstate_t fps = fp_ftz_on();
    const float verb = c->p[P_VERB] * 0.01f, size = c->p[P_SIZE] * 0.01f;
    const int gateOpen = c->p[P_GATE] >= 1999.f;
    const float fb = 0.60f + size * 0.22f, damp = 0.30f + (1.f - size) * 0.25f;
    const int pdS = (int)(c->p[P_PREDELAY] * 0.001f * SR);
    const float chorus = c->p[P_CHORUS] * 0.01f, chrate = 0.15f + c->p[P_CHRATE] * 0.025f;
    const float drive = c->p[P_DRIVE] * 0.01f, dg = 1.f + drive * 4.f, dn = 1.f / (1.f + drive * 1.6f);
    const float lofi = c->p[P_LOFI] * 0.01f;
    const float lofiStep = 1.f + lofi * 6.f;
    const float bits = 16.f - lofi * 10.f, q = powf(2.f, bits - 1.f);
    const float lofiLp = 1.f - expf(-TWO_PI * (18000.f - lofi * 14500.f) / SR);
    const float toneP = c->p[P_TONE];
    const float toneA = toneP >= 99.5f ? 1.f : 1.f - expf(-TWO_PI * (700.f * powf(2.f, toneP * 0.01f * 4.8f)) / SR);
    const float wobT = c->p[P_WOBBLE] * 0.01f;
    const float dust = c->p[P_DUST] * 0.01f;
    const float vol = powf(c->p[P_VOL] * 0.01f, 1.5f) * 1.15f;
    const float width = c->p[P_WIDTH] * 0.01f;
    const float gateRel = expf(-1.f / (0.006f * SR)), gateAtk = expf(-1.f / (0.0008f * SR));
    const float dustDec = expf(-1.f / (2.5f * SR));
    /* sidechain pump: kick ducks everything else, then breathes back */
    const float pump = c->p[P_PUMP] * 0.01f, pumpMul = decay_mul(c->p[P_PUMPREL]);
    /* bus glue: feed-forward compressor with soft makeup */
    const float glue = c->p[P_GLUE] * 0.01f;
    const float thrDb = -8.f - glue * 16.f, ratio = 1.5f + glue * 4.f, slope = 1.f - 1.f / ratio;
    const float makeup = powf(10.f, glue * 7.f / 20.f);
    const float cAtk = 1.f - expf(-1.f / (0.004f * SR)), cRel = 1.f - expf(-1.f / (0.14f * SR));
    float sends[NV];
    for (int i = 0; i < NV; i++) sends[i] = c->p[vidx(i, V_VERB)] * 0.01f;
    PadFx pfx[NV];
    for (int i = 0; i < NV; i++) padfx_setup(c, i, &pfx[i]);
    for (int fr = 0; fr < frames; fr++) {
        float kL = 0.f, kR = 0.f, L = 0.f, R = 0.f, S = 0.f, pL = 0.f, pR = 0.f;
        for (int i = 0; i < NV; i++) {
            Voice *v = &c->v[i];
            if (!v->active) continue;
            float s = padfx_run(c, i, &pfx[i], voice_tick(v));
            if (i == 4 || i == 5 || i == 13) { pL += s * v->gl; pR += s * v->gr; }   /* hats + crash: pumped */
            else { kL += s * v->gl; kR += s * v->gr; }                              /* everything else: never ducked */
            S += s * sends[i];
        }
        float sl, sr;
        swell_tick(&c->sw, &sl, &sr);
        L += sl + pL; R += sr + pR;
        /* reverb: predelay -> Freeverb-style tank -> gate (opened by hits that send to it) */
        float wl = 0.f, wr = 0.f;
        c->pd[c->pdIdx] = S * 0.22f;
        float in = c->pd[(c->pdIdx - pdS + PD_LEN) & (PD_LEN - 1)] + 1e-18f;
        c->pdIdx = (c->pdIdx + 1) & (PD_LEN - 1);
        if (verb > 0.001f) {
            /* while the gate is shut the tank drains fast, so no old wash comes back on the next hit */
            const float fbx = (gateOpen || c->gateGain > 0.5f) ? fb : fb * 0.45f;
            for (int k = 0; k < NCOMB; k++) {
                Comb *a = &c->cl[k], *b = &c->cr[k];
                float o = a->buf[a->idx]; a->store = o * (1.f - damp) + a->store * damp; a->buf[a->idx] = in + a->store * fbx; if (++a->idx >= a->len) a->idx = 0; wl += o;
                o = b->buf[b->idx]; b->store = o * (1.f - damp) + b->store * damp; b->buf[b->idx] = in + b->store * fbx; if (++b->idx >= b->len) b->idx = 0; wr += o;
            }
            for (int k = 0; k < NAP; k++) {
                AP *a = &c->al[k], *b = &c->ar[k];
                float bo = a->buf[a->idx]; a->buf[a->idx] = wl + bo * 0.5f; if (++a->idx >= a->len) a->idx = 0; wl = bo - wl;
                bo = b->buf[b->idx]; b->buf[b->idx] = wr + bo * 0.5f; if (++b->idx >= b->len) b->idx = 0; wr = bo - wr;
            }
            float target = (gateOpen || c->gateHold > 0) ? 1.f : 0.f;
            if (c->gateHold > 0) c->gateHold--;
            c->gateGain = target > c->gateGain ? target + (c->gateGain - target) * gateAtk : target + (c->gateGain - target) * gateRel;
            float g = c->gateGain * verb * 0.85f;
            float mid = (wl + wr) * 0.5f, side = (wl - wr) * 0.5f * (0.4f + width * 0.8f);
            wl = (mid + side) * g; wr = (mid - side) * g;
        }
        L += wl; R += wr;
        /* kick-keyed pump: reverb return, swell, hats and crash breathe; the drums themselves stay punchy */
        c->pumpEnv *= pumpMul;
        float pt = 1.f - pump * 0.8f * c->pumpEnv;
        c->pumpG += (pt - c->pumpG) * 0.2f;
        L = L * c->pumpG + kL; R = R * c->pumpG + kR;
        /* chorus */
        c->chL[c->chIdx] = L; c->chR[c->chIdx] = R;
        if (chorus > 0.001f) {
            c->chPh += chrate / SR; if (c->chPh >= 1.f) c->chPh -= 1.f;
            float m1 = sinf(TWO_PI * c->chPh), m2 = cosf(TWO_PI * c->chPh);
            float d1 = (0.011f + 0.0035f * m1) * SR, d2 = (0.013f + 0.0035f * m2) * SR;
            float rp1 = (float)c->chIdx - d1, rp2 = (float)c->chIdx - d2;
            if (rp1 < 0) rp1 += CH_LEN;
            if (rp2 < 0) rp2 += CH_LEN;
            int i1 = (int)rp1, i2 = (int)rp2; float f1 = rp1 - i1, f2 = rp2 - i2;
            float cl = c->chR[i1] * (1.f - f1) + c->chR[(i1 + 1) & (CH_LEN - 1)] * f1;
            float cr = c->chL[i2] * (1.f - f2) + c->chL[(i2 + 1) & (CH_LEN - 1)] * f2;
            L = L * (1.f - chorus * 0.3f) + cl * chorus * 0.75f;
            R = R * (1.f - chorus * 0.3f) + cr * chorus * 0.75f;
        }
        c->chIdx = (c->chIdx + 1) & (CH_LEN - 1);
        /* bus glue */
        if (glue > 0.001f) {
            float lv = fabsf(L) > fabsf(R) ? fabsf(L) : fabsf(R);
            c->compEnv += (lv - c->compEnv) * (lv > c->compEnv ? cAtk : cRel);
            if ((c->glueN++ & 3) == 0) {
                float g = makeup;
                if (c->compEnv > 1e-5f) {
                    float db = 20.f * log10f(c->compEnv);
                    if (db > thrDb) g *= powf(10.f, -(db - thrDb) * slope / 20.f);
                }
                c->glueG = g;
            }
            L *= c->glueG; R *= c->glueG;
        }
        /* drive */
        if (drive > 0.001f) { L = ftanh(L * dg) * dn * (1.f + drive * 0.6f); R = ftanh(R * dg) * dn * (1.f + drive * 0.6f); }
        /* lo-fi: sample-rate + bit reduction + low-pass */
        if (lofi > 0.001f) {
            c->lofiCnt += 1.f;
            if (c->lofiCnt >= lofiStep) { c->lofiCnt -= lofiStep; c->lofiHoldL = floorf(L * q + 0.5f) / q; c->lofiHoldR = floorf(R * q + 0.5f) / q; }
            c->lofiLpL += (c->lofiHoldL - c->lofiLpL) * lofiLp; c->lofiLpR += (c->lofiHoldR - c->lofiLpR) * lofiLp;
            L = c->lofiLpL; R = c->lofiLpR;
        }
        /* tone */
        if (toneA < 1.f) { c->toneL += (L - c->toneL) * toneA; c->toneR += (R - c->toneR) * toneA; L = c->toneL; R = c->toneR; }
        else { c->toneL = L; c->toneR = R; }
        /* tape wobble (wow + flutter + drift) */
        c->smWob += (wobT - c->smWob) * 0.0005f;
        c->wbL[c->wbIdx] = L; c->wbR[c->wbIdx] = R;
        if (c->smWob > 0.002f) {
            c->wowPh += 0.55f / SR; if (c->wowPh >= 1.f) c->wowPh -= 1.f;
            c->flutPh += 6.3f / SR; if (c->flutPh >= 1.f) c->flutPh -= 1.f;
            if (--c->driftT <= 0) { c->driftT = SR * 0.25f; c->drift = wn(&c->rng); }
            float dm = c->smWob * (0.0035f * (0.5f + 0.5f * sinf(TWO_PI * c->wowPh)) + 0.00025f * (0.5f + 0.5f * sinf(TWO_PI * c->flutPh)) + 0.0008f * (0.5f + 0.5f * c->drift));
            float rp = (float)c->wbIdx - (2.f + dm * SR);
            if (rp < 0) rp += WB_LEN;
            int i0 = (int)rp; float f = rp - i0;
            int i1 = (i0 + 1) & (WB_LEN - 1);
            L = c->wbL[i0] * (1.f - f) + c->wbL[i1] * f;
            R = c->wbR[i0] * (1.f - f) + c->wbR[i1] * f;
        }
        c->wbIdx = (c->wbIdx + 1) & (WB_LEN - 1);
        /* vinyl dust: only around activity */
        if (dust > 0.001f && c->dustAct > 0.001f) {
            float n = wn(&c->rng);
            float crackle = 0.f;
            if ((xr(&c->rng) & 0xFFFF) < (uint32_t)(dust * 22.f)) crackle = wn(&c->rng) * 0.16f;
            float x = crackle + n * 0.004f * dust;
            c->dustHpL += (x - c->dustHpL) * 0.35f;
            float hp = c->dustHpL - c->dustPrev; c->dustPrev = c->dustHpL;
            float a = c->dustAct * dust;
            L += hp * a; R += hp * 0.85f * a;
            c->dustAct *= dustDec;
        }
        L *= vol; R *= vol;
        L = softlim(L); R = softlim(R);
        int il = (int)(L * 32767.f), ir = (int)(R * 32767.f);
        if (il > 32767) il = 32767;
        if (il < -32768) il = -32768;
        if (ir > 32767) ir = 32767;
        if (ir < -32768) ir = -32768;
        out[fr * 2] = (int16_t)il; out[fr * 2 + 1] = (int16_t)ir;
    }
    c->smp += frames;
    fp_restore(fps);
}

static plugin_api_v2_t g_api = {
    MOVE_PLUGIN_API_VERSION_2, create_instance, destroy_instance, on_midi, set_param, get_param,
    get_error, render_block, { 0 }
};

CAT_EXPORT plugin_api_v2_t *move_plugin_init_v2(const host_api_v1_t *host) {
    (void)host;
    return &g_api;
}
_Static_assert(P_PERESET + 1 == MC_NPARAMS, "Move it, Cat! param layout out of sync with tools/gen.py");
