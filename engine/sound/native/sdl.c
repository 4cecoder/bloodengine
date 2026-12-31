/* The loudspeakers on Linux: shim.c's mixer, sample for sample, handed to SDL3 (zlib licence, licenses/SDL3-Zlib.txt), which is
 * loaded while running and speaks PipeWire, PulseAudio and ALSA. No SDL3 or no device: silence. A change to the mixing here or in
 * shim.c is wanted in both. */
#if !__has_include(<SDL3/SDL.h>)
#include "none.c"
#else
#include <SDL3/SDL.h>
#include <dlfcn.h>
#include <math.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SDL_CALLS(X) X(SDL_InitSubSystem) X(SDL_QuitSubSystem) X(SDL_SetHint) X(SDL_SetHintWithPriority) X(SDL_OpenAudioDeviceStream) \
    X(SDL_ResumeAudioStreamDevice) X(SDL_DestroyAudioStream) X(SDL_PutAudioStreamData) X(SDL_Delay) \
    X(SDL_GetHint) X(SDL_GetNumAudioDrivers) X(SDL_GetAudioDriver) X(SDL_GetError)
#define DECLARE_SDL(f) static __typeof__(f) *p_##f;
SDL_CALLS(DECLARE_SDL)

static int load_sdl(const char *name) {
    void *h = dlopen(name, RTLD_NOW | RTLD_LOCAL);
    if (!h) return 0;
#define LOAD_SDL(f) if (!(p_##f = (__typeof__(f) *)dlsym(h, #f))) return 0;
    SDL_CALLS(LOAD_SDL)
    return 1;
}

#define SOUNDS 512
#define VOICES 48
#define COMBS 6
#define LONGEST 4800

typedef struct { float *data; int n; } Sound;
typedef struct { int sound; double at; float left, right, rate; } Voice;

static Sound sounds[SOUNDS];
static int loaded = 1;
static Voice voices[VOICES];
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static float wet_goal, wet, size_goal = 1, size = 1;

/* Schroeder's room: echoes of unlike lengths, dulled each time round, then smeared. */
static const int lengths[COMBS] = { 1427, 1613, 1789, 1951, 2129, 2293 };
static float comb[2][COMBS][LONGEST], dull[2][COMBS], pass[2][2][700];
static int where[2][COMBS], when[2][2];

static float room(int ear, float in) {
    float out = 0;
    for (int i = 0; i < COMBS; i++) {
        int n = (int)((lengths[i] + ear * 37) * size);
        if (n > LONGEST) n = LONGEST;
        if (where[ear][i] >= n) where[ear][i] = 0;
        float *c = &comb[ear][i][where[ear][i]];
        dull[ear][i] += 0.45f * (*c - dull[ear][i]);
        out += *c;
        *c = in + 0.78f * dull[ear][i];
        where[ear][i]++;
    }
    out /= COMBS;
    for (int i = 0; i < 2; i++) {
        int n = (i ? 241 : 613) + ear * 11;
        if (when[ear][i] >= n) when[ear][i] = 0;
        float *p = &pass[ear][i][when[ear][i]];
        float was = *p;
        *p = out + 0.6f * was;
        out = was - 0.6f * *p;
        when[ear][i]++;
    }
    return out;
}

/* `n` frames of left and right, one after the other; `n` is no more than CHUNK. */
#define CHUNK 512
static void mix(float *out, int n) {
    float l[CHUNK], r[CHUNK];
    memset(l, 0, (size_t)n * 4); memset(r, 0, (size_t)n * 4);
    /* A game that is just adding a sound isn't waited for longer than that takes. */
    pthread_mutex_lock(&lock);
    for (int v = 0; v < VOICES; v++) {
        Voice *o = &voices[v];
        if (!o->sound) continue;
        Sound s = sounds[o->sound];
        for (int i = 0; i < n; i++) {
            int k = (int)o->at;
            if (k + 1 >= s.n) { o->sound = 0; break; }
            float f = (float)(o->at - k), x = s.data[k] + (s.data[k + 1] - s.data[k]) * f;
            l[i] += x * o->left; r[i] += x * o->right;
            o->at += o->rate;
        }
    }
    float goal = wet_goal;
    size += (size_goal - size) * 0.2f;
    pthread_mutex_unlock(&lock);
    for (int i = 0; i < n; i++) {
        wet += (goal - wet) * 0.0002f;
        float a = l[i], b = r[i];
        out[2 * i] = tanhf(a + wet * room(0, a)); out[2 * i + 1] = tanhf(b + wet * room(1, b));
    }
}

