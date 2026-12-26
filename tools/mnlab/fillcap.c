/* MN lab: print the notes Play it, Cat! plays in bars 0-3 for one fill type (Every 2 Bars, Full Bar, crash off, humanize 0) */
#include <stdio.h>
#include <string.h>
#include <dlfcn.h>
#include "../../common/schwung_api.h"
int main(int c, char **v) {
    midi_fx_api_v1_t *M = ((midi_fx_api_v1_t *(*)(const void *))dlsym(dlopen(v[1], RTLD_NOW), "move_midi_fx_init"))(NULL);
    void *mi = M->create_instance(".", "{}");
    M->set_param(mi, "style", v[2]); M->set_param(mi, "filltype", v[3]); M->set_param(mi, "autofill", "Every 2 Bars");
    M->set_param(mi, "filllen", "Full Bar"); M->set_param(mi, "crash", "Off"); M->set_param(mi, "humanize", "0"); M->set_param(mi, "swell", "Off");
    M->set_param(mi, "introfill", "Off"); M->set_param(mi, "startcrash", "Off");
    uint8_t om[64][3]; int ol[64]; uint8_t b = 0xFA; M->process_midi(mi, &b, 1, om, ol, 64);
    long pulse = 0; double clk = 44100.0 * 60 / 120 / 24, nc = 0;
    for (long pos = 0; pos < 44100L * 8; pos += 64) {
        while (nc < pos + 64) { uint8_t cc = 0xF8; int k = M->process_midi(mi, &cc, 1, om, ol, 64);
            for (int i = 0; i < k; i++) if (ol[i] == 3 && (om[i][0] & 0xF0) == 0x90 && om[i][2]) printf("%ld %d %d\n", pulse, om[i][1], om[i][2]);
            nc += clk; pulse++; }
        int k = M->tick(mi, 64, 44100, om, ol, 64);
        for (int i = 0; i < k; i++) if ((om[i][0] & 0xF0) == 0x90 && om[i][2]) printf("%ld %d %d\n", pulse, om[i][1], om[i][2]);
    }
    return 0;
}
