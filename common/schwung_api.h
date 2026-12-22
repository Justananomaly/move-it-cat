/*
 * schwung_api.h - minimal, self-contained copies of the Schwung plugin ABI
 * used by Move it, Cat! and Play it, Cat!
 *
 * Layouts follow Schwung's src/host/plugin_api_v1.h (plugin_api_v2_t) and
 * src/host/midi_fx_api_v1.h (midi_fx_api_v1_t). The host pointer is never
 * dereferenced by these modules, so host_api_v1_t is kept opaque.
 * A block of zeroed reserved pointers follows each table so a host that
 * knows about newer optional callbacks reads NULL instead of garbage.
 */
#ifndef CAT_SCHWUNG_API_H
#define CAT_SCHWUNG_API_H
#include <stdint.h>

struct host_api_v1;            /* opaque: not used */
typedef struct host_api_v1 host_api_v1_t;

/* ---- sound generator: plugin API v2 ---- */
#define MOVE_PLUGIN_API_VERSION_2 2
typedef struct plugin_api_v2 {
    uint32_t api_version;
    void *(*create_instance)(const char *module_dir, const char *json_defaults);
    void  (*destroy_instance)(void *instance);
    void  (*on_midi)(void *instance, const uint8_t *msg, int len, int source);
    void  (*set_param)(void *instance, const char *key, const char *val);
    int   (*get_param)(void *instance, const char *key, char *buf, int buf_len);
    int   (*get_error)(void *instance, char *buf, int buf_len);
    void  (*render_block)(void *instance, int16_t *out_interleaved_lr, int frames);
    void  *reserved[16];
} plugin_api_v2_t;

/* ---- MIDI FX: API v1 ---- */
#define MIDI_FX_API_VERSION 1
#define MIDI_FX_MAX_OUT_MSGS 16
typedef struct midi_fx_api_v1 {
    uint32_t api_version;
    void *(*create_instance)(const char *module_dir, const char *config_json);
    void  (*destroy_instance)(void *instance);
    int   (*process_midi)(void *instance, const uint8_t *in_msg, int in_len,
                          uint8_t out_msgs[][3], int out_lens[], int max_out);
    int   (*tick)(void *instance, int frames, int sample_rate,
                  uint8_t out_msgs[][3], int out_lens[], int max_out);
    void  (*set_param)(void *instance, const char *key, const char *val);
    int   (*get_param)(void *instance, const char *key, char *buf, int buf_len);
    void  *reserved[16];
} midi_fx_api_v1_t;

#if defined(__GNUC__)
#define CAT_EXPORT __attribute__((visibility("default")))
#else
#define CAT_EXPORT
#endif
#endif