static SDL_AudioStream *stream;
static long mixed;

static void SDLCALL fill(void *me, SDL_AudioStream *to, int wanted, int total) {
    (void)me; (void)total;
    float out[2 * CHUNK];
    for (int left = wanted / 8; left > 0; left -= CHUNK) {
        int n = left < CHUNK ? left : CHUNK;
        mix(out, n);
        p_SDL_PutAudioStreamData(to, out, n * 8);
        __atomic_add_fetch(&mixed, n, __ATOMIC_RELAXED);
    }
}

/* Why there is silence, said once. */
static char why[256];
static void silent(const char *because, const char *more) {
    if (why[0]) return;
    snprintf(why, sizeof why, "no sound: %s%s", because, more);
    fprintf(stderr, "%s\n", why);
}

/* As for the screen (window.h): unless SDL_AUDIO_DRIVER names one, SDL isn't offered the drivers that only pretend to play. */
static int speakers_only(void) {
    const char *asked = p_SDL_GetHint(SDL_HINT_AUDIO_DRIVER);
    if (asked && *asked) return 1;
    char list[256] = "";
    size_t at = 0;
    for (int i = 0, n = p_SDL_GetNumAudioDrivers(); i < n; i++) {
        const char *d = p_SDL_GetAudioDriver(i);
        if (!strcmp(d, "dummy") || !strcmp(d, "disk")) continue;
        int k = snprintf(list + at, sizeof list - at, "%s%s", at ? "," : "", d);
        if (k < 0 || (size_t)k >= sizeof list - at) break;
        at += (size_t)k;
    }
    if (!at) return 0;
    p_SDL_SetHint(SDL_HINT_AUDIO_DRIVER, list);
    return 1;
}

static int loaded_sdl;
static int open_from(const char *library) {
    if (stream) return 1;
    if (!loaded_sdl && !load_sdl(library)) { silent("SDL3 isn't installed, or is too old", ""); return 0; }
    loaded_sdl = 1;
    /* Ctrl-C goes on stopping a program that only makes sound. */
    p_SDL_SetHint(SDL_HINT_NO_SIGNAL_HANDLERS, "1");
    if (!speakers_only()) { silent("this SDL3 was built without PipeWire, PulseAudio and ALSA", ""); return 0; }
    if (!p_SDL_InitSubSystem(SDL_INIT_AUDIO)) { silent("SDL3 found no sound device: ", p_SDL_GetError()); return 0; }
    const SDL_AudioSpec spec = { SDL_AUDIO_F32, 2, 48000 };
    stream = p_SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &spec, fill, NULL);
    if (stream && p_SDL_ResumeAudioStreamDevice(stream)) return 1;
    if (stream) p_SDL_DestroyAudioStream(stream);
    stream = NULL;
    silent("the sound device could not be opened: ", p_SDL_GetError());
    p_SDL_QuitSubSystem(SDL_INIT_AUDIO);
    return 0;
}

int bs_open(void) { return open_from("libSDL3.so.0"); }

int bs_load(const float *data, int n) {
    if (loaded >= SOUNDS || n < 2) return 0;
    float *mine = malloc((size_t)n * 4);
    if (!mine) return 0;
    memcpy(mine, data, (size_t)n * 4);
    pthread_mutex_lock(&lock);
    sounds[loaded] = (Sound){ mine, n };
    int id = loaded++;
    pthread_mutex_unlock(&lock);
    return id;
}

