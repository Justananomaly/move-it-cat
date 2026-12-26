#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <dlfcn.h>
#include "../../common/schwung_api.h"
int main(int c, char **v) {
    midi_fx_api_v1_t *M = ((midi_fx_api_v1_t *(*)(const void *))dlsym(dlopen(v[1], RTLD_NOW), "move_midi_fx_init"))(NULL);
    double bpm = atof(v[2]); void *mi = M->create_instance(".", "{}"); M->set_param(mi, "rate", v[3]); if (c > 4) M->set_param(mi, "halftime", v[4]);
    uint8_t om[64][3]; int ol[64]; uint8_t b = 0xFA; M->process_midi(mi, &b, 1, om, ol, 64); double clk = 44100.0 * 60 / bpm / 24, nc = 0; int last = -1; long lastpos = 0; char s[256];
    for (long pos = 0; pos < 44100L * 3; pos += 128) {
        while (nc < pos + 128) { uint8_t cc = 0xF8; M->process_midi(mi, &cc, 1, om, ol, 64); nc += clk; }
        M->tick(mi, 128, 44100, om, ol, 64); M->get_param(mi, "ui_state", s, sizeof s);
        int f[13]; sscanf(s, "%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d", f, f+1, f+2, f+3, f+4, f+5, f+6, f+7, f+8, f+9, f+10, f+11, f+12);
        if (f[2] != last && pos > 44100) { if (last >= 0) printf("step %2d -> %2d after %.1f ms | reported stepMs %d intoMs %d\n", last, f[2], (pos - lastpos) * 1000.0 / 44100, f[11], f[12]); last = f[2]; lastpos = pos; }
        if (pos > 44100 * 2 + 20000) break;
    }
    return 0;
}
