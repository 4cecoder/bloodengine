/* The loudspeakers: a mixer of short sounds with a room's echo, called by Core Audio. */
#include <AudioToolbox/AudioToolbox.h>
#include <math.h>
#include <os/lock.h>
#include <stdlib.h>
#include <string.h>

#define SOUNDS 512
#define VOICES 48
#define COMBS 6
#define LONGEST 4800

typedef struct { float *data; int n; } Sound;
typedef struct { int sound; double at; float left, right, rate; } Voice;

static Sound sounds[SOUNDS];
static int loaded = 1;
static Voice voices[VOICES];
static os_unfair_lock lock = OS_UNFAIR_LOCK_INIT;
static AudioUnit unit;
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

static OSStatus fill(void *me, AudioUnitRenderActionFlags *flags, const AudioTimeStamp *t, UInt32 bus, UInt32 n, AudioBufferList *io) {
    (void)me; (void)flags; (void)t; (void)bus;
    float *l = io->mBuffers[0].mData, *r = io->mBuffers[1].mData;
    memset(l, 0, n * 4); memset(r, 0, n * 4);
    /* A game that is just adding a sound isn't waited for longer than that takes. */
    os_unfair_lock_lock(&lock);
    for (int v = 0; v < VOICES; v++) {
        Voice *o = &voices[v];
        if (!o->sound) continue;
        Sound s = sounds[o->sound];
        for (UInt32 i = 0; i < n; i++) {
            int k = (int)o->at;
            if (k + 1 >= s.n) { o->sound = 0; break; }
            float f = (float)(o->at - k), x = s.data[k] + (s.data[k + 1] - s.data[k]) * f;
            l[i] += x * o->left; r[i] += x * o->right;
            o->at += o->rate;
        }
    }
    float goal = wet_goal;
    size += (size_goal - size) * 0.2f;
    os_unfair_lock_unlock(&lock);
    for (UInt32 i = 0; i < n; i++) {
        wet += (goal - wet) * 0.0002f;
        float a = l[i], b = r[i];
        l[i] = tanhf(a + wet * room(0, a)); r[i] = tanhf(b + wet * room(1, b));
    }
    return noErr;
}

int bs_open(void) {
    if (unit) return 1;
    AudioComponentDescription d = { kAudioUnitType_Output, kAudioUnitSubType_DefaultOutput, kAudioUnitManufacturer_Apple, 0, 0 };
    AudioComponent c = AudioComponentFindNext(NULL, &d);
    if (!c || AudioComponentInstanceNew(c, &unit)) { unit = NULL; return 0; }
    AudioStreamBasicDescription f = { 48000, kAudioFormatLinearPCM, kAudioFormatFlagsNativeFloatPacked | kAudioFormatFlagIsNonInterleaved, 4, 1, 4, 2, 32, 0 };
    AURenderCallbackStruct cb = { fill, NULL };
    if (AudioUnitSetProperty(unit, kAudioUnitProperty_StreamFormat, kAudioUnitScope_Input, 0, &f, sizeof f)
        || AudioUnitSetProperty(unit, kAudioUnitProperty_SetRenderCallback, kAudioUnitScope_Input, 0, &cb, sizeof cb)
        || AudioUnitInitialize(unit) || AudioOutputUnitStart(unit)) { AudioComponentInstanceDispose(unit); unit = NULL; return 0; }
    return 1;
}

int bs_load(const float *data, int n) {
    if (loaded >= SOUNDS || n < 2) return 0;
    float *mine = malloc((size_t)n * 4);
    if (!mine) return 0;
    memcpy(mine, data, (size_t)n * 4);
    os_unfair_lock_lock(&lock);
    sounds[loaded] = (Sound){ mine, n };
    int id = loaded++;
    os_unfair_lock_unlock(&lock);
    return id;
}

void bs_play(int id, float gain, float pan, float rate) {
    if (id <= 0 || id >= loaded || rate <= 0) return;
    os_unfair_lock_lock(&lock);
    /* When all are busy, the one nearest its end makes way. */
    int best = 0; double least = 1e18;
    for (int v = 0; v < VOICES; v++) {
        double left = voices[v].sound ? sounds[voices[v].sound].n - voices[v].at : -1;
        if (left < least) { least = left; best = v; }
    }
    float a = (pan + 1) * 0.785398f;
    voices[best] = (Voice){ id, 0, gain * cosf(a) * 1.414f, gain * sinf(a) * 1.414f, rate };
    os_unfair_lock_unlock(&lock);
}

void bs_room(float w, float s) {
    os_unfair_lock_lock(&lock);
    wet_goal = w; size_goal = s < 0.3f ? 0.3f : s > 2 ? 2 : s;
    os_unfair_lock_unlock(&lock);
}
