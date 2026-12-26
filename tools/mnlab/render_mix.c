/* MN lab: Play it, Cat! (style) -> Move it, Cat! (kit), full chain incl. the kit's own FX, 44.1 kHz stereo f32.
 * usage: render_mix mc.so pc.so kit style bpm bars out.f32 [energy] [solo_note|-1] [fill]  */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include "../../common/schwung_api.h"
int main(int c, char **v) {
    plugin_api_v2_t *S = ((plugin_api_v2_t *(*)(const void *))dlsym(dlopen(v[1], RTLD_NOW|RTLD_LOCAL), "move_plugin_init_v2"))(NULL);
    midi_fx_api_v1_t *M = ((midi_fx_api_v1_t *(*)(const void *))dlsym(dlopen(v[2], RTLD_NOW|RTLD_LOCAL), "move_midi_fx_init"))(NULL);
    void *si = S->create_instance(".", "{}"), *mi = M->create_instance(".", "{}");
    S->set_param(si, "kit", v[3]); M->set_param(mi, "style", v[4]); M->set_param(mi, "humanize", "0");
    if (c > 8) M->set_param(mi, "energy", v[8]);
    int solo = c > 9 ? atoi(v[9]) : -1;
    if (getenv("VAR")) M->set_param(mi, "variation", getenv("VAR"));
    if (c > 10) { M->set_param(mi, "filltype", v[10]); M->set_param(mi, "autofill", "Every 2 Bars"); M->set_param(mi, "filllen", "Full Bar"); M->set_param(mi, "crash", "Off"); }
    else M->set_param(mi, "autofill", "Off");
    M->set_param(mi, "introfill", "Off"); M->set_param(mi, "startcrash", "Off");
    double bpm = atof(v[5]); int bars = atoi(v[6]); FILE *f = fopen(v[7], "wb");
    long total = (long)(44100.0 * 60 / bpm * 4 * bars); double clk = 44100.0 * 60 / bpm / 24, nc = 0;
    uint8_t om[64][3]; int ol[64]; uint8_t b = 0xFA; M->process_midi(mi, &b, 1, om, ol, 64);
    int16_t buf[256]; float o[256];
    for (long pos = 0; pos < total; pos += 128) {
        while (nc < pos + 128) { uint8_t cc = 0xF8; int k = M->process_midi(mi, &cc, 1, om, ol, 64);
            for (int i = 0; i < k; i++) if (ol[i] == 3 && (solo < 0 || om[i][1] == solo || (om[i][0] & 0xF0) != 0x90)) S->on_midi(si, om[i], 3, 0); nc += clk; }
        int k = M->tick(mi, 128, 44100, om, ol, 64);
        for (int i = 0; i < k; i++) if (ol[i] == 3 && (solo < 0 || om[i][1] == solo || (om[i][0] & 0xF0) != 0x90)) S->on_midi(si, om[i], 3, 0);
        S->render_block(si, buf, 128);
        for (int j = 0; j < 256; j++) o[j] = buf[j] / 32768.f;
        fwrite(o, 4, 256, f);
    }
    fclose(f); return 0;
}
