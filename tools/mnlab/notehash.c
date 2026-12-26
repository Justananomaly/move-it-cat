/* MN lab: FNV hash of every MIDI note a Play it, Cat! build plays for one style / energy / fill setup (8 bars, 120 BPM, no humanize) */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <dlfcn.h>
#include "../../common/schwung_api.h"
int main(int c, char **v) {
    midi_fx_api_v1_t *M = ((midi_fx_api_v1_t *(*)(const void *))dlsym(dlopen(v[1], RTLD_NOW), "move_midi_fx_init"))(NULL);
    void *mi = M->create_instance(".", "{}");
    M->set_param(mi, "style", v[2]); M->set_param(mi, "energy", v[3]); M->set_param(mi, "humanize", "0"); M->set_param(mi, "swell", "Off");
    if (c > 4) { M->set_param(mi, "filltype", v[4]); M->set_param(mi, "autofill", "Every 2 Bars"); } else M->set_param(mi, "autofill", "Off");
    uint8_t om[64][3]; int ol[64]; uint8_t b = 0xFA; M->process_midi(mi, &b, 1, om, ol, 64);
    uint64_t h = 1469598103934665603ULL; long n = 0, pulse = 0; double clk = 44100.0 * 60 / 120 / 24, nc = 0;
    for (long pos = 0; pos < 44100L * 16; pos += 64) {
        while (nc < pos + 64) { uint8_t cc = 0xF8; int k = M->process_midi(mi, &cc, 1, om, ol, 64);
            for (int i = 0; i < k; i++) if (ol[i] == 3 && (om[i][0] & 0xF0) == 0x90 && om[i][2]) { n++; uint64_t x = pulse * 1000003ULL + om[i][1] * 131 + om[i][2]; h = (h ^ x) * 1099511628211ULL; }
            nc += clk; pulse++; }
        int k = M->tick(mi, 64, 44100, om, ol, 64);
        for (int i = 0; i < k; i++) if ((om[i][0] & 0xF0) == 0x90 && om[i][2]) { n++; uint64_t x = pulse * 1000003ULL + om[i][1] * 131 + om[i][2]; h = (h ^ x) * 1099511628211ULL; }
    }
    printf("%ld %016llx\n", n, (unsigned long long)h); return 0;
}
