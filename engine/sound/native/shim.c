/* The loudspeakers: a mixer of short sounds with a room's echo, called by Core Audio. */
#include <AudioToolbox/AudioToolbox.h>
#include <os/lock.h>

static os_unfair_lock lock = OS_UNFAIR_LOCK_INIT;
#define LOCK() os_unfair_lock_lock(&lock)
#define UNLOCK() os_unfair_lock_unlock(&lock)
#include "mixer.h"

static AudioUnit unit;

static OSStatus fill(void *me, AudioUnitRenderActionFlags *flags, const AudioTimeStamp *t, UInt32 bus, UInt32 n, AudioBufferList *io) {
    (void)me; (void)flags; (void)t; (void)bus;
    bs_mix(io->mBuffers[0].mData, io->mBuffers[1].mData, n);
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