void bs_play(int id, float gain, float pan, float rate) {
    if (id <= 0 || id >= loaded || rate <= 0) return;
    pthread_mutex_lock(&lock);
    /* When all are busy, the one nearest its end makes way. */
    int best = 0; double least = 1e18;
    for (int v = 0; v < VOICES; v++) {
        double left = voices[v].sound ? sounds[voices[v].sound].n - voices[v].at : -1;
        if (left < least) { least = left; best = v; }
    }
    float a = (pan + 1) * 0.785398f;
    voices[best] = (Voice){ id, 0, gain * cosf(a) * 1.414f, gain * sinf(a) * 1.414f, rate };
    pthread_mutex_unlock(&lock);
}

void bs_room(float w, float s) {
    pthread_mutex_lock(&lock);
    wet_goal = w; size_goal = s < 0.3f ? 0.3f : s > 2 ? 2 : s;
    pthread_mutex_unlock(&lock);
}

/* For the tests: an SDL built with drivers that only pretend. */
static int f_inits;
static const char *SDLCALL f_hint(const char *a) { (void)a; return NULL; }
static int SDLCALL f_count(void) { return 2; }
static const char *SDLCALL f_driver(int i) { return i ? "disk" : "dummy"; }
static bool SDLCALL f_start(SDL_InitFlags f) { (void)f; f_inits++; return false; }

/* For the tests, which are never to be heard. 0 where there is nothing here to try.
 *   0: `in` is gain, pan, rate and echo in thousandths, then a sound in thousandths; `out` gets it mixed, left and right in turn.
 *   1: opening with no SDL3 to be had: `out[0]` is what opening said.
 *   2: opening on SDL's own silent device and playing into it: `out[0]` opened, `out[1]` frames were asked for.
 *   3: opening an SDL that has only pretending drivers: `out[0]` opened, `out[1]` times SDL was started, `out[2]` it said why. */
int bs_probe(int what, const int *in, int n, int *out, int m) {
    if (what == 0 && n > 6 && m <= 2 * CHUNK) {
        float x[64], got[2 * CHUNK];
        int len = n - 4 > 64 ? 64 : n - 4;
        for (int i = 0; i < len; i++) x[i] = in[4 + i] / 1000.0f;
        int id = bs_load(x, len);
        if (!id) return 0;
        memset(voices, 0, sizeof voices);
        bs_play(id, in[0] / 1000.0f, in[1] / 1000.0f, in[2] / 1000.0f);
        bs_room(in[3] / 1000.0f, 1);
        wet = in[3] / 1000.0f;
        mix(got, m / 2);
        for (int i = 0; i < m / 2 * 2; i++) out[i] = (int)lrintf(got[i] * 1000);
        return 1;
    }
    if (what == 1 && m >= 1 && !stream) { out[0] = open_from("libSDL3-that-is-not-there.so"); return 1; }
    if (what == 3 && m >= 3 && !stream) {
        if (!load_sdl("libSDL3.so.0")) return 0;
        p_SDL_GetHint = f_hint; p_SDL_GetNumAudioDrivers = f_count; p_SDL_GetAudioDriver = f_driver; p_SDL_InitSubSystem = f_start;
        f_inits = 0; why[0] = 0;
        int was = loaded_sdl;
        loaded_sdl = 1;
        out[0] = open_from("libSDL3.so.0");
        out[1] = f_inits;
        out[2] = strstr(why, "built without") != NULL;
        load_sdl("libSDL3.so.0");
        loaded_sdl = was;
        return 1;
    }
    if (what == 2 && m >= 2) {
        if (!load_sdl("libSDL3.so.0")) return 0;
        p_SDL_SetHintWithPriority(SDL_HINT_AUDIO_DRIVER, "dummy", SDL_HINT_OVERRIDE);
        out[0] = open_from("libSDL3.so.0");
        for (int i = 0; i < 200 && __atomic_load_n(&mixed, __ATOMIC_RELAXED) == 0; i++) p_SDL_Delay(10);
        out[1] = __atomic_load_n(&mixed, __ATOMIC_RELAXED) > 0;
        return 1;
    }
    return 0;
}
#endif
